---
tags:
  - setup
revision: 8
last_edited: 2026-12-31
---

# How the setup works: overview

Claude is set up here as the owner's assistant for studies and code. Everything that makes it behave this way is plain text and scripts in two local git repositories: the global config in `~/.claude` and the vault's own config. How it answers is set in `answer-style.md` and `verification.md` in `~/.claude/rules/`: a casual, direct tone without emojis, a list of banned words, no praise, errors said first, and a plain "not sure" with places to search instead of a guess. This note explains how the two fit together and what reaches Claude's context, and when. The other five notes go deeper:

- [[setup-session-lifecycle]]: how a session starts, runs and ends.
- [[setup-rules-and-permissions]]: how rules are organized, and what Claude may do without asking.
- [[setup-notes-pipeline]]: how a study note goes from a source to a commit.
- [[setup-skills-and-agents]]: the packaged procedures and the helpers with their own context.
- [[setup-checks-and-gates]]: the scripts that catch mistakes, from a single edit to the session close.

Every change to the setup is in `setup/changelog/`.

## Two repositories

`~/.claude` holds what applies in every project. `CLAUDE.md` says who the owner is. The files in `~/.claude/rules/` set the writing style, answer style, permissions and shell, code readability and verification. `settings.json` holds the permission mode, the status line and the theme. The folder is a local git repo with no remote; its `.gitignore` is a whitelist, so transcripts and caches stay out.

The vault adds what holds only here. Its `CLAUDE.md` holds the note rules (Romanian without diacritics, English in some folders), the vault map and the session-log routine. Under `.claude/` sit the folder rules, the skills, the agents, the knowledge files the agents read, the memory and the ticket queue. The scripts live in hidden folders: `.verificare/` (checks), `.figuri/` (figure generators), `.surse/` (text extracted from sources), `.export/` (PDF export) and `.backup/`.

One principle keeps the two from fighting: **a topic lives in one place only**. Claude Code concatenates the user and project files without any precedence, so a contradiction would be resolved arbitrarily. A project file therefore only adds to a global rule; it reverses one only through an exception its own rule file states as such. Before a new rule is written, Claude decides whether it is generic (it goes in `~/.claude/rules/`) or project-specific (the vault's CLAUDE.md or a folder rule) and says which in the reply.

## What enters the context, and when

![[setup-load-layers.svg]]
*The four ways config reaches Claude: the top band is paid in every session, the lower ones only when used.*

Context is the text Claude reads before answering, and every byte of it costs tokens. The config is split by when it is needed, following the four load groups of `.verificare/config_lib.py`.

The **always-loaded** band enters before the first message: both `CLAUDE.md` files, the global rules and the memory index `MEMORY.md`. This is the fixed cost of every session.

The **listed** band is one description line per skill and per agent. It tells Claude which tools exist and when to reach for them, without loading their full text. It is part of the fixed cost too, since every description enters every session.

These two bands share one size budget, because the cost is tokens per session whichever file holds them. The budget is not written here: it is the last line of `.claude/budget.tsv`, and `config_audit.py` prints how much is in use, how much is free and which files grew since the last commit. A close fails when the budget is exceeded. A change that would exceed it moves detail out; when that would leave a rule incomplete, the owner raises the budget with `config_check.py --set-budget`, which records the date and the reason on a new line, so the file is also the history of every such decision.

The **path-scoped** rules in `.claude/rules/` load only when Claude reads or edits a file that matches the `paths:` patterns in their header. Writing a networking note loads `network_notes.md`; transcribing a scan loads `course_scan_transcriptions.md`. Each folder rule has its own fixed cap of 8,000 bytes; a rule that reaches it is split, and the cap is raised only for a single file, when the owner says so. A rule applies only to its own folder (its `Scope:` line), and before creating a new file in a folder, Claude reads that folder's rule first, because a file that does not exist yet triggers nothing.

The **on-demand** band costs nothing until used: the body of a skill when it starts, an agent when it is spawned (it runs in its own context), the knowledge files an agent reads, and a memory file when its topic comes up.

The same split applies to detail. A rule names a script in one line, saying what it does and when to run it; how the script works (options, edge cases) lives in its own docstring, which is read only when needed.

## Memory and tickets

Memory is what Claude keeps between sessions about the owner and the work: who he is (`user`), how he wants things done (`feedback`, with the reason), ongoing work (`project`) and pointers to outside resources (`reference`). Each memory is one file with one fact; `MEMORY.md` holds one line per topic and is the only part loaded every session. The vault's memories live in `.claude/memory/`, inside the vault's git, and the path Claude Code expects is a symlink to that folder. `config_check.py` fails the close if the link breaks.

The ticket queue, `.claude/tickets.yaml`, holds only Claude's own tasks: setup, scripts, folders, plugins and vault upkeep. Faculty work never goes in: assignments and deadlines, which the owner tracks himself, and the notes, transcriptions and solutions written for a course. Two kinds of work go in: deferred work, and the parts of a big task (one that needs the big-task report), each a subticket of one parent ticket (123.1, 123.2, ...) that can be finished and checked on its own, listed in the report before work starts; a small task gets no ticket. The parent closes itself with its last subticket. The session-start screen shows a parent alone with its progress ("2/6 done"); the `ticket-list` skill shows its subtickets under it. It is changed only through `.verificare/tickets.py`, which locks the file and refuses duplicates. Deferred work becomes a ticket, with its detail in a memory the ticket names, never a loose note. A hook shows the queue at every session start and reports changes on the next prompt. Every change rewrites two read-only notes in `setup/tickets/`: `ticket-details.md` holds every open ticket in full, and `ticket-history.md` the done and cancelled tickets. The queue is followed in chat only; the Kanban board and its ribbon button were removed on 2026-12-11.

## References

Files read on 2026-12-23 (how Claude answers): `~/.claude/rules/answer-style.md`, `~/.claude/rules/verification.md`.

Files read on 2026-12-12 (subtickets, ticket 150): the vault `CLAUDE.md` (Session logs), `.verificare/tickets.py` (docstring), `.claude/skills/ticket-list/SKILL.md`.

Files read on 2026-12-05 (big tasks split into tickets): the vault `CLAUDE.md` (Session logs).

Files read on 2026-11-27: `.verificare/tickets.py` (its docstring and the board section). Files read on 2026-12-02: `.obsidian/plugins/obsidian-vault-tweaks/main.js` (its header: the ticket board button and lock).

Files read on 2026-12-11 (board removed): `.verificare/tickets.py` (its docstring).

Files read on 2026-12-31: `.verificare/config_lib.py` (the caps of the folder rules).

Files read on 2026-11-14: `.verificare/config_lib.py` (the budget section), `.verificare/config_check.py`, `.claude/budget.tsv`, and the size-budget rule of `~/.claude/CLAUDE.md`.

Files read on 2026-11-13: `~/.claude/CLAUDE.md`, the vault `CLAUDE.md`, `.claude/settings.json`, `.verificare/config_lib.py` (load groups and budgets), `.claude/rules/verificare.md`.
