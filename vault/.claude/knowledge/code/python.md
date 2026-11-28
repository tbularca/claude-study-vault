# Python checklist

## Reference

PEP 8 (https://peps.python.org/pep-0008/) and the Python docs (https://docs.python.org/3/). Cite the docs page for library behaviour.

## Check

```bash
python3 -m py_compile file.py      # syntax only
python3 -I file.py <args>          # run; -I when it reads untrusted files
```

Run it on real input and the edge cases (empty file, missing file, no match). Vault scripts in `.verificare/`, `.figuri/`, `.surse/`, `.export/` have their own usage in their docstrings: run them the way their rule file says. Installed: `black` (layout per `~/.claude/rules/code.md`: `black --check -q file.py`, without `--check` to apply). Not installed here: `ruff`, `mypy`, `bandit`.

## Critical

- **Command injection:** `subprocess` with `shell=True` or a string built from input; pass a list of arguments.
- **Code execution:** `eval`/`exec` on input; `pickle` or `yaml.load` (non-safe loader) on untrusted data.
- **SQL injection:** f-strings or `%` in queries; use parameterized queries.
- **Path traversal:** a user-controlled path used without normalizing and rejecting `..`.
- **Bare `except:` / `except Exception: pass`:** catch the specific exception, log or re-raise.
- Hardcoded secrets.

## Warnings

- Files or resources opened without `with`.
- **Mutable default argument** (`def f(x=[])`): use `None` and create inside.
- `== None` instead of `is None`; `type(x) ==` instead of `isinstance`.
- Shared state across threads without a lock; mixing sync and async calls.
- Writing a file in place without a failure plan: a crash half-way leaves it truncated. Write to a temp file, then `os.replace(tmp, path)` (renames over the destination).
- Shadowing builtins (`list`, `dict`, `str`, `id`).

## Suggestions

- Match the existing script's style. Type hints on public functions when the codebase uses them; do not add them wholesale to scripts that don't.
- Comprehensions over manual append loops; `"".join()` over `+=` in a loop; `Enum` or named constants over magic numbers.
- Functions over ~50 lines, more than 5 parameters (a dataclass), nesting over 4 levels.
- `from module import *`, unused imports, debug `print` left in library code (CLI output via `print` is fine).

## Known bad patterns

```python
subprocess.run(f"grep {pattern} {path}", shell=True)   # BAD: injection
subprocess.run(["grep", pattern, path], check=True)    # GOOD

def add(item, seen=[]):     # BAD: one list shared by every call
def add(item, seen=None):   # GOOD
    seen = [] if seen is None else seen
```
