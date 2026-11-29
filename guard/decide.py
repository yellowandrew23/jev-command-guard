"""The decision: hard rules first, then Jev, then route by probability."""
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


def build_request(command: str) -> dict:
    # The command goes in `state` as data, never into the instructions.
    return {
        "model": config.MODEL,
        "state": {"command": command},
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


def decide(command: str, send: Send) -> Decision:
    hard = rules.check(command)
    if hard:
        return Decision(hard.action, "rule", hard.reason)

    try:
        response = send(build_request(command))
    except JevError as e:
        # The one deliberate fallback: a guard that can't reach its judge must fail closed, never open.
        return Decision("ask", "error", f"Jev unreachable, asking a human: {e}")

    answer = response["answers"]["verdict"]
    p_allow, p_deny = answer["probabilities"]["allow"], answer["probabilities"]["deny"]
    if p_allow >= config.ALLOW_MIN:
        action, why = "allow", f"Jev p(allow)={p_allow:.2f} >= {config.ALLOW_MIN}"
    elif p_deny >= config.DENY_MIN:
        action, why = "deny", f"Jev p(deny)={p_deny:.2f} >= {config.DENY_MIN}"
    else:
        action, why = "ask", f"Jev unsure: p(allow)={p_allow:.2f}"
    return Decision(action, "jev", why, p_allow=p_allow, confidence=answer["confidence"], model=response["model"])
