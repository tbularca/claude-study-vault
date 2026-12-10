"""Run the vault's per-note check files and report the failed checks.

Usage (with the vault-verify venv):
    ~/.local/share/vault-verify/bin/python .verificare/run.py            # all
    ~/.local/share/vault-verify/bin/python .verificare/run.py FILE...    # only these

Each check file records its checks in lib.RESULTS through the helpers in
lib.py (eq, true, solset...). This script runs the files one by one, prints
every failed check and a total line, and exits with 1 if anything failed.

If the venv is missing, recreate it:
    python3 -m venv ~/.local/share/vault-verify && ~/.local/share/vault-verify/bin/pip install sympy pyyaml
"""

import glob
import os
import runpy
import sys

VERIFY_DIR = os.path.dirname(os.path.abspath(__file__))

# Check files import lib.py by name, so its folder must be on the import path.
sys.path.insert(0, VERIFY_DIR)
import lib  # noqa: E402  (must come after the path change above)

# Folders (glob patterns, relative to .verificare/) holding per-note check files.
CHECK_FOLDERS = (
    "Y*",
    "matematica_baza",
    "c_cpp",
    "cert",
    "misc",
    "health",
    "development",
    "psychology",
    "security",
    "networking",
    "projects",
)


def all_check_files() -> list[str]:
    """Every check file in CHECK_FOLDERS, sorted by path."""
    files = []
    for folder in CHECK_FOLDERS:
        files += glob.glob(os.path.join(VERIFY_DIR, folder, "*.py"))
    return sorted(files)


def run_check_file(path: str) -> list | None:
    """Run one check file and return its results, or None if it crashed.

    Some check files end with their own sys.exit(); SystemExit is caught
    too, otherwise it would stop this whole run at that file. A non-zero
    exit code is that file's own way of reporting a failure.
    """
    lib.RESULTS.clear()
    try:
        runpy.run_path(path, run_name="__main__")
    except SystemExit as exit_signal:
        if exit_signal.code:
            print(
                f"EROARE {os.path.relpath(path, VERIFY_DIR)}: exit {exit_signal.code}"
            )
            return None
    except Exception as error:
        print(f"EROARE {os.path.relpath(path, VERIFY_DIR)}: {error!r}")
        return None
    return list(lib.RESULTS)


def main(paths: list[str]) -> int:
    """Run every file, print the failures and a total. Returns the exit code."""
    total_checks = 0
    total_failures = 0

    for path in paths:
        results = run_check_file(path)
        if results is None:
            total_failures += 1  # a crashed file counts as one failure
            continue

        failures = [result for result in results if not result[0]]
        total_checks += len(results)
        total_failures += len(failures)

        if failures:
            passed = len(results) - len(failures)
            print(f"FAIL {os.path.relpath(path, VERIFY_DIR)}: {passed}/{len(results)}")
        for _, label, computed, in_note in failures:
            print(f"     ✗ {label}: calculat {computed}, in notita {in_note}")

    print(
        f"{len(paths)} fisiere, {total_checks - total_failures}/{total_checks} ok, "
        f"{total_failures} esecuri"
    )
    return 1 if total_failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or all_check_files()))
