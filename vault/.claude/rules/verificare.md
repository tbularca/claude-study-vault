---
paths:
  - ".verificare/**"
---

# Check files (`.verificare/`)

Scope: `.verificare/` check files and scripts. Not a format rule for notes. One line per script: what it does and when it runs; options and edge cases are in each script's docstring (read it before using an option not named here).

## Per-note check files

- One check file per note mirroring the folder: `.verificare/<folder>/<note>.py`. It covers a note if named like it (`<topic>.py` also covers `<topic>_ex`) or if it mentions the note name (e.g. a `# notite: <name>` line). Helpers in `lib.py` (`eq`, `true`, `solset`, `first_n`, base conversion).
- **No tautological checks**: a check compares values obtained independently: the note's written result against a computation, or two methods. An expected value recomputed the way the checked one is computed (`eq(f(x), f(x))`) passes by construction.
- Notes judged to have nothing to compute go in `fara_calcule.txt`; remove a note from it if it gains calculations.
- `run.py [files...]` runs check files. Run it and `cpp_blocks.py` on the edited files only; `run.py` with no arguments and `c_cpp/cod_notite.py` only when the owner asks. `snapshot_checks.py snapshot|compare` records and compares their results, to prove a script rewrite changed nothing.
- `cpp_blocks.py <note.md>...`: compiles and runs a note's C/C++ programs against the ```text block (directives: docstring); `c_cpp/cod_notite.py` = all C/C++ notes.

## Note checks

- `note_check.py [notes|--all]`: every form check of a note (list in its docstring); `--all` also scans `setup/logs/` for tags. Tag rule = Obsidian 1.15.0 parser: `#` at line start or after a space, followed by text that is not only digits.
- `hook_note_check.sh`: the PostToolUse hook (`.claude/settings.json`), note_check on the note just edited, exit 2 on problems; for a MOC it first redraws that MOC's map.
- `note_check_selftest.py`: runs note_check on a fake vault with one planted defect per check; fails when a check misses its defect. A new note_check check gets its defect in its `DEFECTS`.
- `termeni_en.py [--check] NOTE...`: English term in parentheses after every Romanian technical term, Programming and Computing only; term lists `.verificare/<course>/termeni_en.tsv` (+ `<note>.termeni_en.tsv`).
- `fixlinks.py NOTE 'old heading' 'new heading'`: after renaming headings, rewrites every link to them; run `note_check.py --all` after.
- `export_check.py [notes] [--pdf]`: regression check for `.export/md2pdf.py` (raw Markdown or KaTeX errors in the HTML); after every md2pdf change, and on math notes after colouring.
- `glossary_check.py [--map]`: glossary form and rejected words (setup: gate in `config_check.py`; notes: uncounted warning in `note_check.py`); `--map` rewrites the list in `setup/glossaries/glossary_map.md`; `inchidere.sh` runs `--map` before the config gate.
- `research_check.py NOTE...`: an AI research note or a spec sheet against its saved pages: every quote is in `.surse/web/<name>.txt` word for word; in research notes, every claim under Findings has a quote (`research.md`, `specs.md`). `note_check.py` enforces the rest: the `ai-research` tag only in `research/`, the callout, no link into `research/` from outside, no copied research prose or tier 3 citation; a spec sheet's name, `spec` tag, status and sections.

## Session close (`inchidere.sh`, all steps; never run by `pending-log`)

