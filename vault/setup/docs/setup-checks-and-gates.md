---
tags:
  - setup
revision: 83
last_edited: 2026-12-31
---

# How the setup works: checks and gates

Rules say what Claude should do; checks catch it when it does not. They are scripts in `.verificare/`, and they work at three moments: right after each edit, on a single note while it is being written, and at the session close over the whole vault. One more check runs only when the owner asks for it. All of them print only the problems, plus a total, so a clean run is short. The Python ones run in the venv `~/.local/share/vault-verify`, which has SymPy and PyYAML. How the checks connect to everything else is drawn in the flow map:

![[setup-claude-flow.svg]]
*Triggers on the left, then what they start, the scripts they run, and on the right the state they read or write.*

## After every edit

The `PostToolUse` hook runs `hook_note_check.sh` after every Edit or Write. It runs `note_check.py` on the file just written and returns any problem to Claude at once, so a broken link or a missing property is fixed in the same step. `note_check.py` looks for:

- links and headings that do not resolve, and course PDF links in the wrong form;
- diacritics, banned words, emoji and accidental Obsidian tags (`#word`) in prose;
- the tags each folder allows, kebab-case names, captions under figures, the `moc` property;
- a bibliography as the last `##` section where one is required (essays, presentation folders, research notes, spec sheets, project docs, the how-it-works notes; never in an `.excalidraw.md` drawing), and none in a note that cites by links; inside it, every URL starts its own line;
- AI research kept apart: the `ai-research` tag only in `research/`, the warning callout on every research note, no link into `research/` from any other note, no run of 12 words copied from a research note's own prose, and no citation of a page a research note ranks tier 3 or did not save;
- exercise files the progress plugin can read: in an `exercitii/` or `exercises/` folder, every exercise starts with a `**N.**` line and no number repeats;
- explanations that rest on the course: in an Calculus or Algebra transcription, no web link and no saved web page inside a "Ce se intampla de fapt" callout; the "Unde apare in practica" callout may have them;
- punctuation left behind: no line of prose starts with a full stop, comma, semicolon or colon, as happens when a formula is moved to its own `$$` line and the full stop stays below it;
- decision files in `setup/decisions/`: an NNNN-slug name, a `status`, the Door, Blast radius and Source lines, no bibliography;
- spec sheets in `specs/`: a `<topic>-spec.md` name, the `spec` tag used nowhere else, a `status` of draft, accepted, built or dropped, and the sections that status requires, in order (a draft from Goal to Comparison plus Open questions and References; an accepted or built sheet also Decision, Design and Build plan);
- derivation keys: a note carrying `derived_from` must store computed keys (`roots`, `root_depth`, `root_tier`, `root_sot`) that agree with what `derivations.py` computes from its parents, and its parents must resolve without a cycle; a note with none of the computed keys still passes until the backfill makes them required, and `derived_from: []` is a warning, never counted;
- professional project docs: a `docs_style` field in a `projects/` note's frontmatter must name a style that has its file in `.claude/knowledge/code-docs/` (`<value>-style.md`), so a new style is accepted as soon as its file exists;
- glossaries in their agreed form: a file in `setup/glossaries/` (a `glossary.md` or `glosar.md` left anywhere else is reported), only the `glossary` tag, a `language:` and a `folders:` list naming existing folders, no `moc:`, a terms section, a source line under every term. A word rejected by a glossary that governs the note is printed as a warning and not counted, so a study note is never blocked by it.

`note_check_selftest.py` keeps the checker honest: it builds a fake vault with one planted defect per check and fails if a check misses its defect.

## At the end of every reply

The edit hook sees only Edit and Write, so a note changed by a shell command went unchecked until the close. Since 2026-12-25 the `Stop` hook, `hook_stop_note_check.py`, runs when Claude is about to hand the turn back. It takes the notes that changed since the session started, whatever changed them, leaves out the versions it already checked, and runs `note_check.py` on the rest. With no problem it prints nothing. With one, it sends Claude back to work once with the list. Three limits keep it from getting in the way: it never sends Claude back twice in a row, it reports each version of a note only once, and it waits while agents run, because their notes may be half written. A note the owner or another session changed can show up too, so its message tells Claude to leave such a note alone.

## While writing a note

| Script | What it checks |
|---|---|
| `run.py <check files>` | the note's calculations, recomputed by its check file |
| `cpp_blocks.py <note>` | compiles the C/C++ programs in a note and compares their output with the note |
| `export_check.py <note>` | the note renders in the PDF export without raw Markdown or KaTeX errors; `--selftest` proves that Markdown which once came out wrong converts, that a class diagram is recoloured for paper, and that `md2pdf.py` catches a stranded lead-in, a label in the wrong language, a repeated figure number and a personal word in the printed PDF |
| `termeni_en.py` | Programming and Computing: the English term after every Romanian technical term |
| `net_check.py <design>` | a design's network spec, before configs are generated |
| `research_check.py <note>` | an AI research note or a spec sheet: every quote is in its saved web page word for word; in a research note, every claim has a quote |

