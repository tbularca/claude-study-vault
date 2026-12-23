"""Check, list and apply the findings files of a config audit.

Each config-reviewer agent of a full or partial audit writes its findings to
.claude/audits/YYYY-MM-DD/part-K.txt. This script checks that file, merges
the parts into one list, and applies the replacements of the findings the
owner picked. Design: specs/audit-findings-spec.md.

File format. Plain text with marker lines, nothing escaped: a text between
two markers stands exactly as it is in the file it comes from.

    === FINDING 3
    type: stale fact
    severity: low
    place: .claude/agents/figure-builder.md:4
    problem: the description still says one run, decision 0053 set runs of 15
    verdict:
    file: .claude/agents/figure-builder.md
    --- OLD
    Draws the figure list of a set of notes in one run - writes
    --- NEW
    Draws the figure list of a set of notes - writes
    --- END
    === END

- Findings are numbered 1, 2, 3 ... in the file. `severity` is high, medium
  or low. `place` is the path:line a reader opens (several: comma between).
- `verdict` stays empty in the agent's file. The main session fills in Fix,
  Contest, Escalate or Decline, and may add `reason:`.
- A finding holds one or more edits, each a `file:` line and its OLD and NEW
  texts, applied in order. Paths are vault-relative or start with ~/.claude/.
- OLD occurs exactly once in its file. An empty NEW deletes OLD. The line
  break before a marker is not part of the text, so one empty line at the end
  of a text stands for a final line break (to delete whole lines).
- A fix that is no replacement (delete a file, a choice between designs) is
  an `action:` line in plain words instead of edits: listed, never run.
- A text cannot hold a line that is itself the next marker (`--- NEW` in an
  OLD text, `--- END` in a NEW text): use an `action:` line then.
- Other blocks: `=== READ IN FULL` and `=== NOT READ` (one path per line, the
  second with a reason after ": "), and free text under `=== UNVERIFIED`,
  `=== DISMISSED` and `=== PRACTICES`. Every block closes with `=== END`.
  READ IN FULL is required: config_audit.py --record-from reads it.

Usage: ~/.local/share/vault-verify/bin/python .verificare/audit_findings.py \\
           check .claude/audits/2026-12-23/part-3.txt
    check PATH...   format, and every OLD against its file; changes nothing.
                    Findings with the verdict Contest, Escalate or Decline
                    are left out of the OLD check
    list PATH...    every finding of all parts, worst first, one line each,
                    then the places two findings share
    apply PATH...   apply the findings with the verdict Fix; run it only
                    after the owner picked. --skip 2.5 3.1 leaves out picks
                    he declined (part.finding). All or nothing: one OLD that
                    does not occur exactly once and no file is written
PATH is a findings file or a folder of them (part-*.txt).
Reads: the findings files and the files they name. Writes: only `apply`,
only the files named by the applied edits. Prints problems and a total;
exit 1 on any problem.
Needs: Python 3.8+, standard library only.
"""

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent
HOME = Path.home()

SEVERITIES = ["high", "medium", "low"]  # worst first
VERDICTS = ["Fix", "Contest", "Escalate", "Decline"]
FINDING_KEYS = {
    "type",
    "severity",
    "place",
    "problem",
    "verdict",
    "reason",
    "action",
    "file",
}
REQUIRED_KEYS = ["type", "severity", "place", "problem"]
LIST_BLOCKS = {"READ IN FULL", "NOT READ"}
TEXT_BLOCKS = {"UNVERIFIED", "DISMISSED", "PRACTICES"}

BLOCK_START = re.compile(r"^=== (.+)$")
BLOCK_END = "=== END"
OLD_MARKER = "--- OLD"
NEW_MARKER = "--- NEW"
EDIT_END = "--- END"
FINDING_NAME = re.compile(r"^FINDING (\d+)$")
KEY_LINE = re.compile(r"^([a-z]+):(?: (.*))?$")
PART_NAME = re.compile(r"part-(\d+)\.txt$")


@dataclass
class Edit:
    file: str
    old: str
    new: str


@dataclass
class Finding:
    part: str
    number: int
    fields: dict = field(default_factory=dict)
    edits: list = field(default_factory=list)

    @property
    def label(self):
        """part.finding, the form --skip takes."""
        return f"{self.part}.{self.number}"

    @property
    def verdict(self):
        return self.fields.get("verdict", "")


@dataclass
class FindingsFile:
    path: Path
    part: str
    findings: list = field(default_factory=list)
    blocks: dict = field(default_factory=dict)  # block name -> its lines
    problems: list = field(default_factory=list)


# ---- Reading a findings file ----


