"""What a command of repo-shell gets: its rules, its environment and its home, from the settings and the machine.

It needs none of the runtime, so the launcher that another program starts builds the same on the system's Python
(``launch.py``). For that a ground leaves word in the plugin's folder in the agent's home, which no command writes: the
folders and hosts it was built from, and the link that starts the launcher.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import os
from pathlib import Path
import pwd
import re
import shlex
import subprocess
import sys
import uuid


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


HERE = Path(__file__).resolve().parent
machine = _load("hermes_repo_shell_machine", HERE / "machine.py")
places = _load("hermes_repo_shell_places", HERE / "places.py")
proxy = _load("hermes_repo_shell_proxy", HERE / "proxy.py")
seatbelt = _load("hermes_repo_shell_seatbelt", HERE / "seatbelt.py")
sandbox_shell = _load("hermes_sandbox_shell", HERE.parent / "_shared" / "sandbox_shell.py")
workspace_layout = _load("hermes_workspace_layout", HERE.parents[1] / "_shared" / "workspace_layout.py")

SANDBOX_EXEC = seatbelt.rules.SANDBOX_EXEC
PROGRAMS = (HERE / "bin", sandbox_shell.BIN)
# Where a command of the shell installs a tool for itself, below its home.
OWN_TOOLS = (".local/bin", ".cargo/bin", ".bun/bin", ".foundry/bin", "go/bin")
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
# The system gives a program a folder for passing files and one for caches, among those of every other program. A
# command gets one of its own in each, which the system makes.
SYSTEM_FOLDERS = (65537, 65538)  # _CS_DARWIN_USER_TEMP_DIR and _CACHE_DIR, for which the os module has no names
OWN_NAME = "ai.hermes.repo-shell"  # of those folders, and the mark of every process of a shell of this kind
# What Apple's programs in ``/usr/bin`` read before they start the real ones: whether Xcode's licence was accepted, and
# in the first of those folders where each program was found before. Every program of the person's goes by that, so a
# command only reads it.
LICENCE, FOUND_BEFORE = "/Library/Preferences/com.apple.dt.Xcode.plist", "xcrun_db"
QUIET = {"NEXT_TELEMETRY_DISABLED": "1", "TURBO_TELEMETRY_DISABLED": "1", "DO_NOT_TRACK": "1",
         "HOMEBREW_NO_AUTO_UPDATE": "1"}
PROXY_NAMES = ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")
ONLINE_NAMES = (*PROXY_NAMES, "NO_PROXY", "NODE_USE_ENV_PROXY", "REPO_SHELL_ONLINE")
# Without the network a package manager works from what it has, or says at once that it lacks something: by itself it
# asks again and again for a minute.
OFFLINE = {"npm_config_offline": "true", "pnpm_config_offline": "true", "YARN_ENABLE_NETWORK": "0",
           "CARGO_NET_OFFLINE": "true", "UV_OFFLINE": "1"}

# A command that begins with ``online``, or goes to a folder first, which it may make: ``cd <folder> && online ...``.
# Of what bash would put in, the folder's name may hold the shell's own two folders.
_OWN = r"\$(?:TMPDIR|HOME)\b|\$\{(?:TMPDIR|HOME)\}"
_FOLDER = rf"""'[^']*'|"(?:[^"$`\\]|{_OWN})*"|(?:[^\s;&|<>()$`\\"'*?\[\]{{}}#]|{_OWN}|\\.)+"""
_NEXT = r"\s*(?:&&|;|\n)\s*"
ONLINE_LINE = re.compile(
    rf"\s*(?:mkdir\s+-p\s+(?:{_FOLDER}){_NEXT})?(?:cd\s+(?P<folder>{_FOLDER}){_NEXT})?online(?=\s|$)")
# How the runtime starts a command in the background (``process_registry.spawn_via_env``).
_BACKGROUND = re.compile(r"\( nohup bash -lc (?P<command>.+?) > \S*hermes_bg_\S+\.log 2>&1;", re.DOTALL)
NOT_ONLINE = ("online: not run. A command that reaches the package hosts works in one folder: a copy that "
              "repository_open made, a job folder of the workspace, or the scratch folder. Go there first "
              "(cd <copy> && online ...).")

WORD, LINK = "ground.json", "bash"  # the latter by this name, since a program quotes for a shell by what it is called
LAUNCHER = HERE / "launch.py"


