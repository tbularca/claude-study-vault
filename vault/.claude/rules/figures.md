---
paths:
  - ".figuri/**"
  - "**/img/**"
---

# Figures

Scope: every figure in the vault (`.figuri/` scripts and all `img/` folders). Covers how figures are made, not how the notes around them are written.

- CLI output and binary/bit-alignment examples stay code blocks, not figures.
- Excalidraw drawings (Obsidian plugin), only when the owner asks for one: `<name>.excalidraw.md` in the folder of the note it illustrates, kebab-case, uncompressed JSON, embedded with `![[<name>.excalidraw]]` plus the italic caption when a companion note exists. Edited by hand in Obsidian, so no generator and no `figure_drift.py` coverage. A drawing counts as a note for navigation: where its folder has a MOC, the MOC lists it and it carries the `moc` property (`mocs.md`). It has no prose, so it follows no folder template and has no bibliography; `note_check.py` checks its name without `.excalidraw`, the folder's tags and the `moc` property.
- Stored in the `img/` subfolder of the note's folder, kebab-case names, embedded with `![[name.svg]]` plus a one-line italic caption saying what to look at. Labels in the note's language.
- Math notation in figure text goes through `ms()` (`gen_cert.py`): `a_n`, `n^2`, `x_{AB}` become real sub/superscripts. Never leave `_` or `^` as raw text in a label.
- Colors readable on light and dark themes: gray axes/text, blue/orange/green curves. Plot curves computed from the actual function.
- `figure_selection.py`: `draw_selected(ALL, sys.argv[1:])`, the figure-name selection every generator that takes figure names uses; an unknown name stops with exit 1. A new generator calls it instead of its own loop.
- Generate only the figures you created or changed (call the script with the figure function names, e.g. `python3 .figuri/gen_svg.py fig_name`); never regenerate others.
- Before naming a new figure, check that the name is free in the target `img/` folder: `save()` overwrites an existing figure with the same name.
- `save()` writes a figure where it already exists in the vault, else to the script's default `img/` folder, or to `out=` when given.
- **Source first**: before a figure function is written, every label, arrow and grouping in it is tied to a place in a source read in the session (the note's source, or the output of a run for a measured figure), and the function's docstring names that source. A label no source supports is left out, and no example name (a file, a host, a process) is invented where the source gives none. The visual check below then judges only the layout.
- Visual check: only new or modified figures, one at a time (`python3 .figuri/preview.py <file.svg>` → PNG in `.figuri/_preview/`, then view it).
- Design: what makes a figure good, and the checklist each preview is checked against, is in `.claude/knowledge/figure-design.md`; whoever draws reads it, the main session only when it draws itself.
- Who draws a set (decisions 0050, 0053), for `book-notes` and `summary`: merge the figures of the set (the builders' reports, and those of notes written in the session) into one figure list in the scratchpad, in the format of `.claude/agents/figure-builder.md` (The brief). For a big set, or when the owner asks, one `figure-builder` run draws the whole list, after the subagent OK; its brief names the list, the generator, the tuple of the set and the sources. A run draws at most 15 figures; after each run, count the unmarked entries of the list and start another run with the same brief until none is left. Otherwise the session reads `figure-design.md` and, per entry: Source first, the function in the generator, only that figure generated, its preview checked against the checklist, the embed line and caption added where the note has none.
- Code docs: `code-docs-builder` never draws; its report lists the figures, and the session runs `figure-builder` on them after the subagent OK, whatever their number (how: both agents).

## The scripts in `.figuri/`

A generator takes figure function names as arguments unless its row says otherwise. `config_check.py` fails when a script here is named in no config file, or a named one is gone.

| Script | What it draws | Where, and arguments |
|---|---|---|
| `gen_svg.py` | math figures (the `Plot` class) | `matematica_baza/img/` and others |
| `gen_cert.py` | Certification figures; its box and line helpers are used by most other generators | `cert/img/`; some older figures of `security/`, `psychology/`, `misc/` and `development/` through `out=` |
| `gen_hdr.py` | Certification protocol headers, laid out from the RFC: `grid()` 32-bit rows, `strip()` frames, `nest()` ASN.1 structures | `cert/img/` |
| `gen2.py`, `gen3.py`, `gen4.py`, `gen5.py` | older math figures | |
| `gen_algebra.py` | Algebra course figures | `Y1H1_algebra/img/`; a few in `Y1H1_calculus/img/` and `matematica_baza/img/` |
| `gen_algebra2.py` | Algebra figures of the foundation notes | `matematica_baza/img/` |
| `gen_programming.py`, `gen_programming_en.py`, `gen_stack_steps.py` | Programming and C/C++ figures | `Y1H1_programming/img/`, `c_cpp/img/` |
| `gen_ethics.py` | Ethics figures | `Y1H1_ethics/img/` |
| `gen_schelet.py` | the diagram of an essay skeleton, from its `-schelet.md` file | nearest `img/`; argument = that file |
| `gen_computing.py` | Computing figures | `Y1H1_computing/img/` |
| `gen_english.py` | English figures | `Y1H1_english/img/` |
| `gen_<project>.py` | <project> project figures | `projects/<project>/img/` |
| `gen_<learning-project>_ref.py` | <learning-project>-ref figures (learning docs of the old code); reuses `gen_<project>.py`'s UML, sequence and flowchart helpers | `projects/<learning-project>-ref/img/` |
| `gen_<learning-project>.py` | <learning-project> figures (professional docs of the rewrite): class diagram, modules, wait cycle; the class diagram is data, `CLASS_MODEL`, also read by `gen_drawio.py --uml`; reuses `gen_<project>.py` and `gen_<learning-project>_ref.py` helpers | `projects/<learning-project>/img/` |
| `gen_networking.py` | networking notes | `networking/img/` |
| `gen_misc.py` | new misc notes | `misc/img/` |
| `gen_health.py` | health notes: Huberman "Protocols" figures | `health/img/` |
| `gen_research.py` | the figures of explained research notes, from the builder's plan (`research.md`) | `research/img/` |
| `gen_development.py` | development notes, and the C++ notes moved to `c_cpp/` | `development/img/`; a new C++ figure passes `out=CPP_OUT` (`c_cpp/img/`) |
| `gen_psychology.py` | psychology notes: Nolan, Hughes, Willink figures | `psychology/img/` |
| `gen_pom.py` | Housel "The Psychology of Money" figures, kept apart from `gen_psychology.py` | `psychology/img/` |
| `gen_moc_map.py` | MOC maps, from the MOC itself (`mocs.md`) | argument = MOC file(s), `--changed` or `--all` |
| `gen_math_map.py` | subject maps of Calculus, Algebra and matematica_baza (`mocs.md`) | argument `calculus`, `algebra`, `baza` or `--changed` |
| `culori_figura.py`, `culori_text.py` | no figure: they colour the text beside a math figure with the figure's label colours (`math_format.md`) | argument = the note |
| `gen_setup_map.py` | map of Claude's setup, from the config on disk | `setup/docs/img/setup-claude.svg`; no arguments, run by `inchidere.sh` |
| `gen_setup_flow.py` | its companion: how the setup connects, triggers to scripts to state | `setup/docs/img/setup-claude-flow.svg`; no arguments, run by `inchidere.sh` |
| `gen_setup_guide.py` | the readable guide to one session | `setup/docs/img/setup-claude-guide.svg`; no arguments, run by `inchidere.sh` |
| `gen_setup_docs.py` | figures of the how-Claude-works notes | `setup/docs/img/` |
| `gen_net.py` | a network design's topology, from its network spec | `network_designs/<name>/img/`; argument = design name |
| `gen_drawio.py` | the editable `.drawio.svg` of a design (when and how: `network_designs.md`), or with `--uml <project>` of a project's class diagram from its generator's `CLASS_MODEL` (`projects.md`); run with the vault-verify Python | argument = design name, or `--uml <project>` |

