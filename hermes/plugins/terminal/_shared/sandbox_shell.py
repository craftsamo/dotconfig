"""What the shells held by macOS's sandbox have in common beside their rules (``sandbox_rules.py``): where an agent's
home keeps what a chat is given, the browser that draws a page, how a file closed to the shell is told from an empty
one, and the stop for a chat that still has another shell.

``bin/`` holds the programs each puts on its ``PATH``: ``render-page`` draws a page as a PNG, ``rg`` passes over what is
closed, and ``mktemp`` makes its file where the shell may write.
"""

from __future__ import annotations

from collections.abc import Callable
import importlib.util
import json
from pathlib import Path
import re
import sys


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


own_processes = _load("hermes_own_processes", Path(__file__).resolve().parent / "own_processes.py")

BIN = Path(__file__).resolve().parent / "bin"

# Where an agent's home keeps what a chat is given and what a tool makes: each way in has its own place for a picture,
# an older home one for sound and video, and the ``youtube`` tool one for what it brings.
HOME_CACHES = ("cache", "image_cache", "audio_cache", "video_cache", "images", "attachments", "youtube-downloads")
CHROMIUM_CACHE = "~/Library/Caches/ms-playwright"
CHROMIUM = "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"

# How the runtime's ``read_file`` reports a file that the shell may not open: as empty, or as a shell that is down.
MISREPORTED = ("File is empty (0 bytes).", "Terminal environment unavailable: could not stat")

# A command that begins by ending processes it names by number, as the runtime does with one in the background. By
# signal 0 a command only asks whether one is there.
_KILL = re.compile(r"\s*kill(?!\s+-0\s)(?:\s+-(?:[A-Z]+|\d+))?(?:\s+--)?(?P<targets>(?:\s+-?\d+)+)(?=\s|;|&|$)")
# What bash's ``kill`` and the system's say of a process that the command may not end.
_NOT_ENDED = re.compile(r"kill: \(?(\d+)\)?[ :-]+Operation not permitted")
KILL_FIRST = ("What an earlier command of yours left running ends with a command that begins with the kill: `kill {}`. "
              "Any other process is not yours to end.")


def chromium() -> Path | None:
    """The newest headless Chromium that Playwright installed: a full browser does not start without a screen."""
    def revision(path: Path) -> int:
        number = path.relative_to(cache).parts[0].rpartition("-")[2]
        return int(number) if number.isdigit() else 0
    cache = Path(CHROMIUM_CACHE).expanduser()
    return max((path for path in cache.glob(CHROMIUM) if path.is_file()), key=revision, default=None)


def end_named(command: str, mark: str) -> None:
    """End the shell's processes that ``command`` begins by killing, which it may not do itself."""
    if asked := _KILL.match(command):
        own_processes.end(mark, tuple(map(int, asked["targets"].split())))


def explain_kill(tool_name="", args=None, result=None, **_call) -> str | None:
    """The result of a command that could not end a process, with the one that can (``end_named``). Without that word
    the agent takes what it left running for out of its reach, and asks the person to end it."""
    if tool_name != "terminal" or not isinstance(result, str) or "kill: " not in result:
        return None
    told = json.loads(result)
    if not (named := _NOT_ENDED.findall(told.get("output") or "")):
        return None
    told["output"] += f"\n[{KILL_FIRST.format(' '.join(dict.fromkeys(named)))}]"
    return json.dumps(told, ensure_ascii=False)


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


def another_shell(backend: str) -> Callable[..., dict[str, str] | None]:
    """A hook that blocks every tool of a chat that runs on another shell than ``backend``.

    The runtime keeps the shell a chat was made with, and takes up ``terminal.backend`` again only when a client opens
    the chat (``gateway/session_policy_refresh.py``). Another agent's message opens none, so a chat from before the
    agent had this shell would work on the open machine, with nobody there to see it."""
    def hook(tool_name="", **_call) -> dict[str, str] | None:
        from hermes_cli.config import load_config_readonly
        from tools.terminal_tool import _get_env_config
        chosen = (load_config_readonly().get("terminal") or {}).get("backend")
        if chosen != backend or _get_env_config()["env_type"] == chosen:
            return None
        return {"action": "block", "message": (
            f"{tool_name}: not run. This chat still has the shell it was made with, outside the sandbox this agent "
            "works in, so no tool runs in it. That changes once the person opens this chat in the app: say so in your "
            "answer, and that the request has to be sent again after that.")}
    return hook


def absolute_paths(ctx, plugin: str, setting: str) -> tuple[str, ...]:
    """The setting that names folders, each from ``/`` or ``~/``; none where it is absent."""
    paths = ctx.get_config(setting, [])
    if not isinstance(paths, list) or not all(isinstance(path, str) and path.startswith(("/", "~/")) for path in paths):
        raise ValueError(f"{plugin}: settings.{setting} is a list of absolute paths")
    return tuple(paths)
