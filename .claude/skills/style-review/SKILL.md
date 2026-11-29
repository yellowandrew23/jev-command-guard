---
name: style-review
description: Score a code change against the repo's STYLE.md and list the "slop" in it (needless defensive code, nested conditionals, narrating comments, one-use abstractions, swallowed errors). Use when reviewing a PR or diff for style, or when asked how much slop a change has.
---

# Style review (the slop meter)

You are judging **how the changed code reads**, not whether it works. Correctness, bugs and security are a separate review.

## Steps

1. Read `STYLE.md` at the repo root. It is the standard. If it disagrees with your own taste, `STYLE.md` wins.
2. Look only at lines this change adds or modifies (`gh pr diff <n>` or `git diff`). Pre-existing code is out of scope, unless the change copies its bad patterns.
3. Read enough surrounding code to know the local conventions (principle 4).
4. For each slop instance, record:
   - `file`, plus the line if you know it
   - `issue`: what the slop is, named after the row in STYLE.md's table where one fits
   - `suggestion`: the shorter or plainer version, in one line
5. Give a `style_score` from 0 to 10:

| Score | Meaning |
|---|---|
| 10 | Reads as if the STYLE.md author wrote it. Nothing to change. |
| 8–9 | One or two small things a reviewer might mention and still approve. |
| 7 | Noticeable slop, but contained: a few lines to tidy. The lowest passing score. |
| 4–6 | Would ask for a rewrite of parts: patterns from the slop table repeat, or an abstraction isn't earned. |
| 0–3 | Mostly slop: the change is several times longer than it needs to be. |

## Calibration

- **Count instances, not categories.** Five narrating comments are five findings.
- **Tests count too**, but judge them against STYLE.md's Tests section, not against production-code rules.
- **Don't invent slop.** A guard clause at a real boundary (user input, network, file parsing) is principle 2 working, not slop.
- **Size is not slop.** A long change that is all necessary code can still score 10.
- If the change has no code (docs or data only), score 10 with no findings.
