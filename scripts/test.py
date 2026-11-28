#!/usr/bin/env python3
"""Everything CI runs: unit tests, then the evals against recorded Jev answers."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    ("unit tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]),
    ("evals (replay)", [sys.executable, "-m", "evals.run", "--backend", "replay"]),
]


def main():
    failed = []
    for name, cmd in STEPS:
        print(f"\n== {name} ==", flush=True)
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            failed.append(name)
    print("\nAll checks passed." if not failed else f"\nFailed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
