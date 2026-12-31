#!/bin/bash
# Automatic steps of the session close: runs every vault check in order and
# prints only the problems plus a short summary per step.
#
# Usage: bash .verificare/inchidere.sh [--log]
#   Run it BEFORE the commit: "changed notes" = the difference from the last
#   commit (the previous close). --log = the old reference point: notes with
#   an mtime newer than the latest log (after a commit made mid-session).
# Reads: the whole vault (notes, MOCs, CLAUDE.md, config, git state, setup/logs/).
# Writes: glossary_check.py --map regenerates the list of setup/glossaries/glossary_map.md;
#   materii.py regenerates "## Materii" in 001_materii.md; revizie.py
#   bumps revision/last_edited on changed notes and MOCs; the MOC, subject
#   and setup map scripts redraw changed maps; setup_readme.py rewrites
#   setup/README.md; cuvinte_eseu.py updates essays' "words" property;
#   derivations.py --write rewrites the computed derivation keys that disagree;
#   tickets.py prune moves old closed tickets from .claude/tickets.yaml to
#   one line each in setup/tickets/archive/YYYY-MM.md.
# Needs: python3, the vault-verify venv (~/.local/share/vault-verify), git.

cd "$(dirname "$0")/.." || exit 1

# The venv with sympy + pyyaml, needed by the per-note check files.
VERIFY_PYTHON=~/.local/share/vault-verify/bin/python

echo "## 1. Vault map"
python3 .verificare/vault_map.py

echo "## 1. Config"
# The glossary map's list comes from the disk: refresh it before the gate
# compares them.
python3 .verificare/glossary_check.py --map | grep -v ": unchanged$"
# The venv Python: config_lib.py reads frontmatter with PyYAML.
$VERIFY_PYTHON .verificare/config_check.py | grep -v " 0 probleme$"
# Proof that the config checks still catch their planted defects.
$VERIFY_PYTHON .verificare/config_selftest.py | grep -v " 0 problems$"
# Every change to the setup since the last commit must be named in setup/changelog/.
python3 .verificare/setup_changes.py --check | grep -v " 0 problems$"
# The setup bundle for other vaults must stay buildable: every skill, agent
# and rule classified, no personal word left, no cleaning rule gone dead.
$VERIFY_PYTHON .export/setup_export.py --check | grep -v ": 0 problems, "
# The build checks of the export must still catch their planted defects.
$VERIFY_PYTHON .verificare/setup_export_selftest.py | grep -v " 0 problems$"
# The code our Obsidian plugins share must stay identical in every copy.
python3 .verificare/plugin_shared_check.py | grep -v "^0 problem(s) in "
# The anonymity check before every push must still catch its planted leaks.
$VERIFY_PYTHON .verificare/push_check_selftest.py | grep -v " 0 problems$"
# The plugins' tags and releases must still go out only when they should.
$VERIFY_PYTHON .verificare/plugin_release_selftest.py | grep -v " 0 problems$"
# Their READMEs show every picture and have no dead link, and the checks of
# READMEs, pictures and GIFs still catch their planted defects.
python3 .export/plugin_readme.py | grep -v ": 0 problems in "
$VERIFY_PYTHON .verificare/plugin_readme_selftest.py | grep -v " 0 problems$"
# The ticket queue rules (subtickets, auto-close, prune by group) must hold.
$VERIFY_PYTHON .verificare/tickets_selftest.py | grep -v " 0 problems$"
# The findings files of config audits must be read and applied exactly.
$VERIFY_PYTHON .verificare/audit_findings_selftest.py | grep -v " 0 problems$"
# The hook of the shell rule (~/.claude) must block and let through as designed.
$VERIFY_PYTHON .verificare/shell_rule_hook_selftest.py | grep -v " 0 problems$"
# The vault's own hooks must react, stay silent and fail as their headers say.
$VERIFY_PYTHON .verificare/hooks_selftest.py | grep -v " 0 problems$"
# The transcript report must count planted breaks and runs correctly.
$VERIFY_PYTHON .verificare/transcript_report_selftest.py | grep -v " 0 problems$"

