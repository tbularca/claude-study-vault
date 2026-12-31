---
paths:
  - "Y1H1_calculus/**"
  - "Y1H1_algebra/**"
  - "foundation_math/**"
---

# Math formatting: colours, callouts, figures beside text

Scope: the math course folders (`cursuri_md/`, `materiale_md/`, `rezolvari/`, `subiecte_examen/`) and the foundation math folder. A new math course gets added to `paths:`. This adds formatting only; the content rules of each folder (1:1 transcription, section layout, `_ex` files) stay as they are.

## Colours

- **Both or neither**: symbols that belong together (i and j; an old piece and what replaces it) are all coloured or all black. A passage where everything has the same colour goes black. Subscripts stay black. The script cannot judge pairs: reread its result.
- Minimum colouring (`~/.claude/rules/writing.md`). Two cases only:
  - **Text tied to a drawing**: in the notation and calculations next to a figure, a symbol that names an element of the drawing takes that element's colour, read from the figure script in `.figuri/` (e.g. Algebra C1: a blue, b orange, a + b green, as in the parallelogram). Symbols not in the drawing stay black; the colours are those of the figure, however many it uses.
  - **Automatic**: every figure added or changed in a math note gets its text coloured in the same task, without asking. The coloured labels of the SVG give the colours; the text from the figure to the next heading, rule, figure or example is coloured with `python3 .figuri/culori_figura.py <note> [--dry]` (calls `culori_text.py`, which colours given tokens in a line range; tokens already coloured are left alone).
  - **Roles to tell apart** with no drawing: old vs new frame (C5), before vs after, what a substitution replaces (`integrale.md`); at most three colours, one meaning each in the whole note, stated in one sentence before the first coloured example (not in `cursuri_md/` transcriptions, which add no text of their own). In a substitution, blue = the old expression and its replacement (x and φ(t), x² and u), orange = dx with its factor and its replacement (2x dx and du); bounds and results stay black.
  - **Applying the colour rule to a note or folder = both passes**: the script pass for figures, then a manual pass for roles. The script cannot see roles: search the notes (`vechi`, `nou`, `inainte`, `dupa`, `substitut`, `schimbare`, primed symbols) and colour only where the two roles would otherwise be easy to confuse. List in the reply the places found and those left uncoloured, with the reason.
  - Anything else gets no colour.
- Palette of the figures (`figures.md`, `gen_svg.py`, `gen_network_notes.py`): blue `#3b82f6`, orange `#f97316`, green `#22a06b`, purple `#8b5cf6`, red `#e5484d`.
- Syntax: `\textcolor{#3b82f6}{x}` inside the math. Not `\color`: in Obsidian's MathJax it is a switch that colours everything after it.
- As the argument of `^`, `_` or a command (`\sqrt`, `\dfrac1`, `\bar`), the coloured symbol goes in braces: `e^{\textcolor{...}{u}}`, never `e^\textcolor{...}{u}` (KaTeX in md2pdf prints the raw source). `culori_text.py` adds the braces itself; after colouring, `export_check.py <notes>` reports KaTeX errors.
- Never in headings or footnotes (footnotes show the course's wrong version).
- Example (C5, change of frame): old frame blue (x, y, X, i, j, OM), new frame orange (x′, y′, X′, i′, j′, O′M), translation green (x₀, y₀, X₀, v, OO′).

## Callouts

- Each worked example in its own `> [!example] <statement as written>` callout, its whole solution inside (nested `Baza` callouts become `> > [!note]`).
- An on-sheet "(!)" remark: `> [!important] (!)`; an "Obs.": `> [!info] Obs.`. The wording inside stays as written.
- `example` and `important` render in a subtle gray (`obsidian-interface-tweaks` toggle "Subtle callouts", `md2pdf` `CALLOUT`). `Baza` stays `> [!note]`, answers to on-sheet requests stay `> [!question]-`.
- An example heading (`### Ex. 1`, `### Exercitiul 3`) becomes the callout title; a bold label (`**Exemplul 3.6:**`) too. A callout ends where the prose of the theory resumes. Inline mentions in a paragraph ("Exemplul 2.6 generalizeaza...") stay prose.
- Seminar notes (`_s`) are only exercises: no example callouts there; exercises are separated by a `---` rule instead. `Obs.` and `(!)` callouts stay.
- `_ex` files, `_rezolvat` solutions (one section per exercise; Calculus on request: Detailed explanations below) and `foundation_math/` notes (examples woven into paragraphs) keep their own format; only the colour rule applies there.

## Detailed explanations (Calculus)

When the owner asks for a detailed explanation of an Calculus exercise ("explica", "nu inteleg" or similar), that exercise's section in its `_rezolvat` file is rewritten in the form of ex. 7 in `Y1H1_calculus/rezolvari/an-mate_t6_2026-11-10_rezolvat.md`. The chat gets a short summary of what changed.

- `### Planul` first: the target form or method, and why this substitution or criterion leads there.
- Then one `### Pasul N` per operation (bounds, differential, rewriting the integrand, reading p and q...): what is done and why, before the formula; a check where one exists (counting factors, substituting back).
- Values computed earlier name where they come from; the final arithmetic is split into numbered lines.
- A figure where it shows a step (e.g. how a substitution maps the bounds).

Without such a request, solutions keep the format of their transcription rule. Algebra and `foundation_math/` are not covered.

## 3D figures: consider TikZ

Before drawing any figure in space (solids, planes, lines, surfaces, volumes), weigh TikZ (`.figuri/gen_tikz.py`, `tikz-3dplot`) and use it only where it makes sense. It does when points have real 3D coordinates, the view angle matters or labels need LaTeX: one pair of angles replaces a projection computed by hand. It does not for plane figures, graphs of one variable or schematic sketches (`gen_svg.py`, `gen_algebra.py`). TikZ hides no lines: find the faces turned away from the viewer and dash their edges. Its labels are outlines, so `culori_figura.py` cannot read them: colour the text by hand. Existing figures are not redrawn for this.

## Figures beside text

- `![[fig.svg|left]]` (or `|right`) with its caption on the next line floats the figure left (right) at 45% width, the text after it wraps beside it; each figure starts below the earlier figures and the text after it starts level with it, so the embed goes before every line meant to sit beside the drawing, a title included; headings, rules and callouts start below; inside a callout the figure floats within the box. Use it where the source shows the drawing beside text (scans: `course_scan_transcriptions.md`). A figure with no drawing on the sheet, or a wide one, stays full width.
- `![[fig.svg|center]]` centers one figure with its caption. The toggle "Center all figures" does it for every plain figure without a mark, so add `|center` only when the owner asks. Caption on the next line, then an empty line; no effect in lists and quotes.
- Reading view: side figures kept rendered ("Keep notes with side figures fully rendered", against scroll jumps), "Compact math spacing" and "Compact prose spacing" are toggles of `obsidian-interface-tweaks`. How they work, and what to check if the jumps come back after an Obsidian update: the header of its `main.js` in `.obsidian/plugins/`.

## Checks

- An inline formula with a space right inside its `$` (`$x = $`) does not render in Obsidian: write `$x =$`.
- After adding or changing colours, callouts or side figures in a math note: check with scripts only, `note_check.py` and `export_check.py` on the note (neither writes files). `md2pdf` (export or `--preview`) runs only when the owner asks for it: every run writes a PDF to ~/Downloads/vault_export.
