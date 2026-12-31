"""cron-manifests — the built-in ``cronjob_manage``, with its writes routed through ``cron.d/``.

Same name, same schema, same ``list`` and ``run``; ``create`` writes a manifest directory of the
profile and lets cron-sync make the job, ``update`` rewrites that manifest, ``remove`` deletes it
with its job, and a job tracked in a repository is refused. The body is ``manage.py`` beside this
file; the engine is ``scripts/cron-sync.py``. Contract: docs/ops/cron.md.

Needs ``plugins.entries."guards/cron-manifests".allow_tool_override: true`` in the profile's
config, or Hermes refuses the override and keeps its own tool. ``settings.person_only: true`` beside
it refuses to make or change a job in a turn another party or Hermes itself started: a job outlives
its turn, so an agent that answers teammates must not take one from them.
"""

from __future__ import annotations

import copy
import importlib.util
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
HERMES_ROOT = HERE.parents[2]  # plugins/guards/cron-manifests -> hermes/


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


manage = _load("hermes_cron_manifests_manage", HERE / "manage.py")
tool_preview = _load("hermes_tool_preview", HERMES_ROOT / "plugins" / "_shared" / "tool_preview.py")
human_gate = _load("hermes_human_gate", HERMES_ROOT / "plugins" / "_shared" / "human_gate.py")
# The turns Hermes starts by itself in an agent's own chat (another job's report, a /loop, a heartbeat), as the
# OpenCode guard tells them apart; its tests hold that reading to the gateway.
wakes = _load("hermes_opencode_tools_wakes", HERE.parent / "opencode-tools-guard" / "wakes.py")

TOOL = manage.TOOL
PLUGIN = "cron-manifests"
PERSON_ONLY = "person_only"

ADDENDUM = (
    "\n\nA job you create is kept as cron.d/<name>/ in this profile (job.yaml, and run.sh when it "
    "runs a script); `name` becomes that directory, so give one. A job tracked in a repository "
    "cannot be updated, paused or removed here — say so to the user; one made before manifests "
    "existed can be removed but not updated. A relative one-shot (`in 30m`) is stored as the "
    "instant it means. Model pins are never set from a chat. A new job or an update is saved at once, "
    "with no approval shown to the user first: make only what they asked for. A job without "
    "`enabled_toolsets` gets the cron platform's configured toolsets, never a read-only set.")


def schema():
    """The runtime's own schema, with `action` declared as choices (for the progress line) and
    the manifest contract appended to the description."""
    from tools.cronjob_tools import CRONJOB_SCHEMA
    built = copy.deepcopy(CRONJOB_SCHEMA)
    built["description"] = built["description"] + ADDENDUM
    built["parameters"]["properties"]["action"]["enum"] = list(manage.ACTIONS)
    return built


def _automatic_start() -> str | None:
    """What started the running turn when the person neither typed nor spoke the request, else None."""
    try:
        reason = human_gate.automatic_turn() or wakes.started_by_hermes()
    except Exception:  # noqa: BLE001 - fail closed: an accessor the runtime renamed raises
        return wakes.UNBOUND
    return None if reason == wakes.VOICE else reason


def cronjob_manage(args, *, person_only=False, **kwargs):
    from hermes_constants import get_hermes_home
    sync = manage.load_sync(HERMES_ROOT)
    automatic = _automatic_start() if person_only else None
    return manage.handle(args if isinstance(args, dict) else {}, get_hermes_home(), sync, automatic=automatic, **kwargs)


def _person_only(ctx) -> bool:
    """The profile's ``settings.person_only``; what is no boolean, or cannot be read, counts as on."""
    getter = getattr(ctx, "get_config", None)
    if getter is None:  # a context without settings: a test double, an older runtime
        return False
    try:
        value = getter(PERSON_ONLY, False)
    except Exception as exc:  # noqa: BLE001 - fail closed on any doubt
        value = type(exc).__name__
    if not isinstance(value, bool):
        logger.warning("%s: settings.%s is no boolean (%r); taken as on", PLUGIN, PERSON_ONLY, value)
        return True
    return value


def register(ctx):
    from tools.cronjob_tools import check_cronjob_requirements
    built = schema()
    person_only = _person_only(ctx)

    def handler(args, **kwargs):
        return cronjob_manage(args, person_only=person_only, **kwargs)

    ctx.register_tool(
        name=TOOL, toolset="cronjob", schema=built, handler=handler,
        check_fn=check_cronjob_requirements, description=built["description"], emoji="⏰", override=True,
    )
    tool_preview.enums(TOOL, built, "action")
