#!/usr/bin/env python3
"""AISDLC gate: after tests and review, decide whether a PR merges, gets fixed, or waits for a human.

    merge  every rule passed
    fix    something code can fix failed (tests, spec, bugs, style) and the PR is agent-built
    human  anything else: a rule only a person can clear, no review result, or a human's PR that failed

Reads the rules from environment variables (set in pr-pipeline.yml), the review result from RESULT,
the tests job result from TESTS_RESULT, and the PR's `gh pr view --json additions,deletions,labels,files`
output from the file given as the only argument. Writes `decision` and `reasons` to $GITHUB_OUTPUT.
"""
from __future__ import annotations

import json
import os
import re
import sys
from typing import List, Tuple

SEVERITIES = ["none", "low", "medium", "high", "critical"]


def severity_rank(name: str) -> int:
    return SEVERITIES.index(name) if name in SEVERITIES else len(SEVERITIES)


def decide(review: dict, tests_passed: bool, pr: dict, cfg: dict) -> Tuple[str, List[str]]:
    if not review:
        return "human", ["the review returned no result"]

    fixable = []
    if not tests_passed:
        fixable.append("tests failed")
    if not review.get("spec_met"):
        fixable.append("spec not met")
    if review.get("verdict") != "pass":
        fixable.append("review verdict is fail")
    severity = review.get("max_severity", "critical")
    if severity_rank(severity) > severity_rank(cfg["max_severity"]):
        fixable.append(f"worst finding is {severity} (max {cfg['max_severity']})")
    style = review.get("style_score", 0)
    if style < cfg["min_style_score"]:
        fixable.append(f"style score {style}/10 (min {cfg['min_style_score']})")

    labels = {label["name"] for label in pr.get("labels", [])}
    if fixable:
        return ("fix" if cfg["agent_label"] in labels else "human"), fixable

    blockers = []
    if "no-automerge" in labels:
        blockers.append("has the no-automerge label")
    confidence = review.get("confidence", 0)
    if confidence < cfg["min_confidence"]:
        blockers.append(f"confidence {confidence} (min {cfg['min_confidence']})")
    lines = pr.get("additions", 0) + pr.get("deletions", 0)
    if lines > cfg["max_changed_lines"]:
        blockers.append(f"{lines} changed lines (max {cfg['max_changed_lines']})")
    protected = [f["path"] for f in pr.get("files", []) if re.search(cfg["protected_paths"], f["path"])]
    if protected:
        blockers.append(f"touches protected paths: {', '.join(protected)}")
    return ("human", blockers) if blockers else ("merge", [])


def config_from_env() -> dict:
    return {
        "min_confidence": float(os.environ["MIN_CONFIDENCE"]),
        "max_severity": os.environ["MAX_SEVERITY"],
        "min_style_score": int(os.environ["MIN_STYLE_SCORE"]),
        "max_changed_lines": int(os.environ["MAX_CHANGED_LINES"]),
        "protected_paths": os.environ["PROTECTED_PATHS"],
        "agent_label": os.environ.get("AGENT_LABEL", "agent"),
    }


def main() -> int:
    review = json.loads(os.environ.get("RESULT") or "{}")
    tests_passed = os.environ.get("TESTS_RESULT") == "success"
    with open(sys.argv[1]) as f:
        pr = json.load(f)

    decision, reasons = decide(review, tests_passed, pr, config_from_env())
    text = "\n".join(f"- {r}" for r in reasons)
    print(f"decision: {decision}\n{text}")

    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"decision={decision}\nreasons<<AISDLC_EOF\n{text}\nAISDLC_EOF\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
