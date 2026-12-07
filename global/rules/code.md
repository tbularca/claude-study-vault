# Code

Code you write must be readable and editable by a human later, without Claude.

**Scope**: every piece of code you write or change, in any language and any place: scripts, plugins (e.g. the vault's `.obsidian/plugins/obsidian-interface-tweaks/`), project repos, code in notes.

- **Language checklists:** follow `<vault>/.claude/knowledge/code/conduct.md` and the checklist it names for each language. They set correctness and check commands; this file adds readability on top.
- **Header:** every file starts with a comment or docstring saying what it does, how to run it (one usage example), what it reads and writes, and what it needs installed.
- **Comments say why, not what.** Comment each function's purpose, every non-obvious step, every workaround (with the reason) and every value that is not self-explanatory. No comment that only restates the line below it.
- **English only**: code written for Claude's own use (scripts, check files, generators, hooks, plugins) is English throughout: identifiers, comments, docstrings, option names, printed messages and new file names. Another language appears only as data: words a script searches for, or text it writes into a file in that language. Existing code is converted only in a task the owner starts, and renaming a file is asked first; a readability rewrite keeps the printed text unchanged (Proof of no change).
- **Names carry meaning:** descriptive variable and function names; single letters only for loop indices and math formulas; named constants, not magic numbers or paths buried in code.
- **Layout:** consistent indentation with spaces, never mixed with tabs (tabs only where the format requires them); one statement per line, no `;` chains; a blank line between logical blocks; spacing per the language's standard; comment-only lines wrap at ~70 characters, code lines at ~100. Python: format with `black` (installed 2026-11-09). Shell: format with `shfmt -i 4 -ci -bn -sr` (installed 2026-11-11).
- **Plain over clever:** short functions with one job each, straightforward control flow, no dense one-liners where a few clear lines do.
- **Compound assignment**: `x += y`, never `x = x + y`; `-=`, `*=` alike.
- **No repeated work**: what can be computed once (a scan, a lookup, a file read) is not redone per item or per event; cache it or debounce the trigger.
- **Proof of no change:** when existing code is rewritten for readability, its output before and after is compared on real input by running both versions; layout-only changes may be proven by comparing syntax trees instead. Old versions and test inputs for a before/after proof live in the scratchpad (a fake project copy there when the script needs its folder layout), never next to the code in the project.
- Existing code is not rewritten to meet this rule unless the owner asks (`shell-and-permissions.md`, "Leave existing code as it is"); it applies to new code and the parts a task changes.