# Backups run only by hand: warn when a destination falls behind.
echo "## 1. Backup"
python3 .verificare/backup_age.py | grep -v " 0 problems$"

# Closed tickets older than 14 days leave the queue (one line each stays in
# setup/tickets/archive/);
# nothing else ever calls prune, so the file would only grow.
echo "## 1. Tickets"
$VERIFY_PYTHON .verificare/tickets.py prune | grep -v "^Pruned 0 "

echo "## 2. MOC drift"
bash .verificare/moc_check.sh

echo "## 2. Harti MOC"
python3 .figuri/gen_moc_map.py --changed | grep -v '^ok '

echo "## 2. Harti materie"
python3 .figuri/gen_math_map.py --changed | grep -v '^ok '

echo "## 2. Harta setup Claude"
python3 .figuri/gen_setup_map.py | grep -v '^ok '
python3 .figuri/gen_setup_flow.py | grep -v '^ok '
$VERIFY_PYTHON .verificare/setup_readme.py | grep -v '^ok '

# Every generator redrawn in a temporary copy: a generator edit must not
# change committed figures without anyone noticing.
echo "## 2. Figuri (drift)"
python3 .verificare/figure_drift.py | grep -v " 0 problems$"

echo "## 3. Materii"
python3 .verificare/materii.py

echo "## 4. Cuvinte eseuri"
python3 .verificare/cuvinte_eseu.py --changed | tail -1

echo "## 4. Revizii"
python3 .verificare/revizie.py | tail -1

# List the changed notes once and reuse the list for the check below.
mapfile -t changed_notes < <(python3 .verificare/schimbate.py "$@")

# Drop the empty line schimbate.py prints when nothing changed; counting
# before this step reported 1 changed note when there were none.
notes_to_check=()
for note in "${changed_notes[@]}"; do
    if [ -n "$note" ]; then
        notes_to_check+=("$note")
    fi
done
echo "## 4. Notite schimbate: ${#notes_to_check[@]} (lista: python3 .verificare/schimbate.py)"

echo "## 4. Verificare"
if [ "${#notes_to_check[@]}" -gt 0 ]; then
    "$VERIFY_PYTHON" .verificare/verifica_schimbate.py "${notes_to_check[@]}"
else
    # Nothing to check: let verifica_schimbate.py print its own
    # "nicio notita schimbata" message (it finds the same empty list).
    "$VERIFY_PYTHON" .verificare/verifica_schimbate.py "$@"
fi

# Derivation keys of every derived note, recomputed: a change upstream (a
# parent's new parent, a root's tier) never touches the note itself.
# Before note_check --all, which would flag the stale keys.
echo "## 4. Derivations"
python3 .verificare/derivations.py --write | grep -v " 0 written, 0 problems$"
# Then what --write cannot fix (cycles, dead parents, empty derived_from)
# and the books with no .surse/tiers.tsv row.
python3 .verificare/derivations.py --check \
    | grep -v -e " 0 problems$" -e " 0 without a tier row$"

# All notes, not only changed ones: renaming a note or a heading breaks links
# in notes that did not change (0.9 s for the whole vault, 2026-11-12).
echo "## 4. Toate notitele"
python3 .verificare/note_check.py --all | grep -v " 0 probleme$"
# Proof that note_check.py still catches its planted defects.
python3 .verificare/note_check_selftest.py | grep -v " 0 problems$"

# Today's log and the number of the session to append to it.
log_file="setup/logs/log_$(date +%F).md"
# grep -c prints 0 AND exits 1 when nothing matches, so `|| echo 0` used to
# add a second 0 and break the arithmetic; test for the file instead.
session_count=0
if [ -f "$log_file" ]; then
    session_count=$(grep -c '^## Session' "$log_file")
fi
session_number=$((session_count + 1))
echo "## 5. Log: $log_file, Session $session_number"
