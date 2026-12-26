"""Read a shell command as text: its simple commands, the files they change,
and the files that Python code inside it writes. Nothing is run.

Shared by transcript_report.py, which counts such commands in the transcripts
of Claude Code, and hook_reminders.py, which reads each one before it runs.
The hook starts on every Bash call, so this file imports only light modules
and every pattern takes time linear in the length of the command.

Not seen: a script file that writes, `find -delete`, `xargs rm`, a command
behind `timeout 5` or `sudo -u me`, the text of `bash -c "rm ..."`, `perl -pi`,
`cp --target-directory=folder`. Of a `for` list only the first item is read,
and a cd inside ( ) is taken to last after it.

Usage: imported, never run directly:
    for step in shell_lib.shell_steps("cd misc; rm a.txt", "/vault"):
        print(step.file_changes())
    shell_lib.written_paths("echo x > a.txt", "/vault", {})
Reads and writes: nothing.
Self-tests: transcript_report_selftest.py (the steps), hooks_selftest.py
(written_paths).
Needs: Python 3.8+, standard library only.
"""

import ast
import bisect
import collections
import itertools
import os
import re
import shlex
import warnings
from dataclasses import dataclass, field

HOME = os.path.expanduser("~")

# ---- Reading the words of a command ----

HEREDOC_START = re.compile(r"(?<!<)<<(?!<)-?[ \t]*['\"\\]?(\w+)['\"]?")
HEREDOC_END = re.compile(r"[ \t]*(\w+)[ \t]*(?=\)|$)")
MKTEMP = re.compile(r"\"?\$\(\s*mktemp\b[^)]{0,200}\)\"?")
MKTEMP_PATH = "/tmp/mktemp"
QUOTE_OR_SPECIAL = re.compile(
    r"\\\n|\\.|'[^']*'|\"(?:\\.|[^\"\\])*\"|(?<![^\s;&|()])#[^\n]*|\$\(|`|\n", re.S
)
# Stand-ins that survive shlex, which drops the quotes: a `$` or a backtick
# that is plain text, the start of a command substitution, and a mark in every
# word with a quoted part, so a quoted `>` or "" is not taken for an operator
PLAIN_CHARACTER = "\x01"
SUBSTITUTION = "\x02"
QUOTED = "\x03"
# Stands before the number of a heredoc, where its marker was
HEREDOC_MARK = "\x04"
# A named variable, a positional parameter ($1, $@, $*) or a substitution
SHELL_VARIABLE = re.compile(r"\$\{?[A-Za-z_0-9@*]|\$\(|`|" + SUBSTITUTION)
KNOWN_VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)
PUNCTUATION = ";&|<>()"
# Words that can stand before the command itself
LEADING_WORDS = frozenset(
    "do then else elif if while until ! { time sudo command env nohup export".split()
)

GIT_VALUE_OPTIONS = ("-C", "-c")
# Options whose value is a commit message, or the file that holds it
MESSAGE_OPTION = re.compile(r"^(?:-[a-zA-Z]*[mF]|--message|--file)$")
MESSAGE_IN_WORD = re.compile(r"^(?:--message=|--file=|-[mF].)", re.S)


@dataclass
class FileChange:
    """What one command does to files: overwrite, move, delete or commit."""

    words: list  # the words the literal-path rule reads
    written: list  # absolute paths that get new content
    removed: list = field(default_factory=list)
    is_append: bool = False
    command: str = ">"  # what made the change; a redirection by default


