"""file-scope: keep the runtime's file tools inside the workspace.

For an agent that reads the open web, may schedule jobs of its own and answers with no person present: a file it
writes beside its scheduler could become a command, and a page could talk it into reading what is none of its
business. The hook judges the paths a call names (``plugins/_shared/file_targets.py``) against the workspace layout
(``plugins/_shared/workspace_layout.py``), compared without case, as macOS's file system does. A file the tool reaches
in a container or on a remote host is outside.

- ``write_file`` and ``patch`` act only below a job folder: ``<root>/.agent/<job>/``, or
  ``<root>/<area>/<Group>/.agent/<job>/`` for an area that is not sensitive. A write is judged where a link leads. A
  link itself is neither deleted nor moved: the runtime shows what a deleted one leads to, and a relative one leads
  elsewhere once it is moved.
- They also act below the folders of the running profile's own Hermes home that
  ``plugins.entries."guards/file-scope".settings.home_dirs`` names, in a turn the person started, and in no child:
  neither a turn another party started (``plugins/_shared/human_gate.py`` ``automatic_turn``) nor one Hermes started
  by itself (``guards/opencode-tools-guard/wakes.py``), and no ``delegate_task`` child (``child_refusal``). A value
  that cannot be used opens none.
- With ``plugins.entries."guards/file-scope".settings.children_only: true`` it judges only the ``write_file`` and
  ``patch`` calls of a ``delegate_task`` child (``child_refusal``, so a call that cannot be told apart is a child's).
  The agent's own calls, and a child's reads, go on unjudged: the rules below that are about them do not apply. A
  value that is no boolean, or a setting that cannot be read, leaves the guard in full.
- ``read_file`` and ``search_files`` read only in and below ``<root>/.agent``, the areas that are not sensitive and
  the running profile's own Hermes home (the runtime itself blocks the credential stores there). Each runs only on
  one path that exists, handed to the runtime as resolved: for a missing one a search splits the text into several
  paths and a read opens a differently spelled name, and a search anchors a relative path in another directory.
- The local ``images`` of a ``delegate_task`` call, which the runtime reads for the child, follow the rule of a read,
  and so does the local file a ``vision_analyze`` call names in ``image_url``. That one is taken only as an absolute
  name, since the runtime opens a relative one in the process's directory, and is handed over as resolved.
- No tool's ``path``, ``file_path`` or ``workdir`` names a place in a sensitive area, and a blocked call loses all
  three. The runtime adds the ``AGENTS.md`` of the folder such an argument names, and of those above it, to the
  call's result, to a blocked one as well.

What another tool reaches otherwise is not judged. The guard asks nobody and registers no tool. A call that names
neither a file nor a place goes on; one that does is blocked where it cannot be checked.
"""

from __future__ import annotations

from collections.abc import Mapping
import functools
import importlib.util
import json
import logging
import os
from pathlib import Path
import re
import sys

PLUGINS = Path(__file__).resolve().parents[2]

# The arguments the runtime takes, whatever the tool, for a place the agent works in
# (``agent/subdirectory_hints.py`` ``_PATH_ARG_KEYS``).
PLACE_ARGS = ("path", "file_path", "workdir")

DELEGATE_TOOL = "delegate_task"
# How an image that is no local file starts (``agent/subagents/child_run.py`` ``_is_image_url``).
IMAGE_URLS = ("http://", "https://", "data:image/")

VISION_TOOL = "vision_analyze"
IMAGE_ARG = "image_url"
# How its image that is no local file starts, and what the runtime takes off one that is, in any case of the letters
# (``tools/image_source.py`` ``resolve_image_source``).
VISION_URLS = ("http://", "https://", "data:")
FILE_URL = "file://"

UNCHECKED_MESSAGE = "The file-scope guard could not check this call, so it was not run."

CHILDREN_ONLY = "children_only"
# Who a refusal speaks of. Under ``children_only`` the agent itself is not held to what it says.
AGENT = "this agent"
HELPER = "a helper"
HOME_DIRS = "home_dirs"
HOME_DIR_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
# Folders of a Hermes home that Hermes or a plugin reads as code, configuration, credentials or state of its own.
RESERVED_HOME_DIRS = frozenset({
    "agent-hooks", "applications", "assets", "attachments", "audio_cache", "backups", "bin", "bot-desktop",
    "browser-profile", "cache", "checkpoints", "chrome-debug", "cron", "dashboard-themes", "desktop-plugins",
    "desktop-ssh", "disk-cleanup", "environments", "gateway", "gateway-service", "hermes-agent", "home", "hooks",
    "image_cache", "images", "installs", "kanban", "local", "locks", "logs", "lsp", "mcp-tokens", "memories",
    "moa-traces", "models", "node", "pairing", "pastes", "pending", "pets", "photon", "platforms", "plugin-data",
    "plugin-update-checks", "plugins", "profiles", "proxy", "runtime", "runtimes", "sandboxes", "scripts",
    "session-exports", "sessions", "shared", "skill-bundles", "skills", "skins", "source-checks", "spawn-trees",
    "state", "subagents", "telemetry", "terminal-sessions", "tools", "vault", "web3-wallet", "webapp", "weixin",
    "whatsapp",
})

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


