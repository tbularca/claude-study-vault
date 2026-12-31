---
paths:
  - "projects/<learning-project>/**"
---

# Professional project docs

Scope: the `projects/` folders whose docs are professional, listed in `paths:` above. A student guide in a `student-style/` subfolder follows `student-style.md` instead; only its export line below applies to it. A new project that gets professional docs adds its folder to `paths:`. `projects.md` still applies (place, names, scope, writing, figures, verification).

an API reference with class diagrams, written like a professional project's docs, not a lesson. Model: `projects/<learning-project>/`.

- **Who writes them:** the `code-docs-builder` agent, in the style named by the overview's frontmatter field `docs_style`. Its values are the style files in `.claude/knowledge/code-docs/`, `<value>-style.md` (`man`: Linux man-pages; `google`: Google developer style guide); the style file also sets the layout of the module pages. `note_check.py` flags a value with no style file.
- **Shared notes, both styles:** `<name>-overview` (In short; the lines `Repo:` and `Documented:` with the commit and the working-tree state; Status table; Architecture: module/include figure, class diagram of every type with its full public interface, a sequence diagram per main flow; Modules table with File, Lines, Defines and Reference columns, the format `drift-report` reads; Conventions: errors, ownership, byte order, threads; Building, with the real warnings; Quick start: a complete program and its real output). `<name>-changelog`: one entry per docs update, newest first, its commit range and one row per commit, checked against the diff, not the commit message. Between them, one `<name>-<module>` note per header/source pair, laid out by the style file.
- **Paragraphs**: as in `~/.claude/rules/writing.md` (One topic per paragraph). The overview's In short takes about three: what the project is and its base library; the other libraries; the programs and what works or fails today. Model: `<learning-project>-overview`. An update that adds a sentence re-splits the paragraph it lands in when it grew past one topic.
- **Not in them:** what the project was rebuilt from, walkthroughs, theory links, `## C++ used here`, `## Test runs`, a teaching tone. Claims are still verified by building and running probes in the scratchpad; a measured result names the commit it was measured at.
- **Written or updated only on the owner's command, never automatically**. "Update the `<name>` docs" means briefing `code-docs-builder` with `mode: update`.
