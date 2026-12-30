---
name: grill
description: Interview the owner in numbered rounds about a plan or design until nothing is left silently assumed - each question with a recommended answer and its door and blast radius, "yes" accepts. Use when the owner says grill, grill me, stress-test this, or when the design of a setup change or a project starts. Designs only; building waits for the owner's go.
---

# Grill (design interview in rounds)

Adapted from mattpocock/skills (MIT), `skills/productivity/grilling/SKILL.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`.

The goal is a shared understanding of a plan before anything is built. Picture the plan as a design tree: every decision opens the decisions that depend on it. The **frontier** is every decision whose prerequisites are already settled, so it can be asked now without guessing an answer the owner has not given yet.

Arguments: $ARGUMENTS (the plan, idea or ticket to grill)

## 1. Gather the facts first

Finding facts is Claude's job, never the owner's. Before a round, read what the frontier questions depend on: the config, the scripts, the notes, the docs of a tool. Never ask the owner something a file or an official doc answers. A lookup too big for the main context (many files, a whole repo, several web pages) may go to a subagent, asked first under the subagent rule of `~/.claude/rules/shell-and-permissions.md`. While it runs, only the questions that depend on its answer wait; ask the rest of the frontier now.

Before the first round, read the idea's spec sheet in `specs/` if one exists. If none exists and the idea has real options to compare, write a draft spec sheet (format: `.claude/rules/specs.md`), so the rounds ask about options already laid out.

## 2. Ask one round

A round holds the whole frontier and nothing else. A question whose answer depends on another question of the same round belongs to a later round. Number the questions across the whole grilling (round 2 continues from the last number of round 1), so the owner can answer "Q7: no, ..." in any order. Format, in the chat language:

```
**Q1. <short title>**: <the question, with the options when there are several>

Recommendation: <the answer Claude recommends, and why in one line>
*Door: one-way | two-way. Blast radius: <the files, folders or behaviour it touches>.*
```

Word each question so "yes" accepts the recommendation, and "yes to all" accepts the whole round. The door line follows the decision rule of `~/.claude/rules/answer-style.md`; a plain preference question that changes no file skips it. Then stop and wait for the answers.

## 3. Record, then recompute

As soon as the owner answers, write the round to a memory file (the one the ticket's `--ref` names, or a new project memory for this design, listed in `.claude/memory/grill-records-index.md`, never in `MEMORY.md`): each question in one line with the answer, amendments in the owner's words. When the grilling has a spec sheet, the memory keeps the rounds only; the design goes in the spec sheet at close (step 4). Nothing settled may exist only in the conversation. A later round that changes an earlier answer says so, and the later answer wins.

Questions use the terms of the glossary the design falls under: `setup/glossaries/setup.md` for the setup, `setup/glossaries/<project>.md` for a project. A term a round settles (the name of a concept, or a word rejected) goes into that glossary in the same step, the rejected word under `_Avoid_` (format: `.claude/rules/glossary.md`).

Settled answers move the frontier: recompute it, look up the facts its new questions need (step 1) and ask the next round.

## 4. Close

The grilling ends when the frontier is empty: every branch visited, nothing assumed. Say so, and wait for the owner to confirm the understanding is shared. Then:

- the spec sheet gets its Decision, Design and Build plan from the settled rounds, `status: accepted`, and its `grill:` field set to the memory file; where rounds differ, the later one wins;
- the memory file states the final design by linking the spec sheet, with no design section of its own. A grilling without a spec sheet (no real options) states the final design in the memory file;
- every settled point that passes the decision bar of `.claude/rules/setup_docs.md` becomes a decision file in `setup/decisions/`, in that rule's format, its source the memory file. A code project has no decision folder yet: propose one to the owner (door, blast radius) before writing it;
- work that follows from it becomes subtickets of the design's ticket (`tickets.py add --parent N`, the spec sheet as `--ref`, which names the memory in `grill:`; the memory when there is no spec sheet), one per piece that can be built and checked on its own; with no ticket for the design, add one first as their parent;
- nothing is built in the grilling session itself unless the owner says go.

## Never

- Ask the owner a fact a file, a script or a doc can answer.
- Ask a question that depends on an answer not given yet.
- Act on a decision before the round that settles it is answered.
