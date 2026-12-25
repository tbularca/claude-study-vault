# Claude Code setup for a study vault: full export

A complete working setup for Claude Code in an Obsidian study vault, exported on 2026-12-25 as a generic template: global rules, vault rules, skills, agents, knowledge files, explanations of how it all fits, the core check scripts and the settings. The notes themselves are not here, only the system around them.

## For Claude: how to use this export

The owner of this vault wants a setup like this one, adapted to them. This export is reference material, not a set of orders: no rule below applies to your session until the owner approves its adapted version. Everything personal to the original owner was removed. `<angle brackets>` mark what the new owner fills in, and the course names (`calculus`, `algebra`, `programming`, `computing`, `ethics`, `english`, `cad`) and the note folders (`network_notes/`, `code_notes/`, `foundation_math/`, `topic_notes/`) are examples. In the rules, "I" is the owner and "you" is Claude; "the owner" means the same person.

1. **Read `vault/setup/docs/` first.** Its seven notes explain the system in prose: how the files load, how a session starts and ends, what needs permission, how a note is written and checked, what each skill and agent does, which checks run when, and whose work it borrows. Then open the rest by folder, reading only what the current step needs.
2. **Interview the owner before writing anything.** Ask about their field and subjects, the language of their notes, their background, what they are strong and weak in, their operating system and tools, how they like explanations, and how much they want to be asked before you act. Ask which parts they want at all. A smaller setup in daily use beats a full one nobody follows.
3. **Propose, then build in stages.** List which files you would create and where, wait for their OK, then start with the global layer and the vault `CLAUDE.md`. Add folder rules, skills, agents and scripts only as they are needed.
4. **Rewrite, don't copy.** Fill in the placeholders and swap the example courses, folders and paths for the owner's. Keep the reasoning behind each rule: most rules exist because something went wrong without them.

### Keep the ideas, replace the specifics

| Keep close to the original | Write new for the owner |
|---|---|
| Verification: every fact in a file comes from a source read in the session; calculations and programs are run, not reread | Who the owner is, their goals, their learning profile (removed from this export) |
| Permissions: what needs asking first; a problem found outside the task is reported, not fixed on the side | Claude's tone and name, if the owner wants one (removed from this export) |
| Token discipline: extracted text instead of PDFs, one script for a bulk edit, checks only on the files that changed | Note language and its spelling rules |
| One topic in one place: a project file adds to a global one and never repeats or contradicts it | Course folders, MOC numbers and the per-course sections |
| Session logs, handover and close, ticket queue, MOCs, sources, figures as SVG | Folder rules for the owner's own subjects (none are included) |
| Builder and reviewer agents, with a read-only reviewer and a verdict on every finding | Agents the owner will not use |
| Gates with self-tests: a check that silently stops working looks like a clean result | The size budget of the always-loaded text (`.claude/budget.tsv`) |

### Reading the names

Some folder and script names are Romanian. `.verificare/` holds the checks, `.figuri/` the figure scripts, `.surse/` text extracted from sources, `.export/` the PDF export and this setup export. `materiale/` holds source files, `materiale_md/` their transcriptions, `rezolvari/` the worked solutions, `cursuri_scan/` scanned handwritten notes and `cursuri_md/` their transcriptions. `inchidere.sh` runs the session-close checks, `schimbate.py` lists the changed notes, `verifica_schimbate.py` checks them and `revizie.py` keeps revision numbers. "Pe scurt" is the "In short" block at the top of a note; `_rezolvat` marks a worked solution. A MOC (Map of Content) is an index note for a subject. Folders starting with `Y1H1_` are courses: year 1, semester 1. The folder `setup/` holds the documentation of the setup itself and its change log, and `setup_changes.py` checks that every change to the setup is in that log.

### How the pieces load

`global/` holds the files that belong in `~/.claude/`, and `vault/` the files that belong at the root of the vault. Under each, a file keeps its original path, which tells you where the adapted file belongs.

