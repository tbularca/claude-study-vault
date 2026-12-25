---
name: config-audit
description: Audit the Claude setup of this vault with config-reviewer agents - full (every setup file) or partial (files changed since their last full read); asks the owner the agent count first. Use when the owner asks to audit or review the config, the rules or the setup, or says config audit, full audit or partial audit. For one change (a commit), brief config-reviewer directly.
---

# Config audit (full or partial)

The setup grows, so every audit measures it first and splits the reading over enough `config-reviewer` agents that every file it covers is read in full. Design: `.claude/memory/config-audit-modes.md`, `specs/audit-findings-spec.md`; decisions 0036 (coverage record), 0037 (reading budget), 0062 (findings file), 0063 (records read only when changed).

Arguments: $ARGUMENTS (`full` or `partial`; none = `partial`, which reads everything while the coverage record is empty)

## 1. Plan

Run `~/.local/share/vault-verify/bin/python .verificare/config_audit.py --plan <mode>`. It prints the always-loaded baseline every part reads, the total to read, the proposed agent count, the expected cost and the files of each part. `nothing to audit`: tell the owner and stop here.

Partial is the recommended mode. When the owner asked for a full audit, show him the plan's "A partial audit would read" line next to the full one and recommend partial, unless the Claude model changed since the last full audit (the Model line of the newest `reviews-` memory): then full is right.

## 2. Ask the count

Show the owner the mode, the total, the expected cost, the proposed count and one line per part (tokens, file count, the groups it holds), and ask how many agents may run at most in parallel (the subagent rule of `~/.claude/rules/shell-and-permissions.md`). For another count, rerun with `--agents N` and show the new parts before starting. When the owner says at the start that the audit is staged (it may run out of tokens and finish in a later session), he also gives the batch size, often smaller than the count.

Once the owner gives the count, add the audit's ticket, one subticket per part and one more, "Apply the fixes the owner picks" (`tickets.py add`, then `add --parent N`), unless they exist, and claim each part before it starts. Without the last one the audit's ticket closes by itself when the last part is done.

## 3. Run the parts in batches

A batch is as many parts as the owner's count, or the batch size of a staged audit. Create the audit's folder `.claude/audits/YYYY-MM-DD/` (the start date; pre-approved), keep the output of `git status --short` for the vault and `~/.claude`, then start one `config-reviewer` per part of the batch, in parallel. Each brief holds the mode, "you are part K of N", the path of its findings file (`part-<N>.txt` in that folder), the part's file list exactly as printed, and in a partial audit the `## Named in unchanged files` lines of that part's files. A part that fails is handled as `~/.claude/rules/verification.md` says (a reviewer that failed).

## 4. Save each batch before the next

The findings files are the record of the audit, so a session that ends mid-audit loses only the parts still running. After each batch:

1. Compare `git status --short`, in the vault and in `~/.claude`, with the output kept before the batch: only the findings files are new. Anything else is reported to the owner before going on.
2. Run `audit_findings.py check` on the batch's files, then `config_audit.py --record-from <the same files>`, before any fix, so the files the fixes change count as changed at the next partial audit. A part that did not run records nothing. A part file its findings file does not list under READ IN FULL is "not read".
3. A finding is a claim: check each one against the file it names and fill in its `verdict:` (`~/.claude/rules/verification.md`: Fix, Contest, Escalate or Decline), with `reason:` for the last three. Correct the NEW text there when the finding is right and its wording is not.
4. Close the subtickets of the finished parts (`tickets.py done`).

**Resume** in a later session: run `/config-audit partial`. It reads only the files no finished part recorded, plus anything changed since; the findings files so far stay in the audit's folder for the merge.

## 5. Merge

Run `audit_findings.py list .claude/audits/YYYY-MM-DD`: every finding, worst first, then the places several findings share. Of two findings with the same fix, one gets the verdict Decline with the other's number as reason; a topic two parts rule on differently is a contradiction, escalated with both quotes.

## 6. Report to the owner

Mode, parts run and not run, files read in full against files in scope, then the findings with verdicts, worst first. Nothing is edited before the owner picks the fixes; config edits need his OK. Write his answers, the declined findings with their reasons and the Claude model of the audit (`Model: <id>`) to `.claude/memory/reviews-YYYY-MM-DD.md`, and point the Reviews line of `MEMORY.md` at it; the findings themselves stay in their files. After a full audit, offer in one line that the owner run `/doctor prompt-audit` as a second opinion: Claude Code's own audit of instruction files (older-model instructions, missing files, contradictions; `.surse/web/llm-agent-config-practices-cc-memory.txt`); its findings get verdicts like the reviewers'.

Add what the files cannot show: run `~/.local/share/vault-verify/bin/python .verificare/transcript_report.py --rules --usage --messages --since <date of the last full audit>` in the main session. Report the rules broken most, the corrections that repeat and the skills and agents that never ran, each with a proposal: a hook or a check (`.claude/rules/hooks.md`), a rewording, a removal. Unused is a question for the owner, never a verdict: some are seasonal. A break is a candidate until a few are checked by hand.

## 7. Apply and close

1. `audit_findings.py apply .claude/audits/YYYY-MM-DD --skip <the numbers the owner turned down>`. It writes nothing until every replacement fits. Do the `by hand` lines it prints yourself.
2. Run the Proof of `.claude/rules/setup_changes.md` and write the change log entries.
3. Compare the tokens the agents used, as Claude Code reported them, with `MEASURED_TOKENS_PER_AGENT` in `config_lib.py`; when the average is more than 20% away, update it and its date.
4. Close the fixes subticket; the audit's ticket closes with it. Once a session close has committed the audit's folder, delete the folder (pre-approved: git history keeps it), at the latest when the next audit starts.
