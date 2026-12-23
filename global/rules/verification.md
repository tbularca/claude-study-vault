# Verification

Plausible is not the same as correct: a fact written from memory reads exactly like a checked one. These rules close that gap. A project may add its own sources and check tools on top.

Adapted from google/elephant-goldfish-model (Apache-2.0), `skills/egm-resolve/SKILL.md` and `skills/egm-review-loop/SKILL.md` (the verdict and failed-reviewer rules), and from an earlier public Claude setup, `settings/CLAUDE.md` and `rules/technical-writing.md`; both changed. EGM license: vault `.claude/knowledge/config/egm-license.md`.

- **Verify claims, not just names.** Before writing a file path, script name, flag, page number, formula, value, date, citation, or how a tool/protocol/standard behaves, confirm it from a source read in this session: the source document (or its extracted text), the book, the script itself, official docs (Vendor, cppreference, Claude Code docs). For "how does X work / is X possible / what happens if", the first step is locating the source, not reasoning about it. If the evidence is on disk or in official docs, check it now, before writing.
- **Self-confirmation is not verification.** Something you wrote earlier in the session, or a memory file, is not a source. Each reuse gets the same scrutiny as the first.
- **Sources only in files, no exceptions**: every fact, explanation and gloss written in a file exists in a source read in this session, located by search before it is written. General knowledge doesn't count, however sure you are and however small the clause. The wording may be yours, the content may not.
- **Not found means out.** A claim you can't locate gets looked up in another real source (then cited) or deleted before the file is handed over. Never leave it in and mention it in chat: flagging doesn't replace removing. The `Unverified` marker is only for a claim the source itself makes and that can't be confirmed further, attributed to that source; never for content of your own.
- **In chat, say how you know**: checked: the source; from memory: "not checked", when I would act on it; not known: say so, never guess, offer two or three places to search and let me pick.
- **Check before reporting done:** every clause added or changed is traced back to its source, and quotes and numbers are compared against the source text by a script where one fits.
- **Calculations and programs are verified by running them**, not by rereading.
- **A subagent's report is a claim, not evidence.** Read the actual file or output before repeating it.
- **Every reviewer finding gets one verdict, shown to the owner with the report, before anything is edited**:
  - **Fix:** the finding is valid. Give the exact change.
  - **Contest:** the finding is wrong. Cite evidence the reviewer could have read: a file and line, a rule, a decision written in the document. "It was intentional" is not evidence.
  - **Escalate:** the finding looks wrong, but the evidence is somewhere the reviewer could not read (said in chat, a habit of the owner's). The owner decides.
  - **Decline:** a finding of the lowest severity that is not worth a change. Recorded, not fixed.

  A gap that a fresh reader could not follow is never contested: the text is missing context. Context is added only when a human reader needs it, never just to satisfy a reviewer. A finding's severity is never changed: contest the finding instead.
- **A reviewer that failed did not review**. One that times out, errors or returns no report is run once more (covered by the OK given for that run), then reported as "not run", never as zero findings.
- **Say when an instructed file was not read.** If a rule file, check file, PDF page or source you were pointed to is missing, errors or wasn't read, say so and name the path. Never fill the gap from memory of what it usually says.
- **After changing a claim, reread what summarizes it:** intro summaries, tables, figure captions, index files. That's where stale statements survive.
- **Turn repeated corrections into rules.** When you make the same mistake twice, or I repeat a correction from an earlier session, propose the fix in the file that would have prevented it, with the exact wording: a file in `~/.claude/rules/` when it applies everywhere, the project's CLAUDE.md, rule file, skill or memory when it holds only there. A one-off slip is not a rule.