file_targets = _load("hermes_file_targets", PLUGINS / "_shared" / "file_targets.py")
workspace_layout = _load("hermes_workspace_layout", PLUGINS / "_shared" / "workspace_layout.py")
human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
# The turns Hermes starts by itself in an agent's own chat (another job's report, a /loop, a heartbeat), as the
# OpenCode guard tells them apart; its tests hold that reading to the gateway.
wakes = _load("hermes_opencode_tools_wakes", PLUGINS / "guards" / "opencode-tools-guard" / "wakes.py")

FILE_TOOLS = file_targets.WRITE_TOOLS | file_targets.READ_TOOLS
JOB_DIR = workspace_layout.JOB_DIR


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _below(path: Path, base: Path) -> tuple[str, ...] | None:
    """The parts of ``path`` under ``base``, case folded (none for ``base`` itself), or None outside it."""
    parts = tuple(part.casefold() for part in path.parts)
    prefix = tuple(part.casefold() for part in base.parts)
    return parts[len(prefix):] if parts[:len(prefix)] == prefix else None


def _readable(path: Path, root: Path, areas: list[Path]) -> bool:
    from hermes_constants import get_hermes_home
    bases = (root / JOB_DIR, *areas, get_hermes_home().resolve())
    return any(_below(path, base) is not None for base in bases)


def _allowed(tool: str, target, layout, root: Path, areas: list[Path]) -> bool:
    # ``file_targets`` gives no path for a file the tool reaches in a container or on a remote host: it is outside.
    if target.path is None:
        return False
    if tool in file_targets.WRITE_TOOLS:
        return layout.in_job_folder(target.path)
    return _readable(target.path, root, areas)


def _home() -> Path:
    from hermes_constants import get_hermes_home
    return get_hermes_home().resolve()


def _in_home_dir(path: Path | None, home_dirs: tuple[str, ...]) -> bool:
    """Whether a resolved path lies below one of the open folders of the running profile's home."""
    if path is None or not home_dirs:
        return False
    rest = _below(path, _home())
    return rest is not None and len(rest) > 1 and rest[0] in home_dirs


def _read_places(root: Path, areas: list[Path]) -> str:
    return ", ".join(map(str, (root / JOB_DIR, *areas)))


def _outside_refusal(tool: str, path: str, root: Path, areas: list[Path], home_dirs: tuple[str, ...] = (),
                     subject: str = AGENT) -> str:
    if tool not in file_targets.WRITE_TOOLS:
        return (f"{tool}: not run. This agent reads files only in {_read_places(root, areas)} and its own Hermes "
                f"home, and {path} is outside them.")
    in_groups = f" or <Group>/{JOB_DIR}/<YYYYMMDD>-<job>/ under {', '.join(map(str, areas))}" if areas else ""
    opened = ", ".join(f"{_home() / name}/" for name in home_dirs)
    # A home folder opens in no child, so the sentence on it is not true for a helper.
    in_home = (f" It also writes below {opened} in a turn the person started."
               if home_dirs and subject != HELPER else "")
    return (f"{tool}: not run. {subject.capitalize()} writes files only in a job folder, "
            f"{root}/{JOB_DIR}/<YYYYMMDD>-<job>/"
            f"{in_groups}, and {path} is outside one.{in_home} Save it in a job folder and say where in your reply.")


def _automatic_refusal(tool: str, path: str, reason: str) -> str:
    return (f"{tool}: not run. {path} is in a folder of this agent's Hermes home whose files change only in a turn the "
            f"person started, and {reason}.")


def _home_write_refusal(tool: str, path: str) -> str | None:
    """Why a write below an open home folder is not run, or None in a turn the person started and in no child. The turn
    is read as ``guards/cron-manifests`` reads it for ``person_only``, where a spoken request is the person's."""
    try:
        reason = human_gate.automatic_turn() or wakes.started_by_hermes()
    except Exception:  # noqa: BLE001 - fail closed: an accessor the runtime renamed raises
        reason = wakes.UNBOUND
    if reason and reason != wakes.VOICE:
        return _automatic_refusal(tool, path, reason)
    return human_gate.child_refusal(tool)


