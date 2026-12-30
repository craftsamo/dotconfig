"""Keep runtime-authored Hermes skills inside the learned boundary.

Placement of new skills is NOT decided here. Every ``config.yaml`` sets
``skills.create_dir: skills/learned`` (HERMES_HOME-relative), which
``skill_manage`` consults on every create — flat or ``operations[]``
shape, curator, ``/learn``, background review and the ``/skills approve``
replay alike — so a runtime-authored skill lands at
``<HERMES_HOME>/skills/learned/[<category>/]<name>``.

This plugin used to inject ``category: learned`` through a ``tool_request``
middleware keyed on a top-level ``action == "create"``. Upstream ``72874b0675``
(2026-08-28) made ``operations[]`` the only advertised call shape, so the
rewrite silently missed every batched create and those skills landed in the
profile's skill root. ``create_dir`` cannot miss, so the plugin never adds a
category.

It removes one instead: prompts tell a profile never to write outside
``skills/learned/``, and models read that as "pass ``category: learned``",
which under ``create_dir`` nests ``learned/learned/<name>``. A
``tool_request`` middleware drops exactly that redundant category from
flat and ``operations[]`` creates; any other category passes through. It
also gives a batch's own ``name`` to the operations without one: a write that
waits for the person's answer is stored as its operations alone.

The remaining policy: maintainer-owned skill files are read-only at
runtime. ``write_file`` / ``patch`` and terminal writes that resolve into a
tracked skill root (``<repo>/hermes/**/skills/…`` outside ``learned/``) are
blocked. A hands leaf's procedure that no longer matches the runtime is
REPORTED in the reply ("reported, never patched: the tree is the
maintainer's"), and so is the fix.

A private overlay may own skill trees too; they resolve outside this repo, so
its ``hermes/**/skills/…`` (outside ``learned/``) is guarded the same way.

A Hermes home's skills (``<root>/skills`` and ``<root>/profiles/<name>/skills``,
any profile's) are written by ``skill_manage`` alone, whatever
``skills.write_approval`` says: the file tools do not ask that approval, so
``write_file`` / ``patch`` and terminal writes into those directories are
blocked. Both rules judge a file tool's paths as the tool resolves them for the
task, and refuse a call whose paths cannot be resolved.

``skill_manage`` names its target by skill name, not path, and resolves it
across ``skills.external_dirs`` — the upstream checkout's and
``~/.agents/skills`` included. So every edit (anything but ``create``, flat
or inside ``operations[]``) is resolved with the tool's own lookup and
allowed only when the skill lives under the profile's ``skills.create_dir``
(``learned/``); the post-turn background review edits by name, and a path
check alone let it rewrite the private shelf. A lookup that cannot run
fails closed.

Terminal checks cover literal redirects and known mutators, not arbitrary
program behavior or persistent shell state. This is a topology guard, not a
terminal sandbox. Unsupported evaluation is blocked only with a visible managed
reference. For a home's skills it is blocked also where the lexer, reading past
heredoc bodies and into constructs and substitutions, finds a redirect or a
known mutator writing there. What a program run in a terminal writes is not
seen. Known writes with unresolved targets fail closed. A command of a sandbox
(``terminal/job-shell``, ``terminal/repo-shell``) is not read at all: whatever it
says, it writes in job folders, in the agent's copies of repositories and in the
sandbox's own folders alone.
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, NamedTuple


PLUGINS = Path(__file__).resolve().parents[2]
LEARNED_CATEGORY = "learned"
MANAGED_ROOT = Path(__file__).resolve().parents[3]  # <repo>/hermes
# Private overlay counterpart: the sibling ghq checkout the real config.yaml files
# name in skills.external_dirs (nothing links it into this tree).
PRIVATE_ROOT = Path.home() / "ghq" / "github.com" / "craftsamo" / "private-dotconfig" / "hermes"
SANDBOXED_TERMINALS = ("job_shell", "repo_shell")  # each a ``terminal.backend``, of the plugin of that name
_MUTATORS = {"cp", "mv", "rm", "chmod", "truncate", "tee", "sed"}
_SHELL_OPERATOR = re.compile(r"(?:\d*(?:<<<|<<-|<<|>>|>\||>&|<&|<>|>|<)|&>>|&>|&&|\|\||\|&|;;|;&|[;|&\n()])")
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*=")
_GHQ_ROOT = "$(ghq root)"
_RUNTIME_COMMAND_PATH = re.compile(
    r"(?:\$(?:HERMES_SKILL_DIR|HOME)|\$\{(?:HERMES_SKILL_DIR|HOME)\}|"
    + re.escape(_GHQ_ROOT) + r")(?:/[A-Za-z0-9_.+-]+)+"
)
_SEPARATORS = frozenset({";", "&&", "||", "|", "|&", "&", "\n"})
_GROUPING = frozenset({"(", ")", ";;", ";&"})
# Here-documents and here-strings; quotes, escapes and comments are matched so that a ``<<`` in them is none.
_HERE = re.compile(
    r"""\\.|'[^']*'|"(?:\\.|[^"\\])*"|(?<![^\s;|&()])\#.*|(?P<string><<<)"""
    r"""|<<(?P<dash>-?)[ \t]*(?:'(?P<single>[^'\n]*)'|"(?P<double>[^"\n]*)"|\\?(?P<bare>[^\s'"`;|&<>()\\]+))"""
)
_SUBSTITUTED = "${_}"  # An unexpanded variable where a command substitution stood.
_HERE_BODY = "<<"  # The quote a here-document's body is read under: no other quote opens or closes in it.
# Words that stand in front of a command without changing what it writes.
_LEADING_KEYWORDS = frozenset({"if", "then", "elif", "else", "while", "until", "do", "!", "{", "}",
                               "fi", "done", "esac"})
