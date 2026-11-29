# Style guide

How code in this repo should read. This file is the single source of the rules. Two skills apply it: `dev-style` when writing code, and `style-review` when the PR reviewer scores it. Neither skill has rules of its own, so writing and reviewing can't drift apart. **Edit this file to match your taste.**

## Principles

1. **Say it once, plainly.** The shortest code a reader understands at first glance wins. No cleverness, no ceremony.
2. **Trust your inputs at the boundary you own.** Validate where data enters (CLI args, HTTP, files, other services). Inside the program, don't re-check what is already guaranteed.
3. **Let errors surface.** Catch an exception only where you can do something useful about it. Never swallow one to make code "safe".
4. **Match the code around you.** Naming, structure and idioms follow the existing file, even if you'd do it differently from scratch.
5. **The diff does what the spec asks and nothing else.** No drive-by refactors, no speculative features, no "while I was here".
6. **One path, no fallbacks.** Each thing is done one way. If it fails, it fails loudly: a crash or a red CI check is better than a quiet second path that never gets tested. A fallback is allowed only where failing loudly would be unsafe (a security check must fail closed, not open), and it gets a comment saying so.

## Slop: what to avoid

These are the patterns that make code read as machine-written. Each one costs style points in review.

| Slop | Instead |
|---|---|
| Defensive checks for things that can't happen (`if x is not None` after `x` was just assigned) | Delete the check |
| Defaults for values that are always there (`d.get("k", 0)` on a schema-required field, `${VAR:-x}`, jq `// "none"`) | Index it directly and let a missing value fail |
| A second way of doing the same thing "in case" (backup provider, try A then B, a schedule *and* a trigger, "if the tool isn't installed, skip") | Pick one way |
| Retry loops around calls that run once and can just be re-run | Call once; a failure is visible |
| Swallowed failures in scripts (`\|\| true`, `2>/dev/null`, `except: pass`) | Let the step fail |
| On/off switches and options nobody asked for | Hard-code the one behaviour; add the option when someone needs it |
| `try/except Exception` that logs and continues, or re-raises unchanged | Let it raise, or catch the specific error you handle |
| Nested `if`/`else` ladders | Early returns, a dict lookup, or one boolean expression |
| Comments that narrate the code (`# increment counter`) | Comment *why*, only when it isn't obvious |
| Helper functions, classes or config used exactly once, "for flexibility" | Inline it until there's a second caller |
| Re-implementing the standard library (manual loops for `any`, `sum`, `sorted`, `pathlib`, `json`) | Use the library |
| Long docstrings repeating the signature | One line saying what it's for, or nothing |
| Unused parameters, variables, imports, or `else: pass` | Delete them |
| Wrapping values in variables only to return them (`result = f(); return result`) | `return f()` |
| Logging/printing on every step | Log what an operator would act on |
| Several near-identical blocks | A loop or one parameterised function |

## Example

Slop:

```python
def get_user_name(user):
    # Check if user is valid
    if user is not None:
        if "name" in user:
            name = user["name"]
            if name is not None and name != "":
                return name
            else:
                return "Unknown"
        else:
            return "Unknown"
    else:
        return "Unknown"
```

This repo's style:

```python
def user_name(user: dict) -> str:
    return user.get("name") or "Unknown"
```

## Tests

- Test behaviour from the spec's acceptance criteria, not implementation details.
- One behaviour per test, named for what it proves (`test_unknown_id_is_an_error`).
- Fakes over mocks; never call paid or networked services from unit tests.