def _missing_refusal(tool: str, path, root: Path, areas: list[Path]) -> str:
    return (f"{tool}: not run. {path} does not exist. Give one existing path in {_read_places(root, areas)} or this "
            f"agent's own Hermes home.")


def _hand_over(tool: str, args, targets, root: Path, areas: list[Path]):
    """The directive for a read whose path is allowed: the one existing path, as it was resolved, or a refusal. For
    ``vision_analyze`` that is a file: the runtime opens a sibling spelled alike where it is given anything else, or a
    name that ends in a blank, which it takes off."""
    argument, exists = (IMAGE_ARG, Path.is_file) if tool == VISION_TOOL else ("path", Path.exists)
    if len(targets) == 1 and exists(targets[0].path):
        path = str(targets[0].path)
        if tool == VISION_TOOL and path != path.strip():
            return _block(f"{tool}: not run. The name of {targets[0].text} ends in a blank, and {tool} would open "
                          f"another file.")
        return {"action": "modify", "args": {argument: path}}
    # A missing, null or non-text path, or no local image: the runtime refuses it or opens no file.
    if tool in ("read_file", VISION_TOOL) and not targets:
        return None
    return _block(_missing_refusal(tool, targets[0].text if targets else args.get("path"), root, areas))


def _place_texts(args: Mapping) -> list[str]:
    """What a call of any tool names as its place, as written and without the blanks around it: the scheduler takes
    them off, and the reading of the ``AGENTS.md`` does not."""
    texts = [text for name in PLACE_ARGS if isinstance(text := args.get(name), str) and text.strip()]
    return [spelling for text in texts for spelling in dict.fromkeys((text.strip(), text))]


def _decoded(value):
    """``value``, or what it holds where it is JSON text: the runtime takes a list or an object as text too."""
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except ValueError:
        return value


def _entries(value) -> list:
    """The entries of a list argument in every shape the runtime makes one of (``tools/arg_coercion.py``)."""
    value = _decoded(value)
    return [_decoded(entry) for entry in (value if isinstance(value, list) else [value])]


def _local_images(tool: str, args: Mapping) -> list[str]:
    """The local files among the images a call has the runtime open: a delegation's own and each task's, or the one of
    ``vision_analyze``."""
    if tool == DELEGATE_TOOL:
        holders = [args, *(task for task in _entries(args.get("tasks")) if isinstance(task, Mapping))]
        images, urls = [image for holder in holders for image in _entries(holder.get("images"))], IMAGE_URLS
    elif tool == VISION_TOOL:
        images, urls = [args.get(IMAGE_ARG)], VISION_URLS
    else:
        return []
    return [image.strip() for image in images
            if isinstance(image, str) and image.strip() and not image.strip().startswith(urls)]


def _targets(tool: str, args: Mapping, task_id) -> list:
    """What a call reads or writes: ``file_targets``' answer, and for ``vision_analyze`` its local image, in the
    spelling the disk has (macOS puts a space of its own into a screenshot's name, and a model types a plain one). A
    name that is not absolute, another ``scheme://`` text included, gets no path and so counts as outside."""
    if tool != VISION_TOOL:
        return file_targets.targets(tool, args, task_id)
    if not _local_images(tool, args):
        return []
    text = args[IMAGE_ARG]
    image = text.strip()
    if image.lower().startswith(FILE_URL):
        image = image[len(FILE_URL):]
    image = os.path.expanduser(image)
    if not os.path.isabs(image):
        return [file_targets.Target(text, None)]
    from tools.image_source import local_source_spelling
    return [file_targets.Target(text, file_targets.targets("read_file", {"path": local_source_spelling(image)},
                                                           task_id)[0].path)]


def _names_a_file_or_place(tool: str, args: Mapping) -> bool:
    return bool(tool in FILE_TOOLS or _place_texts(args) or _local_images(tool, args))


