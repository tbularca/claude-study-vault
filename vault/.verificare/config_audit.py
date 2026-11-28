"""Measure the Claude config and list candidates for the config-reviewer agent.

The config-reviewer agent (.claude/agents/config-reviewer.md) audits every
file that steers Claude in this vault. This script does the mechanical part
of that audit, so the agent spends its reading on judgement. It prints one
numbered section per check registered in config_lib.py, in this order: the
load cost (a measurement), the REPORT checks (candidates for the agent to
confirm or dismiss, not verdicts), then the GATE checks (the same ones
config_check.py runs at session close; a line there is a real problem). A
new check in config_lib.py gets its section here with no change to this
file. What each check looks for is in its docstring in config_lib.py.

Usage:
    ~/.local/share/vault-verify/bin/python .verificare/config_audit.py
    ~/.local/share/vault-verify/bin/python .verificare/config_audit.py --sizes
        (also prints every file with its size and load group)

Reads: the config files, ~/.claude/CLAUDE.md, ~/.claude/rules/,
~/.claude/skills/ (except the claude.ai `synced` folder), the settings files
and the vault tree, to resolve paths. Never touches /mnt (the NFS share is a
hard mount).
Writes nothing; runs `tickets.py show`, which only reads the queue.
Prints the sections and the totals; always exits 0, because it is an aid
for the agent, not a gate (config_check.py is the gate at session close).
Needs: Python 3.8+, PyYAML (the vault-verify venv).
"""

import argparse

import config_lib


def main():
    parser = argparse.ArgumentParser(
        description="Candidates for the config-reviewer agent."
    )
    parser.add_argument(
        "--sizes", action="store_true", help="print every file with its size"
    )
    args = parser.parse_args()

    context = config_lib.Context.real(show_sizes=args.sizes)
    candidates = 0
    gate_problems = 0
    for number, registered in enumerate(config_lib.CHECKS, start=1):
        report = config_lib.run_check(registered, context)
        print(f"## {number}. {registered.title}")
        for line in report.lines:
            print(line)
        print()
        if registered.level == config_lib.GATE:
            gate_problems += report.count
        else:
            candidates += report.count

    file_count = len(config_lib.collect_config_files(context))
    print(
        f"config_audit: {file_count} files, {candidates} candidates,"
        f" {gate_problems} gate problems"
    )


if __name__ == "__main__":
    main()
