---
paths:
  - "projects/**"
---

# Project documentation (`projects/`)

Scope: `projects/` only (code documentation). Does not apply to `c_cpp/`, course or any other notes.

Standard doc format for every project. The reference implementation is `projects/<learning-project>/`: when unsure, copy its structure.

## Place, names, language

- The code stays in its repo (`<repos>/<name>`, never modified); only the docs live in the vault. A project made for a course still goes here, never inside the course folder; the link to the course goes in the frontmatter (`materie: "[[040_programming]]"`).
- One subfolder per project: `projects/<name>/`, figures in `projects/<name>/img/`. Note names kebab-case, prefixed with the project name (`<project>-chat-protocol.md`) so wikilinks stay unique in the vault.
- English only. Frontmatter: tags `project` plus the language tag (`c-cpp` for C/C++); no `moc` property.
- No author lines, authorship sections or committer names anywhere.

## Scope

- Ask the owner which parts of the repo are his before writing. Only those are "project code"; everything else in the repo is a "third-party library", in notes and figures alike, never "own", "adapted" or "pasted". For <project> the project code is `src/events/`, `samples/chat/`, `tests/proto/` and the chat docs. If the owner later claims another part, move it to project code in both file maps and in the repo map figure (`.figuri/gen_<project>.py repo_map`).
- Document only the project code. Third-party code gets no notes and no figures, only its folder-level rows in the full file map.
- Test whether the project really needs the third-party code: copy the project code alone into the scratchpad, build and run it, and record what the build needed (missing includes, CMake source lists) in the full file map, section "What the project code needs".

## The notes, in reading order

1. `<name>-overview`: In short; how it is built (layer figure + one paragraph that follows one real operation through every layer); links to the hub notes; class diagram of the whole project code (one frame per namespace, UML relations, legend) with a notation list, one `###` of bullets per frame and one operation followed through the classes as a numbered list; dependencies table (only what the project code uses); building and running (exact commands, out of tree, flags that matter); where it touches the Certification (when it does); `## Test runs` (every script and probe program the notes' output comes from, each under a run name); C++ used here.
2. `<name>-project-file-map`: only the project code: tree figure colored by layer, "Which file to open for what" (task → file), table of every project file (lines, layer, what it defines, link to the heading that explains it), the project's tests and their weaknesses.
3. `<name>-file-map`: repo map figure (blue project, orange third-party, gray config), project code by folder, what the project code needs (the isolation test), third-party code as one folder-level table, build/tool/shell configuration.
4. One hub note per subsystem (<learning-project>: event layer, protocol, apps): In short; a "Code:" line with the folders; prose sections on how it works, each with its figure; known bugs or limits; links to its file notes; `## C++ used here`.
5. One file note per source file, named after it (`<name>-socket-h`, `<name>-server-main-cpp`): In short; a "Code:" line (path, lines, hub, includes, included by); `## How it works`; `## Walkthrough`; `## Known bugs and limits`; `## C++ used here`. Model: `projects/<learning-project>/`; <project> keeps its older subsystem notes with a `## File reference`.

## Writing

- Intro block: "In short" only, no "Why you need it".
- **Walkthrough, code first**: top to bottom through the file, one `###` per block with its line range (`### address (lines 24-54)`), then a ```cpp block copied verbatim from the file (at most about 25 lines), then the explanation in short prose, bullets only for parallel items, a numbered list for a flow. The text names the code; `file:line` prefixes stay out of it (line numbers belong in the bugs table). Done when every block of the file sits right above its explanation. A quoted block with `main(` that cannot compile alone gets `<!-- fragment -->` right above it (`cpp_blocks.py`).
- **Theory links**: each C++ concept, at its first mention in a note, links the `c_cpp/` heading that explains it (`[[templates#5. Class templates|class template]]`).
- Prose first, reference after: explain the idea, then the details. Tables only to compare several items on the same attributes (message catalogue, known bugs, file lists).
- Every identifier, type, file name, byte string or anything with `<`, `>`, `_` or `\` goes in backticks, captions included: a bare `handler<T>` is read by Obsidian as an HTML tag and breaks the line.
- Known bugs: a table Bug / Trigger / Effect / Where, each row reproduced against the built program or marked "(code reading)". Say how it was reproduced (the input, the output or the assert line).
- Real output beats description: paste actual program output and capture results in ```text blocks and cite the run by its name in `## Test runs`. A message is an annotated hex dump, never a raw `strace` line: header bytes grouped by field with the field names under them, then the payload bytes with their characters, lines under 80 characters.
- C++ used here: the last section of every note before `## References`, mapping each language feature the code uses to its `c_cpp/` note (`[[templates]]`, `[[concurrency]]`, ...), and the note is also linked inline where the feature first matters. Only link notes that exist; heading links only to headings checked in the target note (no `:` in headings that get linked).

## Figures

- Generated by `.figuri/gen_<name>.py` (helpers from `gen_cert.py`, bit layouts from `gen_hdr.py`), `save(..., out="projects/<name>/img")`, each figure previewed before use.
- Use the figure type that fits: class diagram (UML boxes, `«template»` stereotype), sequence diagram (with notes and loop frames), state machine (planned vs implemented), timing diagram (high = running/true), flowchart for dispatch logic, header/payload layouts in the TCP-header style with a real byte dump, layer stack, include graph, file tree, repo map.
- Escape `<`, `>`, `&` in every label (`esc()`); validate all SVGs as XML after generating.

## Verification

- Every behavior claim is checked against the code or by building and running it (out-of-tree build in the scratchpad, never inside the repo). Build status comes from the compilers' dependency files, not from `#include` lines.
- Docs against a repo that changed later: the `drift-report` skill. It finds the repo from the line "Repo: `<repos>/<name>`" of the overview, so every project keeps that line.

## MOC

- None for now. Do not create one without asking. If it comes back: one section per project, every note once, in reading order (overview, project file map, file map, hubs, each followed by its file notes).
