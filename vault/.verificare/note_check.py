"""Form checks on vault notes: links, diacritics, banned words, tags, names, figure captions.

Usage:
    python3 .verificare/note_check.py [NOTE.md ...]   # no arguments: notes changed since
                                                      # the last commit (see schimbate.py)
    python3 .verificare/note_check.py --all           # every note, plus #tags in setup/logs/

Prints only the problems and a total line; exit code 1 if any were found.
The messages are in Romanian, like the rest of the vault's check output.

What is checked, per note:
- kebab-case file names in the English and foundation-math folders;
- frontmatter tags, per folder (check_tags);
- the `moc` property lists exactly the MOCs that link to the note;
- in prose (code blocks and inline code removed): no diacritics (except
  essays), no emoji, no accidental Obsidian #tags, no banned chat words;
- every [[wikilink]] resolves, its #heading exists, course PDF links use the
  required form;
- every embedded .svg has an italic caption on the next line;
- the last ## section is `## Bibliografie` or `## References`, only in the
  files that must have one: essays, the files of a presentation folder,
  research notes, spec sheets, project docs and Claude docs (needs_bibliography); in any
  other note a bibliography section is flagged, since it cites by links;
- in a bibliography, every URL starts its own line (no entry text before it);
- in an exercitii/ or exercises/ folder: every exercise starts with a **N.**
  line and no number repeats (exercise_problems);
- a glossary (any file in setup/glossaries/) and the map there: only the
  `glossary` tag, no bibliography; a glossary also gets glossary_check.py's
  format check (frontmatter, sections, entries); a glossary.md or
  glosar.md elsewhere is reported as misplaced;
- an Calculus or Algebra transcription: no web source (URL or .surse/web/ page) in a
  "Ce se intampla de fapt" callout, which rests on the course only
  (explanation_source_problems; decision 0060);
- no line of prose starts with the punctuation that ends the line before
  it, as when a formula moved to its own $$ line leaves its full stop
  behind (stray_punctuation_problems);
- a decision file in setup/decisions/: an NNNN-slug name, a `status`, the
  `Door:`, `Blast radius:` and `Source:` lines, no bibliography
  (decision_problems);
- AI research kept apart: the `ai-research` tag only in research/, the
  warning callout on every research note, no link into research/ from
  outside it;
- outside research/: no run of 12 words copied from a research note's own
  prose (quote lines, callout, references and code left out), and no URL
  that a research note's ## References ranks tier 3 or did not save
  (research_reuse_problems);
- a spec sheet in specs/: a <topic>-spec.md name, only the `spec` tag (used
  nowhere else), a known `status`, and the sections its status requires,
  in order (spec_problems);
- a project doc in projects/ with a `docs_style` property: the value names
  a style file .claude/knowledge/code-docs/<value>-style.md that exists
  (docs_style_problems; the property is not yet required);
- a note carrying `derived_from`: the computed keys it stores (roots,
  root_depth, root_tier, root_sot) agree with what
  derivations.py computes from its parents, and its parents can be derived
  (no cycle, no unresolved link); a note with none of the computed keys
  passes until the backfill makes them required (derivation_problems);
- a word rejected by a glossary whose folders hold the note (`_Avoid_` /
  `_Evita_`), and `derived_from: []` (a note with no traceable parent yet):
  printed as "warning:" lines, never counted (glossary_check.py,
  note_warnings; derivations.py, empty_parents_warning).

Proof that each check still works: note_check_selftest.py.
"""

import functools
import os
import re
import sys

# schimbate.py lives next to this file and knows the vault root and git state.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schimbate import VAULT, changed  # noqa: E402
import derivations  # noqa: E402
import glossary_check  # noqa: E402

# --- Rules -----------------------------------------------------------------

# Area tags allowed in cert/ and networking/ (list also in .claude/rules/cert.md).
CERT_AREAS = {
    "addressing",
    "routing",
    "vendor",
    "switching",
    "tcpip",
    "physical",
    "wireless",
    "security",
    "qos",
    "services",
    "architecture",
    "automation",
}
MISC_TOPICS = {
    "ai-tools",
    "audio",
    "writing",
    "visualization",
    "communication",
}  # .claude/rules/misc.md
HEALTH_TOPICS = {  # .claude/rules/health.md
    "overview",
    "light",
    "sleep",
    "exercise",
    "stress",
    "nutrition",
    "mind",
}
DEVELOPMENT_TOPICS = {  # .claude/rules/development.md
    "linux",
    "git",
    "backend",
    "frontend",
    "product",
    "documentation",
    "containers",
    "coding",
    "licensing",
}
PSYCHOLOGY_TOPICS = {  # .claude/rules/psychology.md
    "behavior",
    "influence",
    "intelligence",
    "leadership",
    "money",
    "personality",
}
SECURITY_AREAS = {
    "pentesting",
    "privacy",
    "defense",
    "crypto",
}  # .claude/rules/security.md

# Folders whose note names must be kebab-case.
KEBAB_FOLDERS = (
    "cert",
    "matematica_baza",
    "c_cpp",
    "misc",
    "health",
    "development",
    "psychology",
    "security",
    "networking",
    "projects",
    "network_designs",
    "research",
    "specs",
)

DIACRITICS = re.compile("[ăâîșțşţĂÂÎȘȚŞŢ]")
BANNED_WORDS = re.compile(r"\b(hope|hopefully|maybe|try|sper|incearca|incerci)\b", re.I)
# Text in "double quotes" is a quote from a source and may contain banned
# words.
QUOTED_TEXT = re.compile(r'"[^"\n]*"|“[^”\n]*”')
EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿]")
KEBAB_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*(_ex)?$")

# An Obsidian tag in prose (#Data, #ifdef) must be written as `code` or \#
#. Exact rule from Obsidian 1.15.0 (worker.js, regex Y1):
# a tag is `#` at line start or after whitespace, followed by characters other
# than whitespace and the punctuation below; digits only (#26) is not a tag,
# but #7- is. Also matched after * or _ (bold/italic
# touching the tag).
#
# Characters that end a tag: Unicode General Punctuation (U+2000-U+206F),
# Supplemental Punctuation (U+2E00-U+2E7F), ASCII punctuation and whitespace.
# Written as \u escapes on purpose: U+2000 looks exactly like a space.
NOT_TAG_CHARS = r" -⁯⸀-⹿'!\"#$%&()*+,.:;<=>?@^`{|}~\[\]\\\s"
TAG_CHAR = "[^" + NOT_TAG_CHARS + "]"
TAG_IN_PROSE = re.compile(
    r"(?:^|(?<=[\s*_]))"  # at line start, or after whitespace, * or _
    r"#(?!\d+(?!" + TAG_CHAR + "))" + TAG_CHAR + "+"  # not followed by digits only
)

