#!/bin/bash
# Claude Code status line, two rows.
#
#   row 1  who and where: the model with its effort level (and "fast" while
#          fast mode is on), the directory and its branch, the
#          files changed in the working directory since the session started;
#          at the right edge the account email.
#   row 2  the 5h and 7d plan rate-limit windows, each a progress bar, with
#          a mark at the share of the window's time that has passed (fill past
#          the mark = the limit runs out before the reset, at this pace) and
#          the time until each resets; to their right the context window and
#          the prompt cache, each a progress bar; the cache shows the time it
#          stays warm, draining. When the terminal is too narrow for all four,
#          the last two move to a row of their own.
#
# Each printed line is its own row (docs, "Display multiple lines"). The input
# is the status line JSON on stdin. Field names and their meanings:
# https://code.claude.com/docs/en/statusline  ("Full JSON schema")
#
# How to read the last two meters, since they are the ones that change what
# you do:
#
#   ctx   how full the context window is RIGHT NOW, counting input only. It
#         falls after a compact, because the window really does hold less. When
#         it climbs, write findings into the plan, the backlog and memory while
#         the detail is still quotable, then start a fresh session.
#
#   cache how long the cached conversation prefix stays warm. Idling costs
#         nothing by itself, but the first message after the cache goes cold
#         re-sends and re-caches the whole conversation, and that lands on the
#         5h and 7d windows. The expensive combination is a big context plus a
#         break longer than this. Before a long build, read the two together:
#         they answer "walk away, or wrap up first".

input=$(cat)
now=$(date +%s)

# Colour thresholds, as percentages.
#
# The rate limits are a hard ceiling, so they only shout near the top. The
# context window is a prompt to wrap up rather than a ceiling, and the useful
# moment comes well before it fills, so its bands sit lower. Nothing compacts
# at a documented percentage -- these are a working policy, not a published
# trigger. Watch where compaction actually lands once, then adjust.
LIMIT_RED=90
LIMIT_YELLOW=70
CTX_RED=70
CTX_YELLOW=30
# Rate limits on 70/90, context on 30/70; the cache
# timer turns yellow under CACHE_YELLOW and red under CACHE_RED seconds.
CACHE_YELLOW=1800
CACHE_RED=900

# The branch lookup is on by default. Turn it off without editing this file --
# it is versioned, and the answer differs with what you are doing -- by
# creating the marker file, and back on by removing it. Either takes effect on
# the next refresh, so within refreshInterval seconds, with no restart:
#
#   touch ~/.claude/statusline-no-git     # branch off
#   rm    ~/.claude/statusline-no-git     # branch on
#
# The directory name is not affected: it costs one parameter expansion and
# tells you which tree you are in even when the branch is hidden.
GIT_OFF="$HOME/.claude/statusline-no-git"

# Save the next payload for inspection. Claude Code sends more fields than this
# script reads, and which of them a session actually carries depends on the
# account and the provider -- the documentation describes several as present
# only in some setups. Rather than guess, capture one and look:
#
#   touch ~/.claude/statusline-dump       # start saving
#   jq . ~/.claude/statusline-input.json  # read it, a refresh later
#   rm ~/.claude/statusline-dump          # stop
#
# The file is rewritten on every refresh while the marker is there, and it
# holds session data such as paths and the session id, so remove the marker
# once the question is answered.
DUMP_ON="$HOME/.claude/statusline-dump"
[ -e "$DUMP_ON" ] && printf '%s' "$input" > "$HOME/.claude/statusline-input.json"

