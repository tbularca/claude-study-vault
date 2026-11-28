"""Compare the project docs in projects/<name>/ with the repo they describe
and print only where the two differ (drift).

The docs are written once and the code keeps moving, so a note can describe
files, line counts and names that the repo no longer has. This script does
the mechanical half of the comparison; the `drift-report` skill runs it and
then judges what a script cannot (whether a described behaviour still holds).
Every line it prints is a candidate to confirm, not a verdict.

What it checks, per project folder:
- file tables (a Markdown table with a "File" and a "Lines" column): the file
  is still tracked in the repo, the line count matches, every backticked name
  in the "Defines" column still occurs in that file, and no tracked file of
  the same folders is missing from the table;
- repo paths in backticks anywhere in the notes (`proto/header.h`): each one
  still matches a tracked file, in full or as the end of its path (only
  paths whose first folder exists in the repo, so system headers are not
  taken for repo files);
- repo activity: a file a note names that changed in a commit made on or
  after the note's `last_edited` date, or that has uncommitted changes.

The repo of a project is taken from the first "Repo: `<repos>/<name>`"
line in its notes. A project with no such line, or whose repo is not on disk
yet, is skipped with one line that is not counted as a problem.

Usage:
  python3 .verificare/project_drift.py              # every folder in projects/
  python3 .verificare/project_drift.py <project>        # one project
  python3 .verificare/project_drift.py --git-root DIR <project>
--git-root: the folder that holds the repos (default <repos>); used to
test the script against a copy of a repo.

Reads: projects/<name>/*.md and the repo (file contents, `git ls-files`,
  `git log`, `git status`). Writes: nothing, in the vault or in the repo.
Prints one line per difference, then a total; exit 1 when it found any.
Needs: Python 3.8+, git.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent
PROJECTS_DIR = VAULT / "projects"
DEFAULT_GIT_ROOT = Path.home() / "Files" / "Git"

# The line of a project note that names the repo, as projects/<project> writes it
REPO_LINE = re.compile(r"^Repo: `<repos>/([A-Za-z0-9_.-]+)`", re.MULTILINE)
LAST_EDITED = re.compile(r"^last_edited: (\d{4}-\d{2}-\d{2})\s*$", re.MULTILINE)
BACKTICKED = re.compile(r"`([^`\n]+)`")
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# `handler<T>` and `run()` are written with their decoration; the file holds
# only the bare name
TEMPLATE_ARGUMENTS = re.compile(r"<[^<>]*>")
CALL_PARENTHESES = re.compile(r"\(.*\)")
CODE_FENCE = "```"

FILE_COLUMN = "File"
LINES_COLUMN = "Lines"
DEFINES_COLUMN = "Defines"

# A backticked token starting like this is a home, absolute or vault path
# (`<repos>/<project>`, `/tmp/<project>`, `.figuri/gen_<project>.py`), not a repo path
NOT_REPO_PATH_STARTS = ("~", "/", ".")
# A token holding one of these is a pattern or an example, not a real path
PLACEHOLDER_CHARACTERS = set("*<>{}$ ")


def git_lines(repo, *arguments):
    """Output lines of a read-only git command in the repo, or None when it fails."""
    result = subprocess.run(
        ["git", "-C", str(repo), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line]


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def prose_lines(text):
    """The lines of a note outside fenced code blocks, with their line numbers.

    Commands and program output in fences name build folders and example
    files that are not claims about the repo.
    """
    inside_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(CODE_FENCE):
            inside_fence = not inside_fence
            continue
        if not inside_fence:
            yield number, line


def table_cells(line):
    """Cells of one Markdown table row, or None when the line is not a row."""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    return [cell.strip() for cell in stripped.strip("|").split("|")]


def file_table_rows(text):
    """Rows of every file table in a note: (line number, {column: cell})."""
    header = None
    for number, line in prose_lines(text):
        cells = table_cells(line)
        if cells is None:
            header = None
            continue
        if header is None:
            # Only a table with both columns is a file table; any other
            # table keeps header empty, so its rows are passed over
            if FILE_COLUMN in cells and LINES_COLUMN in cells:
                header = cells
            continue
        is_separator = all(set(cell) <= set("-: ") for cell in cells)
        if is_separator or len(cells) != len(header):
            continue
        yield number, dict(zip(header, cells))


def bare_name(token):
    """The identifier a backticked name stands for, or None.

    `event_mngr<P, N>` -> event_mngr, `net::address` -> address,
    `send_message()` -> send_message; `127.0.0.1:1234` -> None.
    """
    text = TEMPLATE_ARGUMENTS.sub("", token)
    text = CALL_PARENTHESES.sub("", text)
    last_part = text.split("::")[-1].strip()
    if IDENTIFIER.fullmatch(last_part):
        return last_part
    return None


def check_table_row(repo, tracked, row):
    """Problems of one file-table row, and the repo path it names (or None)."""
    paths = BACKTICKED.findall(row[FILE_COLUMN])
    if not paths:
        return [], None
    path = paths[0]
    if path not in tracked:
        return [f"table file `{path}` is not tracked in the repo"], None

    problems = []
    text = read_text(repo / path)
    documented_lines = row[LINES_COLUMN].replace(",", "")
    actual_lines = text.count("\n")  # the count `wc -l` gives
    if documented_lines.isdigit() and int(documented_lines) != actual_lines:
        problems.append(
            f"`{path}` has {actual_lines} lines, the table says {documented_lines}"
        )

    for token in BACKTICKED.findall(row.get(DEFINES_COLUMN, "")):
        name = bare_name(token)
        if name and not re.search(rf"\b{re.escape(name)}\b", text):
            problems.append(f"`{path}` no longer contains `{name}` (Defines column)")
    return problems, path


def undocumented_files(tracked, table_paths):
    """Tracked files in the folders a file table covers that the table lacks."""
    covered_folders = {str(Path(path).parent) for path in table_paths}
    return sorted(
        path
        for path in tracked
        if str(Path(path).parent) in covered_folders and path not in table_paths
    )


def folder_names(tracked):
    """Every folder name that occurs in the path of a tracked file."""
    names = set()
    for path in tracked:
        names.update(Path(path).parts[:-1])
    return names


def looks_like_repo_path(token, repo_suffixes, repo_folders):
    if token.startswith(NOT_REPO_PATH_STARTS) or "/" not in token:
        return False
    if PLACEHOLDER_CHARACTERS & set(token):
        return False
    # A system header (`sys/socket.h`) has the suffix of a repo file but
    # starts in a folder the repo does not have. The price: a path whose
    # whole first folder was deleted is not reported here (the file table
    # still reports its files).
    if Path(token).parts[0] not in repo_folders:
        return False
    return Path(token).suffix in repo_suffixes


def resolve_repo_path(token, tracked):
    """Tracked files a path in a note points at: the same path, or one ending in it."""
    if token in tracked:
        return [token]
    return [path for path in tracked if path.endswith("/" + token)]


def check_path_mentions(text, tracked, repo_suffixes):
    """Problems for backticked repo paths that match no tracked file, and the
    set of tracked files the note does name."""
    problems = []
    named = set()
    reported = set()
    repo_folders = folder_names(tracked)
    for number, line in prose_lines(text):
        for token in BACKTICKED.findall(line):
            if not looks_like_repo_path(token, repo_suffixes, repo_folders):
                continue
            matches = resolve_repo_path(token, tracked)
            named.update(matches)
            if not matches and token not in reported:
                reported.add(token)
                problems.append(f"line {number}: `{token}` matches no tracked file")
    return problems, named


def changed_since(repo, date):
    """Files touched by commits made on or after the date (inclusive, so a
    commit of the same day as the note's edit is listed rather than missed)."""
    lines = git_lines(
        repo, "log", f"--since={date}T00:00:00", "--name-only", "--format="
    )
    return set(lines or [])


def uncommitted_files(repo):
    """Paths with uncommitted changes, from `git status --porcelain`."""
    paths = set()
    for line in git_lines(repo, "status", "--porcelain") or []:
        # Two status letters and a space come first; a rename lists "old -> new"
        path = line[3:].split(" -> ")[-1]
        paths.add(path.strip('"'))
    return paths


def check_note(note, repo, tracked, repo_suffixes, uncommitted):
    """Every difference between one note and the repo, as message strings."""
    text = read_text(note)
    problems = []
    table_paths = set()
    for number, row in file_table_rows(text):
        row_problems, path = check_table_row(repo, tracked, row)
        problems += [f"line {number}: {problem}" for problem in row_problems]
        if path:
            table_paths.add(path)
    for path in undocumented_files(tracked, table_paths):
        problems.append(f"`{path}` is tracked next to the table's files, not in it")

    mention_problems, named = check_path_mentions(text, tracked, repo_suffixes)
    problems += mention_problems
    named |= table_paths

    edited = LAST_EDITED.search(text)
    if edited:
        date = edited.group(1)
        for path in sorted(named & changed_since(repo, date)):
            problems.append(f"`{path}` changed in a commit on or after {date}")
    for path in sorted(named & uncommitted):
        problems.append(f"`{path}` has uncommitted changes in the repo")
    return problems


def find_repo_name(notes):
    for note in notes:
        match = REPO_LINE.search(read_text(note))
        if match:
            return match.group(1)
    return None


def check_project(name, git_root):
    """Print the differences of one project; return how many there are."""
    folder = PROJECTS_DIR / name
    if not folder.is_dir():
        print(f"projects/{name}: no such folder")
        return 1
    notes = sorted(folder.glob("*.md"))
    repo_name = find_repo_name(notes)
    if repo_name is None:
        print(f"projects/{name}: skipped, no 'Repo: `<repos>/<name>`' line")
        return 0
    repo = git_root / repo_name
    if not repo.is_dir():
        print(f"projects/{name}: skipped, repo {repo} is not on disk")
        return 0
    tracked_lines = git_lines(repo, "ls-files")
    if tracked_lines is None:
        print(f"projects/{name}: {repo} is not a git repo")
        return 1

    tracked = set(tracked_lines)
    repo_suffixes = {Path(path).suffix for path in tracked} - {""}
    uncommitted = uncommitted_files(repo)
    count = 0
    for note in notes:
        for problem in check_note(note, repo, tracked, repo_suffixes, uncommitted):
            print(f"projects/{name}/{note.name}: {problem}")
            count += 1
    return count


def main():
    parser = argparse.ArgumentParser(
        description="Differences between projects/<name>/ docs and their repo."
    )
    parser.add_argument("projects", nargs="*", help="project folders (default: all)")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    arguments = parser.parse_args()

    names = arguments.projects
    if not names:
        names = sorted(path.name for path in PROJECTS_DIR.iterdir() if path.is_dir())
    total = sum(check_project(name, arguments.git_root) for name in names)
    print(f"project_drift: {total} problems")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
