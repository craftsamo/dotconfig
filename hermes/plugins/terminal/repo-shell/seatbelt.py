"""The sandbox profile of repo-shell. Its language and the parts it shares with other shells:
``_shared/sandbox_rules.py``.

Everything is denied first, and what a command needs is named. A command is of one of two kinds. One without the network
reads the person's repositories and workspace and writes in every copy; one that reaches the package hosts (``Online``)
gets the folder it works in and nothing else of the person's, since what it installs runs as it goes and may send what
it reads. In a copy, neither changes what a program outside the sandbox goes by when it opens one.
"""

from __future__ import annotations

from collections.abc import Iterable
import importlib.util
from pathlib import Path
import re
import sys
from typing import NamedTuple


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


rules = _load("hermes_sandbox_rules", Path(__file__).resolve().parents[1] / "_shared" / "sandbox_rules.py")
repo_places = _load("hermes_repo_shell_places", Path(__file__).resolve().parent / "places.py")

# Homebrew's certificates, for its programs that speak TLS, and its headers.
HOMEBREW = tuple(f"/opt/homebrew/{name}" for name in ("include", "etc/ca-certificates", "etc/openssl@3"))
# Files that hold a secret by their name, closed in what is the person's. A template of one is none.
SECRET_FILES = (r"/\.env(\.[^/]*)?$", r"/\.envrc$", r"/\.dev\.vars(\.[^/]*)?$",
                r"\.(pem|key|p8|p12|pfx|jks|keystore)$")
TEMPLATES = r"/(\.env|\.dev\.vars)\.(example|sample|template|dist)$"
# The certificates a program trusts have such a name too. It brings them with it, or takes the system's: without them it
# makes no client that speaks TLS, not even one for a test that asks nobody.
CERTIFICATES, SYSTEM_CERTIFICATES = r"\.pem$", "/private/etc/ssl"
# What Chromium asks of the machine's sleep, without which a browser test does not start.
DEVICES = ("RootDomainUserClient",)
# A development server watches its files through it.
WATCH_SERVICE = "com.apple.FSEvents"
# A command that reaches the network has the certificates of its hosts checked by the system.
CERTIFICATE_SERVICES = ("com.apple.trustd", "com.apple.trustd.agent")
TERMINALS = r"^/dev/ttys[0-9]+$"
# All that is done to a file. A rule for an action by its own name goes before one for a group of them, whichever comes
# later, so what is closed by its name for a secret is opened by its name too.
OPEN = "file-read* file-read-data file-write* file-write-unlink"
# All that changes a file, each by its name for the same reason.
WRITES = "file-write* file-write-create file-write-data file-write-unlink file-link"
# Of a copy's ``.git``, what a program outside goes by: its settings, the file that names another folder as the
# repository, the one OpenCode names the project by, and the one that says which files a checkout leaves out, with that
# one's folder, so that no other takes its place.
GIT_CLOSED = ("config", "config.lock", "commondir", "opencode", "info", "info/sparse-checkout")
INTERFACES = ("net.routetable",)  # the machine's network interfaces, which a server lists as it starts


class Places(NamedTuple):
    """Where a command may read and write, as resolved paths."""

    root: Path                  # the workspace, whose own folder may be listed
    job_dir: str                # the folder that holds a folder for each job, at the root and in every Group
    areas: tuple[Path, ...]     # its areas that are not sensitive
    sources: tuple[Path, ...]   # the person's checkouts, and what a chat was given
    tools: tuple[Path, ...]     # further programs, for every command
    copies: Path
    gates: Path
    own: tuple[Path, ...]       # the shell's home, scratch folder and system folders, read and written
    marks: tuple[str, ...]      # the names that tell the shell's processes (``_shared/own_processes.py``)

    @property
    def trees(self) -> tuple[Path, ...]:
        """The folders a command without the network reads, but for what is secret by its name."""
        return (*self.areas, self.root / self.job_dir, *self.sources, self.gates, self.copies, *self.own)


class Online(NamedTuple):
    """What a command that reaches the package hosts gets."""

    proxy: int                  # the port of the proxy that knows the hosts
    folder: Path                # that it works in: a copy, a job folder, or one of the shell's own
    gate: Path | None = None    # of a copy, with its history
    is_the_persons: bool = False  # a job folder, where a file may hold a secret by its name


def _secrets(verb: str, action: str) -> str:
    return rules.rule(action, [rules.pattern(name) for name in SECRET_FILES], verb=verb)


def _certificates(places: Places) -> str:
    """The certificates among the programs, where a file of such a name came with one of them."""
    programs = rules.subpaths((*rules.HOMEBREW, *HOMEBREW, SYSTEM_CERTIFICATES, *places.tools))
    return f"(allow file-read-data (require-all {rules.pattern(CERTIFICATES)}\n  (require-any {' '.join(programs)})))"


def _material(places: Places) -> tuple[str, ...]:
    """The files of a command without the network."""
    written, made = rules.job_folders(places.root, places.job_dir, places.areas)
    return (
        rules.rule("file-read*", [*rules.subpaths(places.trees), *rules.literals((places.root,))]),
        _secrets("deny", "file-read-data"),
        rules.rule("file-read-data", [rules.pattern(TEMPLATES)]),
        rules.rule("file-write*", [rules.pattern(written)]),
        f"(allow file-write-create (require-all (vnode-type DIRECTORY) {rules.pattern(made)}))",
        _secrets("deny", "file-write-unlink"),  # told by its name, so it keeps it
        rules.rule(OPEN, rules.subpaths((places.copies,))),
    )


