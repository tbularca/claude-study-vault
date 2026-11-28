---
paths:
  - "latex/**"
---

# LaTeX documents (`latex/`)

Scope: `latex/` only.

Sources of the documents built by the `latex-builder` agent. Visible in Obsidian, which lists only the PDFs here (and the page PNGs in `build/`): `showUnsupportedFiles` is off, so `.tex`, `.bib` and `.py` are edited outside Obsidian. `.docx` and `.epub` elsewhere still show because their plugins (docxer, epub) register those extensions. The agent's style rules are in `.claude/knowledge/latex/`.

- One subfolder per document: `latex/<name>/`, `<name>` kebab-case, English. Creating it (and `build/`) is part of an approved latex-builder task: no separate OK.
- Files in it:
  - `<name>.tex`: the document. The owner may edit it by hand; the agent's `mode: edit` works on it too.
  - the bibliography file (`refs.bib`).
  - `<name>_check.py`: computes every number in the document (sympy venv). Lives here, not in `.verificare/`: it checks a document, not a note.
  - figure PDFs converted from the notes' SVGs by `.verificare/latex_figs.py`. Git-ignored (`*.pdf`); regenerate them with the same command.
- `build/`: aux files, log and page renders; `.verificare/latex_build.py` runs latexmk here (`-outdir=build`), so rebuilds are incremental. VS Code's LaTeX Workshop writes its aux files here too (`latex-workshop.latex.auxDir` = `%DIR%/build` in the VS Code user settings) and its PDF and `.synctex.gz` next to the `.tex`. Git-ignored, safe to delete.
- `<name>.pdf`: the built PDF, the only copy; every clean build copies it up from `build/`, to open in Obsidian (git-ignored, `*.pdf`). A copy goes to `~/Downloads/vault_export/` only when the owner asks.
- After editing a `.tex` by hand: `latex_build.py latex/<name> --render`, then look at the pages; if a number changed, update and run `<name>_check.py` first.
- No MOC and no notes for now; the vault rules on notes (no diacritics, tags, bibliography heading) do not apply to `.tex` files.

## Readable source

Every `.tex` here is written so the owner can open it and edit it by hand without help. Applies to new documents and to every `mode: edit` change.

- Header comment at the top of the file: what the document is, its style and variant, the build command (`latex_build.py latex/<name> --render`) and the other files that go with it (`refs.bib`, `<name>_check.py`, figure PDFs).
- The preamble is grouped by purpose (encoding and language, fonts, math, figures, bibliography, own macros), each group under a comment header; every package and macro gets a short comment saying why it is there. No unused packages.
- Every section and every non-obvious block (table, figure, aligned math, a layout tweak like `\vspace` or `\newpage`) starts with a comment saying what it does or why it is needed. Comments explain intent; they never repeat what the command already says.
- Body text: one sentence per line, a blank line between paragraphs, environments indented by two spaces. A sentence is easy to find and a change shows as one line in a diff.
- A number computed by `<name>_check.py` carries a comment naming the value it comes from (`% check: <name>_check.py, <what>`), so a hand edit knows what to rerun.
- Comments are in the language of the document (Romanian without diacritics in a Romanian document).
- An edit keeps the comments true: a changed block gets its comment updated in the same edit.
