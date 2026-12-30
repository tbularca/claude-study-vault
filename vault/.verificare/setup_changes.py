"""List the changes to Claude's setup since the last commit, or check
that the change log documents every one of them.

"Setup" here means the files that steer how Claude works, in both git repos:
  - the vault: CLAUDE.md, .claude/rules|skills|agents|knowledge/,
    .claude/settings.json, .claude/budget.tsv, the top-level .py/.sh scripts
    of .verificare/, .export/ and .backup/, the two data files of the setup
    export (.export/setup_export.yaml and its guide), and the setup maps'
    generators .figuri/gen_setup_*.py;
  - ~/.claude: every changed file (its .gitignore is a whitelist of config).
Not counted: memory, tickets and the audit coverage record
(.claude/audit_coverage.yaml) (state, not behaviour), notes, per-note check
files in .verificare subfolders and the course figure generators.

Usage:
  python3 .verificare/setup_changes.py          # list the changed files
  python3 .verificare/setup_changes.py --check  # each must be named in the log
--check passes when every changed file appears, as written in the list, in
the text added to setup/changelog/*.md since the last commit (a new log file
counts whole). A set of pictures or parts counts as its folder (SET_FOLDER). Run by inchidere.sh at session close and by pending-log.

Reads: `git status` of the vault and of ~/.claude, `git diff` of the change
  log files. Writes: nothing.
Exit: 0, or 1 when --check finds an undocumented change.
Needs: Python 3.8+, git.
"""

import os
import re
import subprocess
import sys

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME_CLAUDE = os.path.expanduser("~/.claude")
CHANGELOG_DIR = "setup/changelog/"

# Vault paths that count as setup: exact files and folder prefixes
# budget.tsv: a change of the always-loaded budget is a decision to document.
# The setup_export files decide what leaves the vault and how it is cleaned.
VAULT_FILES = {
    "CLAUDE.md",
    ".claude/settings.json",
    ".claude/budget.tsv",
    ".export/setup_export.yaml",
    ".export/setup_export_guide.md",
    ".export/setup_export_credits.md",
    ".export/setup_export_license.txt",
}
VAULT_PREFIXES = (
    ".claude/rules/",
    ".claude/skills/",
    ".claude/agents/",
    ".claude/knowledge/",
    ".figuri/gen_setup_",
)
# Sets of many files that belong together: the list and the log name the folder
SET_FOLDER = re.compile(r"\.claude/knowledge/(?:ui/parts/[^/]+|img)/")
# Only the scripts directly in these folders (not per-note check files below)
SCRIPT_FOLDERS = (".verificare", ".export", ".backup")
SCRIPT_SUFFIXES = (".py", ".sh")


def git(repo, *args):
    """Run a git command in repo and return its standard output."""
    result = subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True, check=True
    )
    return result.stdout


def changed_paths(repo):
    """Paths that differ from the last commit: modified, new, deleted, renamed.

    A rename ("old -> new") yields both paths, since both ends changed.
    """
    paths = []
    for line in git(repo, "status", "--porcelain", "-uall").splitlines():
        entry = line[3:]  # skip the two status letters and the space
        for path in entry.split(" -> "):
            paths.append(path.strip('"'))
    return paths


def is_vault_setup_file(path):
    """True for a vault path that steers how Claude works (see the header)."""
    if path in VAULT_FILES or path.startswith(VAULT_PREFIXES):
        return True
    folder, _, name = path.partition("/")
    in_script_folder = folder in SCRIPT_FOLDERS and "/" not in name
    return in_script_folder and name.endswith(SCRIPT_SUFFIXES)


def setup_changes():
    """Changed setup files as shown in the log: vault-relative or ~/.claude/..."""
    vault_files = []
    for path in filter(is_vault_setup_file, changed_paths(VAULT)):
        in_set = SET_FOLDER.match(path)
        vault_files.append(in_set.group(0) if in_set else path)
    home_files = ["~/.claude/" + path for path in changed_paths(HOME_CLAUDE)]
    return sorted(set(vault_files)) + sorted(set(home_files))


def added_changelog_text():
    """Text added to the change log since the last commit."""
    added = []
    for path in changed_paths(VAULT):
        if not (path.startswith(CHANGELOG_DIR) and path.endswith(".md")):
            continue
        full_path = os.path.join(VAULT, path)
        if not os.path.exists(full_path):
            continue  # a deleted log file adds nothing
        tracked = git(VAULT, "ls-files", path).strip()
        if not tracked:
            with open(full_path, encoding="utf-8") as log_file:
                added.append(log_file.read())
            continue
        diff = git(VAULT, "diff", "HEAD", "--", path)
        for line in diff.splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                added.append(line[1:])
    return "\n".join(added)


def main():
    changes = setup_changes()
    if "--check" not in sys.argv[1:]:
        for path in changes:
            print(path)
        print(f"{len(changes)} changed setup files")
        return 0

    logged_text = added_changelog_text()
    undocumented = [path for path in changes if path not in logged_text]
    for path in undocumented:
        print(f"not in {CHANGELOG_DIR}: {path}")
    print(f"setup_changes: {len(undocumented)} problems")
    return 1 if undocumented else 0


if __name__ == "__main__":
    sys.exit(main())