# Words that open a header (``for x in …``), whose own words are no command.
_HEADER_KEYWORDS = frozenset({"for", "case", "select", "function"})
_LEADING_HOME = re.compile(r"^\$(\{)?(HOME|HERMES_HOME)(?(1)\})(?=/|$)")


class _ShellToken(NamedTuple):
    text: str
    operator: bool = False
    dynamic: bool = False


class _UnresolvedWrite(ValueError):
    """A known write whose target cannot safely be determined."""


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


file_targets = _load("hermes_file_targets", PLUGINS / "_shared" / "file_targets.py")


def _shell_tokens(command: str, grouping: bool = False) -> list[_ShellToken]:
    """Lex literal shell words, retaining operator identity across quoting.

    This is not a shell evaluator. Expansions stay unresolved; only the exact
    ghq-root placeholder is recognized. Other substitutions, grouping and
    here-documents are outside this guard's supported syntax; ``grouping``
    returns the grouping operators as tokens instead.
    """
    tokens: list[_ShellToken] = []
    i = 0
    while i < len(command):
        if command[i].isspace() and command[i] != "\n":
            i += 1
            continue
        if command.startswith("\\\n", i):
            i += 2
            continue
        if command[i] == "#":
            end = command.find("\n", i)
            i = len(command) if end < 0 else end
            continue
        match = _SHELL_OPERATOR.match(command, i)
        if match:
            op = match.group()
            if "<<" in op or (op in _GROUPING and not grouping):
                raise ValueError("unsupported shell grouping or here-document")
            tokens.append(_ShellToken(op, operator=True))
            i = match.end()
            continue
        word: list[str] = []
        start = i
        quote = ""
        dynamic = False
        while i < len(command):
            char = command[i]
            if not quote and (char.isspace() or char in ";|&<>()"):
                break
            if char == "\\" and quote != "'":
                i += 1
                if i == len(command):
                    raise ValueError("unfinished shell escape")
                escaped = command[i]
                if escaped != "\n":
                    if quote == '"' and escaped not in '$`"\\':
                        word.append("\\")
                    word.append(escaped)
            elif char == quote:
                quote = ""
            elif not quote and char in "'\"":
                quote = char
            else:
                if quote != "'":
                    if command.startswith(_GHQ_ROOT, i):
                        # Preserve the fragment, never execute it or invent a path.
                        word.append(_GHQ_ROOT)
                        dynamic = True
                        i += len(_GHQ_ROOT)
                        continue
                    if char == "`" or command.startswith("$(", i):
                        raise ValueError("opaque shell substitution")
                    dynamic |= char == "$" or (not quote and char in "*?[]{}")
                # Only an unquoted leading tilde is expanded, never variables.
                if not quote and i == start and char == "~":
                    end = i + 1
                    while end < len(command) and command[end] not in "/ \t\r\n;|&<>()'\"":
                        end += 1
                    home = command[i:end]
                    expanded = os.path.expanduser(home)
                    dynamic |= expanded == home
                    word.append(expanded)
                    i = end - 1
                else:
                    word.append(char)
            i += 1
        if quote:
            raise ValueError("unfinished shell quote")
        tokens.append(_ShellToken("".join(word), dynamic=dynamic))
    return tokens


