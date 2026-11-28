---
name: pending-log
description: Half-close a finished session without committing - update its MOC entries and check files, run its own checks, and write its log entry to setup/logs/pending/ for the next close-session to merge and commit. Use when the owner says pending log, half-close, or log this session without committing (other sessions still open). For a mid-session handover use wrapup; for the last session of the day use close-session.
---

# Pending log (half-close, no commit)

The session's work is done, but other sessions are still open, so only one session (the last one) will commit. This one records itself now, while it still knows what it did and why. `close-session` later merges the entry into the day's log, deletes it and commits everything.

All steps are pre-approved. The entry is written in English.

**Never commit, never run `inchidere.sh`, never run `revizie.py`.** Those belong to the final close: `revizie.py` bumps `revision` once per commit, and `inchidere.sh` checks the whole tree, including other sessions' half-finished files.

## 1. Close this session's own work

Scope: only the files this session created, changed, renamed or deleted (the list you would give the owner in a reply). Cross-check it against `git status --short`; files in that output that this session did not touch belong to other sessions: leave them alone.

- If this session created, renamed, deleted, re-tagged or re-scoped notes: read `.claude/rules/mocs.md` and update their MOC entries (and the notes' `moc` property); delta only.
- Write or extend the `.verificare/` check file for every note of this session with new or changed calculations; notes with nothing to compute go in `.verificare/fara_calcule.txt`.
- Setup changes: run `python3 .verificare/setup_changes.py`, keep this session's files, and document them in `setup/changelog/YYYY-MM-DD.md` (format: `.claude/rules/setup_docs.md`); then `python3 .verificare/setup_changes.py --check` must not name one of them.
- Run the checks on this session's files only:
  - `~/.local/share/vault-verify/bin/python .verificare/note_check.py <notes and MOCs>`
  - `~/.local/share/vault-verify/bin/python .verificare/run.py <their check files>`
  - `python3 .verificare/cpp_blocks.py <notes>` for notes with C/C++ code
- Tickets this session claimed (`.verificare/tickets.py`): `done` when finished, otherwise `reopen` (or `block --reason`), so no claim outlives its session.
- Fix what fails in this session's files. A failure caused by another session's file (a broken link to a note it is still writing, for example) is not fixed: note it in the entry.

## 2. Write the entry

File: `setup/logs/pending/<YYYY-MM-DD_HHMM>_<short-topic>.md` (today's date and the current time, kebab-case topic). If this session already wrote one and did more work since, update that file instead of writing a second.

```
<!-- pending-log YYYY-MM-DD HH:MM -->
- Topic: ...
- Done: ...
- Decisions: ...
- Open / next: ...
- Verification: files checked, N/N passed, fixes made (from step 1)
- Files: ...
```

Same fields and style as the session log in `close-session` (written for Claude, keywords over sentences), but **no `## Session N` heading**: the close assigns the number. The date in line 1 decides which day's log the entry goes into. `Files:` must list every file this session touched; the close uses it to find files no session claimed.

## 3. Confirm

Read the file back. Tell the owner the path and that nothing was committed. Don't suggest what to do next.