@dataclass
class ShellStep:
    """One simple command of a longer command line."""

    words: list
    variables: dict  # name -> value, as far as the command line shows them
    directory: str
    is_folder_hidden: bool  # an earlier cd went to a folder not readable here
    redirects: list = field(default_factory=list)  # (raw target, is_append)
    heredocs: list = field(default_factory=list)  # the texts it gets on stdin

    def path(self, word):
        """A word as an absolute path, known variables filled in."""

        def value(match):
            name = match.group(1) or match.group(2)
            return self.variables.get(name, match.group(0))

        filled = os.path.expanduser(KNOWN_VARIABLE.sub(value, word))
        if filled.startswith(("$", SUBSTITUTION, "`")):
            return filled  # starts with an unknown value: no folder is known
        return os.path.normpath(os.path.join(self.directory, filled))

    def file_changes(self):
        """Every change to files that the text of the command shows."""
        changes = [
            FileChange([target], [self.path(target)], is_append=is_append)
            for target, is_append in self.redirects
        ]
        command = os.path.basename(self.words[0]) if self.words else ""
        reader = {
            "rm": self.removal,
            "rmdir": self.removal,
            "unlink": self.removal,
            "mv": self.transfer,
            "cp": self.transfer,
            "tee": self.tee,
            "sed": self.sed,
            "git": self.git,
        }.get(command)
        change = reader() if reader else None
        if change:
            change.command = command
            changes.append(change)
        return changes

    def operands(self):
        """The words after the command that are not options."""
        return [word for word in self.words[1:] if not word.startswith("-")]

    def removal(self):
        paths = [self.path(word) for word in self.operands()]
        return FileChange(self.words[1:], [], paths) if paths else None

    def transfer(self):
        """cp and mv; `cp a b folder` writes folder/a and folder/b."""
        operands = self.operands()
        if "-t" in self.words[1:-1]:
            folder = self.words[self.words.index("-t") + 1]
            sources = [word for word in operands if word != folder]
        elif len(operands) >= 2:
            *sources, folder = operands
        else:
            return None
        target = self.path(folder)
        written = [target]
        if not os.path.splitext(target)[1]:
            names = [os.path.basename(self.path(source)) for source in sources]
            written = [os.path.join(target, name) for name in names]
        is_move = os.path.basename(self.words[0]) == "mv"
        removed = [self.path(source) for source in sources] if is_move else []
        return FileChange(self.words[1:], written, removed)

    def tee(self):
        is_append = any(word in ("-a", "--append") for word in self.words)
        paths = [self.path(word) for word in self.operands()]
        return FileChange(self.words[1:], paths, is_append=is_append)

    def sed(self):
        """sed -i; the first operand is the script unless -e or -f gave it."""
        options = [word for word in self.words[1:] if word.startswith("-")]
        if not any(re.match(r"-[a-zA-Z]*i|--in-place", word) for word in options):
            return None
        is_script_given = any(re.match(r"-[a-zA-Z]*[ef]$", word) for word in options)
        files = self.operands()[0 if is_script_given else 1 :]
        if is_script_given:
            scripts = [
                script
                for option, script in zip(self.words, self.words[1:])
                if re.match(r"-[a-zA-Z]*[ef]$", option)
            ]
            files = [word for word in files if word not in scripts]
        # Only the files: a variable in the script does not hide the target
        return FileChange(files, [self.path(word) for word in files])

    def git(self):
        """git commit, rm, mv and restore; commit messages are left out."""
        repository = "."
        rest = self.words[1:]
        judged = []
        while len(rest) > 1 and rest[0].startswith("-"):
            size = 2 if rest[0] in GIT_VALUE_OPTIONS else 1
            if rest[0] == "-C":
                repository = rest[1]
            judged += rest[:size]
            rest = rest[size:]
        if not rest:
            return None
        action, *arguments = rest
        folder = self.path(repository)
        if action == "commit":
            words = judged + [action] + without_messages(arguments)
            return FileChange(words, [folder])
        inside = ShellStep([], self.variables, folder, self.is_folder_hidden)
        paths = [inside.path(word) for word in arguments if not word.startswith("-")]
        if action == "rm":
            return FileChange(judged + [action] + arguments, [], paths)
        if action == "mv":
            return FileChange(judged + [action] + arguments, paths[-1:], paths[:-1])
        if action == "restore":
            return FileChange(judged + [action] + arguments, paths)
        return None


def without_messages(arguments):
    """The arguments of git commit without the message or its file."""
    kept = []
    is_message = False
    for word in arguments:
        if is_message:
            is_message = False
        elif MESSAGE_OPTION.match(word):
            is_message = True
        elif not MESSAGE_IN_WORD.match(word):
            kept.append(word)
    return kept


def mark_specials(match):
    """Rewrite one quoted or special part, so shlex keeps what it means."""
    text = match.group(0)
    if text == "\\\n":
        return " "
    if text == "\n":
        return " ; "
    if text == "$(":
        return SUBSTITUTION + "("
    if text == "`":
        return SUBSTITUTION
    if text.startswith("#"):
        return ""
    if text.startswith("'"):
        return QUOTED + re.sub(r"[$`]", PLAIN_CHARACTER, text)
    # An escaped $ or backtick, alone or in double quotes, is plain text
    return QUOTED + re.sub(r"\\[$`]", PLAIN_CHARACTER, text)


