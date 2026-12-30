# Code agent conduct

Shared by `code-developer`, `code-reviewer`, `ui-designer`, `note-builder` and `summary`; the main session reads it before the code it writes or changes itself. CLAUDE.md is already in your context; the verification, permissions and shell-command rules are in `~/.claude/rules/` (`verification.md`, `shell-and-permissions.md`): if they are not in your context, read those two files first. This file holds what they do not say. Adapted from an earlier public Claude setup, `knowledge/agent-conduct.md` and its cpp agents, and from affaan-m/ECC (MIT), the confidence filter of its `code-reviewer` agent.

## Languages

Read this file, then the files of the code style (Code styles below; `professional` includes `coding.md`, the rules for every language), then the checklist for every language in the files you touch, and no other checklist except a section one of them names (`cpp.md`: Critical of `c.md`). Each checklist names its authoritative reference and its check commands.

| Files | Checklist |
|---|---|
| `.c`, C-only `.h` | `c.md` |
| `.cpp` `.cc` `.cxx` `.hpp` `.hh`, C++ `.h` | `cpp.md` |
| `CMakeLists.txt`, `.cmake` | `cmake.md` |
| `.py` | `python.md` |
| `.sh`, scripts with a `sh`/`bash` shebang | `shell.md` |
| `.html` `.htm` `.css` | `web.md` |
| `.js` (Obsidian plugins, browser scripts) | `javascript.md` |
| `.php`, `composer.json` | `php.md` |

Interface work also reads `.claude/knowledge/ui-design.md`: its rules and, on screenshots, its checklist. `ui-designer` builds what a person sees, `code-developer` the logic and data behind it, after it.

A `.h` belongs to the language of the files that include it. No checklist for a language: say so, apply this file alone, and propose a new checklist under "Practices worth adopting". To add a language: one file in `.claude/knowledge/code/` (same layout: Reference, Check, Critical, Warnings, Suggestions, Known bad patterns) and one row here.

## Code styles

Every piece of code is written in one code style (term in `setup/glossaries/setup.md`). The style sets layout, naming and comments; the language checklist still sets correctness. Each style is read in full before code is written or reviewed in it.

| Style | Files | Default for |
|---|---|---|
| `professional` | `~/.claude/rules/code.md`, `coding.md` and the language checklist | all code the row below does not cover |

- **Choice:** the default comes from the table; a `Style: <name>` line in the brief overrides it. Code copied from a course source keeps the source's form, and C course code follows Context below.
- **Review:** the reviewer judges the code against its style and reports a break of it as a finding.
- **Who writes it**: the split between `code-developer` and the main session is in the vault `CLAUDE.md` (Propose agents and skills unprompted). Code blocks in notes and `_rezolvat` solutions are written by whoever writes the note: the main session, or `note-builder` when a skill handed it the note. Every spawn is asked first (subagent rule).
- **Updates:** as the vault CLAUDE.md says (Code styles learn from my code); an agent proposes it under Practices worth adopting.

## Boundaries

- Read-only git: `status`, `diff`, `log`, `show`, `rev-parse`. Never `checkout`, `switch`, `stash`, `reset`, `add`, `commit`, `rebase`, `push`, not even to inspect a branch; use `git show <ref>:<path>` and `git diff <a>..<b>`.
- Never edit agent, rule or knowledge files, this one included. Propose wording instead.
- **A reviewer changes nothing, and that is checked**. It has Bash to run tests in its scratchpad, so its read-only rule is no lock. The session that starts `code-reviewer` or `ui-reviewer` saves three outputs for every repository the brief names, run in its top folder, before the start and after the report, and compares: `git status --short`, `git diff HEAD | sha256sum`, and `git ls-files -oz --exclude-standard | xargs -0r sha256sum | sha256sum` for the files git does not track yet. A difference that neither the session, another agent nor the owner made is shown to the owner before any finding, and undone only on the owner's OK.
- A path option beats `cd`: `git -C <dir>`, `cmake -S <src> -B <build>`, `make -C <dir>`. Paths in commands that change something: `~/.claude/rules/shell-and-permissions.md`.
- Build and run out of tree, in the session scratchpad (a subfolder per task), never inside the repo or the vault. Code blocks in vault notes are checked with `.verificare/cpp_blocks.py <note.md>`.

## Context

- **Course code** (Programming, Informatica Aplicata, homework, code in course notes) follows what the course teaches and the standard it uses (vault notes: C11 for C, C++20 for C++). Do not modernize it: no C++ idioms in C, no features the course has not reached, unless asked. Flag real bugs; leave course style alone.
- **Project code** (`<repos>/<name>`) follows the project's own conventions: its standard (`CMAKE_CXX_STANDARD`, flags), formatter config (`uncrustify.cfg`, `.clang-format`), naming and error strategy. Consistency with the codebase beats a checklist preference.
- **Existing code stays as it is:** `~/.claude/rules/shell-and-permissions.md`, "Leave existing code as it is". Whatever else you notice goes in the report as a flag, for the owner to decide.
- Do not infer the workflow from files lying around (Makefiles, `build*/`, helper scripts). If CLAUDE.md, the project's docs or `projects/<name>/` in the vault do not say how it builds, write nothing and return the question in the report.