# MOCs are files named NNN_<name>.md; the `moc` property links a note back to
# the MOCs that list it.
# A bibliography is required only where it matters (vault CLAUDE.md,
# Sources; ): essays, the files of a presentation folder,
# research notes, spec sheets, project docs and Claude docs. Every other note
# cites its sources by link.
BIBLIOGRAPHY_HEADINGS = ("## Bibliografie", "## References")
BIBLIOGRAPHY_FOLDERS = ("research/", "specs/", "projects/", "setup/")
# A bibliography line with text before a URL: the URL must start its own line
# (bibliography.md, ). Text = any non-space character before it.
URL_AFTER_TEXT = re.compile(r"\S.*?https?://")
# Files in those folders that are not content written from sources: the
# overview that only holds the setup maps, the change log, and the decision
# files (each names its source on its own `Source:` line).
DECISIONS_FOLDER = "setup/decisions/"
NO_BIBLIOGRAPHY_PATHS = ("setup/docs/setup_brain.md", "setup/changelog/", DECISIONS_FOLDER)
# Decision file layout (.claude/rules/setup_docs.md): 0001-short-slug.md, a
# status in the frontmatter, and three labelled lines.
DECISION_NAME = re.compile(r"^\d{4}-[a-z0-9]+(-[a-z0-9]+)*\.md$")
DECISION_STATUS = re.compile(r"^status: (accepted|superseded by \d{4})$", re.M)
DECISION_DOOR = re.compile(r"^Door: (one-way|two-way)\b", re.M)
DECISION_LINES = ("Blast radius:", "Source:")
# Files a script rewrites as a view of other data, never notes: the ticket
# details and history (tickets.py) have no sources to cite.
GENERATED_VIEWS = (
    "setup/tickets/ticket-details.md",
    "setup/tickets/ticket-history.md",
)
# The monthly ticket archive (tickets.py prune), a generated view like the above.
GENERATED_VIEW_FOLDER = "setup/tickets/archive/"
# Drawings of the Obsidian Excalidraw plugin (setup/docs/setup-brain.excalidraw.md).
EXCALIDRAW_SUFFIX = ".excalidraw.md"
# An essay's explanation file carries `essay: true` too, but it explains the
# writing choices and cites the writing rules, not sources.
ESSAY_EXPLANATION_SUFFIX = "-explicatii"
# Every file of a presentation folder is support material for the slides:
# the presentation's .md, its reading list and its reading summaries all end
# with a bibliography; only the slides carry none.
PRESENTATION_FOLDER = re.compile(r"(^|/)prezentare-\d+/[^/]+\.md$")
# Every other note cites by links, so a bibliography there is flagged too.
# Two places may keep one without having to: the working files of an essay
# (its research and assignment notes collect the essay's sources) and the
# daily notes, which are the owner's own.
BIBLIOGRAPHY_OPTIONAL = re.compile(
    r"(^|/)(evaluare_continua-\d+|daily_notes)/[^/]+\.md$"
)
# AI research notes (.claude/rules/research.md): written by
# the researcher agent from web pages, so they are leads and never sources.
# They carry this tag and this callout line, the tag is used nowhere else,
# and no note outside the folder may link to one.
RESEARCH_FOLDER = "research/"
RESEARCH_TAG = "ai-research"
RESEARCH_CALLOUT = "> [!warning] AI research: leads, not facts"
# The callout of the math transcriptions that explains the course from
# the course alone (course_pdf_transcriptions.md, Explanation blocks).
EXPLANATION_FOLDERS = ("Y1H1_calculus/materiale_md/", "Y1H1_algebra/materiale_md/")
EXPLANATION_HEADER = "> [!tip]- Ce se intampla de fapt"
WEB_SOURCE = re.compile(r"https?://|\.surse/web/")
# Punctuation alone at the start of a line, quote and list markers skipped
STRAY_PUNCTUATION = re.compile(r"[\s>]*(?:[-*]\s+)?[.,;:](?:\s|$)")
# Copy check (specs/research-notes-spec.md, Q6): a note outside research/ may
# not reuse the agent's own wording. Mirrors the shingle method of
# config_lib.py (SHINGLE_WORDS, WORD_PATTERN, shingles()); not imported,
# because config_lib needs pyyaml and note_check also runs on system python3
# (verifica_schimbate.py runs it with sys.executable).
SHINGLE_WORDS = 12  # a run this long shared by two files is rarely a coincidence
WORD_PATTERN = re.compile(r"[a-z0-9]+")
# A quote line holds verbatim page text, which a real note may quote too
# (research.md, Format), so it is not the research note's own prose.
RESEARCH_QUOTE_LINE = '> "'
REFERENCES_HEADING = "## References"
# Tier check (Q8): every entry of a research note's ## References ends with
# "Tier N. Saved: ..." or "Tier 3. Not saved." (research.md, Format).
TIER_NOT_SOURCE = 3
REFERENCE_TIER = re.compile(r"\bTier (\d)\.")
REFERENCE_NOT_SAVED = "Not saved."
# A URL in prose or a Markdown link; trailing sentence punctuation is cut off
# in normalize_url.
URL = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
URL_TRAILING_PUNCTUATION = ".,;:!?"
# Spec sheets (.claude/rules/specs.md): one design document
# per idea or project. A draft holds the options; once the owner picks one, the
# sheet also holds the decision, the design and the build plan. A dropped
# sheet is kept, at whatever stage it stopped, so it needs only the draft set.
SPECS_FOLDER = "specs/"
SPEC_TAG = "spec"
SPEC_NAME_SUFFIX = "-spec.md"
SPEC_STATUS = re.compile(r"^status: (\S+)\s*$", re.M)
SPEC_DRAFT_SECTIONS = (
    "Goal",
    "Constraints",
    "Options",
    "Comparison",
    "Open questions",
    "References",
)
SPEC_ACCEPTED_SECTIONS = (
    "Goal",
    "Constraints",
    "Options",
    "Comparison",
    "Decision",
    "Design",
    "Build plan",
    "Open questions",
    "References",
)
SPEC_SECTIONS_BY_STATUS = {
    "draft": SPEC_DRAFT_SECTIONS,
    "dropped": SPEC_DRAFT_SECTIONS,
    "accepted": SPEC_ACCEPTED_SECTIONS,
    "built": SPEC_ACCEPTED_SECTIONS,
}
# Professional project docs name their style in the overview's frontmatter,
# `docs_style: man` (projects_professional.md). A value is
# valid when its style file exists, so a new style needs no change here.
PROJECTS_FOLDER = "projects/"
CODE_DOCS_STYLE_FOLDER = os.path.join(".claude", "knowledge", "code-docs")
STYLE_FILE_SUFFIX = "-style.md"
DOCS_STYLE = re.compile(r"^docs_style:[ \t]*(.*?)[ \t]*$", re.M)
LEVEL_TWO_HEADING = re.compile(r"^## .*$", re.M)
MOC_FILE = re.compile(r"(^|/)\d{3}_[^/]*\.md$")
MOC_PROPERTY = re.compile(r"^moc:.*\n(?:[ \t]+-.*\n)*", re.M)
SUBJECTS_FILE = "materii/001_materii.md"  # generated subject list: not a real MOC

