---
name: config-audit
description: Audit the Claude setup of this vault with config-reviewer agents - full (every setup file) or partial (files changed since their last full read); asks the owner the agent count first. Use when the owner asks to audit or review the config, the rules or the setup, or says config audit, full audit or partial audit. For one change (a commit), brief config-reviewer directly.
---

# Config audit (full or partial)

The setup grows, so every audit measures it first and splits the reading over enough `config-reviewer` agents that every file in scope is read in full. Design: `.claude/memory/config-audit-modes.md`; decisions 0036 (coverage record) and 0037 (reading budget).

Arguments: $ARGUMENTS (`full` or `partial`; none = `partial`, which reads everything while the coverage record is empty)

## 1. Plan

Run `~/.local/share/vault-verify/bin/python .verificare/config_audit.py --plan <mode>`. It prints the always-loaded baseline every part reads, the total to read, the proposed agent count and the files of each part. `nothing to audit`: tell the owner and stop here.

## 2. Ask the count

Show the owner the mode, the total, the proposed count and one line per part (tokens, file count, the groups it holds), and ask how many agents may run at most in parallel (the subagent rule of `~/.claude/rules/shell-and-permissions.md`). For another count, rerun with `--agents N` and show the new parts before starting.

## 3. Run the parts in batches

A batch is as many parts as the owner's count. When the owner says at the start that the audit is staged (it may run out of tokens and finish in a later session), he also gives the batch size, often smaller than the count. Start one `config-reviewer` per part of the batch, in parallel. Each brief holds the mode, "you are part K of N", the part's file list exactly as printed, and in a partial audit the `## Named in unchanged files` lines of that part's files. A part that fails is handled as `~/.claude/rules/verification.md` says (a reviewer that failed).

## 4. Save each batch before the next

Nothing of a finished part may live only in the conversation, so that a session that ends mid-audit loses only the parts still running. After each batch:

1. For each report, compare its `Read in full:` list with the part's file list: a part file missing from it is "not read".
2. Run `config_audit.py --record <every Read in full file of the batch, plus the always-loaded files of the plan's baseline, which every part reads>`, before any fix, so the files the fixes change count as changed at the next partial audit. A part that did not run records nothing.
3. A report is a claim: check every finding against the file and give it a verdict (`~/.claude/rules/verification.md`: Fix, Contest, Escalate or Decline). Append the findings with their verdicts, under the part's number, to the memory the audit's ticket names as `--ref`; the first batch creates `.claude/memory/reviews-YYYY-MM-DD.md` with the audit's start date, sets it as that ref and points the Reviews line of `MEMORY.md` at it.
4. Write on the ticket which parts are done (`tickets.py set ID notes`).

**Resume** in a later session: run `/config-audit partial`. It reads only the files no finished part recorded, plus anything changed since; the findings saved so far stay in the memory for the merge.

## 5. Merge

From the memory, not the conversation: drop a finding two parts report at the same `file:line`; a topic two parts rule on differently is a contradiction finding that quotes both.

## 6. Report to the owner

Mode, parts run and not run, files read in full against files in scope, then the findings with verdicts, worst first. Nothing is edited before the owner picks the fixes; config edits need his OK. After a full audit, offer in one line that the owner run `/doctor prompt-audit` as a second opinion: Claude Code's own audit of instruction files (older-model instructions, missing files, contradictions; `.surse/web/llm-agent-config-practices-cc-memory.txt`); its findings get verdicts like the reviewers'.