def _one_folder(places: Places, online: Online) -> tuple[str, ...]:
    """The files of a command that reaches the package hosts."""
    lines = [rules.rule("file-read* file-write*", rules.subpaths((online.folder,)))]
    if online.is_the_persons:
        lines += [_secrets("deny", "file-read-data"), _secrets("deny", "file-write-unlink")]
    if online.gate:
        lines.append(rules.rule("file-read*", rules.subpaths((online.gate,))))
    return tuple(lines)


def _closed_in_copies(copies: Path) -> tuple[str, ...]:
    """What no command changes among the copies: which folders lie down to a copy's own, and in those and in a copy
    what a program outside the sandbox goes by when it opens one: OpenCode's settings, of a copy's ``.git`` the names
    of ``GIT_CLOSED``, a ``HEAD`` at its top, and there no link is made of the names such a program reads by itself.
    The folders of a copy's agents and commands stay where they are, and nothing but a plain file comes into them: a
    folder that is moved in could hold a link that the rules do not see. The kernel does not ask about a swap of two
    entries, which can still put a link in any of these places. It goes after all that opens the copies."""
    top, level = f"^{re.escape(str(copies))}", "(/[^/]+)?"
    above = f"{top}{level}{level}{level}"  # the folder of the copies and the three levels below it
    copy = f"{top}/[^/]+/[^/]+/[^/]+"
    names = "|".join(map(rules.spelled, (*repo_places.SETTINGS_FILES, repo_places.SETTINGS_FOLDER)))
    folder = rules.spelled(repo_places.SETTINGS_FOLDER)
    opened = "|".join(map(rules.spelled, repo_places.OPEN_SETTINGS))
    git, closed = rules.spelled(".git"), "|".join(map(rules.spelled, GIT_CLOSED))
    read = "|".join(map(rules.spelled, repo_places.INSTRUCTION_FILES))
    prompts = "|".join(map(rules.spelled, repo_places.PROMPT_FOLDERS))
    prompts = f"{copy}/{folder}/({prompts})"
    below = (f"(require-all {rules.pattern(f'{above}/{folder}/')}\n"
             f"    (require-not {rules.pattern(f'{copy}/{folder}/({opened})(/|$)')}))")
    return (
        rules.rule("file-write-create file-write-unlink",
                   [rules.pattern(f"{top}/[^/]+(/[^/]+)?(/[^/]+)?$")], verb="deny"),
        rules.rule(WRITES, [rules.pattern(f"{above}/({names})$"), rules.pattern(f"{copy}/{git}(/({closed}))?$"),
                            rules.pattern(f"{copy}/{rules.spelled(repo_places.GIT_HEAD)}$"), below], verb="deny"),
        f"(deny file-write-create\n  (require-all (vnode-type SYMLINK) {rules.pattern(f'{copy}/({read})$')}))",
        rules.rule("file-write-create file-write-unlink", [rules.pattern(f"{prompts}$")], verb="deny"),
        "(deny file-write-create\n  (require-all (require-not (vnode-type REGULAR-FILE)) "
        f"{rules.pattern(f'{prompts}/')}))",
    )


def _network(places: Places, closed_ports: Iterable[int] | None, online: Online | None) -> tuple[str, ...]:
    """This machine's own network, for a test that serves what it asks, without the ports of other programs. ``None``
    for those says that they could not be read, and then nothing is reached."""
    lines = ['(allow network-bind (local ip "*:*"))', '(allow network-inbound (local ip "localhost:*"))',
             rules.rule("network-outbound network-bind network-inbound",  # a socket that is a file
                        rules.subpaths((places.copies, *places.own)))]
    if closed_ports is not None:
        lines.append('(allow network-outbound (remote tcp "localhost:*"))')
        lines += [f'(deny network-outbound (remote ip "localhost:{port}"))' for port in sorted(closed_ports)]
    if online:
        lines.append(f'(allow network-outbound (remote tcp "localhost:{online.proxy}"))')
    return tuple(lines)


def profile(places: Places, closed_ports: Iterable[int] | None, online: Online | None = None) -> str:
    """The profile of one command."""
    return "\n".join((
        *rules.opening(INTERFACES),
        rules.rule("file-read*", [*rules.subpaths((*rules.SYSTEM, *rules.HOMEBREW, *HOMEBREW, *places.tools)),
                                  *rules.literals((*rules.DEVICES, "/")),  # no program starts without "/"
                                  *rules.subpaths((rules.DESCRIPTORS,))]),
        *(_one_folder(places, online) if online else _material(places)),
        _certificates(places),
        rules.rule(OPEN, rules.subpaths(places.own)),
        rules.rule("file-write-data", [*rules.literals((*rules.DEVICES, rules.BASH_FOLDER)),
                                       *rules.subpaths((rules.DESCRIPTORS,))]),
        rules.here_documents(),
        rules.rule("file-ioctl", rules.literals(("/dev/tty", "/dev/dtracehelper"))),
        # A terminal of its own, for a test of a program that asks: only one the command itself opened.
        "(allow pseudo-tty)",
        rules.rule("file-read* file-write* file-ioctl", rules.literals(("/dev/ptmx",))),
        "(allow file-read* file-write* file-ioctl (require-all "
        f'{rules.pattern(TERMINALS)} (extension "com.apple.sandbox.pty")))',
        *rules.services((*(CERTIFICATE_SERVICES if online else ()), WATCH_SERVICE, *places.marks), DEVICES),
        *_network(places, closed_ports, online),
        *_closed_in_copies(places.copies),
        rules.kept((places.copies, *places.own, *((online.folder,) if online else ()))),
    )) + "\n"