def read_until(lines, start, marker):
    """The lines from `start` up to `marker`, and the index after it; None
    for the lines when the marker never comes."""
    for index in range(start, len(lines)):
        if lines[index] == marker:
            return lines[start:index], index + 1
    return None, len(lines)


def parse_finding(result, finding, lines, start):
    """Read one finding block into `finding`; returns the index after it."""
    index = start
    current_file = None
    while index < len(lines):
        line = lines[index]
        place = f"{result.path.name}:{index + 1}"
        index += 1
        if line == BLOCK_END:
            return index
        if line == OLD_MARKER:
            old, index = read_until(lines, index, NEW_MARKER)
            new = None
            if old is not None:
                new, index = read_until(lines, index, EDIT_END)
            if new is None:
                result.problems.append(
                    f"{place}: {OLD_MARKER} without {NEW_MARKER} and {EDIT_END}"
                )
                return index
            if current_file is None:
                result.problems.append(f"{place}: an edit without a `file:` line")
            else:
                finding.edits.append(Edit(current_file, "\n".join(old), "\n".join(new)))
            continue
        if not line.strip():
            continue
        key_line = KEY_LINE.match(line)
        if not key_line or key_line.group(1) not in FINDING_KEYS:
            result.problems.append(f"{place}: not a key or a marker: {line[:60]}")
            continue
        key, value = key_line.group(1), (key_line.group(2) or "").strip()
        if key == "file":
            current_file = value
        elif key in finding.fields:
            result.problems.append(f"{place}: `{key}:` twice in one finding")
        else:
            finding.fields[key] = value
    result.problems.append(f"finding {finding.label}: no {BLOCK_END}")
    return index


def parse_file(path):
    """A findings file as a FindingsFile; format problems are collected."""
    named = PART_NAME.search(path.name)
    part = named.group(1) if named else path.stem
    result = FindingsFile(path, part)
    lines = path.read_text(encoding="utf-8").split("\n")
    index = 0
    while index < len(lines):
        start = BLOCK_START.match(lines[index])
        place = f"{path.name}:{index + 1}"
        text = lines[index]
        index += 1
        if not start:
            if text.strip():
                result.problems.append(f"{place}: text outside a block: {text[:60]}")
            continue
        name = start.group(1)
        finding_name = FINDING_NAME.match(name)
        if finding_name:
            finding = Finding(part, int(finding_name.group(1)))
            result.findings.append(finding)
            index = parse_finding(result, finding, lines, index)
        elif name in LIST_BLOCKS | TEXT_BLOCKS:
            block, index = read_until(lines, index, BLOCK_END)
            if block is None:
                result.problems.append(f"{place}: `=== {name}` has no {BLOCK_END}")
            else:
                result.blocks[name] = [line for line in block if line.strip()]
        else:
            result.problems.append(f"{place}: unknown block `{name}`")
    result.problems += form_problems(result)
    return result


def form_problems(result):
    """Numbering, required keys, allowed values, and a fix for each finding."""
    problems = []
    numbers = [finding.number for finding in result.findings]
    if numbers != list(range(1, len(numbers) + 1)):
        problems.append(f"{result.path.name}: findings are not numbered 1, 2, 3 ...")
    if "READ IN FULL" not in result.blocks:
        problems.append(f"{result.path.name}: no `=== READ IN FULL` block")
    for finding in result.findings:
        for key in REQUIRED_KEYS:
            if not finding.fields.get(key):
                problems.append(f"finding {finding.label}: no `{key}:`")
        severity = finding.fields.get("severity")
        if severity and severity not in SEVERITIES:
            problems.append(f"finding {finding.label}: severity `{severity}`")
        if finding.verdict and finding.verdict not in VERDICTS:
            problems.append(f"finding {finding.label}: verdict `{finding.verdict}`")
        if bool(finding.edits) == bool(finding.fields.get("action")):
            problems.append(
                f"finding {finding.label}: needs either edits or an `action:` line"
            )
    return problems


def given_files(texts):
    """The findings files of the command line; a folder gives its parts, in
    number order."""
    paths = []
    for text in texts:
        path = Path(text)
        if path.is_dir():
            parts = [p for p in path.glob("part-*.txt") if PART_NAME.search(p.name)]
            paths += sorted(parts, key=lambda p: int(PART_NAME.search(p.name)[1]))
        else:
            paths.append(path)
    return paths


# ---- Checking and applying edits ----


def target_path(text, vault, home):
    """The file an edit names, or None when it is outside the vault and
    ~/.claude (an edit must never reach any other place)."""
    path = home / text[2:] if text.startswith("~/") else vault / text
    resolved = path.resolve()
    for allowed in (vault.resolve(), (home / ".claude").resolve()):
        if allowed in resolved.parents:
            return resolved
    return None


