"""Shared checks of the Claude config: discovery of the config files plus a
registry of checks, used by config_check.py, config_audit.py and
config_selftest.py.

The config is every file that steers Claude in this vault: both CLAUDE.md
files, the global and vault rules, skills, agents, knowledge, memory, the
settings files and the ticket system.

How it stays modular:
- Nothing is listed by hand. Rules, skills, agents, knowledge, memories,
  settings files and script folders are found by scanning the disk, so a new
  one is covered the moment it exists.
- A check is one function with the @check decorator. The front ends run
  whatever the registry holds, so a new check needs no change in them.
- Every check works on a Context (the vault root and the home folder), so
  config_selftest.py can run it on a fake config with a planted defect. The
  self-test fails for a check that has no planted defect.

Levels:
- GATE: mechanical, no judgement needed. config_check.py runs these at every
  session close and exits 1 on any problem.
- REPORT: a candidate the config-reviewer agent confirms or dismisses.
- INFO: a measurement, never counted.

To add a check: write `def check_<name>(context, report)` below, decorate it
with @check(key, title, level), call report.add() for each problem and
report.note() for lines that are information only, then add its planted
defect to DEFECTS in config_selftest.py.

Usage: not run directly. See config_check.py (the gate), config_audit.py
(the report for the agent) and config_selftest.py (proof the checks work).
Reads: the config files, the vault tree and <repos> to resolve paths.
Never touches /mnt or /media (the NFS share is a hard mount).
Writes nothing, except write_coverage (only config_audit.py --record calls
it), which rewrites .claude/audit_coverage.yaml; the ticket check runs
`tickets.py show`, which only reads.
Needs: Python 3.8+, PyYAML (the vault-verify venv), git (content hashes of
the audit plan).
"""

import ast
import datetime
import functools
import importlib.util
import itertools
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import yaml

# glossary_check.py lives next to this file and holds the glossary logic.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossary_check  # noqa: E402

REAL_VAULT = Path(__file__).resolve().parent.parent

# Check levels (see the module docstring)
GATE = "gate"
REPORT = "report"
INFO = "info"

BYTES_PER_TOKEN = 4  # rough average for English and Romanian text: an estimate
SHINGLE_WORDS = 12  # a run this long shared by two files is rarely a coincidence
MAX_DUPLICATE_PAIRS = 25
LARGEST_SHOWN = 3  # largest files named per load group
STALE_MEMORY_DAYS = 14
STALE_CLAIM_DAYS = 2  # same limit as the "stale?" mark of tickets.py

# Load groups: when a file's text enters Claude's context
ALWAYS = "always loaded"
# Built-in and plugin skills are listed too, but have no file here to measure
LISTING = "vault and personal skill/agent descriptions (listed every session)"
PATH_SCOPED = "path-scoped rules"
ON_DEMAND = "on demand (skills, agents, knowledge, memory)"
GROUP_ORDER = [ALWAYS, LISTING, PATH_SCOPED, ON_DEMAND]

# Kinds of config file, for checks that cover only some of them
KIND_CLAUDE_MD = "claude_md"
KIND_MEMORY_INDEX = "memory_index"
KIND_GLOBAL_RULE = "global_rule"
KIND_VAULT_RULE = "vault_rule"
KIND_SKILL = "skill"
KIND_PERSONAL_SKILL = "personal_skill"
KIND_AGENT = "agent"
KIND_KNOWLEDGE = "knowledge"
KIND_MEMORY = "memory"
# The files that may name a script: everything except memory and the
# personal skills (the stale-name and unlisted-script checks read these)
STEERING_KINDS = {
    KIND_CLAUDE_MD,
    KIND_GLOBAL_RULE,
    KIND_VAULT_RULE,
    KIND_SKILL,
    KIND_AGENT,
    KIND_KNOWLEDGE,
}

# The budget of the always-loaded text is one number for everything that
# enters every session (both CLAUDE.md files, the global rules, MEMORY.md and
# the description of every skill and agent), because the cost is tokens per
# session whichever file holds them. It is not a constant here: it is the
# last line of this file under .claude/, one line per decision (date, bytes,
# reason), written only by `config_check.py --set-budget`. Until 2026-11-14
# each file had its own constant, set just above its size of the day, so
# every complete rule hit one, and room left in one file could not be used
# by another.
BUDGET_FILE_NAME = "budget.tsv"
BUDGET_FILE_HEADER = (
    "# Size budget of the always-loaded text, in bytes. One line per decision:\n"
    "# date <TAB> bytes <TAB> reason. The last line is the budget in force.\n"
    "# Written by `config_check.py --set-budget N --reason TEXT`; never by hand.\n"
)
ALWAYS_LOADED_LABEL = "always-loaded text"
# Path-scoped rules load one folder at a time, so a pool makes no sense for
# them; each gets its own cap. A rule near it is split, not the cap raised,
# unless the owner says so for one file: then it stands here with the reason.
FOLDER_RULE_BUDGET = 8_000
FOLDER_RULE_BUDGET_RAISED = {
    # "raise the math format with 100"; the |center line
    "math_format.md": 8_100,
}

# The handover file: git-ignored, written by `wrapup`, deleted by
# `close-session`; its absence is normal and it is never exported
TRANSIENT_FILES = {".claude/resume.md"}

# Top-level dot-folders of the vault that hold no vault scripts
NOT_SCRIPT_FOLDERS = {".git", ".obsidian", ".claude"}
SCRIPT_SUFFIXES = (".py", ".sh")
# Folders skipped while indexing trees for path lookups (build* is skipped too)
SKIPPED_DIRS = {".git", "__pycache__", "node_modules", "vendor", "_preview"}
# The claude.ai skill sync folder: skills not written in this setup
SYNCED_SKILLS_DIR = "synced"
# Mounts that can block forever (hard NFS mount): never stat a path there
UNSAFE_PREFIXES = ("/mnt/", "/media/")

# Phrases whose truth tends to expire
# ("not installed" has its own exact check: check_tool_claims)
AGING_PHRASES = [
    "for now",
    "so far",
    "parked",
    "todo",
    "at the moment",
    "currently",
    "deocamdata",
    "inca nu",
]
# Each phrase matched as whole words: a plain substring test let
# "currently" hit "concurrently" (ticket 152)
AGING_PATTERNS = {
    phrase: re.compile(rf"\b{re.escape(phrase)}\b") for phrase in AGING_PHRASES
}
# Phrases the ticket check already covers in a memory that is a ticket's ref
TICKET_COVERED_PHRASES = {"parked", "for now"}

BACKTICK_PATTERN = re.compile(r"`([^`\n]+)`")
# A token made only of path characters
PATH_CHARACTERS = re.compile(r"^[~./A-Za-z0-9_-]+$")
FILE_SUFFIXES = (
    ".md",
    ".py",
    ".sh",
    ".json",
    ".yaml",
    ".yml",
    ".svg",
    ".tsv",
    ".txt",
    ".js",
    ".css",
    ".tex",
    ".pdf",
)
# Marks of a placeholder rather than a real path
PLACEHOLDER_MARKS = ("<", ">", "*", "{", "NNN", "YYYY", "...", "$")
# A lone N standing for a number: prezentare-N/, prezN-harta.svg
NUMBER_PLACEHOLDER = re.compile(r"(?<=[-_a-z])N(?=[-_./]|$)|(?<=[-_])N")
# Frontmatter keys of memory files that every memory repeats (not content)
BOILERPLATE_KEYS = re.compile(
    r"^\s*(metadata|node_type|type|originSessionId|modified|name):"
)
# A trailing "#anchor" or ":line" after a path
PATH_TAIL = re.compile(r"(#.*|:\d+)$")
NAMED_TOOL_PATTERN = re.compile(
    r"`([a-z][a-z0-9-]+)`\s+(?:skill|agent)\b|\b(?:skill|agent)\s+`([a-z][a-z0-9-]+)`"
)
# Agent types built into Claude Code, named in the config without a file here
BUILT_IN_AGENTS = {
    "general-purpose",
    "explore",
    "plan",
    "web-fetch",
    "claude-code-guide",
    "statusline-setup",
    "fork",
}
WORD_PATTERN = re.compile(r"[a-z0-9]+")
MEMORY_LINK = re.compile(r"\]\(([^)]+\.md)\)")
WIKILINK = re.compile(r"\[\[([^\]|#]+)")
# "Not installed here: `ruff`, `mypy`": the tool names after it
NOT_INSTALLED = re.compile(r"not installed(?: here)?:([^.\n]*)", re.IGNORECASE)
# An existing tool described as still to come: "the future `essay-builder`"
FUTURE_TOOL = re.compile(r"\bfuture `([a-z][a-z0-9-]+)`", re.IGNORECASE)
# A memory saying its own rule now lives in the config: a duplicate of it
RESTATES_CONFIG = re.compile(
    r"\b(?:now|also) in\b[^.\n]{0,40}(?:CLAUDE\.md|rules/|`[^`]+\.md`)", re.IGNORECASE
)
# A memory description that announces work still to do ...
OPEN_WORDS = re.compile(r"\b(?:REMIND|ongoing|future|queued|running)\b", re.IGNORECASE)
# ... while the body says the work is over
DONE_WORDS = re.compile(r"\b(?:DONE|COMPLETE|finished)\b")
# Open work left in the notes of a closed ticket (prune deletes it later)
LEFTOVER_WORDS = re.compile(r"\b(?:open:|waiting|unverified|todo)", re.IGNORECASE)
# LaTeX listings in notes name their file in a "% file: <name>" comment
LATEX_FILE_COMMENT = re.compile(r"%\s*file:\s*([A-Za-z0-9_.-]+)")

# Script and data file names; note names (.md) are left out because config
# text uses them as placeholders too often.
NAME_PATTERN = re.compile(r"[A-Za-z0-9_.-]+\.(?:py|sh|tsv|txt)\b")
# Generic names used in examples inside the config, not real files.
EXAMPLE_NAMES = {
    "input.txt",
    "out.txt",
    "file.py",
    "script.sh",
    "link.txt",
    "CMakeLists.txt",
    "requirements.txt",
    "composer.json",
}

# A script name inside a backticked command, and the long options after it
SCRIPT_NAME = re.compile(r"[A-Za-z0-9_.-]+\.(?:py|sh)\b")
LONG_OPTION = re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*")
# A Bash allow rule of a settings file: Bash(<command>)
BASH_ALLOW_RULE = re.compile(r"^Bash\((.*)\)$")
# The variable Claude Code sets to the project root in hook commands
PROJECT_DIR_VARIABLE = re.compile(r"\$\{?CLAUDE_PROJECT_DIR\}?")
# Values the `model:` field of a skill or agent may hold; a full model id
# ("claude-...") is accepted too
MODEL_ALIASES = {"sonnet", "opus", "haiku", "fable", "inherit"}
# A tag list a rule ties to a set of note_check.py:
# (`MISC_TOPICS` in `note_check.py`: `ai-tools`, `linux`)
TAG_LIST = re.compile(
    r"`([A-Z][A-Z_]+)` in `note_check\.py`: ((?:`[a-z0-9-]+`(?:, )?)+)"
)
# A checklist file named in a table of a conduct.md: `python.md`
CHECKLIST_NAME = re.compile(r"^[a-z0-9_-]+\.md$")
# The opening "Shared by `a`, `b` and `c`" of a knowledge file
SHARED_BY = re.compile(
    r"^Shared by ((?:`[a-z0-9-]+`(?:, and | and |, )?)+)", re.MULTILINE
)
# A file this close to its budget (2%) is reported before it goes over
BUDGET_WARNING_SHARE = 0.02


# ---- Context, report and registry ----


@dataclass(frozen=True)
class Context:
    """Where the config lives. The real one is Context.real(); the self-test
    builds one over a fake vault and a fake home folder."""

    vault: Path
    home: Path
    show_sizes: bool = False  # load cost: also print every file with its size

    @classmethod
    def real(cls, show_sizes=False):
        return cls(vault=REAL_VAULT, home=Path.home(), show_sizes=show_sizes)

    @property
    def claude_dir(self):
        return self.vault / ".claude"

    @property
    def home_claude(self):
        return self.home / ".claude"

    @property
    def memory_dir(self):
        return self.claude_dir / "memory"

    @property
    def memory_index(self):
        return self.memory_dir / "MEMORY.md"

    @property
    def tickets_file(self):
        return self.claude_dir / "tickets.yaml"

    @property
    def audit_coverage_file(self):
        """The coverage record of config audits (config_audit.py --record)."""
        return self.claude_dir / "audit_coverage.yaml"

    @property
    def budget_file(self):
        return self.claude_dir / BUDGET_FILE_NAME

    @property
    def tickets_script(self):
        return self.vault / ".verificare" / "tickets.py"

    @property
    def git_repos_dir(self):
        """the owner's code repos: rules and memories name paths inside them."""
        return self.home / "Files" / "Git"

    def shown(self, path):
        """A short display form of a path: vault-relative, or under ~."""
        try:
            return str(path.relative_to(self.vault))
        except ValueError:
            pass
        try:
            return "~/" + str(path.relative_to(self.home))
        except ValueError:
            return str(path)


class Report:
    """What one check found: the lines to print and how many are problems."""

    def __init__(self):
        self.lines = []  # everything, in print order (the audit prints these)
        self.problems = []  # the counted lines alone (the gate prints these)

    @property
    def count(self):
        return len(self.problems)

    def note(self, text):
        """A line of information; printed by the audit, never counted."""
        self.lines.append(text)

    def add(self, text):
        """A problem (gate) or a candidate (report)."""
        self.lines.append(text)
        self.problems.append(text)


@dataclass(frozen=True)
class Check:
    key: str  # stable name, used by the self-test
    title: str  # section heading in the audit
    level: str  # GATE, REPORT or INFO
    function: object


CHECKS = []


def check(key, title, level):
    """Register a function as a check. Registration order = print order."""

    def register(function):
        CHECKS.append(Check(key, title, level, function))
        return function

    return register


def run_check(registered, context):
    """Run one check and return its Report."""
    report = Report()
    registered.function(context, report)
    return report


# ---- Reading files ----


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def frontmatter(path):
    """The YAML frontmatter of a Markdown file as a dict ({} when absent or broken)."""
    return frontmatter_of(read_text(path))


