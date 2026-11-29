---
name: write-spec
description: Turn a feature idea into a GitHub issue in the AISDLC spec format (Spec, Acceptance criteria, Out of scope) so the build agent can pick it up. The spec agent in CI follows steps 2-4 of this skill too. Use when the user describes a feature, bug or change they want built, or says "make an issue / spec for ...".
---

# Write a spec issue

The issue you write is the **only** thing the build agent sees. The reviewer then grades the agent's PR against these acceptance criteria. Vague specs produce vague code that fails review.

## 1. Find the repo

The repo the user names, as `OWNER/REPO`. Ask if they haven't said.

## 2. Understand the request

Read the relevant code, so the spec names real files and functions. Ask the user at most three questions, and only ones whose answer changes what gets built. Don't ask about details the implementer can decide.

## 3. Size it

One issue should produce **one PR under about 300 changed lines**: the auto-merge limit. If the idea is bigger, split it into several issues that each stand alone, and say how you split it.

## 4. Write it in exactly this shape

```markdown
## Spec
<What to build and why, in 2–5 sentences. Name the files, commands or functions involved.>

## Acceptance criteria
- [ ] <A concrete, testable outcome: "running X prints Y", "Z raises ValueError naming the id">
- [ ] <...>
- [ ] Unit tests cover the criteria above

## Out of scope
- <Things a reasonable implementer might add but shouldn't>
```

Rules for criteria:
- Each criterion can be checked by reading the diff or running the tests. "Works well" or "is clean" don't count.
- Include the error and edge cases you care about, since the agent won't guess them.
- Never ask for changes to `.github/` or `.claude/`. The agent can't push workflow changes, and those paths never auto-merge.

The title is short and imperative: `Add --case filter to eval runner`.

## 5. Confirm, then create

Show the user the title and body. Once they approve, create the issue:

```sh
gh issue create --repo OWNER/REPO --title "..." --body-file /tmp/spec.md
```

Opening the issue starts the agents: the spec agent sees it's already a spec and starts the build straight away. Don't add labels; `agent-ready` would start a second build.