WIKILINK = re.compile(r"(!?)\[\[([^\]]+)\]\]")
SVG_EMBED = re.compile(r"\s*(> )?!\[\[[^\]]+\.svg")
ITALIC_CAPTION = re.compile(r"\s*(> )?\*[^*].*\*\s*$")
SNIPPET_CHARS = 60  # how much of a line to quote in a message


def tag_message(tag: str, line: str) -> str:
    return f"'{tag}' e tag in Obsidian (scrie-l ca `cod` sau \\#): {line.strip()[:SNIPPET_CHARS]}"


# --- Vault index -----------------------------------------------------------


def all_vault_files() -> list[str]:
    """Every file in the vault (relative paths), skipping hidden folders."""
    files = []
    for root, dirs, names in os.walk(VAULT):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        files += [os.path.relpath(os.path.join(root, name), VAULT) for name in names]
    return files


FILES = all_vault_files()

# File name -> paths with that name. Notes are also indexed without ".md",
# because wikilinks usually omit it.
BY_NAME = {}
for path in FILES:
    BY_NAME.setdefault(os.path.basename(path), []).append(path)
    if path.endswith(".md"):
        BY_NAME.setdefault(os.path.basename(path)[:-3], []).append(path)


def docs_styles() -> set[str]:
    """The docs styles that have a style file in .claude/knowledge/code-docs/.

    Read here because all_vault_files skips hidden folders like .claude/.
    """
    folder = os.path.join(VAULT, CODE_DOCS_STYLE_FOLDER)
    if not os.path.isdir(folder):
        return set()
    return {
        name.removesuffix(STYLE_FILE_SUFFIX)
        for name in os.listdir(folder)
        if name.endswith(STYLE_FILE_SUFFIX)
    }


# Read once for the whole run, not once per note.
DOCS_STYLES = docs_styles()


def headings(path: str) -> set[str]:
    """The headings of a note, lowercased, for checking [[note#heading]] links.

    Links are read from prose where strip_code has turned inline `code` into
    ``, so headings get the same treatment; otherwise a link to a heading such
    as "4. `while`" never matches.
    """
    found = set()
    with open(os.path.join(VAULT, path), encoding="utf-8") as file:
        for line in file:
            match = re.match(r"#+\s+(.*?)\s*$", line)
            if match:
                heading = re.sub(r"`[^`\n]*`", "``", match.group(1))
                found.add(heading.strip().lower())
    return found


def resolve(target: str, source: str) -> str | None:
    """Find the file a wikilink points to, like Obsidian does.

    Tries the target as a vault path and relative to the linking note (with
    and without .md), then by file name alone. Returns a vault-relative path,
    or None when nothing matches.
    """
    target = target.strip()
    source_dir = os.path.dirname(source)
    candidates = (
        target,
        target + ".md",
        os.path.normpath(os.path.join(source_dir, target)),
        os.path.normpath(os.path.join(source_dir, target + ".md")),
    )
    for candidate in candidates:
        if candidate in FILES:
            return candidate
    same_name = BY_NAME.get(os.path.basename(target)) or []
    return same_name[0] if same_name else None


# --- Reading a note ----------------------------------------------------------


def strip_code(text: str) -> str:
    """Blank out code so only prose is checked.

    Fenced blocks (also inside callouts) become empty lines, keeping line
    numbers right; inline `code` becomes ``.
    """
    without_blocks = re.sub(
        r"(?ms)^(> ?)?```.*?^(> ?)?```",
        lambda match: "\n" * match.group(0).count("\n"),
        text,
    )
    return re.sub(r"`[^`\n]*`", "``", without_blocks)


def frontmatter_tags(text: str) -> list[str] | None:
    """The `tags:` list from the frontmatter; None when there is no frontmatter."""
    frontmatter = re.match(r"---\n(.*?)\n---", text, re.S)
    if not frontmatter:
        return None
    tag_block = re.search(
        r"^tags:[ \t]*\n((?:[ \t]+-.*\n?)*)", frontmatter.group(1) + "\n", re.M
    )
    if not tag_block:
        return []
    return re.findall(r"^\s+-\s+(\S+)", tag_block.group(1), re.M)


def moc_property(text: str) -> list[str]:
    """The MOC names in the note's `moc` property (empty list if none)."""
    frontmatter = re.match(r"---\n(.*?\n)---\n", text, re.S)
    prop = MOC_PROPERTY.search(frontmatter.group(1)) if frontmatter else None
    return re.findall(r"\[\[([^\]|]+)", prop.group(0)) if prop else []


def set_moc(text: str, mocs: list[str]) -> str:
    """Return the text with its `moc` property set to these MOCs.

    One MOC is written inline, several as a list. Adds a frontmatter if the
    note has none. Not used by the checks; kept for fixing notes by hand.
    """
    if len(mocs) == 1:
        prop = f'moc: "[[{mocs[0]}]]"\n'
    else:
        prop = "moc:\n" + "".join(f'  - "[[{name}]]"\n' for name in mocs)

    frontmatter = re.match(r"---\n(.*?\n)?---\n", text, re.S)
    if not frontmatter:
        return f"---\n{prop}---\n\n" + text

    fields = frontmatter.group(1) or ""
    if MOC_PROPERTY.search(fields):
        fields = MOC_PROPERTY.sub(prop, fields)
    else:
        fields += prop
    return f"---\n{fields}---\n" + text[frontmatter.end() :]


