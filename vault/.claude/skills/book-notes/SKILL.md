---
name: book-notes
description: Write or extend topic notes from a book or a long source outside the courses - cert/ (OCG), c_cpp/ (cpp_intro), psychology/, security/, misc/, development/ (and networking/ when it works from a source document). Use when the owner asks to summarize, rewrite, take notes from, or continue a book or chapter in one of these folders. Not for course material in Y*H*_ folders (that is the summary skill) and not for essays (essay-builder).
---

# Book to topic notes

The format, tags, fact-check policy and figure scripts live in the folder's rule file (`.claude/rules/<folder>.md`). This skill is only the procedure. Where the two disagree, the rule file wins.

Arguments: $ARGUMENTS (the book, chapter or topic, and the folder)

## 1. Load the rules and the source

1. Read the folder's rule file, plus `.claude/rules/figures.md`, `.claude/rules/surse.md` and `.claude/rules/verificare.md`. A new file has no earlier read to trigger them.
2. Read the book's doubts memory (`.claude/memory/<author>-book-doubts.md`, listed in `.claude/memory/source-doubts-index.md`) when there is one. A book without one gets it at its first finding (step 5).
3. Find the extracted text in `.surse/`. If it is missing or older than the book, run `bash .surse/extrage_txt.sh`. Read the text, not the PDF (OCG: `python3 .surse/rd.py v1|v2 P Q`). Open PDF pages only for figures, formulas or garbled text. Locate pages or chapters with `.surse/pagina.py`.
4. Read the reference note the rule file names (e.g. `cert/ndp.md`, `security/arp-spoofing.md`, `psychology/dunning-kruger-effect.md`) for tone and structure.
5. List the existing notes of the folder that touch the topic (`grep -ril` on the key terms). New material extends them; a new note only for a new topic.

## 2. Plan and wait

Tell the owner which notes get created or extended (names), the book range each covers, and the figures planned. A whole book or a chapter set is a big task: give the compact report from `answer-style.md` (pages from the source, estimates marked as such). Wait for the owner's OK before creating anything.

## 3. Write

- Format, intro blocks, sections, tags, *Source* line and page/chapter citations exactly as the folder's rule file says.
- Every fact from the book or from a source read in this session, under the fact-check policy the folder's rule file sets for that book (callouts, what is taken as is). Web sources go to `.surse/web/` before they are cited.
- Measurable claims (values, formulas, percentages, subnet math) computed in `.verificare/<folder>/<note>.py`; commands that can run locally are run first (security). C/C++ programs get their ```text output block, checked by `cpp_blocks.py`.
- Glossary: read the glossaries whose `folders:` hold the folder (`setup/glossaries/glossary_map.md`) and use their terms. A term a note defines that passes the filter of `.claude/rules/glossary.md` (What goes in) gets an entry in that glossary, linked to the section that defines it; the first term creates the glossary (`.claude/rules/glossary.md`).
- No bibliography section and no APA citations: sources are named by links (vault `CLAUDE.md`, Sources). A source beyond the book is linked where it is used.

## 4. Figures

Add a figure wherever a mechanism, flow or curve can be drawn. Write the function in the folder's generator (named in its rule file), generate only that figure, preview it with `.figuri/preview.py`, look at the PNG, then embed it with a one-line italic caption.

## 5. Verify

1. Run `.verificare/verifica_schimbate.py`. Fix the note, or the check if the note is right, until it reports 0 problems. A changed note with nothing to compute goes in `.verificare/fara_calcule.txt`.
2. Every book error, contested or unverified claim found gets a line in the book's doubts memory naming the note (new book: create `<author>-book-doubts.md` and its line in `source-doubts-index.md`).
3. Reread each note's `In short`, tables and figure captions against the final text.

## 6. Report

State the files created or extended, the verification result (N/N passed), the doubts recorded, and anything left out of the book range. The MOC entry is added at `close-session`, not here. Offer a `note-reviewer` run in one line: a fresh reader that checks whether the notes can be followed without the book. It runs only on the owner's OK.