def plan_edits(findings, vault, home):
    """({path: new text}, problems) of all edits of `findings`, in order.
    Nothing is written."""
    originals = {}
    texts = {}
    problems = []
    for finding in findings:
        for edit in finding.edits:
            path = target_path(edit.file, vault, home)
            if path is None or not path.is_file():
                problems.append(f"finding {finding.label}: no file {edit.file}")
                continue
            if path not in texts:
                # newline="" keeps \r\n as it is, so a write changes only the edit
                with open(path, encoding="utf-8", newline="") as handle:
                    originals[path] = texts[path] = handle.read()
            if not edit.old:
                problems.append(f"finding {finding.label}: empty OLD for {edit.file}")
                continue
            count = texts[path].count(edit.old)
            if count != 1:
                note = ""
                if count == 0 and originals[path].count(edit.old) == 1:
                    note = " (an earlier edit changed it: two findings overlap)"
                problems.append(
                    f"finding {finding.label}: OLD occurs {count} times in"
                    f" {edit.file}{note}: {edit.old[:60]!r}"
                )
                continue
            texts[path] = texts[path].replace(edit.old, edit.new)
    return texts, problems


def check(files, vault=VAULT, home=HOME):
    """Problem lines of the findings files: their form, then every OLD."""
    problems = [problem for item in files for problem in item.problems]
    findings = [
        finding
        for item in files
        for finding in item.findings
        if finding.verdict in ("", "Fix")
    ]
    return problems + plan_edits(findings, vault, home)[1]


def apply(files, skip, vault=VAULT, home=HOME):
    """Apply every finding with the verdict Fix that is not in `skip`.
    Returns (problems, changed paths, findings with an action to do by hand)."""
    problems = [problem for item in files for problem in item.problems]
    findings = [finding for item in files for finding in item.findings]
    labels = {finding.label for finding in findings}
    problems += [f"--skip {label}: no such finding" for label in skip - labels]
    problems += [
        f"finding {finding.label}: no verdict yet"
        for finding in findings
        if not finding.verdict
    ]
    picked = [f for f in findings if f.verdict == "Fix" and f.label not in skip]
    texts, edit_problems = plan_edits(picked, vault, home)
    problems += edit_problems
    if problems:
        return problems, [], []
    for path, text in texts.items():
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    return [], sorted(texts), [f for f in picked if f.fields.get("action")]


# ---- Listing ----


def severity_rank(finding):
    severity = finding.fields.get("severity", "")
    return SEVERITIES.index(severity) if severity in SEVERITIES else len(SEVERITIES)


def list_lines(files):
    """Every finding, worst first, then the places more than one names."""
    findings = [finding for item in files for finding in item.findings]
    lines = []
    for finding in sorted(findings, key=severity_rank):
        fields = finding.fields
        fix = fields.get("action") or f"{len(finding.edits)} edit(s)"
        lines.append(
            f"{finding.label} [{fields.get('severity')}]"
            f" {finding.verdict or 'no verdict'} | {fields.get('type')} |"
            f" {fields.get('place')} | {fields.get('problem')} | {fix}"
        )
    by_place = defaultdict(list)
    for finding in findings:
        for place in finding.fields.get("place", "").split(","):
            by_place[place.strip()].append(finding.label)
    for place, labels in by_place.items():
        if len(labels) > 1:
            lines.append(f"same place {place}: {', '.join(labels)}")
    return lines


def main():
    parser = argparse.ArgumentParser(description="Findings files of a config audit.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("check", "format and OLD texts, changes nothing"),
        ("list", "every finding, worst first"),
        ("apply", "apply the findings with the verdict Fix"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("paths", nargs="+", metavar="PATH")
        if name == "apply":
            command.add_argument("--skip", nargs="+", default=[], metavar="K.N")
    args = parser.parse_args()

    paths = given_files(args.paths)
    missing = [str(path) for path in paths if not path.is_file()]
    if missing or not paths:
        print(f"audit_findings: no findings file {', '.join(missing or args.paths)}")
        return 1
    files = [parse_file(path) for path in paths]

    if args.command == "apply":
        problems, changed, by_hand = apply(files, set(args.skip))
        for path in changed:
            print(f"changed {path}")
        for finding in by_hand:
            print(f"by hand, {finding.label}: {finding.fields['action']}")
    else:
        problems = check(files)
        if args.command == "list":
            print("\n".join(list_lines(files)))
    for problem in problems:
        print(problem)
    count = sum(len(item.findings) for item in files)
    print(f"audit_findings: {count} findings, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
