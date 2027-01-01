"""The terminal of repo-shell: each command inside macOS's sandbox, with the person's tools and a home of its own."""

from __future__ import annotations

from contextvars import ContextVar
import getpass
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

from agent.terminal_env_provider import HostLaunch, HostSandbox, TerminalEnvironmentProvider

HERE = Path(__file__).resolve().parent


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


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
_ONLINE = re.compile(rf"\s*(?:mkdir\s+-p\s+(?:{_FOLDER}){_NEXT})?(?:cd\s+(?P<folder>{_FOLDER}){_NEXT})?online(?=\s|$)")
# How the runtime starts a command in the background (``process_registry.spawn_via_env``).
_BACKGROUND = re.compile(r"\( nohup bash -lc (?P<command>.+?) > \S*hermes_bg_\S+\.log 2>&1;", re.DOTALL)

CLOSED = "Operation not permitted"
WHOLE_LINE_ONLINE = ("A line that begins with online reads only the folder it works in, to its end: run what needs "
                     "another folder in a command of its own, without the word.")
NOT_ONLINE = ("online: not run. A command that reaches the package hosts works in one folder: a copy that "
              "repository_open made, a job folder of the workspace, or the scratch folder. Go there first "
              "(cd <copy> && online ...).")


def online_folder(command: str, cwd: str, home: Path, scratch: Path) -> Path | None:
    """The folder in which a command that asks for the package hosts works; None for any other command."""
    if started := _BACKGROUND.search(command):
        command = shlex.split(started["command"])[0]
    begun = _ONLINE.match(command)
    if not begun:
        return None
    folder = shlex.split(begun["folder"] or "")
    if not folder:
        return Path(cwd).resolve()
    named = re.sub(r"^~(?=/|$)", "$HOME", folder[0])
    named = re.sub(_OWN, lambda own: str(scratch if "TMPDIR" in own.group() else home), named)
    return Path(cwd, named).resolve()


def explain_closed(tool_name="", args=None, result=None, **_call) -> str | None:
    """The result of a command with the package hosts that met a closed file, with the reason. What follows the first
    command on its line runs under the same rules, and what it reads elsewhere looks like a fault of its own."""
    if tool_name != "terminal" or not isinstance(result, str) or CLOSED not in result:
        return None
    if not _ONLINE.match((args or {}).get("command") or ""):
        return None
    told = json.loads(result)
    told["output"] = f"{told.get('output') or ''}\n[{WHOLE_LINE_ONLINE}]"
    return json.dumps(told, ensure_ascii=False)


# What the command about to start gets, from ``prepare`` to ``prefix``: the runtime starts it in a thread of its own
# that takes over the context (``agent/deadline.py`` ``run_bounded_sync``), and one chat's commands may run side by
# side.
_starting: ContextVar[object | None] = ContextVar("repo_shell_starting", default=None)


class Ground:
    """What the shell and the tools beside it work on, for the agent that is running."""

    def __init__(self, settings) -> None:
        from hermes_constants import get_hermes_home, get_scratch_dir
        agent_home = get_hermes_home().resolve()
        self.settings = settings
        self.places = places.Places(copies=settings.copies.resolve(), own=agent_home / "plugin-data" / "repo-shell")
        self.given = tuple(agent_home / name for name in sandbox_shell.HOME_CACHES)
        self.scratch = Path(get_scratch_dir()).resolve()
        self.apple = machine.apple_tools()
        self.places.copies.mkdir(parents=True, exist_ok=True)
        self.places.gates.mkdir(parents=True, exist_ok=True)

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


