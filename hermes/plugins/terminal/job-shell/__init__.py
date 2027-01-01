"""job-shell: the terminal of an agent that works with files, inside macOS's own sandbox.

An agent that makes files needs programs, and its requests come from a teammate, a group chat and a schedule as well
as from the person, with nobody there to read a command. A card or a list of allowed commands does not hold a shell:
one interpreter does whatever its script says. So macOS holds it, the same on every way in, and no command needs an
approval:

- It reads the system's programs and fonts, the workspace layout's areas that are not sensitive
  (``plugins/_shared/workspace_layout.py``), the drafts at the root, the pictures and files of the agent's own chats
  and what ``settings.read_roots`` adds. A ``.env``, a key file and a ``.git`` stay closed there too.
- It writes in job folders, ``<root>/.agent/<job>/`` and ``<root>/<area>/<Group>/.agent/<job>/``. It makes such a
  folder, and removes or renames none. What is only passing goes into the scratch folder of the agent's home, which
  the runtime names to the model and clears by itself.
- It reaches no network and no service of the system beyond user names, fonts and the graphics processor: no keychain,
  clipboard, screen, Apple event or launchd.

The runtime's file tools, and the local pictures that ``vision_analyze`` and ``image_generate`` open, go through the
same shell (``terminal_backends/environment.py`` ``uses_host_filesystem``, ``tools/image_source.py``), so one rule holds
what an agent reads, writes and sends to a model. ``bin/`` comes first on the shell's ``PATH``: ``render-page`` draws an
HTML or SVG file as a PNG and ``render-film`` one that moves as a film, ``film-sheet`` lays a film out as frames with
their seconds, ``transcribe`` writes down what a recording says, ``python3`` has Pillow and numpy, and ``rg`` passes
over what is closed.

Select it with ``terminal.backend: job_shell``. Where it cannot run, there is no terminal, never an open one. A chat
that was made before the agent had it keeps its old shell until a client opens it again; until then no tool runs there.
"""

from __future__ import annotations

from collections.abc import Iterable
import getpass
import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import sys
import tempfile

from agent.terminal_env_provider import HostSandbox, TerminalEnvironmentProvider

HERE = Path(__file__).resolve().parent
BIN = HERE / "bin"
IMAGEMAGICK = HERE / "imagemagick"  # its settings: a default font, without which it draws no label
USER_FONTS = "~/Library/Fonts"
# The system keeps what it translated for a program, a shader above all, in a folder of the user's that every program
# shares. A command gets one of its own beside it, which the system makes; without it each film waits for them anew.
SYSTEM_CACHES = 65538  # _CS_DARWIN_USER_CACHE_DIR, for which the os module has no name
OWN_CACHE = "ai.hermes.job-shell"


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


seatbelt = _load("hermes_job_shell_seatbelt", HERE / "seatbelt.py")
sandbox_shell = _load("hermes_sandbox_shell", HERE.parent / "_shared" / "sandbox_shell.py")
workspace_layout = _load("hermes_workspace_layout", HERE.parents[1] / "_shared" / "workspace_layout.py")

SANDBOX_EXEC = seatbelt.rules.SANDBOX_EXEC
PROGRAMS = f"{BIN}:{sandbox_shell.BIN}"
SEARCH_PATH = f"{PROGRAMS}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"


def _engines() -> Path:
    return Path(os.environ.get("HERMES_LOCAL") or "~/.hermes/local").expanduser()


def speech_models() -> Path:
    """Where ``engines/speech-to-text/install.py`` puts the models of ``transcribe``."""
    return _engines() / "speech-to-text"


def page_libraries() -> Path:
    """Where ``engines/page-libraries/install.sh`` puts what the page of a film may load."""
    return _engines() / "page-libraries" / "node_modules"


def python() -> Path | None:
    """The interpreter of the environment Hermes runs on, which holds Pillow and numpy; none where it does not."""
    found = [importlib.util.find_spec(name) for name in ("PIL", "numpy")]
    if not all(spec and spec.origin for spec in found):
        return None
    environment = Path(found[0].origin).parents[4]  # <environment>/lib/python3.x/site-packages/PIL/__init__.py
    interpreter = environment / "bin" / "python3"
    return interpreter if interpreter.is_file() else None


def places(read_roots: Iterable[str], scratch: Path, mark: str):
    """What the layout, the settings and the running agent's home open to a command."""
    from hermes_constants import get_hermes_home
    layout = workspace_layout.load()
    root, home = layout.root.resolve(), get_hermes_home().resolve()
    browser, interpreter = sandbox_shell.chromium(), python()
    reads = [BIN, sandbox_shell.BIN, IMAGEMAGICK, Path(USER_FONTS), speech_models(), page_libraries(),
             *(home / name for name in sandbox_shell.HOME_CACHES), *map(Path, read_roots)]
    if browser:
        reads.append(browser.parent)
    if interpreter:
        reads += [interpreter.parents[1], interpreter.resolve().parents[1]]  # the environment, and what it is built on
    return seatbelt.Places(root=root, job_dir=workspace_layout.JOB_DIR, scratch=scratch, mark=mark,
                           cache=Path(os.confstr(SYSTEM_CACHES), OWN_CACHE).resolve(),
                           areas=tuple(root / area.name for area in layout.areas if not area.sensitive),
                           reads=tuple(path.expanduser().resolve() for path in reads))


