# Credits

The people and projects this setup builds on. Each adapted file also says so near its top, in a line of the form `Adapted from <owner>/<repo> (<license>), <file>`, so searching for "Adapted from" lists every borrowed piece with its origin.

**Adapted from other repositories**

- `mattpocock/skills` (https://github.com/mattpocock/skills, MIT), Matt Pocock's skill collection: the `grill`, `say-again` (originally `wait-what`) and `aar` (originally `retro`) skills, the writing-for-agents knowledge file, the glossary and decision file formats, the door and blast radius labels, the bug-fixing loop of the code agents, the rule against tautological checks and several checks of `config-reviewer`. Its license text travels in `.claude/knowledge/config/mattpocock-skills-license.md`.
- `affaan-m/ECC` (https://github.com/affaan-m/ECC, MIT, formerly `everything-claude-code`), the "Everything Claude Code" collection of Claude Code configuration: the confidence filter of the `code-reviewer` agent and the secret patterns of the export scripts' push check. Its license text travels in `.claude/knowledge/config/ecc-license.md`.
- `google/elephant-goldfish-model` (https://github.com/google/elephant-goldfish-model, Apache-2.0), Google's Elephant-Goldfish Model of zero-context reviewers: the fresh-reader method of `note-reviewer`, the drift report, and the verification rules for reviewer findings (one verdict per finding, a failed reviewer did not review). Apache-2.0 asks for its text with every copy and a notice on changed files: the text travels in `.claude/knowledge/config/egm-license.md`, and each credit line says the file was changed.
- An earlier public Claude setup by the same owner: the conduct rules and report format of the code agents, the Style section of the shell checklist, the core verification rules, and the `wrapup` and `pickup` skills.

**Ideas and terms**

- One-way and two-way doors: Jeff Bezos, 2015 letter to Amazon shareholders.
- Ubiquitous language, behind the glossaries: Eric Evans, *Domain-Driven Design*.
- Architecture decision records: Michael Nygard, "Documenting Architecture Decisions" (2011).
- The code smells Shotgun Surgery and Divergent Change: Martin Fowler, *Refactoring*.
- The Power of Ten, behind the `power-of-ten` skill: Gerard J. Holzmann (NASA/JPL), *The Power of Ten – Rules for Developing Safety Critical Code*. Reading the rules for languages other than C follows Stanley Ulili's article *NASA's Power of Ten: Coding Rules That Make Software Easier to Check* (Better Stack). The wording is our own.
- The After Action Review, behind the `aar` skill: the U.S. Army.
- "Say again": a radio procedure word.

Where the setup uses each idea is explained in `setup/docs/setup-credits.md`. Published sources cited in `.claude/knowledge/`, such as books and style guides, are references: each file names its own.