# --- Which MOCs list which notes ---------------------------------------------


def moc_map() -> dict[str, list[str]]:
    """Map each note to the MOCs that link to it.

    Skipped: links to non-notes, self-links, logs, daily notes (they carry no
    `moc`), and links from a MOC to another MOC, except from
    the main 000_moc (a secondary MOC belongs to the main one only).
    """
    listed_in = {}
    mocs = sorted(p for p in FILES if MOC_FILE.search(p) and p != SUBJECTS_FILE)
    for moc in mocs:
        with open(os.path.join(VAULT, moc), encoding="utf-8") as file:
            moc_text = file.read()
        moc_name = os.path.basename(moc)[:-3]

        # Plain links only (not embeds): [[target]] or [[target|alias]].
        for link in re.finditer(r"(?<!!)\[\[([^\]|#]+)(?=[\]|])", moc_text):
            note = resolve(link.group(1), moc)
            if not note or not note.endswith(".md") or note == moc:
                continue
            if note.startswith("setup/logs/"):
                continue
            if note.startswith("daily_notes/") and not MOC_FILE.search(note):
                continue
            links_to_moc = MOC_FILE.search(note) and note != SUBJECTS_FILE
            if links_to_moc and moc != "000_moc.md":
                continue
            if moc_name not in listed_in.setdefault(note, []):
                listed_in[note].append(moc_name)
    return listed_in


# --- Tags per folder ---------------------------------------------------------

# Course subfolders that hold readings outside any presentation or assessment,
# each paper beside its rezumat_ summary (cursuri.md; the
# Ethics professor's own articles).
READING_FOLDERS = {"stroe-fanel-pubs"}


def course_note_type(path: str) -> str | None:
    """For a course note: "rezolvat", "rezumat", or None for the rest.

    _rezolvat files are solutions; rezumat_* files in prezentare-N/,
    evaluare_continua-N/ or a reading folder (READING_FOLDERS) are summaries.
    Transcriptions in materiale_md/ carry no type tag.
    """
    parts = path.split("/")
    subfolder = parts[1] if len(parts) > 2 else ""
    if path.endswith("_rezolvat.md"):
        return "rezolvat"
    in_assignment_folder = re.fullmatch(
        r"(prezentare|evaluare_continua)-\d+", subfolder
    )
    in_summary_folder = in_assignment_folder or subfolder in READING_FOLDERS
    if in_summary_folder and parts[-1].startswith("rezumat_"):
        return "rezumat"
    return None


def is_glossary_like(path: str) -> bool:
    """A glossary, or the map that lists them."""
    return glossary_check.is_glossary_file(path) or path == glossary_check.MAP_FILE


def check_tags(path: str, tags: list[str] | None) -> str | None:
    """Check a note's tags against its folder's rule. Returns a problem or None."""
    folder = path.split("/")[0] if "/" in path else ""
    name = os.path.basename(path)

    # Glossaries carry one tag in every folder, whatever the folder's own set
    # (.claude/rules/glossary.md).
    if is_glossary_like(path):
        ok = tags is not None and set(tags) == {glossary_check.GLOSSARY_TAG}
        return (
            None
            if ok
            else f"tag-uri {tags} (glossary: only {glossary_check.GLOSSARY_TAG})"
        )

    if re.match(r"\d{3}_", name) and path != SUBJECTS_FILE:
        return None if tags and "moc" in tags else "MOC fara tag moc"
    if tags is None:
        return None if path == SUBJECTS_FILE else "fara frontmatter"

    tag_set = set(tags)
    if folder == "cert":
        areas = tag_set - {"cert"}
        ok = "cert" in tag_set and areas and areas <= CERT_AREAS
    elif folder == "matematica_baza":
        ok = tag_set in ({"calculus", "matematica_baza"}, {"algebra", "matematica_baza"})
    elif folder == "c_cpp":
        ok = tag_set == {"c-cpp"}
    elif folder == "misc":
        ok = len(tag_set) == 1 and tag_set <= MISC_TOPICS  # exactly one topic
    elif folder == "health":
        ok = len(tag_set) == 1 and tag_set <= HEALTH_TOPICS  # exactly one topic
    elif folder == "development":
        ok = len(tag_set) == 1 and tag_set <= DEVELOPMENT_TOPICS  # exactly one topic
    elif folder == "psychology":
        # psychology plus at most one topic tag
        ok = (
            "psychology" in tag_set
            and len(tag_set) <= 2
            and tag_set - {"psychology"} <= PSYCHOLOGY_TOPICS
        )
    elif folder == "security":
        # security plus one or more areas
        areas = tag_set - {"security"}
        ok = "security" in tag_set and areas and areas <= SECURITY_AREAS
    elif folder == "networking":
        # networking plus Certification areas (.claude/rules/networking.md)
        areas = tag_set - {"networking"}
        ok = "networking" in tag_set and areas and areas <= CERT_AREAS
    elif folder == "projects":
        # the project tag plus the language tag (.claude/rules/projects.md)
        ok = "project" in tag_set and len(tag_set) == 2
    elif folder == "network_designs":
        ok = tag_set == {"network-design"}  # .claude/rules/network_designs.md
    elif folder == "research":
        ok = tag_set == {RESEARCH_TAG}  # .claude/rules/research.md
    elif folder == "specs":
        ok = tag_set == {SPEC_TAG}  # .claude/rules/specs.md
    elif folder.startswith("Y1H1_"):
        # course tag + note type; notes without a type carry only the course tag
        note_type = course_note_type(path)
        if folder == "Y1H1_programming":
            # Programming notes always carry c-cpp too, plus their type when they have one
            expected = {"programming", "c-cpp"}
            if note_type:
                expected.add(note_type)
            ok = tag_set == expected
        elif note_type:
            ok = (
                len(tag_set) == 2
                and note_type in tag_set
                and "matematica_baza" not in tag_set
            )
        else:
            ok = len(tag_set) == 1 and not tag_set & {
                "transcriere",
                "rezolvat",
                "matematica_baza",
            }
    else:
        return None  # no tag rule for this folder
    return None if ok else f"tag-uri {tags}"


# --- Links ---------------------------------------------------------------------