def passed_over(rules) -> str:
    """The folders ``rg`` keeps out of every search: those at the root that are closed, and every ``.git``. One it may
    not list ends a search of the whole workspace with an error and no result."""
    opened = {*rules.areas, rules.root / rules.job_dir}
    closed = sorted(folder.name for folder in rules.root.iterdir() if folder.is_dir() and folder not in opened)
    return ":".join((*closed, ".git"))


class JobShell(HostSandbox):
    """The sandbox of one chat's shell. Its rules are made anew for every launch, so that a changed layout or an
    updated Chromium holds from the next command."""

    def __init__(self, read_roots: Iterable[str]) -> None:
        from hermes_constants import get_scratch_dir
        self.read_roots = tuple(read_roots)
        self.scratch = Path(get_scratch_dir()).resolve()
        self.own = Path(tempfile.mkdtemp(prefix="job-shell-", dir=self.scratch))  # for as long as the shell lives
        self.mark = f"ai.hermes.{self.own.name}"

    def _environment(self) -> dict[str, str]:
        user = getpass.getuser()
        return {"HOME": str(Path.home()), "USER": user, "LOGNAME": user, "SHELL": "/bin/bash", "LANG": "en_US.UTF-8",
                "PATH": SEARCH_PATH, "SHELL_PROGRAMS": PROGRAMS, "BASH_ENV": str(BIN / "bash-env.sh"),
                "TMPDIR": str(self.scratch),
                "XDG_CACHE_HOME": str(self.own / "cache"), "DIRHELPER_USER_DIR_SUFFIX": OWN_CACHE,
                "PYTHONDONTWRITEBYTECODE": "1", "MAGICK_CONFIGURE_PATH": str(IMAGEMAGICK),
                "SHELL_CHROMIUM": str(sandbox_shell.chromium() or ""), "JOB_SHELL_PYTHON": str(python() or ""),
                "JOB_SHELL_SPEECH_MODELS": str(speech_models()), "JOB_SHELL_LIBRARIES": str(page_libraries()),
                "SHELL_PASSED_OVER": passed_over(self._places())}

    def _places(self):
        return places(self.read_roots, self.scratch, self.mark)

    def prefix(self, launch) -> tuple[str, ...]:
        """The command's own rules, and an environment that holds none of the gateway's."""
        self.own.mkdir(parents=True, exist_ok=True)  # the runtime clears the scratch folder of what lay still for a day
        return (SANDBOX_EXEC, "-p", seatbelt.profile(self._places()), "/usr/bin/env", "-i",
                *(f"{name}={value}" for name, value in self._environment().items()))

    def prepare(self, command: str, cwd: str) -> str:
        """The environment again: a chat's shell takes over what its first command had, a Chromium since replaced
        included, and a login shell puts the system's folders first. What it begins by ending is ended here, since no
        command may signal what another one left running."""
        sandbox_shell.end_named(command, self.mark)
        exports = (f"export {name}={shlex.quote(value)}" for name, value in self._environment().items())
        return "\n".join((*exports, command))

    def accept_cwd(self, cwd: str) -> bool:
        """A command may enter a closed folder, through the link to a repository for one. The next does not start there:
        bash complains of such a start in its output, and the runtime then takes a picture it reads for none."""
        folder, rules = Path(cwd).resolve(), self._places()
        return folder == rules.root or any(folder.is_relative_to(tree) for tree in rules.trees)

    def close(self) -> None:
        sandbox_shell.own_processes.end(self.mark)
        shutil.rmtree(self.own, ignore_errors=True)


class JobShellProvider(TerminalEnvironmentProvider):
    name = "job_shell"
    display_name = "Job shell"
    is_remote = False
    is_container = False
    skip_container_guards = True  # the sandbox holds a command, so none waits for an approval

    def __init__(self, read_roots: Iterable[str]) -> None:
        self.read_roots = tuple(read_roots)

    def is_available(self) -> bool:
        return sys.platform == "darwin" and Path(SANDBOX_EXEC).is_file()

    def create_environment(self, *, cwd, timeout, task_id="default", image=None, container_config=None, **kwargs):
        shell = JobShell(self.read_roots)
        return shell.open(cwd=cwd, timeout=timeout, scratch=str(shell.own))


def register(ctx):
    read_roots = sandbox_shell.absolute_paths(ctx, "terminal/job-shell", "read_roots")
    ctx.register_terminal_environment_provider(JobShellProvider(read_roots))
    ctx.register_hook("pre_tool_call", sandbox_shell.another_shell(JobShellProvider.name))
    ctx.register_hook("transform_tool_result", sandbox_shell.name_closed)
    ctx.register_hook("transform_tool_result", sandbox_shell.explain_kill)
