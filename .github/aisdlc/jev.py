"""Ask Jev (TypeSafe's decision model, via OpenRouter) whether a PR is safe to merge without a human.

Called by gate.py only after every other rule has passed. Needs OPENROUTER_API_KEY and JEV_MODEL.
"""
import json
import os
import urllib.request

URL = "https://openrouter.ai/api/alpha/decisions"
QUESTION = (
    "An automated pipeline is about to merge this pull request with no human review. `review` and `findings` "
    "come from an AI code reviewer that has already approved it; `files` and `changed_lines` describe the diff. "
    "Is it safe to merge without a human looking at it? Weigh unresolved findings, low reviewer confidence, "
    "risky areas (auth, payments, secrets, data migrations, deletion, infrastructure, dependencies), "
    "large or wide changes, and code changes that come with no test changes."
)


def merge_request(review: dict, pr: dict, tests_passed: bool) -> dict:
    # Everything about the PR goes in `state` as data; the question stays fixed.
    return {
        "model": os.environ["JEV_MODEL"],
        "state": {
            "tests_passed": tests_passed,
            "review": {key: review[key] for key in
                       ("verdict", "spec_met", "max_severity", "confidence", "style_score", "summary")},
            "findings": review["findings"],
            "slop_findings": len(review["slop_findings"]),
            "changed_lines": pr["additions"] + pr["deletions"],
            "files": [f["path"] for f in pr["files"]],
        },
        "questions": {"safe_to_merge": {"type": "noul", "instructions": QUESTION}},
    }


def ask(body: dict) -> float:
    """Jev's probability that the answer is yes."""
    request = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["answers"]["safe_to_merge"]["noul"]