- `vault_map.py`: folders vs the CLAUDE.md Vault map. `moc_check.sh`: MOC drift (Excalidraw drawings count as notes). `materii.py`: regenerates `## Materii`. `config_check.py`: the gate checks of `config_lib.py` (list: their docstrings). All always-loaded text (glossary `setup.md`) shares one budget: the last line of `.claude/budget.tsv`, changed only by `config_check.py --set-budget`, on the owner's word (the size-budget rule of `~/.claude/CLAUDE.md`). Each folder rule has a fixed cap (`FOLDER_RULE_BUDGET`, `config_lib.py`): over it, split the rule. `config_selftest.py`: runs every config check on a fake config with planted defects, fails when a check misses its defect or an audit plan scenario (`PLAN_SCENARIOS`) misbehaves.
- `schimbate.py`: notes changed since the last commit (`--log`: since the latest log). `verifica_schimbate.py`: note_check + check files + cpp_blocks on them, and lists changed notes with calculations but no check file.
- `revizie.py`: bumps `revision` and sets `last_edited` once per commit on changed notes and MOCs; never set either field by hand. `--init`, `--redate`, `--recount`: docstring.
- `note_check.py --all` (links broken in unchanged notes) and `note_check_selftest.py`. `figure_drift.py`: every figure generator redrawn in a temporary vault copy, each SVG compared with the vault's. `backup_age.py`: days since the last local and NFS backup, read from `setup/logs/backup_log.md`; warns past 7.
- `setup_changes.py [--check]`: the files of Claude's setup changed since the last commit, in both repos; `--check` fails when `setup/changelog/` does not name one (`setup_docs.md`); the one close check `pending-log` also runs. `.export/setup_export.py --check`: the setup export (bundle and tree) still builds (every skill, agent and rule classified, no personal word, no dead cleaning rule). What a setup change must pass: `setup_changes.md`.
- `plugin_shared_check.py`: each `shared:` block of our Obsidian plugins is identical in every copy. `push_check_selftest.py`: the push anonymity check of `.export/setup_export.py` on scratch git repos with planted leaks; fails when one is missed. `setup_export_selftest.py`: every build check of `setup_export.py` (dead rules, forbidden words, fences, index, guide markers, tree paths, discovery, README links, foreign folder) on made-up inputs, one planted defect each; a new build check gets its defect in its `DEFECTS`.
- `setup_readme.py`: rewrites `setup/README.md` from the disk when changed; warns on non-English script headers. Its export view is the setup repo's README, built by `.export/setup_export.py`.
- `cuvinte_eseu.py ESEU.md...|--changed`: the `words` property of essays; also run by `essay-builder`.

## Other tools

- `cuvinte_slide.py <prezentare.md> [--toate]`: spoken words per slide vs the time; used by the presentation agents.
- `latex_build.py <folder> [--render] [--gray]` and `latex_figs.py <dest> <note.md>...`: used by `latex-builder` (`latex.md`).
- `config_audit.py [--sizes]`: one section per check of `config_lib.py` for the `config-reviewer` agent: load cost, candidates (never a verdict), then the gate checks. `--plan full|partial [--agents N]`: the audit scope packed into parts by the reading budget; `--record PATH...`: the only writer of `.claude/audit_coverage.yaml`; `--changed-count`: the Audit row at close.
- `config_lib.py`: the config checks and the discovery of config files, shared by the three `config_*` scripts. A new config check goes here as one `@check` function, with its planted defect in `config_selftest.py` (how: its docstring).
- `tickets.py`: the ticket queue in `.claude/tickets.yaml` and its read-only views in `setup/tickets/` (commands and views: its docstring); hooks `welcome` (SessionStart) and `sync` (UserPromptSubmit); `show` feeds the `ticket-list` skill; `inchidere.sh` runs `prune`, which keeps each pruned ticket as one line in `setup/tickets/archive/`.
- `netspec.py` (network spec schema, docstring), `net_check.py <design>`, `net_config.py <design> [--stdout]`: the network design pipeline (`network_designs.md`).
- `project_drift.py [name...]`: the docs in `projects/<name>/` against their repo (file tables, repo paths named in the notes, repo changes after a note's last edit); every line is a candidate. Run by the `drift-report` skill, never at session close.

All scripts print only problems plus a total. Python: `~/.local/share/vault-verify/bin/python` (sympy + pyyaml venv; if missing: `python3 -m venv ~/.local/share/vault-verify && ~/.local/share/vault-verify/bin/pip install sympy pyyaml`).
