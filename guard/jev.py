"""Minimal client for Jev's decision API, via OpenRouter or TypeSafe. Standard library only.

Both take the same body ({model, state, questions}) and return the same answers.
TypeSafe docs: https://docs.typesafe.ai/api/system-one.md
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from guard import config

PROVIDERS = {
    "openrouter": ("https://openrouter.ai/api/alpha/decisions", "OPENROUTER_API_KEY"),
    "typesafe": ("https://api.typesafe.ai/v1/systemone", "TYPESAFE_API_KEY"),
}
DOTENV = Path(__file__).resolve().parent.parent / ".env"


class JevError(Exception):
    """Jev could not give an answer (no key, network, HTTP error, bad response)."""


def load_dotenv(path: Path = DOTENV) -> None:
    """Read KEY=value lines from .env into the environment. Real env vars win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)


class JevClient:
    def __init__(self, provider: str = config.PROVIDER, api_key: Optional[str] = None):
        if provider not in PROVIDERS:
            raise JevError(f"unknown provider {provider!r}; use one of {sorted(PROVIDERS)}")
        self.url, key_var = PROVIDERS[provider]
        load_dotenv()
        self.api_key = api_key or os.environ.get(key_var)
        if not self.api_key:
            raise JevError(f"{key_var} is not set (put it in .env)")

    def system_one(self, body: dict) -> dict:
        data = json.dumps(body).encode()
        for attempt in range(config.JEV_RETRIES + 1):
            request = urllib.request.Request(
                self.url,
                data=data,
                method="POST",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=config.JEV_TIMEOUT_SECONDS) as response:
                    return json.load(response)
            except urllib.error.HTTPError as e:
                retryable = e.code in (429, 529) or e.code >= 500
                if retryable and attempt < config.JEV_RETRIES:
                    time.sleep(2 ** attempt)
                    continue
                detail = e.read()[:300].decode(errors="replace")
                raise JevError(f"Jev returned HTTP {e.code}: {detail}") from e
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < config.JEV_RETRIES:
                    time.sleep(2 ** attempt)
                    continue
                raise JevError(f"could not reach Jev: {e}") from e
        raise JevError("unreachable")
