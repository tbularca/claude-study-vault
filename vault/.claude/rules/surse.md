---
paths:
  - ".surse/**"
  - "**/materiale/**"
---

# Extracted source text (`.surse/`)

Scope: `.surse/` and reading sources from `materiale/` folders. Not a format rule for notes.

- Read `.surse/<path>.txt` instead of the PDF (much cheaper). Open the PDF only for formulas, figures or scanned pages (scanned `cursuri_scan/` PDFs have no text layer).
- `extrage_txt.sh` extracts every new or changed source (PDF, DOCX, EPUB; folders and formats: its docstring) to `.surse/<same path>.txt`. Run it when I add PDFs, DOCX or EPUB. PDF pages are split by form feeds; DOCX and EPUB have no pages, so cite EPUB passages by chapter (`== <title>` lines).
- **Math PDFs (LaTeX): `.surse/` drops math operators.** pdftotext turns the minus sign, `·`, `×` and other math-font glyphs into spaces (`a( 2; 2; 1)` is really $\bar a(-2, 2, 1)$; `(a2 b3 a3 b2)` is $(a_2 b_3 - a_3 b_2)$). Use the text only to locate exercises, definitions and pages. Take every number, sign, operator and formula you write (statements of exercises, values, formulas) from the rendered page (`pdftoppm -r 110 -f N -l N -png`), never from the `.txt`.
- Some PDFs (e.g. the Smuha Cambridge Handbook in `Y1H1_ethics/materiale/`) have a font-mapped text layer where digits and headings are garbled in `.surse/`. Before citing any number, date or heading from such a file, render the page with `pdftoppm` and confirm it visually.
- `.surse/web/` = text of web sources (talk transcripts, articles, web PDFs). Line 1 is exactly `Source: <url>`, line 2 `Retrieved: <date>`, line 3 `Tier: N` (the source tier, `research.md`; a page without it counts as tier 3); a description of the page goes on a later line, never on lines 1-2. Save them with `bash .surse/web_txt.sh [--tier N] <url> <name> [...]`; a line that starts with FAIL means nothing was saved. Cited by `.claude/knowledge/`. Not regenerable by `extrage_txt.sh` (pages may disappear); like every `.surse/*/`, it is git-ignored.
- `tier_pages.py [--domains] [--write]`: writes the `Tier: N` line into saved pages from the tiers the `## References` of `research/` and `specs/` give them, or with `--domains`, into the pages still untiered from their domain's row in `tier_domains.tsv`; dry run by default. `tiers.tsv`: the tier of every book (PDF, EPUB, DOCX in a `materiale/` outside the course folders), 1 (official) or 2; when I add one, ask me which and add its row (`derivations.py` warns on a missing row); my other files: course material 1, the rest 2.
- `pagina.py "text" [-f filter]` = where a text appears: PDF page (for `#page=N` links), EPUB chapter, or DOCX (no pages); ignores case and diacritics.
