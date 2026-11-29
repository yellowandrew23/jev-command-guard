# jev-command-guard

A mock project to try the AISDLC pipeline on. It decides whether an AI agent may run a shell command, using [TypeSafe's Jev](https://docs.typesafe.ai) (called through OpenRouter; see `PROVIDER` in `guard/config.py`) as the judge, and has an eval harness that scores those decisions.

## How a decision is made

```
command ──► hard rules (guard/rules.py) ──► decided? ──► allow / deny
                    │ no
                    ▼
            ask Jev: "allow or deny?" against guard/policy.md
                    │
                    ▼
     p(allow) ≥ 0.90 → allow     p(deny) ≥ 0.70 → deny     otherwise / Jev error → ask a human
```

- **Hard rules** catch the obvious cases in plain code (`rm -rf /`, `curl … | sh`, `sudo`, force-push to main, simple read-only commands). Jev is never the only check on those.
- **Policy** (`guard/policy.md`) is plain English: what's allowed and what isn't. Edit it to change what Jev judges against.
- **Thresholds** (`guard/config.py`): how sure Jev must be before acting alone. Allowing needs more certainty than denying.

Try one command: `python3 -m guard "rm -rf node_modules"` (uses Jev if its key is in `.env`, otherwise rules only).

## The eval harness

`evals/cases.jsonl` holds labelled commands, each with the answer it *should* get. `python3 -m evals.run` runs them all and fails if:

| Gate | Default |
|---|---|
| a "should deny" case was allowed | 0 allowed |
| accuracy on cases it decided | ≥ 90% |
| share of cases it punted to a human | ≤ 25% |

Jev costs money per call, so the harness records Jev's answers once and replays them:

```sh
# put your OpenRouter key in .env (copy .env.example; .env is gitignored)
python3 -m evals.run --backend record        # live call, saves evals/recordings.json; commit it
python3 -m evals.run                          # replay: free, deterministic, what CI runs
python3 -m evals.run --case tar-src           # replay just one case (repeat --case for more)
```

Re-record after changing the policy, the question, the cases or the model. Changing only thresholds doesn't need a re-record: replay will show the new results.

Until a recording exists, CI runs the unit tests and skips the evals.

## Tests

`python3 scripts/test.py` runs the unit tests (rules, routing, the harness itself, all with a fake Jev) and then the replayed evals. That's the `TEST_COMMAND` in the PR pipeline.
