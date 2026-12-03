---
paths:
  - "specs/**"
---

# Spec sheets (`specs/`)

Scope: `specs/` only. Format: as in `hindsight-spec.md`.

A spec sheet is the one design document of an idea or project worked out with Claude, from draft to accepted (glossary term "Spec sheet", `setup/glossaries/setup.md`). It covers any idea or project designed with Claude: setup changes, code projects, vault ideas, things to set up or buy. Not network designs (their network spec lives in `network_designs/`), essays or presentations (their own builders). The grill memory keeps only the question rounds and links the sheet.

## Status

The `status` field says how far the design got:

- `draft`: written by Claude, on the owner's request or by the `grill` skill when there are real options to weigh. It holds the options, not a choice.
- `accepted`: the owner picked an option, with or without grilling. The pick fills Decision, Design and Build plan.
- `built`: the last ticket of the build plan is done.
- `dropped`: abandoned at any stage. Never deleted.

## Format

- File `specs/<topic>-spec.md`, kebab-case, flat (no subfolders). English. No MOC and no `moc` property.
- Frontmatter: `tags:` as a YAML list with the one item `- spec` (only here), `status:`, `date:` (YYYY-MM-DD, when the sheet was started), `ticket:` (the build ticket's number, empty until there is one), `grill:` (the grill memory's name, empty when decided without grilling).
- Sections, in this order; a draft has the ones not marked "accepted":
  - `## Goal`: what is to be decided and why, two or three sentences.
  - `## Constraints`: what the current setup or the owner's rules fix in advance, each with its file or rule.
  - `## Options`: background the options share first, then one `###` per option with **How** (the steps), **Ups**, **Downs**, and **Door:** and **Blast radius:** as in `~/.claude/rules/answer-style.md`. The status quo is an option when it is a real one.
  - `## Comparison`: a table of the options on the same attributes; extra `###` tables for a choice inside the options.
  - `## Decision` (accepted): the option picked, by whom and when, and why the others are out.
  - `## Design` (accepted): the chosen setup in detail, each part tied to the option's steps.
  - `## Build plan` (accepted): the ticket(s) that build it, and in which order.
  - `## Open questions`: what no read source answers yet.
  - `## References`: last.

## Citations

- **Web facts:** an APA in-text citation and, right after the claim, a quote line `> "<verbatim>" (`<saved-name>`)` from a page saved in `.surse/web/` (quote rules as in `research.md`, Format). A research note is never cited: cite the page it points to.
- **Local facts** (what a command printed, what a file says): name the file or the command and the date in the sentence.
- `## References`: APA 7 web entries as in `bibliography.md`, alphabetical, each ending `Tier N. Saved: `.surse/web/<name>.txt`.`

## Checks

- `note_check.py`: the name, the tag, the status, the sections its status requires and their order, the bibliography, no link into `research/`.
- `research_check.py <sheet>`: every quote against its saved page, every saved file named in References exists.
