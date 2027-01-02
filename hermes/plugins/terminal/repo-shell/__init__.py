"""repo-shell: the workplace of an agent that develops in repositories, inside macOS's own sandbox.

An agent that changes code has to run it: the checks, the build, the install steps of a hundred packages. Its requests
come from a teammate, a group chat, a schedule, a Kanban run and a card's report as well as from the person, with nobody
there to read a command, and a card that shows ``pnpm test`` says nothing of what runs. So macOS holds every command,
the same on every way in, and none needs an approval (``shell.py``, ``seatbelt.py``):

- It reads the person's checkouts, their workspace outside its sensitive areas and what a chat was given, without the
  files that hold a secret by their name. It has the person's tools and a home folder of its own, with none of their
  settings, logins or keys.
- It writes in its own copies of repositories, in the workspace's job folders, its home and its scratch folder.
- It reaches no network. One that begins with ``online`` reaches the hosts that packages come from, through a proxy that
  knows them (``proxy.py``), and then reads only the folder it works in, since what it installs may send what it reads.
  On this machine a command reaches the servers it started itself, and no other program's.

What goes in and out has a tool each (``tools.py``). ``repository_open`` brings a copy of a repository from GitHub.
``repository_deliver`` sends a copy's branch back with its pull request: on the person's own repositories without a
card, a number of times a day, and behind one on any other. ``run_outside`` runs one command outside the sandbox on the
person's card. Git never runs outside the sandbox in a copy; a bare repository between it and GitHub does that part
(``gate.py``).

The runtime's file tools go through the same shell, and so do the pictures a model is shown. Select it with
``terminal.backend: repo_shell``; the settings are ``Settings`` in ``places.py``. Where it cannot run there is no
terminal, never an open one, and a chat that still has another shell runs no tool.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


HERE = Path(__file__).resolve().parent
tools = _load("hermes_repo_shell_tools", HERE / "tools.py")
shell, places = tools.shell, tools.places
sandbox_shell = shell.sandbox_shell
tool_preview = _load("hermes_tool_preview", HERE.parents[1] / "_shared" / "tool_preview.py")

PLUGIN_KEY = "terminal/repo-shell"
SOURCE_ROOTS = ("~/ghq", "~/Worktrees")


def _names(ctx, setting: str) -> frozenset[str]:
    names = ctx.get_config(setting, [])
    if not isinstance(names, list) or not all(isinstance(name, str) and name for name in names):
        raise ValueError(f"{PLUGIN_KEY}: settings.{setting} is a list of names")
    return frozenset(name.lower() for name in names)


def settings_of(ctx) -> places.Settings:
    """The agent's settings. One that cannot be used raises, and the agent then has no shell."""
    [copies] = _folders(ctx, "copies") or (Path.home() / "Worktrees" / ctx.profile_name,)
    a_day = ctx.get_config("deliveries_per_day", 0)
    if not isinstance(a_day, int) or isinstance(a_day, bool) or a_day < 0:
        raise ValueError(f"{PLUGIN_KEY}: settings.deliveries_per_day is a whole number")
    checks = ctx.get_config("checks", {})
    if not isinstance(checks, dict) or not all(isinstance(part, str) for pair in checks.items() for part in pair):
        raise ValueError(f"{PLUGIN_KEY}: settings.checks names a program for a repository")
    return places.Settings(
        copies=copies,
        source_roots=_folders(ctx, "source_roots") or tuple(Path(root).expanduser() for root in SOURCE_ROOTS),
        tool_roots=_folders(ctx, "tool_roots"), hosts=shell.proxy.PACKAGE_HOSTS | _names(ctx, "hosts"),
        owners=_names(ctx, "owners"), deliveries_per_day=a_day,
        checks={name.lower(): str(Path(program).expanduser()) for name, program in checks.items()})


def _folders(ctx, setting: str) -> tuple[Path, ...]:
    return tuple(Path(folder).expanduser() for folder in sandbox_shell.absolute_paths(ctx, PLUGIN_KEY, setting))


def register(ctx) -> None:
    settings = settings_of(ctx)
    doors = tools.Doors(settings)
    ctx.register_terminal_environment_provider(shell.RepoShellProvider(settings))
    for schema, act, emoji, preview in ((tools.OPEN_SCHEMA, doors.open, "📂", "a copy to work in"),
                                        (tools.DELIVER_SCHEMA, doors.deliver, "📮", "a branch and its pull request"),
                                        (tools.OUTSIDE_SCHEMA, doors.outside, "🚪", "one command, on your card")):
        name = schema["name"]
        ctx.register_tool(name=name, toolset=tools.TOOLSET, schema=schema, handler=tools.handler(name, act),
                          description=schema["description"], emoji=emoji)
        tool_preview.fixed(name, preview)
    ctx.register_hook("pre_tool_call", sandbox_shell.another_shell(shell.RepoShellProvider.name))
    ctx.register_hook("pre_tool_call", doors.ask)
    ctx.register_hook("transform_tool_result", sandbox_shell.name_closed)
    ctx.register_hook("transform_tool_result", shell.explain_closed)
    ctx.register_hook("transform_tool_result", sandbox_shell.explain_kill)