def _check(tool: str, args: Mapping, task_id, home_dirs: tuple[str, ...], subject: str):
    layout = workspace_layout.load()
    root = layout.root.resolve()
    areas = [root / area.name for area in layout.areas if not area.sensitive]
    sensitive = [root / area.name for area in layout.areas if area.sensitive]
    try:
        targets = _targets(tool, args, task_id)
    except file_targets.UnclearHeader as exc:
        return _block(f"{tool}: not run. {exc}")
    for target in targets:
        if not _allowed(tool, target, layout, root, areas):
            if tool not in file_targets.WRITE_TOOLS or not _in_home_dir(target.path, home_dirs):
                return _block(_outside_refusal(tool, target.text, root, areas, home_dirs, subject))
            if refused := _home_write_refusal(tool, target.text):
                return _block(refused)
        if target.path.is_symlink():  # a write's path is resolved: only a delete and a move keep the link
            return _block(f"{tool}: not run. {target.text} is a link, which {subject} neither deletes nor moves.")
    for image in _local_images(tool, args) if tool == DELEGATE_TOOL else []:
        path = Path(image)  # opened as written: neither ``~`` nor the task's directory is put in front
        if not path.is_absolute() or not _readable(path.resolve(), root, areas):
            return _block(_outside_refusal(tool, image, root, areas))
    for text in _place_texts(args):
        for place in file_targets.targets("read_file", {"path": text}, task_id):
            if place.path is not None and any(_below(place.path, area) is not None for area in sensitive):
                closed = "where a helper writes nothing" if subject == HELPER else "which this agent does not enter"
                return _block(f"{tool}: not run. {text} is in a sensitive area, {closed}.")
    reads = tool in file_targets.READ_TOOLS or tool == VISION_TOOL
    return _hand_over(tool, args, targets, root, areas) if reads else None


def gate(tool_name="", args=None, task_id=None, *, home_dirs=(), children_only=False, **kwargs):
    """pre_tool_call: a block for a call that reaches outside its place or cannot be checked, and for a read the
    resolved path instead of the one given. ``children_only`` leaves every call but a child's write unjudged."""
    tool = tool_name if isinstance(tool_name, str) else ""
    if not isinstance(args, Mapping) or not _names_a_file_or_place(tool, args):
        return None
    if children_only and (tool not in file_targets.WRITE_TOOLS or human_gate.child_refusal(tool) is None):
        return None
    try:
        return _check(tool, args, task_id, home_dirs, HELPER if children_only else AGENT)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("file-scope could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE)


def withhold(tool_name="", args=None, task_id=None, *, home_dirs=(), children_only=False, **kwargs):
    """pre_tool_call: empties the place arguments of a call that ``gate`` blocks. The runtime applies a hook's change
    to a blocked call too, when that hook comes before the block, and then finds no folder to add to the result."""
    verdict = gate(tool_name, args, task_id, home_dirs=home_dirs, children_only=children_only)
    if not verdict or verdict["action"] != "block":
        return None
    return {"action": "modify", "args": {name: "" for name in PLACE_ARGS if name in args}}


def _read_home_dirs(ctx) -> tuple[str, ...]:
    """The folders ``settings.home_dirs`` opens: none where it is absent or cannot be used. It never raises, since a
    guard that fails to register would leave every call unchecked."""
    get_config = getattr(ctx, "get_config", None)
    if get_config is None:
        return ()
    try:
        value = get_config(HOME_DIRS, None)
    except Exception as exc:  # noqa: BLE001 - fail closed on any doubt
        logger.warning("file-scope could not read settings.%s, so no home folder is open: %s", HOME_DIRS, exc)
        return ()
    if value is None:
        return ()
    if isinstance(value, list) and all(
            isinstance(name, str) and HOME_DIR_NAME.fullmatch(name) and name not in RESERVED_HOME_DIRS
            for name in value):
        return tuple(value)
    logger.warning("file-scope: settings.%s must be a list of folder names that Hermes does not use itself, not %r, "
                   "so no home folder is open", HOME_DIRS, value)
    return ()


def _read_children_only(ctx) -> bool:
    """``settings.children_only``: off where it is absent or cannot be used, which leaves the guard in full. It never
    raises, as ``_read_home_dirs``."""
    get_config = getattr(ctx, "get_config", None)
    if get_config is None:
        return False
    try:
        value = get_config(CHILDREN_ONLY, None)
    except Exception as exc:  # noqa: BLE001 - fail closed on any doubt
        logger.warning("file-scope could not read settings.%s, so it judges every call: %s", CHILDREN_ONLY, exc)
        return False
    if value is None or isinstance(value, bool):
        return bool(value)
    logger.warning("file-scope: settings.%s must be true or false, not %r, so it judges every call",
                   CHILDREN_ONLY, value)
    return False


def register(ctx):
    home_dirs = _read_home_dirs(ctx)
    settings = {"home_dirs": home_dirs} if home_dirs else {}
    if _read_children_only(ctx):
        settings["children_only"] = True
    for hook in (withhold, gate):
        ctx.register_hook("pre_tool_call", functools.partial(hook, **settings) if settings else hook)
