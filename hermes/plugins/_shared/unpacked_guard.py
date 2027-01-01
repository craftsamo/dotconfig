"""unpacked_guard: keeps a terminal call from running what somebody sent.

A file somebody sent lies in a ``<name>.unpacked`` folder that the chat packages write, and nothing in it
is run. A pattern match on a terminal call's text, not a sandbox: it stops the plain ways of running a
file inside such a folder; the file mode (no execute bit), the quarantine flag and the agent's own rules
are the other layers.

Shared by the guards of the four chat packages (each loads this file by path; it is not a plugin and has
no manifest).
"""

from __future__ import annotations

import os
import re
import shlex

UNPACKED = ".unpacked"

RUN_MESSAGE = ("Files someone sent are read, never run: nothing inside a `.unpacked` folder may be executed, "
               "built, opened as an application or made executable, and its quarantine flag stays. Analyse "
               "its data with your own scripts, kept outside the folder, and read it with safe parsers "
               "(json, csv, yaml.safe_load; never pickle).")
_UNDER = re.compile(r"(?:^|/)[^/\x00]*\.unpacked(?:/|$)")
_INTERPRETER = re.compile(r"^(?:python[\d.]*|pypy[\d.]*|bash|sh|zsh|ksh|dash|fish|csh|tcsh|node|nodejs|deno|bun|"
                          r"ruby|perl|php|lua|osascript|swift|swiftc|java|pwsh|powershell|rscript|julia|tclsh|"
                          r"source|\.|exec|eval)$", re.IGNORECASE)
_SHELL = re.compile(r"^(?:bash|sh|zsh|ksh|dash|fish|csh|tcsh)$", re.IGNORECASE)
_BUILD = re.compile(r"^(?:make|gmake|cmake|ninja|npm|npx|pnpm|yarn|pip[\d.]*|pipx|uv|uvx|poetry|cargo|go|gradle|"
                    r"mvn|bundle|gem|rake|just|docker|docker-compose|podman|brew|xcodebuild)$", re.IGNORECASE)
_WRAPPER = {"sudo", "env", "command", "builtin", "nohup", "time", "nice", "caffeinate", "xargs", "timeout", "stdbuf"}
_INLINE_FLAGS = {"-c", "-e", "-E", "-p", "-r", "--eval", "--command", "--exec"}
_INLINE_EXEC = re.compile(r"exec|eval|runpy|compile|subprocess|os\.system|os\.popen|spawn|pickle|marshal|"
                          r"importlib|__import__|load_source|yaml\.load\(|ctypes|dlopen|require\(|source ",
                          re.IGNORECASE)


def _under(text: str) -> bool:
    return bool(_UNDER.search(str(text) + "/"))


def _simple_commands(command: str):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    out, current = [], []
    for token in tokens:
        if token and all(c in ";&|()" for c in token):
            if current:
                out.append(current)
                current = []
        else:
            current.append(token)
    if current:
        out.append(current)
    return out


def _unwrap(words: list[str]) -> list[str]:
    while words:
        head = os.path.basename(words[0]).lower()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        elif head in _WRAPPER:
            words = words[1:]
            while words and (words[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])
                             or re.match(r"^\d+[smhd]?$", words[0])):
                words = words[1:]
        else:
            break
    return words


def _relative(word: str) -> bool:
    return not word.startswith(("/", "~", "-", "$"))


def _runs(command: str, inside: bool) -> bool:
    commands = _simple_commands(command)
    if commands is None:
        return UNPACKED in command and bool(
            re.search(r"\b(?:bash|sh|zsh|python[\d.]*|node|ruby|perl|open|chmod|make)\b", command))
    for words in commands:
        piped = bool(words) and os.path.basename(words[0]).lower() == "xargs"
        words = _unwrap(words)
        if not words:
            continue
        cmd, rest = words[0], words[1:]
        base = os.path.basename(cmd).lower()
        if piped and UNPACKED in command and (_INTERPRETER.match(base) or "/" in cmd or _BUILD.match(base)
                                              or base in ("open", "chmod")):
            return True   # what an earlier command listed is handed to something that runs it
        touches = any(_under(w) for w in words) or (inside and any(_relative(w) for w in rest if not w.startswith("-")))
        if base == "cd":
            target = rest[0] if rest else "~"
            inside = _under(target) or (inside and target not in ("..", "~", "-", "/"))
            continue
        if "/" in cmd and (_under(cmd) or (inside and _relative(cmd))):
            return True
        if any(w in ("-exec", "-execdir", "-ok", "-okdir") for w in rest) or base == "xargs":
            if touches:
                return True
        if _INTERPRETER.match(base):
            for i, w in enumerate(rest):
                if w in _INLINE_FLAGS and i + 1 < len(rest):
                    code = rest[i + 1]
                    if _SHELL.match(base) and _runs(code, inside):
                        return True
                    if not _SHELL.match(base) and UNPACKED in code and _INLINE_EXEC.search(code):
                        return True
            script = None
            skip = False
            for i, w in enumerate(rest):
                if skip:
                    skip = False
                    continue
                if w in ("-jar", "-f", "-File", "-file", "-script"):
                    script = rest[i + 1] if i + 1 < len(rest) else None
                    break
                if w == "-m":   # a library module runs; what follows is its data
                    break
                if w in ("-W", "-X", "-cp", "-classpath") or w in _INLINE_FLAGS:
                    skip = True
                    continue
                if not w.startswith("-"):
                    script = w
                    break
            if base in ("source", ".", "exec", "eval"):
                if touches:
                    return True
            elif script is not None and (_under(script) or (inside and _relative(script))):
                return True
        elif base == "open":
            if "-R" not in rest and touches:
                return True
        elif base == "chmod":
            if touches:
                return True
        elif base == "xattr":
            if touches and any(re.match(r"^-[A-Za-z]*[dcw][A-Za-z]*$", w) for w in rest):
                return True
        elif _BUILD.match(base):
            if inside or touches:
                return True
    return False


def unpacked_guard(tool: str, args) -> str | None:
    """A block message when a terminal call would run, build, open as an application or make
    executable a file inside a ``*.unpacked`` folder (what the chat packages write), else None. Reading it
    (cat, head, grep, jq, file, ls) and analysing it with the caller's own scripts are not touched."""
    if tool != "terminal" or not isinstance(args, dict):
        return None
    command = args.get("command") if isinstance(args.get("command"), str) else ""
    workdir = args.get("workdir") if isinstance(args.get("workdir"), str) else ""
    if UNPACKED not in command and UNPACKED not in workdir:
        return None
    return RUN_MESSAGE if _runs(command, _under(workdir)) else None
