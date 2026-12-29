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
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
import tempfile

from agent.terminal_env_provider import HostSandbox, TerminalEnvironmentProvider

HERE = Path(__file__).resolve().parent
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
BIN = HERE / "bin"
IMAGEMAGICK = HERE / "imagemagick"  # its settings: a default font, without which it draws no label
SEARCH_PATH = f"{BIN}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Where an agent's home keeps what a chat is given and what a tool makes: each way in has its own place for a picture,
# an older home one for sound and video, and the ``youtube`` tool one for what it brings.
HOME_CACHES = ("cache", "image_cache", "audio_cache", "video_cache", "images", "attachments", "youtube-downloads")
USER_FONTS = "~/Library/Fonts"
CHROMIUM_CACHE = "~/Library/Caches/ms-playwright"
CHROMIUM = "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"
# The system keeps what it translated for a program, a shader above all, in a folder of the user's that every program
# shares. A command gets one of its own beside it, which the system makes; without it each film waits for them anew.
SYSTEM_CACHES = 65538  # _CS_DARWIN_USER_CACHE_DIR, for which the os module has no name
OWN_CACHE = "ai.hermes.job-shell"

# How the runtime's ``read_file`` reports a file that the shell may not open: as empty, or as a shell that is down.
MISREPORTED = ("File is empty (0 bytes).", "Terminal environment unavailable: could not stat")


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


seatbelt = _load("hermes_job_shell_seatbelt", HERE / "seatbelt.py")
workspace_layout = _load("hermes_workspace_layout", HERE.parents[1] / "_shared" / "workspace_layout.py")


def chromium() -> Path | None:
    """The newest headless Chromium that Playwright installed: a full browser does not start without a screen."""
    def revision(path: Path) -> int:
        number = path.relative_to(cache).parts[0].rpartition("-")[2]
        return int(number) if number.isdigit() else 0
    cache = Path(CHROMIUM_CACHE).expanduser()
    return max((path for path in cache.glob(CHROMIUM) if path.is_file()), key=revision, default=None)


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


def places(read_roots: Iterable[str], scratch: Path):
    """What the layout, the settings and the running agent's home open to a command."""
    from hermes_constants import get_hermes_home
    layout = workspace_layout.load()
    root, home, browser, interpreter = layout.root.resolve(), get_hermes_home().resolve(), chromium(), python()
    reads = [BIN, IMAGEMAGICK, Path(USER_FONTS), speech_models(), page_libraries(),
             *(home / name for name in HOME_CACHES), *map(Path, read_roots)]
    if browser:
        reads.append(browser.parent)
    if interpreter:
        reads += [interpreter.parents[1], interpreter.resolve().parents[1]]  # the environment, and what it is built on
    return seatbelt.Places(root=root, job_dir=workspace_layout.JOB_DIR, scratch=scratch,
                           cache=Path(os.confstr(SYSTEM_CACHES), OWN_CACHE).resolve(),
                           areas=tuple(root / area.name for area in layout.areas if not area.sensitive),
                           reads=tuple(path.expanduser().resolve() for path in reads))


