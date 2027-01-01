#!/usr/bin/python3 -I
"""The shell that another program runs its commands in a copy with, under the limits of the agent's own.

Such a program starts the link ``bash`` in the plugin's folder in the agent's home in the place of bash,
``<link> -c <command>``, in the folder the command works in, as the leader of a process group of its own. The link says
where the plugin's word lies (``ground.py``), which is all this goes by: it needs neither the gateway nor the runtime.
It works in a copy whose settings are closed and nowhere else, and whatever keeps a command from its limits ends it with
status 126: no command runs outside the sandbox.
"""

from __future__ import annotations

from collections.abc import Sequence
import contextlib
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import signal
import subprocess
import sys


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


HERE = Path(__file__).resolve().parent
ground = _load("hermes_repo_shell_ground", HERE / "ground.py")
gates = _load("hermes_repo_shell_gate", HERE / "gate.py")

REFUSED = 126
OWN_ERRORS = "repo-shell: "  # how the plugin's own errors begin, which say what to do and quote nobody
RELAYED = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)  # that stop a command
_COMMAND_FLAG = re.compile(r"-[A-Za-z]*c[A-Za-z]*")


class Refused(Exception):
    """Why a command does not run, with what to do about it."""


def command_of(arguments: Sequence[str]) -> str | None:
    """The command bash is given: the word after ``-c``, alone or in a cluster such as ``-lc``."""
    return next((word for flag, word in zip(arguments, arguments[1:]) if _COMMAND_FLAG.fullmatch(flag)), None)


def run(argv: Sequence[str]) -> int:
    """Run the command that ``argv`` gives bash, where ``argv[0]`` is the link. Without the network this process becomes
    it; with it this process stays for the proxy, and the status is the command's."""
    if sys.platform != "darwin" or not Path(ground.SANDBOX_EXEC).is_file():
        raise Refused("macOS's sandbox is not on this machine, and no command runs outside one.")
    try:
        cwd = Path(os.getcwd()).resolve()
    except FileNotFoundError:
        raise Refused("the working directory is gone: run the command in a copy that is there.") from None
    own = Path(argv[0]).absolute().parent
    os.chdir("/")  # a program started for the command's sake must not find the repository of a copy
    if not (own / ground.WORD).is_file():
        raise Refused(f"there is no {ground.WORD} beside this program: start the link `{ground.LINK}` in the plugin's "
                      "folder in the agent's home, which repository_open and a chat of the agent make.")
    grounded = ground.from_word(own)
    copy = grounded.places.copy_at(cwd)
    if not copy:
        raise Refused("the working directory is in no copy of a repository: run the command in one that "
                      "repository_open made.")
    if not gates.Gate(grounded.places.gate(copy.repository), copy.repository.address).notes_closed(copy.folder):
        raise Refused(f"this copy was {gates.FROM_BEFORE}.")
    grounded.scratch.mkdir(parents=True, exist_ok=True)  # the runtime clears what lay still for a day
    mark = f"{ground.OWN_NAME}.{hashlib.sha256(os.fsencode(copy.folder)).hexdigest()[:12]}"  # of this copy's commands
    if not os.path.lexists(grounded.places.home / ".gitconfig"):
        grounded.make_home(mark)
    folder = None
    if (command := command_of(argv[1:])) is not None:
        ground.sandbox_shell.end_named(command, mark)
        folder = ground.online_folder(command, str(cwd), grounded.places.home, grounded.scratch)
    online = grounded.online(folder) if folder else None
    if folder and not online:
        print(ground.NOT_ONLINE, file=sys.stderr)
        return 2
    started = [*grounded.front(mark, online), "SHELL_PASSED_OVER=.git", "/bin/bash", *argv[1:]]
    os.chdir(cwd)
    if not online:
        for number in (signal.SIGPIPE, signal.SIGXFSZ):  # Python ignores them, which the command would take over
            signal.signal(number, signal.SIG_DFL)
        os.execv(started[0], started)
    return _stay(started)


def _stay(started: Sequence[str]) -> int:
    """Run the command in this process's group and end as it does. A signal to the group reaches it, and is its to
    answer."""
    with subprocess.Popen(started, close_fds=False) as command:
        # Only now: a signal that comes earlier ends this process with nothing started, and one ignored would be lost.
        # A handler that does nothing, as SIG_IGN would be handed on to a program started after it.
        for number in RELAYED:
            signal.signal(number, lambda *_: None)
        status = command.wait()
    if status >= 0:
        return status
    with contextlib.suppress(OSError):  # SIGKILL has no handler to set
        signal.signal(-status, signal.SIG_DFL)
    os.kill(os.getpid(), -status)
    return 128 - status  # for one that ends no process


def main(argv: Sequence[str]) -> int:
    if signal.getsignal(signal.SIGINT) is signal.default_int_handler:
        signal.signal(signal.SIGINT, signal.SIG_DFL)  # it ends this process as it would a shell, without a traceback
    try:
        return run(argv)
    except Refused as refused:
        reason = str(refused)
    except ground.workspace_layout.LayoutError:  # its words quote a path the caller may have named
        reason = "the layout of the workspace cannot be read: run ws-layout to see why, and mend it."
    except Exception as exc:  # noqa: BLE001 - whatever fails, nothing runs
        said = str(exc)
        reason = (said[len(OWN_ERRORS):] if said.startswith(OWN_ERRORS)
                  else f"the launcher failed ({type(exc).__name__}): tell the person.")
    print(f"{OWN_ERRORS}not run. {reason}", file=sys.stderr)
    return REFUSED


if __name__ == "__main__":
    sys.exit(main(sys.argv))