def online_folder(command: str, cwd: str, home: Path, scratch: Path) -> Path | None:
    """The folder in which a command that asks for the package hosts works; None for any other command."""
    if started := _BACKGROUND.search(command):
        command = shlex.split(started["command"])[0]
    begun = ONLINE_LINE.match(command)
    if not begun:
        return None
    folder = shlex.split(begun["folder"] or "")
    if not folder:
        return Path(cwd).resolve()
    named = re.sub(r"^~(?=/|$)", "$HOME", folder[0])
    named = re.sub(_OWN, lambda own: str(scratch if "TMPDIR" in own.group() else home), named)
    return Path(cwd, named).resolve()


class Ground:
    """What the commands of one agent's shell, and the tools beside it, work on."""

    def __init__(self, settings, agent_home: Path, scratch: Path) -> None:
        self.settings = settings
        self.agent_home = Path(agent_home).resolve()
        self.places = places.Places(copies=settings.copies.resolve(),
                                    own=self.agent_home / "plugin-data" / "repo-shell")
        self.given = tuple(self.agent_home / name for name in sandbox_shell.HOME_CACHES)
        self.scratch = Path(scratch).resolve()
        self.apple = machine.apple_tools()
        self.places.copies.mkdir(parents=True, exist_ok=True)
        self.places.gates.mkdir(parents=True, exist_ok=True)

    @functools.cached_property
    def path(self) -> str:
        """A command's ``PATH``. Raises where the person's tools cannot be told."""
        return ":".join(map(str, (*PROGRAMS, *(self.places.home / name for name in OWN_TOOLS), *machine.tool_folders(),
                                  "/opt/homebrew/bin", *self.apple.programs, SYSTEM_PATH)))

    @functools.cached_property
    def browser(self) -> Path | None:
        return sandbox_shell.chromium()

    def rules(self, *marks: str):
        layout = workspace_layout.load()
        root = layout.root.resolve()
        mise = [Path(name).expanduser() for name in machine.TOOL_ROOTS]
        apples = (self.apple.root, Path(LICENCE), Path(os.confstr(SYSTEM_FOLDERS[0]), FOUND_BEFORE))
        tools = (*PROGRAMS, *mise, *apples, *self.settings.tool_roots, Path.home() / machine.BROWSERS)
        system = tuple(Path(os.confstr(number), OWN_NAME).resolve() for number in SYSTEM_FOLDERS)
        return seatbelt.Places(
            root=root, job_dir=workspace_layout.JOB_DIR, copies=self.places.copies, gates=self.places.gates,
            areas=tuple(root / area.name for area in layout.areas if not area.sensitive),
            sources=tuple(folder.resolve() for folder in (*self.settings.source_roots, *self.given)),
            tools=tuple(folder.resolve() for folder in tools),
            own=(self.places.home, self.scratch, *system), marks=marks)

    def sandboxed(self, program: str) -> tuple[str, ...]:
        """How to start one of Apple's programs with no more than a command of the shell has."""
        return (SANDBOX_EXEC, "-p", seatbelt.profile(self.rules(), None), "/usr/bin/env", "-i",
                f"HOME={self.places.home}", f"PATH={SYSTEM_PATH}", str(self.apple.developer / "usr/bin" / program))

    def online(self, folder: Path):
        """What a command that reaches the package hosts gets where it works in ``folder``; None where it may not."""
        rules = self.rules()
        port = proxy.port_for(self.settings.hosts)
        if copy := self.places.copy_at(folder):
            return seatbelt.Online(port, copy.folder, gate=self.places.gate(copy.repository))
        job = re.match(seatbelt.rules.job_folders(rules.root, rules.job_dir, rules.areas)[0], f"{folder}/")
        if job:
            return seatbelt.Online(port, Path(job.group()), is_the_persons=True)
        return next((seatbelt.Online(port, own) for own in rules.own if folder.is_relative_to(own)), None)

    def environment(self, online) -> dict[str, str]:
        """All that a command's environment holds."""
        user, home = pwd.getpwuid(os.getuid()).pw_name, str(self.places.home)
        environment = {
            "HOME": home, "CFFIXED_USER_HOME": home, "USER": user, "LOGNAME": user, "SHELL": "/bin/bash",
            "LANG": "en_US.UTF-8", "TMPDIR": str(self.scratch), "PATH": self.path, "REPO_SHELL_PATH": self.path,
            "DIRHELPER_USER_DIR_SUFFIX": OWN_NAME,
            "SHELL_CHROMIUM": str(self.browser or ""), "RUSTUP_HOME": str(Path.home() / ".rustup"),
            "DEVELOPER_DIR": str(self.apple.developer), "SDKROOT": str(self.apple.sdk),
            "TURBO_ENV_MODE": "loose",  # turbo hands a task none of these names otherwise
            **QUIET}
        if online:
            address = f"http://127.0.0.1:{online.proxy}"
            environment |= {**dict.fromkeys(PROXY_NAMES, address), "NO_PROXY": "localhost,127.0.0.1,::1",
                            "NODE_USE_ENV_PROXY": "1", "REPO_SHELL_ONLINE": "1"}
        return environment if online else environment | OFFLINE

    def front(self, mark: str, online=None, start: Path | None = None) -> tuple[str, ...]:
        """What goes in front of a command's own words: its rules, and an environment that holds none of the caller's.
        ``mark`` tells its processes from those of other commands, and ``start`` is a folder it begins in."""
        ports = machine.foreign_ports(lambda process: sandbox_shell.own_processes.has_mark(process, OWN_NAME))
        closed = None if ports is None else ports | set(proxy.PORTS)
        return (SANDBOX_EXEC, "-p", seatbelt.profile(self.rules(OWN_NAME, mark), closed, online), "/usr/bin/env", "-i",
                *(("-C", str(start)) if start else ()),
                *(f"{name}={value}" for name, value in self.environment(online).items()))

    def make_home(self, mark: str) -> None:
        """A home folder that holds none of the person's settings or logins. The folders their paths begin with are
        there under the same names, and so are the browsers that Playwright installed for them, and the gates as a
        copy's settings name them. The shell writes there as well and may have left a link anywhere, so this is done
        with no more than a command of it may do."""
        home = self.places.home
        home.mkdir(parents=True, exist_ok=True)
        browsers = Path.home() / machine.BROWSERS
        links = {folder.name: folder for folder in (*self.settings.source_roots, workspace_layout.load().root)}
        links[f"{places.INSIDE}/{places.GATES}"] = self.places.gates
        if browsers.is_dir():
            links |= {f"{machine.BROWSERS}/{found.name}": found for found in browsers.iterdir()
                      if found.is_dir() and not found.name.startswith(".")}
        identity = "".join(f"\t{key} = {value}\n" for key, value in machine.commit_identity().items())
        files = {".gitconfig": f"[init]\n\tdefaultBranch = main\n[user]\n{identity}",
                 # A shell that logs in, as the runtime starts one in the background, puts the system's folders first.
                 ".bash_profile": "PATH=$REPO_SHELL_PATH\n"}
        steps = [f"mkdir -p {shlex.quote(machine.BROWSERS)} {places.INSIDE}",
                 *(f"ln -sfn {shlex.quote(str(target))} {shlex.quote(name)}" for name, target in links.items()),
                 *(f"printf %s {shlex.quote(text)} > {shlex.quote(name)}" for name, text in files.items())]
        subprocess.run([*self.front(mark), "/bin/sh", "-ec", "\n".join(steps)], cwd=home, capture_output=True,
                       timeout=machine.ASK_SECONDS)

    def leave_word(self) -> None:
        """Leave the launcher what ``from_word`` builds this ground from, and the link that starts it. Neither is
        touched where it says that already."""
        word, link = self.places.own / WORD, self.places.own / LINK
        said = json.dumps({
            "agent_home": str(self.agent_home), "scratch": str(self.scratch), "copies": str(self.places.copies),
            "source_roots": [str(root) for root in self.settings.source_roots],
            "tool_roots": [str(root) for root in self.settings.tool_roots], "hosts": sorted(self.settings.hosts)})
        if not word.is_file() or word.read_text(encoding="utf-8") != said:
            _put(word, lambda made: made.write_text(said, encoding="utf-8"))
        if not link.is_symlink() or os.readlink(link) != str(LAUNCHER):
            _put(link, lambda made: made.symlink_to(LAUNCHER))


def _put(path: Path, make) -> None:
    """Have ``make`` make ``path``, whole or not at all: chats and tools do this at the same time."""
    made = path.with_name(f".{path.name}.{uuid.uuid4().hex}")
    try:
        make(made)
        os.replace(made, path)
    finally:
        if os.path.lexists(made):
            made.unlink()


def from_word(own: Path) -> Ground:
    """The ground that left word in the plugin's folder ``own``, as far as a command goes by it: who may deliver is not
    part of it."""
    word = json.loads((own / WORD).read_text(encoding="utf-8"))
    settings = places.Settings(
        copies=Path(word["copies"]), source_roots=tuple(map(Path, word["source_roots"])),
        tool_roots=tuple(map(Path, word["tool_roots"])), hosts=frozenset(word["hosts"]), owners=frozenset(),
        deliveries_per_day=0, checks={})
    return Ground(settings, Path(word["agent_home"]), Path(word["scratch"]))
