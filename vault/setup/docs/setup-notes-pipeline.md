---
tags:
  - setup
revision: 20
last_edited: 2026-12-23
---

# How Claude works: from a source to a note

Most of Claude's work is turning a source (a course PDF, a handwritten scan, a book chapter) into a note in the vault. Every note goes through the same stations, whatever the folder; the folder decides only the format. The rules behind each station are in [[setup-rules-and-permissions]], the checks in [[setup-checks-and-gates]].

![[setup-note-pipeline.svg]]
*The stations of a note, left to right and top to bottom; the green band runs after every single edit.*

## 1. The source

The owner adds the source himself: course PDFs in a course's `materiale/`, scans of his handwritten notes in `cursuri_scan/`, books in the `materiale/` of a study folder. These folders are his material: Claude reads them and never modifies them.

## 2. The text

Reading a PDF page by page is expensive, so `bash .surse/extrage_txt.sh` extracts every PDF, DOCX and EPUB once into `.surse/<same path>.txt`, and Claude reads that text instead. `.surse/pagina.py "text"` finds the page a passage is on, for page links. A web page is saved as text with `.surse/web_txt.sh`, which saves nothing for an HTTP error page or a page whose text matches one already saved, and says which. Two exceptions send Claude back to the rendered page: math PDFs, where the text extraction drops minus signs and other operators (every formula and number is taken from the page image), and scans, which have no text layer at all.

## 3. The rules for this kind of note

The procedure comes from a skill, the format from the folder rule:

| Source | Skill | Folder rule | Result |
|---|---|---|---|
| course PDF (lecture, lab, exercise sheet) | `summary` | `course_pdf_transcriptions.md` | `materiale_md/<same name>.md` or `rezolvari/<same name>_rezolvat.md` |
| handwritten scan | none (the rule is the procedure) | `course_scan_transcriptions.md` | `cursuri_md/<same name>.md`, a 1:1 transcription; a homework scan gets only its solution, `rezolvari/<same name>_rezolvat.md` |
| book or long source outside the courses | `book-notes` | `cert.md`, `c_cpp.md`, `psychology.md`, `security.md`, `misc.md`, `health.md`, `development.md`, `networking.md` | topic notes in that folder |

Who writes the text depends on the size of the job. One note is written by Claude in the main session. For a big task (several notes, a chapter set, several scans) or on the owner's word, the skill, or the main session for scans, hands each file to the `note-builder` agent with a brief (path, type, scope, sources, sibling notes, folder rule). The builder writes only that file, code included, and checks it before reporting: every fact grepped in the sources, `note_check.py`, the writing criteria of `.claude/knowledge/note-writing.md`. The main session keeps everything shared and reads only what it uses: the figure and check rules and the outline of the source, never the folder rule or the full source a builder will read itself. It merges the builders' figures into one figure list (section 5), writes the check file from its list of examples, adds its proposed glossary terms, and runs the final verification (decision 0044). The homework marked in a scan goes back to the builder that transcribed it, as a follow-up brief for its `_rezolvat`, because that builder has already read the pages.

Course notes are in Romanian without diacritics, with the English technical term in parentheses at first use. The folders `cert/`, `c_cpp/`, `misc/`, `health/`, `development/`, `psychology/`, `security/`, `networking/`, `projects/`, `network_designs/` and `specs/` are in English only. Math notes follow `math_format.md` as well. Before writing a new file, Claude reads the folder rule and one existing note of the same kind, to copy its shape.

## 4. The note

A transcription of a course PDF opens with two short blocks (a summary, and why the chapter matters), then has one numbered section per topic of the source with a link to its PDF pages, and ends with what to know for the exam; math chapters add a table of techniques and a list of common mistakes. In Calculus and Algebra, each theory section ends with a collapsed callout that explains the idea from the course and from computed examples; Calculus adds a second one with real uses, where a source has them. In Calculus, every section also ends with two collapsed blocks: the intuition behind it, written only from the course and small computed examples, and, where a saved web page gives one, a real application, analogy or bit of history linked to that page. A transcription of a scan is the opposite: exactly what is on the sheet, in the same order and words, with only a short list of key formulas on top. Errors in the source are corrected in the text, and a footnote shows what the source had. Requests the owner wrote on the sheet ("de ce?") get a short collapsed answer at that spot. Foundation notions get a one-line link to the matching `matematica_baza/` section.

A worked solution (`_rezolvat`) has one section per exercise: what it tests, the steps, the answer. In Programming, from lab 8 on, each section opens with the exercise statement copied word for word from the PDF, code included, without diacritics. In Calculus, when the owner asks for a detailed explanation of one exercise, Claude rewrites that section in a longer form, written into the note with a short summary in chat: a plan first (the target form and why the method leads there), then one step per operation, each explained before its formula and checked where it can be, and the final arithmetic line by line.

A note names its sources by links: the source line under the intro links the course PDF or the book, and any other source is linked at the spot where it is used. A bibliography in APA 7 (`## Bibliografie` or `## References`) is kept only for essays, the files of a presentation folder (the presentation, its reading list and reading summaries; the slides themselves carry none), research notes, spec sheets, project docs, Claude's own docs and LaTeX documents. In both kinds, an idea taken from a source is cited once, where it first appears.

