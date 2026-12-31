"""media-spend: spend money and send the person's files out only in a turn a person's request started.

Creator calls tools that cost money (``image_generate``, ``video_generate``, a fal ``sfx_generate`` or
``music_generate`` job) or that upload a recording to a remote model (``audio_analyze``, ``video_analyze``). Such
a call is made in a turn the person started in a conversation with it, or in a turn another agent's
``message_agent`` started: that request carries the cap the person approved in the asker's chat, and the agent's
prompt keeps the spend within it (the guard cannot read the cap). It is refused in a turn a group chat, a Kanban
run, a card's report, cron, a webhook or inbound A2A started, and where no person is present at all (what
``plugins/_shared/human_gate.py`` ``no_human`` names), since there nobody has approved this spend.

The hook decides per call whether it is a spend or an upload and checks only those:

- ``image_generate`` and ``video_generate`` always spend.
- ``sfx_generate`` and ``music_generate`` generate in jobs. A ``start`` spends when it asks for an engine that
  is not local (sfx: a non-empty ``engine`` that does not start with ``local:``; music: ``paid_approved`` is
  present, which only fal takes). A ``next`` spends unless the job's frozen engine, read from its
  ``state.json``, is local: a state that cannot be read as a regular file, parsed, or a ``job_dir`` that is
  missing or relative counts as a spend. ``resume`` never generates. Any other action counts as a spend.
- ``audio_analyze`` and ``video_analyze`` always upload.

A number a day can take the approval's place, each set by an integer of at least 1: ``pictures_per_day`` holds
``image_generate`` and ``clips_per_day`` ``video_generate``, whose results come out of a subscription, and
``listens_per_day`` holds ``audio_analyze`` and ``watches_per_day`` ``video_analyze``, a call of which costs about a
cent. The request is then the approval, and the call goes through in a turn the person,
``message_agent``, a group chat, a Kanban run, a card's report or a scheduled job started, with or without a person
present, until the local day's calls reach the number. Calls are counted before they run, in
``plugin-data/media-spend/`` under the agent's Hermes home. A setting that cannot be used blocks its own tool alone.

Free local work goes on in every turn. The guard registers no tool, so it has no progress line to preview.
It is enabled only by the team configs under ``hermes/agents/``. The hook never raises: where it cannot check
a spend or an upload, it blocks, and every other tool goes on.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import logging
import os
from pathlib import Path
import stat
import sys
from typing import NamedTuple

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


class Daily(NamedTuple):
    """What a number a day holds in place of an approval, with the words a refusal says it in."""
    setting: str
    counted_in: str  # the name of the day's count, beside its lock
    nothing: str     # what did not happen
    made: str        # what a call that runs does
    calls: str
    without: str     # the work that goes on


DAILY = {
    "image_generate": Daily("pictures_per_day", "pictures", "nothing was generated", "A picture is made",
                            "generations", "work that needs no generation"),
    "video_generate": Daily("clips_per_day", "clips", "nothing was generated", "A clip is made",
                            "clips", "work that needs no clip"),
    "audio_analyze": Daily("listens_per_day", "listens", "nothing was sent", "A recording is heard",
                           "listens", "work that needs no listen"),
    "video_analyze": Daily("watches_per_day", "watches", "nothing was sent", "A film is watched",
                           "watches", "work that needs no watch"),
}
UNUSABLE_LIMIT = 0  # stands for a setting that cannot be used
COUNT_FOLDER = Path("plugin-data", "media-spend")

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
daily_count = _load("hermes_daily_count", PLUGINS / "_shared" / "daily_count.py")

# The automatic doors that what a number a day holds may be asked through.
DAILY_DOORS = frozenset({human_gate.BOT_AUTHOR, human_gate.BOT_ROOM, human_gate.KANBAN, human_gate.KANBAN_WAKE,
                         human_gate.CRON})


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


def _count(name: str, limit: int, call_id: str) -> int | None:
    from hermes_constants import get_hermes_home
    return daily_count.add(Path(get_hermes_home()) / COUNT_FOLDER, name, limit, call_id)


def _check_daily(tool: str, limit: int, call_id: str):
    """A call that a number a day holds. No person has to be present, so ``no_human`` is not asked."""
    daily = DAILY[tool]
    if limit == UNUSABLE_LIMIT:
        return _block(f"{tool}: not run, because the media-spend setting {daily.setting} could not be read or is not an "
                      f"integer of at least 1.")
    reason = human_gate.automatic_turn(allow=DAILY_DOORS)
    if reason:
        return _block(f"{tool}: not run, so {daily.nothing}, because {reason}. {daily.made} only in a turn the person, "
                      f"another agent's request, a group chat, a Kanban run, a card's report or a scheduled job "
                      f"started; {daily.without} can go on.")
    used = _count(daily.counted_in, limit, call_id)
    if used is None:
        return None
    return _block(f"{tool}: not run, because {used} of today's {limit} {daily.calls} are used and the next ones "
                  f"open at midnight. Go on with {daily.without}, and say this in your answer.")


def _check(tool: str, args, limits: dict[str, int], call_id: str):
    if tool in limits:
        return _check_daily(tool, limits[tool], call_id)
    if not _spends(tool, args):
        return None
    reason = human_gate.no_human(allow={human_gate.BOT_AUTHOR})
    return _block(_refusal(tool, reason)) if reason else None


def _gate(limits: dict[str, int], tool_name="", args=None, session_id="", tool_call_id="", **kwargs):
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        return _check(tool, args, limits, daily_count.call_id(session_id, tool_call_id))
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("media-spend could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE) if tool in CHECKED else None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call with no number a day: a block for a spend or an upload in a turn no person started with this agent.
    Where the check itself fails, a spend or an upload is blocked and every other call goes on."""
    return _gate({}, tool_name, args, **kwargs)


def _read_limit(ctx, setting: str) -> int | None:
    """One number a day: None where the setting is absent, ``UNUSABLE_LIMIT`` where it cannot be used. It never raises,
    since a guard that fails to register would leave every spend unchecked."""
    get_config = getattr(ctx, "get_config", None)
    if get_config is None:
        return None
    try:
        value = get_config(setting, None)
    except Exception as exc:  # noqa: BLE001 - fail closed for this tool alone
        logger.warning("media-spend could not read %s: %s", setting, exc)
        return UNUSABLE_LIMIT
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    logger.warning("media-spend: %s must be an integer of at least 1", setting)
    return UNUSABLE_LIMIT


def register(ctx):
    found = {tool: _read_limit(ctx, daily.setting) for tool, daily in DAILY.items()}
    limits = {tool: limit for tool, limit in found.items() if limit is not None}
    ctx.register_hook("pre_tool_call", functools.partial(_gate, limits) if limits else gate)