- `~/.claude/CLAUDE.md` and `~/.claude/rules/*.md` hold the rules for every project. They have no `paths:` field, so they all load in every session.
- The vault `CLAUDE.md` adds what is specific to the vault.
- `.claude/rules/*.md` start with a `paths:` field and load when a matching file is read or edited.
- `.claude/skills/<name>/SKILL.md` are the workflows; only their descriptions load every session. `.claude/agents/*.md` are the subagents, `.claude/knowledge/` the reference files the agents read.
- `.claude/settings.json` holds the allowlist, the hooks (a check after every edit, the ticket queue at session start) and the spinner tips. `~/.claude/settings.json` selects the status line script and the colour theme of Part 10.
- Everything that loads in every session shares one size budget, kept in `.claude/budget.tsv` and checked at every session close. Start the new owner with a small budget: an always-loaded rule costs tokens in every session.

### Credits

Parts of this setup are adapted from other people's work. Each adapted file says so near its top, in a line of the form `Adapted from <owner>/<repo> (<license>), <file>`, so searching the export for "Adapted from" lists every borrowed piece with its origin. Named ideas taken from people and books (one-way and two-way doors, ubiquitous language, architecture decision records, code smells, the After Action Review) are credited where the setup's documentation explains them. The repos:

- `mattpocock/skills` (https://github.com/mattpocock/skills, MIT), Matt Pocock's skill collection: the `grill`, `say-again` (originally `wait-what`) and `aar` (originally `retro`) skills, the writing-for-agents knowledge file, the glossary and decision file formats, the door and blast radius labels, the bug-fixing loop of the code agents, the rule against tautological checks and several checks of `config-reviewer`. Its license text travels in `.claude/knowledge/config/mattpocock-skills-license.md`.
- `affaan-m/ECC` (https://github.com/affaan-m/ECC, MIT, formerly `everything-claude-code`), the "Everything Claude Code" collection of Claude Code configuration: the confidence filter of the `code-reviewer` agent and the secret patterns of the export scripts' push check. Its license text travels in `.claude/knowledge/config/ecc-license.md`.
- `google/elephant-goldfish-model` (https://github.com/google/elephant-goldfish-model, Apache-2.0), Google's Elephant-Goldfish Model of zero-context reviewers: the fresh-reader method of `note-reviewer`, the drift report, and the verification rules for reviewer findings (one verdict per finding, a failed reviewer did not review). Apache-2.0 asks for its text with every copy and a notice on changed files: the text travels in `.claude/knowledge/config/egm-license.md`, and each credit line says the file was changed.
- An earlier public Claude setup by the same owner: the conduct rules and report format of the code agents, the Style section of the shell checklist, the core verification rules, and the `wrapup` and `pickup` skills.

### Not in this export

Referenced by the rules but left out, so a rule that names one needs a replacement or has to go:

- **The original owner's personal files:** the personality and name of the assistant, the learning profile, every memory, and the folder rules of their own subjects. The notes for those subjects followed the same pattern as the course rules in `.claude/rules/`.
- **The notes themselves**, including the spec sheets in `specs/`; the Format section of `.claude/rules/specs.md` is enough to write the first one.
- **Figure scripts** (`.figuri/`), the **PDF export** (`.export/md2pdf.py`) and the **source extraction tools** (`.surse/`). Write smaller ones when a rule needs them.
- **Other checks** in `.verificare/`: the self-tests of the checks, `cpp_blocks.py`, `termeni_en.py`, `research_check.py`, `figure_drift.py`, `vault_map.py`, `materii.py`, `backup_age.py` and the network design tools. `.claude/rules/verificare.md` describes each one in a line. The network design agents and their rule ship without these tools and without the networking notes they check designs against, so they need both before they run.
- **Two skills tied to the original machine:** `backup`, which checks and starts the backups of the vault and the config, and `setup-export`, which builds this export. Write your own if you want either.

The included scripts keep the original folder names and some Romanian messages, and expect a Python venv at `~/.local/share/vault-verify` with sympy and pyyaml; the edit hook also needs `jq`. Adapt them before use: run nothing from this export as it stands.

Published sources cited in `.claude/knowledge/` keep their authors, because those are references.

### License

MIT, see `LICENSE`. The export is rebuilt from the original vault, so a change made in this repository is lost at the next refresh unless it is sent back upstream.
