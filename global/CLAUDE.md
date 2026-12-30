
## How the instructions are organized

This file says who I am; the rules live by topic in `~/.claude/rules/` (no `paths:`, so all load in every session); a project's `CLAUDE.md` and `.claude/rules/` add what is specific to it.

**A topic lives in one place only.** Claude Code concatenates user and project files without precedence, so a contradiction is resolved arbitrarily. A project file adds to a rule here, never repeats it, and reverses one only through an exception its rule file states as such (e.g. a folder rule that bans analogies from another field).

**Before writing a new rule, decide where it goes**: generic (holds in any project: style, permissions, shell, verification) → `~/.claude/rules/`; specific (depends on the project's tools, folders or formats, e.g. Obsidian tags in the vault) → the project's CLAUDE.md or rule file. State the choice and the reason in the reply.

**Keep the config lean**:

- **Each kind of detail has one home.** Always-loaded files (CLAUDE.md, unscoped rules, MEMORY.md) hold only what applies in every session; folder detail goes in that folder's path-scoped rule. A script's workings (options, flags, edge cases) go in its docstring; a rule gives it one line: name, what it does, when to run it. A skill's or agent's procedure stays in its own file; a CLAUDE.md line says only when to use it.
- **A new or changed tool updates its config in the same task.** When a script, plugin toggle, skill, agent or folder is added, renamed or changed, grep CLAUDE.md, the rules, skills, agents and knowledge files for its name and fix every line that describes it. A new script gets its one line in its folder's rule file.
- **A changed rule updates every file that restates it**: grep the config for the old rule's key terms (what it required, its section name), not only its name, and fix every line still describing the old version.
- **A change to the setup fits the whole system**. Anything added or changed in Claude's setup (rule, skill, agent, script, check, setting, export) follows the existing pieces' conventions, reuses their mechanisms instead of adding a parallel one, and is covered by every check, doc and export that covers its kind. Done when all of those pass, not when it works. A project lists its own touchpoints in a rule file.
- **Memory index:** one `MEMORY.md` line per topic; a family of similar memories (one per book, one per project) gets one index memory and one line.
- **Size budget:** a project may set one budget for all its always-loaded text, checked by script. A change that would exceed it moves detail out; when that would leave a rule incomplete, the budget is raised instead, on my word, with the reason recorded.

## About me (the owner)

<Who the owner is: what they study, what they are strong and weak in, their computer and tools, how and when they learn best.>

## This folder (`~/.claude`)

A local git repo (no remote). `.gitignore` is a whitelist (read it for the list; `README.md` describes the status line, theme, sound and spinner tips, never loaded: read it before changing them); transcripts, history, caches and Claude Code's own backups stay out. Git history replaces `.bak` copies. `settings.json` lists `~/.claude`, `<repos>` and `<university>` as extra working directories, so every project can read the rules, the code repos and the vault (its `.claude/knowledge/code/` checklists, named by `code.md`). The vault's `close-session` skill commits this repo too when it changed; otherwise commit only when I ask. Edits here follow `shell-and-permissions.md` (ask first, beyond what I asked).
