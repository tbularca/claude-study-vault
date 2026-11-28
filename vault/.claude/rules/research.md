---
paths:
  - "research/**"
---

# AI research notes (`research/`)

Scope: `research/` only. Notes written by the `researcher` agent from web pages, English, kebab-case names, no MOC and no `moc` property. Nothing here applies to any other folder.

## Leads, not sources

- A research note is **never a source**. The web is not the vault's source of truth and neither is the agent: the note only shows which page says what.
- No note outside `research/` links to a research note, embeds one or lists one in its bibliography; `note_check.py` fails on such a link. Research notes may link to other notes.
- **Promoting a fact** into a real note: Claude reads the saved page in `.surse/web/` itself (not the research note's wording), judges the page as a source under `~/.claude/rules/verification.md`, and the note names that page as its source the way its kind requires (a link, or a bibliography entry; vault `CLAUDE.md`, Sources). Tier 3 pages and pages that were not saved are never promoted.
- Used for: finding candidate sources before notes or an essay (the owner then names the ones to use), comparing options (certs, tools, hardware), locating a real source for a claim the course material leaves open. Not for course content: that comes from the course sources.
- **Depth** (the owner sets it per run; Claude asks when the request does not say):

| Depth | Pages saved, at most | Sub-questions | Sources per claim | Use for |
|---|---|---|---|---|
| quick | 5 | 1 to 3 | one tier 1 or tier 2 | a fact or a definition to locate |
| standard | 12 | 3 to 6 | one tier 1 or tier 2 | a normal question, a comparison of a few options |
| deep | 25 | up to 8 | two independent ones for each claim in `## Short answer` | a decision that matters, a topic survey |

  A number of pages may be given instead ("depth: 8 pages"): the row with the nearest cap above it applies, with that number as the cap.
- Running the agent follows the subagent rule in `~/.claude/rules/shell-and-permissions.md` (ask first). Its report is a claim: Claude reruns `research_check.py` and reads the note before telling the owner what it found.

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
- Source tiers: 1 primary (standards, RFCs, official documentation, laws, original papers), 2 established secondary (textbooks, university pages, recognized technical publishers), 3 everything else (blogs, forums, marketing, summaries). A claim under `## Findings` needs a tier 1 or tier 2 quote.
- The agent's own conclusions start with "Inference:" and name the quoted facts they rest on.

## Checks

- `research_check.py <note>`: every quote is in its saved page word for word, every saved file named exists, every `## Findings` claim paragraph has a quote line. Run by the agent before it reports and by Claude after.
- `note_check.py`: the tag, the callout, the name, links, the bibliography.
- `.surse/web/` is git-ignored and not regenerable (`surse.md`): a saved page is the only copy if the web page disappears.
