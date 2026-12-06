"""Check only the notes changed since the last session close (or the notes given).

1. note_check.py on the notes (links, diacritics, tags, captions);
2. run.py on the check files of the changed notes (a check file named like the
   note, or one whose `#` comment lines name it, e.g. `# notite: <name>`);
3. cpp_blocks.py on the changed notes that hold C/C++ programs (```cpp or ```c
   with a main);
4. lists the changed notes with math or code that have no check file (except
   those in fara_calcule.txt).

Usage: python3 .verificare/verifica_schimbate.py [NOTE.md ...]
       (arguments starting with -- are ignored; inchidere.sh passes its own)
Reads: the notes, .verificare/*/*.py, .verificare/fara_calcule.txt.
Writes nothing itself. Prints what the three tools print, then one line per
note without a check file. Exit code: the OR of the tools' exit codes.
Needs: Python 3, git (through schimbate.py) and the vault-verify venv
(~/.local/share/vault-verify) for run.py and cpp_blocks.py.
"""

import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schimbate import VAULT, changed

# The venv with the packages the check files need (sympy and others).
PY = os.path.expanduser("~/.local/share/vault-verify/bin/python")

# Checks the code of every note at once; not tied to any single note.
SHARED_CHECK = "cod_notite.py"

# A whole-line `#` comment in a check file.
COMMENT_LINE = re.compile(r"^[ \t]*#.*$", re.M)

# A C/C++ code block that contains a main( : a whole program to compile.
CPP_PROGRAM = re.compile(r"```(cpp|c)\n(?:(?!```).)*main\(", re.S)

# Wikilinks are removed before looking for math: "Volume 1 - 2nd Edition" in
# the links to the PDFs is not a calculation.
WIKILINK = re.compile(r"\[\[[^\]]*\]\]")

# Inline $math$, or an operator with spaces around it between two digits; the
# spaces avoid false hits like g0/0 or 10.0.0.0/8.
MATH = re.compile(r"\$[^$\n]+\$|\d\s+[=+\-*/^×]\s+\d")

# Folders whose notes never need a check file here.
NO_CHECK_FOLDERS = ("c_cpp/", "setup/logs/")


def notes_to_check():
    """The notes given as arguments, else the changed notes; only those that exist."""
    given = [
        os.path.relpath(os.path.abspath(arg), VAULT)
        for arg in sys.argv[1:]
        if not arg.startswith("--")
    ]
    notes = given or changed()
    return [n for n in notes if os.path.exists(os.path.join(VAULT, n))]


def read_skip_list():
    """Notes listed in fara_calcule.txt (no calculations, no check file needed)."""
    with open(os.path.join(HERE, "fara_calcule.txt"), encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip() and not line.startswith("#")}


def comment_lines(source):
    """The `#` comment lines of a check file, joined: where it names the notes it covers.

    Only comments count (`# notite: ...`, `# exercitii: ...`, `# <note>.md`): the
    code and docstrings hold common words that are also note names (a test that
    writes README.md, a `ping` command), which made unrelated checks run.
    """
    return "\n".join(COMMENT_LINE.findall(source))


def check_files_for(note, checks, mentions):
    """The check files that cover `note`: same base name, or naming it in a comment."""
    name = os.path.basename(note)[:-3]
    # <topic>_ex is covered by <topic>.py
    base = name[:-3] if name.endswith("_ex") else name
    return [
        c
        for c in checks
        if os.path.basename(c)[:-3] == base
        or re.search(rf"\b{re.escape(name)}\b", mentions[c])
    ]


def lacks_check(note, own_checks, text, has_cpp, skip):
    """True if the note has math, no check file, no C/C++ program and no exemption."""
    has_math = MATH.search(WIKILINK.sub("", text))
    return bool(
        not own_checks
        and not has_cpp
        and has_math
        and not note.startswith(NO_CHECK_FOLDERS)
        and note not in skip
    )


def main():
    """Run the three tools on the notes and list the ones without a check file."""
    notes = notes_to_check()
    if not notes:
        print("nicio notita schimbata")
        sys.exit(0)

    note_check = os.path.join(HERE, "note_check.py")
    note_paths = [os.path.join(VAULT, n) for n in notes]
    exit_code = subprocess.run([sys.executable, note_check, *note_paths]).returncode

    skip = read_skip_list()
    checks = [
        c
        for c in glob.glob(os.path.join(HERE, "*", "*.py"))
        if not c.endswith(SHARED_CHECK)
    ]
    mentions = {}
    for c in checks:
        with open(c, encoding="utf-8") as f:
            mentions[c] = comment_lines(f.read())

    to_run, cpp_notes, missing = set(), [], []
    for note in notes:
        name = os.path.basename(note)[:-3]
        if re.match(r"\d{3}_", name):
            continue  # MOCs have no checks
        own_checks = check_files_for(note, checks, mentions)
        to_run.update(own_checks)
        with open(os.path.join(VAULT, note), encoding="utf-8") as f:
            text = f.read()
        has_cpp = CPP_PROGRAM.search(text)
        if has_cpp:
            cpp_notes.append(os.path.join(VAULT, note))
        if lacks_check(note, own_checks, text, has_cpp, skip):
            missing.append(note)

    if to_run:
        run_py = os.path.join(HERE, "run.py")
        exit_code |= subprocess.run([PY, run_py, *sorted(to_run)]).returncode
    if cpp_notes:
        cpp_blocks = os.path.join(HERE, "cpp_blocks.py")
        exit_code |= subprocess.run([PY, cpp_blocks, *cpp_notes]).returncode
    for note in missing:
        print(f"fara fisier de verificare (are calcule?): {note}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
