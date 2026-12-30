"""Keep the `revision` and `last_edited` frontmatter properties of the notes.

`revision` goes up by 1 once per commit for every changed note; `last_edited`
is the date (YYYY-MM-DD) of the latest increase.

Usage:
  python3 .verificare/revizie.py            before a commit (inchidere.sh runs it)
  python3 .verificare/revizie.py --init     fill in only the missing fields:
      revision = number of commits that touched the note, last_edited = date of
      the last commit; safe to rerun
  python3 .verificare/revizie.py --redate   recompute last_edited from history:
      the date of the last commit that changed the content, not just metadata
  python3 .verificare/revizie.py --recount  recompute revision and last_edited
      from history with the same rule as the bump; run on a clean tree and
      commit right after

When a note is bumped: its text (without the revision, last_edited, moc,
root_depth and root_sot lines) differs from HEAD, or an .svg it embeds (![[name.svg]]) changed.
Figures generated from the MOCs do not count (each MOC's map,
fisiere-pe-foldere.svg, *-harta-materiei.svg): they are redrawn at almost
every commit. Base = revision in HEAD (or the commit count when HEAD has no
field); new value = base + 1, last_edited = today. A revision already above
the base stays as it is, so a second run does not bump twice. A new note gets
1, or the value set by hand. MOCs (NNN_*.md) are included; everything
schimbate.py skips is skipped (setup/logs/, daily_notes/, hidden folders). The two
fields stay together, before `moc` (which stays last).

Reads: the notes, git history of the vault, the MOC list (.figuri/gen_moc_map.py).
Writes: the frontmatter of the notes it changes.
Prints the notes it changed and one total line.
Needs: Python 3 and git.
"""

import datetime
import os
import re
import subprocess
import sys

# schimbate.py lives next to this file and knows the vault root and git state.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schimbate import VAULT, keep, git_changed

# gen_moc_map knows every MOC and the name of the map figure drawn from it.
sys.path.insert(0, os.path.join(VAULT, ".figuri"))
from gen_moc_map import all_mocs, map_name

REV = re.compile(r"^revision:[ \t]*(\d+)[ \t]*\n", re.M)
DATE = re.compile(r"^last_edited:[ \t]*(\S+)[ \t]*\n", re.M)
FM = re.compile(r"\A---\n(.*?\n)?---\n", re.S)
EMBED = re.compile(r"!\[\[([^\]|#]+\.svg)")
# The moc property, including a YAML list under it ("  - ..." lines).
MOC = re.compile(r"^moc:.*\n(?:[ \t]+-.*\n)*", re.M)
# Two computed derivation keys, renamed on 2026-12-22 (`rewrites` to
# `root_depth`, `from_sot` to `root_sot`): older commits hold the old names.
RENAMED_KEYS = re.compile(
    r"^(?:root_depth|rewrites|root_sot|from_sot):[ \t]*\S+[ \t]*\n", re.M
)
TODAY = datetime.date.today().isoformat()

# Always redrawn from the MOCs, besides each MOC's own map.
FOLDER_MAP_SVG = "fisiere-pe-foldere.svg"
SUBJECT_MAP_SUFFIX = "-harta-materiei.svg"


# ---------------------------------------------------------------- helpers


def git(*args):
    """Run a git command in the vault; its stdout, or None if git failed.
    quotePath=false: else git prints notă.md as "not\\304\\203.md", a path
    that matches no file."""
    result = subprocess.run(
        ["git", "-C", VAULT, "-c", "core.quotePath=false", *args],
        capture_output=True,
        text=True,
    )
    return result.stdout if result.returncode == 0 else None


def git_lines(*args):
    """Output of a git command split on newlines (empty strings included)."""
    return (git(*args) or "").split("\n")


def is_note(p):
    """True if the vault-relative path is a note that gets revisions."""
    return keep(p)


def field(rx, text):
    """The first group of `rx` inside the frontmatter of `text`, or None."""
    frontmatter = FM.match(text or "")
    found = rx.search(frontmatter.group(0)) if frontmatter else None
    return found.group(1) if found else None


def rev_of(text):
    """The revision number in the frontmatter, or None."""
    value = field(REV, text)
    return int(value) if value else None


