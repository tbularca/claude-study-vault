"""Ticket queue for Claude work in the vault, shared by every session and agent.

The queue lives in .claude/tickets.yaml (tracked by git). This script is the
only writer: it takes a lock, so two parallel sessions can't claim the same
ticket or overwrite each other's changes. Reading the YAML by hand is fine;
it is changed only through this script.

Usage (run with the vault venv, it has PyYAML):
    ~/.local/share/vault-verify/bin/python .verificare/tickets.py list
    tickets.py add "Rewrite gen_net.py" --priority high --deadline 2026-11-20 \
        --ref .claude/memory/git-object-gap.md --notes "wave 3"
    tickets.py claim 4 --owner "session 2026-11-11 transcription"
    tickets.py done 4              # clears the working notes; --notes "..."
                                   # leaves a closing remark instead
    tickets.py cancel 6            # dropped without being done (--notes too)
    tickets.py block 5 --reason "waiting for the owner's go"
    tickets.py reopen 5            # back to open, owner and reason cleared
    tickets.py set 5 priority low  # change one field: title, priority,
                                 # deadline (YYYY-MM-DD or none), ref, notes
    tickets.py list --all          # include done and cancelled tickets
    tickets.py prune --days 14     # delete tickets closed more than 14 days ago,
                                   # after archiving each as one line
    tickets.py show                # the welcome screen as text
    tickets.py board               # rewrite the board and history by hand
    tickets.py welcome             # JSON for the SessionStart hook
    tickets.py sync                # UserPromptSubmit hook: changes since
                                   # this session last looked, else silent

add refuses a title too close to an open ticket's (--force overrides) and,
like set, a title over 80 characters (the detail belongs in --notes).
done, cancel and block refuse a ticket that is already closed (reopen first).
A claim older than 2 days is marked stale in list and show.

list and show colour the output (faint red/yellow/green = high/medium/low)
only in a real terminal; --color forces it, NO_COLOR turns it off.

Ticket fields: id, title, priority (high|medium|low), status
(open|claimed|blocked|done|cancelled), deadline, owner, claimed (the date of
the claim), blocked_reason, ref (a file with the details, usually a memory),
notes, added, closed.

Every command that changes the queue also rewrites three read-only views in
setup/tickets/. ticket-queue.md is a board for the Obsidian Kanban plugin with the
open work in one lane per priority: short cards (title, deadline, claim or
block line, ref) that link to the ticket in ticket-details.md, a note with
every open ticket in full. Priority tags use the terminal's colours, a
blocked ticket carries a purple #ticket/blocked tag, and deadlines turn red
when overdue and amber within 3 days. ticket-history.md holds the done and
cancelled tickets. Tickets are changed only here; the obsidian-setup-tweaks
plugin locks the board and opens it from the ribbon.

prune keeps the queue small: the YAML and the history hold only open tickets
and those closed in the last PRUNE_DAYS days. Before deleting a ticket it
appends one line to setup/tickets/archive/YYYY-MM.md (the month it closed):
"- Ticket N · status YYYY-MM-DD · title". An old ticket is found with
`grep -rh "Ticket N " setup/tickets/archive/`, never by reading the archive
or git history whole.

Reads and writes: .claude/tickets.yaml; the three views in setup/tickets/
and the monthly archive in setup/tickets/archive/ (tracked in git, the owner,
2026-11-27); git-ignored: lock file
.claude/tickets.lock, per-session snapshots .claude/tickets.seen.json.
Needs: Python 3, PyYAML (the vault-verify venv).
"""

import argparse
import contextlib
import datetime
import difflib
import fcntl
import json
import os
import sys
import tempfile
from pathlib import Path

import yaml

VAULT = Path(__file__).resolve().parent.parent
QUEUE_FILE = VAULT / ".claude" / "tickets.yaml"
LOCK_FILE = VAULT / ".claude" / "tickets.lock"

PRIORITIES = ["high", "medium", "low"]  # order = sort order
STATUSES = ["open", "claimed", "blocked", "done", "cancelled"]
CLOSED_STATUSES = ("done", "cancelled")  # hidden from show/list, pruned later

# ANSI styles: 2 = faint, 31/33/32 = red/yellow/green, 1 = bold.
PRIORITY_STYLE = {"high": "2;31", "medium": "2;33", "low": "2;32"}
DIM = "2"
BOLD = "1"
DETAIL_INDENT = 12  # under the title: "#" + 3-wide id + space + 6-wide priority + space

# A new title this similar to an open ticket's is refused as a duplicate
# (difflib ratio, 0-1; 0.8 catches rewordings, not merely related topics).
DUPLICATE_RATIO = 0.8

# Titles are printed at every session start and in every change report, so
# they stay short; the detail goes in notes or in the ref file.
TITLE_MAX = 80
SYNC_TITLE_MAX = 60  # a change report only needs enough to recognise the ticket

