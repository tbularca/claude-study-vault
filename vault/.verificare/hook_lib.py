"""What the vault's Python hooks share: reading the hook event, the Stop loop
guard, per-session state, and the outputs Claude Code reads.

A hook is one function that takes the event, started by run_hook():

    import hook_lib

    def remind(event):
        with hook_lib.session_state(event) as state:
            is_first = "reminded" not in state
            state["reminded"] = True
        if is_first:
            hook_lib.block(event, "Read the rule first, then repeat the edit.")

    if __name__ == "__main__":
        sys.exit(hook_lib.run_hook(remind))

run_hook() turns every failure, a crash included, into one line on stderr
and exit code 1: Claude Code shows the line and carries on. So the header of
a hook built on this file says `On failure: allow`. The header lines each
hook must have: check_hook_headers in config_lib.py.

Hooks that do not use this file: tickets.py (its self-test and the setup
export copy it alone) and ~/.claude/shell_rule_hook.py (runs in every
project, so it may not depend on the vault).

Usage: imported by a hook of .verificare/, never run directly.
Reads: the hook event on stdin. Writes: one JSON file per hook and session in
~/.local/state/claude-vault-hooks/, a folder only the user can open; files
not written for STATE_MAX_DAYS days are deleted.
Self-test: .verificare/hooks_selftest.py
Needs: Python 3.8+, standard library only, Linux or macOS (fcntl).
"""

import contextlib
import fcntl
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent

# The running hook: names its state files and its failure line
HOOK_FILE = Path(sys.argv[0])

STATE_FOLDER = Path.home() / ".local" / "state" / "claude-vault-hooks"
LOCK_NAME = "lock"
STATE_MAX_DAYS = 7
SECONDS_PER_DAY = 86_400
# The session id becomes part of a file name, so no "/" and no "."
SESSION_ID = re.compile(r"[A-Za-z0-9_-]{1,100}")


class HookError(Exception):
    """The hook cannot do its job; the text says why."""


# ---- Running a hook ----


def read_event():
    """The event Claude Code sends on stdin, its two shared fields checked."""
    if sys.stdin.isatty():
        raise HookError("no hook event: stdin is a terminal")
    try:
        event = json.load(sys.stdin.buffer)
    except ValueError as error:
        raise HookError(f"the hook input is not JSON ({error})") from error
    if not isinstance(event, dict):
        raise HookError("the hook input is not a JSON object")
    if not SESSION_ID.fullmatch(str(event.get("session_id", ""))):
        raise HookError("no usable session_id in the hook input")
    if not isinstance(event.get("hook_event_name"), str):
        raise HookError("no hook_event_name in the hook input")
    return event


def run_hook(handle_event):
    """Pass the event to handle_event; return the exit code of the hook."""
    try:
        handle_event(read_event())
    except Exception as error:  # the last stop: nothing may fail silently
        reason = " ".join(f"{type(error).__name__}: {error}".split())
        print(f"{HOOK_FILE.name}: {reason}", file=sys.stderr)
        return 1
    return 0


def is_stop_repeat(event):
    """True when Claude is already working because a Stop hook blocked. A Stop
    hook that blocks again then can keep the turn from ever ending."""
    is_active = event.get("stop_hook_active")
    if not isinstance(is_active, bool):
        raise HookError("no stop_hook_active in the hook input")
    return is_active


# ---- State kept between two runs in the same session ----


@contextlib.contextmanager
def session_state(event):
    """The dict this hook keeps for the session, saved when the block ends.

    One lock covers all state files, so parallel hook processes take turns:
    keep slow work out of the block. An exception inside it saves nothing.
    Call block() after the block, not in it: if the state cannot be saved,
    the hook then fails open instead of blocking again on every retry.
    """
    STATE_FOLDER.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = STATE_FOLDER / f"{HOOK_FILE.stem}-{event['session_id']}.json"
    # Closing the file releases the lock, also when the process is killed
    with open(STATE_FOLDER / LOCK_NAME, "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not path.exists():
            delete_old_state()
        state = load_state(path)
        yield state
        save_state(path, state)


def load_state(path):
    if not path.exists():
        return {}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        state = None
    if not isinstance(state, dict):
        raise HookError(f"damaged state file, delete it: {path}")
    return state


def save_state(path, state):
    """Write to a temporary file, then rename: a crash leaves no half file."""
    # mkstemp creates the file readable by the user alone
    descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(state, file)
        os.replace(temporary_name, path)
    except BaseException:
        Path(temporary_name).unlink(missing_ok=True)
        raise


def delete_old_state():
    """Delete what sessions idle for STATE_MAX_DAYS days left behind."""
    oldest_kept = time.time() - STATE_MAX_DAYS * SECONDS_PER_DAY
    for path in STATE_FOLDER.iterdir():
        if path.name != LOCK_NAME and path.stat().st_mtime < oldest_kept:
            path.unlink()


# ---- Outputs (one per run: Claude Code reads a single JSON object) ----


def block(event, reason):
    """Stop the action and tell Claude why.

    JSON instead of exit code 2: on Stop, Claude Code takes an exit 2 whose
    stderr says "No such file" for a missing hook script and does not block.
    """
    event_name = event["hook_event_name"]
    if event_name == "PreToolUse":
        decision = {
            "hookSpecificOutput": {
                "hookEventName": event_name,
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    else:
        decision = {"decision": "block", "reason": reason}
    print(json.dumps(decision))


def add_context(event, text):
    """Give Claude extra text without blocking (on Stop, Claude then goes on
    working, so the loop guard is needed there too)."""
    output = {
        "hookSpecificOutput": {
            "hookEventName": event["hook_event_name"],
            "additionalContext": text,
        }
    }
    print(json.dumps(output))
