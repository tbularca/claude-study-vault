---
paths:
  - ".surse/**"
  - "Y*H*_*/materiale/**"
---

# Extracted source text (`.surse/`)

Scope: `.surse/` and reading sources from `materiale/` folders. Not a format rule for notes.

- Read `.surse/<path>.txt` instead of the PDF (much cheaper). Open the PDF only for formulas, figures or scanned pages (scanned `cursuri_scan/` PDFs have no text layer).
- `extrage_txt.sh` extracts every `materiale/*.pdf` to `.surse/<same path>.txt` (pdftotext -layout, pages split by form feed), plus every `materiale/*.docx` (unzip + sed, one paragraph per line, no pages) and every `materiale/*.epub` (`epub_txt.py`: chapters in spine order, each starting with a `== <title>` line, one paragraph per line, no pages; exits with an error on DRM). Only new/changed files. Run it when I add PDFs, DOCX or EPUB. Cite EPUB passages by chapter.
- **Math PDFs (LaTeX): `.surse/` drops math operators.** pdftotext turns the minus sign, `·`, `×` and other math-font glyphs into spaces (`a( 2; 2; 1)` is really $\bar a(-2, 2, 1)$; `(a2 b3 a3 b2)` is $(a_2 b_3 - a_3 b_2)$). Use the text only to locate exercises, definitions and pages. Take every number, sign, operator and formula you write (statements of exercises, values, formulas) from the rendered page (`pdftoppm -r 110 -f N -l N -png`), never from the `.txt`.
- Some PDFs (e.g. the Smuha Cambridge Handbook in `Y1H1_ethics/materiale/`) have a font-mapped text layer where digits and headings are garbled in `.surse/`. Before citing any number, date or heading from such a file, render the page with `pdftoppm` and confirm it visually.
- `.surse/web/` = text of web sources (talk transcripts, articles, web PDFs), first lines = URL and retrieval date. Save them with `bash .surse/web_txt.sh <url> <name> [...]` (HTML through lynx, PDF through pdftotext; it prints FAIL with the reason, and saves nothing, for a page it can't fetch, an HTTP error page such as a 404, or a page whose text matches one already saved, typically a redirect copy). Cited by `.claude/knowledge/`. Not regenerable by `extrage_txt.sh` (pages may disappear); like every `.surse/*/`, it is git-ignored.
- `pagina.py "text" [-f filter]` = where a text appears: PDF page (for `#page=N` links), EPUB chapter, or DOCX (no pages); ignores case and diacritics.
- Book tools: `cpp_intro.txt` = compact `c_cpp/` book text; `rd.py` prints a book range (C++ book by line, `v1|v2` OCG by PDF page); `mark.py legend FILE` inserts the Source legend (FILE relative to `c_cpp/`, or `cert/...` from the vault root; call it this way, not via inline Python).
