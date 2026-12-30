# Style: Linux man page

Shared by `code-docs-builder` and `code-docs-reviewer`, read when the brief or the overview's `docs_style` names `man`. Professional project docs written as Linux manual pages, following man-pages(7) from Linux man-pages 6.9.1 (source saved in `.surse/web/man-pages-7.txt`). Each module page reads like a Section 3 page: fixed headings in a fixed order, terse wording, every return value and error spelled out. The rules below are condensed from the vault notes built from that page; each rule names the note section that holds the full text and the reasons. Read that section whenever a rule here is not enough to decide a case.

## Adapting a man page to Obsidian

These are vault decisions, not man-pages(7) rules: the docs are Markdown notes, not roff.

- The headings keep their man-page names in capitals, as `##` headings (`## RETURN VALUE`); a `.SS` subsection becomes `###`.
- Fonts: man pages use bold for literal names and italics for arguments ([[man-pages-conventions#Fonts on pages that describe functions]]). In these notes every identifier, argument, path and value still goes in backticks (`projects.md`, Writing), because a bare `<` or `_` breaks Obsidian. Inside the SYNOPSIS block there are no fonts at all.
- A reference to another page keeps the man form `name(section)` in code font (`pipe(2)`) for system pages ([[man-pages-conventions#References to other man pages]]); a reference to a page of the same project is a wikilink.
- No `.TH` title line: the frontmatter and the `# <name> <module>` title replace it.

## Module page layout

One `<name>-<module>` note per header/source pair. The headings come in the order of [[man-pages-structure#The sections of a page, in order]], and only those the module needs. NAME, SYNOPSIS, DESCRIPTION and SEE ALSO are always present; they are the four sections man-pages(7) highlights.

1. `## NAME`: one line, `<module> - <what it provides>`, all lowercase except where a name requires capitals ([[man-pages-structure#NAME]]).
2. `## LIBRARY`: the library and how to build against it: the folder, the sources to compile, and the flags that matter ([[man-pages-structure#LIBRARY]]).
3. `## SYNOPSIS`: one `<!-- fragment -->` C++ block with the `#include` line, then every public declaration. Declarations are not separated by blank lines, except to group related ones ([[man-pages-conventions#SYNOPSIS: prototypes and continuation lines]]).
4. `## DESCRIPTION`: what the module does and how it interacts with the caller, files and descriptors; the usual case first, no implementation details unless they are critical for understanding the interface ([[man-pages-structure#DESCRIPTION]]). One `###` per type, and inside it the members as a definition list, the man `.TP` form: `` **`member()`** `` on its own line and the description on the very next line, not indented (in Markdown an indented paragraph after a blank line becomes a code block).
5. `## RETURN VALUE`: for each function, the values it returns and the condition for each. When `errno` reports a failure, write "`errno` is set to indicate the error", the man-pages(7) wording ([[man-pages-conventions#RETURN VALUE: how errno is described]]).
6. `## ERRORS`: the error conditions the module itself detects or reports, one entry per condition even when two conditions share a name, in alphabetical order. Errors that only pass through from a system call name that call's page instead of copying its list ([[man-pages-structure#ERRORS]]).
7. `## ENVIRONMENT`, `## FILES`: only if the module reads environment variables or files.
8. `## ATTRIBUTES`: thread safety, only when it was checked against the code; otherwise leave the heading out ([[man-pages-structure#ATTRIBUTES]]).
9. `## STANDARDS`: the language standard and the platform interfaces the module relies on (for example C++20, Linux-specific `epoll`), as a list that ends with a period ([[man-pages-structure#STANDARDS]]).
10. `## HISTORY`: the commit in which the module appeared and the commits that changed its interface, from `git log` ([[man-pages-structure#HISTORY]]).
11. `## NOTES`, `## CAVEATS`: notes; misuse a caller can fall into without a defect of the code ([[man-pages-structure#CAVEATS]]).
12. `## BUGS`: defects and limits of the code, as the table `Issue | Trigger | Effect | Where | Verified`, each row reproduced against the built code or marked "code reading" ([[man-pages-structure#BUGS]]).
13. `## EXAMPLES`: a complete program (rules below).
14. `## SEE ALSO`: comma-separated, ordered by section number and then by name, no period at the end: the system pages first (`epoll_wait(2), socket(7)`), then the other module pages as wikilinks ([[man-pages-structure#SEE ALSO]]).
15. `## References`: the repo entry and every other source read (APA, `.claude/rules/bibliography.md`). This is a vault heading, not a man section.

No AUTHORS, REPORTING BUGS or COPYRIGHT section: man-pages(7) discourages the first and does not use the other two.

## Wording

From [[man-pages-style-guide]]:

- Gender-neutral language; "they" for a person of unknown gender ([[man-pages-style-guide#Gender-neutral language]]).
- American spelling ([[man-pages-style-guide#Spelling]]).
- The preferred terms and the terms to avoid in the two tables of [[man-pages-style-guide#Preferred terms]] and [[man-pages-style-guide#Terms to avoid]]: check every doubtful word there.
- "null pointer" or `NULL` for a pointer, "null byte" for `'\0'`, "terminating null byte" for the end of a string; never "NUL" ([[man-pages-style-guide#NULL, NUL, null pointer and null byte]]).
- "e.g.", "i.e." and "etc." follow [[man-pages-style-guide#Abbreviations: e.g., i.e., etc., a.k.a.]].
- Hyphenate attributive compounds ("a run-time check") and follow the prefix rules ([[man-pages-style-guide#Hyphenation of attributive compounds]], [[man-pages-style-guide#Hyphenation after prefixes: multi, non, pre, re, sub]]).
- `###` subsection headings: capital only for the first word, except proper nouns and identifier names ([[man-pages-style-guide#Capitalization of subsection headings]]).

## EXAMPLES

From [[man-pages-style-guide#Example programs]] and [[man-pages-style-guide#Shell sessions that go with an example]]:

- An example is worth adding only if it shows more than the textual description gives; a program that only calls the interface usually serves little purpose.
- Short: ideally under 100 lines. Complete: it compiles without warnings with the project's warning flags (`-Wall`), and the agent builds and runs it against the documented commit.
- Every call that can fail is followed by error checking. The program ends with `EXIT_SUCCESS` or `EXIT_FAILURE`, never `0` or `1`. (The source names C and `exit()`; for C++ code the same constants apply.)
- Where possible, the program takes command-line arguments so the reader can experiment with it.
- Kernighan and Ritchie layout with 4-space indents and no tabs, unless the project's code style says otherwise.
- A free-standing comment that is a full sentence ends with a period; a tag comment on a code line does not.
- A shell session that runs the program comes before its source, indented by four spaces, in a `text` block; the program then goes under `### Program source`.
