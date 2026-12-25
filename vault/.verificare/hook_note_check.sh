#!/bin/bash
# PostToolUse hook (Edit|Write, set in .claude/settings.json): runs
# note_check.py on the note that was just edited.
#
# Hook: PostToolUse (Edit|Write)
# Blocks: nothing; the edit is already made, exit 2 only shows stderr to Claude
# On failure: block, exit 2 tells Claude that the note went unchecked
# Timeout: 30 s
# Self-test: .verificare/hooks_selftest.py
# Needed because: added 2026-10-10 (session log); where no hook runs, the
#   check is skipped: 657 of 955 shell commands that wrote a .md file had
#   none in the same command (transcripts, 2026-12-25)
#
# Clean note -> exit 0, prints nothing. Problems -> written to stderr, exit 2:
# exit code 2 makes Claude Code show stderr to Claude right away.
# For a MOC (NNN_*.md) it first redraws that MOC's map (and the numbers in the
# main MOC's map), not every map.
#
# Usage (Claude Code runs it, passing the hook event JSON on stdin):
#   echo '{"tool_input":{"file_path":"/abs/path/note.md"}}' | .verificare/hook_note_check.sh
# Skips: non-.md files, files outside the vault, hidden folders, setup/logs/,
#   daily_notes/ (but not its MOC), CLAUDE.md.
# Reads: the edited note (via note_check.py). Writes: the MOC map SVG for a MOC.
# Needs: jq, python3, the vault-verify venv (~/.local/share/vault-verify).

# Say in one line why nothing was checked, then exit as the header states.
fail() {
    printf 'hook_note_check.sh: %s\n' "$1" >&2
    exit 2
}

vault_dir="$(cd "$(dirname "$0")/.." && pwd)"

if ! command -v jq > /dev/null; then
    fail "jq is not installed, so the edited file was not checked"
fi
# With -e, jq also fails when the path is missing, empty or not a string.
if ! edited_file=$(jq -er '.tool_input.file_path | strings | select(. != "")' 2> /dev/null); then
    fail "no file path in the hook input, so the edited file was not checked"
fi

# Only Markdown files inside the vault.
case "$edited_file" in
    "$vault_dir"/*.md) ;;
    *)
        exit 0
        ;;
esac

rel_path="${edited_file#"$vault_dir"/}"

# The daily_notes MOC is checked; everything else in the skip list is not.
# The first pattern must stay first: case takes the first match.
case "$rel_path" in
    daily_notes/[0-9][0-9][0-9]_*.md) ;;
    .* | */.* | setup/logs/* | daily_notes/* | CLAUDE.md)
        exit 0
        ;;
esac

# Edited MOC -> redraw only its map. Keep gen_moc_map's stderr (its errors)
# and throw away its stdout (the "ok" lines).
case "$rel_path" in
    [0-9][0-9][0-9]_*.md | */[0-9][0-9][0-9]_*.md)
        if ! map_errors=$(cd "$vault_dir" && python3 .figuri/gen_moc_map.py "$rel_path" 2>&1 > /dev/null); then
            printf 'gen_moc_map %s:\n%s\n' "$rel_path" "$map_errors" >&2
            map_failed=1
        fi
        ;;
esac

check_output=$(cd "$vault_dir" && ~/.local/share/vault-verify/bin/python .verificare/note_check.py "$rel_path" 2>&1)
check_status=$?

# note_check.py ends with ", 0 probleme" when the note is clean.
if printf '%s\n' "$check_output" | grep -q ', 0 probleme$'; then
    [ -n "$map_failed" ] && exit 2
    exit 0
fi

# Every finished run ends with a total; without one, note_check.py crashed or
# never started, and its last line says why.
if ! printf '%s\n' "$check_output" | grep -Eq ', [0-9]+ probleme$'; then
    fail "note_check.py failed on $rel_path (exit $check_status): ${check_output##*$'\n'}"
fi

printf 'note_check %s:\n%s\n' "$rel_path" "$check_output" >&2
exit 2
