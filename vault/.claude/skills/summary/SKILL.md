---
name: summary
description: Write the Romanian md version (transcriere, same name as the source) or a worked solution (_rezolvat) of a course material in a Y*H*_ course folder - lecture or lab PDF, book chapter, exercise sheet or exam model - into materiale_md/ (solutions - rezolvari/; Ethics readings - prezentare-N/). Use when the owner asks to summarize, transcribe, solve or "fa rezumatul/transcrierea/rezolvarea" for a course file. Not for scanned handwritten notes in cursuri_scan/ (those get 1:1 transcriptions in cursuri_md/).
---

# Course source transcription or solution

The format and naming rules live in `.claude/rules/course_pdf_transcriptions.md`, `cursuri.md`, `figures.md` and `verificare.md`. This skill is only the procedure. Where the two disagree, the rule files win.

Arguments: $ARGUMENTS (the source file, or the course and topic)

## 1. Load what the plan needs

Read only what this session itself uses; a builder reads its own rules and sources, so reading them here as well is paid twice.

1. Read `.claude/rules/cursuri.md` (names and folders, step 2), `.claude/rules/figures.md` and `.claude/rules/verificare.md`: this session names the files, draws the figures and writes the check file, whoever writes them. A new file has no earlier read to trigger them.
2. Find the extracted text in `.surse/<same path>.txt`. If it is missing or older than the source, run `bash .surse/extrage_txt.sh`. For the plan, read only the outline: the headings or exercises of the source and their pages.
3. **Decide who writes.** For a big task (a chapter set, a whole book, several solutions) or when the owner asks, each file goes to the `note-builder` agent (`.claude/agents/note-builder.md`), after the subagent OK and the parallel count; the brief names the rule and the source range, and the builder reads them. Otherwise this session writes, and reads now:
   - `.claude/rules/course_pdf_transcriptions.md`, and one existing transcription of the same course for tone and structure (e.g. `Y1H1_programming/materiale_md/cap2_sintaxa_si_semantica_cpp.md`);
   - the source in full: the text, not the PDF; PDF pages only for formulas, figures or garbled text (render them with `pdftoppm`). Math PDFs: the text loses minus signs and operators, so every number, sign and formula comes from the rendered page (`surse.md`).

## 2. Decide the type and the name

| Source | File | Tags |
|---|---|---|
| lecture, lab guide, book chapter | `<source>.md` (same name as the source) | course tag(s) only |
| exercise sheet, exam model, test | `<source>_rezolvat.md` | course tag(s) + `rezolvat` |

A transcription goes in the course `materiale_md/`, a `_rezolvat` solution in its `rezolvari/` (naming and folders: `cursuri.md`, Layout). Exception: Ethics book chapters are summaries in `prezentare-N/`, named and formatted as in `cursuri.md` (Y1H1_ethics). `Y1H1_english/`: solve tests or exercises only when the owner asks.

State the file name, the folder and the planned figures in one line and continue. Wait for the owner's OK only for a chapter set or a whole book (the big-task report of `answer-style.md`).

## 3. Write

**A builder's file:** send each brief as step 1.3 decided. Its report feeds steps 4 and 5: figures from its source list, opening only those places of the source before each function is written; the check file from its examples; glossary terms from its proposals. **A file written here** follows the list below.

- Format: `course_pdf_transcriptions.md` (common part, the course's section, `_rezolvat` files); open the course's example file it names.
- Every value, formula and program output comes from the source or from running it, never from memory. What can't be located in a source is cut; a `> [!warning] Unverified` callout (naming what would settle it) as `~/.claude/rules/verification.md` allows.
- `derived_from` in the frontmatter: the course file transcribed or solved (`"[[<source>.pdf]]"`), in the form of the `.verificare/derivations.py` docstring (Builders). Then run `python3 .verificare/derivations.py --write <file>`; the other derivation keys are never written by hand.
- Glossary: read the glossaries whose `folders:` hold the course folder (`setup/glossaries/glossary_map.md`) and use their terms. Add the terms this file defines as `.claude/rules/glossary.md` (What goes in, Where they live) says.

## 4. Figures

Add a figure wherever it makes a concept clearer. Tie every label and arrow to a source first (`figures.md`, Source first), then write the function in the course generator (`.figuri/gen_<course>.py`; a missing one is a script the task needs: create it and list it in `figures.md`), generate only that figure, preview it with `preview.py`, look at the PNG, then embed it with a one-line italic caption.

## 5. Verify

1. For every calculation or program, write the check file `.verificare/<course>/<note>.py`. A `_rezolvat` file whose answers come from the professor's key must have every answer checked by running it.
2. Run `.verificare/verifica_schimbate.py`. Fix the note, or the check if the note is right, until it reports 0 problems.
3. Reread the "Pe scurt" block and the figure captions against the final text.
4. A note written here gets a writing pass: every sentence of its prose against `.claude/knowledge/note-writing.md`, with the criteria of its language. A builder already made this pass on its own file.

## 6. Report

State the file, the verification result (N/N passed) and anything left unverified. The MOC entry is added at `close-session`, not here. Offer a `note-reviewer` run in one line: a fresh reader that checks whether the file can be followed without the source and whether its sentences read clean. It runs only on the owner's OK.