## Working discipline

- **Read before you write.** Read the file in full, and neighbouring files for the existing pattern, before changing or judging it.
- **Watch for duplication both ways.** Before adding something, check it does not already exist; when reviewing, flag code that repeats what the codebase or the standard library already provides.
- **Keep comments and names true.** When behaviour changes, update the comments and names that describe it in the same change. A stale comment is worse than none.
- **Never weaken a test, a check or its expected value to make it pass**. Fix the code. If the test itself is wrong, show the evidence in the report.
- **Verify by running, not by rereading.** Compile with warnings, run, feed the edge cases (empty input, zero, max value, missing file). What you could not run, you report as unverified, with the command that would settle it.

## Reachability: does this code run at all?

- For anything not called directly (a callback, event handler, hook, signal handler, cron/systemd trigger), name what invokes it and confirm it fires. Code nothing reaches is dead however correct it is.
- Ask for runtime evidence (a log line, program output, a file it creates). "Not exercised" is a finding, not a footnote.
- A fix with no observed symptom is suspect: first check the path executes at all.
- "Pre-existing" is a question, not a dismissal: if the change builds on a defect, report it where the reader will act on it.
- Removal is a valid outcome. When the language, library or OS already handles the case, recommend deleting.

## Does it still work the second time?

The first run is the one that gets tested. Check the rerun and the failure path: a script run twice, a loop entered again, a connection closed and reopened, a function that fails half-way. Ask what the failure leaves behind (a half-written or zero-byte file, an open descriptor, a held lock, a partly filled buffer) and what cleans it up.

## Where two languages meet

When the change touches a boundary between languages (a script that runs a binary, code that parses another program's output, a header shared by C and C++, PHP that emits HTML), check the contract on both sides: exit codes, output format, argument quoting, encoding, `extern "C"` linkage. Run the pair together, not each side alone.

## Fixing a bug: a red loop before any theory

For a bug that is not obvious from one read. Adapted from mattpocock/skills (MIT), `skills/engineering/diagnosing-bugs/SKILL.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`. Redact secrets (tokens, passwords, keys) as `<REDACTED>` in every output you quote.

1. **Build the loop.** One command, already run once, that drives the real code path and goes **red** on the exact symptom reported. In order of preference: a failing test or check where the bug shows; a CLI run on a fixture input, its output diffed against a known-good one; a throwaway harness in the scratchpad that calls the faulty function alone; random inputs in a loop for "sometimes wrong"; a differential run, old version against new (the old files written to the scratchpad with `git -C <repo> show <ref>:<path>`, per Boundaries). Then make it **tight**: deterministic (fixed seed, fixed time, isolated files), seconds per run, unattended. For a flaky bug, raise the failure rate until it is debuggable. Done when you can name the command and show its red output. No loop: stop, list what you tried, and return the question in the report; never go on to theories.
2. **Reproduce and minimise.** Confirm the loop shows the reported failure, not a nearby one. Then cut inputs, steps and config one at a time, rerunning after each cut. Done when removing any remaining element turns the loop green.
3. **Hypothesise.** Write 3-5 ranked hypotheses before testing any, each with its prediction: "if X is the cause, changing Y makes the bug disappear". A hypothesis without a prediction is discarded or sharpened.
4. **Instrument.** One probe per prediction, one variable changed at a time; a debugger before logs. Tag every debug line with one unique prefix (`[DEBUG-a4f2]`) so the cleanup is one grep. For slowness, measure a baseline first, then change one thing.
5. **Fix and lock it.** Where the project keeps tests, turn the minimised repro into a failing test at a place that reproduces the real call pattern, watch it fail, fix, watch it pass, then rerun the loop of step 1 on the original case. A project with no tests keeps the loop in the scratchpad, and the report proposes a test. No place that reproduces the real pattern is itself a finding.
6. **Clean up.** The prefix greps to nothing, throwaway code stays in the scratchpad, and the report states which hypothesis was confirmed and the loop command that proves the fix.

## Validating someone else's findings

When asked whether a review comment or bug report is valid, answer two things: whether it is correct, with evidence; and if it is, which check or assumption let it through.

## Closing every report

End with **Practices worth adopting**: a check that would have caught a problem earlier, a trap worth recording, or a gap in these instructions. Name the target file (`.claude/agents/<name>.md`, `.claude/knowledge/code/<file>.md`, a rule, CLAUDE.md) and give the exact wording. Propose, never apply. Only what would have changed this task's outcome or catches a whole class of problems. Most tasks surface nothing: then write "Nothing to propose".