class RepoShell(HostSandbox):
    """The sandbox of one chat's shell. Its rules are made anew for every launch, so that a changed layout and the ports
    that other programs opened hold from the next command."""

    def __init__(self, settings) -> None:
        self.ground = Ground(settings)
        self.home, self.scratch = self.ground.places.home, self.ground.scratch
        self.own = Path(tempfile.mkdtemp(prefix="repo-shell-", dir=self.scratch))  # for as long as the shell lives
        self.mark = f"ai.hermes.{self.own.name}"
        self.browser = sandbox_shell.chromium()
        self.path = ":".join(map(str, (*PROGRAMS, *(self.home / name for name in OWN_TOOLS), *machine.tool_folders(),
                                       "/opt/homebrew/bin", *self.ground.apple.programs, SYSTEM_PATH)))
        self._make_home()

    def _make_home(self) -> None:
        """A home folder that holds none of the person's settings or logins. The folders their paths begin with are
        there under the same names, and so are the browsers that Playwright installed for them, and the gates as a
        copy's settings name them. The shell writes there as well and may have left a link anywhere, so this is done
        with no more than a command of it may do."""
        self.home.mkdir(parents=True, exist_ok=True)
        browsers = Path.home() / machine.BROWSERS
        links = {folder.name: folder for folder in (*self.ground.settings.source_roots, workspace_layout.load().root)}
        links[f"{places.INSIDE}/{places.GATES}"] = self.ground.places.gates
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
        launch = HostLaunch(cwd=str(self.home), kind="service", secret_handoff=False)
        subprocess.run([*self.prefix(launch), "/bin/sh", "-ec", "\n".join(steps)], cwd=self.home, capture_output=True,
                       timeout=machine.ASK_SECONDS)

    def _rules(self):
        return self.ground.rules(OWN_NAME, self.mark)

    def _online(self, folder: Path):
        """What a command that reaches the package hosts gets where it works in ``folder``; None where it may not."""
        rules = self._rules()
        port = proxy.port_for(self.ground.settings.hosts)
        if copy := self.ground.places.copy_at(folder):
            return seatbelt.Online(port, copy.folder, gate=self.ground.places.gate(copy.repository))
        job = re.match(seatbelt.rules.job_folders(rules.root, rules.job_dir, rules.areas)[0], f"{folder}/")
        if job:
            return seatbelt.Online(port, Path(job.group()), is_the_persons=True)
        return next((seatbelt.Online(port, own) for own in rules.own if folder.is_relative_to(own)), None)

    def _environment(self, online) -> dict[str, str]:
        user, home = getpass.getuser(), str(self.home)
        environment = {
            "HOME": home, "CFFIXED_USER_HOME": home, "USER": user, "LOGNAME": user, "SHELL": "/bin/bash",
            "LANG": "en_US.UTF-8", "TMPDIR": str(self.scratch), "PATH": self.path, "REPO_SHELL_PATH": self.path,
            "DIRHELPER_USER_DIR_SUFFIX": OWN_NAME,
            "SHELL_CHROMIUM": str(self.browser or ""), "RUSTUP_HOME": str(Path.home() / ".rustup"),
            "DEVELOPER_DIR": str(self.ground.apple.developer), "SDKROOT": str(self.ground.apple.sdk),
            "TURBO_ENV_MODE": "loose",  # turbo hands a task none of these names otherwise
            **QUIET}
        if online:
            address = f"http://127.0.0.1:{online.proxy}"
            environment |= {**dict.fromkeys(PROXY_NAMES, address), "NO_PROXY": "localhost,127.0.0.1,::1",
                            "NODE_USE_ENV_PROXY": "1", "REPO_SHELL_ONLINE": "1"}
        return environment if online else environment | OFFLINE

    def prefix(self, launch) -> tuple[str, ...]:
        """The command's own rules, and an environment that holds none of the gateway's."""
        self.own.mkdir(parents=True, exist_ok=True)  # the runtime clears the scratch folder of what lay still for a day
        online = _starting.get() if launch.kind == "command" else None
        ports = machine.foreign_ports(lambda process: sandbox_shell.own_processes.has_mark(process, OWN_NAME))
        closed = None if ports is None else ports | set(proxy.PORTS)
        # The shell may stand in a folder that is closed to a command with the network, and bash would complain of it.
        start = ("-C", str(online.folder)) if online else ()
        return (SANDBOX_EXEC, "-p", seatbelt.profile(self._rules(), closed, online), "/usr/bin/env", "-i", *start,
                *(f"{name}={value}" for name, value in self._environment(online).items()))

    def prepare(self, command: str, cwd: str) -> str:
        """Settles whether the command reaches the package hosts, and gives it its environment again: a chat's shell
        takes over what the command before had. What it begins by ending is ended here, since no command may signal what
        another one left running."""
        sandbox_shell.end_named(command, self.mark)
        folder = online_folder(command, cwd, self.home, self.scratch)
        online = self._online(folder) if folder else None
        _starting.set(online)
        if folder and not online:
            return f"echo {shlex.quote(NOT_ONLINE)} >&2; (exit 2)"
        environment = self._environment(online) | {"SHELL_PASSED_OVER": self._passed_over(Path(cwd).resolve())}
        exports = [f"export {name}={shlex.quote(value)}" for name, value in environment.items()]
        exports.append(f"unset {' '.join(OFFLINE if online else ONLINE_NAMES)}")
        return "\n".join((*exports, command))

    def _passed_over(self, cwd: Path) -> str:
        """The folders ``rg`` keeps out of a search that starts here: every ``.git``, and from the top of the workspace
        the ones that are closed, since one it may not list ends the search with an error."""
        rules = self._rules()
        if cwd != rules.root:
            return ".git"
        opened = {*rules.areas, rules.root / rules.job_dir}
        closed = sorted(folder.name for folder in rules.root.iterdir() if folder.is_dir() and folder not in opened)
        return ":".join((*closed, ".git"))

    def accept_cwd(self, cwd: str) -> bool:
        """A command may enter a closed folder. The next does not start there: bash complains of such a start in its
        output, and the runtime then takes a picture it reads for none."""
        folder, rules = Path(cwd).resolve(), self._rules()
        return folder == rules.root or any(folder.is_relative_to(tree) for tree in rules.trees)

    def close(self) -> None:
        sandbox_shell.own_processes.end(self.mark)
        shutil.rmtree(self.own, ignore_errors=True)


class RepoShellProvider(TerminalEnvironmentProvider):
    name = "repo_shell"
    display_name = "Repository shell"
    is_remote = False
    is_container = False
    skip_container_guards = True  # the sandbox holds a command, so none waits for an approval

    def __init__(self, settings) -> None:
        self.settings = settings

    def is_available(self) -> bool:
        return sys.platform == "darwin" and Path(SANDBOX_EXEC).is_file()

    def create_environment(self, *, cwd, timeout, task_id="default", image=None, container_config=None, **kwargs):
        shell = RepoShell(self.settings)
        return shell.open(cwd=cwd, timeout=timeout, scratch=str(shell.own))
