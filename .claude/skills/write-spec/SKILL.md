---
name: write-spec
description: Turn a feature idea into a GitHub issue in the AISDLC spec format (Spec, Acceptance criteria, Out of scope) so the build agent can pick it up. Use when the user describes a feature, bug or change they want built, or says "make an issue / spec for ...".
---

# Write a spec issue

The issue you write is the **only** thing the build agent sees. The reviewer then grades the agent's PR against these acceptance criteria. Vague specs produce vague code that fails review.

## 1. Find the repo

Use the repo the user names. Otherwise use the current directory's GitHub remote (`gh repo view --json nameWithOwner -q .nameWithOwner`). If neither is clear, ask.

## 2. Understand the request

Read the relevant code if you can, so the spec names real files and functions. Ask the user at most three questions, and only ones whose answer changes what gets built. Don't ask about details the implementer can decide.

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
gh issue create --repo OWNER/REPO --title "..." --body-file /tmp/spec.md --label agent-ready
```

The `agent-ready` label starts the build agent straight away. If the user wants to look again first, leave the label off and tell them to add it when they're ready.

If there's no `gh` or GitHub tool in this environment (for example, in a plain chat), give the user the finished title and body to paste into a new issue, and remind them to add the `agent-ready` label.
