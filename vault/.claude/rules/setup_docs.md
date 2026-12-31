---
paths:
  - "setup/docs/**"
  - "setup/changelog/**"
  - "setup/decisions/**"
  - "setup/README.md"
---

# The setup's own docs (`setup/`)

Scope: `setup/` only. Documentation of Claude's setup, in English, tag `setup`, no `moc` property. The how-it-works notes end with `## References`; `setup_brain.md` and the change log have none, nor do the files below that say so. `note_check.py` enforces these forms; its docstring lists what it skips.

`docs/` holds the documentation; the records and term lists stay in `setup/` itself:

- `docs/setup_brain.md`: the overview, with the three setup maps.
- `docs/setup-brain.excalidraw.md`: the same setup as one hand-editable Excalidraw drawing (uncompressed JSON), edited in Obsidian, never regenerated; no bibliography.
- `docs/img/`: the maps, drawn by `.figuri/gen_setup_map.py` and `gen_setup_flow.py`, and the figures of `gen_setup_docs.py`; never hand-edited.
- How the setup works, the notes in `docs/`: `setup-overview.md`, `setup-session-lifecycle.md`, `setup-rules-and-permissions.md`, `setup-notes-pipeline.md`, `setup-skills-and-agents.md`, `setup-checks-and-gates.md`, `setup-credits.md`. Every fact in them comes from a config file or script read in the session, named in their `## References`.
- `changelog/YYYY-MM-DD.md`: every change to the setup, one file per day.
- `logs/`: the session logs, `logs/pending/` (entries of half-closed sessions, emptied by `close-session`) and `backup_log.md` (written by the backup script, never edited); format and use in the vault `CLAUDE.md` (Session logs). No frontmatter and no tag.
- `tickets/`: the views of the ticket queue, rewritten by `tickets.py` after every change, tracked in git, never edited: `ticket-details.md` (open tickets in full), `ticket-history.md` (closed tickets) and `archive/YYYY-MM.md` (one line per ticket `prune` removed, appended, found with `grep -rh "Ticket N " setup/tickets/archive/`; ).
- `glossaries/`: every glossary of the vault (`setup.md` holds the setup terms) and `glossary_map.md`, which lists them: tag `glossary` and no `## References`, since every entry names its source; format in `.claude/rules/glossary.md`.
- `decisions/NNNN-slug.md`: one past decision each, written when it would surprise a reader without context and involved a real trade-off. Format adapted from mattpocock/skills (MIT), `ADR-FORMAT.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`. Frontmatter: `tags:` list with `- setup`, `date` (when it was decided), `status` (`accepted`, or `superseded by NNNN`). Then `# NNNN <title>`, 1-3 sentences (context, choice, reason or trade-off, each from the source), and three lines: `Door: one-way` or `two-way`, `Blast radius:` (what it touches), `Source:` (the rule, changelog entry or design memory that records it). Numbered in order (next = highest + 1); a replaced decision is never rewritten, only its `status` changes. Links go one way, decision to rule. Written by `grill` (step 4) and `rule-change`, and after an audit for a finding the owner rejects for a reason that will still hold, so the next audit does not raise it again; no `## References`.
- `README.md`: the standalone summary of the setup, written by `.verificare/setup_readme.py` at every close; never hand-edited. The same script builds the README of the setup repo `claude-study-vault`, through `.export/setup_export.py`.

## Change log

- What counts as a change, and the gate: `.verificare/setup_changes.py` (its docstring). It lists the changed files; `--check` fails on any file no entry names, and runs in `inchidere.sh`.
- Written by the task that makes the change, as its last step (`setup_changes.md`, Proof); `wrapup`, `pending-log` and `close-session` add what is still missing for their own session (all pre-approved): run `python3 .verificare/setup_changes.py`, keep the files this session touched, document them. A file another session changed is that session's to document.
- Layout: the first change of a day creates its file. Frontmatter `tags:` as a YAML list with `- setup` (`note_check.py` reads only the list form), then `# Setup change log, YYYY-MM-DD`, then one `## <short title>` per change, appended at the bottom. A change is one decision and may touch many files. Fields, in this order:
  - `**What:**` what changed, before and after, so a reader who never saw the old version follows it.
  - `**Why:**` who asked and when (the owner's words quoted where they set a rule), or the problem it fixes; a link to the decision file when the change has one.
  - `**Files:**` every changed file in backticks, written exactly as `setup_changes.py` prints it (the gate matches the text).
  - `**Effect:**` what now works differently, for the owner and for Claude.
- An entry also updates the how-it-works note that describes the changed part, in the same step (the gate cannot check this; ).
- Style per `~/.claude/rules/writing.md`, in the terms of `setup/glossaries/setup.md`: detailed and readable by the owner, not a file list. Past entries are never rewritten; a reverted or replaced change gets a new entry that names the earlier one.