def pdf_form(path: str, target: str) -> str | None:
    """The link form required for a course PDF in a given note, or None.

    Course PDFs are Y*H*_*/materiale/*.pdf. Required forms (cursuri.md,
    matematica_baza.md, course_pdf_transcriptions.md):
    - course MOC: materiale/<file>.pdf
    - matematica_baza/: the full vault path
    - materiale_md/ and rezolvari/: <file>.pdf
    Elsewhere no rule applies. A rename in Obsidian rewrites links to the
    short form, which is why this is checked.
    """
    if not re.match(r"Y\d+H\d+_[^/]+/materiale/[^/]+\.pdf$", target):
        return None
    if path.startswith("matematica_baza/"):
        return target
    if re.match(r"Y\d+H\d+_[^/]+/\d{3}_[^/]+\.md$", path):
        course_dir = os.path.dirname(path) + "/"
        return target[len(course_dir) :] if target.startswith(course_dir) else target
    if re.match(r"Y\d+H\d+_[^/]+/(materiale_md|rezolvari)/", path):
        return os.path.basename(target)
    return None


def needs_bibliography(path: str, text: str) -> bool:
    """True for the files that must end with a bibliography.

    These are the essays, the files of a presentation folder, and the notes
    in BIBLIOGRAPHY_FOLDERS, minus the files listed as exceptions above.
    """
    if path.startswith(NO_BIBLIOGRAPHY_PATHS):
        return False
    # A glossary names a source on every entry, so it needs no bibliography.
    if is_glossary_like(path):
        return False
    # Excalidraw drawings are notes without prose, so nothing for a bibliography to cite.
    if path.endswith(EXCALIDRAW_SUFFIX):
        return False
    if path.startswith(BIBLIOGRAPHY_FOLDERS) or PRESENTATION_FOLDER.search(path):
        return True
    name = os.path.basename(path)[:-3]
    is_essay = re.search(r"^essay: true$", text, re.M)
    return bool(is_essay) and not name.endswith(ESSAY_EXPLANATION_SUFFIX)


def bibliography_problem(path: str, text: str, is_moc) -> str | None:
    """A bibliography missing where one is required, or present where the
    note should cite by links."""
    if is_moc:
        return None
    # Code blocks are blanked first, so a "## " comment in a shell block
    # is not taken for a heading
    sections = LEVEL_TWO_HEADING.findall(strip_code(text))
    has_bibliography = bool(sections) and sections[-1].strip() in BIBLIOGRAPHY_HEADINGS

    if needs_bibliography(path, text):
        if has_bibliography:
            return None
        return "fara bibliografie: ultima sectiune ## trebuie sa fie `## Bibliografie` sau `## References`"
    if has_bibliography and not BIBLIOGRAPHY_OPTIONAL.search(path):
        return "bibliografie in plus: nota citeaza sursele prin linkuri, fara sectiune de bibliografie"
    return None


def bibliography_url_problems(prose: list[str]) -> list[str]:
    """Bibliography entries with text and URL on the same line.

    The URL cannot be split, so it wraps whole and justified text stretches
    the gaps in the line above; a newline right before the URL (an Obsidian
    line break) keeps that line unjustified (bibliography.md, the owner,
    2026-11-14). `prose` has code blanked, one item per line of the note.
    """
    problems = []
    in_bibliography = False
    for line_number, line in enumerate(prose, 1):
        if line.startswith("## "):
            in_bibliography = line.strip() in BIBLIOGRAPHY_HEADINGS
            continue
        if in_bibliography and URL_AFTER_TEXT.search(line):
            problems.append(
                f"L{line_number}: URL pe acelasi rand cu intrarea din bibliografie, pune-l pe randul urmator"
            )
    return problems


# Exercise files (vault CLAUDE.md, Notes): the obsidian-setup-tweaks plugin finds
# exercises by their **N.** line, in these folders at any depth (its EX_FOLDERS
# and EX_START), and stores the checked numbers in done_ex.
EXERCISE_FOLDERS = {"exercitii", "exercises"}
EXERCISE_START = re.compile(r"^\*\*(\d+)\.\*\*")


def exercise_problems(path: str, prose: list[str]) -> list[str]:
    """An exercise file with no **N.** exercise, or with a number used twice.

    Without **N.** lines the plugin shows no checks and no count; with a
    repeated number, one check would mark two exercises. `prose` has code
    blanked, as the plugin skips code blocks too.
    """
    if not EXERCISE_FOLDERS & set(path.split("/")[:-1]):
        return []

    numbers = []
    for line in prose:
        match = EXERCISE_START.match(line)
        if match:
            numbers.append(int(match.group(1)))

    if not numbers:
        return ["exercise file without **N.** exercises: the progress checks need them"]
    repeated = sorted({number for number in numbers if numbers.count(number) > 1})
    if repeated:
        return [f"exercise numbers used twice: {repeated}"]
    return []


def explanation_source_problems(path: str, lines: list[str]) -> list[str]:
    """Web sources inside the explanation callouts of a math transcription.

    Reads the raw lines: a saved page is named in inline code, which the
    prose lines no longer hold.
    """
    if not path.startswith(EXPLANATION_FOLDERS):
        return []
    problems = []
    in_explanation = False
    for line_number, line in enumerate(lines, 1):
        if line.startswith("> [!"):
            in_explanation = line.rstrip() == EXPLANATION_HEADER
        elif not line.startswith(">"):
            in_explanation = False
        if in_explanation and WEB_SOURCE.search(line):
            problems.append(f"L{line_number}: web source in an explanation callout")
    return problems


def stray_punctuation_problems(prose: list[str]) -> list[str]:
    """Prose lines that start with a full stop, comma, semicolon or colon.

    Lines inside a multi-line $$ formula are skipped: a comma may start one.
    """
    problems = []
    in_formula = False
    for line_number, line in enumerate(prose, 1):
        if not in_formula and STRAY_PUNCTUATION.match(line):
            problems.append(
                f"L{line_number}: line starts with punctuation: {line.strip()[:SNIPPET_CHARS]}"
            )
        # An odd number of $$ opens or closes a formula
        if line.count("$$") % 2:
            in_formula = not in_formula
    return problems