def _unwrap_command(words: list[_ShellToken]) -> list[_ShellToken]:
    """Remove literal assignments and common, non-evaluating wrappers."""
    while words:
        if _ASSIGNMENT.match(words[0].text):
            words = words[1:]
            continue
        if words[0].dynamic and not _RUNTIME_COMMAND_PATH.fullmatch(words[0].text):
            raise ValueError("unresolved command name")
        name = os.path.basename(words[0].text)
        if name not in {"env", "command", "builtin", "sudo"}:
            return words
        words = words[1:]
        while words and words[0].text.startswith("-"):
            option = words[0]
            words = words[1:]
            if option.dynamic:
                raise ValueError("unresolved wrapper option")
            if option.text == "--":
                break
            if name == "command" and option.text in {"-v", "-V"}:
                return []  # Command lookup, not execution.
            flags = {
                "env": {"-i", "--ignore-environment", "-0", "--null"},
                "command": {"-p"},
                "builtin": set(),
                "sudo": {"-n", "-E", "-H", "-S", "-b", "-k", "-K"},
            }[name]
            values = {
                "env": {"-u", "--unset"},
                "command": set(),
                "builtin": set(),
                "sudo": {"-u", "-g", "-h", "-p", "-C", "-T", "--user", "--group"},
            }[name]
            if option.text in values:
                if not words or words[0].dynamic:
                    raise ValueError("unresolved wrapper option value")
                words = words[1:]
            elif option.text not in flags and not any(
                option.text.startswith(flag + "=") if flag.startswith("--")
                else option.text.startswith(flag) and len(option.text) > len(flag)
                for flag in values
            ):
                raise ValueError(f"unsupported {name} wrapper option")
    return words


def _command_write_targets(words: list[_ShellToken], cwd: Path | None,
                           dynamic_operands: bool = False) -> tuple[list[_ShellToken], bool]:
    """Return write operands and whether enclosing directories are at risk.

    A mutator with an unexpanded operand is refused unless ``dynamic_operands``,
    which returns it among the targets as it is written.
    """
    if not words:
        return [], False
    name = os.path.basename(words[0].text)
    args = words[1:]
    if name in {"eval", "source", ".", "exec",
                "if", "then", "else", "elif", "fi", "for", "while", "until",
                "do", "done", "case", "esac", "function", "!"}:
        raise ValueError("opaque shell evaluation or shell state change")
    shells = {"sh", "bash", "dash", "zsh", "ksh", "fish"}
    python = bool(re.fullmatch(r"python(?:\d+(?:\.\d+)*)?", name))
    if name in shells | {"node", "nodejs", "perl", "ruby"} or python:
        flags = "cCs" if name in shells else "c" if python else "ep"
        value_options = {"-W", "-X"} if python else {"-o", "-O"} if name in shells else set()
        options = iter(args)
        for arg in options:
            if arg.text in {"--", "-"} or not arg.text.startswith("-"):
                break
            if arg.text in value_options:
                next(options, None)
                continue
            if python and arg.text.startswith(("-W", "-X")):
                continue
            if ((not arg.text.startswith("--") and any(flag in arg.text[1:] for flag in flags)) or
                    arg.text.split("=")[0] in {"--command", "--init-command", "--eval", "--print"}):
                raise ValueError("opaque inline interpreter evaluation")
            if arg.dynamic:
                break
        return [], False  # Script paths (including templates) and arguments are reads.
    if name not in _MUTATORS:
        if name not in {"echo", "printf", "cat", "ls", "pwd", "cd", "pushd", "popd"} and any(
            os.path.basename(arg.text) in _MUTATORS for arg in args
        ):
            raise ValueError("known mutator behind an unrecognized wrapper or subcommand")
        return [], False
    if name != "sed" and not dynamic_operands and any(arg.dynamic for arg in args):
        raise _UnresolvedWrite(f"unresolved {name} write operands or options")

    operands: list[_ShellToken] = []
    target_directory = None
    in_place = False
    explicit_sed_script = False
    implicit_chmod_mode = False
    recursive = False
    options = True
    i = 0
    while i < len(args):
        arg = args[i]
        text = arg.text
        i += 1
        if options and text == "--":
            options = False
            continue
        if not options or not text.startswith("-") or text == "-":
            operands.append(arg)
            continue
        if name == "cp" and (text in {"--recursive", "--archive"} or
                             (not text.startswith(("-t", "-S")) and re.fullmatch(r"-[A-Za-z]+", text) and
                              any(flag in text[1:] for flag in "rRa"))):
            recursive = True
        if name == "sed" and (text.startswith("-i") or text.split("=")[0] == "--in-place"):
            in_place = True
            if text == "-i" and i < len(args) and args[i].text == "":
                i += 1  # BSD's explicit empty backup suffix.
            continue
        if name == "chmod":
            if text.split("=")[0] == "--reference" or re.fullmatch(r"-[rwxXstugo,+=-]+", text):
                implicit_chmod_mode = True
            elif not re.fullmatch(r"-[RcfvHLPh]+|--(?:recursive|changes|silent|quiet|verbose|preserve-root|no-preserve-root|help|version)", text):
                raise ValueError("unsupported chmod flag or combined mode")
        if name in {"cp", "mv"} and (text.startswith("-t") or text.split("=")[0] == "--target-directory"):
            value = text[2:] if text.startswith("-t") else text.partition("=")[2]
            if not value:
                if i == len(args):
                    raise ValueError("missing target directory")
                value = args[i].text
                i += 1
            target_directory = _ShellToken(value)
            continue
        takes_value = {
            "cp": {"-S", "--suffix"}, "mv": {"-S", "--suffix"},
            "truncate": {"-s", "--size", "-r", "--reference"},
            "chmod": {"--reference"}, "sed": {"-e", "--expression", "-f", "--file"},
        }.get(name, set())
        # Abbreviations of these options change which operands are targets.
        if ((name in {"cp", "mv"} and text.startswith("--t")) or
                (name == "chmod" and text.startswith("--r") and
                 "--reference".startswith(text.split("=")[0]) and text.split("=")[0] != "--reference")):
            raise ValueError("abbreviated target-changing option")
        if text in takes_value:
            explicit_sed_script |= name == "sed"
            i += 1
        elif name == "sed" and text.startswith(("-e", "-f", "--expression=", "--file=")):
            explicit_sed_script = True
        elif name == "sed" and not re.fullmatch(r"-[nErsu]+|--(?:quiet|silent|posix)", text):
            # Combined sed flags can hide -i; don't guess their option grammar.
            raise ValueError("unsupported sed option")
        elif name in {"cp", "mv"} and re.search(r"[tS]", text[1:]) and not text.startswith("--"):
            raise ValueError("unsupported combined copy/move option")
    if name == "sed":
        if in_place and not dynamic_operands and any(arg.dynamic for arg in args):
            raise _UnresolvedWrite("unresolved sed write operands or options")
        targets = operands if explicit_sed_script else operands[1:]
        return (targets if in_place else []), False
    if name == "chmod":
        return (operands if implicit_chmod_mode else operands[1:]), True
    if name == "cp":
        if not operands:
            return [], False
        destination = target_directory or operands[-1]
        sources = operands if target_directory else operands[:-1]
        # Include implicit destination filenames, including symlinks in a dir.
        targets = [destination]
        if target_directory or ((cwd is not None or Path(destination.text).is_absolute()) and
                                ((cwd or Path("/")) / destination.text).is_dir()):
            targets.extend(
                _ShellToken(str(Path(destination.text) / Path(source.text).name))
                for source in sources
            )
        return targets, recursive
    return operands + ([target_directory] if target_directory else []), name in {"rm", "mv"}


