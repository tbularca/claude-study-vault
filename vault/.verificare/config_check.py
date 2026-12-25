"""Gate at session close: fail when the Claude config has a mechanical problem.

Runs every GATE check of config_lib.py, so config drift is caught at every
session close instead of by a manual audit every few weeks (the owner,
2026-11-11). The checks today: script and data file names that exist
nowhere, scripts no config file names, the size budget of the always-loaded
text and the size cap of each folder rule, rule `paths:` patterns that match
nothing, settings files (invalid JSON, allow rules with `*` before the end,
hook commands and folders that do not exist), the memory link, and the
frontmatter of skills, agents, rules and memories, the setup glossary and
the glossary map (glossary_check.py), scripts that must ask the owner but have
no `ask` rule, superseded decisions cited alone, spec sheet statuses, hook scripts whose
header, timeout, guard or self-test does not fit their entry in the settings
files (hook_headers). A new GATE check in config_lib.py runs here with no
change to this file.

This script is also the only way to change the budget of the always-loaded
text. The budget is the last line of .claude/budget.tsv;
--set-budget appends a line with today's date, the new size and the reason,
so every change says who decided and why. It refuses a size below the text
already in use. Run it only on the owner's word: an `ask` rule in
.claude/settings.json makes Claude Code ask the owner each time.

Usage:
  ~/.local/share/vault-verify/bin/python .verificare/config_check.py
  ~/.local/share/vault-verify/bin/python .verificare/config_check.py \
      --set-budget 50000 --reason "the owner: room for the new review rules"
Reads: the config files, ~/.claude/CLAUDE.md, ~/.claude/rules/, the settings
files, the script folders. Writes nothing, except .claude/budget.tsv with
--set-budget. Prints only problems, then a total; exit 1 on any problem.
With --set-budget: prints the new state, exit 1 when the change is refused.
Needs: Python 3.8+, PyYAML (the vault-verify venv).
"""

import argparse
import datetime
import sys

import config_lib


def run_gate(context):
    """Print the problems of every GATE check; return the exit code."""
    problems = []
    for registered in config_lib.CHECKS:
        if registered.level == config_lib.GATE:
            problems += config_lib.run_check(registered, context).problems
    for line in problems:
        print(line)
    # "probleme": inchidere.sh filters the line " 0 probleme" out of its output
    print(f"config_check: {len(problems)} probleme")
    return 1 if problems else 0


def change_budget(context, size, reason):
    """Record a new budget of the always-loaded text; return the exit code."""
    today = datetime.date.today().isoformat()
    error = config_lib.set_budget(context, size, reason, today)
    if error:
        print(f"budget not changed: {error}")
        return 1
    in_use = config_lib.always_loaded_total(context)
    print(f"budget set to {size:,} B: {in_use:,} B in use, {size - in_use:,} B free")
    return 0


def main():
    parser = argparse.ArgumentParser(description="The config gate.")
    parser.add_argument(
        "--set-budget",
        type=int,
        metavar="BYTES",
        help="new budget of the always-loaded text (needs --reason)",
    )
    parser.add_argument("--reason", default="", help="why the budget changes")
    arguments = parser.parse_args()

    context = config_lib.Context.real()
    if arguments.set_budget is not None:
        return change_budget(context, arguments.set_budget, arguments.reason)
    return run_gate(context)


if __name__ == "__main__":
    sys.exit(main())