def strip_rev(text):
    """The text without the revision, last_edited, moc, root_depth and root_sot lines.

    Those lines are bookkeeping and navigation, not content, so a change in
    them alone must not bump the note.
    """
    frontmatter = FM.match(text)
    if not frontmatter:
        return text
    header = MOC.sub("", DATE.sub("", REV.sub("", frontmatter.group(0))))
    header = RENAMED_KEYS.sub("", header)
    # A frontmatter left empty is dropped, so adding the fields is no change.
    if header == "---\n---\n":
        header = ""
    return header + text[frontmatter.end() :]


def set_rev(text, n, date):
    """Put revision and last_edited together, before `moc` (or at the end of the frontmatter)."""
    frontmatter = FM.match(text)
    new_lines = f"revision: {n}\nlast_edited: {date}\n"
    if not frontmatter:
        return f"---\n{new_lines}---\n" + text
    body = DATE.sub("", REV.sub("", frontmatter.group(1) or ""))
    moc_match = MOC.search(body)
    if moc_match:
        body = body[: moc_match.start()] + new_lines + body[moc_match.start() :]
    else:
        body = body + new_lines
    return f"---\n{body}---\n" + text[frontmatter.end() :]


def commits(p):
    """How many commits touched the note, following renames."""
    out = git("log", "--follow", "--format=%h", "--", p)
    return len(out.split()) if out else 0


def last_commit_date(p):
    """Date of the note's last commit, or today if it has none."""
    out = git("log", "-1", "--follow", "--format=%cs", "--", p)
    return out.strip() if out and out.strip() else TODAY


def read(p):
    """Read a note by its vault-relative path."""
    return open(os.path.join(VAULT, p), encoding="utf-8").read()


def write(p, text):
    """Write a note by its vault-relative path."""
    with open(os.path.join(VAULT, p), "w", encoding="utf-8") as f:
        f.write(text)


def tracked_files():
    """Set of the files git tracks (vault-relative paths)."""
    return set(git_lines("ls-files"))


def all_notes():
    """Every note, tracked or untracked (but not ignored), sorted."""
    files = git_lines("ls-files") + git_lines(
        "ls-files", "--others", "--exclude-standard"
    )
    return sorted({p for p in files if p and is_note(p)})


def log_hist(p):
    """The note's commits, newest first: (hash, date, path at the time), following renames."""
    out = git("log", "--follow", "--format=@%H %cs", "--name-only", "--", p) or ""
    hist = []
    # Each commit starts with "@<hash> <date>", followed by the file's path then.
    for block in out.split("@")[1:]:
        lines = [x for x in block.split("\n") if x.strip()]
        commit_hash, date = lines[0].split()
        path_then = lines[-1] if len(lines) > 1 else p
        hist.append((commit_hash, date, path_then))
    return hist


def content_date(p):
    """Date of the newest commit that changed the note's content (without revision/last_edited/moc), following renames."""
    hist = log_hist(p)
    texts = [strip_rev(git("show", f"{h}:{path}") or "") for h, _, path in hist]
    for i, (_, date, _) in enumerate(hist):
        # The oldest commit always counts: it created the content.
        if i + 1 == len(hist) or texts[i] != texts[i + 1]:
            return date
    return TODAY


def generated():
    """Figures redrawn automatically from the MOCs (gen_moc_map.py, gen_math_map.py): they do not bump the notes that embed them."""
    return {map_name(m) for m in all_mocs()} | {FOLDER_MAP_SVG}


def is_generated(name, gen):
    """True if the svg file name is one of the generated figures in `gen`."""
    return name in gen or name.endswith(SUBJECT_MAP_SUFFIX)


def embedded_svgs(text):
    """Base names of the svg files a note embeds."""
    return {os.path.basename(e) for e in EMBED.findall(text)}


def svg_users(svgs):
    """Notes that embed one of the (non-generated) svg paths in `svgs`."""
    gen = generated()
    base_names = (os.path.basename(s) for s in svgs)
    names = {n for n in base_names if not is_generated(n, gen)}
    return {p for p in all_notes() if names & embedded_svgs(read(p))}


# ---------------------------------------------------------------- modes


