---
name: dev-style
description: Write code in this repo's style (STYLE.md): plain, no slop, no fallbacks. Use whenever writing or changing code here, including as the build or fix agent. Its counterpart, style-review, scores the result against the same STYLE.md.
---

# Write code in the repo's style

`STYLE.md` holds the rules; this skill is how to apply them while writing. The PR reviewer scores your change against the same file with the `style-review` skill, and blocks anything under the repo's `MIN_STYLE_SCORE` (in `.github/workflows/pr-pipeline.yml`). Aim for 10.

## Before writing

1. Read `STYLE.md`.
2. Read the code you're about to change, and enough around it to copy its conventions: naming, structure, error handling, test layout.

## While writing

Write the version a reviewer wouldn't trim:
- the straight-line version first: early returns, no nesting you can avoid
- one way of doing each thing: no defaults for values that are always there, no "in case" branches, no retries, no `|| true`
- no helper, class or option until there's a second caller or someone has asked for it
- comments only for *why*, never for *what*

## Before finishing

Review your own diff the way `style-review` will (`git diff`):
1. Go down `STYLE.md`'s slop table row by row and look for each pattern in the lines you added.
2. For each one you find, apply the "Instead" column.
3. Give the diff a score with the rubric in `.claude/skills/style-review/SKILL.md`. If it's under 10, fix it and look again.

Then run the tests.
