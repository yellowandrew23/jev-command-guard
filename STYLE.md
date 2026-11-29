# Style guide

How code in this repo should read. The PR reviewer scores every change against this file (see `.claude/skills/style-review/`), and agents follow it when they write code. **Edit it to match your taste**: the reviewer judges against what's written here, not against its own preferences.

## Principles

1. **Say it once, plainly.** The shortest code a reader understands at first glance wins. No cleverness, no ceremony.
2. **Trust your inputs at the boundary you own.** Validate where data enters (CLI args, HTTP, files, other services). Inside the program, don't re-check what is already guaranteed.
3. **Let errors surface.** Catch an exception only where you can do something useful about it. Never swallow one to make code "safe".
4. **Match the code around you.** Naming, structure and idioms follow the existing file, even if you'd do it differently from scratch.
5. **The diff does what the spec asks and nothing else.** No drive-by refactors, no speculative features, no "while I was here".

## Slop: what to avoid

These are the patterns that make code read as machine-written. Each one costs style points in review.

| Slop | Instead |
|---|---|
| Defensive checks for things that can't happen (`if x is not None` after `x` was just assigned) | Delete the check |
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