The frontmatter of a new note lists its direct parents in `derived_from`, and `derivations.py --write` adds the keys computed from them (`roots`, `root_depth`, `root_tier`, `root_sot`); [[setup-skills-and-agents]] explains them.

## 5. Figures

Figures are SVG, never ASCII art, drawn by Python scripts in `.figuri/` (one generator per course or folder, for example `gen_algebra.py`) into the `img/` folder next to the note. A figure in space may be drawn with TikZ instead (`gen_tikz.py`), where real 3D coordinates or the view angle matter (`math_format.md`, 3D figures). A curve is computed from the actual function, not sketched. Before a figure function is written, every label and arrow is tied to a place in a source, and the function's docstring names that source (`figures.md`, Source first). Only the new or changed figures are generated, and each is previewed as a PNG and looked at before it goes in the note; the preview judges only the layout. On a scan, a drawing that sits beside the text on the sheet floats beside the text in the note too. In math notes, a symbol that names an element of a figure takes that element's colour in the text, applied by `culori_figura.py`; symbols that belong together are all coloured or all black, and subscripts stay black (`math_format.md`).

Who draws is decided like who writes (decisions 0050, 0053). The builders never draw: each puts the embed line and caption in its note and lists its figures with the source place of every label, and the skill merges them into one **figure list** for the set. On a big set, or on the owner's word, `figure-builder` draws the whole list, in runs of at most 15 figures under one OK, so the design rules are loaded once per run; otherwise the main session draws. Whoever draws reads `.claude/knowledge/figure-design.md`, the design rules of Tufte, Wilke, Read, Google's illustration guidance and UML, and checks each preview against its checklist; the main session reads it only when it draws itself.

## 6. The check file

Every calculation in a note is recomputed by a check file in `.verificare/<folder>/` (SymPy for math), which `run.py` executes; C/C++ programs in notes are compiled and their printed output compared by `cpp_blocks.py`. A note with nothing to compute is listed in `fara_calcule.txt`. A wrong value in the note fails its check, and the fix goes in the note, or in the check if the note is right. A check is worth something only when its two sides are obtained independently: the result written in the note against a computation, or two different methods. An expected value recomputed the same way as the value it checks passes by construction and can never catch an error. This rule comes from the `tdd` skill of Matt Pocock's collection.

## 7. The MOC

Every note is listed in its folder's MOC (map of content, `NNN_<folder>.md`) with a one-line description, and links back to it through a `moc` property in its frontmatter. The MOC's map figure is redrawn automatically from the MOC itself.

## 8. Close and commit

At the end of the day, `close-session` runs `inchidere.sh`, which checks every changed note again, bumps its revision number, and the session is committed to git. From then on the note's history is in the git log.

## References

Files read on 2026-12-22 (explanation blocks): `.claude/rules/course_pdf_transcriptions.md` (Calculus and Algebra).

Files read on 2026-12-16 (scan homework): `.claude/rules/course_scan_transcriptions.md` (Who writes).

Files read on 2026-12-09 (derivation keys): `.verificare/derivations.py` (docstring), `.claude/skills/summary/SKILL.md`, `.claude/skills/book-notes/SKILL.md`, `.claude/agents/note-builder.md`.

Files read on 2026-12-09 (figure builder, ticket #120): `.claude/agents/figure-builder.md`, `.claude/knowledge/figure-design.md`, `.claude/skills/book-notes/SKILL.md` (Figures), `setup/decisions/0050-one-figure-builder-run-per-set.md`.

Files read on 2026-12-21 (TikZ): `.claude/rules/math_format.md` (3D figures), `.figuri/gen_tikz.py`.

Files read on 2026-12-06 (note builder): `.claude/rules/figures.md` (Source first), `.surse/web_txt.sh` (header), `.claude/agents/note-builder.md`, `.claude/skills/book-notes/SKILL.md` and `.claude/skills/summary/SKILL.md` (Who writes), `.claude/rules/course_scan_transcriptions.md`, `setup/decisions/0044-note-builder-writes-notes-for-the-skills.md`.

Files read on 2026-12-03 (spec sheets, ticket #61): the vault `CLAUDE.md` (Notes, Sources: bibliography or links), `.claude/rules/specs.md`.

Files read on 2026-11-13: the vault `CLAUDE.md` (Notes, Sources: bibliography or links, Vault structure), `.claude/rules/surse.md`, `.claude/rules/course_pdf_transcriptions.md`, `.claude/rules/course_scan_transcriptions.md`, `.claude/rules/cursuri.md`, `.claude/rules/math_format.md`, `.claude/rules/figures.md`, `.claude/rules/verificare.md`, `.claude/rules/mocs.md`, the outlines of `.claude/skills/summary/SKILL.md` and `.claude/skills/book-notes/SKILL.md`, the Scope lines of the other folder rules. Read on 2026-11-15: `.claude/rules/math_format.md` (Detailed explanations), `.claude/rules/course_scan_transcriptions.md` (Solved homework). Read on 2026-11-25: `.claude/rules/verificare.md` (Per-note check files) and, from the GitHub repo `mattpocock/skills`, `skills/engineering/tdd/SKILL.md` and `tests.md`.
https://github.com/mattpocock/skills
