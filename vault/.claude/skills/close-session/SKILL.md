---
name: close-session
description: Close the last open session of the day in this vault - close checks, pending-log merge, session log, commit of everything. Use when the owner asks to close or end the session. For a mid-session handover ("wrap up", before /clear) use wrapup; to log a finished session while others stay open, use pending-log.
---

# Close the session

All steps are pre-approved. Logs are written in English.

## 1. Finish this session's own records

- **MOCs.** If this session created, renamed, deleted, re-tagged or re-scoped notes: read `.claude/rules/mocs.md` and update their MOC entries (delta only).
- **Check files.** Write or extend the `.verificare/` check file for every note with new or changed calculations (math notes, `_ex` files, course transcriptions, Certification numeric examples).
- **Tickets** this session claimed (`.verificare/tickets.py`): `done` when finished, otherwise `reopen` (or `block --reason`), so no claim outlives its session.
- **Setup changes.** Run `python3 .verificare/setup_changes.py` and add the missing entries for this session's files to `setup/changelog/YYYY-MM-DD.md` (format: `.claude/rules/setup_docs.md`). `inchidere.sh` fails on any changed setup file no entry names.

## 2. Run the close checks

Run `bash .verificare/inchidere.sh` before committing. "Changed notes" are the notes that differ from the last commit (the previous close), including new files and shell edits. What it runs and writes: its header and `verificare.md`.

Exception: if notes were committed mid-session without a close (e.g. a commit the owner asked for), run `bash .verificare/inchidere.sh --log` instead. It lists the notes modified after the latest log.

## 3. Fix only what it prints

- Vault map lines (folders only), MOC lines, failing notes (or the check, if the note is right), missing check files for notes with calculations. Rerun the failing part only.
- Lines under `## 1. Config` are reported to the owner and written under Open / next. They are fixed only on his OK: config edits are not pre-approved. The exception is a `setup_changes.py` line naming a file of this session: write its change log entry (step 1, pre-approved) and rerun that check. A `setup_export.py` line also stops step 6, so ask the owner about its fix now, before the log entry is written.
- Any other line (backup age, pruned tickets, figure drift, derivations) is reported to the owner; one that needs work goes under Open / next.

## 4. Merge the pending logs

Other sessions half-closed with the `pending-log` skill leave entries in `setup/logs/pending/*.md` (everything except `.gitkeep`).

1. Take them oldest first, by the timestamp in line 1.
2. Append each to `setup/logs/log_<its date>.md` as the next `## Session N`. N is the number of `## Session` headings already in that file, plus 1. Keep the entry's fields unchanged and drop the `<!-- pending-log -->` line.
3. Delete the pending file.

## 5. Write this session's entry

1. Compare `git status --short` with the `Files:` lines of the merged entries and of this session. Any changed file that no entry claims goes under "Open / next" as "Files without a session log: ...": it comes from a session that was not half-closed. `setup/logs/backup_log.md` is written by the backup script and is never listed.
2. Append this session's entry to today's log, one file per day, in the format below. Recount N after the merge: the number `inchidere.sh` printed is out of date if pending entries went into today's log.
3. Include the verification result: files checked, N/N passed, fixes made.
4. Read the log back to confirm it landed, and that `setup/logs/pending/` holds only `.gitkeep`.
5. Delete `.claude/resume.md` if it exists (pre-approved): this is the last open session, so the handover's work is in the log. If it names open work the log does not, add that under Open / next first.

## 6. Export, commit and push the export repos

The export repos (vault `CLAUDE.md`, `.export/` line) are committed by their scripts, with this session's commit message (step 7), then pushed to GitHub after the anonymity check (the scripts' docstrings). Both are silent when nothing changed and nothing is left to push.

Before the setup tree is pushed, run `setup_export.py --tree` alone (it writes, no commit), then read carefully `git -C <repos>/claude-study-vault diff` and every new file `git status --short` lists there, for what the script cannot catch (`setup-export` skill, step 2). A leftover stops the push: fix the yaml and rebuild. The report says it was read. Then:

```
~/.local/share/vault-verify/bin/python .export/plugin_export.py --default-message "Session YYYY-MM-DD N: <topic>"
~/.local/share/vault-verify/bin/python .export/setup_export.py --tree --commit "Session YYYY-MM-DD N: <topic>"
```

A printed problem stops the close: report it to the owner. Except a line that starts with "push" (a failed anonymity check or a rejected push): the commits are made and stay local, so report it to the owner and go on with the close; the next run pushes them once the cause is fixed.

## 7. Commit the vault

1. `git add -A`, then `git diff --cached --stat`. If a large or binary file is staged, stop and ask: it probably belongs in `.gitignore`.
2. `git commit -m "Session YYYY-MM-DD N: <topic>"`, with this session's log date, number and topic. Add "+ M pending" when entries were merged.
3. Afterwards `git status --short` must print nothing.

Uncommitted work from other sessions goes into this commit too, since `git add -A` takes the whole tree. Never leave files out or stop the close because another session made them.

## 8. Commit the global config

If `git -C ~/.claude status --short` prints anything:

1. `git -C ~/.claude add -A`. Its `.gitignore` is a whitelist, so only config gets staged.
2. Check `git -C ~/.claude diff --cached --stat`.
3. Commit with the same message.

Nothing printed: skip this step.

## 9. Confirm

Say it is done, then two short tables, filled from commands run now, not from memory. Don't suggest what to do next session.

**Repos**, one row per repository the close handles, never grouped: the vault, `~/.claude`, `<repos>/claude-study-vault` and each plugin repository of `plugin_export.py`, one row each. Columns: Repo, Commit (short hash and "new", or "no change"), Remote ("pushed" only when step 6 printed `pushed N commit(s)` for that repo in this close; otherwise from `git -C <repo> status -sb`: "up to date", "N ahead, not pushed" with the reason from step 6, or "no remote"), Tree ("clean" or the count of uncommitted files).

**Vault**, one row per item: the log file and the session number written (plus the merged pending entries), `inchidere.sh` (passed, or what was fixed), change log entries added today, tickets settled this session and the open count, and Audit (`config_audit.py --changed-count`: setup files changed since their last full read). An item with nothing to say gets "none", not a dropped row.

## Log format

Written for Claude, not for the owner. One line per field below, keywords over sentences:

```
## Session N
- Topic: ...
- Done: ...
- Decisions: ...
- Open / next: ...
- Files: ...
```
