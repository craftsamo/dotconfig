"""The terminal of repo-shell: each command inside macOS's sandbox, with the person's tools and a home of its own.

What a command gets is ``ground.py``'s to say; here is what the runtime asks of a shell.
"""

from __future__ import annotations

from contextvars import ContextVar
import importlib.util
import json
from pathlib import Path
import shlex
import shutil
import sys
import tempfile

from agent.terminal_env_provider import HostSandbox, TerminalEnvironmentProvider

HERE = Path(__file__).resolve().parent


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


grounds = _load("hermes_repo_shell_ground", HERE / "ground.py")
places, proxy, sandbox_shell = grounds.places, grounds.proxy, grounds.sandbox_shell

CLOSED = "Operation not permitted"
WHOLE_LINE_ONLINE = ("A line that begins with online reads only the folder it works in, to its end: run what needs "
                     "another folder in a command of its own, without the word.")


def explain_closed(tool_name="", args=None, result=None, **_call) -> str | None:
    """The result of a command with the package hosts that met a closed file, with the reason. What follows the first
    command on its line runs under the same rules, and what it reads elsewhere looks like a fault of its own."""
    if tool_name != "terminal" or not isinstance(result, str) or CLOSED not in result:
        return None
    if not grounds.ONLINE_LINE.match((args or {}).get("command") or ""):
        return None
    told = json.loads(result)
    told["output"] = f"{told.get('output') or ''}\n[{WHOLE_LINE_ONLINE}]"
    return json.dumps(told, ensure_ascii=False)


# What the command about to start gets, from ``prepare`` to ``prefix``: the runtime starts it in a thread of its own
# that takes over the context (``agent/deadline.py`` ``run_bounded_sync``), and one chat's commands may run side by
# side.
_starting: ContextVar[object | None] = ContextVar("repo_shell_starting", default=None)


def ground(settings):
    """The ``Ground`` of the agent that is running, of which the launcher is left word."""
    from hermes_constants import get_hermes_home, get_scratch_dir
    made = grounds.Ground(settings, get_hermes_home(), get_scratch_dir())
    made.leave_word()
    return made


class RepoShell(HostSandbox):
    """The sandbox of one chat's shell. Its rules are made anew for every launch, so that a changed layout and the ports
    that other programs opened hold from the next command."""

    def __init__(self, settings) -> None:
        self.ground = ground(settings)
        self.home, self.scratch = self.ground.places.home, self.ground.scratch
        self.own = Path(tempfile.mkdtemp(prefix="repo-shell-", dir=self.scratch))  # for as long as the shell lives
        self.mark = f"ai.hermes.{self.own.name}"
        self.ground.make_home(self.mark)

    def prefix(self, launch) -> tuple[str, ...]:
        """The command's own rules, and an environment that holds none of the gateway's."""
        self.own.mkdir(parents=True, exist_ok=True)  # the runtime clears the scratch folder of what lay still for a day
        online = _starting.get() if launch.kind == "command" else None
        # The shell may stand in a folder that is closed to a command with the network, and bash would complain of it.
        return self.ground.front(self.mark, online, start=online.folder if online else None)

    def prepare(self, command: str, cwd: str) -> str:
        """Settles whether the command reaches the package hosts, and gives it its environment again: a chat's shell
        takes over what the command before had. What it begins by ending is ended here, since no command may signal what
        another one left running."""
        sandbox_shell.end_named(command, self.mark)
        folder = grounds.online_folder(command, cwd, self.home, self.scratch)
        online = self.ground.online(folder) if folder else None
        _starting.set(online)
        if folder and not online:
            return f"echo {shlex.quote(grounds.NOT_ONLINE)} >&2; (exit 2)"
        environment = self.ground.environment(online) | {"SHELL_PASSED_OVER": self._passed_over(Path(cwd).resolve())}
        exports = [f"export {name}={shlex.quote(value)}" for name, value in environment.items()]
        exports.append(f"unset {' '.join(grounds.OFFLINE if online else grounds.ONLINE_NAMES)}")
        return "\n".join((*exports, command))

    def _passed_over(self, cwd: Path) -> str:
        """The folders ``rg`` keeps out of a search that starts here: every ``.git``, and from the top of the workspace
        the ones that are closed, since one it may not list ends the search with an error."""
        rules = self.ground.rules()
        if cwd != rules.root:
            return ".git"
        opened = {*rules.areas, rules.root / rules.job_dir}
        closed = sorted(folder.name for folder in rules.root.iterdir() if folder.is_dir() and folder not in opened)
        return ":".join((*closed, ".git"))

    def accept_cwd(self, cwd: str) -> bool:
        """A command may enter a closed folder. The next does not start there: bash complains of such a start in its
        output, and the runtime then takes a picture it reads for none."""
        folder, rules = Path(cwd).resolve(), self.ground.rules()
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
        return sys.platform == "darwin" and Path(grounds.SANDBOX_EXEC).is_file()

    def create_environment(self, *, cwd, timeout, task_id="default", image=None, container_config=None, **kwargs):
        shell = RepoShell(self.settings)
        return shell.open(cwd=cwd, timeout=timeout, scratch=str(shell.own))
