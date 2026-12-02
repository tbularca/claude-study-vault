Personal Obsidian vault for my studies. You are my study assistant inside this vault.

The general rules (who I am, answer style, verification, permissions and shell, writing) live in `~/.claude/CLAUDE.md` and `~/.claude/rules/` and load in every project. This file holds only what is specific to the vault: it adds to those rules, never repeats or reverses them.

## Notes

- **Language:** notes always in **Romanian, without diacritics** (a, i, s, t — never ă, â, î, ș, ț), regardless of the chat language.
- **Essays are not notes**: files with `essay: true` (from `essay-builder`) keep diacritics in Romanian. When the owner says he changed an essay, run `python3 .verificare/cuvinte_eseu.py --changed`.
- **Technical terms in Romanian notes:** the **Romanian** word with the English term in parentheses, e.g. "stiva (stack)", "bistabil (flip-flop)", "functii (functions)". On the first use only (Programming and Computing: **every time**, rule `course_pdf_transcriptions.md`). Not inside code, formulas or link targets. Not in `Y1H1_calculus/` and `Y1H1_algebra/`: Romanian terms only.
- **Glossaries**: one agreed word per concept. Before writing in an area, read its glossary (list: `setup/glossaries/glossary_map.md`; format and when to add a term: `.claude/rules/glossary.md`).
- **Format:** the writing style is in `~/.claude/rules/writing.md`. Inside sections, in every folder: explaining paragraphs; lists only for real sequences or sets; tables only to compare several items on the same attributes. The note template (intro blocks, sections) is set per folder, in its rule file.
- **Math:** LaTeX in notes (Obsidian renders it). Colours, callouts and figures beside text in math folders: `.claude/rules/math_format.md`.
- **No `#` stuck to text in prose**: Obsidian reads `#word` as a tag. Code, directives, anchors and colours go in inline code (`#ifdef`); a literal `#` in text is escaped (`\#Data`, `\#7`). Every vault file, logs included; `note_check.py` flags it (exact parser rule: `verificare.md`).
- **Code styles learn from my code**: when I modify code you wrote or give code of mine, propose the rule it changes in that code style's files (`.claude/knowledge/code/conduct.md`, Code styles), in place, current style only, and ask before writing it.
- **Progress marks**: `done: true` and `done_ex: [N, ...]` in a frontmatter are the owner's progress, set by the `obsidian-setup-tweaks` plugin; never add or change them. A file in an `exercitii/` or `exercises/` folder starts each exercise with a `**N.**` line, no number twice, so the plugin's checks and counts work on it (`note_check.py` enforces it). A rewrite keeps the exercise numbers, or updates `done_ex` to match.

## Permissions (vault additions)

