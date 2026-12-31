# The setup: what it is and what it is made of

To build a setup like this one in your own vault, start with [GUIDE.md](GUIDE.md): it tells your Claude how to adapt it to you. The people and projects it builds on are listed in [CREDITS.md](CREDITS.md).

For more: the how-it-works notes, [setup-overview](vault/setup/docs/setup-overview.md), [setup-session-lifecycle](vault/setup/docs/setup-session-lifecycle.md), [setup-rules-and-permissions](vault/setup/docs/setup-rules-and-permissions.md), [setup-notes-pipeline](vault/setup/docs/setup-notes-pipeline.md), [setup-skills-and-agents](vault/setup/docs/setup-skills-and-agents.md), [setup-checks-and-gates](vault/setup/docs/setup-checks-and-gates.md), [setup-credits](vault/setup/docs/setup-credits.md).

## What this is

This is Claude Code set up as one student's assistant for studies and code, working inside an Obsidian vault, exported without the notes and without anything personal to the original owner. Everything that makes it behave that way is plain text and scripts: global rules in `~/.claude/` that load in every project (here in `global/`), and the vault's own `CLAUDE.md`, folder rules, skills, agents and check scripts (here in `vault/`). A session starts from the last log and the ticket queue, and the last open session closes with `close-session`, which runs every check of the vault and commits the work. This README is generated from the original vault at every export, so its lists and numbers match what this repository holds.

![One session of Claude, from start to close](vault/setup/docs/img/setup-session-grid.svg)

*One session: read a column for one moment, a row for one question. The files at the bottom carry over to the next session.*

## At a glance

- **Skills:** 14.
- **Agents:** 18.
- **Rules:** 24 (5 global, 19 vault folder rules).
- **Scripts:** 22 (.verificare 22), 10,909 lines of code.
- **Checks:** 42 config checks (22 of them gates).
- **Hooks:** 8.

## Modes and key concepts

These are the agreed words of the setup, each meaning one thing in the config, in the scripts and in chat, as the original vault's setup glossary defines them.

### Sessions

