---
paths:
  - "Y*H*_*/materiale_md/**"
  - "Y*H*_*/rezolvari/**"
---

# Transcriptions and solutions of course PDFs (`Y*H*_*/materiale_md/`, `Y*H*_*/rezolvari/`)

Scope: `materiale_md/` and `rezolvari/` in the course folders only: the md version of a source from `materiale/` (lecture, lab guide) in `materiale_md/`, and solved exercise sheets / exam models / tests / homework in `rezolvari/` (`cursuri.md`, Layout). Not for handwritten scans (`cursuri_md/`, rule `course_scan_transcriptions.md`), nor for the solved homework scans in `rezolvari/` (`<subj>_t<N>_..._rezolvat.md`: `course_scan_transcriptions.md`, Solved homework), not for `matematica_baza/` notes. Procedure: the `summary` skill. Each course keeps the format its existing transcriptions already use: the common part below, plus its own section. When unsure, open the course's existing transcription named in its section and copy its shape.

## Name and tags

- Name: as in `cursuri.md` (Layout): same name as the source; solved exercise sheets, exam models and tests `<source>_rezolvat.md`, in `rezolvari/`.
- Tags: the course tag(s) from `cursuri.md` (Per course); a solution adds `rezolvat`. Transcriptions get no type tag.

## Common format (every course)

- Romanian, no diacritics, natural Romanian, beginner level, step by step.
- Title `# <C|L><N> <title of the source>`; Calculus and Algebra: `# Cap. <N> <title>`, no lecture number.
- Intro as two blockquotes: `> **Pe scurt:** ...` and `> **De ce iti trebuie:** ...`, nothing else.
- Then one source line and a `---`: `Curs: [[<file>.pdf|Cursul N, <title>]] (N pagini) · <related links>` (a lab starts with `Laborator:`). Related links: previous chapter, the lab/course pair, the exam model, the `matematica_baza/` notes it builds on.
- One numbered `## N. <topic> ([[<file>.pdf#page=N|p. N–M]])` per topic of the source, in its order. Find pages with `.surse/pagina.py`; `\|` inside tables.
- Where the source is wrong or imprecise: the correct version in the text and a footnote `[^x]` saying what the source has and where the correct version comes from (RFC, MDN, cppreference...).
- No citation per idea: the page links in the section headings say where each part comes from. A source other than the course (in a footnote or an added explanation) is linked there. Own examples and the footnotes on source errors stay.
- Then `## Pentru examen` (a lab: `## Pentru colocviu`), a short list of what to know, each item pointing to its section. It is the last section, except in math transcriptions (two summary sections follow, below).

## Calculus and Algebra (`Y1H1_calculus`, `Y1H1_algebra`)

Examples: `Y1H1_calculus/materiale_md/cap3_serii_numere_reale.md`, `Y1H1_algebra/materiale_md/cap1_vectori_liberi.md`.

- Math in LaTeX; the source line lists `Note de baza:` (the `matematica_baza/` notes used).
- Inside a section: explaining paragraphs, then the short math form (numbered method steps, a compact table of cases), then worked examples.
- **Explanation blocks, Calculus only**: each `## N` ends with two collapsed callouts. `> [!tip]- Ce se intampla de fapt`: the intuition, only from the course and own computed examples ("Exemplu propriu"), no web source. `> [!abstract]- Unde apare in practica`, if a source has one: applications, analogies or history clarifying the theory, linked to pages in `.surse/web/`. Calculations in the check file. Example: `cap6_3_derivate_partiale_diferentiabilitate.md`.
- Math summary sections, in every transcription (not in `_rezolvat` files), as the **last two sections, after `## Pentru examen`**:
  - `## Tehnici (rezumat)`: a table with three columns. *Daca vezi* = the shape an exercise shows, *Faci* = the step to apply, *Unde* = the section that explains it, as plain `§N` (the headings carry a PDF page link, so they are not linked). Row from `matematica_baza/modul.md`: `$\lvert E \rvert < r$` | `$-r < E < r$ (un interval)` | `§4`.
  - `## Greseli frecvente`: a short list of the usual mistakes on this chapter, each followed by the correct version and a small counterexample (`modul.md`: "$|-x| = x$: corect este $|-x| = |x|$. Pentru $x = -3$, ...").
