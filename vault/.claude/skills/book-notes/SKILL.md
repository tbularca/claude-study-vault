---
name: book-notes
description: Write or extend topic notes from a book or a long source outside the courses - cert/ (OCG), c_cpp/ (cpp_intro), psychology/, security/, misc/, development/ (and networking/ when it works from a source document). Use when the owner asks to summarize, rewrite, take notes from, or continue a book or chapter in one of these folders. Not for course material in Y*H*_ folders (that is the summary skill) and not for essays (essay-builder).
---

# Book to topic notes

The format, tags, fact-check policy and figure scripts live in the folder's rule file (`.claude/rules/<folder>.md`). This skill is only the procedure. Where the two disagree, the rule file wins.

Arguments: $ARGUMENTS (the book, chapter or topic, and the folder)

## 1. Load what the plan needs

Read only what this session itself uses; a builder reads its own rules and sources, so reading them here as well is paid twice.

1. Read `.claude/rules/figures.md`, `.claude/rules/surse.md` and `.claude/rules/verificare.md`: this session draws the figures and writes the check file, whoever writes the note. A new file has no earlier read to trigger them.
2. Find the extracted text in `.surse/`. If it is missing or older than the book, run `bash .surse/extrage_txt.sh`. A new book with no row in `.surse/tiers.tsv`: ask the owner "tier 1 (official) or 2?" and add its row (`surse.md`). For the plan, read only the outline of the range: the table of contents and its headings with their pages (`.surse/pagina.py`; OCG: `python3 .surse/rd.py v1|v2 P Q` on the contents pages).
3. List the existing notes of the folder that touch the topic (`grep -ril` on the key terms). New material extends them; a new note only for a new topic.
4. **Decide who writes.** For a big task (several notes or a chapter set) or when the owner asks, each note goes to the `note-builder` agent (`.claude/agents/note-builder.md`), after the subagent OK and the parallel count; the brief names the folder rule, the source range and the doubts memory, and the builder reads them. Otherwise this session writes, and reads now:
   - the folder's rule file and the reference note it names (e.g. `cert/ndp.md`, `security/arp-spoofing.md`, `psychology/dunning-kruger-effect.md`), for tone and structure;
   - the book's doubts memory (`.claude/memory/<author>-book-doubts.md`, listed in `.claude/memory/source-doubts-index.md`) when there is one; a book without one gets it at its first finding (step 5);
   - the source range in full: the text, not the PDF (OCG: `rd.py`); PDF pages only for figures, formulas or garbled text.

## 2. Plan and wait

Tell the owner which notes get created or extended (names), the book range each covers, and the figures planned. A whole book or a chapter set is a big task: give the compact report from `answer-style.md` (pages from the source, estimates marked as such). Wait for the owner's OK before creating anything.

## 3. Write

**A builder's note:** send each brief as step 1.4 decided. Its report feeds steps 4 and 5: figures from its source list, opening only those places of the source before each function is written; the check file from its examples; glossary terms and book errors from its proposals. **A note written here** follows the list below.

- Format, intro blocks, sections, tags, *Source* line and page/chapter citations exactly as the folder's rule file says.
- Every fact from the book or from a source read in this session, under the fact-check policy the folder's rule file sets for that book (callouts, what is taken as is). Web sources go to `.surse/web/` before they are cited.
- Measurable claims (values, formulas, percentages, subnet math) computed in `.verificare/<folder>/<note>.py`; commands that can run locally are run first (security). C/C++ programs get their ```text output block, checked by `cpp_blocks.py`.
- Glossary: read the glossaries whose `folders:` hold the folder (`setup/glossaries/glossary_map.md`) and use their terms. Add the terms a note defines as `.claude/rules/glossary.md` (What goes in, Where they live) says.
- No bibliography section and no APA citations: sources are named by links (vault `CLAUDE.md`, Sources). A source beyond the book is linked where it is used.
- `derived_from` in the frontmatter of every new note (`_ex` files included): the book file and any other source it uses, in the form of the `.verificare/derivations.py` docstring (Builders); an extended note gets a new source added. Then run `python3 .verificare/derivations.py --write <note>`; the other derivation keys are never written by hand.

## 4. Figures

Add a figure wherever a mechanism, flow or curve can be drawn. Tie every label and arrow to a source first (`figures.md`, Source first), then write the function in the folder's generator (named in its rule file), generate only that figure, preview it with `.figuri/preview.py`, look at the PNG, then embed it with a one-line italic caption.

## 5. Verify

1. Run `.verificare/verifica_schimbate.py`. Fix the note, or the check if the note is right, until it reports 0 problems. A changed note with nothing to compute goes in `.verificare/fara_calcule.txt`.
2. Every book error, contested or unverified claim found gets a line in the book's doubts memory naming the note (new book: create `<author>-book-doubts.md` and its line in `source-doubts-index.md`).
3. Reread each note's `In short`, tables and figure captions against the final text.
5. A note written here gets a writing pass: every sentence of its prose against `.claude/knowledge/note-writing.md`, with the criteria of its language. A builder already made this pass on its own file.

## 6. Report

State the files created or extended, the verification result (N/N passed), the doubts recorded, and anything left out of the book range. The MOC entry is added at `close-session`, not here. Offer a `note-reviewer` run in one line: a fresh reader that checks whether the notes can be followed without the book and whether their sentences read clean. It runs only on the owner's OK.
