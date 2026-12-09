"""Measure the Claude config, list candidates for the config-reviewer agent,
and plan a config audit: its scope, its parts and the coverage record.

The config-reviewer agent (.claude/agents/config-reviewer.md) audits every
file that steers Claude in this vault. This script does the mechanical part
of that audit, so the agent spends its reading on judgement. With no option
it prints one numbered section per check registered in config_lib.py, in
this order: the load cost (a measurement), the REPORT checks (candidates for
the agent to confirm or dismiss, not verdicts), then the GATE checks (the
same ones config_check.py runs at session close; a line there is a real
problem). A new check in config_lib.py gets its section here with no change
to this file. What each check looks for is in its docstring in config_lib.py.

The audit scope has its one home here (config_lib.audit_scope), in this
order. Always loaded, read by every part and not packed: both CLAUDE.md
files, ~/.claude/rules/*.md, the vault rules without `paths:`, MEMORY.md,
and the description of every skill and agent (read as part of its file).
Packed into parts: the path-scoped .claude/rules/*.md, every file of
.claude/skills/*/ and ~/.claude/skills/*/ except ~/.claude/skills/synced/,
.claude/agents/*.md, .claude/knowledge/**, .claude/memory/*.md,
settings*.json in .claude/ and ~/.claude/, .verificare/tickets.py and
.claude/tickets.yaml, setup/glossaries/setup.md and glossary_map.md, and
setup/decisions/*.md.

Usage:
    ~/.local/share/vault-verify/bin/python .verificare/config_audit.py
    ~/.local/share/vault-verify/bin/python .verificare/config_audit.py --sizes
        (also prints every file with its size and load group)
    ~/.local/share/vault-verify/bin/python .verificare/config_audit.py --plan full
        (the always-loaded baseline, the size to pack, the proposed agent
        count, then `## Part K: ~T tokens, F files` and one path per line)
    ... --plan partial [--agents N]
        (only files changed since their last full read, or never read;
        prints `nothing to audit` when there are none; ends with
        `## Named in unchanged files`: path:line of every line of an
        unchanged in-scope file that names a changed file)
        --agents N repacks into exactly N parts of whole files, in scope
        order, as even as the file boundaries allow.
    ... --record PATH...
        (records each file as read in full today; refuses the whole call
        when one path is outside the scope)
    ... --changed-count
        (`N setup files changed since their last full read`; the Audit row
        of the close-session report)

Packing: whole files in scope order, each part filled up to
READING_BUDGET_TOKENS of config_lib (tokens = bytes/4, an estimate); a file
over the budget gets a part of its own. Proposed agents = packed tokens /
budget, rounded up.

Reads: the config files, ~/.claude/CLAUDE.md, ~/.claude/rules/,
~/.claude/skills/ (except the claude.ai `synced` folder), the settings files,
the vault tree to resolve paths, and .claude/audit_coverage.yaml. Never
touches /mnt (the NFS share is a hard mount).
Writes: nothing, except --record, which rewrites .claude/audit_coverage.yaml
(path -> content hash from `git hash-object` and date of its last full
read; no other script writes it). Runs `tickets.py show`, which only reads.
Exit: 0 for the checks and the plan, because they are an aid for the agent,
not a gate (config_check.py is the gate at session close); 1 when --record
refuses a path, --agents N cannot be filled, or the record is broken.
Needs: Python 3.8+, PyYAML (the vault-verify venv), git.
"""

import argparse
import sys

import config_lib


def print_checks(show_sizes):
    """One section per registered check, then the totals."""
    context = config_lib.Context.real(show_sizes=show_sizes)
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


def run_coverage_mode(args):
    """--plan, --record or --changed-count; returns the exit code."""
    context = config_lib.Context.real()
    try:
        if args.plan:
            lines = config_lib.plan_lines(context, args.plan, args.agents)
        elif args.record:
            lines = config_lib.record_coverage(context, args.record)
            for line in lines:
                print(line)
            print(f"config_audit: {len(lines)} problems")
            return 1 if lines else 0
        else:
            count = config_lib.changed_count(context)
            lines = [f"{count} setup files changed since their last full read"]
    except ValueError as error:
        print(error)
        return 1
    for line in lines:
        print(line)
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Candidates for the config-reviewer agent, and the audit plan."
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--sizes", action="store_true", help="print every file with its size"
    )
    modes.add_argument(
        "--plan", choices=["full", "partial"], help="print the audit plan"
    )
    modes.add_argument(
        "--record", nargs="+", metavar="PATH", help="record files as read in full"
    )
    modes.add_argument(
        "--changed-count",
        action="store_true",
        help="count files changed since their last full read",
    )
    parser.add_argument(
        "--agents", type=int, metavar="N", help="with --plan: exactly N parts"
    )
    args = parser.parse_args()
    if args.agents is not None and not args.plan:
        parser.error("--agents needs --plan")

    if args.plan or args.record or args.changed_count:
        return run_coverage_mode(args)
    print_checks(args.sizes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