# A claim this old probably belongs to a session that ended without closing
# its ticket; list and show mark it so someone reopens it.
STALE_CLAIM_DAYS = 2

# What each session last saw of the queue, so the per-prompt hook reports only
# changes. Git-ignored; entries older than SEEN_MAX_DAYS are dropped.
SEEN_FILE = VAULT / ".claude" / "tickets.seen.json"
SEEN_MAX_DAYS = 7

# Colour in the session-start message. Claude Code renders the ANSI codes of a
# hook's systemMessage (the owner checked, 2026-11-12); set to False for plain text.
HOOK_COLOR = True
EDITABLE_FIELDS = ["title", "priority", "deadline", "ref", "notes"]

# Field order in the YAML file, so hand-reading stays predictable.
FIELD_ORDER = [
    "id",
    "title",
    "priority",
    "status",
    "deadline",
    "owner",
    "claimed",
    "blocked_reason",
    "ref",
    "notes",
    "added",
    "closed",
]

WELCOME_TOP = 10  # tickets shown after the overdue ones

# The Kanban board: a view only, rewritten after every
# change. The obsidian-setup-tweaks plugin locks this path and opens it from the
# ribbon, so a rename here needs the same rename in its BOARD_PATH.
BOARD_FILE = VAULT / "setup" / "tickets" / "ticket-queue.md"
# One lane per priority, open work only, with short cards: the notes stay
# out and a link leads to the ticket in DETAILS_FILE. Claimed and blocked
# tickets sit in their priority's lane with a line saying so; closed tickets
# go to HISTORY_FILE. (An earlier board by status was dropped, 2026-11-27.)
BOARD_LANES = [
    (
        priority.capitalize(),
        lambda t, p=priority: t["priority"] == p and not is_closed(t),
    )
    for priority in PRIORITIES
]
DETAILS_FILE = VAULT / "setup" / "tickets" / "ticket-details.md"
HISTORY_FILE = VAULT / "setup" / "tickets" / "ticket-history.md"
HISTORY_SECTIONS = [("Done", "done"), ("Cancelled", "cancelled")]
PRUNE_DAYS = 14  # prune's default; the history note names it
# One file per month of closing date, one line per pruned ticket: small enough
# that a grep for "Ticket N " finds an old ticket without reading git history.
ARCHIVE_DIR = VAULT / "setup" / "tickets" / "archive"
BOARD_TAG_PREFIX = (
    "ticket/"  # a nested tag, so #ticket/high stays apart from other tags
)
BOARD_INDENT = "    "  # a card's further lines; the plugin accepts spaces or a tab

# The terminal's faint red/yellow/green (PRIORITY_STYLE) as Kanban tag colours:
# a translucent background reads on both the light and the dark theme.
BOARD_PRIORITY_COLORS = {
    "high": ("#d04545", "rgba(208, 69, 69, 0.15)"),
    "medium": ("#b8860b", "rgba(184, 134, 11, 0.15)"),
    "low": ("#3c9a4a", "rgba(60, 154, 74, 0.15)"),
}
# A blocked ticket also carries this tag: it sits among
# open work in its priority's lane, so the state needs its own mark. Purple
# stays apart from the three priority colours.
BLOCKED_TAG = f"#{BOARD_TAG_PREFIX}blocked"
BLOCKED_COLOR = ("#8e5cc4", "rgba(142, 92, 196, 0.15)")
DUE_SOON_DAYS = 3  # a deadline this close turns amber on the board
# px; only while the plugin's lock is off; with it on, the lanes share the window
BOARD_LANE_WIDTH = 600

# Board settings, keys as the plugin's main.js reads them. The show-* keys
# hide the menus that would edit the board.
BOARD_SETTINGS = {
    "kanban-plugin": "board",
    "show-checkboxes": False,
    "show-add-list": False,
    "show-archive-all": False,
    "show-board-settings": False,
    "show-view-as-markdown": False,
    "show-relative-date": True,
    "move-dates": True,
    "move-tags": True,
    "date-display-format": "YYYY-MM-DD",
    "lane-width": BOARD_LANE_WIDTH,
    "tag-colors": [
        {
            "tagKey": f"#{BOARD_TAG_PREFIX}{priority}",
            "color": text,
            "backgroundColor": background,
        }
        for priority, (text, background) in BOARD_PRIORITY_COLORS.items()
    ]
    + [
        {
            "tagKey": BLOCKED_TAG,
            "color": BLOCKED_COLOR[0],
            "backgroundColor": BLOCKED_COLOR[1],
        }
    ],
    "date-colors": [
        {
            "isBefore": True,
            "color": BOARD_PRIORITY_COLORS["high"][0],
            "backgroundColor": BOARD_PRIORITY_COLORS["high"][1],
        },
        {
            "distance": DUE_SOON_DAYS,
            "unit": "days",
            "direction": "after",
            "color": BOARD_PRIORITY_COLORS["medium"][0],
            "backgroundColor": BOARD_PRIORITY_COLORS["medium"][1],
        },
    ],
}

