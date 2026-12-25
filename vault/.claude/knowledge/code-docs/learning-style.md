# Style: learning

Shared by `code-docs-builder` and `code-docs-reviewer`, read when the brief or the overview's `docs_style` names `learning`. Learning docs teach the project code and the C++ behind it, to a reader who opens the code to learn from it. The model is `projects/<learning-project>-ref/`; until its next update it lacks the parts dated 2026-12-05 below (Documented line, Reading path, Practice, changelog, glossary), and for those this file decides. <project> keeps its older subsystem notes with a `## File reference` until its next full rewrite. What every kind of project doc shares (place, names, scope, figures, verification, the backticks and real-output rules) is in `.claude/rules/projects.md`.

## The notes, in reading order

1. `<name>-overview`: In short; the `Repo:` line and the `Documented:` line (below); `## Reading path` (below); how it is built (layer figure + one paragraph that follows one real operation through every layer); class diagram of the whole project code (one frame per namespace, UML relations, legend) with a notation list, one `###` of bullets per frame and one operation followed through the classes as a numbered list; dependencies table (only what the project code uses); building and running (exact commands, out of tree, flags that matter); where it touches networking (when it does); `## Test runs` (every script and probe program the notes' output comes from, each under a run name, the practice runs included); C++ used here.
2. `<name>-project-file-map`: only the project code: tree figure colored by layer, "Which file to open for what" (task → file), table of every project file (lines, layer, what it defines, link to the heading that explains it), the project's tests and their weaknesses.
3. `<name>-file-map`: repo map figure (blue project, orange third-party, gray config), project code by folder, what the project code needs (the isolation test), third-party code as one folder-level table, build/tool/shell configuration.
4. One hub note per subsystem (<learning-project>-ref: event layer, protocol, apps, build): In short; a "Code:" line with the folders; prose sections on how it works, each with its figure; known bugs or limits; links to its file notes; `## C++ used here`.
5. One file note per source file, named after it (`<name>-socket-h`, `<name>-server-main-cpp`): In short; a "Code:" line (path, lines, hub, includes, included by); `## How it works`; `## Walkthrough`; `## Known bugs and limits`; `## Practice`; `## C++ used here`.
6. `<name>-changelog`: one entry per docs update, newest first, as in professional docs (`.claude/rules/projects_professional.md`): its commit range, one row per commit checked against the diff, not the commit message, and the notes written or changed.

## Documented line

Under the `Repo:` line the overview carries `Documented:` with the commit and the working-tree state, the form professional docs use (`Documented: commit `2515c50`, clean working tree.`; with uncommitted changes, how many files they touch). Every update moves it to the new commit and adds a changelog entry, so a reader knows which code the notes describe.

## Reading path

`## Reading path`, right after the In short block, is a numbered list of the notes in the order a first-time reader opens them, each with one clause on what it adds. A file comes after the files it includes, so the lowest layer is read first; each hub comes before its file notes; the file maps and the changelog close the list as reference. It replaces a separate list of hub links.

## Writing

- Intro block: "In short" only, no "Why you need it".
- **Walkthrough, code first**: top to bottom through the file, one `###` per block with its line range (`### address (lines 24-54)`), then a ```cpp block copied verbatim from the file (at most about 25 lines), then the explanation in short prose, bullets only for parallel items, a numbered list for a flow. The text names the code; `file:line` prefixes stay out of it (line numbers belong in the bugs table). Done when every block of the file sits right above its explanation. A quoted block with `main(` that cannot compile alone gets `<!-- fragment -->` right above it (`cpp_blocks.py`).
- **Theory links**: each C++ concept, at its first mention in a note, links the `code_notes/` heading that explains it (`[[cpp-intro-templates#5. Class templates|class template]]`).
- Prose first, reference after: explain the idea, then the details. Tables only to compare several items on the same attributes (message catalogue, known bugs, file lists).
- Known bugs: a table Bug / Trigger / Effect / Where, each row reproduced as `projects.md` (Writing) says.
- Real output is cited by its run name in the overview's `## Test runs`.
- C++ used here: the last section of every note before `## References`, mapping each language feature the code uses to its `code_notes/` note (`[[cpp-intro-templates]]`, `[[cpp-intro-concurrency]]`, ...), and the note is also linked inline where the feature first matters. Only link notes that exist; heading links only to headings checked in the target note (no `:` in headings that get linked).

## Practice

Every file note has `## Practice` after Known bugs and limits: 1-3 small changes to the file that a learner makes to see the code's behaviour move, the "little practice" that closes each lesson (`~/.claude/rules/learning.md`). Each item is numbered and gives the change (the lines to edit, before and after), the command that builds and runs it, and the expected result as the real output in a ```text block. Every change is made in a copy of the repo in the scratchpad, built and run before it is written; its script is a run in `## Test runs`. Prefer changes that confirm a claim of the note or trigger a known bug. A file with nothing to run on its own (a header only of declarations) gets a change to a program that includes it.

## Project glossary

A project with learning docs keeps its words in `setup/glossaries/<name>.md`, a single-folder glossary with `folders:` set to `projects/<name>` and `language: en` (format and what goes in: `.claude/rules/glossary.md`). Read it before writing and use its terms. Add a term when a note defines a project word that is easy to get wrong: two names for one thing in the code, or a project type named like a general concept. The source line links the note that defines it. The glossary is created with its first term, never empty, and `python3 .verificare/glossary_check.py --map` runs after every new glossary; projects have no MOC (`projects.md`, MOC), so there is no MOC line to add.

## Twin pages

When professional docs document the same repo (`projects.md`, Twin docs), a file note's "Code:" line ends with `Reference: [[<name>-<module>]]`, the module page of the same file.