## At the session close

`inchidere.sh` runs every vault check in a fixed order and prints the problems of each step; `close-session` fixes them before committing.

1. **Config:** `vault_map.py` compares the folders on disk with the vault map in `CLAUDE.md`. `config_check.py` is the config gate: stale script names and `.claude/` paths that do not exist in the vault, scripts no config file names, self-tests missing from the Proof list of `setup_changes.md` or from the close, the size budget of the always-loaded text and the size cap of each folder rule, dead `paths:` in rules, settings, the memory link, frontmatter (agents need a `tools:` line, descriptions do not open with "I" or "You"), tag lists, references to a `CLAUDE.md` section that no longer exists, "I (Claude)" in a rule file (there "I" is the owner), repos a setup file is adapted from that the Credits section of the export guide does not list, and decision files that share a number or say `superseded by` a number that is not exactly one decision. Before the gate, `glossary_check.py --map` rewrites the list of glossaries in `setup/glossaries/glossary_map.md` from the disk; the gate then fails when the setup glossary is malformed or a word it rejects is still used in the config, the scripts or the setup docs. `config_selftest.py` plants one defect per config check in a fake config and fails if a check misses it; it also runs the audit plan scenarios (`PLAN_SCENARIOS`: a changed or unrecorded file found, "nothing to audit", an oversized file in its own part, `--record` refusing a path outside the scope). `setup_changes.py --check` fails if a changed setup file is not named in `setup/changelog/`. `setup_export.py --check` proves that the generic copy of the setup, made for other vaults, can still be built: every skill, agent, rule and setup note is either exported or excluded on purpose, no personal word is left in it, no cleaning rule has stopped matching because its text was reworded, and every link of the repo's README, which `setup_readme.py` builds for the export at the same run, reaches a file of the repo. `setup_export_selftest.py` runs each of those build checks on made-up input with one planted defect and fails if one is missed. `plugin_shared_check.py` fails when a block of code shared by our Obsidian plugins (marked `shared:`) differs between their copies, and `push_check_selftest.py` fails when the anonymity check before a push misses one of its planted leaks (a non-ASCII file name, a forbidden word in a file name, content added in a merge). `tickets_selftest.py` runs the ticket queue on a fake vault and fails when a subticket rule breaks (numbering, the claim that moves, the parent that closes itself, prune by group, the welcome and `show` layout). `backup_age.py` warns when a backup is older than 7 days, and `tickets.py prune` moves old closed tickets to one line each in the monthly archive `setup/tickets/archive/`.
2. **Maps and figures:** `moc_check.sh` compares every MOC with the notes on disk; Excalidraw drawings (`.excalidraw.md`) count as notes, so a drawing missing from its folder MOC shows up like any note. The MOC maps, the subject maps and the three setup maps are redrawn where their content changed, and `setup_readme.py` rewrites `setup/README.md`, the one-page summary of what the setup holds and how big it is, warning on any script header not in English. `figure_drift.py` redraws every figure generator in a temporary copy of the vault and compares each SVG with the vault's, so any difference between a generator and its figure in the vault shows up.
3. **Generated text:** `materii.py` regenerates the subject list, `cuvinte_eseu.py` the word counts of changed essays, and `revizie.py` bumps the `revision` number and `last_edited` date of every changed note.
4. **Notes:** every note changed since the last commit gets `note_check.py`, its check file and `cpp_blocks.py`; a changed note with calculations but no check file is listed. Then `derivations.py --write` recomputes the derivation keys of every derived note and `--check` lists what it cannot fix and the books without a tier. `note_check.py --all` then catches links that a change broke in notes nobody touched, followed by `note_check_selftest.py`.
5. **Log:** the script prints the log file and the next session number for the entry.

Problems in step 1 under Config are reported to the owner instead of fixed, because config edits need his OK; the exception is a missing change log entry for a file of the closing session, which the close writes itself (`.claude/skills/close-session/SKILL.md`, step 3). Everything else is fixed by the close itself, and only the failing part is rerun.

## Only when asked

`project_drift.py` compares the docs in `projects/<name>/` with the repo they describe: every file of a file table still exists, has the line count the table gives and still contains the names the table lists; every repo path named in a note still matches a file; and no file a note names changed in the repo after the note was last edited. It runs from the `drift-report` skill and is not part of the close, because a repo that moved on is not a mistake of the session. Each line it prints is a candidate that the skill confirms against the note and the code.

