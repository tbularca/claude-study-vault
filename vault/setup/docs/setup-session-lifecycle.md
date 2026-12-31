---
tags:
  - setup
revision: 110
last_edited: 2026-12-31
---

# How the setup works: one session

A session is one conversation with Claude Code, from launch until `/clear` or exit. Nothing in Claude's head survives it: whatever must carry over is written to disk before the session ends. This note follows one session from start to end. The overview of the parts is in [[setup-overview]].

![[setup-session-grid.svg]]
*The same story as a picture: read a column for one moment of the session, a row for one question. The files at the bottom are saved at the close and read by the next session.*

## Start

Before the owner types anything, the always-loaded files enter the context and the `SessionStart` hook runs `tickets.py welcome`, which prints the ticket queue as a welcome screen.

Then comes the start routine of the vault `CLAUDE.md` (skipped for a standalone question). Claude reads the last `## Session` entry of the latest log in `setup/logs/`, any half-closed entries waiting in `setup/logs/pending/`, the latest daily note and `.claude/resume.md` if it is newer than the latest log. That is enough to know where the work stopped.

After a `wrapup` and `/clear`, the `pickup` skill replaces this routine (`close-session` deletes the handover once its work is logged). It reads the handover in `.claude/resume.md`, checks that it is still current (did a session close after it? do the files on disk match the state it describes?), loads exactly the files the handover says to read, and then stops. Nothing starts until the owner says go. If the handover is missing or malformed, `pickup` says so and refuses to rebuild one from memory: a guessed handover is worse than none.

## While working

Six things run without being asked:

- every prompt fires the `UserPromptSubmit` hook, `tickets.py sync`, which reports a change in the ticket queue and stays silent otherwise;
- a prompt that asks for an audit or a review also gets a reminder from `hook_review_knowledge.py`: when Claude judges the work itself instead of starting a reviewer agent, it first reads the definition of the reviewer that fits (`code-reviewer` for code, `ui-reviewer` for an interface) and the checklists that definition names. The hook blocks nothing, and it cannot see whether the files were then read;
- every Edit or Write fires the `PostToolUse` hook, `hook_note_check.sh`, which runs `note_check.py` on the file just written and sends any problem straight back to Claude (for a MOC it first redraws that MOC's map);
- the first Edit, Write or shell command that writes certain files is stopped once by the `PreToolUse` hook, `hook_reminders.py`, with a reminder: propose `code-developer` for a new script over about 150 lines or a bigger change in a project repo or one of our Obsidian plugins (a shorter script and a small change stay in the main session), read the code checklist of the file's language (once per language in a session, also for the vault's own scripts), read `setup_changes.md` before a setup file, read `figure-design.md` before a script whose figures are designed, read `ui-design.md` and propose `ui-designer` before a file that holds an interface; the same call then passes;
- the end of every reply fires the `Stop` hook, `hook_stop_note_check.py`, which checks the notes changed through the shell ([[setup-checks-and-gates]]);
- reading or editing a file loads its folder rule, if one matches.

Claude works out loud: a line on what a step is for when that is not obvious, and on what a result showed when it changes the plan or settles a question. Long runs get live progress instead of a silent wait. A lone "." from the owner is a keep-alive for the context cache and gets a single "." back.

A big task of Claude's own (setup or vault upkeep, never faculty work) is split before work starts into subtickets of one parent ticket, one per part; a small one gets none. A subticket is numbered under its parent (123.1, 123.2), and the parent closes itself when its last subticket closes, so a group is never left half-finished in the queue. Tickets that turn out to belong together are grouped later with `tickets.py move`: each gets a number under the parent, and its old number answers with the new one. Tickets are claimed before work on them starts and closed as soon as their part is done, not at the end of the session. Closing the last open ticket of a spec sheet's build plan also sets that spec sheet to `status: built`.

## Three ways to end

Which ending to use depends on whether the owner will continue soon and whether other sessions are still open:

| | `wrapup` | `pending-log` | `close-session` |
|---|---|---|---|
| When | a handover mid-day, before `/clear` or a long break | this session is finished, others are still open | the last open session of the day |
| Writes | memories, change log entries, `.claude/resume.md` | its MOC entries, check files, change log entries, an entry in `setup/logs/pending/` | MOCs, check files, change log, the day's log |
| Runs checks | no | only on its own files | all of `inchidere.sh` |
| Commits | never | never | the vault, and `~/.claude` when it changed |

