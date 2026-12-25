"""Glossaries of the vault: their format, the words they reject, and the map that lists them.

Usage: ~/.local/share/vault-verify/bin/python .verificare/glossary_check.py [--map]
(the vault venv: the full check imports config_lib, which needs PyYAML).

A glossary holds one agreed word per concept (format: .claude/rules/glossary.md).
Every glossary is a file in setup/glossaries/ (except the map in the same
folder). Its frontmatter says which notes it governs (`folders:`, a list of
vault paths matched as prefixes, so a group glossary covers several subject
folders) and its language (`language: ro|en`, which sets its headings and
markers). A glossary.md or glosar.md anywhere else is a leftover of the
per-folder layout and is reported as misplaced.

Each entry may list rejected synonyms (`_Avoid_:` / `_Evita_:`). This script
reports where a rejected word is still used:

- the setup glossary (setup/glossaries/setup.md, no `folders:`) governs
  Claude's setup: the config files, the vault scripts and the docs in setup/.
  A hit there is a gate problem (config_check.py runs it as a gate check):
  reported at the session close and listed under Open / next;
- every other glossary governs the notes under its folders; a note under the
  folders of two glossaries (Y1H1_computing) is checked against both. A hit
  there is only a warning (note_check.py prints it, uncounted).

Never searched: the owner's material (materiale/, cursuri_scan/, daily_notes/,
network_notes/cheat_sheets/), essays (`essay: true`), the glossaries themselves, the
change log and decision files (past entries are never rewritten), memories
and logs (history).
In the searched text, code (fenced and inline), blockquote lines and "quoted
text" are skipped: a quote keeps the words it quotes.

The `## Glossaries` section of setup/glossaries/glossary_map.md is generated
from the glossary files on disk (`--map`): name, folders, term count. The
rest of the map is written by hand.

Usage:
  ~/.local/share/vault-verify/bin/python .verificare/glossary_check.py
      every glossary's format, misplaced glossaries, the map, setup hits
      (problems) and note hits (warnings); exit 1 on any problem
  python3 .verificare/glossary_check.py --map
      rewrite the list of glossaries in setup/glossaries/glossary_map.md
Reads: the glossaries, the notes, the config files and scripts (through
config_lib.py). Writes only the map, and only with --map.
Needs: Python 3; the full check needs PyYAML (config_lib.py), so run it with
the vault-verify venv. --map and the functions note_check.py imports need
nothing else.
"""

import functools
import os
import re
import sys
from dataclasses import dataclass, field

VAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GLOSSARY_FOLDER = "setup/glossaries"
SETUP_GLOSSARY = f"{GLOSSARY_FOLDER}/setup.md"
MAP_FILE = f"{GLOSSARY_FOLDER}/glossary_map.md"
GLOSSARY_TAG = "glossary"
# The names glossaries had in their subject folders: glossary.md until
# 2026-11-27, glosar.md in Romanian folders until 2026-11-25. A file with one
# of them outside setup/glossaries/ is reported as misplaced, not ignored.
OLD_NAMES = ("glossary.md", "glosar.md")
LANGUAGES = ("ro", "en")

# Headings and entry markers per language (.claude/rules/glossary.md).
ENGLISH_WORDS = {
    "terms": "## Terms",
    "sections": ("## Terms", "## Relationships", "## Flagged ambiguities"),
    "avoid": "_Avoid_:",
    "source": "Source:",
}
ROMANIAN_WORDS = {
    "terms": "## Termeni",
    "sections": ("## Termeni", "## Relatii", "## Ambiguitati"),
    "avoid": "_Evita_:",
    "source": "Sursa:",
}

# the owner's own material: read, never checked (vault CLAUDE.md, Vault structure).
MATERIAL_PARTS = ("materiale", "cursuri_scan")
MATERIAL_PREFIXES = ("daily_notes/", "network_notes/cheat_sheets/")
# Setup docs in setup/ that keep history or quote the owner (ticket views), so old words stay.
HISTORY_PREFIXES = (
    "setup/changelog/",
    "setup/decisions/",
    "setup/tickets/",
    "setup/logs/",  # session logs are history too (docstring: never searched)
)

ENTRY_START = re.compile(r"^\*\*(.+?)\*\*:")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
FRONTMATTER_FIELD = re.compile(r"^(\w+):\s*(.*)$")
FRONTMATTER_ITEM = re.compile(r"^\s+- (.+)$")
MAP_SECTION = re.compile(r"(## Glossaries\n\n)(.*?)(?=\n## |\Z)", re.S)
FENCED_CODE = re.compile(r"^```.*?^```[^\n]*$", re.S | re.M)
INLINE_CODE = re.compile(r"`[^`\n]*`")
QUOTED_TEXT = re.compile(r'"[^"\n]*"|“[^”\n]*”')
ESSAY_MARK = re.compile(r"^essay: true$", re.M)
EMPTY_MAP_LINE = "_No glossary yet._"


