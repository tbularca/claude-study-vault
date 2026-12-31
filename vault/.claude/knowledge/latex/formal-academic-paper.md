# Style: formal academic paper

Read by `latex-builder` when the brief names `style: formal-academic-paper`.
A paper in one of four variants, typeset to the rules of the international style
it names or of the faculty template.

## Extra brief fields

- `variant`: `ieee`, `apa`, `ro-faculty` or `article`. Missing: stop and report it.
- `columns`: `1` or `2`. Optional; missing means `1` (see Columns).

## Notes to read

The rules are in four vault notes; read the ones the variant needs before writing:

- `topic_notes/latex-for-papers.md`: build chain, packages, templates, known pitfalls.
- `topic_notes/academic-paper-layout.md`: page, fonts, alignment, headings, tables, figures per style.
- `topic_notes/academic-paper-writing.md`: structure (IMRaD), sentence style, tense, citations.
- `topic_notes/reguli-lucrari-academice-romania.md`: the faculty's diploma format, Romanian diacritics and numbers, Romanian template.

## Templates

Copy the matching `% file:` block from the notes and change only what the content
needs: `ieee-paper.tex` (ieee), `apa-student.tex` (apa), `lucrare-ro.tex`
(ro-faculty and article; for an article in English, with English as its only babel
language and without the Romanian settings), plus `refs.bib`. A block's `% build:` line, if
present, is the build command. `.verificare/topic_notes/latex-for-papers.py` keeps those
blocks compiling; never edit the notes themselves.

## Columns

Rule: one column in every variant, unless the brief says
`columns: 2`. Long displayed equations and multi-line derivations break badly in
a narrow column.

- `ieee`: the template's `IEEEtran` sets two columns, so add `onecolumn` to the
  class options: `\documentclass[conference,onecolumn]{IEEEtran}`. IEEE itself
  always prints two columns, and the HOWTO calls `onecolumn` useful only for
  drafts (Shell, 2015, Sec. II-G): with `columns: 1`, say in the report that a
  submission to IEEE needs two.
- `apa` (`stu` mode) and `ro-faculty` / `article` (`article` class) are one column
  as templated; change nothing.
- `columns: 2`: `ieee` keeps the template class line as it is; `article` and
  `ro-faculty` add `twocolumn` to the class options (Oetiker et al., 2021,
  Table 1.2); `apa` switches to `jou` mode, apa7's two-column journal layout
  (Weiss, 2022, Sec. 4.1).

## Citations

- `ieee`, `ro-faculty` and `article`: numbered, `biblatex` `style=ieee` or `style=numeric`, in
  order of first citation.
- `apa`: `apa7` class with `biblatex`.
- Protect capitals in `.bib` titles with braces (`{TeX}`).

## Figures: grayscale only

Rule: figures use black, white and gray only, no colour.
Elements are told apart by style, never by shade alone where a style fits.

- Each curve or data series gets its own line style (solid, dashed, dotted,
  dash-dotted) and, for series with points, its own marker (circle, square,
  triangle).
- Regions and bars: clearly different gray levels or fill patterns, plus labels on
  the figure where they fit.
- The legend or the caption names the series by style ("solid", "dashed").
- Graphs are vector: pgfplots/TikZ in the `.tex`, or a vector PDF, never a bitmap.
  The IEEEtran HOWTO prefers EPS or PDF in vector form, which does not pixelize
  when magnified; bitmaps only for photos (Shell, 2015, Sec. X-A).
- The vault's SVG figures are in colour, so every figure from a source note is
  redrawn in pgfplots/TikZ: the same curves (computed from the same functions as
  its `.figuri/` script), ranges, points and labels as the note's figure, labels
  translated to the document's language, nothing added. Only an SVG that already
  has no colour is converted with `latex_figs.py` as it is.
- A 3D surface uses `colormap/blackwhite`, so the colorbar shows the height scale
  in gray.
- Check: look at every figure page in the `--render` PNGs; no colour may show.
  `--gray` renders the same pages in grayscale, to compare when in doubt.

## Romanian documents

- Text with diacritics (a PDF is not a vault note).
- Built with LuaLaTeX (`latexmk -lualatex`) and `fontspec`, never pdflatex + `T1`:
  pdflatex gives no hyphenation in words with ș or ț.
- Romanian last in the babel options, except with `style=apa`, which has no
  Romanian language file: there English goes last.
- Thousands separator: `\sisetup{group-separator={.},group-minimum-digits=4}`.
- For `ro-faculty`, say in the report that the faculty's official template is a Word
  file and LaTeX needs the coordinator's agreement.

## Gap marker

A gap the argument needs: `[MISSING SOURCE: <what>]`, in Romanian
`[LIPSA SURSA: <ce>]`.
