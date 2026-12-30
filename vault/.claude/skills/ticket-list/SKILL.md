---
name: ticket-list
description: Show or change the ticket queue of Claude work (.claude/tickets.yaml) - prints it like the session-start welcome screen. Use when the owner says tickets or ticket queue, asks what is left to do, "ce tickete avem", "arata ticketele", or asks to add, claim, finish, cancel, block, reopen or move a ticket.
---

# Ticket list

The queue is `.claude/tickets.yaml`, written only through `.verificare/tickets.py` (commands and fields in its docstring); the two notes in `setup/tickets/` are views it rewrites, never edited. Run the script with the vault venv, from the vault root:

```
~/.local/share/vault-verify/bin/python .verificare/tickets.py <command>
```

1. **A change was asked** (add, claim, done, cancel, block, reopen, move, set): run that command first. Limits, subticket ids and what the script refuses: its docstring.
   - Map the owner's words to the options: priority `high`, `medium` or `low` (default `medium`); a deadline `--deadline YYYY-MM-DD`; a claim needs `--owner` (this session, by date and topic); "cancel"/"drop" is `cancel`, never `done`. A part of a split ticket is `add "..." --parent N`. "Group these" is `add` for the parent, then `move ID ... --parent N`; `--parent none` takes a subticket out.
   - `cancel --with-children` only when the owner confirms. A parent whose subtickets were all cancelled stays open: ask the owner whether to cancel it.
   - Work left over after `done` becomes a new ticket, never a note on the closed one.
   - When `done` closes the last open ticket of a spec sheet's Build plan, set that spec sheet's `status: built`; with subtickets, that is when `done` prints "Done #N: all subtickets closed" for the spec sheet's ticket.
   - If `add` refuses a duplicate, extend the ticket it names (`set ID notes` replaces the old notes, so pass the old text plus the new) and tell the owner; `--force` only when he confirms the two are different.
   - If the request is ambiguous (which ticket, which priority), ask before writing.
2. **Always then:** run `show` and paste its output to the owner verbatim in a code block, with nothing added inside it. `show` prints the welcome-screen layout: overdue tickets, then the top 10, then "+ N more", with each parent's open subtickets indented under it (the welcome hook shows the parents only).
3. After the block, one line at most: what changed, or a ticket that needs the owner (blocked on his go, overdue). Nothing else.

For open tickets and those closed in the last 14 days, done ones included, run `list --all` instead of `show`; an older one was pruned to the archive: `grep -rh "Ticket N " setup/tickets/archive/`.