def _terminal_managed_path(token: _ShellToken, cwd: Path | None, destructive: bool = False) -> str | None:
    if token.dynamic:
        raise _UnresolvedWrite("unresolved write target")
    if cwd is None and not Path(token.text).is_absolute():
        raise _UnresolvedWrite("relative write target without a known terminal working directory")
    try:
        # Tilde expansion already happened in the lexer, respecting quotes.
        path = ((cwd or Path("/")) / token.text).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise _UnresolvedWrite("unresolvable write target") from exc
    if _is_managed(str(path)):
        return str(path)
    for root in _managed_roots():
        if destructive and root.is_relative_to(path):
            return str(path)
        if path.is_relative_to(root):
            parts = path.relative_to(root).parts
            if parts and parts[-1] == "skills" and "skills" not in parts[:-1]:
                return str(path)
            if destructive and (not parts or
                                (len(parts) <= 2 and parts[0] in ("profiles", "agents"))):
                return str(path)
    return None


def _has_managed_reference(command: str, cwd: Path | None) -> bool:
    """Best-effort fallback for opaque syntax, never a shell expansion engine."""
    if re.search(r"\$(?:HERMES_SKILL_DIR\b|\{HERMES_SKILL_DIR\b)", command):
        return True
    home = os.path.expanduser("~")
    text = command.replace("${HOME}", home).replace("$HOME/", home + "/")
    candidates = re.findall(r"[^\s'\"`;|&<>()=]*[/~][^\s'\"`;|&<>()]*", text)
    candidates += re.findall(r"[~/][^\s'\"`;|&<>()]*", text)  # Also -t/path and inline code.
    for quote in ("'", '"'):
        candidates.extend(value for value in re.findall(quote + "([^" + quote + "]*)" + quote, text)
                          if value.startswith(("/", "~")))
    for value in candidates:
        try:
            value = os.path.expanduser(value)
            path = ((cwd or Path("/")) / value).resolve()
            # Include managed containers, but not arbitrary ancestors such as /tmp.
            destructive = any(path.is_relative_to(root) for root in _managed_roots())
            if _terminal_managed_path(_ShellToken(value), cwd, destructive=destructive):
                return True
        except (OSError, RuntimeError, ValueError):
            continue
    return False


