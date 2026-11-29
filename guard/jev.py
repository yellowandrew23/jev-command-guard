"""Client for Jev's decision API, through OpenRouter. Standard library only.

The key is read from OPENROUTER_API_KEY in the repo's .env (see .env.example).
"""
import json
import urllib.error
import urllib.request
from pathlib import Path

from guard import config

URL = "https://openrouter.ai/api/alpha/decisions"
DOTENV = Path(__file__).resolve().parent.parent / ".env"


class JevError(Exception):
    """Jev could not be reached or refused the request."""


def api_key() -> str:
    lines = DOTENV.read_text().splitlines()
    return dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))["OPENROUTER_API_KEY"]


class JevClient:
    def __init__(self):
        self.api_key = api_key()

    def system_one(self, body: dict) -> dict:
        request = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(request, timeout=config.JEV_TIMEOUT_SECONDS) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError) as e:  # HTTPError is a URLError
            raise JevError(str(e)) from e