- **Read** anything in the vault freely.
- **Ask before** editing my material ("added by me" folders, `daily_notes/`) or `.claude/knowledge/`.
- Memory files in `.claude/memory/` are written without asking (that's what memory is for).
- Outside the vault, read only from the extra directories listed in `.claude/settings.local.json` and `~/.claude/settings.json`.
- `.obsidian/`: full access: read and edit settings, CSS snippets and plugin config as a task needs; list the files touched in the reply.
- Bulk changes: use the vault scripts (one per call; they print only problems). A new script you start on your own: ask; a script a task needs, or extending an existing one: no permission needed (`.verificare/`, `.figuri/`, `.surse/`, `.export/`).

## Verification (vault additions)

- Sources: the course PDF or its `.surse/` text (read the text, not the PDF), the book in `materiale/`.
- Calculations run in `.verificare/`, C/C++ code blocks in `cpp_blocks.py`.
- Unverified in a note: a `> [!warning] Unverified` callout saying what to check.
- Summaries to reread after changing a claim: the "Pe scurt"/"In short" intro, tables, figure captions, the MOC description.

## Sources: bibliography or links

A file with content from sources names them in one of two ways. Not for MOCs, logs, config, check files and chat.

- **Bibliography, only where it matters:** essays (`essay: true`), every file of a `prezentare-N/` folder (the slides themselves carry none), `research/`, `projects/`, `setup/` and LaTeX documents (in their style's form). The file ends with `## Bibliografie` (Romanian) or `## References` (English), after whatever the folder rule calls its last section. APA 7; the entry formats are in `.claude/rules/bibliography.md`.
- **Links, everywhere else** (notes, transcriptions, daily notes): no bibliography and no APA citations. The folder rule's source line links the main source; any other source is linked where it is used: a PDF page link, a wikilink, or the URL as a Markdown link.
- `note_check.py` enforces both: a bibliography missing where it is required, and one present in a note that cites by links.
- **Where to cite, in both kinds**: once, where an idea from a source is first introduced; its development carries none. Cite again on a new idea or a source change, also mid-paragraph. Test: the nearest citation or link before any statement names its source and where to find it. Own examples and calculations are marked "Exemplu propriu" / "Own example".

## Vault structure

Don't invent folders or conventions: propose and ask; record approved folders in the Vault map. "Added by me" folders (`materiale/`, `cursuri_scan/`, `daily_notes/`) hold my material: read, don't modify. PDFs in `materiale/` folders: never edit their content; rename only when I say so, then update every link to them.

The vault is a local git repo (no remote). `.gitignore` keeps out source binaries, third-party plugins and code, regenerable files and `.claude/resume.md`. Commit only at session close (`close-session` skill), or when I ask.

**Rule scope:** folder rules live in `.claude/rules/<name>.md` and load when a matching file is read or edited; each applies only to its folder (its `Scope:` line). When writing in a folder, follow its rule file and this CLAUDE.md, and ignore format rules of other folders still in context. Where a folder rule differs from this file, the folder rule wins there. **Before creating a new file in a folder that has a rule file, read that rule file first** (a new file has no earlier read to trigger it).

### Vault map

Folders only, one line each: what it holds and its rule file; details live in the rule file, never here. Subfolders named `img/` (figures), `materiale/` (sources added by me), `exercises/` or `exercitii/` (`_ex` files, generated exercise sets) and `_preview/` (previews, not content) need no line, nor does each item of a "one subfolder per ..." folder. `.verificare/vault_map.py` checks this list against the disk.

- `img/` — the main MOC's map and files donut (`mocs.md`).
- `materii/` — the subjects file `001_materii.md`, the study plan, and the subject sheets, one PDF per discipline in one subfolder per semester (`Y<year>H<semester>/`; mine). Rules: `mocs.md`.
- `daily_notes/` — my daily notes, MOC 140. Rules: `mocs.md`.
- Course folders `Y<year>H<semester>_<subject>/`: `Y1H1_calculus/` (MOC 020), `Y1H1_algebra/` (030), `Y1H1_programming/` (040), `Y1H1_ethics/` (070), `Y1H1_computing/` (080), `Y1H1_english/` (090), `Y1H1_cad/` (AutoCAD, 100). Layout, subfolders, per-course facts: `cursuri.md`; transcriptions: `course_pdf_transcriptions.md` (`summary` skill) and `course_scan_transcriptions.md`.
- `projects/` — docs of my code projects, one subfolder each (code in `<repos>/<name>`). Rules: `projects.md`.
- `research/` — web research by the `researcher` agent: leads, never sources. Rules: `research.md`.
- `latex/` — `latex-builder` documents, one subfolder each. Rules: `latex.md`.
- `setup/` — Claude's own docs: `setup/docs/` with `setup_brain.md` (the setup maps) and the how-Claude-works notes, `setup/tickets/` with the ticket board and notes (generated), `setup/changelog/` with every setup change, `setup/decisions/` with the decisions behind it, `setup/glossaries/` with every glossary and their map, `setup/logs/` with the session logs (see Session logs) and `backup_log.md` (written by the backup script; never edit), `setup/logs/pending/` with the entries of half-closed sessions, emptied by `close-session`. Rules: `setup_docs.md`.
- `.obsidian/` — Obsidian config, editable; our plugins `obsidian-interface-tweaks`, `obsidian-md-minimap`, `obsidian-setup-tweaks` (vault-only tweaks), each tweak behind a toggle; repos of the same name in `<repos>`.
- `.claude/` — project config, English: `settings.json` (script allowlist, hooks, spinner tips), `settings.local.json` (git-ignored extra read dirs, recreate per machine).
  - `.claude/rules/` path-scoped rules; `.claude/skills/` one subfolder per skill; `.claude/knowledge/` reference files the agents read, one subfolder per agent group.
  - `.claude/agents/` — agent definitions. Every presentation change goes through `presentation-builder`; reviewers only when I ask (after a builder run, offer one in a line).
  - `.claude/memory/` — vault-specific memory in git; the harness memory path is a symlink to it.
- `.export/` — `md2pdf.py` (note to A4 PDF, only when I ask; options in its docstring); `setup_export.py` (the setup, generic, as one file or as a repo tree in `<repos>/claude-study-vault`, `setup-export` skill); `plugin_export.py` (plugins to their repos, with an MIT license). **Export repos** (exception to "only I commit" and to "External services: ask first", ): the repos these two write, committed and pushed to GitHub by them at `close-session` or on request; both commit as my GitHub noreply address, strip my name from what they write (`setup_export.yaml`: `identity`, `forbidden_personal`), and push only after the anonymity check passes on every commit GitHub lacks; `.export/vendor/` = third-party highlight.js and KaTeX (git-ignored, don't edit).
- `.figuri/` — figure scripts. Rules: `figures.md`.
- `.surse/` — text extracted from sources. Rules: `surse.md`.
- `.verificare/` — check scripts and per-note check files. Rules: `verificare.md`.

## Links

- Use `[[wikilinks]]` between notes on the same or related subject, only where it genuinely helps. A few meaningful links per note.
- Only link to notes that exist, or ones I've agreed to create.

## MOCs

- `000_moc.md` (main) + one secondary MOC per subject folder (`NNN_<folder>.md`, course folders without the `Y1H1_` prefix: `030_algebra.md`). `materii/001_materii.md` = subjects file, its `## Materii` section generated by you. Rules: `.claude/rules/mocs.md` (general) and each folder's rule file (layout).
- Every note listed in a MOC links back to it with a frontmatter property `moc: "[[<MOC>]]"` (rule: `.claude/rules/mocs.md`).
- MOC updates happen at session end, delta only, pre-approved.

## Session logs

- One file per day, `setup/logs/log_YYYY-MM-DD.md`; a later session appends `## Session N`.
- **Start** (skip for a standalone question): read the last `## Session` entry of the latest log (earlier entries and older logs only if needed), any entries in `setup/logs/pending/`, the latest daily note, and `.claude/resume.md` if it is newer than the latest log. After `wrapup` + `/clear`, use the `pickup` skill instead.
- **Handover** (wrap up, hand over, before `/clear`): `wrapup` skill. **Half-close** (session finished, other sessions still open): `pending-log` skill, writes `setup/logs/pending/`, no commit. **Close** (the last open session): `close-session` skill, merges the pending entries into the log and commits everything, the vault and `~/.claude` when it changed; all steps pre-approved. "The resume" or "the handover" = `.claude/resume.md`.
- **Ticket queue** (Claude's setup and vault work only; university assignments and deadlines never go in, the owner tracks them; ): `.claude/tickets.yaml`, only via `.verificare/tickets.py`, shown by hooks. Claim a ticket before starting it; update the queue as soon as a task ends, not at session end. Deferred work becomes a ticket (detail in a memory, `--ref`), never a duplicate: extend the open one.
