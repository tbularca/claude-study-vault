---
paths:
  - ".verificare/hook*"
  - ".claude/settings.json"
---

# Hooks

Scope: every Claude Code hook of the setup: `.verificare/hook*`, the hook commands of `.verificare/tickets.py`, `~/.claude/shell_rule_hook.py`, and their entries in `.claude/settings.json` and `~/.claude/settings.json`. The standard adapts ideas from the hooks of affaan-m/ECC (MIT); no code is copied.

A hook is a script Claude Code runs at an event, whether or not Claude remembers the rule behind it. It is the last resort: it runs every time, costs time every time, and can stop work.

## Before a new hook

1. **Evidence.** A rule was missed repeatedly although Claude had it in context, or a mistake cannot be undone. Numbers come from `transcript_report.py`, a request from the owner counts too. No evidence, no hook.
2. **The lightest tool that works,** in this order: a permission rule (`ask`, `deny`) when the command or tool name decides; a row in the reminder table when a file path decides; a check in `note_check.py` or `config_lib.py` when it can wait for the close; then a hook of its own.
3. **The owner's OK** on what it blocks, with door and blast radius. Never a hook that blocks shell variables (decision 0010).
4. `code-developer` writes it (vault `CLAUDE.md`, Propose agents and skills unprompted).

## The standard

Mandatory since 2026-12-25 (the owner); the gate `hook_headers` of `config_check.py` checks 1, 3, 6 and the guard of 2.

1. **Header,** in the docstring or header comment, one block per hook: `Hook:` event and matcher, `Blocks:`, `On failure:`, `Timeout:`, `Self-test:`, `Needed because:` (evidence with a date). A script with several hooks names the subcommand: `Hook sync: ...`. Model: `hook_note_check.sh`.
2. **Its own failure is a stated choice.** `block` (exit 2) for a check whose silence would mislead, `allow` (exit 1) for a style rule or information. Either way one line on stderr says why. Never exit 0 after a failure: that line then reaches only the debug log. The settings entry of a Python hook runs it only when the file exists (`[ ! -f X ] || python X`): python exits 2 on a missing script, which would block the prompt or the tool. Exception: a hook that guards something that cannot be undone has `"onFailure": "block"` in its entry (Claude Code 2.1.295 or later) and no such condition, so a missing script, a crash or a timeout blocks too (`private_guard.py`; ).
3. **Timeout** in the settings entry, equal to the header's, set from measured run time. Without one Claude Code waits 600 s. A hook that times out blocks only with `onFailure: block`.
4. **No loops.** A `Stop` hook that would keep Claude working checks `is_stop_repeat()` first and lets the turn end.
5. **Quiet.** No output when all is well; otherwise only what Claude must act on.
6. **Self-test** that runs the real hook as Claude Code does (JSON on stdin), with good, bad and unreadable input. The vault's hooks are rows in `hooks_selftest.py`. Before a hook is registered, break its conditions one at a time in a scratch copy: a change no case notices is a missing case or code nobody needs.

A hook is live in the open session too: write and test the new version in the scratchpad, then replace the file in one step.

## Scripts

- `hook_lib.py`: what the vault's Python hooks share (reading the event, loop guard, state per session, outputs). `tickets.py` and `shell_rule_hook.py` stay without it; its docstring says why.
- `hook_note_check.sh`: the `PostToolUse` hook (Edit|Write): note_check on the note just edited; for a MOC it first redraws that MOC's map.
- `hook_stop_note_check.py`: the `Stop` hook: note_check on the notes changed in this session and not yet checked in that version, whatever changed them; blocks the stop once per version, waits while agents run.
- `hook_reminders.py`: the `PreToolUse` hook (Edit|Write|Bash) with the reminder table `REMINDERS`: denies the first edit or shell command that writes a matching file, once per file, language or session. A new reminder is one row plus its cases in `hooks_selftest.py`. What it cannot see in a shell command: its docstring.
- `hook_review_knowledge.py`: the second `UserPromptSubmit` hook: when a prompt asks for an audit or a review, it names the reviewers in `.claude/agents/` whose definition and knowledge files Claude reads first when it judges the work itself. Blocks nothing.
- `shell_lib.py`: reads a shell command as text (its steps, the files it writes, Python code inside it); shared by `hook_reminders.py` and `transcript_report.py`.
- `hooks_selftest.py`: the self-test of the vault's hooks; runs at the close.

## Finding the next hook

`aar` and `config-audit` read `transcript_report.py`: how often each mechanical rule was broken, and the owner's short messages after Claude's work. A rule still broken often, or a correction made twice, becomes a proposal by the steps above. A hook that no longer catches anything is proposed for removal the same way.