def _guard_terminal_target(token: _ShellToken, cwd: Path | None, destructive: bool = False) -> dict[str, str] | None:
    managed = _terminal_managed_path(token, cwd, destructive)
    if managed:
        return _block(managed)
    # The call above refused a target that cannot be resolved.
    path = (cwd or Path("/")) / token.text
    return _block_home_skill(str(path)) if _names_home_skill(path) else None


def _redirect_writes(operator: str, target: _ShellToken) -> bool:
    op = operator.lstrip("0123456789")
    if op in {">&", "<&"} and (target.text.isdecimal() or target.text == "-"):
        return False  # File descriptor duplication/closure, not a path.
    return op != "<"


def _heredoc_delimiter(match: re.Match) -> str | None:
    """The delimiter of a ``_HERE`` match that is a here-document, else None."""
    return next((match[name] for name in ("single", "double", "bare") if match[name] is not None), None)


def _split_heredocs(command: str) -> tuple[str, list[str]]:
    """``command`` less its here-document operators and their bodies, and the bodies the shell expands.

    A body is data, but the shell runs the substitutions in it unless its delimiter is quoted. A here-string becomes
    an input redirect. The lines after a delimiter that never closes are kept.
    """
    kept: list[str] = []
    expanded: list[str] = []
    body: list[str] = []
    pending: list[tuple[bool, str, bool]] = []  # (leading tabs allowed, delimiter, expanded), as the bodies come
    carry = ""

    def strip_operator(match: re.Match) -> str:
        if match["string"]:
            return "<"
        delimiter = _heredoc_delimiter(match)
        if delimiter is None:
            return match[0]
        pending.append((bool(match["dash"]), delimiter, match["bare"] is not None and "\\" not in match[0]))
        return " "

    for line in command.split("\n"):
        if pending:
            tabbed, delimiter, expands = pending[0]
            if (line.lstrip("\t") if tabbed else line) == delimiter:
                pending.pop(0)
                if expands:
                    expanded.append("\n".join(body))
                body.clear()
            else:
                body.append(line)
            continue
        line = carry + line
        carry = ""
        continued = (len(line) - len(line.rstrip("\\"))) % 2
        if continued and any(_heredoc_delimiter(match) for match in _HERE.finditer(line)):
            carry = line[:-1]  # The bodies start after the whole logical line.
            continue
        kept.append(_HERE.sub(strip_operator, line))
    kept.append(carry)
    # Never closed: these are read as commands, without their own operators.
    kept.extend(_HERE.sub(strip_operator, line) for line in body)
    return "\n".join(kept), expanded


class _Frame:
    """The command, or a substitution in it that is still being read."""

    def __init__(self, closer: str, quote: str = "") -> None:
        self.closer = closer  # "`" or ")"; "" for the command itself
        self.chars: list[str] = []
        self.quote = quote  # the quote that is open
        self.depth = 0  # open parentheses, whose ")" does not close the substitution


def _shell_texts(command: str, here_body: bool = False) -> list[str]:
    """``command`` and each command or process substitution in it, every one a text of its own; of a ``here_body``
    the command substitutions alone.

    The lexer refuses substitutions, so ``_SUBSTITUTED`` takes each one's place in the text around it.
    """
    texts: list[str] = []
    frames = [_Frame("", _HERE_BODY if here_body else "")]

    def close() -> None:
        texts.append("".join(frames.pop().chars))
        frames[-1].chars.append(_SUBSTITUTED)

    i = 0
    while i < len(command):
        frame = frames[-1]
        char = command[i]
        step = 1
        if char == "\\" and frame.quote != "'":
            step = 2
        elif frame.quote == "'":
            if char == "'":
                frame.quote = ""
        elif char == "`":
            if frame.closer == "`":
                close()
            else:
                frames.append(_Frame("`"))
            i += 1
            continue
        elif command.startswith("$(", i) or (not frame.quote and command.startswith(("<(", ">("), i)):
            frames.append(_Frame(")"))
            i += 2
            continue
        elif char == '"' and frame.quote != _HERE_BODY:
            frame.quote = "" if frame.quote else char
        elif not frame.quote:
            if char == "'":
                frame.quote = char
            elif char == "#" and (i == 0 or command[i - 1] in " \t\n;|&()"):
                # A comment is taken whole, so that nothing in it opens a quote or a substitution.
                end = command.find("\n", i)
                step = (len(command) if end < 0 else end) - i
            elif char == "(":
                frame.depth += 1
            elif char == ")":
                if not frame.depth and frame.closer == ")":
                    close()
                    i += 1
                    continue
                frame.depth = max(frame.depth - 1, 0)
        frame.chars.append(command[i:i + step])
        i += step
    while len(frames) > 1:
        close()
    if not here_body:
        texts.append("".join(frames[0].chars))
    return texts


