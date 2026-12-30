"""The processes that a sandboxed shell started, told by the kernel.

A command may not signal what another command of its shell left running, since each launch is a sandbox of its own, and
the runtime ends a command in the background with one more command. So the plugin ends it from outside, and has to know
which processes are the shell's: any other of the person's would end as well. A profile lets its commands look up a
service that nobody offers, and the name of that service is the shell's mark. The kernel answers for a running process
whether its sandbox allows a lookup, and no process can change what its own allows.
"""

from __future__ import annotations

import contextlib
import ctypes
import os
import signal
import subprocess
import time
from typing import NamedTuple

LOOKUP = b"mach-lookup"
BY_NAME = 2  # SANDBOX_FILTER_GLOBAL_NAME
NOBODY = ".nobody"  # after a mark: a name that no profile allows
WAIT_SECONDS = 2.0  # for a process to end by itself, before it is killed
LOOK_SECONDS = 0.05
LIST_SECONDS = 10


class Process(NamedTuple):
    number: int
    group: int


def _kernel():
    library = ctypes.CDLL(None)
    library.sandbox_check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]  # and more, which vary
    return library.sandbox_check


def has_mark(process: int, mark: str) -> bool:
    """Whether ``process`` runs in a sandbox whose profile names ``mark`` among its services. One without a sandbox may
    look up anything, and so may one whose profile leaves that open: neither is the shell's."""
    check = _kernel()

    def allows(name: str) -> bool:
        return check(process, LOOKUP, BY_NAME, ctypes.c_char_p(name.encode())) == 0

    return check(process, None, 0) == 1 and allows(mark) and not allows(mark + NOBODY)


def marked(mark: str) -> list[Process]:
    """Every process of the shell with this mark."""
    shown = subprocess.run(["/bin/ps", "-axo", "pid=,pgid="], capture_output=True, text=True, timeout=LIST_SECONDS,
                           check=True).stdout
    listed = (Process(*map(int, line.split())) for line in shown.splitlines())
    return [process for process in listed if has_mark(process.number, mark)]


def end(mark: str, targets: tuple[int, ...] | None = None) -> None:
    """End the shell's processes: all, or those that ``targets`` names as ``kill`` does, a group by its negative."""
    def left() -> list[Process]:
        found = marked(mark)
        return found if targets is None else [p for p in found if p.number in targets or -p.group in targets]

    def tell(processes: list[Process], how: signal.Signals) -> None:
        for process in processes:
            with contextlib.suppress(ProcessLookupError):  # it ended meanwhile
                os.kill(process.number, how)

    tell(left(), signal.SIGTERM)
    begun = time.monotonic()
    while (remaining := left()) and time.monotonic() - begun < WAIT_SECONDS:
        time.sleep(LOOK_SECONDS)
    tell(remaining, signal.SIGKILL)
