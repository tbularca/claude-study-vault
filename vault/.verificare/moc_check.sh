#!/bin/bash
# MOC drift check: compares every folder MOC with the notes on disk.
# Prints nothing when everything is in sync; otherwise one line per drift,
# prefixed with the MOC it concerns ("<" = on disk only, ">" = in the MOC only).
#
# Usage: bash .verificare/moc_check.sh   (from the vault root or from anywhere)
# Reads: every folder MOC <folder>/NNN_<name>.md and the .md notes next to it (Excalidraw drawings, *.excalidraw.md, count as notes).
# Writes: nothing. Always exits 0 (drift is reported, not an error).
# Needs: bash, GNU grep (-P), diff, comm, sed, sort, GNU xargs (-d, so file
# names with spaces, such as "Unit 1_rezolvat.md", stay whole).
#
# The folders come from the MOC files on disk, so a new folder with its own
# NNN_ MOC is checked without editing this script. The main MOC 000_moc.md sits
# in the vault root and the search starts one level down, so it never matches.
# The subjects file materii/001_materii.md is one level down but is a list of
# subjects, not a MOC: SUBJECTS_FILE removes it from the search.
#
# Two kinds of folder:
#   - course folders (Y<year>H<semester>_<subject>/): every local note (the
#     folder and its direct subfolders) must be listed; the MOC may also link
#     notes from other folders, so the check is one-way.
#   - every other folder (base folders): two-way, notes on disk <-> MOC entries;
#     plus the _ex links when it has an exercitii/ or exercises/ subfolder, and
#     for network_notes the troubleshooting headings linked from its MOC.

cd "$(dirname "$0")/.." || exit 1

# Numbered like a MOC, but not one (see the header).
SUBJECTS_FILE='materii/001_materii.md'

# A MOC entry is a list line "- [[note]] — description"; the em dash after the
# link is what separates entries from other links in the MOC.
MOC_ENTRY_REGEX='^- \[\[\K[^\]#|]+(?=\]\] —)'

# Names (without .md) of the notes directly in folder $1, without MOCs and
# _ex files. Glossaries live in setup/glossaries/, so none shows up here; the
# MOC links its glossaries in their own last section, not as entries (mocs.md).
notes_in_folder() {
    ls "$1"/*.md \
        | xargs -d '\n' -n1 basename \
        | grep -vE '^[0-9]{3}_|_ex\.md$' \
        | sed 's/\.md$//' \
        | sort
}

# Note names listed as entries in the MOC file $1.
notes_listed_in_moc() {
    grep -oP "$MOC_ENTRY_REGEX" "$1" | sort -u
}

# Names of the _ex files in subfolder $2 of folder $1.
ex_files_in() {
    ls "$1"/"$2"/*_ex.md \
        | xargs -d '\n' -n1 basename \
        | sed 's/\.md$//' \
        | sort
}

# _ex notes linked (with an alias, [[name_ex|...]]) from the MOC file $1.
ex_links_in_moc() {
    grep -oP '\[\[\K[^\]|]+_ex(?=\|)' "$1" | sort
}

# Base folder $1 with MOC file $2: notes on disk vs entries in the MOC.
check_two_way() {
    diff <(notes_in_folder "$1") <(notes_listed_in_moc "$1/$2") \
        | sed "s|^|$2: |" \
        | grep -E ': [<>]'
}

# network_notes: every "troubleshoot" heading in a note must be linked from the MOC
# as [[note#heading]], and every such link must point to one.
check_troubleshooting() {
    local folder=$1
    local moc_file=$2
    local moc_name=${moc_file%.md}
    diff <(cd "$folder" && grep -iE '^#+ .*troubleshoot' *.md | grep -vE '^[0-9]{3}_' | sed -E 's/\.md:#+ /#/' | sort) \
        <(grep -oP '\[\[\K[^\]|]+#[^\]|]+' "$folder/$moc_file" | sort) \
        | sed "s|^|$moc_name troubleshooting: |" \
        | grep -E ': [<>]'
}

# Base folder $1 with MOC file $2: the _ex files in its exercise subfolder vs
# the _ex links in the MOC. The prefix is the MOC number ("050 _ex: ").
check_ex_links() {
    local folder=$1
    local moc_file=$2
    local moc_number=${moc_file:0:3}
    local ex_folder
    for ex_folder in exercitii exercises; do
        if [ -d "$folder/$ex_folder" ]; then
            diff <(ex_files_in "$folder" "$ex_folder") <(ex_links_in_moc "$folder/$moc_file") \
                | sed "s|^|$moc_number _ex: |" \
                | grep -E ': [<>]'
        fi
    done
}

# Course folder $1 with MOC file $2: every note in the folder or one of its
# direct subfolders (materiale_md/, cursuri_md/, ...) must be listed.
check_course_folder() {
    local folder=$1
    local moc_file=$2
    local search_dir
    comm -23 <(for search_dir in "$folder" "$folder"/*/; do ls "${search_dir%/}"/*.md 2> /dev/null; done \
        | xargs -d '\n' -n1 basename \
        | grep -vE '^[0-9]{3}_' \
        | sed 's/\.md$//' \
        | sort) \
        <(notes_listed_in_moc "$folder/$moc_file") \
        | sed "s|^|$moc_file: missing |"
}

# Every folder MOC, sorted by its number (field 2 of "folder/NNN_name.md").
mapfile -t folder_mocs < <(printf '%s\n' */[0-9][0-9][0-9]_*.md | grep -vxF "$SUBJECTS_FILE" | sort -t/ -k2)

# Base folders first, then course folders, each group in MOC-number order.
for moc_path in "${folder_mocs[@]}"; do
    folder=${moc_path%%/*}
    moc_file=${moc_path#*/}
    case "$folder" in
        Y[0-9]H[0-9]_*)
            continue
            ;;
    esac
    check_two_way "$folder" "$moc_file"
    if [ "$folder" = network_notes ]; then
        check_troubleshooting "$folder" "$moc_file"
    fi
    check_ex_links "$folder" "$moc_file"
done

for moc_path in "${folder_mocs[@]}"; do
    folder=${moc_path%%/*}
    moc_file=${moc_path#*/}
    case "$folder" in
        Y[0-9]H[0-9]_*)
            check_course_folder "$folder" "$moc_file"
            ;;
    esac
done

exit 0