def _simple_command_targets(words: list[_ShellToken], workdir: Path | None) -> list[_ShellToken]:
    """The write operands of one simple command of an opaque text, none when it cannot be read."""
    while words and words[0].text in _LEADING_KEYWORDS:
        words = words[1:]
    if not words or words[0].text in _HEADER_KEYWORDS:
        return []
    try:
        # Unexpanded operands are kept: the path they belong to may still show a home's skills.
        return _command_write_targets(_unwrap_command(words), workdir, dynamic_operands=True)[0]
    except (OSError, ValueError):
        return []


def _opaque_write_targets(text: str, workdir: Path | None) -> list[_ShellToken]:
    """Redirect targets and mutator operands of every simple command the lexer finds in ``text``."""
    found: list[_ShellToken] = []
    words: list[_ShellToken] = []
    redirect = None  # the redirection operator still waiting for its target
    for token in [*_shell_tokens(text, grouping=True), _ShellToken(";", operator=True)]:
        if token.operator:
            if token.text in _SEPARATORS or token.text in _GROUPING:
                found.extend(_simple_command_targets(words, workdir))
                words, redirect = [], None
            else:
                redirect = token.text
        elif redirect is None:
            words.append(token)
        else:
            if _redirect_writes(redirect, token):
                found.append(token)
            redirect = None
    return found


def _expand_leading_home(match: re.Match) -> str:
    """A ``_LEADING_HOME`` match as the running profile has it, or as written when that is unknown."""
    # HERMES_HOME comes from the runtime: a context can override the process environment.
    if match[2] == "HOME":
        return os.path.expanduser("~")
    try:
        from hermes_constants import get_hermes_home
    except ImportError:
        return match[0]
    return str(get_hermes_home())


def _guard_opaque_home_writes(command: str, workdir: Path | None) -> dict[str, str] | None:
    """Refuse a write into a home's skills that can be read out of an opaque command.

    Whatever cannot be read or placed is passed over, not refused: general approval is terminal policy's.
    """
    kept, bodies = _split_heredocs(command)
    for text in [*_shell_texts(kept), *(text for body in bodies for text in _shell_texts(body, here_body=True))]:
        try:
            targets = _opaque_write_targets(text, workdir)
        except ValueError:
            continue  # The lexer cannot read this text; the others are still judged.
        for token in targets:
            try:
                target = _LEADING_HOME.sub(_expand_leading_home, token.text)
                # Any other leading variable leaves the path's front unknown.
                if target.startswith("$") or (workdir is None and not Path(target).is_absolute()):
                    continue
                path = (workdir or Path("/")) / target
                if _names_home_skill(path):
                    return _block_home_skill(str(path))
            except (OSError, RuntimeError, ValueError):
                continue
    return None


def _terminal_is_sandboxed() -> bool:
    """Whether this turn's terminal is the sandbox that reaches no skill; False where that cannot be told."""
    try:
        from terminal_backends.terminal_scope import terminal_env
        return terminal_env("TERMINAL_ENV", "").strip().lower() in SANDBOXED_TERMINALS
    except Exception:  # noqa: BLE001 - an unknown terminal is read as an open one.
        return False