RED=$'\033[31m'
YELLOW=$'\033[33m'
GREEN=$'\033[32m'
DIM=$'\033[2m'
RESET=$'\033[0m'
ITAL=$'\033[3m'     # rate-limit reset times only (not the cache timer)
NOITAL=$'\033[23m'
CYAN=$'\033[38;5;80m'     # directory name
BRANCH=$'\033[38;5;208m'  # git branch: orange, the cache's orange
ACCOUNT=$'\033[2;38;5;110m'  # account email: the model's steel blue, dimmed
STEEL=$'\033[38;5;110m'   # model name, effort and "fast", kept soft
TAN=$'\033[38;5;179m'     # folder and file icons
BLUE=$'\033[38;5;75m'     # cache icon, bar and time while 30 min or more are left
ORANGE=$'\033[38;5;208m'   # cache icon, bar and time under 30 min
TRACK=$'\033[38;5;238m'   # dark grey: the empty part of every bar

# Icons are Nerd Font glyphs (FiraCode Nerd Font, reached through fontconfig
# fallback from GNOME Console's "Monospace"), not emoji: an emoji is drawn in
# its own colours and ignores ANSI codes, a glyph takes the colour around it.
# Names from the Nerd Fonts glyphnames.json; check a glyph
# is there with:
#   fc-list ":charset=f07b" family
I_DIR=$''          # nf-fa-folder
I_FILE=$'\U000f1517'     # nf-md-file_document_multiple
# The cache icon is an hourglass whose sand drains with the time left: full
# while safe, half under CACHE_YELLOW, nearly empty under CACHE_RED, empty
# outline once cold.
I_SAND_FULL=$''    # nf-fa-hourglass_start
I_SAND_HALF=$''    # nf-fa-hourglass_half
I_SAND_END=$''     # nf-fa-hourglass_end
I_SAND_COLD=$''    # nf-fa-hourglass_o

SEP="  ${DIM}·${RESET}  "   # middle dot, two spaces each side, so the segments stand apart

# Length of the two plan windows in seconds: a window started this long before
# its resets_at. The 5h period starts at the first message and the weekly
# limit resets once a week (support.claude.com, "How do usage and length
# limits work"). Both marks are drawn from the start of the window (the owner,
# 2026-12-29 and 2026-12-30), when the pace still says little.
FIVE_S=18000
WEEK_S=604800

# Bar width in cells. Claude Code sets COLUMNS to the terminal width before
# running the script (docs, "Size output to the terminal"); tput cannot see it.
# This is the full width; when the four meters do not fit on row 2, their bars
# get shorter, down to MIN_BARW (see "row 2" below).
COLS=${COLUMNS:-120}
if [ "$COLS" -ge 75 ]; then BARW=13   # 10 + 25%, rounded up
else BARW=8; NARROW=1; fi   # NARROW also drops the ctx token figure
MIN_BARW=6

# Format seconds until an epoch timestamp as 3d4h / 2h14m / 9m
left() {
    local s=$(( $1 - now ))
    [ "$s" -le 0 ] && { printf 'now'; return; }
    local d=$(( s / 86400 )) h=$(( s % 86400 / 3600 )) m=$(( s % 3600 / 60 ))
    if [ "$d" -gt 0 ]; then printf '%dd%dh' "$d" "$h"
    elif [ "$h" -gt 0 ]; then printf '%dh%dm' "$h" "$m"
    else printf '%dm' "$m"; fi
}

# Columns a string takes on screen. Colour codes take no space, so they are
# removed first, then characters are counted in a UTF-8 locale, where a Nerd
# Font glyph or the middle dot is one character and one column.
width() {
    local visible
    visible=$(printf '%s' "$1" | sed $'s/\033\\[[0-9;]*m//g')
    LC_ALL=C.UTF-8 bash -c 'printf %d "${#1}"' _ "$visible"
}

# Shorten a token count: 352000 -> 352k, 1240000 -> 1.2M
tokens() {
    local t=$1
    if   [ "$t" -ge 1000000 ]; then printf '%d.%dM' $(( t / 1000000 )) $(( t % 1000000 / 100000 ))
    elif [ "$t" -ge 1000 ];    then printf '%dk' $(( t / 1000 ))
    else printf '%d' "$t"; fi
}

