"""keystow-interactive: a terminal call that may launch keystow with no arguments is refused.

Both ``keystow`` and ``keystow --`` can open a writable interface that accepts later input over a pty.
Read only the terminal command, leaving explicit verbs and help to the other guards. If the reader
cannot follow the command, fall back to the bounded name. Script contents are out of scope.

A shell held by macOS's sandbox reaches no keychain, so nothing there is read. Everywhere else the words are all
there is to go by.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import re
import sys

PLUGINS = Path(__file__).resolve().parents[2]
TERMINAL = "terminal"
NAMES = ("keystow",)
# The name as a word: not the end of a longer name or file (`keystow-env.sh`, `keystow.toml`), nor the
# folder of a path (`~/.config/keystow/`); a path to the program (`/opt/homebrew/bin/keystow`) is the name.
_NAME = re.compile(r"(?<![\w.@-])keystow(?![\w.@/-])", re.IGNORECASE)
MESSAGE = (
    "keystow with no arguments (or only `--`) may open its writable interface, so it was not run. Use "
    "`keystow help` for usage; commands with arguments are judged by the other guards."
)
UNREAD_WARNING = "keystow-interactive could not read a terminal call; it was judged by name."

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


shell_commands = _load("hermes_shell_commands", PLUGINS / "_shared" / "shell_commands.py")
sandboxed_terminal = _load("hermes_sandboxed_terminal", PLUGINS / "_shared" / "sandboxed_terminal.py")


def launches_bare(command: str) -> bool:
    """Whether the shell line may launch keystow with no definite argument."""
    return shell_commands.runs(command, NAMES, _NAME, bare_only=True)


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for a terminal command that may launch keystow with no arguments. Every other
    call goes on."""
    if tool_name != TERMINAL or not isinstance(args, dict):
        return None
    command = args.get("command")
    if not isinstance(command, str):
        return None
    if sandboxed_terminal.in_use():
        return None
    try:
        bare = launches_bare(command)
    except Exception:  # noqa: BLE001 - never raise; judge by name, and keep the call and the error out of the log
        logger.warning(UNREAD_WARNING)
        bare = bool(_NAME.search(command))
    return {"action": "block", "message": MESSAGE} if bare else None


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
