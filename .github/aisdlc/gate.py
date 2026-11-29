#!/usr/bin/env python3
"""AISDLC gate: after tests and review, decide whether a PR merges, gets fixed, or waits for a human.

    merge  every rule passed, and Jev agrees it's safe to merge without a human
    fix    something code can fix failed (tests, spec, bugs, style) and the PR is agent-built
    human  a rule only a person can clear failed, a human's own PR failed, or Jev isn't sure

Reads the rules from environment variables (set in pr-pipeline.yml), the review result from RESULT,
the tests job result from TESTS_RESULT, and the PR's `gh pr view --json additions,deletions,labels,files`
output from the file given as the only argument. Writes `decision` and `reasons` to $GITHUB_OUTPUT.
"""
import json
import os
import re
import sys
from typing import Callable, List, Optional, Tuple

import jev

SEVERITIES = ["none", "low", "medium", "high", "critical"]
AGENT_LABEL = "agent"


def decide(review: dict, tests_passed: bool, pr: dict, cfg: dict) -> Tuple[str, List[str]]:
    fixable = []
    if not tests_passed:
        fixable.append("tests failed")
    if not review["spec_met"]:
        fixable.append("spec not met")
    if review["verdict"] != "pass":
        fixable.append("review verdict is fail")
    if SEVERITIES.index(review["max_severity"]) > SEVERITIES.index(cfg["max_severity"]):
        fixable.append(f"worst finding is {review['max_severity']} (max {cfg['max_severity']})")
    if review["style_score"] < cfg["min_style_score"]:
        fixable.append(f"style score {review['style_score']}/10 (min {cfg['min_style_score']})")

    labels = {label["name"] for label in pr["labels"]}
    if fixable:
        return ("fix" if AGENT_LABEL in labels else "human"), fixable

    blockers = []
    if "no-automerge" in labels:
        blockers.append("has the no-automerge label")
    if review["confidence"] < cfg["min_confidence"]:
        blockers.append(f"confidence {review['confidence']} (min {cfg['min_confidence']})")
    lines = pr["additions"] + pr["deletions"]
    if lines > cfg["max_changed_lines"]:
        blockers.append(f"{lines} changed lines (max {cfg['max_changed_lines']})")
    protected = [f["path"] for f in pr["files"] if re.search(cfg["protected_paths"], f["path"])]
    if protected:
        blockers.append(f"touches protected paths: {', '.join(protected)}")
    return ("human", blockers) if blockers else ("merge", [])


def final_decision(review: dict, tests_passed: bool, pr: dict, cfg: dict,
                   ask: Callable[[dict], float]) -> Tuple[str, List[str], Optional[float]]:
    """decide(), then Jev's veto on merges. Returns (decision, reasons, Jev's probability if asked)."""
    decision, reasons = decide(review, tests_passed, pr, cfg)
    if decision != "merge":
        return decision, reasons, None
    p = ask(jev.merge_request(review, pr, tests_passed))
    if p < cfg["jev_merge_min"]:
        return "human", [f"Jev p(safe to merge without a human) = {p:.2f} (min {cfg['jev_merge_min']})"], p
    return "merge", [], p


def config_from_env() -> dict:
    return {
        "min_confidence": float(os.environ["MIN_CONFIDENCE"]),
        "max_severity": os.environ["MAX_SEVERITY"],
        "min_style_score": int(os.environ["MIN_STYLE_SCORE"]),
        "max_changed_lines": int(os.environ["MAX_CHANGED_LINES"]),
        "protected_paths": os.environ["PROTECTED_PATHS"],
        "jev_merge_min": float(os.environ["JEV_MERGE_MIN"]),
    }


def main() -> int:
    review = json.loads(os.environ["RESULT"])
    tests_passed = os.environ["TESTS_RESULT"] == "success"
    with open(sys.argv[1]) as f:
        pr = json.load(f)

    decision, reasons, p = final_decision(review, tests_passed, pr, config_from_env(), jev.ask)
    text = "\n".join(f"- {r}" for r in reasons)
    print(f"decision: {decision}" + ("" if p is None else f" (Jev p={p:.2f})") + f"\n{text}")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        out.write(f"decision={decision}\nreasons<<AISDLC_EOF\n{text}\nAISDLC_EOF\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
