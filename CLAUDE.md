# jev-command-guard

Decides whether an AI agent may run a shell command: hard rules (`guard/rules.py`) first, then Jev (`guard/decide.py`), routed by probability thresholds in `guard/config.py`.

## Working rules

- Every change goes through a PR with a filled-in Spec and Acceptance criteria.
- Run `python3 scripts/test.py` before opening a PR.
- Python 3.9+, standard library only. Scripts are Python, not shell.
- The command being judged always goes in Jev's `state`, never in the question's instructions.
- Jev being unreachable routes to "ask" (the guard fails closed): the one deliberate fallback. Anything else unexpected fails loudly.
- If you change `guard/policy.md`, the request in `guard/decide.py`, `evals/cases.jsonl` or `config.MODEL`, the recordings are stale: say so in the PR so the owner re-records with `python3 -m evals.run --backend record`.
- Never edit `evals/recordings.json` by hand; it holds real Jev answers.
- When adding a hard rule, add both a test in `tests/test_rules.py` and an eval case.
- Write code with the `dev-style` skill, which applies `STYLE.md`; the reviewer scores every PR against the same file.
