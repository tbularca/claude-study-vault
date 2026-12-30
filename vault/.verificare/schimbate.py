"""List the .md notes changed since the last session close.

Default (the vault is a git repo): notes modified or added since the last
commit (close-session commits at every close), untracked new files included,
deleted files left out. This also catches edits made from the shell.
Fallback (no git, or with --log / --since EPOCH): notes whose mtime is newer
than the newest session log, or newer than EPOCH.

Usage: python3 .verificare/schimbate.py [--log | --since EPOCH]
Reads: git state of the vault, or file mtimes. Writes nothing.
Prints paths relative to the vault, one per line. Skips hidden folders, setup/logs/
and daily_notes/ (except the daily_notes/NNN_*.md MOC) and the root CLAUDE.md.
Needs: Python 3 and git.

Also a library: revizie.py, verifica_schimbate.py and note_check.py import
VAULT, keep, git_changed and changed from here, so keep those names.
"""

import glob
import os
import re
import subprocess
import sys

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Folders that hold session logs and the owner's own daily notes, not study notes
# (vault-relative, with the trailing slash). The logs live in setup/ since
# 2026-11-25, so the match is by path prefix, not by top-level folder.
LOGS_FOLDER = "setup/logs/"
SKIP_PREFIXES = (LOGS_FOLDER, "daily_notes/")

# The daily_notes MOC is a vault note even though its folder is skipped.
DAILY_MOC = re.compile(r"daily_notes/\d{3}_[^/]*\.md")


def keep(p):
    """True if the vault-relative path `p` is a study note that still exists."""
    parts = p.split("/")
    is_markdown = p.endswith(".md") and p != "CLAUDE.md"
    in_allowed_folder = not p.startswith(SKIP_PREFIXES) or DAILY_MOC.fullmatch(p)
    in_hidden_folder = any(part.startswith(".") for part in parts)
    return (
        is_markdown
        and in_allowed_folder
        and not in_hidden_folder
        and os.path.exists(os.path.join(VAULT, p))
    )


def git_changed():
    """Notes changed against HEAD plus untracked notes, or None without git."""

    def run_git(*args):
        """Run one git command with -z in the vault; return the paths it lists.
        Without -z git quotes a non-ASCII path, and the note is lost."""
        output = subprocess.run(
            ["git", "-C", VAULT, *args], capture_output=True, check=True
        ).stdout
        return [os.fsdecode(path) for path in output.split(b"\0") if path]

    try:
        # --diff-filter=d drops deleted files: there is nothing left to check.
        tracked = run_git("diff", "-z", "--name-only", "--diff-filter=d", "HEAD")
        untracked = run_git("ls-files", "-z", "--others", "--exclude-standard")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return sorted({p for p in tracked + untracked if keep(p)})


def since():
    """The cut-off time: --since EPOCH, else the mtime of the newest log (0 if none)."""
    if "--since" in sys.argv:
        return float(sys.argv[sys.argv.index("--since") + 1])
    logs = glob.glob(os.path.join(VAULT, LOGS_FOLDER, "log_*.md"))
    return max(map(os.path.getmtime, logs)) if logs else 0


def mtime_changed(t):
    """Notes whose mtime is newer than the epoch time `t`, sorted."""
    found = []
    for root, dirs, files in os.walk(VAULT):
        # Prune in place so os.walk does not descend into hidden folders or the logs.
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".")
            and os.path.relpath(os.path.join(root, d), VAULT) + "/" != LOGS_FOLDER
        ]
        for name in files:
            path = os.path.join(root, name)
            if name.endswith(".md") and os.path.getmtime(path) > t:
                found.append(os.path.relpath(path, VAULT))
    return sorted(p for p in found if keep(p))


def changed(t=None):
    """Changed notes: from git by default, from mtimes with --log, --since or `t`."""
    use_git = t is None and "--log" not in sys.argv and "--since" not in sys.argv
    if use_git:
        from_git = git_changed()
        if from_git is not None:
            return from_git
    return mtime_changed(since() if t is None else t)


if __name__ == "__main__":
    print("\n".join(changed()))