@dataclass
class Entry:
    term: str
    line: int
    avoid: list = field(default_factory=list)
    has_source: bool = False


@dataclass
class Glossary:
    path: str  # vault-relative
    entries: list


# ---- Where glossaries live ----


def is_glossary_file(path):
    """True for a vault-relative path that is a glossary (not the map)."""
    return (
        os.path.dirname(path) == GLOSSARY_FOLDER
        and path.endswith(".md")
        and path != MAP_FILE
    )


def is_misplaced_glossary(path):
    """A glossary file left outside setup/glossaries/ under an old name."""
    return os.path.basename(path) in OLD_NAMES and not is_glossary_file(path)


def glossary_paths(vault=VAULT):
    """Every glossary file on disk, vault-relative and sorted."""
    folder = os.path.join(vault, GLOSSARY_FOLDER)
    if not os.path.isdir(folder):
        return []
    paths = (f"{GLOSSARY_FOLDER}/{name}" for name in sorted(os.listdir(folder)))
    return [path for path in paths if is_glossary_file(path)]


def misplaced_problems(vault=VAULT):
    """Glossaries left in a subject or project folder, or directly in setup/."""
    problems = []
    for root, dirs, names in os.walk(vault):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in names:
            path = os.path.relpath(os.path.join(root, name), vault)
            if is_misplaced_glossary(path):
                problems.append(f"{path}: glossary outside {GLOSSARY_FOLDER}/")
    return problems


def frontmatter(text):
    """The frontmatter fields: a string per scalar field, a list per block list.

    Only the forms the glossaries use; PyYAML is not needed, so note_check.py
    can import this module with the system Python.
    """
    match = FRONTMATTER.match(text)
    fields = {}
    if not match:
        return fields
    current_list = None
    for line in match.group(1).split("\n"):
        item = FRONTMATTER_ITEM.match(line)
        if item and current_list is not None:
            fields[current_list].append(item.group(1).strip().strip("\"'"))
            continue
        scalar = FRONTMATTER_FIELD.match(line)
        if not scalar:
            continue
        name, value = scalar.groups()
        if value.strip():
            fields[name] = value.strip().strip("\"'")
            current_list = None
        else:
            fields[name] = []
            current_list = name
    return fields


@functools.lru_cache(maxsize=None)
def glossary_index(vault=VAULT):
    """(path, folders, Glossary) for every glossary with folders, read once.

    note_check.py and the full check ask for the glossaries of many notes in
    one run; the files are read here only the first time.
    """
    index = []
    for path in glossary_paths(vault):
        with open(os.path.join(vault, path), encoding="utf-8") as file:
            text = file.read()
        folders = frontmatter(text).get("folders")
        if isinstance(folders, list) and folders:
            index.append((path, tuple(folders), parse(path, text)))
    return tuple(index)


def governs(folders, path):
    """True when a note path lies under one of the folders."""
    return any(path.startswith(folder.rstrip("/") + "/") for folder in folders)


def glossaries_for_note(path, vault=VAULT):
    """(glossary path, Glossary) of every glossary whose folders hold the note."""
    return [
        (glossary_path, glossary)
        for glossary_path, folders, glossary in glossary_index(vault)
        if governs(folders, path)
    ]


# ---- Reading a glossary ----


def words_for(text):
    """The headings and markers of the glossary's language (`language:`)."""
    language = frontmatter(text).get("language")
    return ROMANIAN_WORDS if language == "ro" else ENGLISH_WORDS


def terms_section(lines, words):
    """(first line number, lines) of the Terms section; ([], 0) when absent."""
    try:
        start = lines.index(words["terms"]) + 1
    except ValueError:
        return 0, []
    end = start
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    return start + 1, lines[start:end]


def split_list(text):
    """'a, b, c.' -> ['a', 'b', 'c'] (lowercase, no trailing dot)."""
    return [
        word.strip().rstrip(".").lower() for word in text.split(",") if word.strip()
    ]


def parse(path, text):
    """The entries of a glossary's Terms section."""
    words = words_for(text)
    first_line, section = terms_section(text.split("\n"), words)
    entries = []
    for offset, line in enumerate(section):
        start = ENTRY_START.match(line)
        if start:
            entries.append(Entry(term=start.group(1).strip(), line=first_line + offset))
        elif entries and line.startswith(words["avoid"]):
            entries[-1].avoid += split_list(line[len(words["avoid"]) :])
        elif entries and line.startswith(words["source"]):
            entries[-1].has_source = True
    return Glossary(path=path, entries=entries)


