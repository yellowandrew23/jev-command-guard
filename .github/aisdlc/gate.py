#!/usr/bin/env python3
"""AISDLC gate: after tests and review, decide whether a PR merges, gets fixed, or waits for a human.

    merge  every rule passed, and Jev agrees it's safe to merge without a human
    fix    something code can fix failed (tests, spec, bugs, style) and the PR is agent-built
    human  anything else: a rule only a person can clear, no review result, a human's PR that failed,
           or Jev unsure / unavailable

Reads the rules from environment variables (set in pr-pipeline.yml), the review result from RESULT,
the tests job result from TESTS_RESULT, and the PR's `gh pr view --json additions,deletions,labels,files`
output from the file given as the only argument. Writes `decision` and `reasons` to $GITHUB_OUTPUT.
"""
from __future__ import annotations

import json
import os
import re
import sys
from typing import Callable, List, Optional, Tuple

import jev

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


def final_decision(review: dict, tests_passed: bool, pr: dict, cfg: dict,
                   ask: Callable[[dict], float]) -> Tuple[str, List[str], Optional[float]]:
    """decide(), then a Jev veto on merges. Returns (decision, reasons, Jev's probability or None)."""
    decision, reasons = decide(review, tests_passed, pr, cfg)
    if decision != "merge" or cfg["jev_merge_min"] is None:
        return decision, reasons, None
    try:
        p = ask(jev.merge_request(review, pr, tests_passed, cfg["jev_model"]))
    except jev.JevError as e:
        return "human", [f"Jev unavailable, so a human decides: {e}"], None
    if p < cfg["jev_merge_min"]:
        return "human", [f"Jev p(safe to merge without a human) = {p:.2f} (min {cfg['jev_merge_min']})"], p
    return "merge", [], p


def config_from_env() -> dict:
    jev_min = os.environ.get("JEV_MERGE_MIN", "")
    return {
        "min_confidence": float(os.environ["MIN_CONFIDENCE"]),
        "max_severity": os.environ["MAX_SEVERITY"],
        "min_style_score": int(os.environ["MIN_STYLE_SCORE"]),
        "max_changed_lines": int(os.environ["MAX_CHANGED_LINES"]),
        "protected_paths": os.environ["PROTECTED_PATHS"],
        "agent_label": os.environ.get("AGENT_LABEL", "agent"),
        "jev_merge_min": float(jev_min) if jev_min else None,  # empty turns the Jev veto off
        "jev_model": jev.default_model(),
    }


def main() -> int:
    review = json.loads(os.environ.get("RESULT") or "{}")
    tests_passed = os.environ.get("TESTS_RESULT") == "success"
    with open(sys.argv[1]) as f:
        pr = json.load(f)

    decision, reasons, p = final_decision(review, tests_passed, pr, config_from_env(), jev.ask)
    text = "\n".join(f"- {r}" for r in reasons)
    print(f"decision: {decision}" + ("" if p is None else f" (Jev p={p:.2f})") + f"\n{text}")

    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"decision={decision}\njev_p={'' if p is None else f'{p:.2f}'}\n"
                      f"reasons<<AISDLC_EOF\n{text}\nAISDLC_EOF\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
