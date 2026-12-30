---
tags:
  - setup
revision: 5
last_edited: 2026-12-30
---

# How the setup works: credits for borrowed work

Much of the setup was not invented here. Some pieces copy another project's method, structure or wording: those are **adapted** pieces, and each one carries a credit line near the top of its file, in the form `Adapted from <owner>/<repo> (<license>), <file>`. Others take only a named idea or term from a person, a book or an organization, such as the one-way door or the code smell: those are **ideas**, named with their origin where this documentation explains them. Both kinds are listed here. The rule that requires it is in `.claude/rules/setup_changes.md` (Registered); the gate `credits` of `config_check.py` fails when a file says it is adapted from a repo that this note or the Credits section of the export guide does not list.

## Adapted repos

| Repo | License | What the setup took from it |
|---|---|---|
| `mattpocock/skills` (Matt Pocock) | MIT | the skills `grill` (from `grilling`), `say-again` (from `wait-what`) and `aar` (from `retro`); the knowledge file `writing-for-agents.md`; the glossary format and the decision file format; the door and blast radius labels (the "Merge Danger" section of the `pr` skill); the bug-fixing loop of the code agents (`diagnosing-bugs`); the rule against tautological checks (`tdd`); the change review and several checks of `config-reviewer` (`retro`, `domain-modeling`, `code-review`) |
| `google/elephant-goldfish-model` (Google) | Apache-2.0 | the fresh-reader method of `note-reviewer` (`agents/comprehension.md`); the `drift-report` skill (`skills/egm-drift-report/SKILL.md`); in `~/.claude/rules/verification.md`, one verdict per reviewer finding (`skills/egm-resolve/SKILL.md`) and "a reviewer that failed did not review" (`skills/egm-review-loop/SKILL.md`) |
| `affaan-m/ECC` (Affaan Mustafa, formerly `everything-claude-code`) | MIT | the confidence filter of the `code-reviewer` agent (`agents/code-reviewer.md`); the secret patterns of `.export/setup_export.py` (`agents/opensource-sanitizer.md`) |
| `an earlier public Claude setup` (the owner's own earlier setup) | none | the conduct rules and report format of the code agents; the Style section of the shell checklist; the core rules of `verification.md` (verify claims, not just names; self-confirmation is not verification; a subagent's report is a claim; reread what summarizes a changed claim); the `wrapup` and `pickup` skills; the status line |

Three licenses here ask for their text to travel with what was copied, and each text is saved once in `.claude/knowledge/config/`: `mattpocock-skills-license.md` (MIT: keep the copyright and permission notice) and `egm-license.md` (Apache-2.0: give recipients a copy of the license and mark changed files, which every EGM credit line does with "and changed"). `ecc-license.md` (MIT) travels because the secret patterns are close to ECC's own; the confidence filter is only an idea. The earlier setup is the owner's own work and has no license; the export calls it "an earlier public Claude setup".

## Ideas and terms

The table names each idea's original author, which the repos above do not always say.

| Idea | Origin | Where the setup uses it |
|---|---|---|
| One-way and two-way doors | Jeff Bezos, 2015 letter to Amazon shareholders: consequential, irreversible decisions are one-way doors, to be made slowly; most decisions are two-way doors, which "you can reopen" | the door label of every decision put to the owner (`~/.claude/rules/answer-style.md`), via Pocock's `pr` skill; [[setup-rules-and-permissions]] |
| Ubiquitous language | Eric Evans, *Domain-Driven Design*, quoted in Pocock's `skills` README: conversations and code "derived from the same domain model" | the glossaries, one agreed word per concept (`.claude/rules/glossary.md`), via Pocock's `domain-modeling` skill; [[setup-skills-and-agents]] |
| Architecture decision records | Michael Nygard, "Documenting Architecture Decisions" (2011): a short text file per decision, with its context, status and consequences | the decision files in `setup/decisions/`, via Pocock's `ADR-FORMAT.md`; [[setup-rules-and-permissions]] |
| Shotgun Surgery and Divergent Change | Martin Fowler, *Refactoring*, ch. 3, the code smells Pocock's `code-review` skill takes as its baseline | the Overlap and Many jobs finding types of `config-reviewer`; [[setup-skills-and-agents]] |
| The Power of Ten | Gerard J. Holzmann (NASA/JPL), *The Power of Ten – Rules for Developing Safety Critical Code*; the reading outside C after Better Stack's article "NASA's Power of Ten" | the ideas behind the rules the `power-of-ten` skill checks; [[setup-skills-and-agents]] |
| After Action Review | the U.S. Army: compare the intended outcome with the actual one, keep what worked, change what did not, without blame | the name of the `aar` skill; [[setup-skills-and-agents]] |
| SAY AGAIN | radio procedure words: "I have not understood your message, please say again" | the name of the `say-again` skill; [[setup-skills-and-agents]] |

Published sources that the knowledge files are built from, such as Tufte and Wilke for figures, McConnell and the Google C++ Style Guide for code, or man-pages(7) for man-style docs, are references, not borrowed parts: each knowledge file names its own in its first lines.


## References


Files read on 2026-12-15 (ticket 156.2): `.claude/rules/setup_changes.md` (Registered), `.verificare/config_lib.py` (`check_credits`), `.export/setup_export_guide.md` (Credits), `.claude/knowledge/config/mattpocock-skills-license.md`, `.claude/knowledge/config/egm-license.md`, the credit lines of `.claude/agents/note-reviewer.md`, `.claude/agents/code-reviewer.md`, `.claude/skills/drift-report/SKILL.md`, `.claude/skills/wrapup/SKILL.md`, `.claude/skills/pickup/SKILL.md`, `~/.claude/rules/verification.md` and `~/.claude/README.md`; from the local clones in `<repos>/`: `skills/README.md` (the Evans quote), `skills/skills/engineering/pr/SKILL.md` (doors), `skills/skills/engineering/code-review/SKILL.md` (the Fowler baseline), `elephant-goldfish-model/LICENSE`, `README.md`, `skills/egm-resolve/SKILL.md`, `agents/synthesizer.md`, `everything-claude-code/LICENSE` and `README.md` (the repo name), and `claude/` (`settings/CLAUDE.md`, `rules/technical-writing.md`, `skills/wrapup/SKILL.md`, `skills/pickup/SKILL.md`, `settings/statusline.sh`).

Bezos, J. P. (n.d.). *2015 letter to shareholders*. Amazon.com, Inc. Retrieved December 15, 2026, from
https://s2.q4cdn.com/299287126/files/doc_financials/annual/2015-Letter-to-Shareholders.PDF

Nygard, M. (2011, November 15). *Documenting architecture decisions*. Cognitect. Retrieved December 15, 2026, from
https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions

Wikipedia. (n.d.). *After-action review*. Retrieved December 15, 2026, from
https://en.wikipedia.org/wiki/After-action_review

Wikipedia. (n.d.). *Procedure word*. Retrieved December 15, 2026, from
https://en.wikipedia.org/wiki/Procedure_word
