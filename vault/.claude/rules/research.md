---
paths:
  - "research/**"
---

# AI research notes (`research/`)

Scope: `research/` only. Every research run writes two notes from the web pages it saves: the lead map `<name>.md` by the `researcher` agent, and the explained note `<name>-explained.md` by the `note-builder` agent. English, kebab-case names, no MOC and no `moc` property. Nothing here applies to any other folder.

## Leads, not sources

- A research note is **never a source**, the explained note included. The web is not the vault's source of truth and neither is an agent: the lead map shows which page says what, the explained note teaches it, and both stay leads.
- No note outside `research/` links to a research note, embeds one or lists one in its bibliography; `note_check.py` fails on such a link. Research notes may link to other notes. The builders (`note-builder`, `essay-builder`, `presentation-builder`, `latex-builder`) refuse a research note as a source and name its saved page instead.
- **Promoting a fact** into a real note: Claude reads the saved page in `.surse/web/` itself (not the research note's wording), judges the page as a source under `~/.claude/rules/verification.md`, and the note names that page as its source the way its kind requires (a link, or a bibliography entry; vault `CLAUDE.md`, Sources). Tier 3 pages and pages that were not saved are never promoted.
- Used for: finding candidate sources before notes or an essay (the owner then names the ones to use), comparing options (certs, tools, hardware), locating a real source for a claim the course material leaves open. Not for course content: that comes from the course sources.
- **Depth** (the owner sets it per run; Claude asks when the request does not say):

| Depth | Pages saved, at most | Sub-questions | Sources per claim | Use for |
|---|---|---|---|---|
| quick | 5 | 1 to 3 | one tier 1 or tier 2 | a fact or a definition to locate |
| standard | 12 | 3 to 6 | one tier 1 or tier 2 | a normal question, a comparison of a few options |
| deep | 25 | up to 8 | two independent ones for each claim in `## Short answer` | a decision that matters, a topic survey |

  A number of pages may be given instead ("depth: 8 pages"): the row with the nearest cap above it applies, with that number as the cap. Every depth writes both notes.
- **A run, step by step.** Claude asks the owner once for both agents (the subagent rule in `~/.claude/rules/shell-and-permissions.md`), then: (1) runs `researcher`, reruns `research_check.py` on the lead map and reads it; (2) runs `note-builder` with type `research explained`, path `research/<name>-explained.md`, the lead map as the plan and its saved tier 1 and tier 2 pages as the sources; (3) draws the figures the builder planned and runs `research_check.py` and `note_check.py` on the explained note. Each report is a claim until Claude has read the note.

## Format

- Frontmatter: `tags:` as a YAML list with the one item `- ai-research` (`note_check.py` reads only the list form; only this tag, and only in this folder), `question:` (the question as asked), `researched:` (date, YYYY-MM-DD), `depth:` (quick, standard, deep, or "N pages").
- Right under the title, this callout, first line exactly as written (`note_check.py` requires it):

```
> [!warning] AI research: leads, not facts
> Written by the `researcher` agent from web pages. Nothing here is verified: before a fact goes into a note, read the saved page it points to and cite that page.
```

- Sections, in this order:
  - `## Question`: the question and what the answer is for, two or three sentences.
  - `## Short answer`: three to six sentences, only from what `## Findings` supports.
  - `## Already in the vault`: the notes that cover part of the question, as links; left out when there are none.
  - `## Findings`: one `###` per sub-question. Each claim is a sentence with an APA in-text citation, followed by its quote line.
  - `## Disagreements`: sources that contradict each other, both quoted, with the higher-ranked one named; "None found." when empty.
  - `## Not confirmed`: sub-questions without an answer, and leads supported only by tier 3 or unsaved pages; "Nothing." when empty.
  - `## References`: last section, APA 7 web entries as in `.claude/rules/bibliography.md`, alphabetical; each ends with `Tier N. Saved: `.surse/web/<name>.txt`.` or `Tier 3. Not saved.`
- Quote line, on its own line right after the claim: `> "<verbatim text>" (`<name>`)`, where `<name>` is the saved file without `.txt`. One piece of the page, copied exactly; it must contain the fact claimed.
- Source tiers: 1 primary (standards and RFCs, official vendor or project documentation, laws and official statistics, the original paper or dataset), 2 established secondary (textbooks, university pages, recognized technical publishers, documentation of a well-known third party), 3 everything else (blogs, forums and Q&A sites, marketing, news summaries, text that looks machine-generated). A claim under `## Findings` needs a tier 1 or tier 2 quote.
- The agent's own conclusions start with "Inference:" and name the quoted facts they rest on.

## The explained note

`<name>-explained.md` teaches what the lead map found, for a reader who will not read the pages. It is written from the saved tier 1 and tier 2 pages: every fact is found in one of them, the lead map only plans which sub-questions to cover and which page answers each, and none of its wording is copied.

- Frontmatter: as the lead map (`ai-research` tag, `question:`, `researched:`, `depth:`), plus `lead_map: "[[<name>]]"`; the lead map links back to it under `## Question`.
- Right under the title, the same callout first line; its second line says it was written by `note-builder` from the pages the `researcher` saved.
- Sections (as in `llm-agent-config-practices-explained.md`), in this order: `**In short:**` (three to six sentences); one `##` per sub-question of the lead map, ordered for learning (short theory, an example, more theory on the example), with figures where they help; `## Open questions` (the lead map's Not confirmed, as questions); `## References`, last, in the lead map's format, listing only the pages the note cites.
- Citations: APA in-text, as in the lead map, without quote lines.
- Writing: the criteria of `.claude/knowledge/note-writing.md`, like any note.

## Checks

- `research_check.py <note>`: the quotes against their saved pages (`verificare.md`); it also checks spec sheets (`specs.md`), which use the same quote lines. On an explained note, which has no quotes, it checks that every page its References names is saved.
- `note_check.py`: the tag, the callout, the name, links, the bibliography; in every note outside `research/`, a 12-word run copied from a research note's own prose (quote lines aside) and a cited URL that a research note ranks tier 3 or did not save.
- `.surse/web/` is git-ignored and not regenerable (`surse.md`): a saved page is the only copy if the web page disappears.