def split_heredocs(command):
    """(the command without the texts of its heredocs, those texts). In the
    command each marker becomes HEREDOC_MARK and the index of its text; a
    marker whose end is missing stays as it is."""
    lines = command.split("\n")
    end_lines = collections.defaultdict(list)  # marker -> its line numbers
    for number, line in enumerate(lines):
        end = HEREDOC_END.match(line)
        if end:
            end_lines[end.group(1)].append(number)
    kept_lines = []
    heredocs = []
    number = 0
    while number < len(lines):
        line = lines[number]
        number += 1
        pieces = []
        position = 0
        for start in HEREDOC_START.finditer(line):
            candidates = end_lines[start.group(1)]
            index = bisect.bisect_left(candidates, number)
            if index == len(candidates):
                continue
            end_line = candidates[index]
            pieces += [line[position : start.start()], f"<<{HEREDOC_MARK}"]
            pieces.append(f"{len(heredocs)} ")
            position = start.end()
            heredocs.append("\n".join(lines[number:end_line]))
            number = end_line + 1
        kept_lines.append("".join(pieces) + line[position:])
        if pieces:
            # What follows the end marker, as in `EOF)`, is read like a line
            number -= 1
            lines[number] = lines[number][HEREDOC_END.match(lines[number]).end() :]
    return "\n".join(kept_lines), heredocs