def _guard_terminal(command: str, args: Mapping) -> dict[str, str] | None:
    # A persistent terminal need not share the plugin process's working directory.
    # ``cwd`` is forgotten after a ``cd``; ``workdir`` stays as the call gave it, for the opaque fallback.
    cwd = workdir = None
    try:
        cwd_text = args.get("workdir") or args.get("cwd")
        if isinstance(cwd_text, str) and not any(char in cwd_text for char in "$`"):
            explicit_cwd = Path(cwd_text).expanduser()
            if explicit_cwd.is_absolute():
                cwd = workdir = explicit_cwd.resolve()
        words: list[_ShellToken] = []
        tokens = iter([*_shell_tokens(command), _ShellToken(";", operator=True)])
        for token in tokens:
            if not token.operator:
                words.append(token)
                continue
            if token.text in _SEPARATORS:
                words = _unwrap_command(words)
                if words and words[0].text in {"cd", "pushd", "popd"}:
                    # Conditional success, pipelines and CDPATH make a single new
                    # cwd unsafe to assume. Only subsequent relative writes care.
                    cwd = None
                targets, destructive = _command_write_targets(words, cwd)
                for target in targets:
                    blocked = _guard_terminal_target(target, cwd, destructive)
                    if blocked:
                        return blocked
                words = []
                continue
            target = next(tokens, None)
            if target is None or target.operator:
                raise ValueError("missing literal redirection target")
            if _redirect_writes(token.text, target):
                blocked = _guard_terminal_target(target, cwd)
                if blocked:
                    return blocked
        return None
    except (OSError, RuntimeError, ValueError) as exc:
        if not isinstance(exc, _UnresolvedWrite) and not _has_managed_reference(command, cwd):
            # General command approval belongs to terminal policy.
            return _guard_opaque_home_writes(command, workdir)
        return {
            "action": "block",
            "message": f"Conservatively blocked terminal command: {exc}. "
                       "Use literal commands and write targets with an explicit workdir; "
                       "maintainer-owned skills are read-only.",
        }


def _managed_roots() -> list[Path]:
    """The ``hermes/`` trees of this repo and of the private overlay."""
    roots = [MANAGED_ROOT.resolve()]
    try:
        private = PRIVATE_ROOT.resolve()
    except (OSError, RuntimeError, ValueError):
        return roots
    if private not in roots:
        roots.append(private)
    return roots


def _is_managed(path_text: str) -> bool:
    """True when the path resolves into a maintainer skill root (not learned/)."""
    try:
        resolved = Path(os.path.expanduser(path_text)).resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    return _is_managed_path(resolved)


def _is_managed_path(resolved: Path) -> bool:
    """``_is_managed`` for a path already resolved, which is looked up no further."""
    for root in _managed_roots():
        try:
            parts = resolved.relative_to(root).parts
        except ValueError:
            continue
        if "skills" not in parts:
            return False
        after = parts[parts.index("skills") + 1:]
        return bool(after) and after[0] != LEARNED_CATEGORY
    return False


def _block(path_text: str) -> dict[str, str]:
    return {
        "action": "block",
        "message": (
            f"{path_text} is maintainer-owned. A procedure that no "
            "longer matches the runtime is REPORTED in your reply, never patched; "
            "runtime-authored skills belong under learned/."
        ),
    }


def _block_home_skill(path_text: str) -> dict[str, str]:
    return {
        "action": "block",
        "message": (
            f"{path_text} is a skill of a Hermes home, and only skill_manage writes "
            "those: what it writes waits for the person's answer. Use skill_manage, "
            "or describe the change in your reply."
        ),
    }


def _hermes_root() -> Path:
    """The root Hermes home of this machine, the one ``profiles/`` lies in."""
    try:
        from hermes_constants import get_default_hermes_root
    except ImportError:
        return (Path.home() / ".hermes").resolve()
    return Path(get_default_hermes_root()).resolve()


def _is_home_skill(path: Path) -> bool:
    """True when the resolved path is a Hermes home's skills directory or lies below one.

    Compared casefolded: macOS's file system does not tell the cases apart.
    """
    root = [part.casefold() for part in _hermes_root().parts]
    parts = [part.casefold() for part in path.parts]
    if parts[:len(root)] != root:
        return False
    below = parts[len(root):]
    if below[:1] == ["profiles"]:
        below = below[2:]
    return below[:1] == ["skills"]


def _names_home_skill(path: Path) -> bool:
    """``_is_home_skill`` for the unresolved path of a shell command, which may act on a link or on what it leads to."""
    return _is_home_skill(path.resolve()) or _is_home_skill(path.parent.resolve() / path.name)


def _guard_file_writes(tool_name: str, args: Mapping, task_id: str | None) -> dict[str, str] | None:
    """Judge every path a ``write_file`` / ``patch`` call names, as the tool resolves it."""
    try:
        targets = [target for target in file_targets.targets(tool_name, args, task_id) if target.path is not None]
        # Two passes: a call that breaks both rules is told the maintainer's.
        for target in targets:
            if _is_managed_path(target.path):
                return _block(target.text)
        for target in targets:
            if _is_home_skill(target.path):
                return _block_home_skill(target.text)
    except Exception as exc:  # noqa: BLE001 - an unknown target must not be written.
        return {
            "action": "block",
            "message": f"Could not resolve where this {tool_name} writes ({exc}), so the call is refused.",
        }
    return None


def _resolve_skill_dir(name: str) -> Path | None:
    """The directory ``skill_manage`` would edit for ``name``: the tool's own lookup."""
    from tools.skill_manager_tool import _find_skill

    found = _find_skill(name)
    return Path(found["path"]) if found else None