# Colour for a percentage: red at or above $2, yellow at or above $3, else green.
hue() {
    if   [ "$1" -ge "$2" ]; then printf '%s' "$RED"
    elif [ "$1" -ge "$3" ]; then printf '%s' "$YELLOW"
    else printf '%s' "$GREEN"; fi
}

# A progress bar: bar <percent 0-100> <colour> [mark percent]. A thin line, BARW cells: the
# filled part is a heavy horizontal line (━) in the colour, the rest the same
# line in dark grey TRACK, so the bar keeps its full length at 0%. Filled in
# whole cells, rounded to the nearest. No half cells: a left-half line (╸) leaves the
# right half of its cell blank, which made a bar ending on it look shorter.
# The mark (ǀ, U+01C0, not a pipe: 63% of the line height; in the terminal's own text colour) replaces the cell it falls in.
bar() {
    local p=$1 c=$2 i out="" mark=-1
    [ "$p" -lt 0 ] && p=0
    [ "$p" -gt 100 ] && p=100
    local full=$(( (p * BARW + 50) / 100 ))
    if [ -n "$3" ]; then
        mark=$(( $3 * BARW / 100 ))
        [ "$mark" -ge "$BARW" ] && mark=$(( BARW - 1 ))
    fi
    for (( i = 0; i < BARW; i++ )); do
        if   [ "$i" -eq "$mark" ]; then out+="${RESET}ǀ"
        elif [ "$i" -lt "$full" ]; then out+="${c}━"
        else out+="${TRACK}━"; fi
    done
    printf '%s' "${out}${RESET}"
}