def load(path, vault=VAULT):
    with open(os.path.join(vault, path), encoding="utf-8") as file:
        return parse(path, file.read())


def term_key(term):
    """Compare terms without case and without the English term in parentheses."""
    return re.sub(r"\s*\(.*\)\s*$", "", term).strip().lower()


def frontmatter_problems(path, fields, vault):
    """language: ro|en everywhere; folders: (existing vault folders) on every
    glossary except the setup one; no moc: (several MOCs link one glossary)."""
    problems = []
    if fields.get("language") not in LANGUAGES:
        problems.append(f"glossary without 'language:' {' or '.join(LANGUAGES)}")
    if "moc" in fields:
        problems.append("glossary with a 'moc:' property (the MOCs link to it)")
    folders = fields.get("folders")
    if path == SETUP_GLOSSARY:
        if folders is not None:
            problems.append("the setup glossary governs the setup, not 'folders:'")
        return problems
    if not isinstance(folders, list) or not folders:
        problems.append("glossary without a 'folders:' list")
        return problems
    for folder in folders:
        if not os.path.isdir(os.path.join(vault, folder)):
            problems.append(f"folders: '{folder}' is no folder of the vault")
    return problems


def format_problems(path, text, vault=VAULT):
    """Problems in one glossary's form: frontmatter, sections, entries."""
    problems = frontmatter_problems(path, frontmatter(text), vault)
    words = words_for(text)
    lines = text.split("\n")
    if words["terms"] not in lines:
        problems.append(f"glossary without a '{words['terms']}' section")
    for line_number, line in enumerate(lines, 1):
        if line.startswith("## ") and line not in words["sections"]:
            problems.append(
                f"L{line_number}: glossary section not in {list(words['sections'])}"
            )
    glossary = parse(path, text)
    seen = {}
    terms = {term_key(entry.term) for entry in glossary.entries}
    for entry in glossary.entries:
        key = term_key(entry.term)
        if key in seen:
            problems.append(
                f"L{entry.line}: term '{entry.term}' twice (first L{seen[key]})"
            )
        seen.setdefault(key, entry.line)
        if not entry.has_source:
            problems.append(
                f"L{entry.line}: term '{entry.term}' without a '{words['source']}' line"
            )
        for word in entry.avoid:
            if word in terms:
                problems.append(
                    f"L{entry.line}: '{word}' is both a term and a word to avoid"
                )
    return problems


# ---- Finding rejected words ----


def searchable_lines(text, markdown):
    """(line number, text) of the lines a rejected word may not appear in."""
    if markdown:
        # Keep the line count: replace each fenced block with as many empty lines.
        text = FENCED_CODE.sub(lambda block: "\n" * block.group(0).count("\n"), text)
    result = []
    for number, line in enumerate(text.split("\n"), 1):
        if markdown and line.lstrip().startswith(">"):
            continue
        line = QUOTED_TEXT.sub("", INLINE_CODE.sub("", line))
        if line.strip():
            result.append((number, line))
    return result


def word_pattern(word):
    """A rejected word as a whole word; a hyphen counts as part of a word."""
    return re.compile(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", re.IGNORECASE)


def avoid_hits(glossary, text, markdown=True):
    """(line, rejected word, term to use) for every rejected word in the text."""
    patterns = [
        (word_pattern(word), word, entry.term)
        for entry in glossary.entries
        for word in entry.avoid
    ]
    if not patterns:
        return []
    hits = []
    for number, line in searchable_lines(text, markdown):
        for pattern, word, term in patterns:
            if pattern.search(line):
                hits.append((number, word, term))
    return hits


def is_owner_material(path, text):
    parts = path.split("/")
    if any(part in MATERIAL_PARTS for part in parts[:-1]):
        return True
    return path.startswith(MATERIAL_PREFIXES) or bool(ESSAY_MARK.search(text))


def note_warnings(path, text, vault=VAULT):
    """Warnings for one note: rejected words of every glossary governing it."""
    if is_glossary_file(path) or is_owner_material(path, text):
        return []
    return [
        f"L{number}: '{word}' rejected by {glossary_path}, use '{term}'"
        for glossary_path, glossary in glossaries_for_note(path, vault)
        for number, word, term in avoid_hits(glossary, text)
    ]


def setup_scope(vault, config_files, scripts):
    """Absolute paths the setup glossary governs: config, scripts, setup/ docs.

    Memories keep history (old names in past decisions), so they are left out.
    """
    setup = os.path.join(vault, "setup")
    docs = []
    for root, _, names in os.walk(setup):
        for name in names:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, vault)
            if not name.endswith(".md") or relative.startswith(HISTORY_PREFIXES):
                continue
            if is_glossary_file(relative) or relative == MAP_FILE:
                continue
            docs.append(path)
    # config_lib passes Path objects; sorting needs one type.
    return sorted({str(path) for path in [*config_files, *scripts, *docs]})


