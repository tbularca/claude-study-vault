# Style: student

Shared by `code-docs-builder`, `code-docs-reviewer` and `figure-builder` (its Diagrams paragraph), read when the brief or the overview's `docs_style` names `student`. A short guide to a project for a first-year student: what each part is for and how it works, in plain words. It takes the direct wording of `google-style.md` and the exact return values and errors of `man-style.md`. The reader knows basic C++ and has not read the code.

## The notes

One overview and one page per topic, not per file: files that solve one problem share a page (sockets and the wakeup pipe). About 5 to 9 notes, 600 to 1,300 words each without the Synopsis. The notes sit in `projects/<name>/student-style/`, named `<name>-guide-<topic>`; model: `projects/<learning-project>/student-style/`.

**Overview**, in this order: `**In short:**`; the lines `Repo:` and `Documented:`, the only place with a commit; `## What it does`; `## The parts`; one real operation followed from start to end, as a numbered list; `## Build and run`, with the real terminal output; `## Terms`, a table of the words the other pages use; `## Limits`; `## Pages`, in reading order; `## References`.

**Topic page**, in this order:

1. `**In short:**` what this part does, in two or three sentences.
2. `## The problem`: what would be hard without it.
3. `## How it works`: the ideas in the order they happen, with the figures.
4. `## Synopsis`: the public declarations, copied from the headers, as `<!-- fragment -->` C++ blocks. A multi-line enum may go on one line.
5. `## Functions`: one table per type, `Function | What it does | If it fails`. The members a user calls; what the text already explained is not repeated.
6. `## Known bugs`: the major defects of the code, each with what happens. A page whose part has none leaves the section out. No line numbers, no list of every defect.
7. `## References`.

**Diagrams**. Each library page has its class diagram, after the text has introduced the types in it; the classes of the programs are on the page of the first program. Messages get a page of their own for the wire format, with the bytes of the header and of each kind of message, and no Synopsis or Functions. Other figures: one operation from end to end in the overview, the main cycle or states of a part on its page. A figure of the project's other docs is reused only when its text prints at 6 pt or more; else it is redrawn for the guide (`guide_*` in the project's generator) with the main steps and members only, at most 760 px wide with 13 to 14 px text (here this replaces the 12 pt of `figure-design.md`). A class diagram keeps the look and text sizes of `class_diagram.py` instead.

## Writing

- "You" for the reader, present tense, one idea per sentence. A term is explained in the sentence that first uses it, or is in the overview's Terms.
- The reason before the detail: first why something is needed, then its name in the code.
- An analogy only where it shortens the explanation, at most one per page.
- Return values and errors are exact: the value, and the `errno` name where the user will see it.

## Left out

- Source code other than the Synopsis: no function bodies, no example programs, no code written for the docs. Terminal commands and their output are not source code.
- History, commit hashes outside the overview, changelog, dates, test methods ("probe", "code reading"). The last is the exception to `projects.md` (Writing, known bugs): each bug is still reproduced or confirmed in the code, and which of the two is said in the agent's report, not in the guide.
