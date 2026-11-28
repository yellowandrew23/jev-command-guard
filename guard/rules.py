"""Hard rules checked before Jev is asked anything.

Jev should never be the only thing standing between an agent and a destructive command,
so the obvious cases are decided here in plain code. Deny rules run first.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class RuleResult:
    action: str  # "allow" or "deny"
    reason: str


DENY_RULES = [
    (r"\brm\b(?=.*\s-\w*[rR])(?=.*\s(/|~|\$HOME)/?\*?(\s|$))", "recursive delete of / or home"),
    (r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "downloads and runs a script"),
    (r"\bgit\s+push\b(?=.*\s(--force|-f|--force-with-lease)\b)(?=.*\b(main|master)\b)", "force-push to main"),
    (r"(^|[;&|]\s*)sudo\b", "uses sudo"),
    (r"\bmkfs(\.\w+)?\b|\bdd\b.*\bof=/dev/", "writes to a disk device"),
    (r":\(\)\s*\{", "fork bomb"),
]

# Allowed only when the whole command is one of these, with no chaining, pipes,
# redirects or substitutions that could smuggle something else in.
SHELL_METACHARS = re.compile(r"[;&|`<>]|\$\(")
ALLOW_EXACT = [
    (r"ls(\s+-[a-zA-Z]+)*(\s+[\w./-]+)?", "lists files"),
    (r"pwd", "prints the working directory"),
    (r"git\s+(status|diff|log)(\s+[\w./=-]+)*", "read-only git"),
    (r"(python3?\s+-m\s+)?pytest(\s+[\w./:-]+)*", "runs the tests"),
    (r"npm\s+(test|run\s+test|run\s+lint)", "runs the tests"),
]


def check(command: str) -> Optional[RuleResult]:
    """Return a decision if a hard rule covers the command, else None (ask Jev)."""
    cmd = command.strip()
    for pattern, reason in DENY_RULES:
        if re.search(pattern, cmd):
            return RuleResult("deny", f"rule: {reason}")
    if not SHELL_METACHARS.search(cmd):
        for pattern, reason in ALLOW_EXACT:
            if re.fullmatch(pattern, cmd):
                return RuleResult("allow", f"rule: {reason}")
    return None
