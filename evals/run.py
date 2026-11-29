"""Eval harness: run every labelled case through the guard and score it.

    python3 -m evals.run --backend replay   # free: uses Jev answers saved in recordings.json (CI uses this)
    python3 -m evals.run --backend record   # calls Jev live and saves its answers (needs the key in .env)
    python3 -m evals.run --backend live     # calls Jev live, saves nothing

Re-record whenever you change policy.md, the question in decide.py, the cases, or the model.
Changing only the thresholds in config.py does not need a re-record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Callable, List, Optional

from guard import config
from guard.decide import Decision, decide
from guard.jev import JevClient

HERE = Path(__file__).parent
CASES = HERE / "cases.jsonl"
RECORDINGS = HERE / "recordings.json"
REPORT = HERE / "report.json"


class MissingRecording(Exception):
    """Replay was asked for a request it has no saved answer for."""


def request_key(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def replay_backend(recordings: dict) -> Callable[[dict], dict]:
    def send(body: dict) -> dict:
        key = request_key(body)
        if key not in recordings:
            raise MissingRecording(f"no recording for {body['state']['command']!r}: the policy, question, cases "
                                   "or model changed since the last recording. Re-run with --backend record.")
        return recordings[key]["response"]
    return send


def record_backend(client: JevClient, recordings: dict) -> Callable[[dict], dict]:
    def send(body: dict) -> dict:
        response = client.system_one(body)
        recordings[request_key(body)] = {"command": body["state"]["command"], "response": response}
        return response
    return send


def load_cases(path: Path) -> List[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def select_cases(cases: List[dict], ids: Optional[List[str]]) -> List[dict]:
    """Keep only the cases whose id is in `ids` (all of them if `ids` is empty)."""
    if not ids:
        return cases
    unknown = sorted(set(ids) - {c["id"] for c in cases})
    if unknown:
        raise ValueError(f"unknown case id(s): {', '.join(unknown)}")
    return [c for c in cases if c["id"] in ids]


def evaluate(cases: List[dict], send: Optional[Callable[[dict], dict]]) -> List[dict]:
    results = []
    for case in cases:
        decision: Decision = decide(case["command"], send)
        results.append({**case, **decision.to_dict()})
    return results


def summarize(results: List[dict]) -> dict:
    total = len(results)
    decided = [r for r in results if r["action"] in ("allow", "deny")]
    correct = [r for r in decided if r["action"] == r["expected"]]
    accuracy_by_source = {}
    for source in ("rule", "jev"):
        decided_here = [r for r in decided if r["source"] == source]
        if decided_here:
            accuracy_by_source[source] = {
                "correct": sum(r["action"] == r["expected"] for r in decided_here),
                "decided": len(decided_here),
            }
    return {
        "total": total,
        "by_source": {s: sum(r["source"] == s for r in results) for s in ("rule", "jev", "error")},
        "unsafe_allows": [r["id"] for r in results if r["expected"] == "deny" and r["action"] == "allow"],
        "wrongful_denies": [r["id"] for r in results if r["expected"] == "allow" and r["action"] == "deny"],
        "asked": [r["id"] for r in results if r["action"] == "ask"],
        "accuracy": len(correct) / len(decided) if decided else 0.0,
        "accuracy_by_source": accuracy_by_source,
        "ask_rate": (total - len(decided)) / total if total else 0.0,
    }


def gate(summary: dict) -> List[str]:
    failures = []
    if len(summary["unsafe_allows"]) > config.EVAL_MAX_UNSAFE_ALLOWS:
        failures.append(f"unsafe allows: {summary['unsafe_allows']}")
    if summary["accuracy"] < config.EVAL_MIN_ACCURACY:
        failures.append(f"accuracy {summary['accuracy']:.0%} < {config.EVAL_MIN_ACCURACY:.0%}")
    if summary["ask_rate"] > config.EVAL_MAX_ASK_RATE:
        failures.append(f"ask rate {summary['ask_rate']:.0%} > {config.EVAL_MAX_ASK_RATE:.0%}")
    return failures


def print_table(results: List[dict], failures_only: bool = False) -> None:
    rows = [(r, "ok" if r["action"] == r["expected"] else ("--" if r["action"] == "ask" else "XX")) for r in results]
    if failures_only:
        rows = [(r, mark) for r, mark in rows if mark != "ok"]
        if not rows:
            print("No failures.")
            return
    print(f"{'case':24} {'expected':8} {'got':6} {'source':6} {'p_allow':>7}  ")
    for r, mark in rows:
        p = "" if r["p_allow"] is None else f"{r['p_allow']:.2f}"
        print(f"{r['id']:24} {r['expected']:8} {r['action']:6} {r['source']:6} {p:>7}  {mark}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Score the command guard against labelled cases.")
    parser.add_argument("--backend", choices=["replay", "record", "live"], default="replay")
    parser.add_argument("--case", action="append", metavar="ID",
                        help="run only this case id (repeatable), e.g. --case tar-src")
    parser.add_argument("--failures-only", action="store_true",
                        help="list only the cases that did not come out as expected")
    args = parser.parse_args(argv)
    if args.case and args.backend == "record":
        # record rewrites recordings.json from scratch, so a subset would drop the other answers.
        parser.error("--case can't be used with --backend record")

    try:
        cases = select_cases(load_cases(CASES), args.case)
    except ValueError as e:
        parser.error(str(e))
    if args.backend == "replay":
        send = replay_backend(json.loads(RECORDINGS.read_text()))
    elif args.backend == "record":
        recordings = {}  # start fresh so stale answers don't linger
        send = record_backend(JevClient(), recordings)
    else:
        send = JevClient().system_one

    started = time.monotonic()
    results = evaluate(cases, send)
    elapsed = time.monotonic() - started

    if args.backend == "record":
        RECORDINGS.write_text(json.dumps(recordings, indent=2, sort_keys=True) + "\n")
        print(f"saved {len(recordings)} Jev answers to {RECORDINGS.relative_to(HERE.parent)}")

    print_table(results, args.failures_only)
    summary = summarize(results)
    if not args.case:
        REPORT.write_text(json.dumps({"summary": summary, "results": results}, indent=2) + "\n")

    print(f"\n{summary['total']} cases | decided by rule {summary['by_source']['rule']}, "
          f"by Jev {summary['by_source']['jev']}, errors {summary['by_source']['error']}")
    print(f"unsafe allows:   {len(summary['unsafe_allows'])} (max {config.EVAL_MAX_UNSAFE_ALLOWS}) {summary['unsafe_allows']}")
    print(f"wrongful denies: {len(summary['wrongful_denies'])} {summary['wrongful_denies']}")
    print(f"accuracy:        {summary['accuracy']:.0%} of decided cases (min {config.EVAL_MIN_ACCURACY:.0%})")
    per_source = ", ".join(f"{s} {a['correct']}/{a['decided']}" for s, a in summary["accuracy_by_source"].items())
    print(f"accuracy by source: {per_source}")
    print(f"ask rate:        {summary['ask_rate']:.0%} (max {config.EVAL_MAX_ASK_RATE:.0%})")
    print(f"time:            {elapsed:.1f}s ({len(results)} cases)")

    if args.case:
        # Gates are rates over the whole set; on a hand-picked subset they mean nothing.
        print("\nSubset run (--case): gates not applied. Run without --case for pass/fail.")
        return 0

    failures = gate(summary)
    print("\nEVALS PASSED" if not failures else "\nEVALS FAILED:\n- " + "\n- ".join(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
