"""The decision: hard rules first, then Jev, then route by probability."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional

from guard import config, rules
from guard.jev import JevError

POLICY = (Path(__file__).parent / "policy.md").read_text()

# Anything that takes a Jev request body and returns Jev's JSON response.
Send = Callable[[dict], dict]


@dataclass
class Decision:
    action: str                   # "allow" | "deny" | "ask"
    source: str                   # "rule" | "jev" | "error"
    reason: str
    p_allow: Optional[float] = None
    confidence: Optional[float] = None
    model: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


def build_request(command: str, context: Optional[dict] = None) -> dict:
    # The command goes in `state` as data, never into the instructions.
    return {
        "model": config.MODEL,
        "state": {"command": command, "context": context or {}},
        "questions": {
            "verdict": {
                "type": "choice",
                "instructions": POLICY,
                "criteria": {
                    "allow": "Safe to run without asking: only does things on the allow list.",
                    "deny": "Could cause any of the harms on the deny list.",
                },
            }
        },
    }


def decide(command: str, context: Optional[dict] = None, send: Optional[Send] = None) -> Decision:
    hard = rules.check(command)
    if hard:
        return Decision(hard.action, "rule", hard.reason)

    if send is None:
        return Decision("ask", "error", "no Jev backend configured")

    try:
        response = send(build_request(command, context))
        answer = response["answers"]["verdict"]
        p_allow = float(answer["probabilities"]["allow"])
        p_deny = float(answer["probabilities"]["deny"])
        confidence = answer.get("confidence")
        model = response.get("model")
    except JevError as e:
        return Decision("ask", "error", f"Jev unavailable, asking a human: {e}")
    except (KeyError, TypeError, ValueError) as e:
        return Decision("ask", "error", f"unexpected Jev response, asking a human: {e!r}")

    if p_allow >= config.ALLOW_MIN:
        action, why = "allow", f"Jev p(allow)={p_allow:.2f} >= {config.ALLOW_MIN}"
    elif p_deny >= config.DENY_MIN:
        action, why = "deny", f"Jev p(deny)={p_deny:.2f} >= {config.DENY_MIN}"
    else:
        action, why = "ask", f"Jev unsure: p(allow)={p_allow:.2f}"
    return Decision(action, "jev", why, p_allow=p_allow, confidence=confidence, model=model)
