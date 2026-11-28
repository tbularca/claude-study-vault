---
name: drift-report
description: Compare the docs in projects/<name>/ with the code in <repos>/<name> and report only where they differ - files gone or added, line counts, names a file no longer defines, described behaviour the code changed. Use when the owner says drift, drift report, asks whether the project docs still match the code, or says he changed a documented repo. Reports only; fixing the docs is a separate task.
---

# Drift report (project docs against their repo)

Project docs are written once and the code keeps moving. This skill finds where a note in `projects/<name>/` no longer matches `<repos>/<name>`. It reports and changes nothing: no note, no repo file. The idea comes from the drift report of the Elephant-Goldfish Model (`github.com/google/elephant-goldfish-model/skills/egm-drift-report/SKILL.md`), cut down to what a script can compare plus a reading of the files that changed.

Arguments: $ARGUMENTS (project folder names; none = every folder in `projects/`)

## 1. Run the script

`python3 .verificare/project_drift.py [name...]`

It compares the file tables, the repo paths named in the notes and the repo's activity since each note was last edited; its docstring lists the checks. A project printed as "skipped" has no `Repo:` line or no repo on disk yet: say so in the report and go on.

## 2. Confirm every line

Each printed line is a candidate. Open the note at the line given and the file in the repo, and keep the line only when the two really differ. A line that is wrong (an example path, a name that moved to another file of the same table row) goes under Dismissed with the reason.

## 3. Read what changed, and only that

For each file printed as "changed in a commit on or after" or "has uncommitted changes":

1. Read the change: `git -C <repo> log -p --since=<date> -- <file>` for commits, `git -C <repo> diff -- <file>` for uncommitted work.
2. Find where the notes describe that file: `grep -n` for its name in `projects/<name>/*.md`, then read those sections.
3. Compare what the note says with what the code now does. Look for:
   - **Missing:** the note describes something the code no longer has.
   - **Changed:** the note says one thing, the code does another (a value, an order of steps, a type, a flag).
   - **Undocumented:** project code the notes do not cover. Third-party code is never a finding (`projects.md`, Scope).

Files with no printed line are not read: nothing in the repo says they changed after the note did.

A lesson note of a learning project reviews one commit, named in its `## What you wrote` section. Code that moved on after that commit is not drift in that section.

## 4. Report

In chat, nothing written to a file. One block per note that has findings, each finding on one line: `note:line` and `repo file:line`, what differs, and which side looks out of date. End with the Dismissed lines and the skipped projects. A project with nothing to report gets one line: "No drift."

The owner decides for each finding whether the note or the code changes. Updating the notes is then a normal `projects/` task under `projects.md`; the repo is edited only when he asks.

## Never

- Edit, build inside, commit to or otherwise write in the repo. Only read-only git (`ls-files`, `log`, `diff`, `status`, `show`).
- Fix a note while reporting. A fix bundled into a check reads as scope creep (`~/.claude/rules/shell-and-permissions.md`).