- **Handover**: The mid-session save before `/clear` or a long break, made by the `wrapup` skill; the next session starts from it with `pickup`.
- **Half-close**: Ending a finished session while other sessions are still open: the `pending-log` skill writes its log entry to `setup/logs/pending/` and commits nothing.
- **Close**: Ending the last open session of the day with the `close-session` skill, which merges the pending log entries, runs the exports that commit and push the export repos, and commits the vault and `~/.claude`.
- **Export repo**: A repo in `<repos>/` that a vault export script fills, commits and pushes to GitHub itself, after an anonymity check of what it pushes: the plugin repos of `plugin_export.py` and `claude-study-vault`, the only repos there that the owner does not commit.
- **Anonymity check**: The check an export script runs before it pushes an export repo: every commit GitHub does not have yet must be by the identity of `.export/setup_export.yaml` (the owner's full name and personal email), with no `forbidden_personal` word and no secret shape in its message or in a file it changes; a failure pushes nothing.
- **Secret shape**: The form of a private key, token, API key or password, which the export scripts search for because a word list cannot hold a key that leaked.
- **Ticket**: One of Claude's own tasks (setup, scripts, folders, plugins, vault upkeep; never faculty work) waiting in `.claude/tickets.yaml`, changed only through `tickets.py`: deferred work, or one part of a big task split before work starts (then a subticket).
- **Parent ticket**: A ticket split into subtickets, which from then on holds them and does no work of its own; a ticket that is not split stays an ordinary ticket. "Ticket" alone also works beside "subticket".
- **Subticket**: One part of a split ticket, numbered under its parent ticket as parent.index (123.1, 123.2, ...), its only id; also called a child ticket. When it is moved it gets a new id, and the old one only points to it.

### Hooks

- **Hook**: A script Claude Code runs by itself at an event, such as an edit or the end of a reply, whether or not Claude remembers the rule behind it.
- **Hook standard**: The six points every hook meets: a header, a stated choice for its own failure, a timeout, no loops, no output when all is well, and a self-test that runs the real hook.
- **Reminder table**: The rows of `hook_reminders.py`, each a condition on the file about to be written and a text that stops the edit or shell command once.

### Rules and decisions

- **Path-scoped rule**: A rule file in `.claude/rules/` that loads when a file matching its `paths:` is read or edited.
- **Folder rule**: A path-scoped rule, named for the folder or folders its `Scope:` line gives; it applies only there. The size cap counts every file in `.claude/rules/` as one.
- **Always-loaded text**: The config that loads in every session: both `CLAUDE.md` files, the global rules, `MEMORY.md` and the descriptions of every skill and agent without `disable-model-invocation: true`; it shares one size budget.
- **Door**: How drastically a decision affects the system, judged without git: a two-way door stays cheap to undo because nothing grows on top of it; a one-way door is one other parts come to depend on, so walking it back means redoing that work. Every decision put to the owner that changes files states it.
- **Blast radius**: What a decision touches: the files, folders or config it changes.
- **Decision file**: One past decision of the setup in `setup/decisions/`, kept because it would surprise a reader without context and involved a real trade-off; it states its door, blast radius and source.
- **Change log**: The record of every change to the setup, one file per day in `setup/changelog/`.
- **The owner's material**: The "added by me" folders (`materiale/`, `cursuri_scan/`, `daily_notes/`): read, never modified.

### Checks

- **Gate**: A mechanical check that needs no judgement; `config_check.py` runs the gate checks at every close, and a problem is reported to the owner and listed under Open / next, without stopping the close.
- **Candidate**: A line a report-level check prints, which the `config-reviewer` agent confirms as a finding or dismisses.
- **Proposal**: A fix to the setup that `aar` puts to the owner, traced to a moment of the session; nothing changes until the owner picks it.
- **Planted defect**: A known error a self-test puts in a fake vault or config, to prove that the check meant to catch it still does.
- **Change review**: A `config-reviewer` run on one change (the diff since a commit), reported on two separate axes: the setup standards of `setup_changes.md` and the ticket or design the change came from.
- **Findings file**: The file in which one `config-reviewer` agent of a full or partial audit hands over its findings, each fix as exact old and new text, for the script that checks and applies them.
- **Full audit**: A `config-reviewer` audit in which every setup file in its Scope is read in full, except decisions and book errata unchanged since their last full read, split over as many agents as the measured size needs.
- **Partial audit**: A `config-reviewer` audit of only the setup files whose content changed since the coverage record last saw them read in full, plus files it has never seen.
- **Loop**: Config files that point to each other for the same content, or skills and agents that hand work to each other, so the content lives nowhere or a run can bounce; `config-reviewer` reports it from the `cycles` candidates.
- **Coverage record**: The list of setup files with the content each had when an audit last read it in full; a partial audit reads what differs from it.
- **Check file**: The script that verifies the calculations of one note, at `.verificare/<folder>/<note>.py`.
- **Glossary**: A file in `setup/glossaries/` that records one agreed word per concept, so notes, config, code and chat use the same word; it is read on demand before writing in its area, never always loaded.
- **Term drift**: A reviewer's finding that a concept a glossary names is written under another word, or that a glossary word is used for another concept.
- **Group glossary**: A glossary whose `folders:` frontmatter lists more than one folder, so the notes of several similar subjects share one agreed word per concept.
- **Code style**: A named set of rules for how code is written, chosen per task: `professional` (the code rule and the language checklists).
- **Spec sheet**: The one design document of an idea or project worked out with Claude, from draft (the options, with how to build each and what it gains and costs) to accepted (the choice, the design, the build plan); file `<topic>-spec.md`.
- **Figure list**: The list of figures a set of notes needs, one entry per figure (file name, what it shows, the source place of every label), merged by the calling skill from the note builders' reports and drawn by `figure-builder` in runs of at most 15 figures, or by the session itself when the set is not big.
- **Network spec**: The YAML block inside a design note `network_designs/<name>/<name>.md` that describes the network; `net_check.py` validates it, and the configs and figures are generated from it, never hand-edited.

### Derivation

- **Root**: A file whose content Claude did not write, where a derivation chain starts: a file the owner gives (book, PDF, picture, DOCX, EPUB, his own notes), a saved web page, or text extracted into `.surse/`. Not the same as a source of truth.
- **Source of truth (SoT)**: the owner's own files: what he gives Claude (books, course PDFs, scans, pictures) and the notes he writes himself. Every source of truth is a root; a root Claude saved, such as a web page, is not a source of truth. Abbreviated SoT in the derivation key `root_sot`, true when every root of a note is a source of truth.
- **Tier**: The trust level of a root, 1 (primary) to 3 (blogs, forums, marketing), as the researcher defines it; the owner's files are never 3: course material is 1, the rest 2, official books listed at 1.

## Session flow skills

A session after a handover starts with `pickup`. It ends in one of three ways: `wrapup` hands over mid-session, `pending-log` half-closes a finished session while others stay open, and `close-session` closes the last one and commits. More: [setup-session-lifecycle](vault/setup/docs/setup-session-lifecycle.md).

- [pickup](vault/.claude/skills/pickup/SKILL.md): Start a session from the handover that wrapup left in .claude/resume.md - read it, check it is still current, load what it says to read, then stop and wait for the owner's go-ahead.
- [wrapup](vault/.claude/skills/wrapup/SKILL.md): Mid-session handover - check whether anything from this session exists only in the conversation, save it to durable places, and write the resume message to .claude/resume.md.
- [pending-log](vault/.claude/skills/pending-log/SKILL.md): Half-close a finished session without committing - its own checks and MOC entries, and a log entry in setup/logs/pending/ for close-session to merge.
- [close-session](vault/.claude/skills/close-session/SKILL.md): Close the last open session of the day in this vault - close checks, pending-log merge, session log, commit of everything.

## Other skills

A skill is a written procedure. Its description is listed in every session, and the whole file loads when a task calls for it. More: [setup-skills-and-agents](vault/setup/docs/setup-skills-and-agents.md).

- [aar](vault/.claude/skills/aar/SKILL.md): After Action Review of a session - find where Claude struggled and propose fixes to the setup (checks, pointers, rules, tools), most severe first, each traced to a moment of the session.
- [book-notes](vault/.claude/skills/book-notes/SKILL.md): Write or extend topic notes from a book or a long source outside the courses, in the topic folders.
- [config-audit](vault/.claude/skills/config-audit/SKILL.md): Audit the Claude setup of this vault with config-reviewer agents - full (every setup file) or partial (files changed since their last full read); asks the owner the agent count first.
- [drift-report](vault/.claude/skills/drift-report/SKILL.md): Compare the docs in projects/\<name>/ with the code in <repos>/\<name> and report only where they differ.
- [grill](vault/.claude/skills/grill/SKILL.md): Interview the owner in numbered rounds about a plan or design until nothing is left silently assumed - each question with a recommended answer and its door and blast radius, "yes" accepts.
- [power-of-ten](vault/.claude/skills/power-of-ten/SKILL.md): Check code in any language against the Power of Ten, Gerard J.
- [rule-change](vault/.claude/skills/rule-change/SKILL.md): Change, reverse or remove a rule of the setup (a CLAUDE.md, rule file, skill or agent) everywhere it is restated or enforced, so no old version survives.
- [say-again](vault/.claude/skills/say-again/SKILL.md): Re-pitch the last reply that did not land - a little context first, then the same point in simpler words, without new content.
- [summary](vault/.claude/skills/summary/SKILL.md): Write the Romanian md transcription or the worked solution (_rezolvat) of a course file in a Y\*H\*_ course folder (lecture or lab PDF, book chapter, exercise sheet, exam model).
- [ticket-list](vault/.claude/skills/ticket-list/SKILL.md): Show or change the ticket queue of Claude work (.claude/tickets.yaml) - prints it like the session-start welcome screen.

## Agents

An agent is a separate Claude with its own instructions and tools, started for one task; the owner is asked before any agent runs. The groups come from each agent's file: a name ending in `-reviewer` makes a reviewer; a name ending in `-builder`, or Write or Edit in its `tools:` line, makes a builder. Each line ends with whether the agent only reads or also writes, and the knowledge files it reads. More: [setup-skills-and-agents](vault/setup/docs/setup-skills-and-agents.md).

### Builders

- [code-developer](vault/.claude/agents/code-developer.md): Senior developer for any language with a checklist in .claude/knowledge/code/. Use it to implement, fix or refactor code in the owner's project repos (<repos>/\<name>) and to write new or multi-file programs. (writes; knowledge: `code/.`, `code/conduct`)
- [code-docs-builder](vault/.claude/agents/code-docs-builder.md): Writes or updates the docs of a code project in projects/\<name>/ in a style of .claude/knowledge/code-docs/ - learning (teaching notes per file), a short student guide, or the professional API reference, man or google. Brief - project, mode (new or update), and for new the style and the project-code scope; ask the owner for what is missing. (writes; knowledge: `code-docs/`)
- [essay-builder](vault/.claude/agents/essay-builder.md): Writes a university essay from the sources the owner names, in Romanian or English, with its skeleton and explanations. The brief must state language, vocabulary option (student formal, student natural, full formal), question, length, sources and output path; ask the owner the language and vocabulary option every time, and any other missing field, before invoking. (writes; knowledge: `essay-writing`, `source-extraction`)
- [figure-builder](vault/.claude/agents/figure-builder.md): Draws the figure list of a set of notes - writes each figure function in the folder's generator, previews the SVG and checks it against figure-design.md. For book-notes and summary on a big set, after a code-docs-builder run with figure changes (asked first), or when the owner says figure-builder. (writes; knowledge: `figure-design`, `code-docs/student-style`)
- [latex-builder](vault/.claude/agents/latex-builder.md): Typesets a LaTeX document in latex/\<name>/ from the sources the owner names, or edits one there, and builds its PDF. The brief must state style (.claude/knowledge/latex/), the style's own fields, language, sources and title (edit mode - the .tex path and the change); ask the owner for any that is missing before invoking. (writes; knowledge: `latex/`, `source-extraction`)
- [network-designer](vault/.claude/agents/network-designer.md): Network engineer that builds and changes network designs in network_designs/ for Packet Tracer - requirements to a network spec in YAML, then generated IOS configs and topology figure. Invoke when the owner asks to design, extend or fix a network, a topology, an addressing plan or device configs, or asks for an editable draw.io diagram of a design. (writes; knowledge: `network/conduct`)
- [note-builder](vault/.claude/agents/note-builder.md): Writes one note from its source (topic note, transcription, summary, scan, _rezolvat with code, research explained), and self-checks it. For book-notes and summary on a big task, several scans at once, or when the owner says note-builder. (writes; knowledge: `note-writing`, `code/conduct`)
- [presentation-builder](vault/.claude/agents/presentation-builder.md): Presentation writer and speaking coach - turns source files the owner names into a talk in Romanian without diacritics - slide text for PowerPoint, speaker notes, timing and Q&A prep, from those sources only. Invoke when the owner asks to build, outline, rewrite or rehearse a presentation, talk or speech (beyond a one-line fix), or asks for PPT text. (writes; knowledge: `public-speaking`, `source-extraction`)
- [researcher](vault/.claude/agents/researcher.md): Web researcher - answers a question from several web pages and writes one research note in research/, every claim quoted from a saved page. The brief must state the question, what it is for, the depth (quick, standard or deep) and the note name; ask the owner for any that is missing before invoking. (writes; knowledge: `source-extraction`, `note-writing`)
- [ui-designer](vault/.claude/agents/ui-designer.md): Interface designer that builds the visible part of a page, window or plugin settings page (HTML, CSS, layout, states) in the UI style of the project and checks it on screenshots. The brief names the style. (writes; knowledge: `ui-design`, `code/conduct`)

### Reviewers

- [code-docs-reviewer](vault/.claude/agents/code-docs-reviewer.md): Reviews the docs of a code project in projects/\<name>/ against the style its overview names (.claude/knowledge/code-docs/ - learning, student, man or google), the code at the Documented commit and the projects rules; rebuilds and reruns the examples out of tree. Read-only. (read-only; knowledge: `code-docs/`)
- [code-reviewer](vault/.claude/agents/code-reviewer.md): Expert code reviewer for any language with a checklist in .claude/knowledge/code/. Use this agent to review a commit, a range, working-tree changes, or given files for correctness, undefined behaviour, security, error handling and the language's best practices. (read-only; knowledge: `code/.`, `code/conduct`)
- [config-reviewer](vault/.claude/agents/config-reviewer.md): Auditor of the vault's Claude setup (config, rules, skills, agents, knowledge, memory, settings, tickets). Started by the config-audit skill, one agent per part of a full or partial audit, or briefed directly to review one change (a commit) against setup_changes.md and its ticket. (writes; knowledge: `config/writing-for-agents`)
- [essay-reviewer](vault/.claude/agents/essay-reviewer.md): Burn-me critic for an essay, from essay-builder or the owner - weak thesis, unsupported or uncited claims, padding, words above the chosen vocabulary level - each with a concrete fix. Read-only. (read-only; knowledge: `essay-writing`, `source-extraction`)
- [network-reviewer](vault/.claude/agents/network-reviewer.md): Senior network engineer reviewing a design in network_designs/ - runs net_check.py, walks the design checklist item by item, and checks the generated configs against the network spec and the vault's networking notes. Read-only. (read-only; knowledge: `network/conduct`)
- [note-reviewer](vault/.claude/agents/note-reviewer.md): Fresh reader for a note - restates it without the source and reports where a reader with only the note gets lost (undefined terms, unexplained names, missing steps, parts that do not connect) and which sentences read unclean. Read-only. (read-only; knowledge: `config/egm-license`, `note-writing`)
- [presentation-reviewer](vault/.claude/agents/presentation-reviewer.md): Brutal critic for presentations from presentation-builder - unclear, unsupported, too long or off-audience parts, each with a concrete fix. Read-only. (read-only; knowledge: `public-speaking`, `source-extraction`)
- [ui-reviewer](vault/.claude/agents/ui-reviewer.md): Critic for an interface (page, window, plugin settings page) - takes its own screenshots, uses it by keyboard and with bad data, and checks it against ui-design.md and its UI style, each finding with a fix. Read-only. (read-only; knowledge: `ui-design`, `code/javascript`)

## Rules

Global rules in `~/.claude/rules/` load in every project; a vault folder rule loads when a file under its folder is read or edited, and applies only there. A global rule is listed with the bold names that open its bullets; a folder rule with its Scope line and the paths that load it. More: [setup-rules-and-permissions](vault/setup/docs/setup-rules-and-permissions.md).

- [answer-style.md](global/rules/answer-style.md) (global): Answer style: Neutral, no verdict on me or my ideas · Wrong is said first · Pushback changes an answer only · Big tasks only · Decisions state door and blast radius · Work out loud, compactly · Plain and direct · No emojis · and 4 more
- [code.md](global/rules/code.md) (global): Code: Language checklists · Header · Comments say why, not what · English only · Names carry meaning · Layout · Plain over clever · Compound assignment · and 2 more
- [shell-and-permissions.md](global/rules/shell-and-permissions.md) (global): Permissions, shell and tools: Ask before · External services: ask first, every time · Subagents: ask first, every time · No need to ask · Fixes outside the task get asked first · Leave existing code as it is · Git · Literal paths · and 2 more
- [verification.md](global/rules/verification.md) (global): Verification: Verify claims, not just names · Self-confirmation is not verification · Sources only in files, no exceptions · Not found means out · In chat, say how you know · Check before reporting done · Calculations and programs are verified by running them · A subagent's report is a claim, not evidence · and 5 more
- [writing.md](global/rules/writing.md) (global): Writing: Style for any file I'll read · Romanian: natural Romanian, not translated English · Natural language is mandatory, in Romanian, in English and in every summary · Clear over short · One topic per paragraph · Context for anything new · Minimum text colour · Config and logs in English, always
- [bibliography.md](vault/.claude/rules/bibliography.md) (`research/`, `specs/`, `projects/`, `setup/docs/`, `Y*H*_*/prezentare-*/`, `Y*H*_*/evaluare_continua-*/`): the files that end with a bibliography, in `research/`, `specs/`, `projects/`, `setup/`, `prezentare-N/` and `evaluare_continua-N/` (essays). Which files need one and where to cite is in the vault `CLAUDE.md`, Sources; this file holds only the format of an entry.
- [course_pdf_transcriptions.md](vault/.claude/rules/course_pdf_transcriptions.md) (`Y*H*_*/materiale_md/`, `Y*H*_*/rezolvari/`, `Y*H*_*/subiecte_examen/`): `materiale_md/`, `rezolvari/`, `subiecte_examen/` in the course folders only: the md version of a source from `materiale/` (lecture, lab guide), and solutions: exercise sheets / tests / homework in `rezolvari/`, exam papers in `subiecte_examen/` (`cursuri.md`, Layout). Not for handwritten scans (`cursuri_md/`, rule `course_scan_transcriptions.md`), nor for the solved homework scans in `rezolvari/` (`<subj>_t<N>_..._rezolvat.md`: `course_scan_transcriptions.md`, Solved homework), not for foundation math notes. Procedure: the `summary` skill. Each course keeps the format its existing transcriptions already use: the common part below, plus its own section. When unsure, open the course's existing transcription named in its section and copy its shape.
- [course_scan_transcriptions.md](vault/.claude/rules/course_scan_transcriptions.md) (`Y*H*_*/cursuri_md/`, `Y*H*_*/cursuri_scan/`, `Y*H*_*/rezolvari/*_t[0-9]*_rezolvat.md`): `cursuri_scan/` and `cursuri_md/` in the course folders only, plus the solved homework scans in `rezolvari/` (Solved homework). Not for PDF transcriptions (`materiale_md/`, rule `course_pdf_transcriptions.md`): no "Pe scurt", no sections per topic, no Tehnici/Greseli frecvente here.
- [cursuri.md](vault/.claude/rules/cursuri.md) (`Y*H*_*/`): the `Y*H*_*/` course folders only: layout, naming, per-course facts and course MOCs. The format of the md files has its own rule per subfolder: `materiale_md/` → `course_pdf_transcriptions.md`, `cursuri_md/` → `course_scan_transcriptions.md`.
- [figures.md](vault/.claude/rules/figures.md) (`.figuri/`, `**/img/`): every figure in the vault (`.figuri/` scripts and all `img/` folders). Covers how figures are made, not how the notes around them are written.
- [glossary.md](vault/.claude/rules/glossary.md) (`setup/glossaries/`): the glossaries and their map, all in `setup/glossaries/`. Format adapted from mattpocock/skills (MIT), `GLOSSARY-FORMAT.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`.
- [hooks.md](vault/.claude/rules/hooks.md) (`.verificare/hook*`, `.claude/settings.json`): every Claude Code hook of the setup: `.verificare/hook*`, the hook commands of `.verificare/tickets.py`, `~/.claude/shell_rule_hook.py`, and their entries in `.claude/settings.json` and `~/.claude/settings.json`. The standard adapts ideas from the hooks of affaan-m/ECC (MIT); no code is copied.
- [latex.md](vault/.claude/rules/latex.md) (`latex/`): `latex/` only.
- [math_format.md](vault/.claude/rules/math_format.md) (the math folders): the math course folders (`cursuri_md/`, `materiale_md/`, `rezolvari/`, `subiecte_examen/`) and the foundation math folder. A new math course gets added to `paths:`. This adds formatting only; the content rules of each folder (1:1 transcription, section layout, `_ex` files) stay as they are.
- [mocs.md](vault/.claude/rules/mocs.md) (`[0-9][0-9][0-9]_*.md`, `**/[0-9][0-9][0-9]_*.md`): MOC files (`NNN_*.md`), `001_materii.md` and the `moc` property of notes. Not a format rule for the notes themselves.
- [network_designs.md](vault/.claude/rules/network_designs.md) (`network_designs/`): `network_designs/` only. Does not apply to any other folder.
- [projects.md](vault/.claude/rules/projects.md) (`projects/`): `projects/` only (code documentation). Does not apply to any other notes.
- [projects_professional.md](vault/.claude/rules/projects_professional.md) (`projects/<learning-project>/`): the `projects/` folders whose docs are professional, listed in `paths:` above. A student guide in a `student-style/` subfolder follows `student-style.md` instead; only its export line below applies to it. A new project that gets professional docs adds its folder to `paths:`. `projects.md` still applies (place, names, scope, writing, figures, verification).
- [research.md](vault/.claude/rules/research.md) (`research/`): `research/` only. Every research run writes two notes from the web pages it saves: the lead map `<name>.md` by the `researcher` agent, and the explained note `<name>-explained.md` by the `note-builder` agent. English, kebab-case names, no MOC and no `moc` property. Nothing here applies to any other folder.
- [setup_changes.md](vault/.claude/rules/setup_changes.md) (`.claude/skills/`, `.claude/agents/`, `.claude/knowledge/config/`, `.claude/settings.json`, `.claude/budget.tsv`, `.verificare/*.py`, `.verificare/*.sh`, `.export/`, `.backup/*.py`, `.figuri/gen_setup_*.py`): every file that steers Claude in this vault: `.claude/` (rules, skills, agents, knowledge, `settings.json`, `budget.tsv`), the scripts in `.verificare/`, `.export/` and `.backup/`, the setup map generators in `.figuri/`, the vault `CLAUDE.md` and every tracked file of `~/.claude`. Not for notes. Rule files and the other knowledge files are not in `paths:` because they are read during note and code work; a rule is changed through the `rule-change` skill, which ends with this list, and before a knowledge file is edited, this list is read.
- [setup_docs.md](vault/.claude/rules/setup_docs.md) (`setup/docs/`, `setup/changelog/`, `setup/decisions/`, `setup/README.md`): `setup/` only. Documentation of Claude's setup, in English, tag `setup`, no `moc` property. The how-it-works notes end with `## References`; `setup_brain.md` and the change log have none, nor do the files below that say so. `note_check.py` enforces these forms; its docstring lists what it skips.
- [specs.md](vault/.claude/rules/specs.md) (`specs/`): `specs/` only. Format: its Format section.
- [surse.md](vault/.claude/rules/surse.md) (`.surse/`, `**/materiale/`): `.surse/` and reading sources from `materiale/` folders. Not a format rule for notes.
- [verificare.md](vault/.claude/rules/verificare.md) (`.verificare/`): `.verificare/` check files and scripts. Not a format rule for notes. One line per script: what it does and when it runs; options and edge cases are in each script's docstring (read it before using an option not named here).

## Scripts by folder

The scripts check, so a result comes from a run rather than from rereading; each prints only problems plus a total. This export holds the core ones: what the edit hook, the close and the gates run.

### .verificare/

- [audit_findings.py](vault/.verificare/audit_findings.py): Check, list and apply the findings files of a config audit.
- [config_audit.py](vault/.verificare/config_audit.py): Measure the Claude config, list candidates for the config-reviewer agent, and plan a config audit: its scope, its parts and the coverage record.
- [config_check.py](vault/.verificare/config_check.py): Gate at session close: fail when the Claude config has a mechanical problem.
- [config_lib.py](vault/.verificare/config_lib.py): Shared checks of the Claude config: discovery of the config files plus a registry of checks, used by config_check.py, config_audit.py and config_selftest.py.
- [glossary_check.py](vault/.verificare/glossary_check.py): Glossaries of the vault: their format, the words they reject, and the map that lists them.
- [hook_lib.py](vault/.verificare/hook_lib.py): What the vault's Python hooks share: reading the hook event, the Stop loop guard, per-session state, and the outputs Claude Code reads.
- [hook_note_check.sh](vault/.verificare/hook_note_check.sh): PostToolUse hook (Edit|Write, set in .claude/settings.json): runs note_check.py on the note that was just edited.
- [hook_reminders.py](vault/.verificare/hook_reminders.py): PreToolUse hook: reminds Claude of a rule that depends on the path of the file it is about to write, by denying the call once; the same call then passes.
- [hook_review_knowledge.py](vault/.verificare/hook_review_knowledge.py): UserPromptSubmit hook: when the owner asks for an audit or a review, tells Claude which checklists to read before it judges anything itself.
- [hook_stop_note_check.py](vault/.verificare/hook_stop_note_check.py): Stop hook: runs note_check.py on the notes changed since Claude's last stop, whatever changed them, and sends Claude back once if they have problems.
- [inchidere.sh](vault/.verificare/inchidere.sh): Automatic steps of the session close: runs every vault check in order and prints only the problems plus a short summary per step.
- [lib.py](vault/.verificare/lib.py): Helpers for the per-note check files in .verificare/.
- [moc_check.sh](vault/.verificare/moc_check.sh): MOC drift check: compares every folder MOC with the notes on disk.
- [note_check.py](vault/.verificare/note_check.py): Form checks on vault notes: links, diacritics, banned words, tags, names, figure captions.
- [project_drift.py](vault/.verificare/project_drift.py): Compare the project docs in projects/\<name>/ with the repo they describe and print only where the two differ (drift).
- [revizie.py](vault/.verificare/revizie.py): Keep the `revision` and `last_edited` frontmatter properties of the notes.
- [run.py](vault/.verificare/run.py): Run the vault's per-note check files and report the failed checks.
- [schimbate.py](vault/.verificare/schimbate.py): List the .md notes changed since the last session close.
- [setup_changes.py](vault/.verificare/setup_changes.py): List the changes to Claude's setup since the last commit, or check that the change log documents every one of them.
- [shell_lib.py](vault/.verificare/shell_lib.py): Read a shell command as text: its simple commands, the files they change, and the files that Python code inside it writes.
- [tickets.py](vault/.verificare/tickets.py): Ticket queue of Claude's own tasks in the vault (never faculty work), shared by every session and agent.
- [verifica_schimbate.py](vault/.verificare/verifica_schimbate.py): Check only the notes changed since the last session close (or the notes given).

## What runs on its own

Hooks in the settings files run a script on an event, without being asked. At the last close of a session, `inchidere.sh` runs the close steps below in order. More: [setup-checks-and-gates](vault/setup/docs/setup-checks-and-gates.md).

### Hooks

- **UserPromptSubmit** (`.claude/settings.json`): [tickets.py](vault/.verificare/tickets.py) `sync`: Ticket queue of Claude's own tasks in the vault (never faculty work), shared by every session and agent.
- **UserPromptSubmit** (`.claude/settings.json`): [hook_review_knowledge.py](vault/.verificare/hook_review_knowledge.py): UserPromptSubmit hook: when the owner asks for an audit or a review, tells Claude which checklists to read before it judges anything itself.
- **SessionStart** (`.claude/settings.json`): [tickets.py](vault/.verificare/tickets.py) `welcome`: Ticket queue of Claude's own tasks in the vault (never faculty work), shared by every session and agent.
- **PostToolUse (Edit|Write)** (`.claude/settings.json`): [hook_note_check.sh](vault/.verificare/hook_note_check.sh): PostToolUse hook (Edit|Write, set in .claude/settings.json): runs note_check.py on the note that was just edited.
- **PreToolUse (Edit|Write|Bash)** (`.claude/settings.json`): [hook_reminders.py](vault/.verificare/hook_reminders.py): PreToolUse hook: reminds Claude of a rule that depends on the path of the file it is about to write, by denying the call once; the same call then passes.
- **Stop** (`.claude/settings.json`): [hook_stop_note_check.py](vault/.verificare/hook_stop_note_check.py): Stop hook: runs note_check.py on the notes changed since Claude's last stop, whatever changed them, and sends Claude back once if they have problems.
- **PreToolUse (Bash)** (`~/.claude/settings.json`): `shell_rule_hook.py`
- **PreToolUse (^Artifact$|^mcp__claude-artifacts__(publish_version|publish_files|edit_version|upload_asset|copy_file|copy_asset|create_from_type|db_write|db_write_files|db_str_replace)$)** (`~/.claude/settings.json`): `private_guard.py artifact`

### Close steps of [inchidere.sh](vault/.verificare/inchidere.sh)

1. `.verificare/vault_map.py`: Compare the vault's real folders with the Vault map in CLAUDE.md.
2. [.verificare/glossary_check.py](vault/.verificare/glossary_check.py): Glossaries of the vault: their format, the words they reject, and the map that lists them.
3. [.verificare/config_check.py](vault/.verificare/config_check.py): Gate at session close: fail when the Claude config has a mechanical problem.
4. `.verificare/config_selftest.py`: Prove that every check of config_lib.py still catches what it is for.
5. [.verificare/setup_changes.py](vault/.verificare/setup_changes.py): List the changes to Claude's setup since the last commit, or check that the change log documents every one of them.
6. `.export/setup_export.py`: Build the setup export: the Claude setup of this vault, cleaned of everything personal, for someone who wants the same system in their own vault.
7. `.verificare/setup_export_selftest.py`: Prove that every build check of .export/setup_export.py still catches what it is for.
8. `.verificare/plugin_shared_check.py`: Check that the code our Obsidian plugins share is identical in each.
9. `.verificare/push_check_selftest.py`: Prove that the anonymity check before a push still catches what it is for.
10. `.verificare/plugin_release_selftest.py`: Prove that plugin_export.py tags and releases a plugin only when it should.
11. `.export/plugin_readme.py`: Check the READMEs of our Obsidian plugins, and show them on one page about as GitHub does.
12. `.verificare/plugin_readme_selftest.py`: Prove that the checks of the plugins' READMEs, pictures and GIFs catch planted defects.
13. `.verificare/tickets_selftest.py`: Self-test of tickets.py: runs a copy of it on a fake vault and checks the subticket rules (decisions 0051, 0052; specs/ticket-subtickets-spec.md), the move command, and that plain tickets still work.
14. `.verificare/audit_findings_selftest.py`: Self-test of audit_findings.py on a fake vault with planted mistakes.
15. `.verificare/shell_rule_hook_selftest.py`: Self-test of ~/.claude/shell_rule_hook.py, the hook that blocks heredocs and inline Python outside bypass mode.
16. `.verificare/private_guard_selftest.py`: Self-test of ~/.claude/private_guard.py and git-hooks/dispatch, which keep private files from being pushed or published.
17. `.verificare/hooks_selftest.py`: Self-test of the vault's Claude Code hooks and of hook_lib.py: runs each real hook the way Claude Code does (its command line, the event as JSON on stdin) and checks the exit code and the output.
18. `.verificare/transcript_report_selftest.py`: Self-test of transcript_report.py: runs a copy of it on made-up transcripts in a fake home folder and compares every verdict and count with the planted ones.
19. `.verificare/backup_age.py`: Warn when the last finished backup of a destination is too old.
20. [.verificare/tickets.py](vault/.verificare/tickets.py): Ticket queue of Claude's own tasks in the vault (never faculty work), shared by every session and agent.
21. [.verificare/moc_check.sh](vault/.verificare/moc_check.sh): MOC drift check: compares every folder MOC with the notes on disk.
22. `.figuri/gen_moc_map.py`: Map of a MOC, generated from the MOC itself: its ## sections, ### groups and - \[\[note]] entries.
23. `.figuri/gen_math_map.py`: Map of the subject matter (harta materiei) for the math folders, above the MOC map.
24. `.figuri/gen_setup_map.py`: Map of Claude's setup in this vault, drawn from the files on disk.
25. `.figuri/gen_setup_flow.py`: Flow map of Claude's setup in this vault: what triggers what, drawn from disk.
26. `.verificare/setup_readme.py`: Write setup/README.md: what the setup is and every part of it, read from the disk.
27. `.verificare/figure_drift.py`: Check that every figure generator still draws exactly the committed figures.
28. `.verificare/materii.py`: Regenerate the `## Materii` section of 001_materii.md from its headings, one two-column table per year.
29. `.verificare/cuvinte_eseu.py`: Set the `words` property of an essay (frontmatter `essay: true`).
30. [.verificare/revizie.py](vault/.verificare/revizie.py): Keep the `revision` and `last_edited` frontmatter properties of the notes.
31. [.verificare/schimbate.py](vault/.verificare/schimbate.py): List the .md notes changed since the last session close.
32. [.verificare/verifica_schimbate.py](vault/.verificare/verifica_schimbate.py): Check only the notes changed since the last session close (or the notes given).
33. `.verificare/derivations.py`: Compute where a note's content comes from: its roots, its distance from them, its trust.
34. [.verificare/note_check.py](vault/.verificare/note_check.py): Form checks on vault notes: links, diacritics, banned words, tags, names, figure captions.
35. `.verificare/note_check_selftest.py`: Prove that every check of note_check.py still catches what it is for.

## State and records

What carries over between sessions lives in files, never only in the conversation. More: [setup-overview](vault/setup/docs/setup-overview.md).

- `tickets.yaml`: the queue of Claude's setup and vault work, changed only through `tickets.py`. 0 open.
- `session logs`: one session log per day; a later session the same day appends its own `## Session N`.
- `change log`: every change to the setup, one file per day.
- `decisions`: one past decision per file, with its trade-off, door and blast radius.
- `glossaries`: one agreed word per concept, listed in the glossary map.
- `memory`: vault-specific memory in git, one `MEMORY.md` index line per topic; the memories themselves are not in this export.

## References

The lists and numbers are read from the original vault at every export, by the generator of its own README run for this repository: only the files this repository holds are listed and linked, and a close step whose script is not here is named without a link. The fixed text comes from the original vault's rules and docs and the header of its export script.