def _skill_create_dir() -> Path | None:
    """The active profile's ``skills.create_dir`` (``learned/``), or None when unset."""
    from agent.skill_utils import get_skill_create_dir

    return get_skill_create_dir()


def _skill_manage_edit_targets(args: Mapping) -> list[str]:
    """Skill names a call edits: every action but ``create``, flat or batched."""
    operations = args.get("operations")
    if operations is None:
        ops: list[Any] = [args]
    elif isinstance(operations, list):
        ops = operations  # The tool lets a batch override the flat fields.
    else:
        return []  # The tool refuses a malformed batch itself.
    names: list[str] = []
    for op in ops:
        if not isinstance(op, Mapping) or op.get("action") == "create":
            continue
        name = op.get("name") or args.get("name")
        if isinstance(name, str) and name and name not in names:
            names.append(name)
    return names


def _guard_skill_manage_edits(args: Mapping) -> dict[str, str] | None:
    """Allow ``skill_manage`` edits only to skills under ``skills.create_dir``."""
    names = _skill_manage_edit_targets(args)
    if not names:
        return None
    try:
        create_dir = _skill_create_dir()
        writable = create_dir.resolve() if create_dir is not None else None
        for name in names:
            skill_dir = _resolve_skill_dir(name)
            if skill_dir is None:
                continue  # The tool reports a skill it cannot find.
            resolved = skill_dir.resolve()
            if writable is None or not resolved.is_relative_to(writable):
                return _block(f"Skill '{name}' ({resolved})")
    except Exception as exc:  # noqa: BLE001 - an unknown target must not be written.
        return {
            "action": "block",
            "message": f"Could not resolve which skill skill_manage would edit ({exc}); "
                       "maintainer-owned skills are read-only, so the edit is refused.",
        }
    return None


def _guard_managed_skill_writes(**kwargs: Any) -> dict[str, str] | None:
    tool_name = kwargs.get("tool_name")
    args = kwargs.get("args")
    if not isinstance(args, Mapping):
        return None

    if tool_name in file_targets.WRITE_TOOLS:
        return _guard_file_writes(tool_name, args, kwargs.get("task_id"))

    if tool_name == "skill_manage":
        if args.get("action") == "create" and args.get("operations") is None:
            return None
        for key in ("name", "path", "file_path"):
            value = args.get(key)
            if isinstance(value, str) and "/" in value and _is_managed(value):
                return _block(value)
        return _guard_skill_manage_edits(args)

    if tool_name == "terminal":
        command = args.get("command")
        if isinstance(command, str) and not _terminal_is_sandboxed():
            return _guard_terminal(command, args)
    return None


def _is_learned_category(value: Any) -> bool:
    return isinstance(value, str) and value.strip().strip("/").lower() == LEARNED_CATEGORY


def _name_operation(op: Any, name: Any) -> Any:
    """``op`` with the batch's own ``name`` where it has none: a write that waits keeps the operations alone, and
    could not be accepted without it."""
    if not isinstance(op, Mapping) or op.get("name") or not name:
        return op
    return {**op, "name": name}


def _drop_learned_category(op: Any) -> Any:
    """``op`` without a redundant ``category: learned`` on a create, else ``op`` itself."""
    if not isinstance(op, Mapping) or op.get("action") != "create":
        return op
    if not _is_learned_category(op.get("category")):
        return op
    return {key: value for key, value in op.items() if key != "category"}


def _normalize_skill_manage(**kwargs: Any) -> dict[str, Any] | None:
    """Keep ``create_dir`` from nesting ``learned/learned/<name>``, and every operation of a batch named."""
    if kwargs.get("tool_name") != "skill_manage":
        return None
    args = kwargs.get("args")
    if not isinstance(args, Mapping):
        return None
    new_args = _drop_learned_category(args)
    operations = args.get("operations")
    if isinstance(operations, list):
        new_ops = [_name_operation(_drop_learned_category(op), args.get("name")) for op in operations]
        if any(new is not old for new, old in zip(new_ops, operations)):
            new_args = {**new_args, "operations": new_ops}
    if new_args is args:
        return None
    return {"args": dict(new_args), "source": "skill-topology",
            "reason": "an operation names its skill, and category 'learned' is already skills.create_dir"}


def register(ctx: Any) -> None:
    """Register the write guard and the normalizer of ``skill_manage`` calls (placement is skills.create_dir)."""
    ctx.register_middleware("tool_request", _normalize_skill_manage)
    ctx.register_hook("pre_tool_call", _guard_managed_skill_writes)
