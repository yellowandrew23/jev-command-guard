---
name: style-review
description: Score a code change against the repo's STYLE.md and list the "slop" in it (needless defensive code, fallbacks, nested conditionals, narrating comments, one-use abstractions, swallowed errors). Use when reviewing a PR or diff for style, or when asked how much slop a change has. Its counterpart, dev-style, applies the same STYLE.md while writing.
---

# Style review (the slop meter)

You are judging **how the changed code reads**, not whether it works. Correctness, bugs and security are a separate review. `STYLE.md` holds the rules; the `dev-style` skill applies the same file while code is written. So judge only against `STYLE.md`, never against your own taste.

## Steps

1. Read `STYLE.md` at the repo root.
2. Look only at lines this change adds or modifies (`gh pr diff <n>` or `git diff`). Pre-existing code is out of scope, unless the change copies its bad patterns.
3. Read enough surrounding code to know the local conventions (principle 4).
4. Go down the slop table row by row. For each instance in the changed lines, record:
   - `file`, plus the line if you know it
   - `issue`: what the slop is, named after its row in the table
   - `suggestion`: the plainer version, in one line
5. Check principle 6 on its own: every fallback, default, retry, alternative path or swallowed failure in the change is a finding, **unless** it guards a failure that would otherwise be unsafe *and* has a comment saying so.
6. Give a `style_score` from 0 to 10. Score what you see; the pass mark is set by the pipeline, not here:

| Score | Meaning |
|---|---|
| 10 | Reads as if the STYLE.md author wrote it. Nothing to change. |
| 8–9 | One or two small things a reviewer might mention and still approve. |
| 7 | Noticeable slop, but contained: a few lines to tidy. |
| 4–6 | Would ask for a rewrite of parts: slop patterns repeat, or an abstraction or fallback isn't earned. |
| 0–3 | Mostly slop: the change is several times longer than it needs to be. |

## Calibration

- **Count instances, not categories.** Five narrating comments are five findings.
- **Tests count too**, but judge them against STYLE.md's Tests section, not against production-code rules.
- **Don't invent slop.** Validating input at a real boundary (user input, network, file parsing) is principle 2 working, not slop.
- **Size is not slop.** A long change that is all necessary code can still score 10.
- A change with no code (docs or data only) scores 10 with no findings.