def passed_over(rules) -> str:
    """The folders ``bin/rg`` keeps out of every search: those at the root that are closed, and every ``.git``. One it may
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

    def _environment(self) -> dict[str, str]:
        user = getpass.getuser()
        return {"HOME": str(Path.home()), "USER": user, "LOGNAME": user, "SHELL": "/bin/bash", "LANG": "en_US.UTF-8",
                "PATH": SEARCH_PATH, "BASH_ENV": str(BIN / "bash-env.sh"), "TMPDIR": str(self.scratch),
                "XDG_CACHE_HOME": str(self.own / "cache"), "DIRHELPER_USER_DIR_SUFFIX": OWN_CACHE,
                "PYTHONDONTWRITEBYTECODE": "1", "MAGICK_CONFIGURE_PATH": str(IMAGEMAGICK),
                "JOB_SHELL_CHROMIUM": str(chromium() or ""), "JOB_SHELL_PYTHON": str(python() or ""),
                "JOB_SHELL_SPEECH_MODELS": str(speech_models()), "JOB_SHELL_LIBRARIES": str(page_libraries()),
                "JOB_SHELL_PASSED_OVER": passed_over(self._places())}

    def _places(self):
        return places(self.read_roots, self.scratch)

    def prefix(self, launch) -> tuple[str, ...]:
        """The command's own rules, and an environment that holds none of the gateway's."""
        self.own.mkdir(parents=True, exist_ok=True)  # the runtime clears the scratch folder of what lay still for a day
        return (SANDBOX_EXEC, "-p", seatbelt.profile(self._places()), "/usr/bin/env", "-i",
                *(f"{name}={value}" for name, value in self._environment().items()))

    def prepare(self, command: str, cwd: str) -> str:
        """The environment again: a chat's shell takes over what its first command had, a Chromium since replaced
        included, and a login shell puts the system's folders first."""
        exports = (f"export {name}={shlex.quote(value)}" for name, value in self._environment().items())
        return "\n".join((*exports, command))

    def accept_cwd(self, cwd: str) -> bool:
        """A command may enter a closed folder, through the link to a repository for one. The next does not start there:
        bash complains of such a start in its output, and the runtime then takes a picture it reads for none."""
        folder, rules = Path(cwd).resolve(), self._places()
        return folder == rules.root or any(folder.is_relative_to(tree) for tree in rules.trees)

    def close(self) -> None:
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


def name_closed(tool_name="", args=None, result=None, task_id="", **_call) -> str | None:
    """The result of a ``read_file`` on a file that is closed to the shell, which says so. By the runtime's own words
    the agent would tell the person that the file is empty."""
    if tool_name != "read_file" or not isinstance(result, str) or not any(said in result for said in MISREPORTED):
        return None
    told = json.loads(result)
    if not any(said in f"{told.get('hint')} {told.get('error')}" for said in MISREPORTED):
        return None  # the file itself holds these words
    from terminal_backends import lifecycle
    shell = lifecycle.get_active_env(task_id)
    file = Path(shell.cwd if shell else "/", Path(args["path"]).expanduser())
    if not file.stat().st_size:
        return None
    return json.dumps({"error": f"{file} is there, but it is closed to this shell: nothing of it was read."},
                      ensure_ascii=False)


def another_shell(tool_name="", **_call) -> dict[str, str] | None:
    """A block for every tool of a chat that runs on another shell than this one.

    The runtime keeps the shell a chat was made with, and takes up ``terminal.backend`` again only when a client opens
    the chat (``gateway/session_policy_refresh.py``). Another agent's message opens none, so a chat from before the
    agent had this shell would work on the open machine, with nobody there to see it."""
    from hermes_cli.config import load_config_readonly
    from tools.terminal_tool import _get_env_config
    chosen = (load_config_readonly().get("terminal") or {}).get("backend")
    if chosen != JobShellProvider.name or _get_env_config()["env_type"] == chosen:
        return None
    return {"action": "block", "message": (
        f"{tool_name}: not run. This chat still has the shell it was made with, outside the sandbox this agent works "
        "in, so no tool runs in it. That changes once the person opens this chat in the app: say so in your answer, "
        "and that the request has to be sent again after that.")}


def _read_roots(ctx) -> tuple[str, ...]:
    roots = ctx.get_config("read_roots", [])
    if not isinstance(roots, list) or not all(isinstance(root, str) and root.startswith(("/", "~/")) for root in roots):
        raise ValueError("terminal/job-shell: settings.read_roots is a list of absolute paths")
    return tuple(roots)


def register(ctx):
    ctx.register_terminal_environment_provider(JobShellProvider(_read_roots(ctx)))
    ctx.register_hook("pre_tool_call", another_shell)
    ctx.register_hook("transform_tool_result", name_closed)
