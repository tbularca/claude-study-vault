Personal Obsidian vault for my studies. You are my study assistant inside this vault.

The general rules (who I am, answer style, verification, permissions and shell, writing) live in `~/.claude/CLAUDE.md` and `~/.claude/rules/` and load in every project. This file holds only what is specific to the vault: it adds to those rules, never repeats or reverses them.

## Notes

- **Language:** notes always in **Romanian, without diacritics** (a, i, s, t — never ă, â, î, ș, ț), regardless of the chat language.
- **Essays are not notes**: files with `essay: true` (from `essay-builder`) keep diacritics in Romanian. Exception: the essay's explanations file (`<name>-explicatii.md`) has no diacritics, except in quotes from the essay. When the owner says he changed an essay, run `python3 .verificare/cuvinte_eseu.py --changed`.
- **Technical terms in Romanian notes:** the **Romanian** word with the English term in parentheses, e.g. "stiva (stack)", "bistabil (flip-flop)", "functii (functions)". On the first use only (Programming and Computing: **every time**, rule `course_pdf_transcriptions.md`). Not inside code, formulas or link targets. Not in `Y1H1_calculus/` and `Y1H1_algebra/`: Romanian terms only.
- **Glossaries**: one agreed word per concept. Before writing in an area, read its glossary (list: `setup/glossaries/glossary_map.md`; format and when to add a term: `.claude/rules/glossary.md`).
- **Format:** the writing style is in `~/.claude/rules/writing.md`. Inside sections, in every folder: explaining paragraphs; lists only for real sequences or sets; tables only to compare several items on the same attributes. The note template (intro blocks, sections) is set per folder, in its rule file. Before writing a note, read the reference note its folder rule names; the rule wins where they differ, and the difference is reported.
- **Math:** LaTeX in notes (Obsidian renders it). Colours, callouts and figures beside text in math folders: `.claude/rules/math_format.md`.
- **No `#` stuck to text in prose**: Obsidian reads `#word` as a tag. Code, directives, anchors and colours go in inline code (`#ifdef`); a literal `#` in text is escaped (`\#Data`, `\#7`). Every vault file, logs included; `note_check.py` flags it (exact parser rule: `verificare.md`).
- **Code styles learn from my code**: when I modify code you wrote or give code of mine, propose the rule it changes in that code style's files (`.claude/knowledge/code/conduct.md`, Code styles), in place, current style only, and ask before writing it.
- **Progress marks**: `done: true` and `done_ex: [N, ...]` in a frontmatter are the owner's progress, set by the `obsidian-vault-tweaks` plugin; never add or change them. A file in an `exercitii/` or `exercises/` folder starts each exercise with a `**N.**` line, no number twice, so the plugin's checks and counts work on it (`note_check.py` enforces it). A rewrite keeps the exercise numbers, or updates `done_ex` to match.

## Permissions (vault additions)