def decision_problems(path: str, text: str) -> list[str]:
    """A decision file that breaks the layout of setup_docs.md.

    The name keeps the files in order, the status says whether a later
    decision replaced it, and the three lines are what every decision must
    state (door, blast radius, where its reason is written).
    """
    if not path.startswith(DECISIONS_FOLDER):
        return []

    problems = []
    if not DECISION_NAME.match(os.path.basename(path)):
        problems.append("decision file name is not NNNN-slug.md")
    if not DECISION_STATUS.search(text):
        problems.append(
            "decision without 'status: accepted' or 'status: superseded by NNNN'"
        )
    if not DECISION_DOOR.search(text):
        problems.append("decision without a 'Door: one-way' or 'Door: two-way' line")
    for label in DECISION_LINES:
        if not re.search(rf"^{re.escape(label)} \S", text, re.M):
            problems.append(f"decision without a '{label}' line")
    return problems


def spec_problems(path: str, text: str) -> list[str]:
    """A spec sheet that breaks the layout of .claude/rules/specs.md.

    The status says how far the design got, and each stage has its sections:
    a draft holds the options, an accepted or built sheet also the decision,
    the design and the build plan. Only the required sections are checked,
    in their order; any other ## section between them is allowed.
    """
    if not path.startswith(SPECS_FOLDER):
        return []

    problems = []
    if not os.path.basename(path).endswith(SPEC_NAME_SUFFIX):
        problems.append(f"spec sheet name does not end in {SPEC_NAME_SUFFIX}")
    status_match = SPEC_STATUS.search(text)
    status = status_match.group(1) if status_match else None
    if status not in SPEC_SECTIONS_BY_STATUS:
        allowed = "/".join(SPEC_SECTIONS_BY_STATUS)
        problems.append(f"spec sheet status {status!r}, must be one of {allowed}")
        return problems

    # Code blocks are blanked first, so a "## " comment is not a heading.
    found = [
        heading[3:].strip() for heading in LEVEL_TWO_HEADING.findall(strip_code(text))
    ]
    required = SPEC_SECTIONS_BY_STATUS[status]
    missing = [section for section in required if section not in found]
    if missing:
        problems.append(f"spec sheet ({status}) without ## {', ## '.join(missing)}")
        return problems
    in_found_order = sorted(required, key=found.index)
    if in_found_order != list(required):
        problems.append(f"spec sheet sections out of order: {', '.join(required)}")
    return problems


def docs_style_problems(path: str, text: str) -> list[str]:
    """A project doc whose `docs_style` names no style file.

    code-docs-builder writes the docs in the style this property names, so
    a value without its style file leaves it with no layout to follow.
    Only the frontmatter is read: the same text in prose is not the property.
    """
    if not path.startswith(PROJECTS_FOLDER):
        return []
    frontmatter = re.match(r"---\n(.*?)\n---", text, re.S)
    match = DOCS_STYLE.search(frontmatter.group(1)) if frontmatter else None
    if not match:
        return []
    style = match.group(1).strip("'\"")
    if style in DOCS_STYLES:
        return []
    style_file = f"{CODE_DOCS_STYLE_FOLDER}/{style}{STYLE_FILE_SUFFIX}"
    known = ", ".join(sorted(DOCS_STYLES)) or "niciunul"
    return [
        f"docs_style '{style}' necunoscut: nu exista {style_file} (stiluri: {known})"
    ]


# --- AI research reused outside research/ ----------------------------------


def frontmatter_line_count(text: str) -> int:
    """How many lines the frontmatter takes at the top of the note (0 if none)."""
    frontmatter = re.match(r"---\n.*?\n---\n", text, re.S)
    return frontmatter.group(0).count("\n") if frontmatter else 0


def shingles(words: list[str]) -> set[str]:
    """Every run of SHINGLE_WORDS consecutive words.

    Same runs as config_lib.shingles(), but built from a word list, so the
    caller decides which lines the words come from.
    """
    return {
        " ".join(words[start : start + SHINGLE_WORDS])
        for start in range(len(words) - SHINGLE_WORDS + 1)
    }


def research_own_words(text: str) -> list[str]:
    """The words of a research note's own prose, lower-cased.

    Left out: the frontmatter, the warning callout, quote lines (verbatim
    page text), the ## References section and code.
    """
    prose = strip_code(text).split("\n")[frontmatter_line_count(text) :]
    words = []
    in_callout = False
    in_references = False
    for line in prose:
        if line.startswith("## "):
            in_references = line.strip() == REFERENCES_HEADING
        if line.startswith(RESEARCH_CALLOUT):
            in_callout = True
            continue
        # The callout goes on for as long as its lines start with ">".
        if in_callout and line.startswith(">"):
            continue
        in_callout = False
        if in_references or line.startswith(RESEARCH_QUOTE_LINE):
            continue
        words += WORD_PATTERN.findall(line.lower())
    return words


def normalize_url(url: str) -> str:
    """The same page under one spelling: no trailing punctuation, fragment or slash."""
    url = url.rstrip(URL_TRAILING_PUNCTUATION)
    url = url.split("#", 1)[0]
    return url.rstrip("/")


def reference_tiers(text: str) -> list[tuple[str, int, bool]]:
    """(URL, tier, not saved) for each entry of a research note's ## References.

    Entries are separated by blank lines; an entry with no tier is skipped
    (a format problem for research_check, not a citation to judge here).
    """
    references = re.search(r"(?ms)^## References[ \t]*\n(.*?)(?=^## |\Z)", text)
    if not references:
        return []
    found = []
    for entry in re.split(r"\n[ \t]*\n", references.group(1)):
        not_saved = entry.rstrip().endswith(REFERENCE_NOT_SAVED)
        tiers = REFERENCE_TIER.findall(entry)
        if not tiers and not not_saved:
            continue
        tier = TIER_NOT_SOURCE if not_saved else int(tiers[-1])
        for url in URL.findall(entry):
            found.append((normalize_url(url), tier, not_saved))
    return found


def research_index() -> tuple[dict[str, str], dict[str, tuple[int, bool, str]]]:
    """Read every research note once, for the copy and tier checks.

    Returns the runs of their own prose (run -> research note) and the rank
    of every URL they list (URL -> (tier, not saved, research note)). A URL
    listed by several research notes keeps its best tier: one note that
    ranks the page tier 1 or 2 is enough for it to be a candidate source.
    """
    runs = {}
    ranks = {}
    research_notes = sorted(
        path
        for path in FILES
        if path.startswith(RESEARCH_FOLDER) and path.endswith(".md")
    )
    for path in research_notes:
        with open(os.path.join(VAULT, path), encoding="utf-8") as file:
            text = file.read()
        for run in shingles(research_own_words(text)):
            runs.setdefault(run, path)
        for url, tier, not_saved in reference_tiers(text):
            if url not in ranks or tier < ranks[url][0]:
                ranks[url] = (tier, not_saved, path)
    return runs, ranks