FILE_HEADER = """\
# Ticket queue for Claude work (Claude jobs only, not the owner's homework).
# Written by .verificare/tickets.py; run it rather than editing by hand
# while sessions are open. Fields and commands: the script's docstring.
"""


class QueueError(Exception):
    """A problem the user must fix: bad input or a malformed queue file."""


def today():
    return datetime.date.today()


def parse_date(value, where):
    """Accept a date from YAML (already a date) or a YYYY-MM-DD string."""
    if value is None or isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise QueueError(f"{where}: '{value}' is not a YYYY-MM-DD date")


def validate_ticket(ticket):
    """Check one ticket's fields; dates are normalised to date objects."""
    where = f"ticket {ticket.get('id', '?')}"
    for field in ("id", "title", "priority", "status"):
        if field not in ticket:
            raise QueueError(f"{where}: missing '{field}'")
    if ticket["priority"] not in PRIORITIES:
        raise QueueError(f"{where}: priority must be one of {PRIORITIES}")
    if ticket["status"] not in STATUSES:
        raise QueueError(f"{where}: status must be one of {STATUSES}")
    for field in ("deadline", "claimed", "added", "closed"):
        ticket[field] = parse_date(ticket.get(field), f"{where} {field}")


def check_title(title):
    """Refuse a new title over TITLE_MAX; tickets already in the file are
    not checked, so an old long title never makes the queue unreadable."""
    if len(title) > TITLE_MAX:
        raise QueueError(
            f"title is {len(title)} characters, the limit is {TITLE_MAX}; "
            "put the detail in --notes"
        )


def require_not_closed(ticket, action):
    """Closing or blocking a closed ticket would rewrite its history."""
    if is_closed(ticket):
        raise QueueError(
            f"#{ticket['id']} is already {ticket['status']}; "
            f"reopen it first to {action} it"
        )


