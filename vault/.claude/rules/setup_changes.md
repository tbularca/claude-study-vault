---
paths:
  - ".claude/skills/**"
  - ".claude/agents/**"
  - ".claude/knowledge/config/**"
  - ".claude/settings.json"
  - ".claude/budget.tsv"
  - ".verificare/*.py"
  - ".verificare/*.sh"
  - ".export/**"
  - ".backup/*.py"
  - ".figuri/gen_setup_*.py"
---

# Changes to the setup

Scope: every file that steers Claude in this vault: `.claude/` (rules, skills, agents, knowledge, `settings.json`, `budget.tsv`), the scripts in `.verificare/`, `.export/` and `.backup/`, the setup map generators in `.figuri/`, the vault `CLAUDE.md` and every tracked file of `~/.claude`. Not for notes. Rule files and the other knowledge files are not in `paths:` because they are read during note and code work; a rule is changed through the `rule-change` skill, which ends with this list, and before a knowledge file is edited, this list is read.

A change to the setup is done when it fits the whole system, not when it works. Before reporting it done, walk the three lists and run the proof.

## Fit

- **Name:** like its family. Agents are `<topic>-<role>`: the one that makes ends in `builder`, `designer` or `developer`, the one that checks it has the same topic and ends in `reviewer` (the audit takes agents that share the start or the ending of the name as alike by design; `researcher` has no pair); skills are kebab-case; scripts are snake_case.
- **Mechanism:** reuse before adding. A config check is one `@check` function in `config_lib.py`; a note check lives in `note_check.py`; deferred work is a ticket; a list comes from the disk, never from a hand-kept copy; a number lives in one file and the others point to it.
- **Load level:** always-loaded text only for what every session needs; the rest goes in a path-scoped rule, a skill, an agent or a docstring.
- **Room:** before a line goes into a folder rule, `config_check.py` shows whether the rule is near its fixed cap (`FOLDER_RULE_BUDGET`); make room first (trim, or move detail to a docstring), and a brief that asks an agent for the line says so and gives the target size; measure with `wc -c` after the edit. A brief that names grill rounds has the agent re-read the grill memory right before it writes docs or builder text, since a round can land mid-task. A new skill or agent description counts against the always-loaded budget: check `config_check.py` before writing one.

## Registered

One line where its kind is listed:

- a script: its folder's rule file (`verificare.md`, `figures.md`, `surse.md`; for `.export/`, its Vault map line);
- a skill or an agent: the tables of `setup/docs/setup-skills-and-agents.md`; a check: `setup/docs/setup-checks-and-gates.md`;
- a folder: the Vault map; a knowledge file: its "Shared by" line;
- a new kind of setup file: the file lists of `setup_changes.py`, so the change log gate sees it;
- work taken from others: a piece adapted from someone's method, structure or wording gets a credit near the top of the file, `Adapted from <owner>/<repo> (<license>), <file>`, and the repo in `.export/setup_export_credits.md` and in `setup/docs/setup-credits.md` (gate `credits`); copied wording under a license that asks for it also saves the license text once in `.claude/knowledge/config/`, like `mattpocock-skills-license.md`. A named idea or term from a person, book or organization (one-way door, ubiquitous language, a code smell) is named with its origin, from a source, in the how-it-works note that explains it and in `setup-credits.md`;
- a skill, agent, rule, knowledge file or setup note: a part or `exclude` in `.export/setup_export.yaml`; a new personal name or place: its `forbidden_personal` list (the owner's identity, checked by both exports), or `forbidden` for words only the setup export must drop.

## Covered

- A new check gets its planted defect in `config_selftest.py`, `note_check_selftest.py`, for a build check of `setup_export.py` in `setup_export_selftest.py`, or, for the push anonymity check, `push_check_selftest.py`; for the plugin tags and releases, a case in `plugin_release_selftest.py`; for the plugins' READMEs, pictures and GIFs, `plugin_readme_selftest.py`; a new rule of `tickets.py` gets its case in `tickets_selftest.py`.
- A script that may run without a prompt gets its allow rule in `.claude/settings.json`; one that must ask the owner every time gets an `ask` rule there, and its docstring says so (the owner runs in bypass mode, where a missing allow rule prompts nobody and an `ask` rule still does).
- A change to the form of a hook command in a settings file is checked against its readers: `registered_hooks()` in `config_lib.py`, `_hook_label()` in `.figuri/gen_setup_map.py` and `setup_readme.py`.
- A replaced or reversed rule goes through the `rule-change` skill, so the old version is gone everywhere.

## Proof

Each reports 0 problems (`setup_changes.py --check` only after the change log entry is written):

```
~/.local/share/vault-verify/bin/python .verificare/config_check.py
~/.local/share/vault-verify/bin/python .verificare/config_selftest.py
~/.local/share/vault-verify/bin/python .export/setup_export.py --check
python3 .verificare/setup_changes.py --check
~/.local/share/vault-verify/bin/python .verificare/push_check_selftest.py
~/.local/share/vault-verify/bin/python .verificare/plugin_release_selftest.py
~/.local/share/vault-verify/bin/python .verificare/plugin_readme_selftest.py
~/.local/share/vault-verify/bin/python .verificare/setup_export_selftest.py
~/.local/share/vault-verify/bin/python .verificare/tickets_selftest.py
~/.local/share/vault-verify/bin/python .verificare/audit_findings_selftest.py
~/.local/share/vault-verify/bin/python .verificare/shell_rule_hook_selftest.py
~/.local/share/vault-verify/bin/python .verificare/hooks_selftest.py
~/.local/share/vault-verify/bin/python .verificare/transcript_report_selftest.py
python3 .verificare/note_check_selftest.py
python3 .verificare/plugin_shared_check.py
```

`config_audit.py` must raise no new candidate on the changed files (duplicates, broken references). Last come the change log entry and the how-it-works note that describes the changed part (`setup_docs.md`).