# Built once per run: the PostToolUse hook checks one note at a time, and
# research/ is small, so reading it all costs little.
RESEARCH_RUNS, RESEARCH_URL_RANKS = research_index()


def research_reuse_problems(path: str, text: str, prose: list[str]) -> list[str]:
    """A note outside research/ that copies research prose or cites a tier 3 page.

    A research note is a lead, never a source (research.md): its wording
    must not reach a real note, and a page it ranks tier 3 or did not save
    is never cited. `prose` has code blanked, one item per line of the note.
    """
    if path.startswith(RESEARCH_FOLDER):
        return []
    problems = []

    # Copy check: the note's words with their line numbers, frontmatter left out.
    first_body_line = frontmatter_line_count(text) + 1
    words = []
    word_lines = []
    for line_number, line in enumerate(prose, 1):
        if line_number < first_body_line:
            continue
        # A quote line is verbatim page text, checked against its saved page
        # by research_check.py: quoting the page a research note used is fine.
        if line.startswith(RESEARCH_QUOTE_LINE):
            continue
        for word in WORD_PATTERN.findall(line.lower()):
            words.append(word)
            word_lines.append(line_number)
    # Overlapping runs of one copied passage are reported once, at its start.
    covered_until = 0
    for start in range(len(words) - SHINGLE_WORDS + 1):
        source = RESEARCH_RUNS.get(" ".join(words[start : start + SHINGLE_WORDS]))
        if source is None:
            continue
        if start >= covered_until:
            problems.append(
                f"L{word_lines[start]}: {SHINGLE_WORDS}-word run copied from "
                f"AI research {source}: cite the saved page instead"
            )
        covered_until = start + SHINGLE_WORDS

    # Tier check: every URL in the prose, frontmatter included (a source property).
    for line_number, line in enumerate(prose, 1):
        for match in URL.finditer(line):
            url = normalize_url(match.group(0))
            rank = RESEARCH_URL_RANKS.get(url)
            if rank is None or rank[0] < TIER_NOT_SOURCE:
                continue
            tier, not_saved, source = rank
            how = f"ranked tier {tier}" + (", not saved" if not_saved else "")
            problems.append(
                f"L{line_number}: cites {url}, {how} in research {source}: not a source"
            )
    return problems


# --- Derivation keys (derivations.py) ----------------------------------------


@functools.cache
def derivation_graph() -> derivations.Graph:
    """The derivation graph, built on the first note that needs it, once per
    run, from the file list already read here."""
    return derivations.Graph(VAULT, FILES)


# Warnings found by check(), printed by main(): kept here so the note is
# not read a second time just for them.
DERIVATION_WARNINGS = {}


def derivation_problems(path: str, text: str) -> list[str]:
    """Stored computed keys that disagree with the note's parents.

    Only notes carrying derived_from are judged; the logic is
    derivations.py's (stored_problems), never repeated here.
    """
    if not derivations.has_derived_from(text):
        return []
    graph = derivation_graph()
    warning = derivations.empty_parents_warning(graph, path, text)
    if warning:
        DERIVATION_WARNINGS[path] = [warning]
    return derivations.stored_problems(graph, path, text)


def banned_word_allowed(word: str, folder: str, path: str) -> bool:
    """Places where a banned word is legitimate content, not chat style."""
    if folder == "c_cpp" and word == "try":
        return True  # C++ keyword
    if folder == "Y1H1_english" and word in ("hope", "hopefully", "maybe", "try"):
        return True  # the English words are the content of the tests
    if path.startswith("cert/exercises/") and word == "try":
        return True  # questions quoted from the book
    return False


def link_problems(
    path: str, line_number: int, line: str, check_pdf_form: bool = True
) -> list[str]:
    """Broken links, missing headings and wrong PDF link forms on one line.

    check_pdf_form is False for frontmatter lines: the PDF link form rule
    is for links in the text, while the derivation keys are written by
    derivations.py in the short form Obsidian itself uses.
    """
    problems = []
    for link in WIKILINK.finditer(line):
        inner = link.group(2).replace("\\|", "|")  # \| is a pipe escaped inside a table
        target, _, _alias = inner.partition("|")
        target, _, heading = target.partition("#")

        if not target:
            linked_file = path  # [[#heading]] points into the same note
        else:
            linked_file = resolve(target, path)
            if not linked_file:
                problems.append(f"L{line_number}: link rupt [[{target}]]")
                continue
            links_into_research = linked_file.startswith(RESEARCH_FOLDER)
            if links_into_research and not path.startswith(RESEARCH_FOLDER):
                problems.append(
                    f"L{line_number}: link to AI research [[{target}]]: "
                    "a research note is not a source, cite the page it points to"
                )
            required = pdf_form(path, linked_file) if check_pdf_form else None
            if required and target.strip() != required:
                problems.append(
                    f"L{line_number}: link PDF in forma gresita [[{target.strip()}]], trebuie [[{required}]]"
                )

        # Block references (#^id) are not headings, so they are not checked.
        if (
            heading
            and linked_file.endswith(".md")
            and not heading.startswith("^")
            and heading.strip().lower() not in headings(linked_file)
        ):
            problems.append(
                f"L{line_number}: sectiune inexistenta [[{target}#{heading}]]"
            )
    return problems


# --- Checking one note ---------------------------------------------------------