**`wrapup`** asks one question: does anything from this session exist only in the conversation? It reads the session's transcript (with `jq` extracts, not the whole file), lists the decisions, findings, corrections, open questions and half-done work, checks which of them are already on disk, and writes the gaps. Then it writes the resume message to `.claude/resume.md`, in the owner's voice, ready to paste: what we are doing, what to read first, what not to read, the exact state and the next step. It never writes a log and never commits, because `inchidere.sh` finds changed notes by diffing against the last commit, and a mid-session commit would hide everything before it from the real close.

**`pending-log`** half-closes a finished session. It finishes its own work (MOC entries, check files, tickets, setup change log), runs the checks on its own files only, and writes its log entry to `setup/logs/pending/` for the last session to merge. It never commits and never runs `inchidere.sh` or `revizie.py`, since those must see the whole tree once.

**`close-session`** closes the day:

1. update the MOC entries and check files of this session, settle its tickets, and document setup changes in `setup/changelog/`;
2. run `bash .verificare/inchidere.sh` and fix only what it prints (config problems are reported to the owner instead, since config edits need his OK);
3. merge the pending entries into the day's logs, oldest first, then append this session's entry; any changed file that no entry claims is listed under "Open / next";
4. read the log back, run the two exports, which commit the export repos (the plugin repos and `claude-study-vault`, listed in the vault `CLAUDE.md`) when they changed and push them to GitHub after an anonymity check, once Claude has read what the setup repo is about to publish (a failed push is reported, not a reason to stop), then commit the vault and, if it changed, `~/.claude`, all with the message `Session YYYY-MM-DD N: <topic>`;
5. report in three tables of the same width: every repository on its own row (commit, push state, uncommitted files), then the vault's state (log with the merged pending entries, checks, change log, tickets, and how many setup files changed since an audit last read them), then the backups (for the local and the NFS destination: the last finished snapshots, their age and how the last run ended, read from the backup log).

## What carries over

After the session, only the disk remains: the log entry (written for Claude, one line per field: topic, done, decisions, open, files), the resume message after a `wrapup`, the memories, the ticket queue, the change log of the setup and the git history of both repos. The next session's start routine reads exactly these.

## References

Files read on 2026-12-31 (review reminder): `.verificare/hook_review_knowledge.py`, `.claude/settings.json` (hooks), `.claude/agents/code-reviewer.md`, `.claude/agents/ui-reviewer.md`.

Files read on 2026-12-26 (reminder hook on shell commands, ticket 177): `.verificare/hook_reminders.py`, `.claude/settings.json` (hooks).

Files read on 2026-12-25 (new hooks, ticket 170): `.claude/settings.json` (hooks), `.verificare/hook_reminders.py`, `.verificare/hook_stop_note_check.py`, `.claude/skills/close-session/SKILL.md` (step 6).

Files read on 2026-12-12 (prompt-audit fixes): `~/.claude/rules/answer-style.md` (Work out loud).

Files read on 2026-12-12 (subtickets, ticket 150): the vault `CLAUDE.md` (Session logs), `.verificare/tickets.py` (docstring).

Files read on 2026-12-05 (big tasks split into tickets): the vault `CLAUDE.md` (Session logs).

Files read on 2026-12-03 (spec sheets): `.claude/skills/ticket-list/SKILL.md`, `.claude/memory/spec-sheet-template.md` (Q1, Q8).

Files read on 2026-11-13: the vault `CLAUDE.md` (Session logs), `.claude/settings.json` (hooks), `.claude/skills/pickup/SKILL.md`, `.claude/skills/wrapup/SKILL.md`, `.claude/skills/pending-log/SKILL.md`, `.claude/skills/close-session/SKILL.md`, `.claude/rules/mocs.md`, `~/.claude/rules/answer-style.md`.

Files read on 2026-12-31 (short new scripts): the vault `CLAUDE.md` (Permissions), `.verificare/hook_reminders.py`.
