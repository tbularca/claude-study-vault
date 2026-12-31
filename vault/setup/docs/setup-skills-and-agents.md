---
tags:
  - setup
revision: 33
last_edited: 2026-12-31
---

# How the setup works: skills and agents

A **skill** is a packaged procedure: a `SKILL.md` file with the steps for one kind of task. Only its one-line description is loaded every session; the body loads when the skill starts, and Claude then follows it in the same conversation. An **agent** is a separate Claude with its own context, its own tool list and its own instructions. Claude hands it a brief, it works alone, and it returns a report. Agents keep long jobs (an essay, a network design, a full config audit) out of the main conversation. Both live in the vault's `.claude/`; how they fit into the load layers is in [[setup-overview]].

## Skills

| Skill | Starts when the owner says | What it does |
|---|---|---|
| `summary` | summarize, transcribe or solve a course file | the md transcription or `_rezolvat` solution of a course PDF ([[setup-notes-pipeline]]) |
| `book-notes` | take notes from a book or chapter | topic notes in the topic folders; plans first and waits |
| `wrapup` | wrap up, hand over, before `/clear` | saves what exists only in the conversation and writes `.claude/resume.md` |
| `pickup` | pickup, resume, after `/clear` | loads the handover, checks it is current, waits for go |
| `pending-log` | pending log, half-close | logs a finished session to `setup/logs/pending/` without committing |
| `close-session` | close, end the session | runs every check, writes the log, commits and pushes the export repos, commits the vault and `~/.claude`, reports a repo table and a vault table |
| `ticket-list` | tickets, the queue | shows or changes the ticket queue |
| `backup` | backup, did the backup run | status of the local and NFS backups, or a run now |
| `rule-change` | change, replace or remove an existing rule | finds every file and script that restates or enforces the rule, updates them in order (after a format change, the folder's reference note too), runs the gates, writes the change log |
| `setup-export` | export the setup, the system file | builds the generic setup for another vault through `setup_export.py`, cleaned of everything personal, as one Markdown file or as a folder tree in `<repos>/claude-study-vault` (its README is the vault's `setup/README.md` built for the tree, its guide `GUIDE.md`), which `--commit` pushes to GitHub after the anonymity check; reads the draft before writing it |
| `drift-report` | drift, do the project docs still match the code | runs `project_drift.py` on `projects/<name>/` against its repo, then reads only the files that changed; reports the differences and edits nothing |
| `power-of-ten` | power of ten | checks code in any language against Holzmann's ten rules for safety-critical code, worded for any language, with a stricter version for C: measures function lengths, assertions, call loops and compiler warnings, walks the rules one by one and reports in chat; changes nothing |
| `config-audit` | audit the config, full audit, partial audit | measures the setup with `config_audit.py --plan`, asks the owner how many `config-reviewer` agents, gives each a part to read in full, judges the findings files they write, applies the fixes the owner picks by script and records which files were read; a partial audit reads only files changed since their last full read |
| `grill` | grill, grill me, or when a setup or project design starts | interviews the owner in numbered rounds, each question with a recommended answer, its door and its blast radius; "yes" accepts; records every round in a memory file, keeps the design in a spec sheet (a draft before the first round when there are real options, accepted at close with the decision, design and build plan) and builds nothing until the owner says go |
| `say-again` | say again, wait what, I don't get it, nu am inteles | re-pitches the last reply: a little context first, then the same point in simpler words, with no new content |
| `aar` | only typed as `/aar` (Claude cannot start it) | reads a session's record and proposes fixes to the setup where Claude struggled, most severe first, each with door and blast radius; edits nothing until the owner picks |

`grill` and `say-again` are adapted from Matt Pocock's skill collection (`mattpocock/skills`, MIT license, kept in `.claude/knowledge/config/`). `grill` follows the original's method: the questions whose prerequisites are settled form one round, and each answer opens the next. It differs in three places. Claude looks up facts itself and asks before handing a big lookup to a subagent, every recommendation carries its door and blast radius, and each round is written to a memory file as soon as the owner answers.

Until 2026-12-15 the two skills below kept their original names, `wait-what` and `retro`. The owner renamed them after military radio and debrief practice. `say-again` takes the radio procedure word SAY AGAIN, which a listener sends when they did not understand a message. `aar` stands for After Action Review, a technique the U.S. Army developed: compare the intended outcome with the actual one, keep the practices that worked and change the ones that did not, without assigning blame (Wikipedia, "Procedure word" and "After-action review").

`aar` is adapted from the same collection. It looks at the setup, not at the work a session produced: where Claude searched too long, made a mistake a check could have caught, paid too much for a tool call or lacked information, it proposes the pointer, check or rule that prevents it next time. It also reads `transcript_report.py`: a rule broken again or a correction the owner made before moves up in severity, and its fix is a check, a permission rule or a hook. Every proposal has to point to a specific moment of the session, because the original's weakest spot is generic advice invented to fill its categories. A mechanical mistake gets a check, never only a sentence. Its frontmatter sets `disable-model-invocation: true`: the description is not loaded in any session, and only the owner can start it, by typing `/aar`. An accepted proposal that changes a rule goes through `rule-change`; the rest becomes a task or a ticket.

Two more pieces of the same collection went into knowledge files instead of skills. `config/writing-for-agents.md` holds the levers that make a text steer an agent the same way on every run: a pointer (a skill's description, a line naming a file) worded so it fires, steps kept apart from reference, each step ending on a condition the agent can check, the wanted behaviour stated next to every ban, and no sentence the model would obey anyway. `config-reviewer` reports breaches of it as its own finding type, `rule-change` writes new rules by it, and `aar` words its proposed fixes by it. The bug-hunting loop of `diagnosing-bugs` became the "Fixing a bug" section of `code/conduct.md`, which `code-developer` follows for any bug whose cause is not obvious. The loop asks for a command that reproduces the exact symptom before any theory. Then come a minimised repro, ranked hypotheses that each predict something, debug output under one prefix so it is removed with one grep, and a test that fails before the fix and passes after it.

The glossaries (Pocock's `domain-modeling` idea, after the ubiquitous language of Eric Evans's *Domain-Driven Design* ([[setup-credits]]); rule `.claude/rules/glossary.md`) are not a skill of their own: five skills and twelve agents keep them as a step. `grill` and `rule-change` write a setup term into `setup/glossaries/setup.md` the moment a round or a change settles it, with the rejected word under `_Avoid_`. `summary` and `book-notes` read the glossaries whose `folders:` hold the subject and add a term a note defines only when it is easy to get wrong (it can be confused with another term, or an agent could write a synonym instead); the first term creates the glossary. `aar` reads the setup glossary so its proposals use its terms. Change log entries, written by `wrapup`, `pending-log` and `close-session`, use the same terms (`.claude/rules/setup_docs.md`). Every agent that writes or reviews material of a subject reads its glossary: the builders (`presentation-builder`, `essay-builder`, `latex-builder`, `network-designer`, `researcher`, `code-developer`) use its terms, and the reviewers (`note-reviewer`, `presentation-reviewer`, `essay-reviewer`, `network-reviewer`, `code-reviewer`) report **term drift**, a concept the glossary names written under another word, or a glossary word used for another concept. `config-reviewer` does the same for the setup glossary.

The four session skills are described step by step in [[setup-session-lifecycle]].

## Agents

Builders write files; reviewers only read and report. A reviewer runs only when the owner asks for one, and after a builder run Claude offers one in a line. Work that fits an agent or a skill is proposed without waiting for the owner to name it. For code this means `code-developer` for new scripts over about 150 lines and bigger changes in project repos, our plugins or several files. Shorter scripts and small changes stay in the main session wherever the file is, after it has read the knowledge files for that work, as do check files and code in notes. After `code-developer`, Claude offers `code-reviewer`, and `drift-report` when the repo has docs in the vault. The `summary` and `book-notes` skills end the same way, by offering `note-reviewer`.

| Agent | Writes? | What it does | Knowledge files it reads |
|---|---|---|---|
| `code-developer` | yes | writes and fixes code in the owner's repos and new or multi-file programs, in the code style the brief names; code in notes and `_rezolvat` solutions goes with the note (main session or `note-builder`) | `code/conduct.md` (its Code styles table), the checklist for the language and the style's files; for an interface, `ui-design.md` and its style in `ui/` |
| `code-reviewer` | no | reviews code or a diff for bugs, security and best practice; a Critical names what triggers it, the wrong result and why existing guards miss it, and no findings is a valid result | same as above |
| `code-docs-builder` | yes | writes or updates the docs of a project in `projects/<name>/`, only on the owner's command, in one of four styles: `student` is a short guide by topic, without source code beyond the declarations; `learning` teaches the code (overview with a reading path, file maps, hub notes, one code-first note per source file with a practice section, changelog, a project glossary), `man` and `google` are the professional API reference (overview, one page per module, changelog, diagrams); every behaviour checked by an out-of-tree build and probes; it never draws: it lists the figures for `figure-builder` (`figures.md`, Code docs) | `code-docs/` styles (`learning-style.md`; `man-style.md` and `google-style.md`, which point to the `documentation` notes in `topic_notes/`) |
| `code-docs-reviewer` | no | reviews a project's docs against the style its overview names, the code at the Documented commit and the projects rules: runs the checks, rebuilds and reruns every example, checks each claim, errno value and changelog row, each finding with a fix | same as above |
| `config-reviewer` | its findings file only | audits its part of the Claude setup (from the `config-audit` skill) with `config_audit.py`, reads every file of it in full and lists them, each finding with a fix; besides contradictions, duplicates and stale facts it reports checks nothing runs, one concept under two names, rules whose reason is gone, one meaning in two files, files doing several jobs and loops between files; with a commit in its brief it reviews only that change, on two separate axes: the setup standards of `setup_changes.md` and the ticket that asked for it | `config/writing-for-agents.md` (also read by the `rule-change` and `aar` skills) |
| `essay-builder` | yes | writes an essay from the sources the owner names, with its skeleton and explanations | `essay-writing.md`, `source-extraction.md` |
| `essay-reviewer` | no | tears an essay apart, each problem with a fix | same as above |
| `figure-builder` | yes | draws the whole figure list of a set, in runs of at most 15 figures, for `book-notes` or `summary` (big sets, or the owner's word) and, asked first, after a `code-docs-builder` run with figure changes (also `CLASS_MODEL` and the editable drawio): each note read whole once and each figure drawn to its point (the takeaway, usually the caption), its labels confirmed in the source, its function written in the folder's generator, its preview checked against the design checklist; in notes it touches only the embed lines and captions of its own figures (decisions 0050, 0053) | `figure-design.md`; reads `figures.md` and the folder rule |
| `latex-builder` | yes | typesets a LaTeX document in `latex/<name>/` and builds the PDF | `latex/` styles, `source-extraction.md` |
| `network-designer` | yes | builds a Packet Tracer design: network spec (YAML), generated configs, topology figure | `network/conduct.md` |
| `network-reviewer` | no | checks a design against its network spec, the checklist and the networking notes | `network/conduct.md` |
| `note-builder` | yes | writes one note from its source for `book-notes`, `summary` or the scan rule (topic note, transcription, summary, scan transcription, `_rezolvat` with its code) and the explained note of a research run, in Romanian or English, on a big task or the owner's word; checks it before reporting (facts grepped in the sources, `note_check.py`, the writing criteria) and returns figure-list entries with their sources, check-file examples and glossary proposals for the main session | `note-writing.md`; reads the folder rule, `~/.claude/rules/writing.md` and `verification.md` |
| `note-reviewer` | no | reads a note without its source, restates it in its own words, and reports where a reader who has only the note gets lost; a separate writing pass flags sentences that read unclear or unclean, each with a rewrite that keeps its facts, in Romanian or English | `note-writing.md` (shared with `note-builder`); reads `~/.claude/rules/writing.md` |
| `presentation-builder` | yes | turns sources into slides, speaker notes, timing and Q&A prep; every presentation change beyond a one-line fix goes through it | `public-speaking.md`, `source-extraction.md` |
| `presentation-reviewer` | no | criticizes a presentation, each problem with a fix | same as above |
| `researcher` | only in `research/` | answers a question from web pages, each claim tied to a quote from a saved page; its lead map is the plan of the explained note `note-builder` writes next from the same pages | `source-extraction.md`, `note-writing.md` |
| `ui-designer` | yes | builds the visible part of a page, a window or a plugin's settings page in the UI style of the project, every state included, and checks it on screenshots; a new layout is shown to the owner before it is built; the logic goes to `code-developer` after it, from the connection points in its report | `ui-design.md`, `code/conduct.md` and the checklists |
| `ui-reviewer` | no | judges an interface on its own screenshots, by keyboard and with bad data, against the design rules and its style; every finding is tied to a picture and a rule | `ui-design.md`, a style in `ui/` |

## The researcher is different

The other builders work from sources the owner names; the `researcher` goes to the web. A page it saves can be the root a note derives from, but never a source of truth, which stays the owner's own files (decision 0047). Its notes are therefore leads, not sources, and three mechanisms keep them from passing as facts. Every claim carries a verbatim quote from a page saved with `.surse/web_txt.sh`, and `research_check.py` proves each quote is in its page word for word. Every note sits in `research/` with the tag `ai-research` and a fixed warning callout. And `note_check.py` fails any note outside that folder that links to a research note, so a fact reaches a real note only after Claude reads the saved page itself and cites that page. Since 2026-12-06 every run writes a second note, `<name>-explained.md`, built by `note-builder` from the saved tier 1 and tier 2 pages, ordered for learning and held to the writing criteria; it sits in `research/` with the same tag and callout, so it is a lead too (decision 0045).

The owner sets the depth of each run: quick (up to 5 saved pages), standard (up to 12) or deep (up to 25, with two independent sources for each claim of the short answer), or a number of pages. The agent runs on the Fable model, set in its definition.

## Where a note comes from

Every note a builder or a skill creates names its direct parents in the frontmatter key `derived_from`: the book, course PDF or scan it was written from, a saved web page, or another note. Text the owner pasted in chat has no file, so it is written as the marker `chat`, which counts as a root of his at tier 2. The builder writes that list by hand, in the form the docstring of `.verificare/derivations.py` sets, then runs `derivations.py --write` on the note. The script follows the parents back to the roots and adds four computed keys, which no agent writes by reasoning: `roots` (every root the note comes from), `root_depth` (1 plus the longest parent path), `root_tier` (the weakest tier among the roots) and `root_sot` (true only when every root is the owner's file). A **root** is any file Claude did not write: the owner's files, saved web pages, text extracted into `.surse/`. Its **tier** says how far it can be trusted. A saved page carries its tier on a `Tier: N` line (without one it counts as tier 3), course material is tier 1, the owner's other files tier 2, and every book has a row in `.surse/tiers.tsv`, which `book-notes` asks the owner for when he adds one. Only the owner's files are the **source of truth**, so a note built on a saved page has a root but `root_sot: false`. One exception, for one case only: the application blocks ("Unde apare in practica") of the Calculus transcriptions link saved Wikipedia pages that are never parents, so those notes keep the tier of the course (decision 0060). A change upstream never touches the note itself, so at every close `inchidere.sh` recomputes the keys of every derived note, and `note_check.py` fails a stored value that disagrees with the parents. `latex-builder` writes a `.tex` document, not a note, so it writes no keys.

## Rules around agents

Claude asks before spawning any agent: what each would do, and how many may run in parallel. A general "use agents" from the owner allows them for that task, but the count is still asked. Some agents need a full brief before they start: `essay-builder` always gets the language and the vocabulary level from the owner, `latex-builder` the style and its fields, and `code-docs-builder` the project, the mode and, for new docs, the style (`learning`, `man` or `google`) and which parts of the repo are the project's code.

What an agent reports is a claim, not evidence. Before repeating a result, Claude reads the file or the output on disk. Agents also never see the ticket queue, since its hooks run only in the main session.

## The fresh reader

The session that writes a note has read the source, so it cannot see what the note leaves out: it fills every gap from what it knows. `note-reviewer` is a reader without that knowledge. It is forbidden to open the source, and its first step is to restate the note in its own words, before it lists anything. A section it cannot restate is a blocking finding even when every term in it is defined, because a list of undefined terms does not catch a note whose parts do not connect. Its findings say what kind of thing is missing, never the content: that comes from the source, through the main session. Since 2026-12-06 it also makes a writing pass with the sentence-level criteria of `.claude/knowledge/note-writing.md` (padding, announcing instead of saying, passive or overlong sentences, calques in Romanian), and gives that pass its own verdict, CLEAN or ROUGH, because a note can be easy to follow and still read stiffly. A writing finding is the one place the reviewer writes note text: a rewrite of the quoted sentence that carries exactly its facts. The method is the comprehension reviewer of the Elephant-Goldfish Model, a plugin whose idea is that a document is written by an agent with full context and reviewed by agents with none.

## What happens to a reviewer's findings

No findings is a valid result for every reviewer: when the work holds up, the report says so, and a reviewer never invents a problem or raises a severity to fill it.

Claude gives every finding one verdict and shows the verdicts to the owner with the report, before editing anything:

| Verdict | When | What it needs |
|---|---|---|
| Fix | the finding is valid | the exact change |
| Contest | the finding is wrong | evidence the reviewer could have read: a file and line, a rule, a decision written in the document |
| Escalate | the finding looks wrong, but the evidence is somewhere the reviewer could not read | The owner's decision |
| Decline | a finding of the lowest severity, not worth a change | a record; no fix |

Three limits keep the verdicts honest. A gap that a fresh reader could not follow is never contested, since the text is what lacks the context. Context is added only when a human reader needs it, never just to satisfy a reviewer. And a severity is never changed; a finding rated too high is contested instead. A reviewer that times out, fails or returns nothing is run once more and then reported as "not run", never as a review with zero findings.

## References

Files read on 2026-12-30 (interface agents, ticket 196): `.claude/agents/ui-designer.md`, `.claude/agents/ui-reviewer.md`, `.claude/knowledge/ui-design.md`.

Files read on 2026-12-30 (`power-of-ten`): `.claude/skills/power-of-ten/SKILL.md`.

Files read on 2026-12-25 (agent routing and transcript report, ticket 170): the vault `CLAUDE.md` (Permissions), `.claude/agents/code-developer.md`, `.claude/agents/code-reviewer.md`, `.claude/skills/aar/SKILL.md`, `.claude/skills/config-audit/SKILL.md`.

Files read on 2026-12-15 (skill renames, ticket 156.1; credits, 156.2): `.claude/skills/aar/SKILL.md`, `.claude/skills/say-again/SKILL.md`, `setup/docs/setup-credits.md`, `<repos>/skills/README.md` (the Evans quote), and the web pages saved as `.surse/web/concept-aar-wikipedia.txt` and `.surse/web/concept-procedure-word-wikipedia.txt`.

Wikipedia. (n.d.). *After-action review*. Retrieved December 15, 2026, from
https://en.wikipedia.org/wiki/After-action_review

Wikipedia. (n.d.). *Procedure word*. Retrieved December 15, 2026, from
https://en.wikipedia.org/wiki/Procedure_word

Files read on 2026-12-12 (audit fixes, ticket 144.4): `.claude/agents/figure-builder.md`, `setup/decisions/0053-figure-builder-hands-over-in-runs-of-15.md`.

Files read on 2026-12-09 (figure builder, ticket #120): `.claude/agents/figure-builder.md`, `.claude/knowledge/figure-design.md`, `specs/figure-builder-spec.md` (Design), `.claude/skills/book-notes/SKILL.md` and `.claude/skills/summary/SKILL.md` (Figures).


Files read on 2026-12-22 (Calculus exception): `.verificare/derivations.py` (docstring, Exception).

Files read on 2026-12-09 (derivation keys, ticket #113): `specs/derivation-map-spec.md` (Design), `.verificare/derivations.py` (docstring), `.verificare/inchidere.sh`, `.verificare/note_check.py` (docstring), `setup/glossaries/setup.md` (Root, Source of truth, Tier), `setup/decisions/0047-a-root-is-not-a-source-of-truth.md`, `.claude/rules/surse.md` (`tiers.tsv`), `.claude/agents/note-builder.md`, `.claude/agents/essay-builder.md`, `.claude/agents/presentation-builder.md`, `.claude/agents/researcher.md`, `.claude/agents/latex-builder.md` (Files), `.claude/skills/summary/SKILL.md`, `.claude/skills/book-notes/SKILL.md`.

Files read on 2026-12-06 (research notes): `.claude/rules/research.md`, `.claude/agents/researcher.md`, `specs/research-notes-spec.md`.

Files read on 2026-12-06 (note builder): `.claude/agents/note-builder.md`, `specs/note-builder-spec.md`, `.claude/knowledge/code/conduct.md` (Who writes it).

Files read on 2026-12-06 (writing pass): `.claude/agents/note-reviewer.md`, `.claude/knowledge/note-writing.md`, `.claude/skills/book-notes/SKILL.md`, `.claude/skills/summary/SKILL.md` (Report).

Files read on 2026-12-03 (spec sheets): `.claude/skills/grill/SKILL.md`, `.claude/memory/spec-sheet-template.md` (Q1, Q8), `setup/decisions/0040-spec-sheet-is-the-one-home-of-a-design.md`.

Files read on 2026-12-02 (full audit fixes): `CLAUDE.md` (Vault structure), `.claude/agents/presentation-builder.md`, `.claude/agents/config-reviewer.md` (description).

Files read on 2026-12-02 (audit modes): `.claude/agents/config-reviewer.md`, `.claude/skills/config-audit/SKILL.md`, `.claude/memory/config-audit-modes.md`.

Files read on 2026-11-25 (audit fixes): `.claude/agents/config-reviewer.md` (Change review), `.claude/rules/setup_docs.md` (change log style), `.claude/skills/retro/SKILL.md`, `.claude/skills/close-session/SKILL.md` (setup changes step).

Files read on 2026-11-25 (retro, audit types): `.claude/skills/retro/SKILL.md`, `.claude/agents/config-reviewer.md`, and from the GitHub repo `mattpocock/skills`: `skills/engineering/retro/SKILL.md`, `docs/engineering/retro.md`; the Claude Code skills page (code.claude.com/docs/en/skills, `disable-model-invocation`).

Files read on 2026-11-25 (glossaries): `.claude/rules/glossary.md`, the glossary steps of `.claude/skills/grill/SKILL.md`, `.claude/skills/rule-change/SKILL.md`, `.claude/skills/summary/SKILL.md`, `.claude/skills/book-notes/SKILL.md`, `.claude/skills/close-session/SKILL.md`, and the glossary lines of the eleven agents named above.

Files read on 2026-11-28 (setup export tree): `.export/setup_export.py`, `.export/setup_export.yaml` (`tree`), `.claude/skills/setup-export/SKILL.md`.

Files read on 2026-12-05: `.claude/agents/code-docs-builder.md`, `.claude/knowledge/code-docs/man-style.md`, `.claude/knowledge/code-docs/google-style.md`, `.claude/rules/projects_professional.md`.

Files read on 2026-12-05 (learning style): `.claude/agents/code-docs-builder.md`, `.claude/knowledge/code-docs/learning-style.md`, `.claude/rules/projects.md`.

Files read on 2026-12-05 (docs reviewer): `.claude/agents/code-docs-reviewer.md`, `.claude/agents/network-reviewer.md` (its layout).

Files read on 2026-11-14: `.claude/skills/setup-export/SKILL.md`, `.export/setup_export.py` (docstring), `.claude/agents/note-reviewer.md`, `.claude/skills/drift-report/SKILL.md`, `.verificare/project_drift.py` (docstring), `~/.claude/rules/verification.md`, the ends of `.claude/skills/summary/SKILL.md` and `.claude/skills/book-notes/SKILL.md`, and from `github.com/google/elephant-goldfish-model`: `README.md`, `docs/designs/architecture.md`, `agents/comprehension.md`, `skills/egm-resolve/SKILL.md`, `skills/egm-review-loop/SKILL.md`, `skills/egm-drift-report/SKILL.md`.

Files read on 2026-11-25: `.claude/skills/grill/SKILL.md`, `.claude/skills/wait-what/SKILL.md`, `.claude/knowledge/config/mattpocock-skills-license.md`, and from the GitHub repo `mattpocock/skills`: `skills/productivity/grilling/SKILL.md`, `skills/productivity/wait-what/SKILL.md`, `LICENSE`. Later the same day: `.claude/knowledge/config/writing-for-agents.md`, `.claude/knowledge/code/conduct.md` ("Fixing a bug"), `.claude/agents/code-developer.md`, `.claude/agents/config-reviewer.md` (Method), `.claude/skills/rule-change/SKILL.md` (step 1), and from the repo `skills/productivity/writing-for-agents/SKILL.md`, `SKILL-MECHANICS.md`, `skills/engineering/diagnosing-bugs/SKILL.md`.
https://github.com/mattpocock/skills

Files read on 2026-11-13: the skill and agent descriptions listed in the session, the frontmatter (`tools:`) of the ten files in `.claude/agents/`, the knowledge paths named in them, `.claude/skills/*/SKILL.md` (outlines), the vault `CLAUDE.md` (agents line), `~/.claude/rules/shell-and-permissions.md` (subagents), `~/.claude/rules/verification.md`, `.claude/settings.json` (spinner tips), `.claude/agents/researcher.md` and `.claude/rules/research.md`.

Files read on 2026-12-31 (short new scripts): the vault `CLAUDE.md` (Permissions), `.verificare/hook_reminders.py`.
