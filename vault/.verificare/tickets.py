"""Ticket queue of Claude's own tasks in the vault (never faculty work), shared by every
session and agent.

The queue lives in .claude/tickets.yaml (tracked by git). This script is the
only writer: it takes a lock, so two parallel sessions can't claim the same
ticket or overwrite each other's changes. Reading the YAML by hand is fine;
it is changed only through this script.

Two of its commands are Claude Code hooks (.claude/settings.json). A hook
that fails says why in one line on stderr and exits 1, which Claude Code
shows without stopping the session or the prompt:

Hook welcome: SessionStart (no matcher)
Blocks: nothing
On failure: allow, a broken queue must not stop a session from starting
Timeout: 10 s
Self-test: .verificare/hooks_selftest.py
Needed because: the queue replaced the reminder memories on 2026-11-11
  (session log), so a session has to be shown what is open

Hook sync: UserPromptSubmit (no matcher)
Blocks: nothing
On failure: allow, exit 2 would reject the prompt the owner just typed
Timeout: 10 s
Self-test: .verificare/hooks_selftest.py
Needed because: sessions run in parallel on one queue; on 2026-11-11 one of
  them added a duplicate and the wrong ticket was closed (session log)

Usage (run with the vault venv, it has PyYAML):
    ~/.local/share/vault-verify/bin/python .verificare/tickets.py list
    tickets.py add "Rewrite gen_net.py" --priority high --deadline 2026-11-20 \
        --ref .claude/memory/git-object-gap.md --notes "wave 3"
    tickets.py add "Draw the figures" --parent 4   # subticket 4.1, then 4.2 ...
    tickets.py claim 4 --owner "session 2026-11-11 transcription"
    tickets.py done 4              # clears the working notes; --notes "..."
                                   # leaves a closing remark instead
    tickets.py cancel 6            # dropped without being done (--notes too);
                                   # a parent needs --with-children
    tickets.py block 5 --reason "waiting for the owner's go"
    tickets.py reopen 5            # back to open, owner and reason cleared
    tickets.py set 5 priority low  # change one field: title, priority,
                                 # deadline (YYYY-MM-DD or none), ref, notes
    tickets.py set 5 notes "..."   # replaces the old notes: repeat what holds
    tickets.py move 5 6 --parent 4 # existing tickets become subtickets of 4;
                                   # --parent none: top-level again
    tickets.py list --all          # include done and cancelled tickets
    tickets.py prune --days 14     # delete tickets closed more than 14 days ago,
                                   # after archiving each as one line
    tickets.py show                # the welcome screen as text
    tickets.py views               # rewrite the two view notes by hand
    tickets.py welcome             # JSON for the SessionStart hook
    tickets.py sync                # UserPromptSubmit hook: changes since
                                   # this session last looked, else silent

add refuses a title too close to an open ticket's (--force overrides; with
--parent N the other subtickets of N are not compared) and, like set, a
title over 80 characters (the detail belongs in --notes).
done, cancel and block refuse a ticket that is already closed (reopen first).
A claim older than 2 days is marked stale in list and show.

list and show colour the output (faint red/yellow/green = high/medium/low)
only in a real terminal; --color forces it, NO_COLOR turns it off.

Subtickets (decisions 0051, 0052; specs/ticket-subtickets-spec.md): a
ticket split into parts gets them with add --parent N, numbered N.1, N.2 ...
(never reused, one level only); every command takes N.k. They start with
the parent's priority and deadline, and a claimed parent hands its claim to
its first subticket. While a parent has open subtickets it cannot be
claimed, blocked or closed by hand, and cancel needs --with-children. When
the last one closes and at least one was done, the parent closes as done
by itself; when all were cancelled it stays open. Reopening a subticket
reopens a closed parent and takes over the claim of a claimed one; prune
removes a group only with its parent.

move puts open tickets under another parent, or at the top level with
--parent none. Each gets a new id, printed as "Moved #5 to #4.1", and keeps
its other fields; the old id stays in former_ids and is never reused, and a
command given an old id refuses and names the current one. All the tickets
move or none does. A claimed target hands its claim to the first moved
ticket that is open; with none open (all claimed or blocked) that claim is
dropped, and move says so. A parent left with only closed subtickets closes
by the rule above; one left with none is an ordinary ticket again. prune
keeps a moved ticket as long as the parent it left is in the queue, because
former_ids is the only record that its old number is taken.

The welcome hook shows a parent alone with its "k/n done", one slot of the
top 10; show, list and the views put its subtickets under it, indented.

Ticket fields: id (an integer, or the string "N.k" for a subticket), title,
priority (high|medium|low), status
(open|claimed|blocked|done|cancelled), deadline, owner, claimed (the date of
the claim), blocked_reason, ref (a file with the details, usually a memory),
notes, added, closed, former_ids (the ids it had before each move, oldest
first).

Every command that changes the queue also rewrites two read-only notes in
setup/tickets/: ticket-details.md holds every open ticket in full, and
ticket-history.md holds the done and cancelled tickets. Tickets are followed
in chat (show, and the welcome and sync hooks) and changed only here; the
Obsidian Kanban board was removed on 2026-12-11 (ticket #151).

prune keeps the queue small: the YAML and the history hold only open tickets
and those closed in the last PRUNE_DAYS days; a moved ticket stays until the
parent it left is pruned too, so its old number is not given out again.
Before deleting a ticket it
appends one line to setup/tickets/archive/YYYY-MM.md (the month it closed):
"- Ticket N · status YYYY-MM-DD · title", for a moved ticket with
"formerly Ticket M · " before the title. An old ticket is found with
`grep -rh "Ticket N " setup/tickets/archive/`, never by reading the archive
or git history whole.

Reads and writes: .claude/tickets.yaml; the two views in setup/tickets/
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
import re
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
# Columns of a ticket line: "#" and a 3-digit id, then the priority word.
ID_WIDTH = 4
PRIORITY_WIDTH = 6
SUBTICKET_INDENT = "  "  # a subticket line, under its parent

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
DEFAULT_PRIORITY = "medium"  # for a ticket; a subticket takes its parent's

# "123.4": subticket 4 of ticket 123 (decision 0051).
SUBTICKET_ID = re.compile(r"^(\d+)\.(\d+)$")
# The closing note of a parent closed by its last subticket (decision 0052).
AUTO_CLOSE_NOTE = "all subtickets closed"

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
    "former_ids",
]

# The free-text fields: a number or a list there breaks the printed views
TEXT_FIELDS = ["title", "owner", "blocked_reason", "ref", "notes"]

WELCOME_TOP = 10  # tickets shown after the overdue ones

DETAILS_FILE = VAULT / "setup" / "tickets" / "ticket-details.md"
HISTORY_FILE = VAULT / "setup" / "tickets" / "ticket-history.md"
HISTORY_SECTIONS = [("Done", "done"), ("Cancelled", "cancelled")]
PRUNE_DAYS = 14  # prune's default; the history note names it
# One file per month of closing date, one line per pruned ticket: small enough
# that a grep for "Ticket N " finds an old ticket without reading git history.
ARCHIVE_DIR = VAULT / "setup" / "tickets" / "archive"
FILE_HEADER = """\
# Ticket queue of Claude's own tasks; never faculty work (vault CLAUDE.md, Ticket queue).
# Written by .verificare/tickets.py; run it rather than editing by hand
# while sessions are open. Fields and commands: the script's docstring.
"""


class QueueError(Exception):
    """A problem the user must fix: bad input or a malformed queue file."""


def today():
    return datetime.date.today()


def parse_date(value, where):
    """Accept a date from YAML (already a date) or a YYYY-MM-DD string."""
    if value is None:
        return None
    # A datetime is a date too, but the two cannot be compared
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise QueueError(f"{where}: '{value}' is not a YYYY-MM-DD date")


def validate_ticket(ticket):
    """Check one ticket's fields; dates are normalised to date objects."""
    if not isinstance(ticket, dict):
        raise QueueError(f"{QUEUE_FILE.name}: {ticket!r} is not a ticket")
    where = f"ticket {ticket.get('id', '?')}"
    for field in ("id", "title", "priority", "status"):
        # An empty value is dropped on save, so the next load would fail.
        if ticket.get(field) is None:
            raise QueueError(f"{where}: missing '{field}'")
    for field in TEXT_FIELDS:
        if not isinstance(ticket.get(field, ""), (str, type(None))):
            raise QueueError(f"{where}: {field} must be text (quote it)")
    if ticket["priority"] not in PRIORITIES:
        raise QueueError(f"{where}: priority must be one of {PRIORITIES}")
    if ticket["status"] not in STATUSES:
        raise QueueError(f"{where}: status must be one of {STATUSES}")
    ticket["id"] = parse_id(ticket["id"])
    for field in ("deadline", "claimed", "added", "closed"):
        ticket[field] = parse_date(ticket.get(field), f"{where} {field}")
    if ticket.get("former_ids") is not None:
        ticket["former_ids"] = parse_former_ids(ticket["former_ids"], where)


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
    try:
        with open(QUEUE_FILE, encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
    except (yaml.YAMLError, ValueError) as error:  # ValueError: not UTF-8, bad date
        reason = " ".join(str(error).split())
        raise QueueError(f"{QUEUE_FILE.name}: {reason}") from error
    if not isinstance(data, dict):
        raise QueueError(f"{QUEUE_FILE.name}: top level must be a mapping")
    # A mistyped key (e.g. 'ticket:' after a hand edit) would otherwise read
    # as an empty queue and the next save would drop every ticket.
    unknown_keys = set(data) - {"next_id", "tickets"}
    if unknown_keys:
        # A YAML key can be a number or empty, and those do not sort with text
        shown = sorted(map(str, unknown_keys))
        raise QueueError(f"{QUEUE_FILE.name}: unknown keys {shown}")
    data.setdefault("next_id", 1)
    data.setdefault("tickets", [])
    if type(data["next_id"]) is not int:
        raise QueueError(f"{QUEUE_FILE.name}: next_id must be a number")
    if not isinstance(data["tickets"], list):
        raise QueueError(f"{QUEUE_FILE.name}: tickets must be a list")
    for ticket in data["tickets"]:
        validate_ticket(ticket)
    validate_links(data)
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
                write_views_safely(self.data)
        finally:
            fcntl.flock(self.lock_handle, fcntl.LOCK_UN)
            self.lock_handle.close()
        return False


def refuse_former_id(data, ticket_id):
    """A moved ticket's old id names the new one instead of acting on it:
    the caller may be working from a stale list."""
    for ticket in data["tickets"]:
        if ticket_id in (ticket.get("former_ids") or []):
            raise QueueError(f"#{ticket_id} moved to #{ticket['id']}")


def find_ticket(data, ticket_id):
    for ticket in data["tickets"]:
        if ticket["id"] == ticket_id:
            return ticket
    refuse_former_id(data, ticket_id)
    raise QueueError(f"no ticket with id {ticket_id}")


# ---- Subtickets -----------------------------------------------------------
#
# A subticket's only id is "N.k": parent N, index k (decision 0051,
# specs/ticket-subtickets-spec.md). Top-level ids stay integers; "N.k" is a
# string, since YAML would read an unquoted 150.1 as a float (150.10 would
# become 150.1). One level only: a subticket is never a parent.


def parse_id(value):
    """A ticket id from the command line or the YAML: 37 or '123.4'.
    Returns an int for a ticket, a normalised 'N.k' string for a subticket."""
    if isinstance(value, bool) or isinstance(value, float):
        raise QueueError(f"id {value!r} must be an integer or a quoted 'N.k'")
    if isinstance(value, int):
        return value
    text = str(value).strip().lstrip("#")
    if text.isdigit():
        return int(text)
    match = SUBTICKET_ID.match(text)
    if not match:
        raise QueueError(f"'{value}' is not a ticket id (37, or 123.4 for a subticket)")
    return f"{int(match[1])}.{int(match[2])}"


def parse_former_ids(value, where):
    """The ids a ticket had before it was moved, normalised like its id."""
    if not isinstance(value, list):
        raise QueueError(f"{where}: former_ids must be a list of ticket ids")
    try:
        return [parse_id(former_id) for former_id in value]
    except (QueueError, ValueError) as error:  # ValueError: a digit such as '²'
        reason = " ".join(str(error).split())
        raise QueueError(f"{where}: former_ids: {reason}") from error


def cli_id(text):
    """parse_id for argparse, which reports only its own error types."""
    try:
        return parse_id(text)
    except QueueError as error:
        raise argparse.ArgumentTypeError(str(error))


def cli_parent(text):
    """move's --parent: a ticket id, or None for 'none' (the top level)."""
    return None if text.lower() == "none" else cli_id(text)


def id_parts(ticket_id):
    """(parent number, index) for sorting: 123 -> (123, 0), '123.4' -> (123, 4),
    so subtickets sort right after their parent and in creation order."""
    if isinstance(ticket_id, int):
        return (ticket_id, 0)
    number, index = ticket_id.split(".")
    return (int(number), int(index))


def parent_number(ticket_id):
    """The parent's id of a subticket, None for a top-level ticket."""
    if isinstance(ticket_id, int):
        return None
    return id_parts(ticket_id)[0]


def subtickets_of(data, parent):
    """The parent's subtickets, in index order."""
    found = [t for t in data["tickets"] if parent_number(t["id"]) == parent["id"]]
    return sorted(found, key=lambda t: id_parts(t["id"]))


def open_subtickets_of(data, parent):
    return [t for t in subtickets_of(data, parent) if not is_closed(t)]


def id_list(tickets):
    return ", ".join(f"#{t['id']}" for t in tickets)


def validate_links(data):
    """Every subticket's parent is in the queue: prune removes a group whole,
    so a missing parent means a hand edit went wrong."""
    top_ids = {t["id"] for t in data["tickets"] if isinstance(t["id"], int)}
    for ticket in data["tickets"]:
        number = parent_number(ticket["id"])
        if number is not None and number not in top_ids:
            raise QueueError(f"subticket {ticket['id']}: no parent ticket {number}")


def next_subticket_id(data, parent):
    """Indexes count from 1 and are never reused (grill Q8): one past the
    highest index the parent has had. A subticket leaves the queue only
    with its parent (prune), and one that moved away keeps its old id in
    former_ids (see without_needed_records), so the highest is still there."""
    used_ids = [t["id"] for t in subtickets_of(data, parent)]
    for ticket in data["tickets"]:
        for former_id in ticket.get("former_ids") or []:
            if parent_number(former_id) == parent["id"]:
                used_ids.append(former_id)
    indexes = [id_parts(used_id)[1] for used_id in used_ids]
    return f"{parent['id']}.{max(indexes, default=0) + 1}"


def close_parent_if_finished(data, ticket):
    """After a subticket closes: close its parent as done when none is left
    open and at least one was done (decision 0052). When every subticket
    was cancelled the parent stays open: whether it is done is the owner's call.
    Returns the line to print, or None."""
    number = parent_number(ticket["id"])
    if number is None:
        return None
    parent = find_ticket(data, number)
    if is_closed(parent) or open_subtickets_of(data, parent):
        return None
    if any(t["status"] == "done" for t in subtickets_of(data, parent)):
        close_ticket(parent, "done", AUTO_CLOSE_NOTE)
        return f"Done #{number}: {AUTO_CLOSE_NOTE}"
    return (
        f"#{number}: every subticket was cancelled; it stays open (done or cancel it)"
    )


def sort_key(ticket):
    """Priority first, then the nearest deadline, then the oldest ticket."""
    deadline = ticket["deadline"] or datetime.date.max
    return (PRIORITIES.index(ticket["priority"]), deadline, id_parts(ticket["id"]))


def is_stale_claim(ticket):
    """True for a claim older than STALE_CLAIM_DAYS. Claims made before the
    'claimed' field existed have no date and never count."""
    claimed_on = ticket.get("claimed")
    if ticket["status"] != "claimed" or not claimed_on:
        return False
    return (today() - claimed_on).days > STALE_CLAIM_DAYS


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


def index_subtickets(data):
    """Parent id -> its subtickets in index order, built once per view so a
    display never rescans the queue for every parent."""
    index = {}
    for ticket in data["tickets"]:
        number = parent_number(ticket["id"])
        if number is not None:
            index.setdefault(number, []).append(ticket)
    for children in index.values():
        children.sort(key=lambda t: id_parts(t["id"]))
    return index


def progress(children):
    """'k/n done' of a parent; cancelled subtickets count in neither number,
    since they were dropped, not left undone."""
    counted = [t for t in children if t["status"] != "cancelled"]
    done = sum(1 for t in counted if t["status"] == "done")
    return f"{done}/{len(counted)} done"


def format_ticket(ticket, use_color=False, children=(), indent=""):
    """Two lines at most: the ticket, then its details dimmed. A parent's
    head ends with its progress, and its details count blocked subtickets.

    #9   high    No permission mode  (due 2026-11-20)
                 blocked: waiting for the owner | ref: .claude/memory/x.md
    """
    id_text = f"#{ticket['id']}"
    head = f"{indent}{id_text:<{ID_WIDTH}} {ticket['priority']:<6} {ticket['title']}"
    if ticket["deadline"]:
        late_days = (today() - ticket["deadline"]).days
        if late_days > 0 and not is_closed(ticket):
            head += f"  (due {ticket['deadline']}, {late_days} d late)"
        else:
            head += f"  (due {ticket['deadline']})"
    if children:
        head += f"  ({progress(children)})"
    lines = [paint(head, PRIORITY_STYLE[ticket["priority"]], use_color)]

    details = []
    blocked_children = sum(1 for t in children if t["status"] == "blocked")
    if blocked_children:
        details.append(f"{blocked_children} blocked")
    # The welcome screen hides subtickets, so their stale claims show here.
    stale_children = sum(1 for t in children if is_stale_claim(t))
    if stale_children:
        details.append(f"{stale_children} stale claim(s)")
    if ticket["status"] == "claimed":
        claim = f"claimed by {ticket.get('owner') or '?'}"
        if is_stale_claim(ticket):
            claim += (
                f" since {ticket['claimed']}, stale? (reopen if that session ended)"
            )
        details.append(claim)
    elif ticket["status"] == "blocked":
        reason = ticket.get("blocked_reason") or "no reason given"
        details.append(f"blocked: {reason}")
    elif is_closed(ticket):
        details.append(f"{ticket['status']} {ticket.get('closed')}")
    if ticket.get("ref"):
        details.append(f"ref: {ticket['ref']}")
    if details:
        # Under the title: the line's indent, the id column, the priority.
        width = len(indent) + max(ID_WIDTH, len(id_text)) + 1 + PRIORITY_WIDTH + 1
        lines.append(paint(" " * width + " | ".join(details), DIM, use_color))
    return lines


def group_lines(ticket, children, use_color, include_closed=False):
    """A ticket's lines, then its subtickets a little indented under it
    (the owner, grill round 1): the open ones, or all with include_closed."""
    lines = format_ticket(ticket, use_color, children)
    for child in children:
        if include_closed or not is_closed(child):
            lines += format_ticket(child, use_color, indent=SUBTICKET_INDENT)
    return lines


def open_tickets(data):
    return sorted((t for t in data["tickets"] if not is_closed(t)), key=sort_key)


def open_top_tickets(data):
    """Open tickets that are not subtickets: what welcome and the top 10 count."""
    return [t for t in open_tickets(data) if parent_number(t["id"]) is None]


# ---- Views ----------------------------------------------------------------
#
# Two read-only notes in setup/tickets/. They are never read back: tickets.yaml stays the only source.


def escape_text(text):
    """Make free text safe in a note: a '#' would become a tag, and a
    newline would break the entry."""
    return " ".join(str(text).split()).replace("#", "\\#")


def ref_link(ref):
    """A ref as a link Obsidian can open. Obsidian does not index dot
    folders (.claude/, .verificare/), so those stay as plain code."""
    if ref.startswith("."):
        return f"`{ref}`"
    target = ref[:-3] if ref.endswith(".md") else ref
    return f"[[{target}]]"


def entry_heading(ticket):
    """'Ticket 37': plain words, so a link can name the heading exactly
    (a heading starting with an escaped # cannot be linked)."""
    return f"Ticket {ticket['id']}"


def former_text(ticket):
    """'formerly Ticket 181 and Ticket 182.3' for a moved ticket, else ''. The
    words match the headings and the archive's "Ticket N " search."""
    former_ids = ticket.get("former_ids") or []
    if not former_ids:
        return ""
    return "formerly " + " and ".join(f"Ticket {i}" for i in former_ids)


def ticket_entry(ticket, heading="###", children=()):
    """One ticket in a note: a heading, the title, its facts as short lines
    (a single newline is a line break in Obsidian), the notes as a paragraph.
    A parent's facts end with its progress."""
    if is_closed(ticket):
        state = f"{ticket['status'].capitalize()} {ticket.get('closed')}"
    elif ticket["status"] == "claimed":
        state = f"Claimed by {escape_text(ticket.get('owner') or '?')}"
        if ticket.get("claimed"):
            state += f" on {ticket['claimed']}"
    elif ticket["status"] == "blocked":
        reason = ticket.get("blocked_reason") or "no reason given"
        state = f"Blocked: {escape_text(reason)}"
    else:
        state = "Open"
    facts = [state, f"priority {ticket['priority']}"]
    if ticket.get("added"):
        facts.append(f"added {ticket['added']}")
    if ticket["deadline"]:
        facts.append(f"due {ticket['deadline']}")
    if children:
        facts.append(f"subtickets {progress(children)}")
    if former_text(ticket):
        facts.append(former_text(ticket))

    lines = [f"{heading} {entry_heading(ticket)}", ""]
    lines.append(f"**{escape_text(ticket['title'])}**")
    lines.append(", ".join(facts) + ".")
    if ticket.get("ref"):
        lines.append(f"Ref: {ref_link(ticket['ref'])}")
    if ticket.get("notes"):
        lines += ["", escape_text(ticket["notes"])]
    lines.append("")
    return lines


def details_text(data):
    """The details note: every open ticket in full, in queue order."""
    lines = ["---", "tags:", "  - setup", "---", "", "# Ticket details", ""]
    lines.append(
        "Every open ticket in full, in queue order. A read-only "
        "view: `.verificare/tickets.py` rewrites it after every change."
    )
    lines.append("")
    children_by_parent = index_subtickets(data)
    tops = open_top_tickets(data)
    for ticket in tops:
        children = children_by_parent.get(ticket["id"], [])
        lines += ticket_entry(ticket, heading="##", children=children)
        # Its open subtickets one level down (grill Q16).
        for child in children:
            if not is_closed(child):
                lines += ticket_entry(child, heading="###")
    if not tops:
        lines += ["No open tickets.", ""]
    return "\n".join(lines)


def history_text(data):
    """The history note: closed tickets by outcome, newest first."""
    lines = ["---", "tags:", "  - setup", "---", "", "# Ticket history", ""]
    lines.append(
        "Closed tickets, newest first. A read-only view: `.verificare/tickets.py` "
        f"rewrites it after every change, and `prune` moves tickets closed more "
        f"than {PRUNE_DAYS} days ago to one line each in `setup/tickets/archive/`; "
        f"a moved ticket stays until the parent it left goes too. "
        f"Open work is in [[{DETAILS_FILE.stem}|the ticket details]]."
    )
    lines.append("")
    children_by_parent = index_subtickets(data)
    closed_ids = {t["id"] for t in data["tickets"] if is_closed(t)}

    def nested(ticket):
        """A subticket shown under its closed parent, not on its own."""
        return parent_number(ticket["id"]) in closed_ids

    for section_title, status in HISTORY_SECTIONS:
        closed = [t for t in data["tickets"] if t["status"] == status and not nested(t)]
        closed.sort(
            key=lambda t: (t.get("closed") or datetime.date.min, id_parts(t["id"])),
            reverse=True,
        )
        lines += [f"## {section_title}", ""]
        if not closed:
            lines += ["None.", ""]
        for ticket in closed:
            children = children_by_parent.get(ticket["id"], [])
            lines += ticket_entry(ticket, children=children)
            # A closed parent keeps its subtickets one level down (grill Q16),
            # whatever their own outcome.
            for child in children:
                lines += ticket_entry(child, heading="####")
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


def write_views(data):
    """Write both views of the queue: the details note and the history note."""
    write_atomically(DETAILS_FILE, details_text(data))
    write_atomically(HISTORY_FILE, history_text(data))


def write_views_safely(data):
    """The views are only views: failing to write them must never fail the
    ticket change that triggered it, so the error is reported and dropped."""
    try:
        write_views(data)
    except OSError as error:
        print(f"tickets: views not written: {error}", file=sys.stderr)


# ---- commands -------------------------------------------------------------


def cmd_list(args):
    use_color = wants_color(args)
    data = load_queue()
    children_by_parent = index_subtickets(data)
    if args.all:
        tops = [t for t in data["tickets"] if parent_number(t["id"]) is None]
        tops.sort(key=sort_key)
    else:
        tops = open_top_tickets(data)
    total = 0
    for ticket in tops:
        children = children_by_parent.get(ticket["id"], [])
        shown_children = (
            children if args.all else [c for c in children if not is_closed(c)]
        )
        total += 1 + len(shown_children)
        print("\n".join(group_lines(ticket, children, use_color, args.all)))
    print(f"Total: {total} ticket(s)")


def normalize_title(title):
    """Lowercase, letters and digits only, so punctuation never hides a match."""
    words = "".join(c if c.isalnum() else " " for c in title.lower()).split()
    return " ".join(words)


def find_duplicate(data, title, parent=None):
    """The open ticket whose title is closest to this one, if close enough.
    For a new subticket of parent, its siblings are skipped: parts of one
    split have alike titles by design ("batch A", "batch B"; grill memory
    config-reviewer-checks-grill.md, Q13). The parent itself still counts."""
    wanted = normalize_title(title)
    best, best_ratio = None, 0.0
    for ticket in data["tickets"]:
        if is_closed(ticket):
            continue
        if parent is not None and parent_number(ticket["id"]) == parent["id"]:
            continue
        ratio = difflib.SequenceMatcher(
            None, wanted, normalize_title(ticket["title"])
        ).ratio()
        if ratio > best_ratio:
            best, best_ratio = ticket, ratio
    return best if best_ratio >= DUPLICATE_RATIO else None


def find_parent_for_add(data, parent_id):
    """The ticket a new subticket goes under: a top-level ticket (one level
    only, grill Q2) that is still open."""
    refuse_former_id(data, parent_id)
    if parent_number(parent_id) is not None:
        raise QueueError(
            f"#{parent_id} is a subticket; a subticket cannot have its own"
        )
    parent = find_ticket(data, parent_id)
    require_not_closed(parent, "add a subticket to")
    return parent


def move_claim(parent, ticket):
    """A claimed ticket being split hands its claim to the new subticket and
    becomes an open container (grill Q10): one owner per piece of work."""
    ticket["status"] = "claimed"
    ticket["owner"] = parent.get("owner")
    ticket["claimed"] = parent.get("claimed")
    parent["status"] = "open"
    parent["owner"] = None
    parent["claimed"] = None


def cmd_add(args):
    check_title(args.title)
    deadline = parse_date(args.deadline, "--deadline")
    with LockedQueue() as data:
        parent = None
        if args.parent is not None:
            parent = find_parent_for_add(data, args.parent)
        duplicate = None if args.force else find_duplicate(data, args.title, parent)
        if duplicate:
            raise QueueError(
                f"looks like #{duplicate['id']} '{duplicate['title']}'; "
                "update that ticket (set ... notes replaces the old notes) or use --force"
            )
        if parent:
            # Priority and deadline come from the parent unless given (grill Q9).
            ticket_id = next_subticket_id(data, parent)
            priority = args.priority or parent["priority"]
            deadline = deadline or parent["deadline"]
        else:
            ticket_id = data["next_id"]
            priority = args.priority or DEFAULT_PRIORITY
            data["next_id"] += 1
        ticket = {
            "id": ticket_id,
            "title": args.title,
            "priority": priority,
            "status": "open",
            "deadline": deadline,
            "ref": args.ref,
            "notes": args.notes,
            "added": today(),
        }
        validate_ticket(ticket)
        claim_moved = parent is not None and parent["status"] == "claimed"
        if claim_moved:
            move_claim(parent, ticket)
        data["tickets"].append(ticket)
    message = f"Added #{ticket['id']}"
    if claim_moved:
        message += f", claimed by {ticket['owner']} (claim moved from #{parent['id']})"
    print(message)


def require_movable(data, ticket, parent):
    """Refuse a move that changes nothing or nests deeper than one level;
    parent is None for a move to the top level."""
    require_not_closed(ticket, "move")
    ticket_id = ticket["id"]
    if parent is None:
        if parent_number(ticket_id) is None:
            raise QueueError(f"#{ticket_id} is already a top-level ticket")
        return
    if ticket is parent:
        raise QueueError(f"#{ticket_id} cannot be moved under itself")
    if parent_number(ticket_id) == parent["id"]:
        raise QueueError(f"#{ticket_id} is already under #{parent['id']}")
    children = subtickets_of(data, ticket)
    if children:
        raise QueueError(
            f"#{ticket_id} has subtickets ({id_list(children)}); "
            "a subticket cannot have its own"
        )


def give_new_id(data, ticket, parent):
    """Renumber a ticket for its new place and keep the old id as a pointer."""
    former_ids = ticket.get("former_ids") or []
    ticket["former_ids"] = [*former_ids, ticket["id"]]
    if parent is None:
        ticket["id"] = data["next_id"]
        data["next_id"] += 1
    else:
        ticket["id"] = next_subticket_id(data, parent)


def hand_over_claim(parent, moved):
    """A claimed parent cannot stay claimed once it holds subtickets (grill
    Q10). Its claim goes to the first moved (or reopened) ticket that is
    open; a claimed or blocked one keeps its own state, so with no open one
    the claim is dropped. Returns the line to print, or None."""
    if parent is None or parent["status"] != "claimed":
        return None
    owner = parent.get("owner")
    for ticket in moved:
        if ticket["status"] == "open":
            move_claim(parent, ticket)
            return (
                f"#{ticket['id']} claimed by {owner} (claim moved from #{parent['id']})"
            )
    reopen_ticket(parent)
    return (
        f"#{parent['id']} back to open: the claim by {owner} is dropped, "
        "no moved ticket was open to take it"
    )


def cmd_move(args):
    """Every check runs before the first change, and an error skips the save:
    all the tickets move or none does."""
    with LockedQueue() as data:
        parent = None
        if args.parent is not None:
            parent = find_parent_for_add(data, args.parent)
        moved = [find_ticket(data, ticket_id) for ticket_id in args.ids]
        for ticket in moved:
            if args.ids.count(ticket["id"]) > 1:
                raise QueueError(f"#{ticket['id']} is given twice")
            require_movable(data, ticket, parent)

        lines = []
        for ticket in moved:
            give_new_id(data, ticket, parent)
            lines.append(f"Moved #{ticket['former_ids'][-1]} to #{ticket['id']}")
        lines.append(hand_over_claim(parent, moved))

        left_numbers = {parent_number(old_id) for old_id in args.ids} - {None}
        for number in sorted(left_numbers):
            remaining = subtickets_of(data, find_ticket(data, number))
            # With none left it is an ordinary ticket and stays open.
            if remaining:
                lines.append(close_parent_if_finished(data, remaining[0]))
    print("\n".join(line for line in lines if line))


def refuse_if_container(data, ticket, action):
    """A ticket with open subtickets does no work of its own (grill Q3):
    it is not claimed, blocked or closed by hand while they are open."""
    still_open = open_subtickets_of(data, ticket)
    if still_open:
        raise QueueError(
            f"#{ticket['id']} has open subtickets ({id_list(still_open)}); "
            f"{action} those instead"
        )


def cmd_claim(args):
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        refuse_if_container(data, ticket, "claim")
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
        ticket = find_ticket(data, args.id)
        # A parent is closed by its last subticket (decision 0052).
        refuse_if_container(data, ticket, "close")
        close_ticket(ticket, "done", args.notes)
        parent_line = close_parent_if_finished(data, ticket)
    print(f"Done #{args.id}")
    if parent_line:
        print(parent_line)


def cmd_cancel(args):
    """Dropped without being done; kept until prune, so the history is honest.
    A parent with open subtickets is cancelled only with --with-children,
    which cancels them too (grill Q5): a silent cascade could drop work."""
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        still_open = open_subtickets_of(data, ticket)
        if still_open and not args.with_children:
            raise QueueError(
                f"#{args.id} has open subtickets ({id_list(still_open)}); "
                "cancel them too with --with-children, or close them first"
            )
        for child in still_open:
            close_ticket(child, "cancelled", args.notes)
        close_ticket(ticket, "cancelled", args.notes)
        parent_line = close_parent_if_finished(data, ticket)
    print(
        f"Cancelled #{args.id}" + (f" and {id_list(still_open)}" if still_open else "")
    )
    if parent_line:
        print(parent_line)


def cmd_block(args):
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        refuse_if_container(data, ticket, "block")
        require_not_closed(ticket, "block")
        ticket["status"] = "blocked"
        # Its own field: the notes describe the job and must survive a block.
        ticket["blocked_reason"] = args.reason
    print(f"Blocked #{args.id}")


def reopen_ticket(ticket):
    ticket["status"] = "open"
    ticket["owner"] = None
    ticket["claimed"] = None
    ticket["blocked_reason"] = None
    ticket["closed"] = None


def cmd_reopen(args):
    """An open subticket under a closed parent would be pruned with it, so
    reopening a subticket reopens a closed parent too. A claimed parent
    hands its claim to the reopened subticket."""
    with LockedQueue() as data:
        ticket = find_ticket(data, args.id)
        reopen_ticket(ticket)
        number = parent_number(ticket["id"])
        parent = find_ticket(data, number) if number is not None else None
        parent_reopened = parent is not None and is_closed(parent)
        if parent_reopened:
            reopen_ticket(parent)
            if parent.get("notes") == AUTO_CLOSE_NOTE:
                parent["notes"] = None  # no longer true
        claim_line = hand_over_claim(parent, [ticket])
    print(
        f"Reopened #{args.id}"
        + (f" and its parent #{number}" if parent_reopened else "")
    )
    if claim_line:
        print(claim_line)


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
    vault treats a "#" stuck to text as an Obsidian tag. Former ids come
    before the title, so the search for "Ticket N " finds them too."""
    parts = [f"- Ticket {ticket['id']}", f"{ticket['status']} {ticket['closed']}"]
    if former_text(ticket):
        parts.append(former_text(ticket))
    parts.append(escape_text(ticket["title"]))
    return " · ".join(parts)


def archive_tickets(tickets):
    """Append each ticket's line to the archive file of the month it closed,
    creating the file with its frontmatter and title when it is new."""
    by_month = {}
    for ticket in sorted(tickets, key=lambda t: (t["closed"], id_parts(t["id"]))):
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


def without_needed_records(data, old_top):
    """The groups of old_top that prune may delete now. A ticket moved away
    from parent N holds the only record that its old number N.k is taken
    (next_subticket_id), so its group stays while N does. A group kept here
    can be the N of another one, hence the loop."""
    top_ids = {t["id"] for t in data["tickets"] if isinstance(t["id"], int)}
    left_parents = {}  # group -> the parents its tickets were moved away from
    for ticket in data["tickets"]:
        group = id_parts(ticket["id"])[0]
        for former_id in ticket.get("former_ids") or []:
            left_parents.setdefault(group, set()).add(parent_number(former_id))
    prunable = set(old_top)
    while True:
        staying = top_ids - prunable
        needed = {g for g in prunable if left_parents.get(g, set()) & staying}
        if not needed:
            return prunable
        prunable -= needed


def cmd_prune(args):
    cutoff = today() - datetime.timedelta(days=args.days)
    with LockedQueue() as data:

        def is_old(ticket):
            return is_closed(ticket) and ticket["closed"] and ticket["closed"] < cutoff

        # A group leaves whole, decided by its parent (grill Q17): a subticket
        # never outlives its parent, and an open one keeps the group.
        parents_with_open = {
            parent_number(t["id"]) for t in data["tickets"] if not is_closed(t)
        }
        old_top = {
            t["id"]
            for t in data["tickets"]
            if isinstance(t["id"], int)
            and is_old(t)
            and t["id"] not in parents_with_open
        }
        old_top = without_needed_records(data, old_top)
        old = [
            t
            for t in data["tickets"]
            if t["id"] in old_top or parent_number(t["id"]) in old_top
        ]
        old_ids = {t["id"] for t in old}
        # Archive first: if writing the archive fails, the queue keeps the tickets.
        archive_tickets(old)
        data["tickets"] = [t for t in data["tickets"] if t["id"] not in old_ids]
    print(f"Pruned {len(old)} ticket(s), archived in {ARCHIVE_DIR.relative_to(VAULT)}/")


def section(title, tickets, render):
    """A bold heading and its tickets, indented two spaces; render(ticket)
    gives a ticket's lines (with or without its subtickets)."""
    lines = [render.title(title)]
    for ticket in tickets:
        lines += ["  " + line for line in render(ticket)]
    return lines


class GroupRender:
    """How welcome_text draws one top-level ticket: its line with progress,
    and its open subtickets under it when with_subtickets is set."""

    def __init__(self, children_by_parent, use_color, with_subtickets):
        self.children_by_parent = children_by_parent
        self.use_color = use_color
        self.with_subtickets = with_subtickets

    def __call__(self, ticket):
        children = self.children_by_parent.get(ticket["id"], [])
        if self.with_subtickets:
            return group_lines(ticket, children, self.use_color)
        return format_ticket(ticket, self.use_color, children)

    def title(self, text):
        return paint(text, BOLD, self.use_color)


def welcome_text(data, use_color=False, with_subtickets=False):
    """The session-start summary: every overdue ticket, then the top 10.

    The top 10 lists work a session can start now (NEXT) before the
    tickets waiting on something (BLOCKED). It counts top-level tickets: a
    parent and its subtickets take one slot, ordered by the parent's
    priority (grill Q6, Q13). The welcome hook shows the parents only;
    show (the ticket-list skill) adds the subtickets under them.
    """
    pending = open_top_tickets(data)
    if not pending:
        return "Ticket queue: empty."
    children_by_parent = index_subtickets(data)

    def open_children(ticket):
        children = children_by_parent.get(ticket["id"], [])
        return [t for t in children if not is_closed(t)]

    def group_overdue(ticket):
        """A late subticket makes its group late: welcome hides it otherwise."""
        return is_overdue(ticket) or any(is_overdue(t) for t in open_children(ticket))

    def group_blocked(ticket):
        """A parent waits only when all its open subtickets wait (grill Q14)."""
        children = open_children(ticket)
        if children:
            return all(t["status"] == "blocked" for t in children)
        return ticket["status"] == "blocked"

    overdue = [t for t in pending if group_overdue(t)]
    rest = [t for t in pending if not group_overdue(t)]
    actionable = [t for t in rest if not group_blocked(t)]
    blocked = [t for t in rest if group_blocked(t)]
    top_next = actionable[:WELCOME_TOP]
    top_blocked = blocked[: WELCOME_TOP - len(top_next)]

    blocked_total = sum(1 for t in pending if group_blocked(t))
    header = f"Ticket queue, {today()}: {len(pending)} open, {blocked_total} blocked"
    lines = [paint(header, BOLD, use_color)]
    render = GroupRender(children_by_parent, use_color, with_subtickets)
    if overdue:
        lines += section("OVERDUE", overdue, render)
    if top_next:
        lines += section("NEXT", top_next, render)
    if top_blocked:
        lines += section("BLOCKED", top_blocked, render)
    hidden = len(rest) - len(top_next) - len(top_blocked)
    if hidden > 0:
        lines.append(f"  + {hidden} more (tickets.py list)")
    return "\n".join(lines)


def cmd_show(args):
    """The welcome screen with the subtickets, for the ticket-list skill and
    the terminal."""
    print(welcome_text(load_queue(), wants_color(args), with_subtickets=True))


def cmd_views(args):
    """Rewrite the views on request, e.g. after one was deleted or damaged.
    Every other write already rewrites them; this needs no lock, since it
    only reads the queue."""
    write_views(load_queue())
    print(
        "Written: "
        + ", ".join(
            str(path.relative_to(VAULT)) for path in (DETAILS_FILE, HISTORY_FILE)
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
    """The session id from the hook's stdin JSON; None when run by hand (a
    terminal or an empty stdin). Raises QueueError on any other input."""
    if sys.stdin.isatty():
        return None
    try:
        event_text = sys.stdin.read()
        if not event_text.strip():
            return None
        session_id = json.loads(event_text)["session_id"]
    except (ValueError, KeyError, TypeError):
        session_id = None
    if not session_id or not isinstance(session_id, str):
        raise QueueError("no session id in the hook input")
    return session_id


def exit_hook_failure(command, error):
    """End a hook run as its header states: one line on stderr, exit 1."""
    reason = " ".join(str(error).split())
    print(f"tickets.py {command}: {reason}", file=sys.stderr)
    sys.exit(1)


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
    """What a session needs to notice a change: status, priority, title, and
    the former ids, which tell a move from a removal plus an addition."""
    return {
        str(t["id"]): {
            "status": t["status"],
            "priority": t["priority"],
            "title": t["title"],
            "former_ids": [str(i) for i in t.get("former_ids") or []],
        }
        for t in data["tickets"]
    }


def is_seen_entry(entry):
    """True for what record_seen writes for one session. former_ids is not
    checked: older snapshots lack it, and it is read only from the current
    queue's snapshot, never from a stored one."""
    return (
        isinstance(entry, dict)
        and isinstance(entry.get("seen"), str)
        and isinstance(entry.get("tickets"), dict)
        and all(
            isinstance(ticket, dict)
            and all(
                isinstance(ticket.get(field), str)
                for field in ("status", "priority", "title")
            )
            for ticket in entry["tickets"].values()
        )
    )


def load_seen():
    """What each session last saw. A damaged file is deleted and reported
    once: it only costs one round of change reports."""
    if not SEEN_FILE.exists():
        return {}
    try:
        with open(SEEN_FILE, encoding="utf-8") as handle:
            seen = json.load(handle)
    except ValueError:  # not JSON, or not UTF-8
        seen = None
    if isinstance(seen, dict) and all(map(is_seen_entry, seen.values())):
        return seen
    SEEN_FILE.unlink(missing_ok=True)
    raise QueueError(
        f"{SEEN_FILE.name} was damaged and is deleted; changes since the last"
        " prompt are not reported"
    )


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
    # Snapshot keys are the ids as text; a parent is a key some "N.k" names.
    parents = {tid.split(".")[0] for tid in new if "." in tid}
    # Current id -> the id the old snapshot knew the ticket by.
    moved_from = {
        tid: former_id
        for tid, ticket in new.items()
        for former_id in ticket.get("former_ids", [])
        if former_id in old
    }
    shown_ids = (set(old) | set(new)) - set(moved_from.values())
    for tid in sorted(shown_ids, key=lambda t: id_parts(parse_id(t))):
        before, after = old.get(moved_from.get(tid, tid)), new.get(tid)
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
            if tid in moved_from:
                changes.append(f"#{moved_from[tid]} moved to #{tid}: {title}")
            auto_closed = tid in parents and after["status"] == "done"
            if before["status"] != after["status"] and auto_closed:
                # A parent is done only through its last subticket (0052).
                changes.append(f"#{tid} done: {AUTO_CLOSE_NOTE}: {title}")
            elif before["status"] != after["status"]:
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
    failure = None
    session_id = None
    try:
        session_id = read_session_id()
    except QueueError as error:
        failure = error  # the queue is still shown
    try:
        data = load_queue()
        shown_text = welcome_text(data, HOOK_COLOR)
        context_text = welcome_text(data)  # Claude reads it plain
    except (QueueError, OSError) as error:
        session_id = None  # nothing to record
        failure = error
        shown_text = context_text = "Ticket queue unreadable"
    if session_id:
        try:
            record_seen(session_id, snapshot(data))
        except (QueueError, OSError) as error:
            failure = error
    if failure:
        # Claude Code takes valid JSON with exit 1 for a success and hides
        # stderr, so the reason goes into the text as well
        shown_text += f"\nTicket hook problem: {failure}"
        context_text += f"\nTicket hook problem: {failure}"
    print(hook_output("SessionStart", shown_text, context_text))
    if failure:
        exit_hook_failure("welcome", failure)


def cmd_sync(args):
    """UserPromptSubmit hook: report queue changes since this session last
    looked, so a long session never works from a stale list. Silent (no
    output, no tokens) when nothing changed."""
    try:
        session_id = read_session_id()
        if not session_id:
            raise QueueError("no hook event on stdin")
        current = snapshot(load_queue())
        previous = load_seen().get(session_id, {}).get("tickets")
        if previous is None:
            record_seen(session_id, current)  # first look: nothing to compare
            return
        changes = describe_changes(previous, current)
        if not changes:
            return
        record_seen(session_id, current)
    except (QueueError, OSError) as error:
        exit_hook_failure("sync", error)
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
    p.add_argument(
        "--priority",
        choices=PRIORITIES,
        help=f"default {DEFAULT_PRIORITY}; a subticket's: its parent's",
    )
    p.add_argument("--deadline", help="YYYY-MM-DD; a subticket's default: its parent's")
    p.add_argument("--parent", type=cli_id, help="make it the next subticket N.k of N")
    p.add_argument("--ref", help="file with the details, e.g. a memory")
    p.add_argument("--notes")
    p.add_argument("--force", action="store_true", help="skip the duplicate check")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("claim", help="take an open ticket")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.add_argument("--owner", required=True, help="who works on it")
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("done", help="mark finished")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.add_argument("--notes", help="closing remark; replaces the working notes")
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("cancel", help="drop a ticket without doing it")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.add_argument("--notes", help="closing remark; replaces the working notes")
    p.add_argument(
        "--with-children",
        action="store_true",
        help="also cancel a parent's open subtickets",
    )
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("block", help="mark blocked, with the reason")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_block)

    p = sub.add_parser("reopen", help="back to open (stale claim, unblock)")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.set_defaults(func=cmd_reopen)

    p = sub.add_parser("set", help="change one field")
    p.add_argument("id", type=cli_id, help="37, or 123.4 for a subticket")
    p.add_argument("field", help=", ".join(EDITABLE_FIELDS))
    p.add_argument("value", help="new value, or 'none' to clear")
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("move", help="put tickets under another parent")
    p.add_argument("ids", nargs="+", type=cli_id, metavar="id", help="37, or 123.4")
    p.add_argument(
        "--parent",
        type=cli_parent,
        required=True,
        help="the new parent's id, or 'none' for the top level",
    )
    p.set_defaults(func=cmd_move)

    p = sub.add_parser("prune", help="delete tickets closed more than --days ago")
    p.add_argument("--days", type=int, default=PRUNE_DAYS)
    p.set_defaults(func=cmd_prune)

    p = sub.add_parser("show", help="the welcome screen as text")
    p.add_argument("--color", action="store_true", help="colour even when piped")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("views", help="rewrite the two view notes from the queue")
    p.set_defaults(func=cmd_views)

    p = sub.add_parser("welcome", help="JSON for the SessionStart hook")
    p.set_defaults(func=cmd_welcome)

    p = sub.add_parser("sync", help="JSON for the UserPromptSubmit hook")
    p.set_defaults(func=cmd_sync)
    return parser


def main():
    args = build_parser().parse_args()
    try:
        args.func(args)
    except QueueError as error:
        # A malformed tickets.yaml is a user-fixable problem, not a crash.
        print(f"tickets: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
