#!/usr/bin/env python3
"""PreToolUse hook: outside bypass mode, block heredocs and inline Python.

Enforces the "Outside bypass mode" line of rules/shell-and-permissions.md:
there such commands stop at a permission prompt where simple ones do not.
In bypass mode nothing prompts, so every command passes.

Hook: PreToolUse (Bash)
Blocks: a heredoc or inline Python, outside bypass mode
On failure: allow, it enforces a style rule and must not stop work
Timeout: 5 s
Self-test: .verificare/shell_rule_hook_selftest.py (in the vault)
Needed because: the written rule alone kept being skipped

Only these two forms are blocked. Shell variables are not: a hook that
blocked them broke skills, so that part stays a written rule.

Usage (Claude Code runs it, set in ~/.claude/settings.json, matcher Bash):
    echo '{"permission_mode": "default", "tool_input": {"command": "ls"}}' \\
        | python3 ~/.claude/shell_rule_hook.py
Reads: the hook event as JSON on stdin. Writes nothing. Exit 0 lets the
command run; exit 2 blocks it, and Claude Code shows stderr to Claude.
Input it cannot read exits 1 with one line on stderr: the command still
runs, and Claude Code shows the line as a notice.
The settings run it only when the file exists: python3 exits 2 on a missing
script, which would block every command, in bypass mode too.
Needs: Python 3.8+, standard library only.
"""

import json
import re
import sys

BYPASS_MODE = "bypassPermissions"

# A single-quoted text is data (grep '<<EOF' notes.md), except right after
# << where the quotes belong to the heredoc's own marker (<<'EOF')
QUOTED_TEXT = re.compile(r"(?<!<)(?<!<-)(?<!< )'[^']*'")
# <<EOF, <<-EOF, << "EOF", <<\EOF, but not the here-string <<<
HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*[\\'\"]?[A-Za-z_]")
# python -c "...", python3 - (a program on stdin), also after options (-I -c)
INLINE_PYTHON = re.compile(
    r"\bpython[\d.]*(?:\s+-[A-Za-bd-z]\w*)*\s+(?:-c\b|-(?=\s|$))"
)

MESSAGE = (
    "Blocked by ~/.claude/shell_rule_hook.py: {form} outside bypass mode"
    " (~/.claude/rules/shell-and-permissions.md). Instead: create the file or"
    " script with the Write tool and run it by its path; for a commit message,"
    " write it to a scratchpad file and use `git commit -F <file>`."
)
UNREADABLE = (
    "shell_rule_hook.py: no command in the hook input, so it was not checked"
    " and runs"
)


def blocked_form(command):
    """The name of the banned form the command uses, or None."""
    code = QUOTED_TEXT.sub("''", command)
    if HEREDOC.search(code):
        return "a heredoc"
    if INLINE_PYTHON.search(code):
        return "inline Python"
    return None


def main():
    try:
        event = json.load(sys.stdin)
        mode = event.get("permission_mode")
        command = event["tool_input"]["command"]
    except (ValueError, KeyError, TypeError, AttributeError):
        print(UNREADABLE, file=sys.stderr)
        return 1
    # No mode in the event: unknown, so nothing is blocked
    if not mode or mode == BYPASS_MODE or not isinstance(command, str):
        return 0
    form = blocked_form(command)
    if form:
        print(MESSAGE.format(form=form), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