`config_audit.py` runs for the `config-reviewer` agent: the gate checks, the load cost, and report-level checks whose lines are candidates the agent confirms or dismisses. `duplicates` merges overlapping 12-word runs into passages and ranks file pairs by the bytes they share, so one repeated sentence no longer reads as dozens of duplicates. `memory_status` lists a memory that calls a closed ticket paused, open or pending, or whose checkboxes are all ticked while every ticket that refs it is closed. `emphasis_words` lists IMPORTANT, CRITICAL, MUST and NEVER in capitals outside code; the spinner tips of `settings.json` are scanned with the rest for duplicates and broken references. `cycles` lists loops of up to four config files that send the reader to each other for content, or skills and agents that hand work to each other; an edge is a clause that names the other file next to a pointer phrase ("see", "lives in", "format:", "read") or, for a skill or agent, an active hand-off phrase before its name ("run", "start", "goes through"); plain mentions are not edges. Three more came from the first full audit. `shared_triggers` lists two skills or agents whose descriptions share eight words in a row after "Use when" or "Invoke when", while neither names the other, so both compete for one request; a shared verb list followed by different objects (an essay, a presentation) is skipped. `allow_rule_coverage` lists a vault script command that a skill, agent or rule runs, with no allow rule in `.claude/settings.json` to match it and no line in the script's docstring saying it asks the owner every time. `folder_inventory` lists a top-level entry of `setup/` that `setup_docs.md` does not name. Two more came from the audit of 2026-12-23. `bare_script_run` lists a step that says to run a script by its full path, with no interpreter, when the file is not executable. `moc_headings` lists a heading that a folder rule names for its MOC and the MOC does not have; headings written as a pattern are skipped. One came from the audit of 2026-12-31: `unnamed_knowledge` lists a knowledge file that no rule, skill, agent or other knowledge file names, so no agent is ever sent to it; licenses are skipped. The same audit gave the config gate three checks: `ask_rule_coverage` (in bypass mode, a script whose docstring says it asks the owner needs an `ask` rule, and the rule must catch its option both before and after the other arguments), `superseded_citation` (a replaced decision is cited together with its successor) and `spec_status` (a spec sheet does not stay `accepted` after its ticket closed, and no memory gives it another status). `memory_status` also catches "build in N" when ticket N is closed. Three other proposals were turned down, since most lines they flagged were correct (decision 0061). The gate `hook_headers` came with the hook standard: every hook in a settings file needs a complete header that agrees with its registration, a timeout and a self-test.

`transcript_report.py` measures what no config file can show: how the setup is used. Claude Code saves every session on disk, and the script reads those files when it is run; it keeps no data of its own. It counts how often each rule a pattern can decide was broken, how often each skill and agent ran, and lists the owner's short messages after Claude's work. The script judges nothing. `aar` and `config-audit` read its output and propose a hook, a check, a rewording or a removal, and the owner decides.

## The plugins' releases

After `plugin_export.py` has pushed a plugin at the close, it puts a tag with the plugin's version on the pushed commit and publishes a GitHub release with `main.js` and `manifest.json` attached, because Obsidian installs a plugin from such a release. A version is released once: a later run finds its tag and release and does nothing, and finishes a release that was cut off half-way. A plugin whose code changed under an old version number is reported, never re-tagged. The anonymity check runs again on the files, the release notes and the tag. `plugin_release_selftest.py` plays these cases on scratch repos with a stand-in for GitHub.

The text of a plugin's README goes out with every change of the plugin. The export stops when `main.js` changed since the last export and `README.md` did not, unless the run says that users see no change. It also stops on a picture that is missing or that the README does not show, on a dead link, and when the README and the plugin's `CREDITS.md`, the list of others' work it builds on, do not go together (`plugin_readme.py`). The pictures and GIFs are made only when the owner asks, so they can be older than the plugin; `plugin_readme_selftest.py` tests their checks.

## Why the self-tests exist

A check that silently stops working looks exactly like a check that finds nothing. `note_check.py`, the config checks, the export build checks, the push anonymity check, the plugin releases, the plugin READMEs and pictures, the hooks and the transcript report therefore each have a self-test that plants a known defect for every check and expects it to be caught. A new check is only accepted together with its planted defect, so the safety net cannot quietly develop holes.

An audit's findings are files, not chat text (decision 0062). Each `config-reviewer` agent writes `.claude/audits/YYYY-MM-DD/part-N.txt`, where every fix is given as the exact old text and the new one. `audit_findings.py check` proves that each old text occurs exactly once, `list` merges the parts worst first, and `apply` writes the fixes the owner picked, all or none; its self-test plants one mistake of every kind. `config_audit.py --plan` also prints the expected cost, from what the agents of the last audit used, and what a partial audit would read instead. Decisions and book errata are read again only when they changed (decision 0063).

## References

