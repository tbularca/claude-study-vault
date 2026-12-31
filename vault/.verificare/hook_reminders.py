"""PreToolUse hook: reminds Claude of a rule that depends on the path of the
file it is about to write, by denying the call once; the same call then passes.

Hook: PreToolUse (Edit|Write|Bash)
Blocks: the first edit or shell command that writes a file matching a row of
  REMINDERS, once per file, language or session as the row says; never a
  subagent's
On failure: allow, a missing reminder must not stop work
Timeout: 5 s
Self-test: .verificare/hooks_selftest.py
Needed because: rules were missed although Claude had them in context; each
  row of REMINDERS names its evidence (transcripts, 2026-12-25); shell
  commands count since about 1,600 lines went into a plugin through them
  without one reminder

To add a reminder: one row in REMINDERS and its cases in hooks_selftest.py.
A call that matches several rows is denied once, with all their texts.
Nothing outside the vault, <repos> and ~/.claude matches a row, so the
session scratchpad and /tmp need no exemption.

Bash commands are read as text by shell_lib.py: redirections, tee, sed -i, the
targets of cp and mv, and Python code in the command itself (-c or a heredoc)
that opens a file for writing. A false stop costs a turn, so whatever the text
does not show passes: a script file that writes (python3 edit.py), a path with
an unknown variable or a {a,b} list, a folder copied whole, paths Python
computes or takes from sys.argv, os.replace and shutil in Python, code of
other languages (node, perl -pi), git, patch, and commands behind xargs,
timeout or bash -c.

is_agent_code() is also what transcript_report.py counts, so the reminder and
the figures about it mean the same files. It lives here because a hook starts
on every edit and command and must stay light; the report can afford to
import it. For the same reason our plugins are read from the text of
plugin_export.py: importing it would load setup_export.py and PyYAML.

Usage (Claude Code runs it, passing the hook event JSON on stdin):
    hook_reminders.py < pretooluse-event.json
Reads: the event; for a code file the Languages table of conduct.md, for a
plugin file the PLUGINS list of .export/plugin_export.py. Writes: its session
state (hook_lib.py).
Needs: Python 3.8+, standard library only.
"""

import ast
import fnmatch
import functools
import glob
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import hook_lib

VAULT = hook_lib.VAULT
HOME = str(Path.home())
# Resolved like the edited path, so a symlink on the way changes nothing
GIT_REPOS = (Path.home() / "Files" / "Git").resolve()
HOME_CLAUDE = (Path.home() / ".claude").resolve()

CONDUCT = VAULT / ".claude" / "knowledge" / "code" / "conduct.md"
# A row of its Languages table: | `.js` (Obsidian plugins) | `javascript.md` |
LANGUAGE_ROW = re.compile(r"\|([^|]+)\| `([\w-]+\.md)` \|")
IN_BACKTICKS = re.compile(r"`([^`]+)`")
# The languages of that table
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
INTERFACE_SUFFIXES = {".css", ".htm", ".html"}
CODE_NAMES = {"CMakeLists.txt", "composer.json"}
COURSE_FOLDER = re.compile(r"Y\d+H\d+_.+")
# Scripts and check files the main session edits itself
SCRIPT_FOLDERS = {VAULT / ".verificare", VAULT / ".export", VAULT / ".figuri"}

PLUGINS_FOLDER = VAULT / ".obsidian" / "plugins"
PLUGIN_EXPORT = VAULT / ".export" / "plugin_export.py"
PLUGIN_LIST = "PLUGINS"
PLUGIN_MAIN_FILE = "main.js"  # every installed plugin has it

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
PER_LANGUAGE = "language"
PER_SESSION = "session"

# What a command that writes a file must hold; most commands stop here
MAY_WRITE = re.compile(r">|\b(?:tee|sed|cp|mv|python)")
GLOB_PATTERN = re.compile(r"[*?[]")


# ---- What the setup says about a path ----


