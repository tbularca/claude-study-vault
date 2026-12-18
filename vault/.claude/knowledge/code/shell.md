# Shell checklist

## Reference

ShellCheck wiki (https://www.shellcheck.net/wiki/, cite the `SCxxxx` code), the bash manual (`man bash`, `help set`), POSIX for `#!/bin/sh` scripts. A `#!/bin/sh` script runs under dash on Debian: no bash-only syntax (`[[ ]]`, arrays, `local -n`).

## Check

```bash
shfmt -i 4 -ci -bn -sr -d script.sh   # layout diff per code.md; -w to apply
bash -n script.sh        # syntax only (dash -n for /bin/sh scripts)
```

Then run it on a copy of its input in `<scratchpad>/<task>/`, twice, and once with a failing step. Not installed here: `shellcheck` (review against the ShellCheck wiki by hand).

## Style

Adapted from an earlier public Claude setup, `rules/shell-style.md`.

- In `case`, each pattern and each instruction on its own line; never compact a clause to one line.
- One empty line after a closing `}` before the next statement or comment.
- Every file ends with a newline.

## Critical

- **Unquoted expansions** (SC2086): `$var`, `$(cmd)` undergo word splitting and globbing. Quote them: `"$var"`.
- `rm -rf "$dir/"*` or similar with a variable that can be empty or unset.
- Input or file names passed to `eval` or built into a command string.
- **A guard that needs a writable temp file fails open.** When a check decides whether to destroy data (`mkfs`, `dd`, `rm`), do not route its input through a temp file or a here-doc: bash implements here-docs with a temp file, so an unwritable `/tmp` returns the same value as "check failed". Capture the output in a variable.
- **`>` creates the file before the writer can fail.** The shell opens the target with truncate before running the command, so a write that fails half-way leaves a zero-byte file. Every failure branch must remove what it may have created, especially where the file's existence is the signal (marker, lock, stamp files).

## Warnings

- **`set -e` is not error handling.** It is ignored inside a function called from an `if` condition and for every command of an `&&`/`||` list except the last (tested: `if f; then` lets `false` inside `f` pass). Check the status of the commands that matter explicitly.
- Pipelines hide failures: without `set -o pipefail`, `false | true` succeeds (tested). With it, the status is the last command to exit non-zero.
- **A command string for tmux goes through `/bin/sh -c`**, which is dash on Debian (`man tmux`, "shell-command arguments are sh(1) commands"). bash's `printf %q` can emit `$'...'` quoting (`$'a\nb'` for a newline, tested), and dash 0.5.12 reads `$'x'` as a literal `$x` (tested). Pass the command as separate arguments instead: `new-window`, `new-session`, `split-window`, `respawn-window` and `respawn-pane` then run it directly, without a shell (same man page section); or use `bash -c 'script' arg0 "$@"`.
- `cd dir` without `|| exit`; `for f in $(ls)` (SC2045, use a glob); `read` without `-r` (SC2162, mangles backslashes).
- `[ $a = $b ]` with unquoted operands; `==` inside `[ ]` in a `sh` script (dash: "unexpected operator", tested).
- Exit codes not propagated: a script that prints an error but exits 0.
- **awk and sed add a final newline.** A file whose last line has no newline (pdftotext output ends in a form feed) comes out one byte longer from `awk 'NR > n'`. Use `tail -n +N` when the bytes feed a checksum or a comparison (tested 2026-12-09: 34 of 509 saved pages changed hash).

## Suggestions

- `"$@"` to forward arguments, never `$*`.
- `command -v tool` to test for a dependency, with a clear error message.
- `local` for function variables in bash.