def setup_problems(vault, config_files, scripts, shown):
    """Rejected setup words in the config, scripts and setup/ docs.

    config_files: config file paths except memories (config_lib.py decides
    what counts); scripts: the vault script paths; shown: path -> display text.
    """
    setup_path = os.path.join(vault, SETUP_GLOSSARY)
    if not os.path.isfile(setup_path):
        return []
    glossary = load(SETUP_GLOSSARY, vault)
    problems = []
    for path in setup_scope(vault, config_files, scripts):
        with open(path, encoding="utf-8", errors="replace") as file:
            text = file.read()
        markdown = str(path).endswith(".md")
        for number, word, term in avoid_hits(glossary, text, markdown):
            problems.append(
                f"{shown(path)}:{number}: '{word}' rejected by {SETUP_GLOSSARY}, use '{term}'"
            )
    return problems


# ---- The map ----


def map_list(vault=VAULT):
    """The generated list of the map: one line per glossary, with the folders
    it governs and its term count."""
    lines = []
    for path in glossary_paths(vault):
        with open(os.path.join(vault, path), encoding="utf-8") as file:
            text = file.read()
        name = os.path.basename(path)[:-3]
        folders = frontmatter(text).get("folders")
        scope = ", ".join(folders) if isinstance(folders, list) else "the setup"
        count = len(parse(path, text).entries)
        lines.append(f"- [[{path[:-3]}|{name}]]: {scope}; {count} terms")
    return "\n".join(lines) if lines else EMPTY_MAP_LINE


def rendered_map(text, vault=VAULT):
    """The map text with its list regenerated, or None without the section."""
    if not MAP_SECTION.search(text):
        return None
    return MAP_SECTION.sub(
        lambda match: match.group(1) + map_list(vault) + "\n", text, count=1
    )


def map_problems(vault=VAULT):
    """The map is missing, has no list section, or its list is out of date."""
    map_path = os.path.join(vault, MAP_FILE)
    if not os.path.isfile(map_path):
        return [f"{MAP_FILE} missing"] if glossary_paths(vault) else []
    with open(map_path, encoding="utf-8") as file:
        text = file.read()
    rendered = rendered_map(text, vault)
    if rendered is None:
        return [f"{MAP_FILE}: no '## Glossaries' section"]
    if rendered != text:
        return [f"{MAP_FILE}: list out of date, run glossary_check.py --map"]
    return []


def write_map(vault=VAULT):
    map_path = os.path.join(vault, MAP_FILE)
    with open(map_path, encoding="utf-8") as file:
        text = file.read()
    rendered = rendered_map(text, vault)
    if rendered is None:
        print(f"{MAP_FILE}: no '## Glossaries' section")
        return 1
    if rendered == text:
        print(f"{MAP_FILE}: unchanged")
    else:
        with open(map_path, "w", encoding="utf-8") as file:
            file.write(rendered)
        print(f"{MAP_FILE}: rewritten ({len(glossary_paths(vault))} glossaries)")
    return 0


# ---- Command line ----


def full_check():
    """Everything: formats, map, setup hits (problems), note hits (warnings)."""
    # Imported here: config_lib imports this module, and needs PyYAML.
    import config_lib

    context = config_lib.Context.real()
    problems = []
    for path in glossary_paths():
        with open(os.path.join(VAULT, path), encoding="utf-8") as file:
            problems += [f"{path}: {p}" for p in format_problems(path, file.read())]
    problems += misplaced_problems()
    problems += map_problems()
    problems += config_lib.glossary_setup_problems(context)

    warnings = []
    for root, dirs, names in os.walk(VAULT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "logs"]
        for name in names:
            if not name.endswith(".md"):
                continue
            path = os.path.relpath(os.path.join(root, name), VAULT)
            with open(os.path.join(VAULT, path), encoding="utf-8") as file:
                warnings += [f"{path}: {w}" for w in note_warnings(path, file.read())]

    for line in problems:
        print(line)
    for line in warnings:
        print("warning: " + line)
    print(f"glossary_check: {len(problems)} problems, {len(warnings)} warnings")
    return 1 if problems else 0


def main(arguments):
    if arguments == ["--map"]:
        return write_map()
    if arguments:
        print(
            f"glossary_check: unknown arguments {' '.join(arguments)}", file=sys.stderr
        )
        return 2
    return full_check()


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv[1:]))