def frontmatter_of(text):
    """The YAML frontmatter of Markdown text as a dict ({} when absent or broken)."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    try:
        data = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def unfenced_lines(path):
    """(line number, line) of a Markdown file, code fences left out."""
    inside_fence = False
    for number, line in enumerate(read_text(path).splitlines(), start=1):
        if line.lstrip().startswith("```"):
            inside_fence = not inside_fence
            continue
        if not inside_fence:
            yield number, line


def content_text(path):
    """The file's text without the frontmatter keys every memory repeats."""
    lines = read_text(path).splitlines()
    if not lines or lines[0] != "---":
        return "\n".join(lines)
    kept = []
    in_frontmatter = True
    for number, line in enumerate(lines):
        if number > 0 and line == "---":
            in_frontmatter = False
        if in_frontmatter and BOILERPLATE_KEYS.match(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def load_settings(path):
    """A settings file as a dict; None when it is not valid JSON."""
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


# ---- Discovery: what exists on disk ----


def vault_rule_files(context):
    return sorted((context.claude_dir / "rules").glob("*.md"))


def global_rule_files(context):
    return sorted((context.home_claude / "rules").glob("*.md"))


def vault_skill_files(context):
    return sorted((context.claude_dir / "skills").glob("*/SKILL.md"))


def personal_skill_files(context):
    """SKILL.md of every personal skill, except the claude.ai synced folder."""
    found = sorted((context.home_claude / "skills").glob("*/SKILL.md"))
    return [skill for skill in found if skill.parent.name != SYNCED_SKILLS_DIR]


def skill_files(context):
    return vault_skill_files(context) + personal_skill_files(context)


def agent_files(context):
    return sorted((context.claude_dir / "agents").glob("*.md"))


def settings_files(context):
    """Every settings file that exists: vault, vault-local and global."""
    found = sorted(context.claude_dir.glob("settings*.json"))
    found += sorted(context.home_claude.glob("settings*.json"))
    return found


def spinner_tips_file(context):
    """The settings file whose spinner tips are scanned like config text."""
    return context.claude_dir / "settings.json"


def spinner_tips(context):
    """The strings of `spinnerTipsOverride.tips` in the vault settings.json.

    Each tip is shown to the owner and steers like a rule line, so the duplicate
    and broken-reference checks read them too (ticket 152, Q8).
    """
    path = spinner_tips_file(context)
    settings = load_settings(path) if path.exists() else None
    override = (settings or {}).get("spinnerTipsOverride") or {}
    tips = override.get("tips") if isinstance(override, dict) else None
    return [str(tip) for tip in tips] if isinstance(tips, list) else []


def script_folders(context):
    """Top-level dot-folders of the vault that hold scripts (.verificare, ...)."""
    folders = []
    for folder in sorted(context.vault.glob(".*")):
        if not folder.is_dir() or folder.name in NOT_SCRIPT_FOLDERS:
            continue
        if any(path.suffix in SCRIPT_SUFFIXES for path in folder.glob("*")):
            folders.append(folder)
    return folders


def vault_scripts(context):
    """Script name -> path, for the top-level scripts of the script folders."""
    scripts = {}
    for folder in script_folders(context):
        for path in sorted(folder.glob("*")):
            if path.suffix in SCRIPT_SUFFIXES:
                scripts[path.name] = path
    return scripts


def collect_config_files(context):
    """(path, load group, kind) of every config file, in a fixed order."""
    files = [
        (context.vault / "CLAUDE.md", ALWAYS, KIND_CLAUDE_MD),
        (context.home_claude / "CLAUDE.md", ALWAYS, KIND_CLAUDE_MD),
        (context.memory_index, ALWAYS, KIND_MEMORY_INDEX),
    ]
    for rule in global_rule_files(context):
        files.append((rule, ALWAYS, KIND_GLOBAL_RULE))
    for rule in vault_rule_files(context):
        # A rule without `paths:` loads in every session, like CLAUDE.md
        group = PATH_SCOPED if "paths" in frontmatter(rule) else ALWAYS
        files.append((rule, group, KIND_VAULT_RULE))
    for path in vault_skill_files(context):
        files.append((path, ON_DEMAND, KIND_SKILL))
    for path in personal_skill_files(context):
        files.append((path, ON_DEMAND, KIND_PERSONAL_SKILL))
    for path in agent_files(context):
        files.append((path, ON_DEMAND, KIND_AGENT))
    for path in sorted((context.claude_dir / "knowledge").rglob("*")):
        if path.is_file():
            files.append((path, ON_DEMAND, KIND_KNOWLEDGE))
    for path in sorted(context.memory_dir.glob("*.md")):
        if path != context.memory_index:
            files.append((path, ON_DEMAND, KIND_MEMORY))
    return [entry for entry in files if entry[0].exists()]


def config_paths(context):
    """The path of every config file."""
    return [path for path, _, _ in collect_config_files(context)]


def steering_texts(context):
    """path -> text of the Markdown files that may name a script."""
    return {
        path: read_text(path)
        for path, _, kind in collect_config_files(context)
        if kind in STEERING_KINDS and path.suffix == ".md"
    }


def tokens(byte_count):
    return byte_count // BYTES_PER_TOKEN


# What Claude pays to look at a picture: a visual token per patch of 28 x 28
# px, after the picture is scaled down to the limits below. The size of the
# file plays no part. Limits of Claude 4.7 and later models
# (platform.claude.com/docs/en/build-with-claude/vision, read 2026-12-31).
IMAGE_SUFFIXES = {".gif", ".jpeg", ".jpg", ".png", ".webp"}
PATCH_PX = 28
IMAGE_EDGE_PX_MAX = 2576
VISUAL_TOKENS_MAX = 4784


def webp_size(header):
    """(width, height) in px from the first 30 bytes of a WebP file, or None
    for any other content. The three forms: RFC 9649, sections 2.5 to 2.7."""
    if len(header) < 30 or header[:4] != b"RIFF" or header[8:12] != b"WEBP":
        return None
    form = header[12:16]
    if form == b"VP8 ":
        width = int.from_bytes(header[26:28], "little") & 0x3FFF
        height = int.from_bytes(header[28:30], "little") & 0x3FFF
        return width, height
    if form == b"VP8L":
        bits = int.from_bytes(header[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if form == b"VP8X":
        width = int.from_bytes(header[24:27], "little") + 1
        height = int.from_bytes(header[27:30], "little") + 1
        return width, height
    return None


def visual_tokens(path):
    """Tokens of a picture, an estimate: a very large one can come out a few
    patches off. The setup keeps its pictures as WebP; another format, or a
    damaged file, counts as the most a picture can cost."""
    with open(path, "rb") as file:
        size = webp_size(file.read(30))
    if size is None:
        return VISUAL_TOKENS_MAX
    scale = min(1, IMAGE_EDGE_PX_MAX / max(size))
    columns, rows = (math.ceil(side * scale / PATCH_PX) for side in size)
    return min(columns * rows, VISUAL_TOKENS_MAX)


def reading_size(path):
    """What reading a file costs, in bytes of text: its size, or for a
    picture the text that costs as many tokens."""
    if path.suffix.lower() in IMAGE_SUFFIXES:
        return visual_tokens(path) * BYTES_PER_TOKEN
    return path.stat().st_size


# ---- Load cost ----


def description_sizes(context):
    """(path, bytes of its description) for every skill and agent: the listing.

    A skill with `disable-model-invocation: true` is left out: Claude Code
    does not put its description in context (code.claude.com/docs/en/skills,
    "Description not in context, full skill loads when invoked").
    """
    sizes = []
    for path in skill_files(context) + agent_files(context):
        fields = frontmatter(path)
        if fields.get("disable-model-invocation") is True:
            continue
        description = str(fields.get("description", ""))
        sizes.append((path, len(description.encode("utf-8"))))
    return sizes


@check("load_cost", f"Load cost (tokens = bytes/{BYTES_PER_TOKEN}, an estimate)", INFO)
def check_load_cost(context, report):
    """Bytes on disk and estimated tokens per load group; a measurement, no
    candidates. A picture's tokens come from its size in pixels, so the
    largest files are the ones that cost most to read."""
    sizes_by_group = defaultdict(list)  # (reading size, bytes, path)
    for path, group, _ in collect_config_files(context):
        entry = (reading_size(path), path.stat().st_size, path)
        sizes_by_group[group].append(entry)
    for path, size in description_sizes(context):
        sizes_by_group[LISTING].append((size, size, path))

    for group in GROUP_ORDER:
        entries = sorted(sizes_by_group[group], reverse=True)
        total = sum(size for _, size, _ in entries)
        total_read = sum(read for read, _, _ in entries)
        largest = ", ".join(
            f"{context.shown(path)} {size:,} B"
            for _, size, path in entries[:LARGEST_SHOWN]
        )
        report.note(
            f"{group}: {len(entries)} files, {total:,} B,"
            f" ~{tokens(total_read):,} tokens"
            f" (largest: {largest})"
        )
        if context.show_sizes:
            for _, size, path in entries:
                report.note(f"    {size:>7,} B  {context.shown(path)}")


# ---- Budget of the always-loaded text ----


@dataclass(frozen=True)
class BudgetEntry:
    """One decision in the budget file."""

    date: str
    size: int  # bytes
    reason: str


@dataclass(frozen=True)
class LoadedPart:
    """One piece of text that enters every session."""

    path: Path
    size: int  # bytes
    description_only: bool  # a skill or agent: only its description loads

    def label(self, context):
        suffix = " (description)" if self.description_only else ""
        return context.shown(self.path) + suffix


def always_loaded_parts(context):
    """Everything that enters every session: the always-loaded files whole,
    and the description of every skill and agent. Found on disk, so a new
    skill, agent or unscoped rule is counted the day it exists."""
    parts = [
        LoadedPart(path, path.stat().st_size, False)
        for path, group, _ in collect_config_files(context)
        if group == ALWAYS
    ]
    parts += [LoadedPart(path, size, True) for path, size in description_sizes(context)]
    return parts


def always_loaded_total(context):
    return sum(part.size for part in always_loaded_parts(context))


def budget_entries(context):
    """The decisions in the budget file, oldest first ([] when there is none).
    Comment lines and lines that are not `date<TAB>bytes<TAB>reason` are skipped."""
    if not context.budget_file.exists():
        return []
    entries = []
    for line in read_text(context.budget_file).splitlines():
        fields = line.split("\t", 2)
        if line.startswith("#") or len(fields) != 3 or not fields[1].isdigit():
            continue
        entries.append(BudgetEntry(fields[0], int(fields[1]), fields[2]))
    return entries


def budget_in_force(context):
    """The latest decision, or None when no budget was ever set."""
    entries = budget_entries(context)
    return entries[-1] if entries else None


def set_budget(context, size, reason, today):
    """Append a decision to the budget file. Returns an error text, or None.

    A budget below the text already in use is refused: the gate would fail
    on the next run, and the fix for that is to move text out first.
    """
    reason = " ".join(reason.split())  # one line, no tabs: it is one TSV field
    if not reason:
        return "a reason is required (--reason)"
    in_use = always_loaded_total(context)
    if size < in_use:
        return f"{size:,} B is below the {in_use:,} B in use: move text out first"

    budget_file = context.budget_file
    text = read_text(budget_file) if budget_file.exists() else BUDGET_FILE_HEADER
    if not text.endswith("\n"):
        text += "\n"
    # Written beside the file and renamed over it, so a crash half-way
    # cannot leave a truncated budget file
    temporary = budget_file.with_name(budget_file.name + ".tmp")
    temporary.write_text(text + f"{today}\t{size}\t{reason}\n", encoding="utf-8")
    os.replace(temporary, budget_file)
    return None


def git_output(repo, *arguments):
    """Standard output of a read-only git command, or None when it fails."""
    result = subprocess.run(
        ["git", "-C", str(repo), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout if result.returncode == 0 else None


def size_at_last_commit(context, part):
    """Bytes the part had in the last commit of its repo; 0 for a file added
    since; None when there is nothing to compare with (a file git ignores,
    or no repo at all, as in the self-test's fake config)."""
    for repo in (context.vault, context.home_claude):
        try:
            relative = str(part.path.relative_to(repo))
        except ValueError:
            continue
        text = git_output(repo, "show", f"HEAD:{relative}")
        if text is None:
            is_new = bool(git_output(repo, "status", "--porcelain", "--", relative))
            return 0 if is_new else None
        if part.description_only:
            text = str(frontmatter_of(text).get("description", ""))
        return len(text.encode("utf-8"))
    return None


@check(
    "budget_use",
    "Always-loaded text: budget in force and growth since the last commit",
    INFO,
)
def check_budget_use(context, report):
    """What the budget is, how much of it is used, and which files grew or
    shrank since the last commit, so growth is seen during the session and
    not only when the gate fails at the close."""
    parts = always_loaded_parts(context)
    in_use = sum(part.size for part in parts)
    entry = budget_in_force(context)
    if entry is None:
        report.note(f"in use: {in_use:,} B (~{tokens(in_use):,} tokens); no budget set")
    else:
        report.note(
            f"in use: {in_use:,} B of {entry.size:,} B, {entry.size - in_use:,} B free"
            f" (~{tokens(in_use):,} tokens per session)"
        )
        report.note(f"budget set {entry.date}: {entry.reason}")

    changes = []
    compared = 0
    for part in parts:
        before = size_at_last_commit(context, part)
        if before is None:
            continue
        compared += 1
        if part.size != before:
            changes.append((part.size - before, part.label(context)))
    if not compared:
        report.note("since the last commit: no git history to compare with")
        return
    total_change = sum(change for change, _ in changes)
    report.note(f"since the last commit: {total_change:+,} B")
    for change, label in sorted(changes, reverse=True):
        report.note(f"    {change:>+7,} B  {label}")


# ---- Duplicates ----


def shingles(text):
    """Every run of SHINGLE_WORDS consecutive words, lower-cased."""
    words = WORD_PATTERN.findall(text.lower())
    return {
        " ".join(words[start : start + SHINGLE_WORDS])
        for start in range(len(words) - SHINGLE_WORDS + 1)
    }


def shared_passages(text, shared_runs):
    """Merge the shared runs found in text into passages.

    Overlapping runs count one shared sentence many times (a 30-word
    sentence is 19 runs), which once made a pair with ~650 B in common look
    like 63 duplicates. Returns (passages, bytes): the number of separate
    shared stretches and their approximate size, words plus one space each.
    """
    words = WORD_PATTERN.findall(text.lower())
    covered = [False] * len(words)
    for start in range(len(words) - SHINGLE_WORDS + 1):
        if " ".join(words[start : start + SHINGLE_WORDS]) in shared_runs:
            for index in range(start, start + SHINGLE_WORDS):
                covered[index] = True
    passages = sum(
        1
        for index, is_covered in enumerate(covered)
        if is_covered and (index == 0 or not covered[index - 1])
    )
    shared_bytes = sum(
        len(word) + 1 for word, is_covered in zip(words, covered) if is_covered
    )
    return passages, shared_bytes


@check("duplicates", f"Duplicates (shared passages of {SHINGLE_WORDS}+ words)", REPORT)
def check_duplicates(context, report):
    """File pairs that share passages, the pairs with most shared bytes first."""
    # path -> its text pieces; each spinner tip is its own piece, so no
    # 12-word run is made of the end of one tip and the start of the next
    pieces_by_path = {path: [content_text(path)] for path in config_paths(context)}
    tips = spinner_tips(context)
    if tips:
        pieces_by_path[spinner_tips_file(context)] = tips
    files_by_shingle = defaultdict(set)
    for path, pieces in pieces_by_path.items():
        for piece in pieces:
            for shingle in shingles(piece):
                files_by_shingle[shingle].add(path)

    shared_by_pair = defaultdict(list)
    for shingle, paths in files_by_shingle.items():
        ordered = sorted(paths)
        for first_index, first in enumerate(ordered):
            for second in ordered[first_index + 1 :]:
                shared_by_pair[(first, second)].append(shingle)

    # Pairs that repeat each other by design are counted, not listed: the
    # 2026-11-12 audit dismissed 20 of the 25 listed pairs as such siblings
    pairs = [
        (pair, shared)
        for pair, shared in shared_by_pair.items()
        if not are_siblings(context, *pair)
    ]
    sibling_count = len(shared_by_pair) - len(pairs)
    always_loaded = {
        path for path, group, _ in collect_config_files(context) if group == ALWAYS
    }

    # Size each pair once, measured in its first file, so the ranking and the
    # printed line use the same number
    sized_pairs = []
    for (first, second), shared in pairs:
        first_text = "\n".join(pieces_by_path[first])
        passages, shared_bytes = shared_passages(first_text, set(shared))
        sized_pairs.append(((first, second), shared, passages, shared_bytes))

    def rank(item):
        """Pairs with an always-loaded side first, then the most shared bytes."""
        (first, second), _, _, shared_bytes = item
        costs_every_session = first in always_loaded or second in always_loaded
        return (not costs_every_session, -shared_bytes)

    ranked = sorted(sized_pairs, key=rank)
    for (first, second), shared, passages, shared_bytes in ranked[:MAX_DUPLICATE_PAIRS]:
        example = min(shared)
        report.add(
            f"{context.shown(first)} <-> {context.shown(second)}:"
            f" {passages} passages, ~{shared_bytes:,} B,"
            f' e.g. "{example}"'
        )
    if len(ranked) > MAX_DUPLICATE_PAIRS:
        report.note(
            f"  + {len(ranked) - MAX_DUPLICATE_PAIRS} more pairs with fewer shared bytes"
        )
    if sibling_count:
        report.note(
            f"  + {sibling_count} sibling pairs not listed (folder rules, twin"
            " agents, memories of one family: alike by design)"
        )


def are_siblings(context, first, second):
    """True for two files that are alike by design: two folder rules, twin
    agents (essay-builder / essay-reviewer), memories of one family
    (x-book-doubts / y-book-doubts)."""
    rules_dir = context.claude_dir / "rules"
    if first.parent == rules_dir and second.parent == rules_dir:
        return True
    if first.parent != second.parent:
        return False
    first_parts = first.stem.rsplit("-", 1)
    second_parts = second.stem.rsplit("-", 1)
    if len(first_parts) < 2 or len(second_parts) < 2:
        return False
    same_start = first_parts[0] == second_parts[0]
    same_end = first_parts[1] == second_parts[1]
    return same_start or same_end


# ---- Broken references ----


def index_tree(context):
    """File and folder basename -> their paths: vault, ~/.claude, code repos."""
    index = defaultdict(list)
    roots = [
        context.vault,
        context.home_claude / "rules",
        context.home_claude / "skills",
        context.git_repos_dir,
    ]
    for root in roots:
        for folder, dir_names, file_names in os.walk(root):
            # Skipped folders are still indexed by name (a rule may name
            # `_preview/` or `synced/`); only their contents are left out
            for name in dir_names:
                index[name].append(str(Path(folder, name)))
            dir_names[:] = [
                name
                for name in dir_names
                if name not in SKIPPED_DIRS
                and name != SYNCED_SKILLS_DIR
                and not name.startswith("build")
            ]
            for name in file_names:
                index[name].append(str(Path(folder, name)))
    return index


def path_candidate(token):
    """The token as a path to look up, or None when it is not a path reference."""
    token = PATH_TAIL.sub("", token)
    if not token or not PATH_CHARACTERS.match(token):
        return None
    if any(mark in token for mark in PLACEHOLDER_MARKS):
        return None
    if NUMBER_PLACEHOLDER.search(token):
        return None
    if token in EXAMPLE_NAMES:
        return None  # a generic name used as an example, not a real file
    if token in TRANSIENT_FILES:
        return None  # comes and goes between sessions: its absence is normal
    if "/" not in token and token.startswith((".", "-")):
        return None  # a bare extension or name ending: `.tex`, `-schelet.md`
    if token.startswith("/") and token.count("/") < 2:
        return None  # a slash command such as `/clear`, not an absolute path
    if token.endswith(FILE_SUFFIXES):
        return token
    # Without a file suffix, only clear folder paths count (not "on/off", "TCP/IP")
    if "/" in token and (token.endswith("/") or token.startswith((".", "~/", "/"))):
        return token
    return None


def reference_exists(context, token, config_path, index):
    """True when the path exists, read from the places a config line can mean."""
    if token.startswith(UNSAFE_PREFIXES):
        return True  # never stat the NFS share; the agent judges these by hand
    bare = token.rstrip("/")
    if bare.startswith("~/"):
        places = [context.home / bare[2:]]
    elif bare.startswith("/"):
        places = [Path(bare)]
    else:
        places = [
            context.vault / bare,
            context.home_claude / bare,
            context.claude_dir / bare,
            config_path.parent / bare,
        ]
        # A path inside one of the code repos, written relative to the repo
        if context.git_repos_dir.is_dir():
            places += [repo / bare for repo in context.git_repos_dir.iterdir()]
    if any(place.exists() for place in places):
        return True
    # A bare name or a partial path: any indexed path that ends with it
    name = bare.split("/")[-1]
    return any(path.endswith(bare) for path in index.get(name, ()))


def known_tool_names(context):
    """Names of the skills and agents that exist, plus the built-in agent types."""
    names = set(BUILT_IN_AGENTS)
    names.update(path.parent.name for path in skill_files(context))
    names.update(path.stem for path in agent_files(context))
    return names


def names_in_latex_listings(context):
    """File names that vault notes give in "% file:" comments of LaTeX listings."""
    names = set()
    for folder, dir_names, file_names in os.walk(context.vault):
        dir_names[:] = [name for name in dir_names if not name.startswith(".")]
        for file_name in file_names:
            if file_name.endswith(".md"):
                text = read_text(Path(folder, file_name))
                names.update(LATEX_FILE_COMMENT.findall(text))
    return names


@check(
    "broken_references",
    "Broken references (backticked paths and skill/agent names)",
    REPORT,
)
def check_broken_references(context, report):
    """Backticked paths found nowhere, tool names with no file, "future" tools.
    The spinner tips of settings.json are read as lines too ("tip N")."""
    known = (
        index_tree(context),
        known_tool_names(context),
        names_in_latex_listings(context),
    )
    for path in config_paths(context):
        if path.suffix != ".md":
            continue
        for number, line in unfenced_lines(path):
            place = f"{context.shown(path)}:{number}"
            line_reference_problems(context, report, place, line, path, known)
    tips_path = spinner_tips_file(context)
    for number, tip in enumerate(spinner_tips(context), start=1):
        place = f"{context.shown(tips_path)}: tip {number}"
        line_reference_problems(context, report, place, tip, tips_path, known)


def line_reference_problems(context, report, place, line, path, known):
    """The broken-reference tests on one line of `path`; `known` holds the
    path index, the skill and agent names and the LaTeX listing names."""
    index, tool_names, latex_listing_names = known
    for token in BACKTICK_PATTERN.findall(line):
        candidate = path_candidate(token)
        if not candidate or candidate in latex_listing_names:
            continue
        if f"e.g. `{token}`" in line:
            continue  # the text itself calls it an example
        if not reference_exists(context, candidate, path, index):
            report.add(f"{place}: path `{candidate}` not found")
    for name in FUTURE_TOOL.findall(line):
        if name in tool_names:
            report.add(f"{place}: `{name}` exists, yet called future")
    for match in NAMED_TOOL_PATTERN.finditer(line):
        name = match.group(1) or match.group(2)
        if name not in tool_names:
            report.add(f"{place}: skill/agent `{name}` has no file here")


# ---- Wording that ages ----


@check("aging_wording", "Wording that ages", REPORT)
def check_aging_wording(context, report):
    """Phrases whose truth tends to expire: one line per file and phrase."""
    ticket_refs = {
        context.vault / str(ticket.get("ref"))
        for ticket in load_tickets(context)
        if ticket.get("ref")
    }
    for path in config_paths(context):
        lines_by_phrase = defaultdict(list)
        for number, line in unfenced_lines(path):
            lowered = line.lower()
            for phrase, pattern in AGING_PATTERNS.items():
                if pattern.search(lowered):
                    lines_by_phrase[phrase].append(str(number))
        for phrase, numbers in lines_by_phrase.items():
            # A memory that is a ticket's ref: the ticket check reports its state
            if path in ticket_refs and phrase in TICKET_COVERED_PHRASES:
                continue
            report.add(
                f'{context.shown(path)}: "{phrase}" on line {", ".join(numbers)}'
            )


# ---- Gate: section names and voice ----

# The three ways a config file points at a section of a CLAUDE.md by name:
# "CLAUDE.md (Notes, Vault structure)", "`CLAUDE.md`, Sources" and
# "the vault Sources rule". A renamed section leaves these behind
#.
SECTIONS_IN_PARENTHESES = re.compile(r"CLAUDE\.md`? \(([^()]+)\)")
SECTION_AFTER_COMMA = re.compile(r"CLAUDE\.md`?, ([A-Z][A-Za-z ]*[a-z])(?=[:;.)]|$)")
SECTION_AS_RULE_NAME = re.compile(r"\bvault ([A-Z][a-z]+(?: [a-z]+)?) rule\b")
# A section name starts with a capital and holds only letters and spaces, so
# "" and "(custom subagents load it)" are not taken for one
SECTION_NAME_SHAPE = re.compile(r"[A-Z][A-Za-z ]*[a-z]$")
MAX_SECTION_NAME_WORDS = 4
MARKDOWN_HEADING = re.compile(r"^#{1,6} +(.+?)\s*$")
# "code I (Claude) write": in the rule files "I" is the owner and "you" is Claude
FIRST_PERSON_FOR_CLAUDE = re.compile(r"\b(?:I|me|my|mine|myself) \(Claude\)")


def claude_md_files(context):
    """The global and the vault CLAUDE.md, whichever exist."""
    candidates = [context.home_claude / "CLAUDE.md", context.vault / "CLAUDE.md"]
    return [path for path in candidates if path.is_file()]


def claude_md_section_names(context):
    """Lowercase headings of both CLAUDE.md files.

    Headings only: a bold lead-in inside a section would let an old section
    name pass when the new text happens to start a bullet with the same word.
    """
    names = set()
    for path in claude_md_files(context):
        for line in read_text(path).splitlines():
            heading = MARKDOWN_HEADING.match(line)
            if heading:
                names.add(heading.group(1).lower())
    return names


def named_sections(line):
    """The CLAUDE.md section names one line refers to."""
    names = []
    for inside in SECTIONS_IN_PARENTHESES.findall(line):
        # "Sources: bibliography or links" is cited by its part before the colon
        items = [item.split(":")[0].strip() for item in inside.split(",")]
        # One item of another shape means the parenthesis is not a section list
        if all(SECTION_NAME_SHAPE.match(item) for item in items):
            names += items
    names += SECTION_AFTER_COMMA.findall(line)
    names += SECTION_AS_RULE_NAME.findall(line)
    return [name for name in names if len(name.split()) <= MAX_SECTION_NAME_WORDS]


@check("section_names", "Gate: CLAUDE.md sections named that do not exist", GATE)
def check_section_names(context, report):
    """A reference to a CLAUDE.md section by a name no heading starts with."""
    sections = claude_md_section_names(context)
    # The setup's own docs list the sections they were written from
    setup_notes = sorted((context.vault / "setup").glob("*.md")) + sorted(
        (context.vault / "setup" / "docs").glob("*.md")
    )
    for path in config_paths(context) + setup_notes:
        if path.suffix != ".md":
            continue
        for number, line in unfenced_lines(path):
            for name in named_sections(line):
                known = any(section.startswith(name.lower()) for section in sections)
                if not known:
                    report.add(
                        f"{context.shown(path)}:{number}: CLAUDE.md has no section '{name}'"
                    )


@check("claude_voice", "Gate: first person used for Claude in rule files", GATE)
def check_claude_voice(context, report):
    """ "I (Claude)" in a file where "I" is the owner: the next bare "I" is ambiguous."""
    rule_files = (
        claude_md_files(context)
        + global_rule_files(context)
        + vault_rule_files(context)
    )
    for path in rule_files:
        for number, line in unfenced_lines(path):
            for marker in FIRST_PERSON_FOR_CLAUDE.findall(line):
                report.add(
                    f'{context.shown(path)}:{number}: "{marker}": write "you" for Claude'
                )


@check("tool_claims", "Tools said to be missing that are installed", REPORT)
def check_tool_claims(context, report):
    """ "Not installed" claims about tools that shutil.which finds."""
    for path in config_paths(context):
        for number, line in unfenced_lines(path):
            for claim in NOT_INSTALLED.findall(line):
                for tool in BACKTICK_PATTERN.findall(claim):
                    tool_name = tool.split()[0]
                    location = shutil.which(tool_name)
                    if location:
                        report.add(
                            f"{context.shown(path)}:{number}:"
                            f" `{tool_name}` is at {location}"
                        )


# ---- Memory ----


def memory_links(context, path):
    """Memory files a memory file points to, by Markdown link or [[name]]."""
    text = read_text(path)
    memory_dir = context.memory_dir
    targets = {memory_dir / Path(link).name for link in MEMORY_LINK.findall(text)}
    targets.update(memory_dir / f"{name.strip()}.md" for name in WIKILINK.findall(text))
    return {target for target in targets if target.exists()}


def last_modified(path):
    """The memory's `metadata.modified` date, else the file's own mtime."""
    metadata = frontmatter(path).get("metadata") or {}
    stamp = str(metadata.get("modified", "")) if isinstance(metadata, dict) else ""
    try:
        return datetime.date.fromisoformat(stamp[:10])
    except ValueError:
        return datetime.date.fromtimestamp(path.stat().st_mtime)


def memory_content_problems(context, report, path, today):
    """What one memory's own text suggests is stale."""
    data = frontmatter(path)
    metadata = data.get("metadata") or {}
    memory_type = metadata.get("type") if isinstance(metadata, dict) else None
    description = str(data.get("description", ""))
    body = content_text(path).split("\n---", 1)[-1]
    name = context.shown(path)

    if OPEN_WORDS.search(description) and DONE_WORDS.search(body):
        report.add(f"{name}: description announces open work, body says done")
    restated = RESTATES_CONFIG.search(body)
    if restated:
        report.add(f'{name}: says its rule is in the config ("{restated.group(0)}")')
    # Reference memories (book doubts, pointers) do not age with time
    modified = last_modified(path)
    if memory_type != "reference" and (today - modified).days >= STALE_MEMORY_DAYS:
        report.add(f"{name}: old, last modified {modified}")


@check("memory", f"Memory (old = not modified for {STALE_MEMORY_DAYS} days)", REPORT)
def check_memory(context, report):
    """Index lines without a file, unreachable memories, stale memory content."""
    memory_dir = context.memory_dir
    index_path = context.memory_index
    index_text = read_text(index_path) if index_path.exists() else ""
    for link in MEMORY_LINK.findall(index_text):
        if not (memory_dir / link).exists():
            report.add(
                f"{context.shown(index_path)}: index line points to missing {link}"
            )

    # Reachable = listed in the index, or linked from a listed memory (index memories)
    listed = {memory_dir / link for link in MEMORY_LINK.findall(index_text)}
    reachable = set(listed)
    for path in listed:
        if path.exists():
            reachable |= memory_links(context, path)

    today = datetime.date.today()
    for path in sorted(memory_dir.glob("*.md")):
        if path == index_path:
            continue
        if path not in reachable:
            report.add(
                f"{context.shown(path)}: no index line and no index memory links to it"
            )
        memory_content_problems(context, report, path, today)


# ---- Ticket system ----


@dataclass(frozen=True)
class RegisteredHook:
    """One hook entry of a settings file."""

    settings: Path
    event: str
    matcher: str
    command: str  # the command line, with `args` appended when it has them
    timeout: object  # seconds; None when the entry has no `timeout`
    on_failure: str  # `onFailure`: block, continue, or "" when unset


def registered_hooks(context):
    """Every hook of every settings file, as RegisteredHook."""
    found = []
    for settings in settings_files(context):
        hooks = (load_settings(settings) or {}).get("hooks") or {}
        for event, entries in hooks.items():
            for entry in entries:
                for hook in entry.get("hooks", []):
                    command = hook.get("command", "")
                    if hook.get("args"):
                        command += " " + shlex.join(hook["args"])
                    found.append(
                        RegisteredHook(
                            settings,
                            event,
                            entry.get("matcher", ""),
                            command,
                            hook.get("timeout"),
                            hook.get("onFailure", ""),
                        )
                    )
    return found


def hook_commands(context):
    """(settings file, event, matcher, command) of every hook in the settings files."""
    return [
        (hook.settings, hook.event, hook.matcher, hook.command)
        for hook in registered_hooks(context)
    ]


def session_start_text(context):
    """The ticket text a session starts with (`show` = `welcome` without writing)."""
    if not context.tickets_script.exists():
        return ""
    result = subprocess.run(
        [sys.executable, str(context.tickets_script), "show"],
        cwd=context.vault,
        env={**os.environ, "NO_COLOR": "1"},
        capture_output=True,
        text=True,
    )
    return result.stdout


def load_tickets(context):
    """The tickets of the queue file as a list of dicts."""
    if not context.tickets_file.exists():
        return []
    queue = yaml.safe_load(read_text(context.tickets_file)) or []
    return queue.get("tickets", []) if isinstance(queue, dict) else queue


def open_ticket_problems(context, report, tickets):
    """Missing refs and stale claims of open tickets; returns the refs in use."""
    open_refs = set()
    today = datetime.date.today()
    for ticket in tickets:
        status = ticket.get("status")
        if status not in ("open", "claimed", "blocked"):
            continue
        label = f"#{ticket.get('id')} ({status})"
        ref = ticket.get("ref")
        if ref:
            open_refs.add(ref)
            if not (context.vault / ref).exists():
                report.add(f"{label}: ref {ref} does not exist")
        claimed = str(ticket.get("claimed", ""))
        if status == "claimed" and claimed:
            age = (today - datetime.date.fromisoformat(claimed[:10])).days
            if age >= STALE_CLAIM_DAYS:
                report.add(f"{label}: claimed {age} days ago by {ticket.get('owner')}")
    return open_refs


def closed_ticket_problems(context, report, tickets, open_refs):
    """Open work left in closed tickets; ref memories only closed tickets use."""
    closed_ids_by_ref = defaultdict(list)
    for ticket in tickets:
        if ticket.get("status") not in ("done", "cancelled"):
            continue
        ref = ticket.get("ref")
        if LEFTOVER_WORDS.search(str(ticket.get("notes", ""))):
            report.add(
                f"#{ticket.get('id')} ({ticket.get('status')}): notes hold open work"
            )
        # A ref memory that only closed tickets point to may hold finished detail
        if ref and ref not in open_refs and (context.vault / ref).exists():
            closed_ids_by_ref[ref].append(f"#{ticket.get('id')}")
    for ref, ticket_ids in closed_ids_by_ref.items():
        report.add(f"{ref}: ref of closed tickets only ({', '.join(ticket_ids)})")


@check("tickets", "Ticket system", REPORT)
def check_tickets(context, report):
    """The hooks and the session-start text (information), then ticket state."""
    for settings, event, matcher, command in hook_commands(context):
        matcher_text = f" [{matcher}]" if matcher else ""
        report.note(f"hook {context.shown(settings)} {event}{matcher_text}: {command}")
    start_text = session_start_text(context)
    report.note(
        f"session-start ticket text: {len(start_text.encode('utf-8')):,} B,"
        f" {len(start_text.splitlines())} lines (sent once per session)"
    )
    tickets = load_tickets(context)
    open_refs = open_ticket_problems(context, report, tickets)
    closed_ticket_problems(context, report, tickets, open_refs)


# ---- Script options named in the config ----


@check("script_options", "Script options the script does not have", REPORT)
def check_script_options(context, report):
    """A `script.py --option` in the config whose script never mentions --option.

    Only options inside the same backticks as the script name are read, so an
    option of another tool on the same line is not blamed on the script.
    """
    scripts = vault_scripts(context)
    script_texts = {}
    for path in config_paths(context):
        if path.suffix != ".md":
            continue
        for number, line in unfenced_lines(path):
            for span in BACKTICK_PATTERN.findall(line):
                names = [name for name in SCRIPT_NAME.findall(span) if name in scripts]
                if len(names) != 1:
                    continue  # no vault script, or two: the owner is unclear
                name = names[0]
                if name not in script_texts:
                    script_texts[name] = read_text(scripts[name])
                # Options before the name belong to another command in the
                # span (`flatpak-spawn --host ... script.py`)
                after_name = span[span.index(name) + len(name) :]
                for option in LONG_OPTION.findall(after_name):
                    if option not in script_texts[name]:
                        report.add(
                            f"{context.shown(path)}:{number}:"
                            f" `{name}` has no option {option}"
                        )


# ---- Gate: stale names, unlisted scripts, budgets ----


def existing_names(context):
    """Basenames of every file in the vault, ~/.local/bin and ~/.claude top level."""
    names = {path.name for path in context.vault.rglob("*") if path.is_file()}
    names |= {path.name for path in (context.home / ".local/bin").glob("*")}
    names |= {path.name for path in context.home_claude.glob("*") if path.is_file()}
    return names


def is_placeholder(name):
    """True for names cut out of a template like `<name>_check.py`."""
    return name.startswith(("_", ".", "-")) or name in EXAMPLE_NAMES


# The files whose backticked `.claude/...` paths must exist in the vault
# (ticket 152, Q2): CLAUDE.md is left out, as the grill named these four
VAULT_CLAUDE_PATH_KINDS = {
    KIND_GLOBAL_RULE,
    KIND_VAULT_RULE,
    KIND_SKILL,
    KIND_AGENT,
    KIND_KNOWLEDGE,
}
VAULT_CLAUDE_PREFIX = ".claude/"


def missing_vault_claude_paths(context, text):
    """Backticked paths starting with .claude/ that do not exist under the
    vault root. Resolved against the vault only, never ~/, so a path that
    exists only in ~/.claude is reported too. Placeholders are skipped by
    path_candidate (`<name>`, `*`, `YYYY`, a lone N), and so are the TRANSIENT_FILES."""
    missing = set()
    for token in BACKTICK_PATTERN.findall(text):
        candidate = path_candidate(token)
        if not candidate or not candidate.startswith(VAULT_CLAUDE_PREFIX):
            continue
        if not (context.vault / candidate.rstrip("/")).exists():
            missing.add(candidate)
    return sorted(missing)


@check(
    "stale_names", "Gate: script, data file and .claude/ paths that exist nowhere", GATE
)
def check_stale_names(context, report):
    existing = existing_names(context)
    for path, text in steering_texts(context).items():
        for name in sorted(set(NAME_PATTERN.findall(text))):
            if not is_placeholder(name) and name not in existing:
                report.add(f"stale reference in {context.shown(path)}: {name}")
    for path, _, kind in collect_config_files(context):
        if kind not in VAULT_CLAUDE_PATH_KINDS or path.suffix != ".md":
            continue
        for name in missing_vault_claude_paths(context, read_text(path)):
            report.add(f"missing vault path in {context.shown(path)}: {name}")


@check("unlisted_scripts", "Gate: scripts that no config file names", GATE)
def check_unlisted_scripts(context, report):
    all_config = "\n".join(steering_texts(context).values())
    for name, path in sorted(vault_scripts(context).items(), key=lambda item: item[1]):
        if name not in all_config:
            report.add(f"script named in no config file: {path.parent.name}/{name}")


def budget_items(context):
    """(label, size in bytes, budget) of everything that has a size budget."""
    items = []
    entry = budget_in_force(context)
    if entry is not None:
        items.append((ALWAYS_LOADED_LABEL, always_loaded_total(context), entry.size))
    for rule in vault_rule_files(context):
        cap = FOLDER_RULE_BUDGET_RAISED.get(rule.name, FOLDER_RULE_BUDGET)
        items.append((context.shown(rule), rule.stat().st_size, cap))
    return items


@check(
    "budgets",
    "Gate: size budget of the always-loaded text, size cap of each folder rule",
    GATE,
)
def check_budgets(context, report):
    if budget_in_force(context) is None:
        report.add(
            f"no budget set: {context.shown(context.budget_file)} has no entry"
            " (config_check.py --set-budget)"
        )
    for label, size, budget in budget_items(context):
        if size <= budget:
            continue
        if label == ALWAYS_LOADED_LABEL:
            # The two ways out, in the order ~/.claude/CLAUDE.md gives them
            advice = (
                "move detail out, or raise it on the owner's word"
                " (config_check.py --set-budget; config_audit.py shows what grew)"
            )
        else:
            advice = "split the rule or move detail out; raised only on the owner's word"
        report.add(f"over budget: {label} {size} B > {budget} B: {advice}")


# ---- Gate: rule paths ----


@check("rule_paths", "Gate: rule `paths:` patterns that match nothing", GATE)
def check_rule_paths(context, report):
    """A path-scoped rule whose pattern matches no file never loads."""
    for rule in vault_rule_files(context):
        patterns = frontmatter(rule).get("paths")
        if patterns is None:
            continue
        name = context.shown(rule)
        if not isinstance(patterns, list) or not all(
            isinstance(pattern, str) for pattern in patterns
        ):
            report.add(f"{name}: `paths:` is not a list of patterns")
            continue
        for pattern in patterns:
            if next(context.vault.glob(pattern), None) is None:
                report.add(f'{name}: paths pattern "{pattern}" matches nothing')


# ---- Gate: settings ----


def allow_rule_problems(report, name, settings):
    """Bash allow rules with a `*` anywhere but the end.

    `*` also matches spaces, so one before the end lets injected options
    through without a prompt (~/.claude/rules/shell-and-permissions.md).
    """
    permissions = settings.get("permissions") or {}
    for rule in permissions.get("allow", []):
        match = BASH_ALLOW_RULE.match(str(rule))
        if not match:
            continue
        command = match.group(1)
        if command.endswith(" *"):
            command = command[:-2]
        if "*" in command:
            report.add(f"{name}: allow rule with * before the end: {rule}")


def command_paths(context, command):
    """The file paths a hook or status-line command names."""
    expanded = PROJECT_DIR_VARIABLE.sub(str(context.vault), command)
    try:
        words = shlex.split(expanded)
    except ValueError:
        return []
    paths = []
    for word in words:
        if word.startswith("~/"):
            word = str(context.home / word[2:])
        if word.startswith("/") and not word.startswith(UNSAFE_PREFIXES):
            paths.append(Path(word))
    return paths


def settings_commands(settings):
    """(label, command) of every hook and of the status line in one settings dict."""
    commands = []
    for event, entries in (settings.get("hooks") or {}).items():
        for entry in entries:
            for hook in entry.get("hooks", []):
                commands.append((f"hook {event}", hook.get("command", "")))
    status_line = settings.get("statusLine") or {}
    if status_line.get("command"):
        commands.append(("statusLine", status_line["command"]))
    return commands


@check("settings", "Gate: settings files", GATE)
def check_settings(context, report):
    """Invalid JSON, unsafe allow rules, commands and folders that do not exist."""
    for path in settings_files(context):
        name = context.shown(path)
        settings = load_settings(path)
        if settings is None:
            report.add(f"{name}: not valid JSON")
            continue
        allow_rule_problems(report, name, settings)
        for label, command in settings_commands(settings):
            for named in command_paths(context, command):
                if not named.exists():
                    report.add(f"{name}: {label} names missing {named}")
        permissions = settings.get("permissions") or {}
        folders = [
            str(folder) for folder in permissions.get("additionalDirectories", [])
        ]
        for folder in folders:
            unsafe = folder.startswith(UNSAFE_PREFIXES)
            if not unsafe and not Path(folder).expanduser().exists():
                report.add(f"{name}: additional directory missing: {folder}")
            # A folder inside another listed folder is already readable
            for other in folders:
                if other != folder and Path(other) in Path(folder).parents:
                    report.add(
                        f"{name}: additional directory {folder} is inside {other}"
                    )


# ---- Gate: hook headers (ticket 170) ----

# A hook script states in its docstring, or in the comment block that opens a
# shell script, what each of its hooks does:
#
#   Hook: PostToolUse (Edit|Write)
#   Blocks: nothing
#   On failure: allow, a broken check must not stop work
#   Timeout: 30 s
#   Self-test: .verificare/hooks_selftest.py
#   Needed because: notes were edited without a check
#
# "no matcher" stands for a hook that runs on every occurrence of its event. A
# script whose subcommands are separate hooks names one per block, as in
# `Hook sync: UserPromptSubmit (no matcher)`. A longer value continues on
# indented lines; an empty line ends the block.
HOOK_LINE = re.compile(r"Hook(?: (\S+))?: (\w+) \((.+)\)")
NO_MATCHER = "no matcher"
MATCH_ALL = ("", "*")  # matchers that match everything, like no matcher at all
# Field -> (the form of its value, that form in words)
HOOK_FIELDS = {
    "Blocks": (re.compile(r".+"), 'what it stops, or "nothing"'),
    "On failure": (re.compile(r"(?:block|allow), .+"), "block or allow, then why"),
    "Timeout": (re.compile(r"\d+ s"), "N s"),
    "Self-test": (re.compile(r".+"), "the path of a script"),
    "Needed because": (re.compile(r".*\d{4}-\d{2}-\d{2}.*"), "evidence with a date"),
}


@dataclass
class HookHeader:
    """One header block of a hook script."""

    subcommand: str  # None when the whole script is one hook
    event: str
    matcher: str
    fields: dict  # field name -> value


def header_text(path):
    """A script's docstring (Python) or opening comment block (shell)."""
    if path.suffix == ".py":
        return module_docstring(path)
    lines = []
    for line in read_text(path).splitlines()[1:]:  # line 0 is the shebang
        if not line.startswith("#"):
            break
        lines.append(re.sub(r"^# ?", "", line))
    return "\n".join(lines)


def hook_headers(text):
    """The HookHeader blocks of a script's header text."""
    headers = []
    is_inside = False
    field = None
    for line in text.splitlines():
        hook_line = HOOK_LINE.fullmatch(line.rstrip())
        if hook_line:
            headers.append(HookHeader(*hook_line.groups(), fields={}))
            is_inside = True
            field = None
        elif not line.strip():
            is_inside = False
        elif is_inside and field and line.startswith(" "):
            headers[-1].fields[field] += " " + line.strip()
        elif is_inside:
            field, _, value = line.partition(":")
            headers[-1].fields[field] = value.strip()
    return headers


# What a hook command runs. One command line holds several simple commands
# ("test || run"); a script counts as run when it is the program itself or
# what an interpreter is given, never as an argument of something else.
COMMAND_SEPARATORS = ";|&()\n"
SHELL = re.compile(r"bash|dash|sh|zsh")
INTERPRETER = re.compile(rf"(?:python|node|perl|ruby)[\d.]*|{SHELL.pattern}|source|\.")
# Words that may stand before the program, and their arguments
COMMAND_PREFIXES = set(
    "! { if then elif else do while until command env exec nice nohup sudo time"
    " timeout".split()
)
PREFIX_ARGUMENT = re.compile(r"\w+=.*|-.*|\d+[smhd]?", re.DOTALL)
SHELL_CODE_OPTION = re.compile(r"-[a-z]*c")


@dataclass(frozen=True)
class ScriptRun:
    """One script a hook command runs."""

    path: str
    arguments: list
    is_guarded: bool  # runs only when the file exists: [ ! -f X ] || python X


def simple_commands(command):
    """(separator before it, words) of each simple command in a command line."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=COMMAND_SEPARATORS)
    lexer.whitespace = " \t\r"  # a line break separates commands
    lexer.whitespace_split = True
    lexer.commenters = ""
    found = [("", [])]
    for token in lexer:
        if token and set(token) <= set(COMMAND_SEPARATORS):
            found.append((token, []))
        else:
            found[-1][1].append(token)
    return found


def expand_home(context, word):
    return str(context.home / word[2:]) if word.startswith("~/") else word


def without_prefixes(words):
    """The words of a simple command from its program on."""
    while words and (
        words[0] in COMMAND_PREFIXES or PREFIX_ARGUMENT.fullmatch(words[0])
    ):
        words = words[1:]
    return words


def script_words(words):
    """The script a simple command runs and its arguments; [] when it runs
    another kind of program."""
    if Path(words[0]).suffix in SCRIPT_SUFFIXES:
        return words
    program = words[0] if words[0] == "." else Path(words[0]).name
    if not INTERPRETER.fullmatch(program):
        return []
    words = words[1:]
    while words and words[0].startswith("-"):
        if words[0] in ("-c", "-m"):
            return []  # inline code or a module, no script file
        words = words[1:]
    return words


def script_runs(context, command):
    """The ScriptRun list of a hook command; [] when its quotes do not close."""
    try:
        commands = simple_commands(
            PROJECT_DIR_VARIABLE.sub(str(context.vault), command)
        )
    except ValueError:
        return []
    runs = []
    previous_words = []
    for separator, raw_words in commands:
        all_words = [expand_home(context, word) for word in raw_words]
        words = without_prefixes(all_words)
        if len(words) > 2 and SHELL.fullmatch(Path(words[0]).name):
            if SHELL_CODE_OPTION.fullmatch(words[1]):
                runs += script_runs(context, words[2])
                words = []
        found = script_words(words) if words else []
        if found:
            guard = ["[", "!", "-f", found[0], "]"]
            is_guarded = separator == "||" and previous_words == guard
            runs.append(ScriptRun(found[0], found[1:], is_guarded))
        previous_words = all_words
    return runs


# Calls that act when a module is imported: main() and these builtins, and
# every function of an imported module that is not in PURE_MODULES
ACTING_NAMES = {"main", "eval", "exec", "open", "print"}
PURE_MODULES = {"json", "re"}


def is_main_guard(node):
    """True for `if __name__ == "__main__":` without an else, which would run
    on import."""
    return (
        isinstance(node, ast.If)
        and ast.unparse(node.test) == "__name__ == '__main__'"
        and not node.orelse
    )


def evaluated_calls(node):
    """The calls Python makes when it evaluates an expression: not those in
    the body of a lambda, which run later."""
    if isinstance(node, ast.Lambda):
        return
    if isinstance(node, ast.Call):
        yield node
    for child in ast.iter_child_nodes(node):
        yield from evaluated_calls(child)


def import_problem(source):
    """Why a script cannot be imported safely, or None: it must hold only
    imports, definitions, constants and a `__main__` guard.

    A constant may call a function of the script or a class such as Path; what
    that function does is not followed."""
    body = ast.parse(source).body
    modules = {
        alias.asname or alias.name.split(".")[0]
        for node in body
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    for node in body:
        is_docstring = isinstance(node, ast.Expr) and isinstance(
            node.value, ast.Constant
        )
        if is_docstring or is_main_guard(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            return f"runs code when imported (line {node.lineno})"
        for call in evaluated_calls(node):
            name, *attributes = ast.unparse(call.func).split(".")
            is_module_call = attributes and name in modules - PURE_MODULES
            if name in ACTING_NAMES or is_module_call:
                return f"runs {name} when imported (line {call.lineno})"
    if not any(is_main_guard(node) for node in body):
        return 'has no `if __name__ == "__main__":` guard'
    return None


@functools.lru_cache(maxsize=None)
def load_self_test(path):
    """A self-test as a module, imported once: several hooks share one."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def self_test_problem(path, hook, script):
    """Why the self-test does not cover the hook, or None.

    It is imported and its values are compared: a COMMANDS dict that holds
    the registered command line, or a HOOK that is the script's path. A name
    in a comment, a docstring or a longer text is not a value, so mentioning
    the hook proves nothing. That each row of COMMANDS has cases is checked
    by hooks_selftest.py itself. A file that would do more than define things
    when imported is reported, not imported."""
    try:
        problem = import_problem(read_text(path))
        if problem:
            return problem
        module = load_self_test(path)
    except (Exception, SystemExit) as error:  # any file may be named here
        return f"cannot be loaded ({type(error).__name__}: {error})"
    commands = getattr(module, "COMMANDS", None)
    if isinstance(commands, dict) and hook.command in commands.values():
        return None
    if getattr(module, "HOOK", None) == script:
        return None
    return "runs neither this command (COMMANDS) nor this script (HOOK)"


def hook_field_problems(context, hook, header, script):
    """What is missing, malformed or untrue in one header block."""
    problems = []
    for field, (form, form_in_words) in HOOK_FIELDS.items():
        if not form.fullmatch(header.fields.get(field, "")):
            problems.append(f"header needs `{field}: <{form_in_words}>`")
    timeout = header.fields.get("Timeout", "")
    if hook.timeout is None:
        problems.append(f"no `timeout` in the settings (header: {timeout or 'none'})")
    elif timeout and timeout != f"{hook.timeout} s":
        problems.append(f"timeout {hook.timeout} s, header: {timeout}")
    # Only the first word is the path; a remark may follow it
    self_test = header.fields.get("Self-test", "").split(" ")[0]
    if self_test.startswith("~/"):
        self_test_path = context.home / self_test[2:]
    else:
        self_test_path = context.vault / self_test
    if self_test and not self_test_path.is_file():
        problems.append(f"self-test {self_test} does not exist")
    elif self_test:
        problem = self_test_problem(self_test_path, hook, script)
        if problem:
            problems.append(f"self-test {self_test} {problem}")
    return problems


def hook_header_problems(context, hook, run):
    """What is wrong between one registered hook and a script it runs."""
    script = Path(run.path)
    headers = [
        header
        for header in hook_headers(header_text(script))
        if header.subcommand is None or header.subcommand in run.arguments
    ]
    if not headers:
        return ["no `Hook: <event> (<matcher>)` header for this command"]
    matcher = NO_MATCHER if hook.matcher in MATCH_ALL else hook.matcher
    for header in headers:
        if (header.event, header.matcher) == (hook.event, matcher):
            return hook_field_problems(context, hook, header, script)
    stated = ", ".join(f"{header.event} ({header.matcher})" for header in headers)
    return [f"registered for {hook.event} ({matcher}), header: {stated}"]


@check("hook_headers", "Gate: hook headers against the settings files", GATE)
def check_hook_headers(context, report):
    """Every script a registered hook runs has a complete header that agrees
    with the registration, and a self-test that covers the hook: a hook
    nobody proves, or one with no timeout, fails unnoticed
    (hooks-standard-grill.md, Q4). A Python script is run only when it
    exists: python exits 2 on a missing file, which blocks the prompt or the
    tool call. The other way round with `onFailure: block`: there a missing
    file must block, and that guard would let the call through."""
    for hook in registered_hooks(context):
        place = f"{context.shown(hook.settings)}: hook {hook.event}"
        runs = script_runs(context, hook.command)
        if not runs:
            report.add(f"{place}: runs no .py or .sh script: {hook.command!r}")
        for run in runs:
            script = Path(run.path)
            shown = context.shown(script)
            if not script.is_absolute() or run.path.startswith(UNSAFE_PREFIXES):
                report.add(
                    f"{place}: {run.path}: needs a full local path"
                    " (~ or $CLAUDE_PROJECT_DIR)"
                )
                continue
            blocks = hook.on_failure == "block"
            if script.suffix == ".py" and not run.is_guarded and not blocks:
                report.add(f"{place}: {shown}: needs the guard [ ! -f X ] || python X")
            if blocks and run.is_guarded:
                report.add(f"{place}: {shown}: the guard [ ! -f X ] undoes onFailure")
            if script.is_file():  # check_settings reports a missing one
                for problem in hook_header_problems(context, hook, run):
                    report.add(f"{place}: {shown}: {problem}")


@check("memory_link", "Gate: the harness memory path points to the vault", GATE)
def check_memory_link(context, report):
    """Claude Code reads memory from ~/.claude/projects/<slug>/memory; here it
    must be a link to the vault's .claude/memory, or memory leaves git."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(context.vault))
    harness_path = context.home_claude / "projects" / slug / "memory"
    if not harness_path.exists():
        report.add(
            f"memory link missing: {context.shown(harness_path)}; restore it with:"
            f" ln -s {context.memory_dir} {harness_path}"
        )
    elif harness_path.resolve() != context.memory_dir.resolve():
        report.add(
            f"memory link {context.shown(harness_path)} does not point to"
            f" {context.shown(context.memory_dir)}"
        )


# ---- Gate: frontmatter ----


# A skill or agent description opening with "I" or "You". Anthropic's skill
# best practices: the description "is injected into the system prompt", so
# write it in third person (.surse/web/llm-agent-config-practices-
# skills-best-practices.txt; ticket 152, Q4)
FIRST_OR_SECOND_PERSON_START = re.compile(r"(?:I|You)\b")


def has_broken_frontmatter(path):
    """True when the file opens a frontmatter block that does not parse."""
    return read_text(path).startswith("---\n") and not frontmatter(path)


def tool_frontmatter_problems(context, report, path, expected_name):
    """The fields Claude Code needs to list and pick a skill or an agent."""
    name = context.shown(path)
    data = frontmatter(path)
    if not data:
        report.add(f"{name}: frontmatter missing or not valid YAML")
        return
    if data.get("name") != expected_name:
        report.add(f"{name}: name is {data.get('name')!r}, expected {expected_name!r}")
    description = str(data.get("description") or "").strip()
    if not description:
        report.add(f"{name}: no description")
    elif FIRST_OR_SECOND_PERSON_START.match(description):
        report.add(
            f"{name}: description starts with I or You (write it in third person)"
        )
    model = data.get("model")
    if model and model not in MODEL_ALIASES and not str(model).startswith("claude-"):
        report.add(f"{name}: unknown model {model!r}")


@check("frontmatter", "Gate: frontmatter of skills, agents, rules and memories", GATE)
def check_frontmatter(context, report):
    for path in skill_files(context):
        tool_frontmatter_problems(context, report, path, path.parent.name)
    for path in agent_files(context):
        tool_frontmatter_problems(context, report, path, path.stem)
        # Without `tools:` an agent inherits every tool
        # (.surse/web/llm-agent-config-practices-cc-subagents.txt; ticket 152, Q4)
        data = frontmatter(path)
        if data and "tools" not in data:
            report.add(f"{context.shown(path)}: agent without a `tools:` key")
    for path in vault_rule_files(context) + global_rule_files(context):
        if has_broken_frontmatter(path):
            report.add(f"{context.shown(path)}: frontmatter is not valid YAML")
    for path in sorted(context.memory_dir.glob("*.md")):
        if path == context.memory_index:
            continue
        if not str(frontmatter(path).get("description") or "").strip():
            report.add(f"{context.shown(path)}: memory without a description")


# ---- Gate: hand-kept lists against the disk ----


def note_check_set(context, constant):
    """The strings of a `CONSTANT = {...}` set in note_check.py; None if absent."""
    script = context.vault / ".verificare" / "note_check.py"
    if not script.exists():
        return None
    match = re.search(
        rf"^{constant} = \{{(.*?)\}}", read_text(script), re.DOTALL | re.MULTILINE
    )
    if not match:
        return None
    return set(re.findall(r'"([^"]+)"', match.group(1)))


@check("tag_sets", "Gate: tag lists in rules against note_check.py", GATE)
def check_tag_sets(context, report):
    """A rule line "(`CONSTANT` in `note_check.py`: `a`, `b`)" must list the
    same tags as that set in note_check.py, which is what enforces them."""
    for rule in vault_rule_files(context):
        for number, line in enumerate(read_text(rule).splitlines(), start=1):
            for match in TAG_LIST.finditer(line):
                constant = match.group(1)
                place = f"{context.shown(rule)}:{number}"
                in_rule = set(BACKTICK_PATTERN.findall(match.group(2)))
                in_script = note_check_set(context, constant)
                if in_script is None:
                    report.add(f"{place}: note_check.py has no set {constant}")
                elif in_rule != in_script:
                    differing = ", ".join(sorted(in_rule ^ in_script))
                    report.add(f"{place}: tags differ from {constant}: {differing}")


@check("checklist_table", "Gate: knowledge folders against their conduct.md", GATE)
def check_checklist_table(context, report):
    """In a knowledge folder with a conduct.md, every other file is named in
    it, and every `<name>.md` in its tables exists in the folder."""
    for conduct in sorted((context.claude_dir / "knowledge").glob("*/conduct.md")):
        text = read_text(conduct)
        folder = conduct.parent
        for path in sorted(folder.glob("*.md")):
            if path != conduct and f"`{path.name}`" not in text:
                report.add(
                    f"{context.shown(path)}: not named in {context.shown(conduct)}"
                )
        for line in text.splitlines():
            if not line.startswith("|"):
                continue
            for token in BACKTICK_PATTERN.findall(line):
                if CHECKLIST_NAME.match(token) and not (folder / token).exists():
                    report.add(
                        f"{context.shown(conduct)}: table names `{token}`,"
                        " which is not in the folder"
                    )


def tool_name(path):
    """The name a skill or agent file is called by."""
    return path.parent.name if path.name == "SKILL.md" else path.stem


@check("knowledge_users", "Gate: 'Shared by' lists of knowledge files", GATE)
def check_knowledge_users(context, report):
    """A knowledge file that opens with "Shared by `a` and `b`" must name
    exactly the skills and agents whose text names that file."""
    tools = skill_files(context) + agent_files(context)
    tool_texts = {tool_name(path): read_text(path) for path in tools}
    for path in sorted((context.claude_dir / "knowledge").rglob("*.md")):
        match = SHARED_BY.search(read_text(path))
        if not match:
            continue
        named = set(BACKTICK_PATTERN.findall(match.group(1)))
        reference = path.relative_to(context.claude_dir).as_posix()
        users = {name for name, text in tool_texts.items() if reference in text}
        for name in sorted(named - users):
            report.add(f"{context.shown(path)}: lists `{name}`, which never names it")
        for name in sorted(users - named):
            report.add(f"{context.shown(path)}: `{name}` reads it but is not listed")


def memory_type(path):
    """The `metadata.type` of a memory file ("" when it has none)."""
    metadata = frontmatter(path).get("metadata") or {}
    return str(metadata.get("type", "")) if isinstance(metadata, dict) else ""


@check("memory_family_type", "Gate: one type per family of memories", GATE)
def check_memory_family_type(context, report):
    """The memories one index memory links (one per book, one per project)
    share a type; a mix makes the age check treat siblings differently."""
    for path in sorted(context.memory_dir.glob("*.md")):
        if path == context.memory_index:
            continue
        family = memory_links(context, path) - {path}
        if len(family) < 2:
            continue
        types = sorted({memory_type(member) for member in family})
        if len(types) > 1:
            report.add(
                f"{context.shown(path)}: the memories it links have different"
                f" types ({', '.join(types)})"
            )


def glossary_setup_problems(context):
    """Rejected words of the setup glossary in the config, scripts and setup/
    docs. Memories and the memory index are left out: they keep history."""
    config_files = [
        path
        for path, _, kind in collect_config_files(context)
        if kind not in (KIND_MEMORY, KIND_MEMORY_INDEX)
    ]
    return glossary_check.setup_problems(
        context.vault,
        config_files,
        vault_scripts(context).values(),
        lambda path: context.shown(Path(path)),
    )


@check("glossary", "Gate: setup glossary, its rejected words and the map", GATE)
def check_glossary(context, report):
    """The setup glossary's form, its `_Avoid_` words used in the setup,
    glossaries left outside setup/glossaries/, and the list of the map
    (setup/glossaries/glossary_map.md) against the glossary files on disk
    (glossary_check.py holds the logic; study glossaries warn in note_check)."""
    setup = context.vault / glossary_check.SETUP_GLOSSARY
    if setup.is_file():
        for problem in glossary_check.format_problems(
            glossary_check.SETUP_GLOSSARY, read_text(setup), context.vault
        ):
            report.add(f"{glossary_check.SETUP_GLOSSARY}: {problem}")
    for problem in glossary_check.misplaced_problems(context.vault):
        report.add(problem)
    for problem in glossary_check.map_problems(context.vault):
        report.add(problem)
    for problem in glossary_setup_problems(context):
        report.add(problem)


# The setup export config, and the vault folders whose Markdown files are setup
EXPORT_CONFIG = Path(".export") / "setup_export.yaml"
EXPORT_SCANNED_FOLDERS = (".claude", "setup")


def export_discovered(context, patterns):
    """The vault files the export's `discover` globs match. Globs under ~ are
    skipped: they name the home config, which this check does not scan. Same
    matching as setup_export.py (pathlib glob, ** also matches no folder)."""
    found = set()
    for pattern in patterns:
        if pattern.startswith("~"):
            continue
        found.update(context.vault.glob(pattern))
    return found


@check("export_discovery", "Gate: every setup Markdown file seen by the export", GATE)
def check_export_discovery(context, report):
    """Every .md file under .claude/ and setup/ must match a `discover` glob of
    .export/setup_export.yaml. setup_export.py only classifies what discover
    finds, so a file in a new folder would be neither shipped nor excluded,
    with no error (setup/decisions/ was missed this way until 2026-11-25).
    No export config (the self-test's fake vault): nothing to compare;
    setup_export.py --check fails on its own in that case."""
    config_path = context.vault / EXPORT_CONFIG
    if not config_path.is_file():
        return
    config = yaml.safe_load(read_text(config_path)) or {}
    discovered = export_discovered(context, config.get("discover", []))
    for folder in EXPORT_SCANNED_FOLDERS:
        for path in sorted((context.vault / folder).rglob("*.md")):
            relative = path.relative_to(context.vault)
            if set(relative.parts) & SKIPPED_DIRS:
                continue
            if str(relative) in TRANSIENT_FILES or path in discovered:
                continue
            report.add(
                f"{relative}: no `discover` pattern of {EXPORT_CONFIG} matches it"
            )


# The credits of the setup export: they list every repo the setup adapts
EXPORT_CREDITS = ".export/setup_export_credits.md"
# The how-it-works note that lists every borrowed piece and idea
CREDITS_DOC = "setup/docs/setup-credits.md"
# The credit line of an adapted file: "Adapted from <owner>/<repo> (...)"
ADAPTED_FROM = re.compile(r"adapted from ([\w.-]+/[\w.-]+)", re.IGNORECASE)


def export_name(context, repo):
    """The name the export gives a repo: the `with` text of the first
    `replace` rule of the export config that matches the whole name, or the
    name itself. The credits are checked for personal words, not cleaned, so a
    repo named after the owner is credited there under this name."""
    config_path = context.vault / EXPORT_CONFIG
    if not config_path.is_file():
        return repo
    config = yaml.safe_load(read_text(config_path)) or {}
    for rule in config.get("replace", []):
        if re.fullmatch(rule["pattern"], repo):
            return rule["with"]
    return repo


@check(
    "credits",
    "Gate: adapted repos missing from the export's credits or setup-credits.md",
    GATE,
)
def check_credits(context, report):
    """Every repo a setup file says it is adapted from must be listed in the
    credits of the setup export, under its own name or the name the export
    gives it, so the export credits each source, and in the credits
    note setup/docs/setup-credits.md, so that note cannot fall behind the
    files (setup_changes.md, Registered; note added
    2026-12-15). A missing note counts as one that lists nothing."""
    export_credits = context.vault / EXPORT_CREDITS
    credited = read_text(export_credits).lower() if export_credits.is_file() else ""
    credits_doc = context.vault / CREDITS_DOC
    in_doc = read_text(credits_doc).lower() if credits_doc.is_file() else ""
    for path in config_paths(context):
        if not path.is_file() or path.suffix != ".md":
            continue
        for repo in sorted(set(ADAPTED_FROM.findall(read_text(path)))):
            names = {repo.lower(), export_name(context, repo).lower()}
            if not any(name in credited for name in names):
                report.add(
                    f"{context.shown(path)}: adapted from `{repo}`, which"
                    f" {EXPORT_CREDITS} does not list"
                )
            if repo.lower() not in in_doc:
                report.add(
                    f"{context.shown(path)}: adapted from `{repo}`, which"
                    f" {CREDITS_DOC} does not list"
                )


# ---- Report: scope and budget headroom ----


@check("scope_vs_paths", "Rule `paths:` outside the rule's own Scope line", REPORT)
def check_scope_vs_paths(context, report):
    """A pattern whose folder the rule's "Scope:" line never names: the rule
    loads on reads its own scope says it does not cover."""
    for rule in vault_rule_files(context):
        patterns = frontmatter(rule).get("paths")
        scope_lines = [
            line for line in read_text(rule).splitlines() if line.startswith("Scope:")
        ]
        if not isinstance(patterns, list) or not scope_lines:
            continue
        for pattern in patterns:
            # Only the literal parts of a pattern can be looked up in the text
            literal_parts = [
                part
                for part in str(pattern).split("/")
                if part and not any(mark in part for mark in "*?[")
            ]
            if literal_parts and not any(
                part in scope_lines[0] for part in literal_parts
            ):
                report.add(
                    f'{context.shown(rule)}: paths pattern "{pattern}" is not in'
                    " its Scope line"
                )


@check(
    "budget_headroom",
    "Always-loaded text and folder rules close to their budget",
    REPORT,
)
def check_budget_headroom(context, report):
    """The always-loaded text or a folder rule within BUDGET_WARNING_SHARE of
    its budget: the next added line fails the gate at session close."""
    for label, size, budget in budget_items(context):
        if budget * (1 - BUDGET_WARNING_SHARE) < size <= budget:
            report.add(f"{label}: {size} B, {budget - size} B under its budget")


# ---- Report: loops between config files ----
#
# Ticket #55: two files that send the reader to each
# other leave the rule without one home. A plain mention is not an edge:
# almost every rule names CLAUDE.md and CLAUDE.md names every rule.

MAX_CYCLE_LENGTH = 4
MAX_CYCLES_SHOWN = 25
LINE_CONTEXT_CHARS = 50  # characters shown on each side of the name
# A line of A that sends the reader to B for content. Tuned against the
# real setup on 2026-12-02 (the report of ticket #55 lists what was dropped).
POINTER_PHRASES = [
    "see",
    "lives in",
    "live in",
    "is in",
    "are in",
    "format:",
    "rules:",
    "details",
    "described in",
    "holds",
    "the list is in",
    "home",
    "per",  # "per the security baseline in `conduct.md`"
    "walk",  # "walk the lists of `setup_changes.md`"
    "read",  # "Read `.claude/knowledge/x.md` in full"
    "follow",
    "follows",
]
# Left out for noise: "in" alone (14 loops of plain mentions), "under" (a
# bare preposition), "reads" (its subject is B: "`note-reviewer` reads it").
# A line of A that starts B or hands it work; counts only when B is a skill
# or an agent (what can be started)
HANDOFF_PHRASES = [
    "run",
    "runs",
    "use",
    "uses",
    "invoke",
    "invokes",
    "start",
    "starts",
    "hand",
    "hands",
    "goes through",
    "go through",
    "spawn",
    "spawns",
    "brief",
]
STARTABLE_KINDS = {KIND_SKILL, KIND_PERSONAL_SKILL, KIND_AGENT}


def phrase_pattern(phrases):
    """One regex for a phrase list. A phrase counts only as a whole word that
    is not part of a path or a name: `home` is not found in home_claude or
    in a folder of a path, `run` not in run.py."""
    alternatives = "|".join(re.escape(phrase) for phrase in phrases)
    return re.compile(rf"(?<![\w/.-])(?:{alternatives})(?![\w/.-])", re.IGNORECASE)


POINTER_PATTERN = phrase_pattern(POINTER_PHRASES)
HANDOFF_PATTERN = phrase_pattern(HANDOFF_PHRASES)
# A phrase counts only in the clause that names B: most config lines are
# whole paragraphs, and a "see" three sentences away says nothing about B.
# Clauses end at a sentence end, a semicolon, a spaced dash or a bracket.
CLAUSE_BOUNDARY = re.compile(r"(?<=[.;!?])\s+|\s[-–—]\s|[()]")
# "run by `pending-log`" says B runs A: the edge points the other way
PASSIVE_BY = re.compile(r"\s+by\b", re.IGNORECASE)


def resolve_target(source, candidates, line):
    """The one config file a line means when several share its name
    (CLAUDE.md, conduct.md): the one whose `folder/name` the line writes,
    else the one nearest to the source in the folder tree; None on a tie."""
    written = [path for path in candidates if f"{path.parent.name}/{path.name}" in line]
    if len(written) == 1:
        return written[0]

    def shared_depth(path):
        return len(Path(os.path.commonpath([source, path])).parts)

    depths = sorted((shared_depth(path), str(path)) for path in candidates)
    if depths[-1][0] == depths[-2][0]:
        return None
    return Path(depths[-1][1])


def clause_excerpt(clause):
    """A clause cut to a readable length for the report."""
    clause = clause.strip()
    if len(clause) <= 2 * LINE_CONTEXT_CHARS:
        return clause
    return clause[: 2 * LINE_CONTEXT_CHARS] + "..."


def hands_off(clause, name_start):
    """True when a hand-off phrase in the active voice comes before the name
    at name_start: "run the `x` skill". After the name, B is the one acting
    ("`x` runs it"); followed by "by", B acts too ("run by `x`")."""
    for match in HANDOFF_PATTERN.finditer(clause, 0, name_start):
        if not PASSIVE_BY.match(clause, match.end()):
            return True
    return False


def pointer_graph(context):
    """{A: {B: "A:line: clause"}}: a clause of A names B and points to it,
    or hands work to it when B is a skill or agent; the first such clause of
    A for each B. Names are found as the audit plan finds them
    (name_pattern, below)."""
    kinds = {path: kind for path, _, kind in collect_config_files(context)}
    files_by_name = defaultdict(list)
    for path in kinds:
        _, pattern = name_pattern(context, path)
        files_by_name[pattern].append(path)

    graph = defaultdict(dict)
    for source in kinds:
        for number, line in unfenced_lines(source):
            for clause in CLAUSE_BOUNDARY.split(line):
                points = bool(POINTER_PATTERN.search(clause))
                if not points and not HANDOFF_PATTERN.search(clause):
                    continue
                for pattern, candidates in files_by_name.items():
                    name = pattern.search(clause)
                    if not name:
                        continue
                    starts = hands_off(clause, name.start())
                    target = candidates[0]
                    if len(candidates) > 1:
                        target = resolve_target(source, candidates, clause)
                    if target is None or target == source:
                        continue
                    if target in graph[source]:
                        continue  # the first line is evidence enough
                    if points or (starts and kinds[target] in STARTABLE_KINDS):
                        graph[source][
                            target
                        ] = f"{context.shown(source)}:{number}: {clause_excerpt(clause)}"
    return graph


def simple_cycles(graph, max_length):
    """Every loop of at most max_length files, each once: it starts at its
    file that comes first in sorted order, so no rotation is found twice."""
    cycles = []

    def extend(path):
        for following in sorted(graph.get(path[-1], {})):
            if following == path[0]:
                cycles.append(path)
            elif following > path[0] and following not in path:
                if len(path) < max_length:
                    extend(path + [following])

    for start in sorted(graph):
        extend([start])
    return sorted(cycles, key=len)  # stable: shortest first, then file order


@check("cycles", "Loops between config files (pointer and hand-off lines)", REPORT)
def check_cycles(context, report):
    """Files that send the reader, or hand work, around in a loop: A -> B ->
    A, up to MAX_CYCLE_LENGTH files. An edge A -> B is a line of A that names
    B and holds a pointer phrase (POINTER_PHRASES), or a hand-off phrase
    (HANDOFF_PHRASES) when B is a skill or agent. Each loop is a candidate:
    the reviewer names the one home and the one-way pointer, or dismisses it
    as deliberate."""
    graph = pointer_graph(context)
    cycles = simple_cycles(graph, MAX_CYCLE_LENGTH)
    for cycle in cycles[:MAX_CYCLES_SHOWN]:
        loop = cycle + [cycle[0]]
        report.add(" -> ".join(context.shown(path) for path in loop))
        for source, target in zip(loop, loop[1:]):
            report.note(f"    {graph[source][target]}")
    if len(cycles) > MAX_CYCLES_SHOWN:
        report.note(f"  + {len(cycles) - MAX_CYCLES_SHOWN} more loops, longer ones")


# ---- Checks added by the 2026-12-02 full audit (ticket #52) ----

# Decision files: `NNNN-slug.md`, numbered in order (setup_docs.md)
DECISIONS_FOLDER = "setup/decisions"
DECISION_NUMBER = re.compile(r"^(\d{4})-")
SUPERSEDED_BY = re.compile(r"superseded by (\d{4})")


@check("decision_numbers", "Gate: decision numbers are unique", GATE)
def check_decision_numbers(context, report):
    """Two decision files with one number make every "decision NNNN" and
    "superseded by NNNN" ambiguous (the two 0032 files of 2026-11-28). A
    `superseded by` must name exactly one existing decision."""
    files_by_number = defaultdict(list)
    for path in sorted((context.vault / DECISIONS_FOLDER).glob("*.md")):
        match = DECISION_NUMBER.match(path.name)
        if match:
            files_by_number[match.group(1)].append(path)
    for number, paths in sorted(files_by_number.items()):
        if len(paths) > 1:
            names = ", ".join(path.name for path in paths)
            report.add(f"decision {number} used by {len(paths)} files: {names}")
    for paths in files_by_number.values():
        for path in paths:
            status = str(frontmatter(path).get("status", ""))
            replaced = SUPERSEDED_BY.search(status)
            if replaced and len(files_by_number.get(replaced.group(1), [])) != 1:
                report.add(
                    f"{context.shown(path)}: superseded by {replaced.group(1)},"
                    " which is not exactly one decision file"
                )


# The trigger clause of a description starts after one of these
TRIGGER_START = re.compile(r"\b(?:use|invoke) when\b", re.I)
# Consecutive words two trigger clauses must share to count as one trigger
TRIGGER_SHARED_WORDS = 8


def trigger_words(description):
    """The words of a description's trigger clause, lower case, no punctuation;
    [] when it has none."""
    match = TRIGGER_START.search(description)
    if not match:
        return []
    clause = description[match.end() :]
    # The clause ends where the next sentence starts ("Not for ...").
    clause = re.split(r"\.\s", clause, maxsplit=1)[0]
    return re.findall(r"[a-z0-9-]+", clause.lower())


def word_runs(words, length):
    """Run of `length` consecutive words -> the word right after it ("" at the
    end of the clause)."""
    runs = {}
    for i in range(len(words) - length + 1):
        following = words[i + length] if i + length < len(words) else ""
        runs[tuple(words[i : i + length])] = following
    return runs


def names_piece(name, text):
    """True when `text` names the skill or agent `name` as a whole word, so
    `audit` is not found inside "asks to audit" of a piece named otherwise
    and `config-audit` is not found inside `config-auditor`."""
    return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def shared_trigger(words_a, words_b):
    """A run both clauses share, or None. A run followed by different words in
    the two clauses is a shared verb list with different objects ("review,
    criticize, roast or burn" an essay / a presentation), not one trigger."""
    runs_a = word_runs(words_a, TRIGGER_SHARED_WORDS)
    runs_b = word_runs(words_b, TRIGGER_SHARED_WORDS)
    for run in sorted(runs_a.keys() & runs_b.keys()):
        after_a, after_b = runs_a[run], runs_b[run]
        if after_a and after_b and after_a != after_b:
            continue
        return run
    return None


@check("shared_triggers", "Skills and agents that share a trigger", REPORT)
def check_shared_triggers(context, report):
    """Two descriptions whose trigger clauses share TRIGGER_SHARED_WORDS words
    in a row, while neither names the other, compete for one request (the
    config-reviewer agent and the config-audit skill, 2026-12-02). Each pair
    is a candidate: the reviewer makes one point to the other or narrows one."""
    pieces = []
    for path in skill_files(context) + agent_files(context):
        description = str(frontmatter(path).get("description", ""))
        name = path.parent.name if path.name == "SKILL.md" else path.stem
        pieces.append((name, path, description))
    for (name_a, path_a, text_a), (name_b, path_b, text_b) in itertools.combinations(
        pieces, 2
    ):
        if names_piece(name_a, text_b) or names_piece(name_b, text_a):
            continue
        shared = shared_trigger(trigger_words(text_a), trigger_words(text_b))
        if shared:
            phrase = " ".join(shared)
            report.add(
                f'{context.shown(path_a)} <-> {context.shown(path_b)}: "{phrase}"'
            )


# A vault script run with the system Python or the vault venv
SCRIPT_COMMAND = re.compile(
    r"(?:~/\.local/share/vault-verify/bin/python|python3)"
    r"(?: -I)? (\.(?:verificare|export|figuri|surse|backup)/[\w/.-]+\.py)[^`\n]*"
)
SELF_TEST_SUFFIX = "_selftest.py"
# Words in a script's docstring that say it must ask the owner every time
ASKS_EVERY_TIME = re.compile(
    r"\b(?:asks?\s+(?:the owner|him|first|every\s+time)|prompts\s+every\s+time)\b", re.I
)


def allow_patterns(context):
    """The Bash allow rules of the vault settings file, as regular expressions."""
    settings = load_settings(context.claude_dir / "settings.json") or {}
    return bash_rule_patterns((settings.get("permissions") or {}).get("allow", []))


def bash_rule_patterns(rules):
    """Bash(...) permission rules as regular expressions, other rules left out.

    A `*` matches any text, as in Claude Code; a rule ending in ` *` also
    matches the command with no arguments."""
    patterns = []
    for rule in rules:
        match = BASH_ALLOW_RULE.match(str(rule))
        if not match:
            continue
        command = match.group(1)
        regex = re.escape(command).replace(r"\*", ".*")
        if command.endswith(" *"):
            regex = regex[: -len(r"\ .*")] + r"(?: .*)?"
        patterns.append(re.compile(regex + "$"))
    return patterns


@check("allow_rule_coverage", "Script commands without an allow rule", REPORT)
def check_allow_rule_coverage(context, report):
    """A script command a skill, agent or rule runs, which no allow rule of the
    vault settings file matches, while the script does not say it asks the owner
    every time (setup_changes.md, Covered). A candidate: the reviewer adds the
    rule or the docstring line."""
    patterns = allow_patterns(context)
    texts = vault_skill_files(context) + agent_files(context)
    texts += vault_rule_files(context)
    seen = set()
    for path in texts:
        for number, line in enumerate(read_text(path).splitlines(), start=1):
            for match in SCRIPT_COMMAND.finditer(line):
                command = match.group(0).strip().rstrip(".,;:)")
                script = context.vault / match.group(1)
                if command in seen or not script.is_file():
                    continue
                seen.add(command)
                if any(pattern.match(command) for pattern in patterns):
                    continue
                if ASKS_EVERY_TIME.search(module_docstring(script)):
                    continue
                report.add(f"{context.shown(path)}:{number}: {command}")


# Folders whose rule file lists every top-level entry: folder -> rule file
INVENTORY_RULES = {"setup": "setup_docs.md"}


@check("folder_inventory", "Folder entries their rule does not name", REPORT)
def check_folder_inventory(context, report):
    """A top-level file or folder of an INVENTORY_RULES folder that its rule
    file does not name in backticks (`name` or `name/...`): a new entry the
    rule never describes gets edited against its purpose (setup/README.md,
    2026-12-02, generated but unlisted)."""
    for folder, rule_name in INVENTORY_RULES.items():
        rule = context.claude_dir / "rules" / rule_name
        root = context.vault / folder
        if not rule.is_file() or not root.is_dir():
            continue
        rule_text = read_text(rule)
        for entry in sorted(root.iterdir()):
            named = re.search(rf"`{re.escape(entry.name)}(?:`|/)", rule_text)
            if not named:
                report.add(f"{folder}/{entry.name}: not named in {rule_name}")


@check("unnamed_knowledge", "Knowledge files that no config file names", REPORT)
def check_unnamed_knowledge(context, report):
    """A knowledge file that no other config file names is never read, since
    no agent is sent to it (a list of UI parts, 2026-12-31). Memories do not
    count as a pointer. A folder that a file names with a placeholder
    (`latex/<style>.md`) covers its files; a license is kept, not read."""
    texts = {
        path: read_text(path)
        for path, _, kind in collect_config_files(context)
        if kind != KIND_MEMORY and path.suffix == ".md"
    }
    root = context.claude_dir / "knowledge"
    for path in sorted(root.rglob("*.md")):
        if path.name.endswith("-license.md"):
            continue
        folder = re.escape(path.parent.name)
        pointer = re.compile(
            rf"(?<![\w-]){re.escape(path.name)}|(?<![\w-]){folder}/<[^>\n]+>\.md"
        )
        others = (text for other, text in texts.items() if other != path)
        if not any(pointer.search(text) for text in others):
            report.add(context.shown(path))


# ---- Checks added by ticket 152 (grill: config-reviewer-checks-grill.md) ----

SETUP_CHANGES_RULE = Path(".claude") / "rules" / "setup_changes.md"
CLOSE_SCRIPT = Path(".verificare") / "inchidere.sh"
SELF_TEST_FOLDERS = (".verificare", ".export")
PROOF_HEADING = "## Proof"


def proof_block(context):
    """The first fenced code block under the Proof heading of
    setup_changes.md: the commands a setup change must pass ("" if absent)."""
    rule = context.vault / SETUP_CHANGES_RULE
    if not rule.is_file():
        return ""
    lines = read_text(rule).splitlines()
    if PROOF_HEADING not in lines:
        return ""
    block = []
    inside_fence = False
    for line in lines[lines.index(PROOF_HEADING) + 1 :]:
        if line.startswith("## "):
            break  # the next section: the Proof section has no block
        if line.lstrip().startswith("```"):
            if inside_fence:
                break
            inside_fence = True
            continue
        if inside_fence:
            block.append(line)
    return "\n".join(block)


@check("selftests_in_proof", "Gate: self-tests missing from Proof or the close", GATE)
def check_selftests_in_proof(context, report):
    """Every *_selftest.py of .verificare/ and .export/ is named in the Proof
    block of setup_changes.md and run by inchidere.sh: a self-test that runs
    nowhere stops proving anything (ticket 152, Q1)."""
    block = proof_block(context)
    close_path = context.vault / CLOSE_SCRIPT
    close_text = read_text(close_path) if close_path.is_file() else ""
    for folder in SELF_TEST_FOLDERS:
        for path in sorted((context.vault / folder).glob(f"*{SELF_TEST_SUFFIX}")):
            name = f"{folder}/{path.name}"
            if name not in block:
                report.add(f"{name}: not in the Proof block of {SETUP_CHANGES_RULE}")
            if name not in close_text:
                report.add(f"{name}: not run by {CLOSE_SCRIPT}")


CLOSED_STATUSES = ("done", "cancelled")
# Words that call a ticket's work unfinished, and the ticket mention itself
STATUS_WORDS = re.compile(r"\b(?:paused|open|pending|resume)\b", re.IGNORECASE)
TICKET_MENTION = re.compile(r"#(\d+(?:\.\d+)*)")
# "Next to" = within this many characters on either side of the #N
STATUS_WORD_WINDOW = 40
# "build in 152.3", "build in #152": a bare whole number may count steps
BUILD_IN_TICKET = re.compile(r"\bbuild in (#\d+(?:\.\d+)*|\d+\.\d+)")
CHECKBOX = re.compile(r"^\s*[-*] \[([ xX])\]", re.MULTILINE)
RAW_DESCRIPTION = re.compile(r"^description:(.*)$", re.MULTILINE)


def closed_tickets_called_open(text, statuses):
    """Ids of closed tickets that `text` mentions as #N with a status word
    (paused, open, pending, resume) within STATUS_WORD_WINDOW characters."""
    found = []
    for match in TICKET_MENTION.finditer(text):
        ticket_id = match.group(1)
        if statuses.get(ticket_id) not in CLOSED_STATUSES:
            continue
        start = max(0, match.start() - STATUS_WORD_WINDOW)
        window = text[start : match.end() + STATUS_WORD_WINDOW]
        if STATUS_WORDS.search(window) and ticket_id not in found:
            found.append(ticket_id)
    return found


def memory_description_text(path):
    """The description as parsed plus its raw frontmatter line: an unquoted
    ` #` starts a YAML comment, so "Ticket #37 paused" loads as "Ticket"."""
    text = read_text(path)
    parsed = str(frontmatter_of(text).get("description", ""))
    raw = RAW_DESCRIPTION.search(text.split("\n---", 1)[0])
    return parsed + "\n" + (raw.group(1) if raw else "")


@check("memory_status", "Memories that call a closed ticket open", REPORT)
def check_memory_status(context, report):
    """(a) A memory's description or MEMORY.md line says paused, open,
    pending or resume next to a #N that is done or cancelled; (b) every
    checkbox of a memory is ticked while every ticket whose ref names it is
    closed; (c) it says "build in N" of a closed ticket (ticket 165, Q5).
    A memory no ticket refs is left to (a) and (c) (ticket 152, Q6)."""
    tickets = load_tickets(context)
    statuses = {str(ticket.get("id")): ticket.get("status") for ticket in tickets}
    statuses_by_ref = defaultdict(list)
    for ticket in tickets:
        ref = str(ticket.get("ref") or "").split("#")[0]
        if ref:
            statuses_by_ref[context.vault / ref].append(ticket.get("status"))
    closed = closed_ticket_ids(context)
    index_text = (
        read_text(context.memory_index) if context.memory_index.exists() else ""
    )

    for path in sorted(context.memory_dir.glob("*.md")):
        if path == context.memory_index:
            continue
        name = context.shown(path)
        for ticket_id in closed_tickets_called_open(
            memory_description_text(path), statuses
        ):
            report.add(f"{name}: description calls #{ticket_id} open, it is closed")
        for line in index_text.splitlines():
            if f"]({path.name})" not in line:
                continue
            for ticket_id in closed_tickets_called_open(line, statuses):
                report.add(
                    f"{name}: MEMORY.md line calls #{ticket_id} open, it is closed"
                )
        for mention in BUILD_IN_TICKET.findall(read_text(path)):
            ticket_id = mention.lstrip("#")
            if ticket_id in closed:
                report.add(f"{name}: says build in {ticket_id}, it is closed")
        boxes = CHECKBOX.findall(read_text(path))
        ref_statuses = statuses_by_ref.get(path, [])
        all_ticked = boxes and all(box in "xX" for box in boxes)
        all_closed = ref_statuses and all(s in CLOSED_STATUSES for s in ref_statuses)
        if all_ticked and all_closed:
            report.add(
                f"{name}: all {len(boxes)} checkboxes ticked and every ticket"
                " that refs it is closed"
            )


# "decision 0044", "decisions 0050, 0053", "decision `setup/decisions/0045-...`"
DECISION_CITATION = re.compile(r"\bdecisions?\b[^.;\n]{0,40}")
FOUR_DIGITS = re.compile(r"\b\d{4}\b")


EMPHASIS_WORDS = re.compile(r"\b(?:IMPORTANT|CRITICAL|MUST|NEVER)\b")
CODE_SPAN = re.compile(r"`[^`\n]*`")
EMPHASIS_KINDS = {
    KIND_CLAUDE_MD,
    KIND_GLOBAL_RULE,
    KIND_VAULT_RULE,
    KIND_SKILL,
    KIND_PERSONAL_SKILL,
    KIND_AGENT,
    KIND_KNOWLEDGE,
}


@check("emphasis_words", "Capitalised emphasis words in config text", REPORT)
def check_emphasis_words(context, report):
    """IMPORTANT, CRITICAL, MUST, NEVER in capitals outside code. Anthropic's
    best practices: current models follow a plainly worded line, and piled-up
    emphasis makes Claude over-apply the rule; a rule that needs it belongs
    in a hook (.surse/web/llm-agent-config-practices-cc-best-practices.txt,
    "What you can stop doing"; ticket 152, Q10)."""
    for path, _, kind in collect_config_files(context):
        if kind not in EMPHASIS_KINDS or path.suffix != ".md":
            continue
        lines_by_word = defaultdict(list)
        for number, line in unfenced_lines(path):
            for word in EMPHASIS_WORDS.findall(CODE_SPAN.sub("", line)):
                lines_by_word[word].append(str(number))
        for word, numbers in lines_by_word.items():
            report.add(f'{context.shown(path)}: "{word}" on line {", ".join(numbers)}')


# ---- Checks from audit #164 (ticket 165) ----

BYPASS_MODE = "bypassPermissions"
LONG_OPTION = re.compile(r"--[a-z][a-z-]*")


def module_docstring(path):
    """The docstring of a Python script, "" when it has none or is not Python."""
    if path.suffix != ".py":
        return ""
    try:
        return ast.get_docstring(ast.parse(read_text(path))) or ""
    except SyntaxError:
        return ""


@check("ask_rule_coverage", "Gate: scripts that must ask, without an `ask` rule", GATE)
def check_ask_rule_coverage(context, report):
    """In bypass mode a missing allow rule prompts nobody, only an `ask` rule
    does. So when a settings file sets that mode, every script whose docstring
    says it asks the owner needs an `ask` rule naming it (ticket 165, Q1). An
    option such a rule names must be caught before and after the other
    arguments, since argparse accepts both orders (ticket 191)."""
    bypass = False
    ask_rules = []
    for path in settings_files(context):
        permissions = (load_settings(path) or {}).get("permissions") or {}
        bypass = bypass or permissions.get("defaultMode") == BYPASS_MODE
        ask_rules += [str(rule) for rule in permissions.get("ask", [])]
    if not bypass:
        return
    for script in vault_scripts(context).values():
        if not ASKS_EVERY_TIME.search(module_docstring(script)):
            continue
        own_rules = [rule for rule in ask_rules if script.name in rule]
        if not own_rules:
            report.add(
                f"{context.shown(script)}: says it asks the owner, but no `ask` rule"
                f" names it and the mode is {BYPASS_MODE}"
            )
            continue
        patterns = bash_rule_patterns(own_rules)
        call = f"python3 {context.shown(script)}"
        for option in sorted(set(LONG_OPTION.findall(" ".join(own_rules)))):
            for command in (f"{call} {option} a b", f"{call} a b {option}"):
                if not any(pattern.match(command) for pattern in patterns):
                    report.add(f"no `ask` rule matches `{command}`")


HOW_IT_WORKS_FOLDER = "setup/docs"
REFERENCES_HEADING = "\n## References"


def superseded_decisions(context):
    """Number -> successor of every decision with `status: superseded by NNNN`."""
    successors = {}
    for path in sorted((context.vault / DECISIONS_FOLDER).glob("*.md")):
        number = DECISION_NUMBER.match(path.name)
        status = SUPERSEDED_BY.match(str(frontmatter(path).get("status", "")))
        if number and status:
            successors[number.group(1)] = status.group(1)
    return successors


@check("superseded_citation", "Gate: superseded decisions cited alone", GATE)
def check_superseded_citation(context, report):
    """A rule, skill, agent, knowledge file, script or setup doc that cites a
    superseded decision without its successor in the same citation still
    describes the old choice. Memories and the References of a doc are
    history and left out (ticket 165, Q2)."""
    successors = superseded_decisions(context)
    paths = list(steering_texts(context)) + list(vault_scripts(context).values())
    paths += sorted((context.vault / HOW_IT_WORKS_FOLDER).glob("*.md"))
    for path in paths:
        text = read_text(path).split(REFERENCES_HEADING, 1)[0]
        for line_number, line in enumerate(text.splitlines(), start=1):
            for citation in DECISION_CITATION.findall(line):
                numbers = FOUR_DIGITS.findall(citation)
                for number in numbers:
                    successor = successors.get(number)
                    if successor and successor not in numbers:
                        report.add(
                            f"{context.shown(path)}:{line_number}: decision {number}"
                            f" is superseded by {successor}, cite that"
                        )


SPECS_FOLDER = "specs"
TICKET_ARCHIVE_FOLDER = "setup/tickets/archive"
ARCHIVED_TICKET = re.compile(r"^- Ticket (\d+(?:\.\d+)*) ", re.MULTILINE)
# `specs/x-spec.md` (built); a status followed by a date is history
SPEC_WITH_STATUS = re.compile(
    r"specs/([\w.-]+\.md)`? \((draft|accepted|built|dropped)\b(?! \d{4})"
)


def closed_ticket_ids(context):
    """Ids of every closed ticket, in the queue or in the monthly archive
    (`tickets.py prune` moves old ones there; only closed tickets go in)."""
    closed = {
        str(ticket.get("id"))
        for ticket in load_tickets(context)
        if ticket.get("status") in CLOSED_STATUSES
    }
    for archive in (context.vault / TICKET_ARCHIVE_FOLDER).glob("*.md"):
        closed.update(ARCHIVED_TICKET.findall(read_text(archive)))
    return closed


@check("spec_status", "Gate: spec sheet status against tickets and memories", GATE)
def check_spec_status(context, report):
    """(a) A spec sheet still `accepted` although its build ticket is closed;
    (b) a memory that gives a spec sheet another status than its frontmatter
    does (ticket 165, Q3)."""
    closed = closed_ticket_ids(context)
    statuses = {}
    for path in sorted((context.vault / SPECS_FOLDER).glob("*.md")):
        fields = frontmatter(path)
        status = str(fields.get("status", ""))
        statuses[path.name] = status
        ticket = str(fields.get("ticket", ""))
        if status == "accepted" and ticket in closed:
            report.add(
                f"{context.shown(path)}: accepted, but ticket #{ticket} is closed:"
                " set built or dropped"
            )
    for path in sorted(context.memory_dir.glob("*.md")):
        for name, said in SPEC_WITH_STATUS.findall(read_text(path)):
            if name in statuses and statuses[name] != said:
                report.add(
                    f"{context.shown(path)}: calls {name} {said}, it is {statuses[name]}"
                )


# "Run `.verificare/x.py`": a full path only, short names are shorthand
BARE_SCRIPT_RUN = re.compile(
    r"\b[Rr]un `(\.(?:verificare|export|figuri|surse|backup)/[\w/.-]+\.(?:py|sh))\b"
)


@check("bare_script_run", "Commands that cannot run as written", REPORT)
def check_bare_script_run(context, report):
    """A step that runs a script by its path, with no interpreter, while the
    file is not executable (ticket 165, Q4)."""
    for path, text in steering_texts(context).items():
        for number, line in enumerate(text.splitlines(), start=1):
            for name in BARE_SCRIPT_RUN.findall(line):
                script = context.vault / name
                if script.is_file() and not os.access(script, os.X_OK):
                    report.add(
                        f"{context.shown(path)}:{number}: {name} is not executable,"
                        " name its interpreter"
                    )


MOC_GLOB = "[0-9][0-9][0-9]_*.md"
MOC_NAME = re.compile(r"`(\d{3}_\w+\.md)`")
QUOTED_HEADING = re.compile(r"`(#{2,3} [^`]+)`")
# A heading written as a pattern: `## Evaluare continua N`, `### <group>`
HEADING_PLACEHOLDER = re.compile(r"\bN\b|[<>*]|\.\.\.")


@check("moc_headings", "MOC headings a folder rule names that do not exist", REPORT)
def check_moc_headings(context, report):
    """A `##` or `###` heading a rule names on a line about one MOC, which
    that MOC does not have (ticket 165, Q6)."""
    mocs = {path.name: path for path in context.vault.glob(MOC_GLOB)}
    mocs.update({path.name: path for path in context.vault.glob(f"*/{MOC_GLOB}")})
    for path in vault_rule_files(context):
        for number, line in enumerate(read_text(path).splitlines(), start=1):
            named = {name for name in MOC_NAME.findall(line) if name in mocs}
            if len(named) != 1:
                continue
            moc = named.pop()
            moc_lines = {text.strip() for text in read_text(mocs[moc]).splitlines()}
            for heading in QUOTED_HEADING.findall(line):
                if HEADING_PLACEHOLDER.search(heading) or heading in moc_lines:
                    continue
                report.add(f"{context.shown(path)}:{number}: {moc} has no {heading}")


# ---- Audit plan: the scope of a config audit, its parts, the coverage record ----
#
# Used by config_audit.py --plan, --record and --changed-count; not a check.
# Design: .claude/memory/config-audit-modes.md and decisions 0036, 0037.

# In-scope text one config-reviewer agent reads in full (decision 0037)
READING_BUDGET_TOKENS = 30_000
NOTHING_TO_AUDIT = "nothing to audit"
ERRATA_SUFFIX = "-doubts"  # memories with the errors of one source book
# What one config-reviewer run used in all, its rereads of its own context
# included, as Claude Code reported it. Update both after an audit whose
# average is more than 20% away (config-audit skill, step 7).
MEASURED_TOKENS_PER_AGENT = 205_000
MEASURED_ON = "2026-12-23"
NAMED_IN_HEADING = "## Named in unchanged files"
# A file name counts as named only when no name character touches it, so
# `notes.md` is not found inside `old_notes.md` or `notes.md5`.
NAME_BEFORE = r"(?<![\w.-])"
NAME_AFTER = r"(?![\w-])"


def skill_folder_files(context):
    """Every file of every vault and personal skill (the synced folder is
    left out by skill_files), folder by folder."""
    files = []
    for skill in skill_files(context):
        files += sorted(path for path in skill.parent.rglob("*") if path.is_file())
    return files


def audit_scope(context):
    """(always-loaded files, files to pack): every file a config audit reads.

    This is the one home of the audit scope (config-reviewer.md points here).
    The always-loaded files are read by every part, so they are not packed;
    the descriptions of skills and agents are always loaded too, but they are
    read as part of their files. The files to pack come in this order:
    path-scoped vault rules, skill folders (vault, then personal), agents,
    knowledge, memories (MEMORY.md is always loaded), settings files, the
    ticket script, the setup glossary and its map, decisions. The queue
    itself (tickets.yaml) is left out: the `tickets` check reads it, and an
    audit's own tickets would shift the parts. Only files that exist are
    returned."""
    always = []
    scoped_rules = []
    for path, group, kind in collect_config_files(context):
        if group == ALWAYS:
            always.append(path)
        elif kind == KIND_VAULT_RULE:
            scoped_rules.append(path)
    glossaries = context.vault / "setup" / "glossaries"
    to_pack = (
        scoped_rules
        + skill_folder_files(context)
        + agent_files(context)
        + sorted(
            p for p in (context.claude_dir / "knowledge").rglob("*") if p.is_file()
        )
        + [
            p
            for p in sorted(context.memory_dir.glob("*.md"))
            if p != context.memory_index
        ]
        + settings_files(context)
        + [context.tickets_script]
        + [glossaries / "setup.md", glossaries / "glossary_map.md"]
        + sorted((context.vault / "setup" / "decisions").glob("*.md"))
    )
    return always, [path for path in to_pack if path.exists()]


def is_record(context, path):
    """A decision or a book errata memory: written once, then history. An
    audit reads it only when it changed since its last full read, also in a
    full audit (decision 0063)."""
    if path.parent == context.vault / DECISIONS_FOLDER:
        return True
    return path.parent == context.memory_dir and path.stem.endswith(ERRATA_SUFFIX)


def reading_total(paths):
    return sum(reading_size(path) for path in paths)


def pack_by_budget(paths):
    """Whole files in the given order, each part filled up to the reading
    budget; a file over the budget alone gets a part of its own."""
    budget_bytes = READING_BUDGET_TOKENS * BYTES_PER_TOKEN
    parts = []
    current = []
    current_bytes = 0
    for path in paths:
        size = reading_size(path)
        if current and current_bytes + size > budget_bytes:
            parts.append(current)
            current = []
            current_bytes = 0
        current.append(path)
        current_bytes += size
    if current:
        parts.append(current)
    return parts


def proposed_parts(paths):
    """The parts the plan proposes: as many as filling each to the reading
    budget takes, then evened out so the last one is no leftover. A file
    over the budget keeps its own part, so nothing is evened out then."""
    filled = pack_by_budget(paths)
    if len(filled) < 2 or any(
        reading_size(path) > READING_BUDGET_TOKENS * BYTES_PER_TOKEN for path in paths
    ):
        return filled or [[]]
    return split_evenly(paths, len(filled))


def split_evenly(paths, count):
    """Exactly `count` parts of whole files in the given order, sizes as even
    as the file boundaries allow: part k ends at the file boundary nearest to
    k/count of the total, leaving at least one file for each later part.
    Needs 1 <= count <= len(paths)."""
    ends = list(itertools.accumulate(reading_size(path) for path in paths))
    total = ends[-1]
    cuts = [0]  # index of the first file of each part
    for part_number in range(1, count):
        target = total * part_number / count
        first_allowed = cuts[-1] + 1
        last_allowed = len(paths) - (count - part_number)
        cut = min(
            range(first_allowed, last_allowed + 1),
            key=lambda index: abs(ends[index - 1] - target),
        )
        cuts.append(cut)
    cuts.append(len(paths))
    return [paths[start:end] for start, end in zip(cuts, cuts[1:])]


def content_hashes(paths):
    """path -> git blob hash of its content, in one git call. --no-filters
    hashes the bytes on disk, so it works outside a repo and ignores
    .gitattributes. A git failure raises: coverage must never be guessed."""
    if not paths:
        return {}
    result = subprocess.run(
        ["git", "hash-object", "--no-filters", "--stdin-paths"],
        input="".join(f"{path}\n" for path in paths),
        capture_output=True,
        text=True,
        check=True,
    )
    hashes = result.stdout.split()
    if len(hashes) != len(paths):
        raise RuntimeError("git hash-object returned the wrong number of hashes")
    return dict(zip(paths, hashes))


def load_coverage(context):
    """The coverage record as {shown path: {"hash": ..., "date": ...}};
    {} when it does not exist yet. A record that is not a mapping raises
    ValueError: a broken record must stop the plan, not mark files covered."""
    path = context.audit_coverage_file
    if not path.exists():
        return {}
    try:
        record = yaml.safe_load(read_text(path))
    except yaml.YAMLError as error:
        raise ValueError(f"{context.shown(path)}: not valid YAML ({error})")
    if record is None:
        return {}
    if not isinstance(record, dict):
        raise ValueError(f"{context.shown(path)}: not a mapping of path -> entry")
    return record


def changed_files(context, paths, record):
    """The paths whose content hash differs from the record, or that the
    record does not hold: what a partial audit reads."""
    hashes = content_hashes(paths)
    changed = []
    for path in paths:
        entry = record.get(context.shown(path))
        if not isinstance(entry, dict) or entry.get("hash") != hashes[path]:
            changed.append(path)
    return changed


def given_path(context, text):
    """A path as Claude can open it (vault-relative, ~/..., or absolute),
    turned into the form audit_scope returns."""
    if text.startswith("~/"):
        path = context.home / text[2:]
    else:
        path = context.vault / text  # an absolute text replaces the vault
    return Path(os.path.normpath(path))


def write_coverage(context, record):
    """Write the record atomically: a crash leaves the old file whole."""
    target = context.audit_coverage_file
    text = (
        "# Coverage of config audits: each setup file's content hash at its\n"
        "# last full read. Written only by .verificare/config_audit.py --record.\n"
        + yaml.safe_dump(record, sort_keys=True, allow_unicode=True)
    )
    temporary = tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=target.parent, delete=False, suffix=".tmp"
    )
    try:
        with temporary:  # a full disk can fail at write or at close
            temporary.write(text)
        os.replace(temporary.name, target)
    except OSError:
        # No stray .tmp file left in .claude/ (missing_ok: Python 3.8+)
        Path(temporary.name).unlink(missing_ok=True)
        raise


def record_coverage(context, texts, today=None):
    """Record the given files as read in full today. Returns the problem
    lines; on any problem nothing is written, so a typo in one path cannot
    leave a half-recorded audit. Entries of files that no longer exist are
    dropped, as are entries that left the scope; every other one is kept."""
    always, to_pack = audit_scope(context)
    in_scope = set(always + to_pack)
    paths = [given_path(context, text) for text in texts]
    problems = [
        f"not in the audit scope: {text}"
        for text, path in zip(texts, paths)
        if path not in in_scope
    ]
    if problems:
        return problems

    record = {
        shown: entry
        for shown, entry in load_coverage(context).items()
        if given_path(context, shown) in in_scope
    }
    date = (today or datetime.date.today()).isoformat()
    for path, blob in content_hashes(paths).items():
        record[context.shown(path)] = {"hash": blob, "date": date}
    write_coverage(context, record)
    return []


def changed_count(context):
    """How many in-scope files changed since their last full read."""
    always, to_pack = audit_scope(context)
    return len(changed_files(context, always + to_pack, load_coverage(context)))


def name_pattern(context, path):
    """(label, regex) of how other files name `path`: its file name; a skill
    also by its name in backticks or as skills/<name>/ (every skill file is
    SKILL.md), an agent also by its name in backticks."""
    names = [re.escape(path.name)]
    if path.name == "SKILL.md":
        skill = re.escape(path.parent.name)
        names = [f"`{skill}`", f"skills/{skill}/"]
    elif path.parent == context.claude_dir / "agents":
        names.append(f"`{re.escape(path.stem)}`")
    pattern = "|".join(f"{NAME_BEFORE}{name}{NAME_AFTER}" for name in names)
    return context.shown(path), re.compile(pattern)


def named_in_unchanged(context, changed, unchanged):
    """`path:line: changed file` for every line of an unchanged file that
    names a changed file. Each unchanged file is read once."""
    patterns = [name_pattern(context, path) for path in changed]
    lines = []
    for path in unchanged:
        for number, line in enumerate(read_text(path).splitlines(), start=1):
            for label, pattern in patterns:
                if pattern.search(line):
                    lines.append(f"{context.shown(path)}:{number}: {label}")
    return lines


def plan_lines(context, mode, agents=None):
    """The audit plan as printed lines. mode is "full" or "partial"; agents
    repacks into exactly that many parts. Raises ValueError for an agent
    count the files cannot fill."""
    always, in_scope_to_pack = audit_scope(context)
    in_scope = always + in_scope_to_pack
    changed = set(changed_files(context, in_scope, load_coverage(context)))
    changed_to_pack = [path for path in in_scope_to_pack if path in changed]
    if mode == "partial":
        if not changed:
            return [NOTHING_TO_AUDIT]
        to_pack = changed_to_pack
    else:
        to_pack = [
            path
            for path in in_scope_to_pack
            if path in changed or not is_record(context, path)
        ]

    always_bytes = sum(part.size for part in always_loaded_parts(context))
    packed_tokens = tokens(reading_total(to_pack))
    if agents is None:
        parts = proposed_parts(to_pack)
    elif not 1 <= agents <= max(1, len(to_pack)):
        raise ValueError(f"--agents {agents}: {len(to_pack)} files to pack")
    else:
        parts = split_evenly(to_pack, agents) if to_pack else [[]]

    descriptions = len(description_sizes(context))
    lines = [
        f"Always loaded (every part reads it, not packed): {len(always)} files"
        f" + {descriptions} skill and agent descriptions, ~{tokens(always_bytes):,}"
        " tokens",
        *[context.shown(path) for path in always],
        f"To pack ({mode} audit): {len(to_pack)} files, ~{packed_tokens:,} tokens"
        f" (an estimate: bytes/{BYTES_PER_TOKEN}, a picture by its size in pixels)",
        f"{'Proposed' if agents is None else 'Chosen'} agents: {len(parts)}"
        f" (at most ~{READING_BUDGET_TOKENS:,} tokens each when proposed)",
        f"Expected cost: ~{len(parts) * MEASURED_TOKENS_PER_AGENT:,} tokens"
        f" ({MEASURED_TOKENS_PER_AGENT:,} per agent, measured {MEASURED_ON})",
    ]
    if mode == "full":
        left_out = len(in_scope_to_pack) - len(to_pack)
        lines.append(f"Left out: {left_out} unchanged decisions and book errata")
        partial_count = len(proposed_parts(changed_to_pack))
        lines.append(
            f"A partial audit would read: {len(changed_to_pack)} files,"
            f" ~{tokens(reading_total(changed_to_pack)):,} tokens,"
            f" {partial_count} agents"
        )
    changed_always = [path for path in always if path in changed]
    if mode == "partial" and changed_always:
        lines.append("## Changed always-loaded files")
        lines += [context.shown(path) for path in changed_always]
    for number, part in enumerate(parts, start=1):
        lines.append(
            f"## Part {number}: ~{tokens(reading_total(part)):,} tokens,"
            f" {len(part)} files"
        )
        lines += [context.shown(path) for path in part]
    if mode == "partial":
        unchanged = [path for path in in_scope if path not in changed]
        changed_in_order = [path for path in in_scope if path in changed]
        lines.append(NAMED_IN_HEADING)
        lines += named_in_unchanged(context, changed_in_order, unchanged)
    return lines