# One jq call. A missing or null field comes back as an empty string.
#
# // is deliberately NOT used for prompt_cache.warm: jq treats false as
# empty there, and a cold cache is exactly the case worth showing.
#
# One field per LINE, read with readarray, and not a tab-separated line read
# with IFS. Tab is an IFS whitespace character, so IFS=$'\t' read collapses a
# run of empty fields into one separator and silently shifts every later value
# into the wrong variable -- which is the normal case here, since most of these
# fields are absent early in a session.
readarray -t FIELD < <(
    printf '%s' "$input" | jq -r '
        [ (.model.display_name // "")
        , (.rate_limits.five_hour.used_percentage // "")
        , (.rate_limits.five_hour.resets_at // "")
        , (.rate_limits.seven_day.used_percentage // "")
        , (.rate_limits.seven_day.resets_at // "")
        , (.context_window.used_percentage // "")
        , (if .prompt_cache == null then "" else (.prompt_cache.warm | tostring) end)
        , (.prompt_cache.expires_at // "")
        , (.workspace.current_dir // "")
        , (.workspace.git_worktree // "")
        , (.prompt_cache.ttl // "")
        , (.context_window.context_window_size // "")
        , (.session_id // "")
        , (.effort.level // "")
        , (.fast_mode // "")
        ] | .[] | tostring'
)

MODEL=${FIELD[0]}
FIVE=${FIELD[1]}
FIVE_R=${FIELD[2]}
WEEK=${FIELD[3]}
WEEK_R=${FIELD[4]}
CTX=${FIELD[5]}
WARM=${FIELD[6]}
CACHE_EXP=${FIELD[7]}
DIR=${FIELD[8]}
GIT_WT=${FIELD[9]}
TTL=${FIELD[10]}
CTX_SIZE=${FIELD[11]}
SID=${FIELD[12]}
EFFORT=${FIELD[13]}
FAST=${FIELD[14]}   # "true", or empty when off or absent

# ---------------------------------------------------------------- row 1

# The model, then the effort level set for the session, then "fast" only while
# fast mode is on, all in the model's colour. The effort is
# absent on models without effort levels.
ROW1="${DIM}[${RESET}${STEEL}${MODEL}${RESET}"
[ -n "$EFFORT" ] && ROW1+="${DIM} · ${RESET}${STEEL}${EFFORT}${RESET}"
[ "$FAST" = true ] && ROW1+="${DIM} · ${RESET}${STEEL}fast${RESET}"
ROW1+="${DIM}]${RESET}"

# Where you are: the directory name, and the branch it has checked out, in
# brackets after it.
#
# git runs with -C "$DIR" rather than in whatever directory this script was
# started in. The documentation does not say what that directory is, and with
# two checkouts of the same repository side by side, a branch read from the
# wrong one is worse than showing no branch at all.
#
# Only rev-parse and branch are called, both cheap. A dirty-file count
# means git status, which walks the tree and is slow in a big repository --
# the documentation warns about exactly that, and this line redraws often.
REF=""
if [ -n "$DIR" ]; then
    LOC="${CYAN}${DIR##*/}${RESET}"
    if [ ! -e "$GIT_OFF" ] &&
       git -C "$DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        REF=$(git -C "$DIR" branch --show-current 2>/dev/null)
        # A detached HEAD prints nothing. That is the normal state of a
        # worktree parked on a commit, not an edge case, so fall back to the
        # short SHA.
        if [ -z "$REF" ]; then
            SHA=$(git -C "$DIR" rev-parse --short HEAD 2>/dev/null)
            [ -n "$SHA" ] && REF="@$SHA"
        fi
        # Set only inside a linked worktree, so it marks the copy rather than
        # the original checkout.
        [ -n "$GIT_WT" ] && REF="${REF:+$REF, }wt"
        [ -n "$REF" ] && LOC="$LOC ${DIM}(${RESET}${BRANCH}${REF}${RESET}${DIM})${RESET}"
    fi
    ROW1+="${SEP}${TAN}${I_DIR}${RESET} ${LOC}"

    # Files changed in the working directory since this session started,
    # recursive, .git excluded (ignored files such as PDFs count, they are on
    # disk). No segment when nothing changed; the total was dropped on the owner's
    # word, 2026-12-26. The timeout drops the segment in a tree too big to walk
    # on every redraw instead of showing a partial count.
    #
    # (+x) green / (-x) red: files added / removed since this session started
    #. The first run of a session saves the file list as a
    # baseline in /tmp, keyed by session id and directory; /clear starts a new
    # session, so it resets the counts. Shown only when nonzero.
    # (x) yellow, shown first: files that existed at session start and were
    # modified since (mtime newer than the baseline file, which is written once
    # and never touched again); new files count only in green.
    if [ -n "$SID" ] && LIST=$(timeout 0.3 find "$DIR" -type f -not -path '*/.git/*' -printf '%P\n' 2>/dev/null); then
        LIST=$(printf '%s\n' "$LIST" | LC_ALL=C sort)
        BASE="/tmp/claude-statusline-${SID}-$(printf '%s' "$DIR" | md5sum | cut -c1-8).txt"
        [ -e "$BASE" ] || printf '%s\n' "$LIST" > "$BASE"
        ADD=$(printf '%s\n' "$LIST" | LC_ALL=C comm -13 "$BASE" - | grep -c '')
        DEL=$(printf '%s\n' "$LIST" | LC_ALL=C comm -23 "$BASE" - | grep -c '')
        MOD=$(timeout 0.3 find "$DIR" -type f -newer "$BASE" -not -path '*/.git/*' -printf '%P\n' 2>/dev/null \
            | LC_ALL=C sort | LC_ALL=C comm -12 "$BASE" - | grep -c '')
        FILES=""
        [ "$MOD" -gt 0 ] && FILES+=" ${YELLOW}(${MOD})${RESET}"
        [ "$ADD" -gt 0 ] && FILES+=" ${GREEN}(+${ADD})${RESET}"
        [ "$DEL" -gt 0 ] && FILES+=" ${RED}(-${DEL})${RESET}"
        [ -n "$FILES" ] && ROW1+="${SEP}${TAN}${I_FILE}${RESET}${FILES}"
    fi
fi

# The email of the logged-in account, at the right edge of row 1 (the owner,
# 2026-12-06).
#
# The status line input has no account field, so the email is read from
# Claude Code's own state file. After /login with another account it changes
# at the next refresh.
#
# The docs ask for a line at least four columns narrower than COLUMNS, or it
# is cut off with "…", so the email is padded to end there. When it does not
# fit, or the width is unknown, it is left out, never moved to a new row.
EMAIL=$(jq -r '.oauthAccount.emailAddress // empty' "$HOME/.claude.json" 2>/dev/null)
if [ -n "$EMAIL" ] && [ -n "$COLUMNS" ]; then
    GAP=$(( COLUMNS - 4 - $(width "$ROW1") - ${#EMAIL} ))
    if [ "$GAP" -ge 1 ]; then
        ROW1+=$(printf '%*s' "$GAP" '')"${ACCOUNT}${EMAIL}${RESET}"
    fi
fi

# ---------------------------------------------------------------- row 2
# The plan rate limits, then the context window and the prompt cache to their
# right. Segments are collected in two groups and joined
# with SEP, so an absent one leaves no stray separator.
#
# On a terminal too narrow for one row the groups go on two rows, lined up as
# columns: every label is 3 cells wide, percentages are padded to 3 digits,
# and the text after a first-column bar (the 5h reset time, the ctx token
# figure) is padded to PADW cells, the longer of the two. On one row there are
# no columns, so PADW is 0.

# The two first-column texts, worked out before anything is drawn so their
# widths can be compared. The token figure is the context percentage applied
# to the window size, so it shares the percentage's input-only meaning.
T5=""
[ -n "$FIVE" ] && [ -n "$FIVE_R" ] && T5=$(left "$FIVE_R")
TCTX=""
if [ -n "$CTX" ] && [ -n "$CTX_SIZE" ] && [ -z "$NARROW" ]; then
    p=$(printf '%.0f' "$CTX")
    TCTX="$(tokens $(( p * CTX_SIZE / 100 )))/$(tokens "$CTX_SIZE")"
fi
COLUMN_PADW=${#T5}
[ "${#TCTX}" -gt "$COLUMN_PADW" ] && COLUMN_PADW=${#TCTX}

# Share of a window's time that has passed, 0-100: passed <resets_at> <length>.
# Prints nothing when the reset is unknown or the window has just started.
passed() {
    [ -n "$1" ] || return
    local share=$(( ($2 - ($1 - now)) * 100 / $2 ))
    [ "$share" -lt 0 ] && share=0   # clock slightly behind the server's
    [ "$share" -gt 100 ] && share=100
    printf '%d' "$share"
}

# The two plan windows, bar = share used, mark = share of time passed. <pad> pads the reset time so the
# next column lines up.
limit() {  # limit <label> <percent> <resets_at> <pad> <window length>
    local p c s t=""
    p=$(printf '%.0f' "$2")
    c=$(hue "$p" "$LIMIT_RED" "$LIMIT_YELLOW")
    s="${DIM}$(printf '%-3s' "$1")${RESET} $(bar "$p" "$c" "$(passed "$3" "$5")") ${c}$(printf '%3d' "$p")%${RESET}"
    [ -n "$3" ] && t=$(left "$3")
    [ -n "$4" ] && t=$(printf "%-${4}s" "$t")
    [ -n "$t" ] && s+=" ${DIM}${ITAL}${t}${NOITAL}${RESET}"
    printf '%s' "$s"
}

# Fill LIM and CTXROW with the segments, at the current BARW and PADW.
build_meters() {
    LIM=()
    CTXROW=()
    [ -n "$FIVE" ] && LIM+=("$(limit 5h "$FIVE" "$FIVE_R" "$PADW" "$FIVE_S")")
    [ -n "$WEEK" ] && LIM+=("$(limit 7d "$WEEK" "$WEEK_R" "" "$WEEK_S")")

    # Absent before the first API response, and null again after /compact until the
    # next one. Both read as empty here, so the segment simply disappears. The
    # token figure is dim italic.
    if [ -n "$CTX" ]; then
        p=$(printf '%.0f' "$CTX")
        c=$(hue "$p" "$CTX_RED" "$CTX_YELLOW")
        s="${DIM}ctx${RESET} $(bar "$p" "$c") ${c}$(printf '%3d' "$p")%${RESET}"
        [ "$PADW" -gt 0 ] || [ -n "$TCTX" ] && s+=" ${DIM}${ITAL}$(printf "%-${PADW}s" "$TCTX")${NOITAL}${RESET}"
        CTXROW+=("$s")
    fi

    # The saved copy of the conversation, and how long it stays warm.
    #
    # The bar is the time left out of the cache lifetime (ttl, "5m" or "1h"), so it
    # drains like the hourglass. Blue while safe, yellow and red on the timer bands.

    case "$TTL" in
        5m) TTL_S=300 ;;
        1h) TTL_S=3600 ;;
        *)  TTL_S="" ;;
    esac

    case "$WARM" in
        true)
            if [ -n "$CACHE_EXP" ]; then
                s=$(( CACHE_EXP - now ))
                # Icon, bar and time share one colour: blue
                # while safe, orange under CACHE_YELLOW, red under CACHE_RED. The
                # sand level of the icon drains on the same bands.
                if   [ "$s" -lt "$CACHE_RED" ];    then c=$RED;    g=$I_SAND_END
                elif [ "$s" -lt "$CACHE_YELLOW" ]; then c=$ORANGE; g=$I_SAND_HALF
                else                                    c=$BLUE;   g=$I_SAND_FULL; fi
                seg="${c}${g}${RESET}  "   # icon + 2 spaces = the 3-cell label width; the bar adds its own space
                [ -n "$TTL_S" ] && seg+=" $(bar $(( s * 100 / TTL_S )) "$c")"
                # Right-aligned in 4 cells, like the "%3d%" percentages above it.
                CTXROW+=("${seg} ${c}$(printf '%4s' "$(left "$CACHE_EXP")")${RESET}")
            else
                CTXROW+=("${BLUE}${I_SAND_FULL}${RESET}   ${DIM}warm${RESET}")
            fi
            ;;
        false)
            # All grey: nothing is left to save
            CTXROW+=("${DIM}${I_SAND_COLD}${RESET}   $(bar 0 "$TRACK") ${DIM}cold${RESET}")
            ;;
    esac
}

join() {  # join <segment>...: the segments split by SEP
    local out="" s
    for s in "$@"; do out+="${out:+$SEP}$s"; done
    printf '%s' "$out"
}

# Try one row at the full bar width, then with bars just short enough to fit.
# The line has to end four columns before the terminal edge, like row 1.
FULL_BARW=$BARW
PADW=0
build_meters
ROW2=$(join "${LIM[@]}" "${CTXROW[@]}")
ROW3=""
COUNT=$(( ${#LIM[@]} + ${#CTXROW[@]} ))
OVER=$(( $(width "$ROW2") - (COLS - 4) ))
if [ "$OVER" -gt 0 ]; then
    BARW=$(( FULL_BARW - (OVER + COUNT - 1) / COUNT ))   # rounded up per bar
    if [ "$BARW" -ge "$MIN_BARW" ]; then
        build_meters
        ROW2=$(join "${LIM[@]}" "${CTXROW[@]}")
    else
        BARW=$FULL_BARW
        PADW=$COLUMN_PADW
        build_meters
        ROW2=$(join "${LIM[@]}")
        ROW3=$(join "${CTXROW[@]}")
    fi
fi

# A row is printed only when it holds something: rate_limits is absent for
# accounts without a plan window, and rate_limits, context and cache are all
# absent early in a session (docs).
printf '%s\n' "$ROW1"
[ -n "$ROW2" ] && printf '%s\n' "$ROW2"
[ -n "$ROW3" ] && printf '%s\n' "$ROW3"

# Always succeed: a failed last test (an empty row, e.g. right after /clear)
# would otherwise make the script exit 1 and Claude Code hide the status line.
exit 0
