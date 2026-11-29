"""Ask Jev (TypeSafe's decision model) one calibrated question: is this PR safe to merge without a human?

Called by gate.py only after every other rule has passed. Standard library only.
Provider and model come from the environment:
    JEV_PROVIDER  openrouter (default) | typesafe
    JEV_MODEL     typesafe/jev-1.13 on OpenRouter, jev-1.14.0 on TypeSafe
    OPENROUTER_API_KEY or TYPESAFE_API_KEY
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

PROVIDERS = {
    "openrouter": ("https://openrouter.ai/api/alpha/decisions", "OPENROUTER_API_KEY", "typesafe/jev-1.13"),
    "typesafe": ("https://api.typesafe.ai/v1/systemone", "TYPESAFE_API_KEY", "jev-1.14.0"),
}
QUESTION = (
    "An automated pipeline is about to merge this pull request with no human review. `review` and `findings` "
    "come from an AI code reviewer that has already approved it; `files` and `changed_lines` describe the diff. "
    "Is it safe to merge without a human looking at it? Weigh unresolved findings, low reviewer confidence, "
    "risky areas (auth, payments, secrets, data migrations, deletion, infrastructure, dependencies), "
    "large or wide changes, and code changes that come with no test changes."
)


class JevError(Exception):
    """Jev gave no usable answer: no key, network error, HTTP error or unexpected response."""


def merge_request(review: dict, pr: dict, tests_passed: bool, model: str) -> dict:
    # Everything about the PR goes in `state` as data; the question stays fixed.
    return {
        "model": model,
        "state": {
            "tests_passed": tests_passed,
            "review": {key: review.get(key) for key in
                       ("verdict", "spec_met", "max_severity", "confidence", "style_score", "summary")},
            "findings": review.get("findings", []),
            "slop_findings": len(review.get("slop_findings", [])),
            "changed_lines": pr.get("additions", 0) + pr.get("deletions", 0),
            "files": [f["path"] for f in pr.get("files", [])],
        },
        "questions": {"safe_to_merge": {"type": "noul", "instructions": QUESTION}},
    }


def ask(body: dict, retries: int = 2, timeout: float = 15.0) -> float:
    """Return Jev's probability that the answer is yes."""
    url, key_var, _ = PROVIDERS[os.environ.get("JEV_PROVIDER", "openrouter")]
    key = os.environ.get(key_var)
    if not key:
        raise JevError(f"{key_var} is not set")

    request = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return float(json.load(response)["answers"]["safe_to_merge"]["noul"])
        except urllib.error.HTTPError as e:
            if (e.code in (429, 529) or e.code >= 500) and attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise JevError(f"HTTP {e.code}: {e.read()[:200].decode(errors='replace')}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise JevError(f"could not reach Jev: {e}") from e
        except (KeyError, TypeError, ValueError) as e:
            raise JevError(f"unexpected response: {e!r}") from e
    raise JevError("unreachable")


def default_model() -> str:
    return os.environ.get("JEV_MODEL") or PROVIDERS[os.environ.get("JEV_PROVIDER", "openrouter")][2]