def check(path: str) -> list[str]:
    """Run every check on one note (vault-relative path). Returns the problems."""
    problems = []
    with open(os.path.join(VAULT, path), encoding="utf-8") as file:
        text = file.read()
    lines = text.split("\n")
    name = os.path.basename(path)[:-3]
    folder = path.split("/")[0] if "/" in path else ""

    is_moc = re.match(r"\d{3}_", name)
    # A drawing is named after its note: `<note>.excalidraw.md`.
    base_name = name.removesuffix(EXCALIDRAW_SUFFIX[:-3])
    if folder in KEBAB_FOLDERS and not is_moc and not KEBAB_NAME.match(base_name):
        problems.append("nume ne-kebab-case")

    tags = frontmatter_tags(text)
    tag_problem = check_tags(path, tags)
    if tag_problem:
        problems.append(tag_problem)

    in_research = path.startswith(RESEARCH_FOLDER)
    if RESEARCH_TAG in (tags or []) and not in_research:
        problems.append(f"tag {RESEARCH_TAG} outside {RESEARCH_FOLDER}")
    if in_research and RESEARCH_CALLOUT not in lines:
        problems.append(f"research note without the callout: {RESEARCH_CALLOUT}")
    if SPEC_TAG in (tags or []) and not path.startswith(SPECS_FOLDER):
        problems.append(f"tag {SPEC_TAG} outside {SPECS_FOLDER}")

    listed_in, declared = MOCS.get(path, []), moc_property(text)
    # A glossary is linked by every MOC of its folders and points back to none
    # (.claude/rules/glossary.md); glossary_check rejects a moc: on it.
    if glossary_check.is_glossary_file(path):
        listed_in = declared
    if listed_in != declared:
        if listed_in:
            problems.append(
                f"moc: are {declared}, MOC-urile care o listeaza: {listed_in}"
            )
        else:
            problems.append(f"moc: are {declared}, dar niciun MOC n-o listeaza")

    prose = strip_code(text).split("\n")
    # Essays keep Romanian diacritics and may use the chat-banned words.
    is_essay = re.search(r"^essay: true$", text, re.M)

    for line_number, line in enumerate(prose, 1):
        if DIACRITICS.search(line) and not is_essay:
            problems.append(
                f"L{line_number}: diacritice: {line.strip()[:SNIPPET_CHARS]}"
            )
        if EMOJI.search(line):
            problems.append(f"L{line_number}: emoji")
        for tag in TAG_IN_PROSE.finditer(line):
            problems.append(f"L{line_number}: " + tag_message(tag.group(0), line))

        # Every banned word on the line is checked: an allowed one (e.g. "try"
        # in c_cpp/) must not hide a forbidden one later on the same line.
        if not is_essay:
            for banned in BANNED_WORDS.finditer(QUOTED_TEXT.sub("", line)):
                if not banned_word_allowed(banned.group(0).lower(), folder, path):
                    problems.append(
                        f"L{line_number}: cuvant interzis '{banned.group(0)}': {line.strip()[:SNIPPET_CHARS]}"
                    )

    bibliography = bibliography_problem(path, text, is_moc)
    if bibliography:
        problems.append(bibliography)
    problems += bibliography_url_problems(prose)
    problems += exercise_problems(path, prose)
    problems += explanation_source_problems(path, lines)
    # A drawing's text is data written by the plugin, not prose
    if not path.endswith(EXCALIDRAW_SUFFIX):
        problems += stray_punctuation_problems(prose)
    problems += decision_problems(path, text)
    problems += spec_problems(path, text)
    problems += docs_style_problems(path, text)
    problems += research_reuse_problems(path, text, prose)
    problems += derivation_problems(path, text)
    if glossary_check.is_glossary_file(path):
        problems += glossary_check.format_problems(path, text, VAULT)
    elif glossary_check.is_misplaced_glossary(path):
        problems.append(f"glossary outside {glossary_check.GLOSSARY_FOLDER}/")

    frontmatter_last_line = frontmatter_line_count(text)
    for line_number, line in enumerate(prose, 1):
        in_frontmatter = line_number <= frontmatter_last_line
        problems += link_problems(path, line_number, line, not in_frontmatter)

        # A figure needs an italic caption on one of the next two non-empty lines.
        if SVG_EMBED.match(line):
            following = lines[line_number : line_number + 2]
            next_text = next(
                (
                    other
                    for other in following
                    if other.strip() and other.strip() != ">"
                ),
                "",
            )
            if not ITALIC_CAPTION.match(next_text):
                problems.append(
                    f"L{line_number}: figura fara legenda italic pe linia urmatoare"
                )

    return problems


MOCS = moc_map()


# --- Command line ---------------------------------------------------------------


def notes_for_all() -> list[str]:
    """Every note checked by --all: no CLAUDE.md, no logs or daily notes except MOCs."""
    return sorted(
        path
        for path in FILES
        if path.endswith(".md")
        and path != "CLAUDE.md"
        and (
            not path.startswith(("setup/logs/", "daily_notes/")) or MOC_FILE.search(path)
        )
    )


def print_problems(path: str, problems: list[str], warnings=()) -> None:
    print(f"== {path}")
    for problem in problems:
        print("   " + problem)
    for warning in warnings:
        print("   warning: " + warning)


def glossary_warnings(path: str) -> list[str]:
    """Rejected glossary words in a note: printed, never counted (a study
    glossary only warns; the setup glossary is a gate in config_check)."""
    with open(os.path.join(VAULT, path), encoding="utf-8") as file:
        return glossary_check.note_warnings(path, file.read(), VAULT)


def log_tag_problems(path: str) -> list[str]:
    """Only the #tag check, for a log file.

    Logs are written by Claude and skip the other checks, but accidental tags
    show up in Obsidian's tag pane.
    """
    with open(os.path.join(VAULT, path), encoding="utf-8") as file:
        prose = strip_code(file.read()).split("\n")
    return [
        f"L{line_number}: " + tag_message(tag.group(0), line)
        for line_number, line in enumerate(prose, 1)
        for tag in TAG_IN_PROSE.finditer(line)
    ]


def main(arguments: list[str]) -> int:
    check_everything = arguments == ["--all"]
    if check_everything:
        notes = notes_for_all()
    else:
        notes = [
            os.path.relpath(os.path.abspath(a), VAULT) for a in arguments
        ] or changed()
    notes = [
        note
        for note in notes
        if note not in GENERATED_VIEWS and not note.startswith(GENERATED_VIEW_FOLDER)
    ]

    problem_count = 0
    for note in notes:
        problems = check(note)
        warnings = glossary_warnings(note) + DERIVATION_WARNINGS.get(note, [])
        if problems or warnings:
            print_problems(note, problems, warnings)
            problem_count += len(problems)

    if check_everything:
        logs = sorted(
            p for p in FILES if p.startswith("setup/logs/") and p.endswith(".md")
        )
        for log in logs:
            problems = log_tag_problems(log)
            if problems:
                print_problems(log, problems)
                problem_count += len(problems)

    print(f"{len(notes)} notite, {problem_count} probleme")
    return 1 if problem_count else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