@functools.lru_cache(maxsize=None)
def own_plugins():
    """The vault folder names of our Obsidian plugins."""
    for node in ast.parse(PLUGIN_EXPORT.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        if any(getattr(target, "id", None) == PLUGIN_LIST for target in targets):
            return frozenset(ast.literal_eval(node.value))
    raise hook_lib.HookError(f"no {PLUGIN_LIST} list in {PLUGIN_EXPORT}")


def checklists(path):
    """The checklists of a code file's language; two for a `.h`, which is C
    or C++."""
    # A shebang such as `bash` is listed without a dot
    kinds = {path.name, path.suffix, path.suffix[1:]}
    names = []
    for line in CONDUCT.read_text(encoding="utf-8").splitlines():
        row = LANGUAGE_ROW.fullmatch(line)
        if row and not kinds.isdisjoint(IN_BACKTICKS.findall(row.group(1))):
            names.append(row.group(2))
    if not names:
        raise hook_lib.HookError(f"no checklist for {path.name} in {CONDUCT}")
    return names


# ---- Conditions: each takes the resolved path of the edited file ----


def is_code_file(path):
    return path.suffix in CODE_SUFFIXES or path.name in CODE_NAMES


def is_agent_code(path, is_new):
    """Code that code-developer writes unless the change is small: any code
    file of a project or of our Obsidian plugins, or a new one in the vault or
    in ~/.claude."""
    if not is_code_file(path):
        return False
    if GIT_REPOS in path.parents:
        return True
    if PLUGINS_FOLDER in path.parents:
        plugin = path.relative_to(PLUGINS_FOLDER).parts[0]
        if plugin in own_plugins():
            return True
        # Somebody else's plugin; without the file it is one we are starting
        if (PLUGINS_FOLDER / plugin / PLUGIN_MAIN_FILE).exists():
            return False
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


def needs_checklist(path):
    """Code for code-developer, and the scripts the main session edits."""
    is_script = is_code_file(path) and not SCRIPT_FOLDERS.isdisjoint(path.parents)
    return is_script or is_edited_agent_code(path)


def is_designed_figure(path):
    """A figure script whose figures somebody designs, new or not."""
    if path.parent != FIGURE_FOLDER or not fnmatch.fnmatch(path.name, FIGURE_SCRIPT):
        return False
    return not any(fnmatch.fnmatch(path.name, name) for name in DATA_FIGURE_SCRIPTS)


def is_interface_file(path):
    """A file of a project or of our Obsidian plugins that may hold what a
    person sees. A plugin builds its pages in its main.js, so the text leaves
    the last word to whoever reads it."""
    if GIT_REPOS in path.parents:
        return path.suffix in INTERFACE_SUFFIXES
    if PLUGINS_FOLDER not in path.parents:
        return False
    is_own = path.relative_to(PLUGINS_FOLDER).parts[0] in own_plugins()
    return is_own and path.suffix in INTERFACE_SUFFIXES | {".js"}


def is_setup_file(path):
    return path in SETUP_FILES or not SETUP_FOLDERS.isdisjoint(path.parents)


# ---- The reminders ----

# A longer new script goes to code-developer (decision 0074)
NEW_SCRIPT_LINES_MAX = 150


@dataclass(frozen=True)
class Reminder:
    name: str  # names the row in the session state, so never reuse one
    matches: Callable[[Path], bool]
    scope: str  # PER_FILE, PER_LANGUAGE or PER_SESSION: how often it is shown
    # What Claude must do, then when to repeat the call. PER_LANGUAGE fills in
    # {checklists}
    text: str
    evidence: str  # why the row exists, with a date


REMINDERS = [
    Reminder(
        name="code",
        matches=is_edited_agent_code,
        scope=PER_FILE,
        text=(
            "Code file: a small change (a value, a text, a removal, a few "
            f"lines) or a new script of up to about {NEW_SCRIPT_LINES_MAX} "
            "lines is yours, once the knowledge for it is read. For a bigger "
            "one propose code-developer and ask the owner first. Then repeat the "
            "call."
        ),
        evidence=(
            "December: about 31 code files the main session wrote belonged to "
            "code-developer (rough count of the transcripts, 2026-12-25)"
        ),
    ),
    Reminder(
        name="checklist",
        matches=needs_checklist,
        scope=PER_LANGUAGE,
        text=(
            "Code rules: read .claude/knowledge/code/conduct.md, and coding.md "
            "and {checklists} beside it, unless read in this session. Then "
            "repeat the call."
        ),
        evidence=(
            "about 1,600 lines of a plugin's main.js written without reading "
            "conduct.md or javascript.md"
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
    Reminder(
        name="interface",
        matches=is_interface_file,
        scope=PER_SESSION,
        text=(
            "Interface file: if this changes what a person sees, read "
            ".claude/knowledge/ui-design.md and the style that fits first; for "
            "a new interface or a bigger change propose ui-designer and ask "
            "the owner. Then repeat the call."
        ),
        evidence="the owner asked for it with the two agents",
    ),
]


def remind(event):
    if "agent_id" in event:  # the rows are for the main session
        return
    paths = written_paths(event)
    matching = [
        (reminder, path)
        for reminder in REMINDERS
        for path in paths
        if reminder.matches(path)
    ]
    if not matching:
        return
    with hook_lib.session_state(event) as state:
        shown = state.setdefault("shown", [])
        new_texts = []
        for reminder, path in matching:
            keys, text = keys_and_text(reminder, path)
            if not set(keys).isdisjoint(shown):
                continue
            shown += keys
            if text not in new_texts:  # one command can write several files
                new_texts.append(text)
    if new_texts:
        hook_lib.block(event, "\n".join(new_texts))


def keys_and_text(reminder, path):
    """What the session state records once the reminder is shown for the path,
    and the text to show. Any key already recorded keeps it silent."""
    if reminder.scope == PER_LANGUAGE:
        names = checklists(path)
        text = reminder.text.format(checklists=" or ".join(names))
        return [f"{reminder.name} {name}" for name in names], text
    if reminder.scope == PER_FILE:
        return [f"{reminder.name} {path}"], reminder.text
    return [reminder.name], reminder.text


# ---- The files a call writes ----


def written_paths(event):
    """The absolute paths a call writes, with ~ and symlinks resolved."""
    folder = Path(event.get("cwd", VAULT))
    if event.get("tool_name") == "Bash":
        return shell_paths(tool_input_text(event, "command"), folder)
    file_path = Path(tool_input_text(event, "file_path"))
    # Joining keeps an absolute path as it is
    return [(folder / file_path.expanduser()).resolve()]


def tool_input_text(event, name):
    """A field of the tool input that must be a text with something in it."""
    tool_input = event.get("tool_input")
    text = tool_input.get(name) if isinstance(tool_input, dict) else None
    if not isinstance(text, str) or not text:
        raise hook_lib.HookError(f"no {name} in the hook input")
    return text


def shell_paths(command, folder):
    """The files a shell command writes, each once."""
    if not MAY_WRITE.search(command):
        return []
    # Imported here: most commands never need it
    import shell_lib

    try:
        written = shell_lib.written_paths(command, str(folder), {"HOME": HOME})
    except ValueError as error:
        raise hook_lib.HookError(f"unreadable shell command ({error})") from error
    paths = {}  # a dict keeps the order
    for name in written:
        names = [name]
        if GLOB_PATTERN.search(name):
            # Files it matches now, never a new one. Only in the last part:
            # a search through many folders could take long
            is_quick = not GLOB_PATTERN.search(os.path.dirname(name))
            names = glob.glob(name) if is_quick else []
        paths.update((Path(found).resolve(), None) for found in names)
    return list(paths)


if __name__ == "__main__":
    sys.exit(hook_lib.run_hook(remind))