- Check file `.verificare/<course>/<note>.py` for every calculation.
- Subject map: a new chapter adds its definitions, criteria and formulas to `MATH_MAP` in `.figuri/gen_math_map.py` (entry format in its docstring); then `python3 .figuri/gen_math_map.py <calculus|algebra>` and check the preview.

## Programming (`Y1H1_programming`)

Example: `Y1H1_programming/materiale_md/cap2_sintaxa_si_semantica_cpp.md`.

- The source's programs go in ```cpp blocks; every complete program (`int main`) is followed by a ```text block with its exact output, checked with `.verificare/cpp_blocks.py <note.md>`.
- Technical terms: Romanian word with the English term in parentheses **every time**, inside explanatory parentheses too (**functii** (functions); "programul (traduci algoritmul (algorithm) ...)"). Same for Computing. Only these two courses. Apply it with `python3 .verificare/termeni_en.py <note>` after writing (course and per-note term lists: its docstring; a new term goes in the course list first), then read the diff and fix words used in another sense with a per-note `-` row (lab 9: `clasa` = airplane class). `--check` must report 0. Linux parallels in one line where they help (`return 0` = `echo $?`).
- Links to `c_cpp/`: the English topic note on the same subject goes in the source line (`In english: [[<note>]]`), and a section whose topic a `c_cpp/` section covers starts with one line `In english: [[<note>#<heading>|<heading>]].` Only real matches, found by grepping the `c_cpp/` headings (example: `cap8_tablouri.md`).
- `## Pentru examen` as a numbered list with "(sectiunea N)".

## Computing (`Y1H1_computing`)

Examples: `Y1H1_computing/materiale_md/cap1_introducere_calculator.md` (course), `lab1_html_css.md` (lab).

- Technical terms every time, with `termeni_en.py`, as in the Programming section.
- Courses `C<N>` end with `## Pentru examen`, labs `L<N>` with `## Pentru colocviu`. The source line links the course to its lab and back.
- Networking and Certification overlap (URL, DNS, HTTP, ports): point it out in one line, don't re-explain it.
- Code from the lab (HTML, CSS, PHP) in fenced blocks with the language; the source's code errors are pointed out under the code ("in codul tau scrie ...").

## `_rezolvat` files (every course)

Examples: `Y1H1_programming/subiecte_examen/programming_subiect_examen-1_rezolvat.md`, `Y1H1_calculus/rezolvari/cap3_serii_numere_reale_aplicatii_rezolvat.md`.

- Title: Programming `# Programming 1 model de examen: rezolvat pas cu pas`; math `# Cap. <N> <source title>` (e.g. `# Cap. 3 Serii de numere reale, aplicatii`). Then a short paragraph: link to the PDF, what each answer contains, and how the answers were verified. Exam facts from the PDF (points, time, weight) when the source has them.
- A map of the questions first, as a table: Programming `## Harta intrebarilor` (Nr. / Tema / Raspuns / Ce trebuie sa stii); math `## 1. Harta exercitiilor` (Ex. / Ce se cere / Tehnica / Pagina).
- One section per question or group of related questions: what it tests, the steps, the answer (Calculus, on request: `math_format.md`, Detailed explanations). Programming marks traps with a bold **Capcana:** line. Programming sections open with the statement copied word for word from the PDF, code included (as a fenced block), right under the heading as `> **Enunt (din PDF):** ...`; only the diacritics go. From lab 8 on; earlier solutions stay as they are.
- Last section: what to know for the exam (`## Ce trebuie sa stii pentru examen` / `## Pentru examen`).
- Every answer checked by running it (`.verificare/<course>/<note>.py`), including answers taken from the professor's key.
- `Y1H1_english` tests: its line in `cursuri.md`.