def shell_tokens(text):
    """Words and operators of a command without heredocs, words with a quoted
    part marked by QUOTED; ValueError on an open quote."""
    text = MKTEMP.sub(MKTEMP_PATH, text)
    text = QUOTE_OR_SPECIAL.sub(mark_specials, text)
    lexer = shlex.shlex(text, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def split_steps(tokens):
    """(words, redirects, heredoc indexes) of each simple command in a token
    list."""
    parts = []
    words, redirects, heredocs = [], [], []
    expected = None  # what the next word is: "write", "append" or "skip"
    for token in tokens:
        if token.strip(PUNCTUATION):
            token = token.replace(QUOTED, "")
            if expected in ("write", "append"):
                redirects.append((token, expected == "append"))
            elif expected is None:
                words.append(token)
            elif token.startswith(HEREDOC_MARK):
                heredocs.append(int(token[1:]))
            expected = None
        elif ">" in token:
            if words and words[-1].isdigit():
                words.pop()  # the 2 of `2> file`
            if token.endswith("&"):
                expected = "skip"
            else:
                expected = "append" if ">>" in token else "write"
        elif "<" in token:
            expected = "skip"
        else:
            parts.append((words, redirects, heredocs))
            words, redirects, heredocs = [], [], []
            expected = None
    parts.append((words, redirects, heredocs))
    return parts


def shell_steps(command, directory, variables=None):
    """The simple commands of a command line, in order. Follows cd and the
    variables set on the way, on top of those given; of a `for` list it
    takes the first item."""
    steps = []
    variables = dict(variables or {})
    is_hidden = False
    previous = (directory, is_hidden)  # where `cd -` goes
    text, heredocs = split_heredocs(command)
    for words, redirects, indexes in split_steps(shell_tokens(text)):
        step = ShellStep([], dict(variables), directory, is_hidden, redirects)
        step.heredocs = [heredocs[index] for index in indexes]
        while words and (words[0] in LEADING_WORDS or ASSIGNMENT.match(words[0])):
            assignment = ASSIGNMENT.match(words[0])
            if assignment:
                name, value = assignment.groups()
                variables[name] = KNOWN_VARIABLE.sub(
                    lambda match: variables.get(
                        match.group(1) or match.group(2), match.group(0)
                    ),
                    value,
                )
            words = words[1:]
        if len(words) > 3 and words[0] == "for" and words[2] == "in":
            variables[words[1]] = words[3]
        step.words = words
        steps.append(step)
        if words and words[0] in ("cd", "pushd"):
            target = words[1] if len(words) > 1 else HOME
            if target == "-":
                following = previous
            else:
                has_variable = any(SHELL_VARIABLE.search(word) for word in words[1:])
                # A literal relative cd stays in the hidden folder before it
                is_relative = not target.startswith(("/", "~"))
                following = (
                    step.path(target),
                    has_variable or (is_hidden and is_relative),
                )
            previous = (directory, is_hidden)
            directory, is_hidden = following
    return steps


# ---- Python code inside a command ----

PYTHON_NAME = re.compile(r"python[\d.]*")
CODE_OPTION = re.compile(r"-[A-Za-z]*c")
PYTHON_VALUE_OPTIONS = ("-W", "-X")
# Stays in every path below it, so written_paths() leaves those out
UNKNOWN_FOLDER = SUBSTITUTION
WRITE_MODE = re.compile(r"[wax+]")
WRITE_METHODS = ("write_text", "write_bytes")
OPEN_MODULES = ("io", "codecs")
PATH_CLASSES = ("Path", "PurePath", "PosixPath")
# Methods that give the same path, as far as a written file goes
SAME_PATH_METHODS = ("absolute", "resolve", "as_posix")
# Limits on made-up or generated code; real scripts stay far below
CALLS_FOLLOWED_MAX = 200
VALUES_MAX = 100
VALUE_LENGTH_MAX = 4096  # no path is longer (PATH_MAX of Linux)


def python_program(step):
    """(the code a python step gets on its command line or on stdin, the
    script file it runs); each None when there is none."""
    if not step.words or not PYTHON_NAME.fullmatch(os.path.basename(step.words[0])):
        return None, None
    words = iter(step.words[1:])
    for word in words:
        if CODE_OPTION.fullmatch(word):
            return next(words, ""), None
        if word in PYTHON_VALUE_OPTIONS:
            next(words, None)
        elif word == "-":
            break
        elif not word.startswith("-"):
            return None, step.path(word)
    return (step.heredocs[-1] if step.heredocs else None), None


class PythonWrites(ast.NodeVisitor):
    """The paths a piece of Python code opens for writing, as far as its text
    shows them: literals, and names, joins and f-strings made of literals.

    Statements are read in order, a branch as if it always ran. A function
    is read where it is called, with the arguments of that call."""

    def __init__(self, directory):
        self.directory = directory
        self.names = {}  # name -> its possible values, all strings
        self.functions = {}
        self.calls_followed = 0
        self.paths = []

    # Which strings an expression can be; [] when the text does not show it

    def values(self, node):
        if isinstance(node, ast.Constant):
            return [node.value] if isinstance(node.value, str) else []
        if isinstance(node, ast.Name):
            return self.names.get(node.id, [])
        if isinstance(node, ast.FormattedValue):
            return self.values(node.value)
        if isinstance(node, ast.JoinedStr):
            return self.combined(node.values, "".join)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return self.combined([node.left, node.right], "".join)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return self.combined([node.left, node.right], join_path)
        if isinstance(node, ast.Call):
            return self.call_values(node)
        return []

    def combined(self, nodes, join):
        """Every way to join one value of each node, short enough for a path."""
        choices = itertools.product(*(self.values(node) for node in nodes))
        return [
            join(parts)
            for parts in itertools.islice(choices, VALUES_MAX)
            if sum(map(len, parts)) <= VALUE_LENGTH_MAX
        ]

    def call_values(self, node):
        name = dotted_name(node.func)
        method = name.rpartition(".")[2]
        if name in ("Path.home", "pathlib.Path.home"):
            return [HOME]
        if name in ("os.path.expanduser", "expanduser") and len(node.args) == 1:
            return [os.path.expanduser(value) for value in self.values(node.args[0])]
        is_path = method in PATH_CLASSES or name in ("os.path.join", "str")
        if is_path and node.args:
            return self.combined(node.args, join_path)
        if isinstance(node.func, ast.Attribute):
            values = self.values(node.func.value)
            if method == "expanduser":
                return [os.path.expanduser(value) for value in values]
            if method in SAME_PATH_METHODS:
                return values
        return []

    # Statements that give names their values

    def bind(self, target, value_nodes):
        """Give the target of an assignment or a loop its values."""
        if isinstance(target, ast.Name):
            values = [value for node in value_nodes for value in self.values(node)]
            self.names[target.id] = values[:VALUES_MAX]
        elif isinstance(target, (ast.Tuple, ast.List)):
            rows = [
                node.elts
                for node in value_nodes
                if isinstance(node, (ast.Tuple, ast.List))
                and len(node.elts) == len(target.elts)
            ]
            for index, part in enumerate(target.elts):
                self.bind(part, [row[index] for row in rows])

    def visit_Assign(self, node):
        self.visit(node.value)
        for target in node.targets:
            self.bind(target, [node.value])

    def visit_AnnAssign(self, node):
        if node.value:
            self.visit(node.value)
            self.bind(node.target, [node.value])

    def visit_AugAssign(self, node):
        self.visit(node.value)
        self.bind(node.target, [])

    def visit_For(self, node):
        self.visit(node.iter)
        is_list = isinstance(node.iter, (ast.List, ast.Tuple, ast.Set))
        self.bind(node.target, node.iter.elts if is_list else [])
        for statement in node.body + node.orelse:
            self.visit(statement)

    # Functions

    def visit_FunctionDef(self, node):
        self.functions[node.name] = node

    def follow_call(self, function, call):
        """Read the body of a function with the arguments of one call."""
        if self.calls_followed >= CALLS_FOLLOWED_MAX:
            return
        self.calls_followed += 1
        parameters = [argument.arg for argument in function.args.args]
        arguments = dict(zip(parameters, call.args))
        arguments.update({keyword.arg: keyword.value for keyword in call.keywords})
        values = {
            name: self.values(arguments[name]) if name in arguments else []
            for name in parameters
        }
        outer_names = self.names
        self.names = {**outer_names, **values}
        for statement in function.body:
            self.visit(statement)
        self.names = outer_names

    # Calls that write

    def visit_Call(self, node):
        self.generic_visit(node)
        name = dotted_name(node.func)
        module, _, method = name.rpartition(".")
        if name in self.functions:
            self.follow_call(self.functions[name], node)
        elif name == "os.chdir" and node.args:
            folders = self.values(node.args[0])
            folder = folders[0] if len(folders) == 1 else UNKNOWN_FOLDER
            self.directory = os.path.join(self.directory, folder)
        elif name == "open" or (method == "open" and module in OPEN_MODULES):
            if node.args and self.is_write_mode(node, position=1):
                self.add_paths(node.args[0])
        elif isinstance(node.func, ast.Attribute):
            is_write = method == "open" and self.is_write_mode(node, position=0)
            if is_write or method in WRITE_METHODS:
                self.add_paths(node.func.value)

    def is_write_mode(self, call, position):
        modes = [keyword.value for keyword in call.keywords if keyword.arg == "mode"]
        modes += call.args[position : position + 1]
        return any(
            WRITE_MODE.search(mode) for node in modes for mode in self.values(node)
        )

    def add_paths(self, node):
        for path in self.values(node):
            self.paths.append(os.path.join(self.directory, path))


def join_path(parts):
    return os.path.join(*parts)


def dotted_name(node):
    """`os.path.join` for that expression; for a method of anything else only
    `.name`; "" for other expressions."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{dotted_name(node.value)}.{node.attr}"
    return ""


def python_writes(code, directory):
    """The paths that Python code run in the directory opens for writing.
    Code that does not parse, or is nested too deep to read, shows none."""
    reader = PythonWrites(directory)
    try:
        with warnings.catch_warnings():
            # An invalid escape in the code would print a warning here
            warnings.simplefilter("ignore")
            tree = ast.parse(code)
        reader.visit(tree)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        pass
    return reader.paths


# ---- What a whole command writes ----

# git restore, git mv and git commit also change files, but bring no new text
WRITING_COMMANDS = (">", "tee", "sed", "cp", "mv")
# Left in a path by a variable, a substitution or a {list}: no single file
UNKNOWN_IN_PATH = re.compile(rf"[$`{{{PLAIN_CHARACTER}{SUBSTITUTION}]")


def written_paths(command, directory, variables):
    """The absolute paths a command gives new content, in order: by a
    redirection, tee, sed -i, cp, mv, or Python code in the command itself, a
    script it writes from a heredoc and runs included. Paths the text does
    not show are left out. ValueError on an open quote."""
    paths = []
    saved_scripts = {}  # path -> text of a heredoc saved there
    for step in shell_steps(command, directory, variables):
        for change in step.file_changes():
            if change.command in WRITING_COMMANDS:
                paths += change.written
                if step.heredocs:
                    saved_scripts.update(
                        dict.fromkeys(change.written, step.heredocs[-1])
                    )
        code, script = python_program(step)
        code = code or saved_scripts.get(script)
        if code:
            paths += python_writes(code, step.directory)
    return [
        os.path.normpath(path) for path in paths if not UNKNOWN_IN_PATH.search(path)
    ]
