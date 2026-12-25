---
name: aar
description: After Action Review of a session - find where Claude struggled and propose fixes to the setup (checks, pointers, rules, tools), most severe first, each traced to a moment of the session. Started only by the owner with /aar; proposes, never edits.
disable-model-invocation: true
---

# AAR (what the setup should learn from a session)

Adapted from mattpocock/skills (MIT), `skills/engineering/retro/SKILL.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`.

An AAR changes the environment Claude works in, not the work the session produced: it asks what in the setup let a struggle happen, and proposes the check, pointer or rule that prevents it next time. It only proposes; nothing changes until the owner picks a proposal. It is never a step of `close-session`. Arguments: $ARGUMENTS (an older session to review, if the owner names one)

## 1. Load the style and the sources

1. Read `.claude/knowledge/config/writing-for-agents.md`: every fix that proposes text for a rule, skill or agent is worded by it.
2. Read the session's own record. Default, the current session: the conversation, its log entry (`setup/logs/log_<date>.md` or `setup/logs/pending/`) and `git status --short` plus `git diff --stat` of the vault and of `~/.claude`. An older session only when the owner names it: its log entry, and its transcript in `~/.claude/projects/<vault-slug>/` (a `.jsonl` file per session, read with `grep` or line ranges, never whole).
3. Read the setup glossary `setup/glossaries/setup.md`, so proposals use its terms.

4. Run `~/.local/share/vault-verify/bin/python .verificare/transcript_report.py --rules --messages --since <30 days ago>`. A struggle of this session that also shows there, as a rule still broken or a correction the owner made before, moves up in severity: its text did not hold, so the fix is a check, a permission rule or a hook (`.claude/rules/hooks.md`, Before a new hook).

Step 1 is done when you can name the moments where the session lost time, tokens or correctness.

## 2. Find the proposals

Look for these, each only where the session gives a reason:

- **Navigation:** a file or fact took long to find, or a dependency between files was hidden. Fix: a pointer from a file that is already read at that moment (a folder rule, a skill step, a docstring); `CLAUDE.md` only when every session needs it.
- **Automated checks:** a mistake a check could have caught. First read whether one exists but is not wired (`inchidere.sh`, the PostToolUse hook, the self-tests): then wiring it is the finding. A mechanical rule (a pattern, a name, a placement) gets a check, never only a sentence: a `@check` in `config_lib.py` or a check in `note_check.py`, each with its planted defect.
- **Rules:** a judgement call the session got wrong, or that the owner corrected, goes in the rule file where its kind belongs (`~/.claude/CLAUDE.md`, "Before writing a new rule"). A correction the owner repeated from an earlier session is always a proposal (`~/.claude/rules/verification.md`, "Turn repeated corrections into rules"). An existing rule that misled gets a rewrite or a removal.
- **Always-loaded text:** steering in `CLAUDE.md`, the global rules or `MEMORY.md` that belongs in a path-scoped rule, a skill or a docstring. Look at it when the size budget is close (`config_audit.py --sizes`).
- **Tool economy:** a call that cost far more than it returned: a whole file read for one line, a check run on the whole vault for one note (`~/.claude/rules/shell-and-permissions.md`, token cost first).
- **No-ops:** a line in a steering file that changed nothing in the session where it applied.
- **Information access:** information Claude needed and could not reach (a folder outside the working directories, a site that refuses automated reads, a log no file keeps).

A proposal that cannot be traced to a specific moment of the session is dropped, however good it sounds.

## 3. Present, most severe first

One numbered block per proposal, in the chat language:

- **What happened:** the moment, quoted or named (the step, the command, the owner's words).
- **Fix:** the exact change, in the file it goes to.
- *Door: one-way | two-way. Blast radius: what it touches.*

Order by severity: first what produced or could produce a wrong result unnoticed, then what cost the owner's time or prompts, then what cost tokens, then polish. Say in one line why the first one leads.

## 4. Wait, then route

The owner picks. Each accepted proposal that changes a rule goes through the `rule-change` skill; a new check, pointer or script is carried out as its own task under `.claude/rules/setup_changes.md`. An accepted proposal not done now becomes a ticket (`.verificare/tickets.py add`). Nothing is edited before the owner's pick.

## Never

- Generic advice filling a category the session gives no reason for.
- A memory instead of a change to the setup: an AAR removes the cause, it does not record the event.
- A line in an always-loaded file where a check or a path-scoped rule does the job.