Files read on 2026-12-30 (plugin READMEs and pictures): `.export/plugin_readme.py`, `.export/plugin_export.py`, `.verificare/plugin_readme_selftest.py`.

Files read on 2026-12-30 (plugin tags and releases): `.export/plugin_export.py`, `.verificare/plugin_release_selftest.py`, `.verificare/inchidere.sh`.

Files read on 2026-12-29 (audit fixes, ticket 191): `.verificare/config_lib.py` (`check_ask_rule_coverage`), `.verificare/config_selftest.py`, `.claude/settings.json`.

Files read on 2026-12-25 (hooks and transcript report, ticket 170): `.verificare/hook_stop_note_check.py`, `.verificare/hook_lib.py`, `.verificare/config_lib.py` (`check_hook_headers`), `.verificare/transcript_report.py`, `.claude/rules/hooks.md`.

Files read on 2026-12-23 (audit system, ticket 167): `.verificare/audit_findings.py`, `.verificare/config_audit.py`, `.verificare/config_lib.py` (audit plan), `.claude/skills/config-audit/SKILL.md`, `.claude/agents/config-reviewer.md`.

Files read on 2026-12-23 (checks of ticket 165): `.verificare/config_lib.py`, `.verificare/config_selftest.py`, `.claude/memory/audit-164-checks-grill.md`.

Files read on 2026-12-22 (Calculus explanations): `.verificare/note_check.py` (docstring, `explanation_source_problems`, `stray_punctuation_problems`), `.verificare/note_check_selftest.py` (`DEFECTS`).

Files read on 2026-12-12 (new checks, ticket 152.3): `.verificare/config_lib.py` (`check_selftests_in_proof`, `check_memory_status`, `check_decision_drift`, `check_emphasis_words`, `stale_names`, `frontmatter`).

Files read on 2026-12-12 (unused check removed): `.verificare/config_lib.py`, `.claude/agents/config-reviewer.md` (Prune).

Files read on 2026-12-12 (audit fixes, ticket 144.1): `.claude/skills/close-session/SKILL.md` (step 3).

Files read on 2026-12-12 (subtickets, ticket 150): `.verificare/tickets_selftest.py` (docstring), `.verificare/inchidere.sh`.

Files read on 2026-12-09 (derivation keys, ticket #109): `.verificare/note_check.py` (docstring), `.verificare/derivations.py` (docstring).

Files read on 2026-12-09 (close step, ticket #113): `.verificare/inchidere.sh` (step 4), `.verificare/derivations.py` (docstring).

Files read on 2026-12-05 (docs_style field, ticket #68): `.verificare/note_check.py` (docstring, `docs_style_problems`), `.verificare/note_check_selftest.py` (`DEFECTS`), `.claude/rules/projects_professional.md`.

Files read on 2026-12-03 (spec sheets, ticket #61): `.verificare/note_check.py` (docstring, `spec_problems`), `.verificare/research_check.py` (docstring), `.claude/rules/specs.md`.

Files read on 2026-12-02 (export README, ticket #57): `.export/setup_export.py` (docstring, `readme_text`, `readme_link_problems`), `.verificare/setup_readme.py` (docstring, `View`), `.verificare/setup_export_selftest.py`, `.verificare/push_check_selftest.py` (docstring), `.verificare/inchidere.sh` (export steps).

Files read on 2026-12-02 (full audit fixes): `.verificare/config_lib.py` (`check_decision_numbers`, `check_shared_triggers`, `check_allow_rule_coverage`, `check_folder_inventory`), `.verificare/config_selftest.py` (their planted defects).

Files read on 2026-11-25 (audit fixes): `.verificare/config_lib.py` (`check_export_discovery`, `check_co_change`, `check_many_jobs`, `check_unused`), `.export/setup_export.yaml` (`discover`, `exclude`), `.export/setup_export.py` (file discovery), `.verificare/note_check.py` (docstring), `.claude/skills/close-session/SKILL.md` (step 3).

Files read on 2026-11-25: `.verificare/glossary_check.py`, `.verificare/note_check.py`, `.verificare/config_lib.py` (`check_glossary`), `.verificare/inchidere.sh`, `.claude/rules/glossary.md`.

Files read on 2026-11-14: `.verificare/project_drift.py` and `.claude/skills/drift-report/SKILL.md`.

Files read on 2026-11-13: `.claude/rules/verificare.md`, `.verificare/inchidere.sh` (header and step list), `.claude/settings.json` (hooks), `.claude/skills/close-session/SKILL.md`, `.claude/rules/course_pdf_transcriptions.md` (`termeni_en.py`), `.verificare/setup_changes.py`.

Files read on 2026-12-31 (full audit fixes): `.verificare/config_lib.py` (`check_unnamed_knowledge`), `.verificare/config_selftest.py` (its planted defect).
