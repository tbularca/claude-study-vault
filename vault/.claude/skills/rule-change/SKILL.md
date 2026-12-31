---
name: rule-change
description: Change, reverse or remove a rule of the setup (a CLAUDE.md, rule file, skill or agent) everywhere it is restated or enforced, so no old version survives. Use when the owner modifies a rule ("from now on", "the rule should be", "schimba regula") or a new rule touches an existing one; not for a brand-new rule that replaces nothing.
---

# Rule change

A rule is rarely stated once: folder rules restate it, a script enforces it, skills and agents follow it, and notes were written under it. This skill keeps a change from leaving the old version alive in any of them.

Arguments: $ARGUMENTS (the rule and the change)

## 1. Pin the change

- Quote the old rule from its file, with the path and line.
- Write the new rule in its final wording, with "(the owner, <date>)", built as `.claude/knowledge/config/writing-for-agents.md` says: the target behaviour stated, a result that shows it was followed, no sentence the model would obey anyway.
- Decide its home with the check in `~/.claude/CLAUDE.md`: generic rules go in `~/.claude/rules/`, vault-specific ones in the vault `CLAUDE.md` or a rule file. A rule has one home; every other file points to it.
- List what the change leaves open: which kinds of file it covers, what happens to notes written under the old rule. These are the owner's decisions (step 3).

## 2. Find every place the old rule lives

Search by what the old rule **required**, not only by its name: the headings, markers, file names, section names and words it prescribed. Run each search over all of these:

- Config: both `CLAUDE.md` files, `~/.claude/rules/`, `.claude/rules/`, `.claude/skills/`, `.claude/agents/`, `.claude/knowledge/`, `.claude/memory/`, and the spinner tips of `.claude/settings.json`, which restate rules in one line.
- Scripts: `.verificare/`, `.figuri/`, `.surse/`, `.export/`, `.backup/`, `~/.claude/*.py` and `~/.claude/git-hooks/` (constants, messages, docstrings, selftests), and the permission rules (`allow`, `ask`, `deny`) of both `settings.json` files.
- The setup docs: `setup/docs/*.md`, `setup/glossaries/*.md` (the change log is history and stays as written; `setup/README.md` is generated) and `setup/decisions/`: a decision the change replaces gets `status: superseded by NNNN`, nothing else.

Then search for rules that claim the same **slot** as the new rule without using its words: the last section of a note, its first line, a file name, a tag, a frontmatter key. A folder rule saying "every note ends with X" conflicts with a new last section and names nothing the old rule named. Search the folder rules for the slot's own words ("ends with", "last section", "first line", "named").

Read every hit, also the ones that look unrelated: a hit dismissed unread is how a stale line survives.

Sort the hits into three lists: the **home** of the rule, the files that **restate** it, and the scripts that **enforce** it. A file that restates the rule either gets the new version or, better, a pointer to the home.

## 3. Plan and wait

Tell the owner: the new wording, its door and blast radius (`~/.claude/rules/answer-style.md`), the three lists from step 2, the open decisions from step 1, and how many existing notes break the new rule (measured by a dry-run script, not guessed). Wait for his OK: config edits beyond what he asked are not pre-approved (`~/.claude/rules/shell-and-permissions.md`).

## 4. Apply, in this order

1. The home of the rule.
2. The enforcing script and its selftest: a changed check gets its planted defect changed in the same step (`note_check_selftest.py`, `config_selftest.py`).
3. The files that restate it.
4. Skills and agents whose steps follow it.
5. A format change: the folder's reference note, updated in the same task, or a new one named in the rule file. New notes copy its structure.
6. Other existing notes, only if the owner asked: one script, a dry run first, and a proof that nothing else changed (`~/.claude/rules/code.md`, "Proof of no change"). One-off scripts live in the scratchpad.

## 5. Gates

Run the commands under Proof in `.claude/rules/setup_changes.md`, except `setup_changes.py --check` (it needs the entry of step 6), plus this one, since a rule change can break notes; each must report 0 problems:

```
python3 .verificare/note_check.py --all
```

The export check of that list reports a "dead rule" when the reworded text was matched by a cleaning rule of `.export/setup_export.yaml`: update that rule to the new wording, or delete it when the personal detail is gone from the source.

Then repeat the searches of step 2 for the old rule's terms. A hit that is not history is a place the change missed. Last, walk the lists of `.claude/rules/setup_changes.md` (Fit, Registered, Covered): a rule change is a change to the setup.

## 6. Record

- **Glossary.** The change is worded in the terms of `setup/glossaries/setup.md`. A term it settles or renames gets its entry there in the same step (format: `.claude/rules/glossary.md`), the old word under `_Avoid_`, so `config_check.py` fails wherever the old word is left.
- **Decision file.** A change that passes the decision bar gets a file in `setup/decisions/` (bar and format: `.claude/rules/setup_docs.md`); the change log entry links it.
- A change log entry in `setup/changelog/YYYY-MM-DD.md` (format: `.claude/rules/setup_docs.md`), and the how-it-works note that describes the changed part, in the same step.
- `~/.local/share/vault-verify/bin/python .verificare/setup_changes.py --check` must report 0 problems.

## 7. Report

Every file touched, what was left as it is and why, and each judgement call made on the owner's behalf. No commit: that is `close-session`.