def init():
    """--init: add the missing fields only; existing values stay."""
    tracked = tracked_files()
    count = 0
    for p in all_notes():
        text = read(p)
        rev, date = rev_of(text), field(DATE, text)
        if rev is None or date is None:
            if rev is None:
                rev = max(commits(p), 1) if p in tracked else 1
            if not date:
                date = last_commit_date(p) if p in tracked else TODAY
            write(p, set_rev(text, rev, date))
            print(f"{p}: {rev}, {date}")
            count += 1
    print(f"revizie --init: {count} notite")


def redate():
    """--redate: last_edited = date of the last content change; revision kept."""
    tracked = tracked_files()
    count = 0
    for p in all_notes():
        text = read(p)
        date = content_date(p) if p in tracked else TODAY
        new = set_rev(text, rev_of(text) or 1, date)
        if new != text:
            write(p, new)
            count += 1
    print(f"revizie --redate: {count} notite redatate")


def svgs_changed_in(commit_hash, cache):
    """Base names of the svg files a commit changed, cached per commit."""
    if commit_hash not in cache:
        # --root makes the first commit list its files too.
        out = git(
            "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", commit_hash
        )
        out = out or ""
        cache[commit_hash] = {
            os.path.basename(x) for x in out.split("\n") if x.endswith(".svg")
        }
    return cache[commit_hash]


def bump_dates(p, gen, svg_cache):
    """Dates of the commits that would have bumped the note under today's rule, oldest first."""
    dates, previous = [], None
    for commit_hash, date, path_then in reversed(log_hist(p)):
        raw = git("show", f"{commit_hash}:{path_then}") or ""
        embeds = {e for e in embedded_svgs(raw) if not is_generated(e, gen)}
        content_changed = previous is None or strip_rev(raw) != previous
        figure_changed = embeds & svgs_changed_in(commit_hash, svg_cache)
        if content_changed or figure_changed:
            dates.append(date)
        previous = strip_rev(raw)
    return dates


def recount():
    """--recount: revision = number of commits that would have bumped the note under today's rule; last_edited = date of the last one."""
    gen = generated()
    svg_cache = {}
    count = 0
    tracked = tracked_files()
    for p in all_notes():
        if p not in tracked:
            continue
        dates = bump_dates(p, gen, svg_cache)
        text = read(p)
        new = set_rev(text, max(len(dates), 1), dates[-1] if dates else TODAY)
        if new != text:
            write(p, new)
            count += 1
    print(f"revizie --recount: {count} notite recalculate")


def bump_new_note(p, text, current):
    """A note not in HEAD: keep a hand-set revision or start at 1. True if written."""
    new = set_rev(text, current or 1, TODAY)
    if new == text:
        return False
    write(p, new)
    print(f"{p}: {current or 1} (noua)")
    return True


def bump():
    """Default mode: bump every note changed since HEAD, or whose figure changed."""
    if git_changed() is None:
        sys.exit("revizie: fara git, nimic de facut")
    changed = set(
        git_lines("diff", "--name-only", "--diff-filter=d", "HEAD")
        + git_lines("ls-files", "--others", "--exclude-standard")
    )
    notes = {p for p in git_changed() if is_note(p)}
    via_svg = svg_users({p for p in changed if p.endswith(".svg")})
    count = 0
    for p in sorted(notes | via_svg):
        text, head = read(p), git("show", f"HEAD:{p}")
        current = rev_of(text)
        if head is None:
            count += bump_new_note(p, text, current)
            continue
        if p not in via_svg and strip_rev(text) == strip_rev(head):
            continue  # only bookkeeping lines changed
        base = rev_of(head)
        if base is None:
            base = commits(p)
        # Already above the base: bumped earlier in this session, keep it.
        rev = current if current is not None and current > base else base + 1
        new = set_rev(text, rev, TODAY)
        if new != text:
            write(p, new)
            print(f"{p}: {base} -> {rev}")
            count += 1
    print(f"revizie: {count} notite crescute")


if __name__ == "__main__":
    if "--recount" in sys.argv:
        recount()
    elif "--redate" in sys.argv:
        redate()
    elif "--init" in sys.argv:
        init()
    else:
        bump()