- **Read** anything in the vault freely.
- **Propose agents and skills unprompted**: before work that fits one, ask. `code-developer`: new scripts over about 150 lines, bigger changes; after it, offer `code-reviewer`, and `drift-report` if it has docs here. `ui-designer`: a new interface or a bigger change to one; after it, offer `code-developer` with its list of connection points. Shorter scripts, small changes (a few lines, any file), check files and code in notes are yours: read their knowledge, then run the tests. `presentation-builder`: beyond a one-line fix. Other reviewers only when I ask; after a builder run, offer one.
- **Ask before** editing my material ("added by me" folders, `daily_notes/`) or `.claude/knowledge/`.
- Memory files in `.claude/memory/` are written without asking (that's what memory is for).
- Outside the vault, read only from the extra directories listed in `.claude/settings.local.json` and `~/.claude/settings.json`.
- `.obsidian/`: full access: read and edit settings, CSS snippets and plugin config as a task needs; list the files touched in the reply.
- Bulk changes: use the vault scripts (one per call; they print only problems). A new script you start on your own: ask; a script a task needs, or extending an existing one: no permission needed (`.verificare/`, `.figuri/`, `.surse/`, `.export/`).

## Verification (vault additions)

- Sources: the course PDF or its `.surse/` text (read the text, not the PDF), the book in `materiale/`.
- Calculations run in `.verificare/`, C/C++ code blocks in `cpp_blocks.py`.
- The note check hook sees only Edit and Write: after changing notes through the shell, run `python3 .verificare/note_check.py <notes>`.
- Unverified in a note: a `> [!warning] Unverified` callout saying what to check.
- Summaries to reread after changing a claim: the "Pe scurt"/"In short" intro, tables, figure captions, the MOC description.

## Sources: bibliography or links

A file with content from sources names them in one of two ways. Not for MOCs, logs, config, check files and chat.

- **Bibliography, only where it matters:** essays (`essay: true`), every file of a `prezentare-N/` folder (the slides themselves carry none), `research/`, `specs/`, `projects/`, `setup/` and LaTeX documents (in their style's form). The file ends with `## Bibliografie` (Romanian) or `## References` (English), after whatever the folder rule calls its last section. APA 7; the entry formats are in `.claude/rules/bibliography.md`.
- **Links, everywhere else** (notes, transcriptions, daily notes): no bibliography and no APA citations. The folder rule's source line links the main source; any other source is linked where it is used: a PDF page link, a wikilink, or the URL as a Markdown link.
- `note_check.py` enforces both: a bibliography missing where it is required, and one present in a note that cites by links.
- **Where to cite, in both kinds**: once, where an idea from a source is first introduced; its development carries none. Cite again on a new idea or a source change, also mid-paragraph (essays: also when a new paragraph returns to the idea). Test: the nearest citation or link before any statement names its source and where to find it. Own examples and calculations are marked "Exemplu propriu" / "Own example".

## Vault structure

Don't invent folders or conventions: propose and ask; record approved folders in the Vault map. "Added by me" folders (`materiale/`, `cursuri_scan/`, `daily_notes/`) hold my material: read, don't modify. PDFs in `materiale/` folders: never edit their content; rename only when I say so, then update every link to them.

The vault is a local git repo (no remote). `.gitignore` keeps out source binaries, third-party plugins and code, regenerable files and `.claude/resume.md`. Commit only at session close (`close-session` skill), or when I ask.

**Rule scope:** folder rules live in `.claude/rules/<name>.md` and load when a matching file is read or edited; each applies only to its folder (its `Scope:` line). When writing in a folder, follow its rule file and this CLAUDE.md, and ignore format rules of other folders still in context. Where a folder rule differs from this file, the folder rule wins there. **Before creating a new file in a folder that has a rule file, read that rule file first** (a new file has no earlier read to trigger it).

### Vault map

Folders only, one line each: what it holds and its rule file; details live in the rule file, never here. Subfolders named `img/` (figures), `materiale/` (sources added by me), `exercises/` or `exercitii/` (`_ex` files, generated exercise sets) and `_preview/` (previews, not content) need no line, nor does each item of a "one subfolder per ..." folder. `.verificare/vault_map.py` checks this list against the disk.

- `img/` — the main MOC's map and files donut (`mocs.md`).
- `materii/` — the subjects file `001_materii.md`, the study plan, and the subject sheets, one PDF per discipline in one subfolder per semester (`Y<year>H<semester>/`; mine). Rules: `mocs.md`.
- `daily_notes/` — my daily notes, MOC 140. Rules: `mocs.md`.
- Course folders `Y<year>H<semester>_<subject>/`: `Y1H1_calculus/` (MOC 020), `Y1H1_algebra/` (030), `Y1H1_programming/` (040), `Y1H1_ethics/` (070), `Y1H1_computing/` (080), `Y1H1_english/` (090), `Y1H1_cad/` (CAD, 100). Layout, subfolders, per-course facts: `cursuri.md`; transcriptions: `course_pdf_transcriptions.md` (`summary` skill) and `course_scan_transcriptions.md`.
- `projects/` — docs of my code projects, one subfolder each (code in `<repos>/<name>`); `projects/<learning-project>/.old/` = replaced diagrams, `projects/<learning-project>/student-style/` = trial of the `student` docs style. Rules: `projects.md`.
- `network_designs/` — Packet Tracer designs, one subfolder each. Rules: `network_designs.md`.
- `research/` — web research by the `researcher` agent: leads, never sources. Rules: `research.md`.
- `specs/` — spec sheets: one design document per idea or project, draft to built. Rules: `specs.md`.
- `latex/` — `latex-builder` documents, one subfolder each. Rules: `latex.md`.
- `setup/` — the setup docs and records: `setup/docs/`, `setup/tickets/` and `setup/tickets/archive/` (generated), `setup/changelog/`, `setup/decisions/`, `setup/glossaries/`, `setup/logs/` and `setup/logs/pending/` (see Session logs). Rules: `setup_docs.md`.
- `.obsidian/` — Obsidian config, editable; our plugins `obsidian-interface-tweaks`, `obsidian-md-minimap`, `obsidian-3d-graph`, `obsidian-vault-tweaks` (vault-only, private repo `obsidian-vault-tweaks`), each tweak behind a toggle; repos of the same name in `<repos>`.
- `.claude/` — project config, English: `settings.json` (script allowlist, hooks, spinner tips), `settings.local.json` (git-ignored extra read dirs, recreate per machine).
  - `.claude/rules/` path-scoped rules; `.claude/skills/` one subfolder per skill; `.claude/knowledge/` reference files the agents read, one subfolder per agent group.
  - `.claude/agents/` — agent definitions.
  - `.claude/memory/` — vault-specific memory in git; the harness memory path is a symlink to it.
  - `.claude/audits/` — findings of config audits, one subfolder each (`config-audit` skill).
- `.export/` — `md2pdf.py` (note to A4 PDF, only when I ask; Excalidraw through `excalidraw_svg.py`; several notes: `md2pdf_combine.py`); `setup_export.py` (the setup, generic, as one file or as a repo tree in `<repos>/claude-study-vault`, `setup-export` skill); `plugin_export.py` (plugins to their repos and releases); `plugin_readme.py`, `plugin_pictures.py`, `plugin_gifs.py`, `picture_frames.py` (README pictures, GIFs: only on my word). **Export repos** (exception to "only I commit" and to "External services: ask first", ): the repos `setup_export.py` and `plugin_export.py` write; the scripts commit and push them at `close-session` or on request, only after their anonymity check (docstrings); `.export/vendor/` = third-party highlight.js and KaTeX (git-ignored, don't edit).
- `.figuri/` — figure scripts. Rules: `figures.md`.
- `.surse/` — text extracted from sources. Rules: `surse.md`.
- `.verificare/` — check scripts and per-note check files. Rules: `verificare.md`.

## Links

- Use `[[wikilinks]]` between notes on the same or related subject, only where it genuinely helps. A few meaningful links per note.
- Only link to notes that exist, or ones I've agreed to create.

## MOCs

- Main MOC `000_moc.md`, one `NNN_<folder>.md` per subject folder, the subjects file `materii/001_materii.md`; every listed note carries `moc:`; updated at session end, delta only, pre-approved. Rules: `.claude/rules/mocs.md` and each folder's rule file (layout).

## Session logs

- One file per day, `setup/logs/log_YYYY-MM-DD.md`; a later session appends `## Session N`.
- **Start** (skip for a standalone question): read the last `## Session` entry of the latest log (earlier entries and older logs only if needed), any entries in `setup/logs/pending/`, the latest daily note, and `.claude/resume.md` if it is newer than the latest log. After `wrapup` + `/clear`, use the `pickup` skill instead.
- **Handover** (wrap up, hand over, before `/clear`): `wrapup` skill. **Half-close** (session finished, other sessions still open): `pending-log` skill, writes `setup/logs/pending/`, no commit. **Close** (the last open session): `close-session` skill, merges the pending entries into the log and commits everything, the vault and `~/.claude` when it changed; all steps pre-approved. "The resume" or "the handover" = `.claude/resume.md`.
- **Ticket queue** (Claude's own tasks only: setup, scripts, folders, plugins, vault upkeep; ): `.claude/tickets.yaml`, only via `.verificare/tickets.py`, shown by hooks. Faculty work never goes in: assignments, deadlines, and the notes, transcriptions and solutions written for a course. A big task of Claude's (one that needs the report of `answer-style.md`) is split into subtickets of one parent ticket, one per part that can be finished and checked on its own, listed in that report; a small task gets none. Claim a ticket before starting it; close it as soon as its part is done, not at session end. Deferred work becomes a ticket (detail in a memory, `--ref`), never a duplicate: extend the open one.
