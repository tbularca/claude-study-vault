"""Stop hook: runs note_check.py on the notes changed since Claude's last stop,
whatever changed them, and sends Claude back once if they have problems.

Hook: Stop (no matcher)
Blocks: the end of a turn, once per version of a note with a problem
On failure: allow, nothing is recorded, so the next stop checks the same notes
Timeout: 30 s
Self-test: .verificare/hooks_selftest.py
Needed because: the edit hook sees only Edit and Write; 657 of 955 shell
  commands that wrote a .md file had no check in the same command
  (transcripts, 2026-12-25)

Which notes: those of schimbate.py (changed since the last commit) whose file
changed after the session started or was resumed, minus the versions this
hook already checked in this session. What is left changed since the last
finished check. The Stop input has no start of turn, and the start of the
last prompt would be too late: a prompt can arrive in the middle of a turn,
and an agent or a background command can write after one ends. The price: a
note the owner or another session changed is listed too, so the message says to
leave such a note alone.
A version is recorded only when its check is finished. So notes wait for a
later stop when agents still run, when Claude already works because of a Stop
hook (the loop guard) and when this hook fails.

Not covered: notes committed in the same turn and notes in a renamed folder
(their files do not change); the checks at session close see both. Unlike
hook_note_check.sh it does not redraw the map of a changed MOC: a check at
the end of a turn writes no vault file, and the close redraws the maps.

Usage (Claude Code runs it, passing the hook event JSON on stdin):
    hook_stop_note_check.py < stop-event.json
Reads: the event, the session transcript, git state, the changed notes.
Writes: its session state (hook_lib.py).
Needs: Python 3.8+, git, standard library only.
"""

import hashlib
import json
import mmap
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import hook_lib
import schimbate

NOTE_CHECK = hook_lib.VAULT / ".verificare" / "note_check.py"
# Below the 30 s of the settings entry, so that a slow check is reported:
# Claude Code drops a hook that times out. All 1118 notes take 9 s.
CHECK_SECONDS_MAX = 25
TOTAL_LINE = re.compile(r"\d+ notite, (\d+) probleme")
WARNING_PREFIX = "   warning: "

# Types of background tasks in which agents work, so notes may be half written
AGENT_TASK_TYPES = ("subagent", "teammate", "workflow")

# Claude Code records the hooks of a resumed session under this name, so the
# time of a resume is known only while some SessionStart hook is registered
# (tickets.py welcome). Inside a message the quotes would be escaped, so only
# a real record matches.
RESUME_RECORD = b'"hookName":"SessionStart:resume"'

PROBLEM_CHARACTERS_MAX = 4000
MESSAGE = """\
note_check.py found problems in notes changed since your last stop. Fix them \
in the notes you changed. Another session or the owner may have changed some of \
these notes: leave a note you did not change alone. This version of a note \
is not reported again.
"""


def check_changed_notes(event):
    if "agent_id" in event:  # a subagent stopped, not Claude's turn
        return
    if hook_lib.is_stop_repeat(event) or are_agents_running(event):
        return
    with hook_lib.session_state(event) as state:
        checked_versions = state.get("versions", {})

    started = session_start(Path(event["transcript_path"]).expanduser())
    versions = changed_versions(started)
    new_versions = {
        note: version
        for note, version in versions.items()
        if checked_versions.get(note) != version
    }
    problems = note_problems(sorted(new_versions)) if new_versions else []

    with hook_lib.session_state(event) as state:
        state["versions"] = {**checked_versions, **new_versions}
    if problems:
        hook_lib.block(event, MESSAGE + shortened(problems))


def are_agents_running(event):
    tasks = event.get("background_tasks")
    if not isinstance(tasks, list):
        raise hook_lib.HookError("no background_tasks in the hook input")
    return any(task.get("type") in AGENT_TASK_TYPES for task in tasks)


def session_start(transcript_path):
    """When the session was last resumed, else when it began (epoch time)."""
    with open(transcript_path, "rb") as file, mmap.mmap(
        file.fileno(), 0, access=mmap.ACCESS_READ
    ) as transcript:
        resume_position = transcript.rfind(RESUME_RECORD)
        if resume_position != -1:
            transcript.seek(transcript.rfind(b"\n", 0, resume_position) + 1)
        # The first records of a transcript carry no time
        for line in iter(transcript.readline, b""):
            timestamp = json.loads(line).get("timestamp")
            if timestamp:
                # Before Python 3.11 fromisoformat() does not know the "Z"
                return datetime.fromisoformat(
                    timestamp.replace("Z", "+00:00")
                ).timestamp()
    raise hook_lib.HookError(f"no start time in {transcript_path}")


def changed_versions(started):
    """Note -> hash of its content, for the notes changed since then."""
    notes = schimbate.git_changed()
    if notes is None:
        raise hook_lib.HookError("git cannot list the changed notes")
    versions = {}
    for note in notes:
        path = hook_lib.VAULT / note
        # ctime, not mtime: `mv` and `cp -p` keep the old mtime
        if path.stat().st_ctime >= started:
            versions[note] = hashlib.sha256(path.read_bytes()).hexdigest()
    return versions


def note_problems(notes):
    """The lines note_check.py prints about notes with problems."""
    try:
        result = subprocess.run(
            [sys.executable, str(NOTE_CHECK), *notes],
            cwd=hook_lib.VAULT,
            capture_output=True,
            text=True,
            timeout=CHECK_SECONDS_MAX,
        )
    except subprocess.TimeoutExpired as error:  # its own text lists every note
        raise hook_lib.HookError(
            f"note_check.py stopped after {CHECK_SECONDS_MAX} s, "
            f"{len(notes)} notes not checked"
        ) from error
    lines = result.stdout.splitlines()
    total = TOTAL_LINE.fullmatch(lines[-1]) if lines else None
    if total is None:  # every finished run ends with a total
        last_error = (result.stderr.splitlines() or ["no output"])[-1]
        raise hook_lib.HookError(f"note_check.py failed: {last_error}")
    if total.group(1) == "0":
        return []
    return without_warnings(lines[:-1])


def without_warnings(lines):
    """Drop the warnings, and the title of a note that has nothing else."""
    kept = []
    title = None
    for line in lines:
        if line.startswith("== "):
            title = line
        elif not line.startswith(WARNING_PREFIX):
            if title is not None:
                kept.append(title)
                title = None
            kept.append(line)
    return kept


def shortened(lines):
    """The lines as one text, cut at a line end when it would be too long."""
    text = "\n".join(lines)
    if len(text) <= PROBLEM_CHARACTERS_MAX:
        return text
    kept = text[:PROBLEM_CHARACTERS_MAX].rpartition("\n")[0]
    hidden_count = len(lines) - len(kept.splitlines())
    return (
        f"{kept}\n... {hidden_count} more lines. All changed notes: "
        "python3 .verificare/note_check.py"
    )


if __name__ == "__main__":
    sys.exit(hook_lib.run_hook(check_changed_notes))
