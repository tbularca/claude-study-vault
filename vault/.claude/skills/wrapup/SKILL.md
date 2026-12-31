---
name: wrapup
description: Mid-session handover - check whether anything from this session exists only in the conversation, save it to durable places, and write the resume message to .claude/resume.md. Use when the owner says wrap up, hand over, before /clear, or before a long break. Not the end-of-day close (that is close-session).
---

# Wrap up (handover before /clear)

Adapted from an earlier public Claude setup, `skills/wrapup/SKILL.md`, and changed.

The question: **does anything from this session exist only in the conversation?** Everything that does gets written down now, because `/clear` destroys it and compaction blurs it.

This is not `close-session`. **Never write to `setup/logs/` and never commit**: logs and commits mark a closed session, and `inchidere.sh` finds changed notes by diffing against the last commit, so a mid-session commit would make the real close skip everything before it. No MOC updates, no `inchidere.sh` here.

Arguments: $ARGUMENTS

## 1. Read the transcript, not your memory

The session file is ground truth; by now the context may already be compacted. Do not read the file itself (megabytes). Take four small extracts:

```
ls -lt ~/.claude/projects/<vault-slug>/*.jsonl | head -3
```

The newest file is usually this session. With other sessions open it can be theirs: check that the last prompts of the first extract are this conversation's, otherwise take the next newest file. In the commands below, `"$F"` stands for that path: paste it in, since a variable does not last from one command to the next.

What the owner asked, in order:

```
jq -r 'select(.type=="user") | (.message.content // empty)
       | if type=="string" then . else (map(select(.type=="text").text) | join(" ")) end' "$F"
```

What was done (one-line descriptions of shell commands):

```
jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="tool_use")
       | select(.name=="Bash") | .input.description' "$F"
```

Files written with Edit/Write:

```
jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="tool_use")
       | select(.name=="Edit" or .name=="Write") | .input.file_path' "$F" | sort -u
```

Files written through the shell (`sed -i`, `rm`, `mv`, generators), which the scan above misses. Select whole commands, then pull paths out; the trailing `\b` stops `.c` matching inside longer words:

```
jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="tool_use")
       | select(.name=="Bash")
       | select(.input.command | test("sed -i|rm |mv |cp |>|gen_|extrage_txt"))
       | .input.command' "$F" \
  | grep -oE "[A-Za-z0-9_./-]+\.(md|py|sh|svg|json|txt)\b" | sort -u
```

Then read the **files** (their current state), not more transcript.

## 2. Take stock

From this session only:

- **Decisions**, including rejected options and why.
- **Findings**: what was verified (and from which source) vs. only reasoned.
- **Corrections**: anything believed earlier and later shown wrong.
- **Open questions** asked and not answered.
- **In-flight state**: a note half-written, a figure generated but not embedded, a check file missing, a file edited that the MOC does not list yet.

## 3. Check what is already durable

For each item, read the place it should live and report **recorded**, **partly recorded** or **nowhere**:

- note content → the note itself;
- conventions → `CLAUDE.md`, `.claude/rules/`, `.claude/skills/`;
- preferences and feedback on how to work → memory (`.claude/memory/` in the vault; the harness path is a symlink to it);
- changes to the setup (config, rules, skills, agents, scripts) → `setup/changelog/` (`python3 .verificare/setup_changes.py` lists the files);
- Claude's own work put off for later → a ticket (`.verificare/tickets.py`, detail in a memory named by `--ref`; faculty work never goes in);
- everything else in flight → only the resume file (step 6).

## 4. Write the gaps

- Memory files: write directly (pre-approved for this skill), following the memory format.
- Change log entries in `setup/changelog/`: write directly (pre-approved), format in `.claude/rules/setup_docs.md`.
- Notes, CLAUDE.md, rules, skills: **ask first** (vault permissions apply). List what you would write and where.
- Do not invent: unverified stays marked unverified, with what would settle it.
- Absolute dates only ("2026-10-10", never "today").
- Correct a wrong record in place; do not append a contradicting note next to it.

## 5. Read it back

For each item from step 2, read the file that should now hold it and confirm the text is there. Not "I wrote it": read it. Anything not found on read-back is not recorded.

## 6. Write the resume message

Write it to **`.claude/resume.md`** (vault root, hidden from Obsidian). Overwrite it each run: it describes one handover, not a history. First line: `<!-- wrapup YYYY-MM-DD HH:MM -->`. Then the message alone, in the owner's voice, plain English, no preamble, ready to paste:

- **What we are doing**, in one or two sentences.
- **Read first, don't re-derive**: the exact files and sections holding what this session established.
- **Don't read**: anything large that would waste context.
- **State**: what is done, what is half-done, what is not verified yet. End it with every path `git status --short` shows, each with its status code and one line on why it is uncommitted, so `pickup` can compare the two lists exactly.
- **The next step**, as one concrete action, with its ticket id when it belongs to a ticket this session claimed (the claim stays; the session that picks up continues it).

Print the same message in the chat, in a code block.

## 7. Report

- what was written, and where;
- what was not written and why (never drop an item silently);
- verdict: **safe to clear** or **not yet**, with the reason.
