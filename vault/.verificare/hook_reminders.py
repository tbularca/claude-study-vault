"""PreToolUse hook: reminds Claude of a rule that depends on the path of the
file it is about to write, by denying the call once; the same call then passes.

Hook: PreToolUse (Edit|Write)
Blocks: the first edit that matches a row of REMINDERS, once per file or once
  per session as the row says; never a subagent's edit
On failure: allow, a missing reminder must not stop work
Timeout: 5 s
Self-test: .verificare/hooks_selftest.py
Needed because: rules were missed although Claude had them in context; each
  row of REMINDERS names its evidence (transcripts, 2026-12-25)

To add a reminder: one row in REMINDERS and its cases in hooks_selftest.py.
A call that matches several rows is denied once, with all their texts.
Nothing outside the vault, <repos> and ~/.claude matches a row, so the
session scratchpad and /tmp need no exemption.

is_agent_code() is also what transcript_report.py counts, so the reminder and
the figures about it mean the same files. It lives here because a hook starts
on every edit and must stay light; the report can afford to import it.

Usage (Claude Code runs it, passing the hook event JSON on stdin):
    hook_reminders.py < pretooluse-event.json
Reads: the event. Writes: its session state (hook_lib.py).
Needs: Python 3.8+, standard library only.
"""

import fnmatch
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import hook_lib

VAULT = hook_lib.VAULT
# Resolved like the edited path, so a symlink on the way changes nothing
GIT_REPOS = (Path.home() / "Files" / "Git").resolve()
HOME_CLAUDE = (Path.home() / ".claude").resolve()

# The languages of .claude/knowledge/code/conduct.md
C_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp"}
CODE_SUFFIXES = C_SUFFIXES | {
    ".bash",
    ".cmake",
    ".css",
    ".htm",
    ".html",
    ".js",
    ".php",
    ".py",
    ".sh",
}
CODE_NAMES = {"CMakeLists.txt", "composer.json"}
COURSE_FOLDER = re.compile(r"Y\d+H\d+_.+")

SETUP_FILES = {VAULT / "CLAUDE.md", HOME_CLAUDE / "CLAUDE.md"}
SETUP_FOLDERS = {
    VAULT / ".claude" / "rules",
    VAULT / ".claude" / "skills",
    VAULT / ".claude" / "agents",
    VAULT / ".claude" / "knowledge" / "config",
    HOME_CLAUDE / "rules",
    HOME_CLAUDE / "skills",
    HOME_CLAUDE / "agents",
}

FIGURE_FOLDER = VAULT / ".figuri"
FIGURE_SCRIPT = "gen_*.py"
# These draw what they read from the disk; nobody designs their figures
DATA_FIGURE_SCRIPTS = (
    "gen_setup_*.py",
    "gen_moc_map.py",
    "gen_math_map.py",
    "gen_net.py",
    "gen_drawio.py",
    "gen_schelet.py",
)

PER_FILE = "file"
PER_SESSION = "session"


# ---- Conditions: each takes the resolved path of the edited file ----


def is_agent_code(path, is_new):
    """Code that code-developer writes: any code file of a project, or a new
    one in the vault or in ~/.claude."""
    if path.suffix not in CODE_SUFFIXES and path.name not in CODE_NAMES:
        return False
    if GIT_REPOS in path.parents:
        return True
    if not is_new:
        return False
    if VAULT not in path.parents:
        return HOME_CLAUDE in path.parents
    folders = path.relative_to(VAULT).parts[:-1]
    # The check file of one note, .verificare/<folder>/<note>.py
    is_check_file = len(folders) > 1 and folders[0] == ".verificare"
    # Written by whoever writes the note (conduct.md, Code styles)
    is_course_solution = (
        path.suffix in C_SUFFIXES
        and len(folders) > 0
        and COURSE_FOLDER.fullmatch(folders[0]) is not None
    )
    return not is_check_file and not is_course_solution


def is_edited_agent_code(path):
    return is_agent_code(path, is_new=not path.exists())


def is_designed_figure(path):
    """A figure script whose figures somebody designs, new or not."""
    if path.parent != FIGURE_FOLDER or not fnmatch.fnmatch(path.name, FIGURE_SCRIPT):
        return False
    return not any(fnmatch.fnmatch(path.name, name) for name in DATA_FIGURE_SCRIPTS)


def is_setup_file(path):
    return path in SETUP_FILES or not SETUP_FOLDERS.isdisjoint(path.parents)


# ---- The reminders ----


@dataclass(frozen=True)
class Reminder:
    name: str  # names the row in the session state, so never reuse one
    matches: Callable[[Path], bool]
    scope: str  # PER_FILE or PER_SESSION: how often it is shown
    text: str  # what Claude must do, then when to repeat the call
    evidence: str  # why the row exists, with a date


REMINDERS = [
    Reminder(
        name="code",
        matches=is_edited_agent_code,
        scope=PER_FILE,
        text=(
            "Code file: propose code-developer and ask the owner first. If he "
            "already said to do it here, or it is a one-line fix, repeat the "
            "call."
        ),
        evidence=(
            "December: about 31 code files the main session wrote belonged to "
            "code-developer (rough count of the transcripts, 2026-12-25)"
        ),
    ),
    Reminder(
        name="setup",
        matches=is_setup_file,
        scope=PER_SESSION,
        text=(
            "Setup file: read .claude/rules/setup_changes.md first, and use "
            "the rule-change skill when an existing rule changes. Then repeat "
            "the call."
        ),
        evidence=(
            "setup_changes.md does not load by itself when a rule file or a "
            "CLAUDE.md is edited (its Scope line, 2026-12-25)"
        ),
    ),
    Reminder(
        name="figures",
        matches=is_designed_figure,
        scope=PER_SESSION,
        text=(
            "Figure script: read .claude/knowledge/figure-design.md first "
            "(figures.md), then repeat the call."
        ),
        evidence=(
            "since 2026-12-09 the main session changed figure scripts in 9 "
            "sessions and read figure-design.md first in 4 (transcripts, "
            "2026-12-25)"
        ),
    ),
]


def remind(event):
    if "agent_id" in event:  # the rows are for the main session
        return
    path = edited_path(event)
    matching = [reminder for reminder in REMINDERS if reminder.matches(path)]
    if not matching:
        return
    with hook_lib.session_state(event) as state:
        shown = state.setdefault("shown", [])
        new_texts = []
        for reminder in matching:
            key = reminder.name
            if reminder.scope == PER_FILE:
                key += f" {path}"
            if key not in shown:
                shown.append(key)
                new_texts.append(reminder.text)
    if new_texts:
        hook_lib.block(event, "\n".join(new_texts))


def edited_path(event):
    """The absolute path of the file, with ~ and symlinks resolved."""
    tool_input = event.get("tool_input")
    file_path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(file_path, str) or not file_path:
        raise hook_lib.HookError("no file_path in the hook input")
    # Joining keeps an absolute path as it is
    return (Path(event.get("cwd", VAULT)) / Path(file_path).expanduser()).resolve()


if __name__ == "__main__":
    sys.exit(hook_lib.run_hook(remind))
