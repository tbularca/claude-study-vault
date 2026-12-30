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
- **System `python3` has no PyYAML**: a `.verificare/` script that a hook or `verifica_schimbate.py` runs under system `python3` (`note_check.py`, for one) does not import `yaml` or `config_lib.py`. Copy the helper it needs, with a comment naming the original.

## Suggestions

- Match the existing script's style. Type hints on public functions when the codebase uses them; do not add them wholesale to scripts that don't.
- Comprehensions over manual append loops; `"".join()` over `+=` in a loop; `Enum` or named constants over magic numbers.
- `from module import *`, unused imports, debug `print` left in library code (CLI output via `print` is fine).

## Known bad patterns

- A regex searched over long lines with unbounded repeats (`*`, `+`) where the match can still fail afterwards: every start rescans the line. Bound them (`{0,200}`) and time the pattern on 80,000 characters of its own prefix, in CPU time.
- Claude Code transcripts: counting every record. `api-request-blob` records repeat tool calls, so count only `assistant` and `user` records; a message typed while Claude works is an `attachment` of type `queued_command`, not a `user` record.
- A check that finds secrets prints them by another route: context snippets, file names and URLs in its other messages are masked too, and its self-test searches the whole output for the planted value.
- A pattern that finds secrets, tested only with the value at the end of a line. Test it inside backticks, quotes, an HTML tag and a URL query as well.
- A safety check tested only while its commands work. Make each git command it runs fail in turn: every failure must be reported as a problem.
- A check before a push that resolves `HEAD` twice, once to scan and once to push: a commit made in between goes out unscanned. Push the scanned hash.
- A script that finishes in several remote steps (tag, then release), tested only with the first step failing. Make each step fail in turn, change the source in between, then rerun: the rest must come from what the first step published, not from the newest state.
- A test value that another branch of the changed pattern also matches. Undo each changed part alone: the self-test must fail every time.

```python
subprocess.run(f"grep {pattern} {path}", shell=True)   # BAD: injection
subprocess.run(["grep", pattern, path], check=True)    # GOOD

def add(item, seen=[]):     # BAD: one list shared by every call
def add(item, seen=None):   # GOOD
    seen = [] if seen is None else seen

# BAD: git quotes non-ASCII paths ("not\304\203.md", core.quotePath), so a
# later `git show rev:path` fails on them; an ignored failure skips the file
paths = run(["git", "diff-tree", "--name-only", "-r", rev]).stdout.split("\n")
# GOOD: raw paths, and the return code of every git call that feeds a check is
# checked: a safety check fails closed on an input it cannot read
paths = run(["git", "diff-tree", "-z", "--name-only", "-r", rev]).stdout.split("\0")

# BAD: a write error at close() escapes the with block and leaves the .tmp
with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as tmp:
    tmp.write(text)
os.replace(tmp.name, target)
# GOOD: one try covers write, close and replace; the temp file goes on failure
tmp = tempfile.NamedTemporaryFile("w", dir=folder, delete=False)
try:
    with tmp:
        tmp.write(text)
    os.replace(tmp.name, target)
except OSError:
    Path(tmp.name).unlink(missing_ok=True)
    raise

# BAD: a Markdown link scanner reads inline code as text, so a wikilink
# quoted in backticks (an example, not rendered as a link) counts as one
links = re.findall(r"\[\[([^]|#]+)", text)
# GOOD: strip `...` spans first, unless the code is what you search for
links = re.findall(r"\[\[([^]|#]+)", re.sub(r"`[^`\n]*`", "", text))
```

A YAML value with ` #` in it is cut there: an unquoted ` #` starts a comment, so `description: Ticket #37 spec` loads as `Ticket`. Quote such values when writing frontmatter, and expect cut text when a script reads unquoted ones.
