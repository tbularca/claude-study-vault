# Writing for agents

Shared by `config-reviewer`, `rule-change` and `retro`: the first judges text that steers Claude, the second writes it, the third proposes it. Applies to every file an agent reads: CLAUDE.md, a rule, a skill, an agent definition, a knowledge file, a memory. Adapted from mattpocock/skills (MIT), `skills/productivity/writing-for-agents/SKILL.md` and `SKILL-MECHANICS.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`.

Where each kind of detail lives and how much always-loaded text may exist are already settled in `~/.claude/CLAUDE.md` ("Keep the config lean") and `.claude/rules/setup_changes.md`; the style of the prose is `~/.claude/rules/writing.md`. This file adds what makes a text work the same way on every run: the agent takes the same path through it each time.

## Pointers

A **pointer** is a line in context that names material outside it and says when to reach it: a skill's `description`, a CLAUDE.md line naming a rule file, a rule naming a knowledge file. Its wording, not the target, decides whether the agent reaches the material. A must-have target behind a weak pointer is a defect: sharpen the pointer first, and move the material inline only if that fails.

A pointer says what the material is and lists its **branches**, the distinct cases that should send the agent to it.

- Put the word that triggers it first.
- One trigger per branch. Synonyms of one case are the same branch written twice; keep one, unless the owner really uses both words (the `wait-what` triggers in two languages are two branches).
- Leave out what the body already says about itself.

## Two costs

- **Context cost:** always-loaded text (CLAUDE.md, unscoped rules, MEMORY.md, skill and agent descriptions) is paid in every session, whether it fires or not. In this vault it is measured against the budget in `.claude/budget.tsv`.
- **The owner's cost:** every file he must remember exists. A skill with `disable-model-invocation: true` has no description in context and Claude cannot start it; only the owner can, with `/name` (Claude Code docs, skills page, invocation table). Use that only for a skill he will always start by hand, never for one another skill or a trigger phrase must reach.

## What goes where in a file

A file holds **steps** (what the agent does, in order) and **reference** (definitions, rules, facts it looks up). Rank each piece by how soon the agent needs it:

1. a step in the file;
2. reference in the file;
3. reference in another file, behind a pointer, read only when the pointer fires.

Inline what every branch needs; move behind a pointer what only some branches need. Reference left inline among steps buries them, and whether the agent attends to a buried step becomes chance. Keep a concept's definition, rules and caveats under one heading, not scattered. A file too long even when every line is live (**sprawl**) thins the agent's attention: move reference out, or split by branch.

## Steps end on a completion criterion

Each step ends on a condition that tells the agent it is done.

- **Clear:** done and not done can be told apart. A vague end ("until understood") invites stopping early, pulled by the steps still ahead. Sharpen the condition first; split the sequence across a real boundary (a subagent, a separate skill) only when the rush is observed and the condition cannot be sharper.
- **Demanding:** "every changed file accounted for" makes the agent dig where "list the changes" does not. The same works for a flat list of rules: "every rule applied".

The strongest criteria can be checked and cover everything.

## Leading words

A **leading word** is a short concept the model already knows (*tight* loop, *red* test, *frontier*), repeated as a single word, never redefined each time. It anchors a whole behaviour in few tokens, in the body and in pointers alike. Prefer an existing word to a coined one: a coined word must be defined, a known one comes with its meaning. A triad spelled out in three places, or a sentence spent pointing at one idea, is a candidate for one word.

## State the target, not only the ban

A prohibition puts the forbidden behaviour in context and makes it more available. Write the behaviour wanted ("one-line comments"). A ban earns its place only as a hard guardrail that cannot be phrased positively; even then, the target behaviour stands next to it. A skill's `## Never` list passes when the steps above it already state the target.

## Claude Code's own practices

From Anthropic's Claude Code pages, saved in `.surse/web/` as `llm-agent-config-practices-cc-best-practices.txt` [BP], `-cc-memory.txt` [Mem] and `-skills-best-practices.txt` [Sk] (ticket 152, grill Q14):

- **Leave out what Claude finds:** a line fails when Claude could find the fact by reading the files and would go and look; both yes, it goes [BP, "Tell Claude what it can't see"].
- **Rule or hook:** a rule that must hold every time, or that keeps being missed however it is worded, belongs in a hook (not in IMPORTANT or capitals, which make Claude over-apply it), a deny rule or a managed setting, which Claude Code applies every time; a hook that only enforces a preference goes, and Claude decides [BP, "Deterministic and non-deterministic instructions"].
- **Built-in instructions:** a rule must not compete with what Claude Code adds on its own, such as its commit and pull-request guidance; switch the built-in off instead (`includeGitInstructions`, `attribution`) [Mem].
- **Skill reference files:** linked straight from SKILL.md, one level deep, since a file reached through another file may be only previewed; a reference file over 100 lines opens with a table of contents [Sk].

## Pruning

- **Cache:** text that restates what one command or one file shows (a script's flags, a folder listing, a count) is a copy that goes stale. Keep only what the agent cannot find by looking: the unwritten convention, the reason behind a choice, the trap no file admits.
- **Relevance:** every line still bears on what the file does. Stale layers settle because adding feels safe and removing feels risky.
- **No-op:** a sentence that asks for what the model already does by default costs load and changes nothing. Delete the whole sentence. A word added only to push effort (*be thorough*, *keep going*, *don't be lazy*) is a no-op too, and on current models it tends to cause over-work: delete it; when the behaviour matters, give a check to pass instead [BP, "What you can stop doing"].
