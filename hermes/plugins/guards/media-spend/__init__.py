"""media-spend: spend money and send the person's files out only in a turn a person's request started.

The media agents (audio-creator, image-creator, video-creator) call tools that cost money (``image_generate``,
``video_generate``, a fal ``sfx_generate`` or ``music_generate`` job) or that upload a recording to a remote
model (``audio_analyze``, ``video_analyze``). Such a call is made in a turn the person started in a
conversation with that agent, or in a turn another agent's ``message_agent`` started: that request carries
the cap the person approved in the asker's chat, and the agent's prompt keeps the spend within it (the
guard cannot read the cap). It is refused in a turn a group chat, a Kanban run, cron, a webhook or inbound
A2A started, and where no person is present at all (what ``plugins/_shared/human_gate.py`` ``no_human``
names), since there nobody has approved this spend.

The hook decides per call whether it is a spend or an upload and checks only those:

- ``image_generate`` and ``video_generate`` always spend.
- ``sfx_generate`` and ``music_generate`` generate in jobs. A ``start`` spends when it asks for an engine that
  is not local (sfx: a non-empty ``engine`` that does not start with ``local:``; music: ``paid_approved`` is
  present, which only fal takes). A ``next`` spends unless the job's frozen engine, read from its
  ``state.json``, is local: a state that cannot be read as a regular file, parsed, or a ``job_dir`` that is
  missing or relative counts as a spend. ``resume`` never generates. Any other action counts as a spend.
- ``audio_analyze`` and ``video_analyze`` always upload.

Free local work goes on in every turn. The guard registers no tool, so it has no progress line to preview.
It is enabled only by the team configs under ``hermes/agents/``. The hook never raises: where it cannot check
a spend or an upload, it blocks, and every other tool goes on.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
from pathlib import Path
import stat
import sys

PLUGINS = Path(__file__).resolve().parents[2]

SPENDS = frozenset({"image_generate", "video_generate"})
UPLOADS = frozenset({"audio_analyze", "video_analyze"})

# The job tools: where each keeps the engine in its job directory's state file.
STATE_FILE = "state.json"
STATE_ENGINE_KEYS = {
    "sfx_generate": ("engine",),
    "music_generate": ("frozen", "settings", "engine"),
}
LOCAL_PREFIX = "local:"
MAX_STATE_BYTES = 1024 * 1024

CHECKED = SPENDS | UPLOADS | frozenset(STATE_ENGINE_KEYS)

UNCHECKED_MESSAGE = "The media-spend guard could not check this call, so it was not run."

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")


def _agent() -> str:
    """How to name the agent that is running: "the <profile> agent", or "this agent" when that cannot be read."""
    try:
        from hermes_cli.profiles import get_active_profile_name
        name = get_active_profile_name()
    except Exception:  # noqa: BLE001 - the wording is never worth failing the refusal
        name = None
    return f"the {name} agent" if isinstance(name, str) and name else "this agent"


def _refusal(tool: str, reason: str) -> str:
    agent = _agent()
    return (f"{tool}: not run, so nothing was generated or sent, because {reason}. A generation that costs money "
            f"or an upload of the person's file runs only in a turn the person started in a conversation with "
            f"{agent} or another agent's request carrying the person's approval; free local work can go on. Ask "
            f"the person to make this request in their own chat with {agent}.")


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _read_state(job_dir) -> dict | None:
    """The job's ``state.json`` as a mapping, or None when it is not a plain regular file of JSON (a
    symlink is not followed). ``job_dir`` must be an absolute path."""
    if not isinstance(job_dir, str) or not os.path.isabs(job_dir):
        return None
    try:
        fd = os.open(Path(job_dir) / STATE_FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_STATE_BYTES:
                return None
            state = json.loads(stream.read(MAX_STATE_BYTES + 1))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) else None


def _local_job(tool: str, job_dir) -> bool:
    """Whether the job's frozen engine, read from its state file, is a local one."""
    value = _read_state(job_dir)
    for key in STATE_ENGINE_KEYS[tool]:
        value = value.get(key) if isinstance(value, dict) else None
    return isinstance(value, str) and value.startswith(LOCAL_PREFIX)


def _start_spends(tool: str, args: dict) -> bool:
    if tool == "music_generate":
        return "paid_approved" in args
    engine = args.get("engine")
    return isinstance(engine, str) and bool(engine) and not engine.startswith(LOCAL_PREFIX)


def _job_spends(tool: str, args: dict) -> bool:
    action = args.get("action")
    if action == "resume":
        return False
    if action == "start":
        return _start_spends(tool, args)
    if action == "next":
        return not _local_job(tool, args.get("job_dir"))
    return True


def _spends(tool: str, args) -> bool:
    """Whether this call spends money or uploads the person's file."""
    if tool in SPENDS or tool in UPLOADS:
        return True
    if tool in STATE_ENGINE_KEYS:
        return _job_spends(tool, args if isinstance(args, dict) else {})
    return False


def _check(tool: str, args):
    if not _spends(tool, args):
        return None
    reason = human_gate.no_human(allow={human_gate.BOT_AUTHOR})
    return _block(_refusal(tool, reason)) if reason else None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for a spend or an upload in a turn no person started with this agent. Where the
    check itself fails, a spend or an upload is blocked and every other call goes on."""
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        return _check(tool, args)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("media-spend could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE) if tool in CHECKED else None


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
