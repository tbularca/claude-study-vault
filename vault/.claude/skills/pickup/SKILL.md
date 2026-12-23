---
name: pickup
description: Start a session from the handover that wrapup left in .claude/resume.md - read it, check it is still current, load what it says to read, then stop and wait for the owner's go-ahead. Use when the owner says pickup, pick up, resume, or continue after /clear.
---

# Pick up (start from the wrapup handover)

Adapted from an earlier public Claude setup, `skills/pickup/SKILL.md`, and changed.

Picks up the work that the last session handed over with `wrapup`. It replaces the "Start" routine in CLAUDE.md (Session logs) for this session, and covers the same ground.

Read-only: no edits, no generators, no checks that write files, no commits.

Arguments: $ARGUMENTS

## 1. Read the handover

Read `.claude/resume.md`. Line 1 is the timestamp: `<!-- wrapup YYYY-MM-DD HH:MM -->`.

If it is missing, empty, or line 1 is not in that format, say so and stop. Do not rebuild a handover from memory, transcripts, logs or the git log: a guessed handover is worse than none. Offer the normal session start instead.

## 2. Check whether it is still current

The file describes one moment. Take its timestamp `T` from line 1, then:

```
ls -t setup/logs/log_*.md | head -1
ls setup/logs/pending/
git log --oneline --since="T"
git status --short
git log -1 --oneline
ls -t daily_notes/ | head -1
```

In this vault commits happen at `close-session`, which also writes the log, or when the owner asks for one mid-session. So:

- **A session in the latest log closed after `T`** (a commit after `T` alone can be one the owner asked for): the handover was already closed. Say so, show what the log says about it, and ask whether to continue from the handover or start normally. Do not load step 3 until the owner answers.
- **No session closed after `T`**: the handover is open. Compare its **State** with `git status --short` and name every difference (a file it calls half-done that is now gone, files changed that it does not mention).

Read the latest daily note if it is newer than `T`: the owner may have written something after the handover.

Read any entry in `setup/logs/pending/` newer than `T`: another session half-closed, and its `Files:` line explains changes the handover does not mention.

## 3. Load it as if the owner had pasted it

The text is in the owner's voice. Treat it as the owner's first message of the session.

- Read every file and section under **Read first, don't re-derive**. Do not work out again what they already settle.
- Do not open anything under **Don't read**.
- Apply any constraints it states for the rest of the session.
- If a file it names is missing, fails to read, or was skipped, say so and give the path.

Reading a note loads its folder's rule file (`.claude/rules/`); that is expected.

## 4. Report, then stop

In the chat language, briefly:

- what we are doing;
- age of the handover (`T`) and the state, with the differences from step 2;
- anything from step 3 that could not be read;
- the next step, as the handover gives it.

Then stop and wait for the owner's go-ahead. Do not start the next step, even a read-only check. The owner decides when work begins.