def shorten(text, limit):
    """Cut a long text to the limit, ending in '...' to show the cut."""
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def load_queue():
    """Read the queue file; a missing file is an empty queue."""
    if not QUEUE_FILE.exists():
        return {"next_id": 1, "tickets": []}
    with open(QUEUE_FILE, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise QueueError(f"{QUEUE_FILE.name}: top level must be a mapping")
    # A mistyped key (e.g. 'ticket:' after a hand edit) would otherwise read
    # as an empty queue and the next save would drop every ticket.
    unknown_keys = set(data) - {"next_id", "tickets"}
    if unknown_keys:
        raise QueueError(f"{QUEUE_FILE.name}: unknown keys {sorted(unknown_keys)}")
    data.setdefault("next_id", 1)
    data.setdefault("tickets", [])
    for ticket in data["tickets"]:
        validate_ticket(ticket)
    return data


def save_queue(data):
    """Write the queue atomically: a crash never leaves a half-written file."""
    tickets = []
    for ticket in data["tickets"]:
        # Drop empty fields so the file stays short and readable.
        ordered = {k: ticket[k] for k in FIELD_ORDER if ticket.get(k) is not None}
        tickets.append(ordered)
    body = yaml.safe_dump(
        {"next_id": data["next_id"], "tickets": tickets},
        sort_keys=False,
        allow_unicode=True,
        width=100,
    )
    fd, tmp_path = tempfile.mkstemp(dir=QUEUE_FILE.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(FILE_HEADER + body)
    os.replace(tmp_path, QUEUE_FILE)


class LockedQueue:
    """Context manager: exclusive lock, load, and save on a clean exit.

    The lock is on a separate file because save_queue replaces tickets.yaml
    (a new inode), which would silently drop a lock held on the old one.
    """

    def __enter__(self):
        self.lock_handle = open(LOCK_FILE, "w")
        fcntl.flock(self.lock_handle, fcntl.LOCK_EX)
        self.data = load_queue()
        return self.data

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                save_queue(self.data)
                write_board_safely(self.data)
        finally:
            fcntl.flock(self.lock_handle, fcntl.LOCK_UN)
            self.lock_handle.close()
        return False


def find_ticket(data, ticket_id):
    for ticket in data["tickets"]:
        if ticket["id"] == ticket_id:
            return ticket
    raise QueueError(f"no ticket with id {ticket_id}")


def sort_key(ticket):
    """Priority first, then the nearest deadline, then the oldest ticket."""
    deadline = ticket["deadline"] or datetime.date.max
    return (PRIORITIES.index(ticket["priority"]), deadline, ticket["id"])


def is_closed(ticket):
    return ticket["status"] in CLOSED_STATUSES


def is_overdue(ticket):
    return (
        not is_closed(ticket)
        and ticket["deadline"] is not None
        and ticket["deadline"] < today()
    )


def paint(text, style, use_color):
    """Wrap text in an ANSI style; plain text when colour is off."""
    if not use_color:
        return text
    return f"\033[{style}m{text}\033[0m"


def wants_color(args):
    """Colour in a real terminal or with --color; never when piped,
    so the skill's code block and log files get plain text.
    NO_COLOR (no-color.org convention) turns it off everywhere."""
    if os.environ.get("NO_COLOR"):
        return False
    return getattr(args, "color", False) or sys.stdout.isatty()


def format_ticket(ticket, use_color=False):
    """Two lines at most: the ticket, then its details dimmed.

    #9   high    No permission mode  (due 2026-11-20)
                 blocked: waiting for the owner | ref: .claude/memory/x.md
    """
    head = f"#{ticket['id']:<3} {ticket['priority']:<6} {ticket['title']}"
    if ticket["deadline"]:
        late_days = (today() - ticket["deadline"]).days
        if late_days > 0 and not is_closed(ticket):
            head += f"  (due {ticket['deadline']}, {late_days} d late)"
        else:
            head += f"  (due {ticket['deadline']})"
    lines = [paint(head, PRIORITY_STYLE[ticket["priority"]], use_color)]

    details = []
    if ticket["status"] == "claimed":
        claim = f"claimed by {ticket.get('owner') or '?'}"
        claimed_on = ticket.get("claimed")
        # Claims made before the 'claimed' field existed have no date.
        if claimed_on and (today() - claimed_on).days > STALE_CLAIM_DAYS:
            claim += f" since {claimed_on}, stale? (reopen if that session ended)"
        details.append(claim)
    elif ticket["status"] == "blocked":
        reason = ticket.get("blocked_reason") or "no reason given"
        details.append(f"blocked: {reason}")
    elif is_closed(ticket):
        details.append(f"{ticket['status']} {ticket.get('closed')}")
    if ticket.get("ref"):
        details.append(f"ref: {ticket['ref']}")
    if details:
        indent = " " * DETAIL_INDENT
        lines.append(paint(indent + " | ".join(details), DIM, use_color))
    return lines


def open_tickets(data):
    return sorted((t for t in data["tickets"] if not is_closed(t)), key=sort_key)


# ---- Kanban board ---------------------------------------------------------
#
# setup/tickets/ticket-queue.md is a read-only view of the queue for the Obsidian
# Kanban plugin (2.0.51). The format below was read from that plugin's
# main.js: a frontmatter with kanban-plugin: board, one "## Lane" heading per
# column, one "- [ ] " list item per card whose further lines are indented,
# "@{YYYY-MM-DD}" for a date, and a JSON settings block at the end. The
# board is never read back: tickets.yaml stays the only source.


def board_escape(text):
    """Make free text safe on a card: a '#' would become a tag, and a
    newline would end the card."""
    return " ".join(str(text).split()).replace("#", "\\#")


def board_ref(ref):
    """A ref as a link Obsidian can open. Obsidian does not index dot
    folders (.claude/, .verificare/), so those stay as plain code."""
    if ref.startswith("."):
        return f"`{ref}`"
    target = ref[:-3] if ref.endswith(".md") else ref
    return f"[[{target}]]"


def details_link(ticket):
    """A link to the ticket's heading in the details note."""
    return f"[[{DETAILS_FILE.stem}#{entry_heading(ticket)}|full ticket]]"


def board_card(ticket):
    """One card: the title line, one line per detail, a link to the full
    ticket in the details note, and the tags on a line of their own. The
    plugin cuts a tag out of the text to show it in the card footer; on the
    title line, that cut also joined the next line to the title. The
    deadline is a Kanban date, which the plugin colours live (overdue, due
    soon)."""
    lines = [f"- [ ] **\\#{ticket['id']}** {board_escape(ticket['title'])}"]

    details = []
    if ticket["deadline"]:
        details.append(f"@{{{ticket['deadline']}}}")
    if ticket["status"] == "claimed":
        claim = f"Claimed by {board_escape(ticket.get('owner') or '?')}"
        claimed_on = ticket.get("claimed")
        if claimed_on:
            claim += f" on {claimed_on}"
            if (today() - claimed_on).days > STALE_CLAIM_DAYS:
                claim += " (stale? reopen if that session ended)"
        details.append(claim)
    if ticket["status"] == "blocked":
        reason = ticket.get("blocked_reason") or "no reason given"
        details.append(f"Blocked: {board_escape(reason)}")
    if ticket.get("ref"):
        details.append(f"Ref: {board_ref(ticket['ref'])}")
    details.append(details_link(ticket))
    tags = f"#{BOARD_TAG_PREFIX}{ticket['priority']}"
    if ticket["status"] == "blocked":
        tags += " " + BLOCKED_TAG
    details.append(tags)
    lines += [BOARD_INDENT + detail for detail in details]
    return lines


def board_text(data):
    """The whole board file as text: one lane per (title, test) pair of
    BOARD_LANES, each in queue order."""
    lines = ["---", "", "kanban-plugin: board", "tags:", "  - setup", "", "---", ""]
    for lane_title, belongs in BOARD_LANES:
        lines += [f"## {lane_title}", ""]
        lane = sorted((t for t in data["tickets"] if belongs(t)), key=sort_key)
        for ticket in lane:
            lines += board_card(ticket)
        lines.append("")
    settings = json.dumps(BOARD_SETTINGS)
    lines += ["", "", "%% kanban:settings", "```", settings, "```", "%%", ""]
    return "\n".join(lines)


def entry_heading(ticket):
    """'Ticket 37': plain words, so a link can name the heading exactly
    (a heading starting with an escaped # cannot be linked)."""
    return f"Ticket {ticket['id']}"


def ticket_entry(ticket, heading="###"):
    """One ticket in a note: a heading, the title, its facts as short lines
    (a single newline is a line break in Obsidian), the notes as a paragraph."""
    if is_closed(ticket):
        state = f"{ticket['status'].capitalize()} {ticket.get('closed')}"
    elif ticket["status"] == "claimed":
        state = f"Claimed by {board_escape(ticket.get('owner') or '?')}"
        if ticket.get("claimed"):
            state += f" on {ticket['claimed']}"
    elif ticket["status"] == "blocked":
        reason = ticket.get("blocked_reason") or "no reason given"
        state = f"Blocked: {board_escape(reason)}"
    else:
        state = "Open"
    facts = [state, f"priority {ticket['priority']}"]
    if ticket.get("added"):
        facts.append(f"added {ticket['added']}")
    if ticket["deadline"]:
        facts.append(f"due {ticket['deadline']}")

    lines = [f"{heading} {entry_heading(ticket)}", ""]
    lines.append(f"**{board_escape(ticket['title'])}**")
    lines.append(", ".join(facts) + ".")
    if ticket.get("ref"):
        lines.append(f"Ref: {board_ref(ticket['ref'])}")
    if ticket.get("notes"):
        lines += ["", board_escape(ticket["notes"])]
    lines.append("")
    return lines


def details_text(data):
    """The details note: every open ticket in full, in queue order."""
    lines = ["---", "tags:", "  - setup", "---", "", "# Ticket details", ""]
    lines.append(
        "Every open ticket in full, in queue order: the cards of "
        f"[[{BOARD_FILE.stem}|the board]] link here. A read-only "
        "view: `.verificare/tickets.py` rewrites it after every change."
    )
    lines.append("")
    for ticket in open_tickets(data):
        lines += ticket_entry(ticket, heading="##")
    if not open_tickets(data):
        lines += ["No open tickets.", ""]
    return "\n".join(lines)


def history_text(data):
    """The history note: closed tickets by outcome, newest first."""
    lines = ["---", "tags:", "  - setup", "---", "", "# Ticket history", ""]
    lines.append(
        "Closed tickets, newest first. A read-only view: `.verificare/tickets.py` "
        f"rewrites it after every change, and `prune` moves tickets closed more "
        f"than {PRUNE_DAYS} days ago to one line each in `setup/tickets/archive/`. "
        "Open work is on [[ticket-queue|the board]]."
    )
    lines.append("")
    for section_title, status in HISTORY_SECTIONS:
        closed = [t for t in data["tickets"] if t["status"] == status]
        closed.sort(
            key=lambda t: (t.get("closed") or datetime.date.min, t["id"]),
            reverse=True,
        )
        lines += [f"## {section_title}", ""]
        if not closed:
            lines += ["None.", ""]
        for ticket in closed:
            lines += ticket_entry(ticket)
    return "\n".join(lines)


def write_atomically(path, text):
    """Write a view file so Obsidian never reads half of it. The temporary
    file starts with a dot: Obsidian ignores dot files, so the file
    explorer never flashes it."""
    path.parent.mkdir(exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(tmp_path, path)


def write_board(data):
    """Write every view of the queue: the board and the two notes."""
    write_atomically(BOARD_FILE, board_text(data))
    write_atomically(DETAILS_FILE, details_text(data))
    write_atomically(HISTORY_FILE, history_text(data))


def write_board_safely(data):
    """The views are only views: failing to write them must never fail the
    ticket change that triggered it, so the error is reported and dropped."""
    try:
        write_board(data)
    except OSError as error:
        print(f"tickets: board not written: {error}", file=sys.stderr)


# ---- commands -------------------------------------------------------------


def cmd_list(args):
    use_color = wants_color(args)
    data = load_queue()
    shown = data["tickets"] if args.all else open_tickets(data)
    if args.all:
        shown = sorted(shown, key=sort_key)
    for ticket in shown:
        print("\n".join(format_ticket(ticket, use_color)))
    print(f"Total: {len(shown)} ticket(s)")


def normalize_title(title):
    """Lowercase, letters and digits only, so punctuation never hides a match."""
    words = "".join(c if c.isalnum() else " " for c in title.lower()).split()
    return " ".join(words)


def find_duplicate(data, title):
    """The open ticket whose title is closest to this one, if close enough."""
    wanted = normalize_title(title)
    best, best_ratio = None, 0.0
    for ticket in data["tickets"]:
        if is_closed(ticket):
            continue
        ratio = difflib.SequenceMatcher(
            None, wanted, normalize_title(ticket["title"])
        ).ratio()
        if ratio > best_ratio:
            best, best_ratio = ticket, ratio
    return best if best_ratio >= DUPLICATE_RATIO else None


def cmd_add(args):
    check_title(args.title)
    with LockedQueue() as data:
        duplicate = None if args.force else find_duplicate(data, args.title)
        if duplicate:
            raise QueueError(
                f"looks like #{duplicate['id']} '{duplicate['title']}'; "
                "update that ticket (set ... notes) or use --force"
            )
        ticket = {
            "id": data["next_id"],
            "title": args.title,
            "priority": args.priority,
            "status": "open",
            "deadline": parse_date(args.deadline, "--deadline"),
            "ref": args.ref,
            "notes": args.notes,
            "added": today(),
        }
        validate_ticket(ticket)
        data["tickets"].append(ticket)
        data["next_id"] += 1
    print(f"Added #{ticket['id']}")


def cmd_claim(args):
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        if ticket["status"] != "open":
            # Refuse instead of stealing: another session may be on it.
            raise QueueError(
                f"#{args.id} is {ticket['status']}"
                + (f" by {ticket.get('owner')}" if ticket.get("owner") else "")
                + "; reopen it first if that claim is stale"
            )
        ticket["status"] = "claimed"
        ticket["owner"] = args.owner
        ticket["claimed"] = today()
    print(f"Claimed #{args.id}")


def close_ticket(ticket, status, closing_notes):
    """Shared by done and cancel. The working notes ("j08 running", "waiting
    for X") are false once the ticket is closed, so they are replaced by the
    closing remark, or dropped when there is none."""
    require_not_closed(ticket, "close")
    ticket["status"] = status
    ticket["closed"] = today()
    ticket["notes"] = closing_notes
    ticket["claimed"] = None
    ticket["blocked_reason"] = None


def cmd_done(args):
    with LockedQueue() as data:
        close_ticket(find_ticket(data, args.id), "done", args.notes)
    print(f"Done #{args.id}")


def cmd_cancel(args):
    """Dropped without being done; kept until prune, so the history is honest."""
    with LockedQueue() as data:
        close_ticket(find_ticket(data, args.id), "cancelled", args.notes)
    print(f"Cancelled #{args.id}")


def cmd_block(args):
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        require_not_closed(ticket, "block")
        ticket["status"] = "blocked"
        # Its own field: the notes describe the job and must survive a block.
        ticket["blocked_reason"] = args.reason
    print(f"Blocked #{args.id}")


def cmd_reopen(args):
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        ticket["status"] = "open"
        ticket["owner"] = None
        ticket["claimed"] = None
        ticket["blocked_reason"] = None
        ticket["closed"] = None
    print(f"Reopened #{args.id}")


def cmd_set(args):
    if args.field not in EDITABLE_FIELDS:
        raise QueueError(f"field must be one of {EDITABLE_FIELDS}")
    value = None if args.value.lower() == "none" else args.value
    if args.field == "title" and value is not None:
        check_title(value)
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        ticket[args.field] = value
        validate_ticket(ticket)
    print(f"Set #{args.id} {args.field}")


def archive_line(ticket):
    """The archive's line for a closed ticket. "Ticket N", not "#N": the
    vault treats a "#" stuck to text as an Obsidian tag."""
    return f"- Ticket {ticket['id']} · {ticket['status']} {ticket['closed']} · {board_escape(ticket['title'])}"


def archive_tickets(tickets):
    """Append each ticket's line to the archive file of the month it closed,
    creating the file with its frontmatter and title when it is new."""
    by_month = {}
    for ticket in sorted(tickets, key=lambda t: (t["closed"], t["id"])):
        by_month.setdefault(ticket["closed"].strftime("%Y-%m"), []).append(ticket)
    for month, month_tickets in by_month.items():
        path = ARCHIVE_DIR / f"{month}.md"
        if path.exists():
            text = path.read_text(encoding="utf-8").rstrip("\n") + "\n"
        else:
            text = (
                "---\ntags:\n  - setup\n---\n\n"
                f"# Ticket archive, {month}\n\n"
                "Tickets closed this month and pruned from the queue, one line "
                "each, appended by `.verificare/tickets.py prune`; never edited.\n\n"
            )
        text += "\n".join(archive_line(t) for t in month_tickets) + "\n"
        write_atomically(path, text)


def cmd_prune(args):
    cutoff = today() - datetime.timedelta(days=args.days)
    with LockedQueue() as data:

        def is_old(ticket):
            return is_closed(ticket) and ticket["closed"] and ticket["closed"] < cutoff

        old = [t for t in data["tickets"] if is_old(t)]
        # Archive first: if writing the archive fails, the queue keeps the tickets.
        archive_tickets(old)
        data["tickets"] = [t for t in data["tickets"] if not is_old(t)]
    print(f"Pruned {len(old)} ticket(s), archived in {ARCHIVE_DIR.relative_to(VAULT)}/")


def section(title, tickets, use_color):
    """A bold heading and its tickets, indented two spaces."""
    lines = [paint(title, BOLD, use_color)]
    for ticket in tickets:
        lines += ["  " + line for line in format_ticket(ticket, use_color)]
    return lines


def welcome_text(data, use_color=False):
    """The session-start summary: every overdue ticket, then the top 10.

    The top 10 lists work a session can start now (NEXT) before the
    tickets waiting on something (BLOCKED).
    """
    pending = open_tickets(data)
    if not pending:
        return "Ticket queue: empty."
    overdue = [t for t in pending if is_overdue(t)]
    rest = [t for t in pending if not is_overdue(t)]
    actionable = [t for t in rest if t["status"] != "blocked"]
    blocked = [t for t in rest if t["status"] == "blocked"]
    top_next = actionable[:WELCOME_TOP]
    top_blocked = blocked[: WELCOME_TOP - len(top_next)]

    blocked_total = sum(1 for t in pending if t["status"] == "blocked")
    header = f"Ticket queue, {today()}: {len(pending)} open, {blocked_total} blocked"
    lines = [paint(header, BOLD, use_color)]
    if overdue:
        lines += section("OVERDUE", overdue, use_color)
    if top_next:
        lines += section("NEXT", top_next, use_color)
    if top_blocked:
        lines += section("BLOCKED", top_blocked, use_color)
    hidden = len(rest) - len(top_next) - len(top_blocked)
    if hidden > 0:
        lines.append(f"  + {hidden} more (tickets.py list)")
    return "\n".join(lines)


def cmd_show(args):
    """The welcome screen as text, for the ticket-list skill and the terminal."""
    print(welcome_text(load_queue(), wants_color(args)))


def cmd_board(args):
    """Rewrite the board on request, e.g. after a view was deleted or damaged.
    Every other write already rewrites it; this needs no lock, since it
    only reads the queue."""
    write_board(load_queue())
    print(
        "Written: "
        + ", ".join(
            str(path.relative_to(VAULT))
            for path in (BOARD_FILE, DETAILS_FILE, HISTORY_FILE)
        )
    )


def hook_output(event, shown_text, context_text):
    """JSON a hook prints: systemMessage for the owner, additionalContext for Claude."""
    return json.dumps(
        {
            "systemMessage": shown_text,
            "hookSpecificOutput": {
                "hookEventName": event,
                "additionalContext": context_text,
            },
        }
    )


def read_session_id():
    """The session id from the hook's stdin JSON; None when run by hand."""
    if sys.stdin.isatty():
        return None
    try:
        return json.load(sys.stdin).get("session_id")
    except (json.JSONDecodeError, AttributeError):
        return None


@contextlib.contextmanager
def queue_lock():
    """The same lock LockedQueue takes, for writers of the seen file."""
    with open(LOCK_FILE, "w") as lock_handle:
        fcntl.flock(lock_handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_handle, fcntl.LOCK_UN)


def snapshot(data):
    """What a session needs to notice a change: status, priority, title."""
    return {
        str(t["id"]): {
            "status": t["status"],
            "priority": t["priority"],
            "title": t["title"],
        }
        for t in data["tickets"]
    }


def load_seen():
    if not SEEN_FILE.exists():
        return {}
    try:
        with open(SEEN_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError:
        return {}  # a damaged file only costs one round of change reports


def record_seen(session_id, snap):
    """Store this session's view and drop sessions older than SEEN_MAX_DAYS."""
    cutoff = (today() - datetime.timedelta(days=SEEN_MAX_DAYS)).isoformat()
    with queue_lock():
        seen = {
            sid: entry
            for sid, entry in load_seen().items()
            if entry.get("seen", "") >= cutoff
        }
        seen[session_id] = {"seen": today().isoformat(), "tickets": snap}
        fd, tmp_path = tempfile.mkstemp(dir=SEEN_FILE.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(seen, handle)
        os.replace(tmp_path, SEEN_FILE)


def describe_changes(old, new):
    """One line per change between two snapshots, in id order.

    Titles are cut to SYNC_TITLE_MAX: the report also reaches the session
    that made the change, which only needs to recognise the ticket.
    """
    changes = []
    for tid in sorted(set(old) | set(new), key=int):
        before, after = old.get(tid), new.get(tid)
        if before is None:
            if after["status"] not in CLOSED_STATUSES:
                title = shorten(after["title"], SYNC_TITLE_MAX)
                changes.append(f"#{tid} added [{after['priority']}] {title}")
        elif after is None:
            if before["status"] not in CLOSED_STATUSES:  # pruning closed is no news
                title = shorten(before["title"], SYNC_TITLE_MAX)
                changes.append(f"#{tid} removed: {title}")
        else:
            title = shorten(after["title"], SYNC_TITLE_MAX)
            if before["status"] != after["status"]:
                changes.append(
                    f"#{tid} {before['status']} -> {after['status']}: {title}"
                )
            if before["priority"] != after["priority"]:
                changes.append(
                    f"#{tid} priority {before['priority']} -> {after['priority']}"
                )
            if before["title"] != after["title"]:
                changes.append(f"#{tid} renamed: {title}")
    return changes


def cmd_welcome(args):
    # The hook must never break session start, so errors become the message.
    session_id = read_session_id()
    try:
        data = load_queue()
        shown_text = welcome_text(data, HOOK_COLOR)
        context_text = welcome_text(data)  # Claude reads it plain
        if session_id:
            record_seen(session_id, snapshot(data))
    except (QueueError, yaml.YAMLError, OSError) as error:
        shown_text = context_text = f"Ticket queue unreadable: {error}"
    print(hook_output("SessionStart", shown_text, context_text))


def cmd_sync(args):
    """UserPromptSubmit hook: report queue changes since this session last
    looked, so a long session never works from a stale list. Silent (no
    output, no tokens) when nothing changed or anything goes wrong."""
    session_id = read_session_id()
    if not session_id:
        return
    try:
        current = snapshot(load_queue())
        previous = load_seen().get(session_id, {}).get("tickets")
        if previous is None:
            record_seen(session_id, current)  # first look: nothing to compare
            return
        changes = describe_changes(previous, current)
        if not changes:
            return
        record_seen(session_id, current)
    except (QueueError, yaml.YAMLError, OSError):
        return  # the welcome screen already reports an unreadable queue
    text = "Ticket queue changed:\n" + "\n".join("  " + c for c in changes)
    print(hook_output("UserPromptSubmit", text, text))


def build_parser():
    parser = argparse.ArgumentParser(description="Vault ticket queue.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="open tickets, sorted")
    p.add_argument("--all", action="store_true", help="include closed tickets")
    p.add_argument("--color", action="store_true", help="colour even when piped")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("add", help="add a ticket")
    p.add_argument("title")
    p.add_argument("--priority", choices=PRIORITIES, default="medium")
    p.add_argument("--deadline", help="YYYY-MM-DD")
    p.add_argument("--ref", help="file with the details, e.g. a memory")
    p.add_argument("--notes")
    p.add_argument("--force", action="store_true", help="skip the duplicate check")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("claim", help="take an open ticket")
    p.add_argument("id", type=int)
    p.add_argument("--owner", required=True, help="who works on it")
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("done", help="mark finished")
    p.add_argument("id", type=int)
    p.add_argument("--notes", help="closing remark; replaces the working notes")
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("cancel", help="drop a ticket without doing it")
    p.add_argument("id", type=int)
    p.add_argument("--notes", help="closing remark; replaces the working notes")
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("block", help="mark blocked, with the reason")
    p.add_argument("id", type=int)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_block)

    p = sub.add_parser("reopen", help="back to open (stale claim, unblock)")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_reopen)

    p = sub.add_parser("set", help="change one field")
    p.add_argument("id", type=int)
    p.add_argument("field", help=", ".join(EDITABLE_FIELDS))
    p.add_argument("value", help="new value, or 'none' to clear")
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("prune", help="delete tickets closed more than --days ago")
    p.add_argument("--days", type=int, default=PRUNE_DAYS)
    p.set_defaults(func=cmd_prune)

    p = sub.add_parser("show", help="the welcome screen as text")
    p.add_argument("--color", action="store_true", help="colour even when piped")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("board", help="rewrite the Kanban board from the queue")
    p.set_defaults(func=cmd_board)

    p = sub.add_parser("welcome", help="JSON for the SessionStart hook")
    p.set_defaults(func=cmd_welcome)

    p = sub.add_parser("sync", help="JSON for the UserPromptSubmit hook")
    p.set_defaults(func=cmd_sync)
    return parser


def main():
    args = build_parser().parse_args()
    try:
        args.func(args)
    except (QueueError, yaml.YAMLError) as error:
        # A malformed tickets.yaml is a user-fixable problem, not a crash.
        print(f"tickets: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
