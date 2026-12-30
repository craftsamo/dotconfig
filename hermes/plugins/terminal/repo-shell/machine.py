"""What repo-shell takes from the person's machine: their development tools, the name on their commits, the browsers
that tests drive, and which ports other programs listen on."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import subprocess
import threading
import time
from typing import NamedTuple

MISE = "/opt/homebrew/bin/mise"
# What mise installs, and where rustup keeps the toolchains its programs in ``~/.cargo/bin`` start. The rest of
# ``~/.cargo`` may hold a login.
TOOL_ROOTS = ("~/.local/share/mise/installs", "~/.cargo/bin", "~/.rustup")
BROWSERS = "Library/Caches/ms-playwright"  # below a home, where Playwright looks for them
COMMAND_LINE_TOOLS = Path("/Library/Developer/CommandLineTools")
PORTS_KEPT_SECONDS = 10
PORTS_SECONDS = 10  # before each command, so it waits no longer for them
ASK_SECONDS = 60  # as a shell is made, on a machine that may be very busy


def _said(*argv: str, seconds: int = 0) -> str:
    """What a program of this machine answers; nothing where it fails."""
    try:
        done = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                              timeout=seconds or ASK_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


def tool_folders() -> tuple[str, ...]:
    """The folders of the tools that mise installed for the person, by its settings for the whole machine. Raises where
    mise is there and gives none: a shell without them would pass for a machine that has no Node.js."""
    folders = tuple(_said(MISE, "bin-paths", "-C", "/").splitlines())
    if not folders and Path(MISE).exists():
        raise RuntimeError("repo-shell: mise did not say where the development tools are. Try again.")
    return folders


class AppleTools(NamedTuple):
    """Apple's compilers and git. The programs in ``/usr/bin`` only look for them, through a cache that lies in the
    system's own folder for passing files, which is closed: so the shell names the real ones."""

    developer: Path
    programs: tuple[Path, ...]
    sdk: Path

    @property
    def root(self) -> Path:
        """The folder that holds them all: the app, or the command line tools."""
        return next((folder for folder in self.developer.parents if folder.suffix == ".app"), self.developer)


def apple_tools() -> AppleTools:
    developer = Path(_said("/usr/bin/xcode-select", "-p").strip() or COMMAND_LINE_TOOLS)
    if developer == COMMAND_LINE_TOOLS:
        return AppleTools(developer, (developer / "usr/bin",), developer / "SDKs/MacOSX.sdk")
    return AppleTools(developer, (developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin", developer / "usr/bin"),
                      developer / "Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk")


def commit_identity() -> dict[str, str]:
    """The ``name`` and ``email`` that git puts on the person's commits."""
    found = {key: _said("/usr/bin/git", "config", "--global", f"user.{key}").strip() for key in ("name", "email")}
    return {key: value for key, value in found.items() if value}


def _listening(answer: str) -> dict[int, set[int]]:
    """The ports each process listens on, from what ``lsof -Fpn`` says."""
    ports: dict[int, set[int]] = {}
    process = 0
    for line in answer.splitlines():
        kind, value = line[:1], line[1:]
        if kind == "p":
            process = int(value)
        elif kind == "n" and (port := value.rpartition(":")[2]).isdigit():
            ports.setdefault(process, set()).add(int(port))
    return ports


def _read_foreign_ports(is_own: Callable[[int], bool]) -> frozenset[int] | None:
    ports = _listening(_said("/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn", seconds=PORTS_SECONDS))
    if not ports:
        return None  # the proxy itself may listen, and something always does: an empty answer is a failed one
    return frozenset(port for process, held in ports.items() if not is_own(process) for port in held)


_ports: tuple[float, frozenset[int] | None] | None = None
_reading = threading.Lock()


def foreign_ports(is_own: Callable[[int], bool]) -> frozenset[int] | None:
    """The ports on which other programs listen, by a test for the shell's own processes; None where that cannot be
    read. The answer is kept for some seconds, since a file tool runs several commands for one file."""
    global _ports
    with _reading:
        if _ports is None or time.monotonic() - _ports[0] > PORTS_KEPT_SECONDS:
            _ports = (time.monotonic(), _read_foreign_ports(is_own))
        return _ports[1]
