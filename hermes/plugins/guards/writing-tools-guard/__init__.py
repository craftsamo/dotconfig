"""writing-tools-guard: what the third-party ``writing-tools`` plugin leaves to Hermes.

``writing-tools`` (installed outside this repo, at ``~/.hermes/plugins/writing-tools``) registers the
``writing_*`` tools that inspect Japanese prose. Its reads take a manuscript as an argument (``text``,
``original``); its writes (``writing_grant_create``, ``writing_grant_revoke``) change the local disk only.
Its own ``pre_tool_call`` hook answers ``approve`` (its own card) for those writes and leaves "is a person
there to answer the card" to Hermes, which approves a card unasked under YOLO, ``approvals.mode: off``, cron
and ``hermes -z``. This plugin stays separate so that a plugin update never touches the policy, and it adds
what that plugin does not do:

- a ``writing-tools`` write is refused where nobody can answer a card (``human_gate``) and to an inbound A2A
  request; the reads stay open to both (a profile's ``platform_toolsets`` decide whether a specialist serves
  them over A2A). The reads are named one by one, and any other ``writing_*`` tool counts as a write, so a
  tool the plugin adds later fails closed.
- the progress line shows only the operation: the package registers no preview, so Hermes would print the
  first argument named ``text`` (the manuscript) into the chat. Each read shows its ``method`` choice and each
  write a fixed label (``plugins/_shared/tool_preview.py``).

``writing-tools`` reaches no account or network service, so the terminal and file tools need no bypass rules
here. Hermes collects every plugin's ``pre_tool_call`` result and a valid ``block`` from any of them wins over
any ``approve``, with no card shown, so this guard needs no card of its own. The hook never raises: where it
cannot check a ``writing-tools`` write, it blocks.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]
PREFIX = "writing_"
READS = frozenset({"writing_text_read", "writing_grant_read"})

# Progress lines: the declared choices of a tool's `method`, and a fixed label for each other tool.
METHODS = {
    "writing_text_read": ("inspect", "compare"),
    "writing_grant_read": ("list", "log"),
}
LABELS = {
    "writing_grant_create": "grant",
    "writing_grant_revoke": "revoke grant",
}

UNCHECKED_MESSAGE = "The writing-tools guard could not check this call, so it was not run."

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
tool_preview = _load("hermes_tool_preview", PLUGINS / "_shared" / "tool_preview.py")


def _inbound_peer() -> bool:
    """A peer agent's A2A request never writes on the user's machine through writing-tools."""
    try:
        from gateway.session_context import get_session_env
    except Exception:
        return False
    return "a2a" in (get_session_env("HERMES_SESSION_PLATFORM", ""), get_session_env("HERMES_SESSION_SOURCE", ""))


def _is_write(tool: str) -> bool:
    """A writing-tools tool that is not a named read: any ``writing_*`` tool bar the reads."""
    return tool.startswith(PREFIX) and tool not in READS


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _check(tool: str):
    if not _is_write(tool):
        return None
    if _inbound_peer():
        return _block(f"{tool} is not available to inbound A2A requests")
    reason = human_gate.no_human()
    if reason:
        return _block(human_gate.refusal(tool, reason))
    return None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for a writing-tools write nobody can answer and for a write of an inbound A2A
    request. Where the check itself fails, a write is blocked and every other call goes on."""
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        return _check(tool)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("writing-tools-guard could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE) if _is_write(tool) else None


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
    for tool, methods in METHODS.items():
        schema = {
            "name": tool,
            "parameters": {
                "type": "object",
                "properties": {"method": {"type": "string", "enum": list(methods)}},
            },
        }
        tool_preview.enums(tool, schema, "method")
    for tool, label in LABELS.items():
        tool_preview.fixed(tool, label)
