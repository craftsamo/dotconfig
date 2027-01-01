"""wakes: which turns of the agent's own chat neither the person typed nor a run's own notice started.

``human_gate`` names the doors another party opens (a teammate's request, a group chat, a Kanban or cron run, a
webhook). Hermes also starts turns in the agent's own chat: a cron report delivered into the Bot Chat, ``/loop``,
a ``/goal`` continuation, a heartbeat, a Kanban event, a background process's notification (which is also how a
teammate's reply to ``message_agent`` arrives) and a delegation's result. A client also sends prompts it does not
show, and spoken requests, which arrive as a transcript or as the voice model's restatement. An approval kept in
``command_allowlist`` would answer a write there with nobody asked, so ``started_by_hermes`` names them.

What the runtime put on the running turn decides, and nothing is remembered between turns: the event's
``turn_origin()``, whether it was admitted as ``internal`` (a producer's, never typed input), its ``message_id``,
which for a producer is the admission's identity (a JSON list that starts with the producer's name, or
``bot:<id>`` for a Bot Chat delivery), and what the client marked the submission with. A turn nothing ties to a
submission is refused. The one producer that passes is ``opencode-tools`` itself: its notice says a run stopped,
and the guard lets a run start only where the person asked for it or kept an answer for it.

Known limit: some prompts sent without the person typing them pass as typed, since nothing on their turn marks
them: a terminal client's own (the client marks it, and the gateway keeps the mark from the turn), some scheduled
commands in a messaging chat, the first turn of a goal among them, and a desktop plugin's. A dashboard in its
legacy mode, which runs chats without the gateway, marks no turn at all.
"""

from __future__ import annotations

import json
import sys

MANAGED_CHILD = "agent.managed_worker"      # the module a session's child process runs
NOTICE_PLUGIN = "opencode-tools"
PLUGIN_PRODUCER = "plugin"
BOT_CHAT_PREFIX = "bot:"
LIVE_VOICE = "voice-live"                   # the surface of a task live voice hands over
VOICE_FLAGS = ("voice_turn", "voice_aside")  # a turn of voice mode, and words said to a voice chat

# ``MessageEvent.turn_origin()``: the producers the runtime names itself.
ORIGINS = {
    "process_notification":
        "a background process's notification, which is also how a teammate's reply arrives, started this turn",
    "delegation_result": "a delegation's result started this turn",
    "kanban_wake": "a Kanban event started this turn",
}
# The first element of a producer's admission identity.
PRODUCERS = {
    "loop-tick": "a /loop tick started this turn",
    "goal-continuation": "a /goal continuation started this turn",
    "heartbeat": "a heartbeat started this turn",
    "cron": "a cron job's report started this turn",
    PLUGIN_PRODUCER: "another plugin's message started this turn",
}
DELIVERED = "a report delivered into the Bot Chat started this turn"
HIDDEN_PROMPT = "a prompt the app sent without showing it started this turn"
VOICE = "a spoken request started this turn"
BY_ITSELF = "Hermes started this turn by itself"
UNBOUND = "what started this turn could not be read"


def _identity(message_id) -> list:
    """The parts of a producer's admission identity, ``[]`` for an id that is not one."""
    try:
        parts = json.loads(message_id)
    except (TypeError, ValueError):
        return []
    return parts if isinstance(parts, list) else []


def _hidden() -> bool:
    """Whether the client submitted the running turn as a prompt it does not show."""
    from gateway.session_display import HIDDEN, _display_turn

    bound = _display_turn.get()     # (id, what the client committed, whether it is a plugin's notice)
    return bound is not None and bound[1].get("kind") == HIDDEN


def _spoken(event) -> bool:
    """Whether the running turn is a voice turn, whichever client heard it."""
    from gateway.session_surface import _surface_turn

    surface = _surface_turn.get() or {}
    return (event.voice_consult or surface.get("surface") == LIVE_VOICE
            or any(surface.get(flag) for flag in VOICE_FLAGS))


def _submitted(event) -> str | None:
    """Why the turn of an event no producer admitted is not typed input, or None where it is."""
    if _hidden():
        return HIDDEN_PROMPT
    if _spoken(event):
        return VOICE
    # The runtime sets this on the event of a submission; without it nothing says whose turn this is.
    return UNBOUND if event._goal_reply is None else None


def _reason(event) -> str | None:
    """Why the turn ``event`` runs is neither typed input nor a run's notice, or None where it is one."""
    origin = event.turn_origin()
    if origin is not None:
        return ORIGINS.get(origin, BY_ITSELF)
    # A goal or heartbeat prompt queued through a chat adapter is not internal; it reuses the chat's pinned inputs.
    if not event.internal and not event.inherit_channel_pin:
        return _submitted(event)
    identity = _identity(event.message_id)
    if identity[:2] == [PLUGIN_PRODUCER, NOTICE_PLUGIN]:
        return None
    if str(event.message_id or "").startswith(BOT_CHAT_PREFIX):
        return DELIVERED
    producer = identity[0] if identity else None
    return PRODUCERS.get(producer, BY_ITSELF) if isinstance(producer, str) else BY_ITSELF


def _runs_the_persons_chats() -> bool:
    """Whether a turn with no event can be typed input here. The gateway binds an event to every chat's turn, so
    inside it one with none is a side agent (``/bg``), and a managed child runs a turn whose event stayed in the
    gateway. What is left is a dashboard that runs its chats in its own process (``dashboard.sessions: legacy``)."""
    if getattr(getattr(sys.modules.get("__main__"), "__spec__", None), "name", None) == MANAGED_CHILD:
        return False
    gateway = sys.modules.get("gateway.run")
    return gateway is None or gateway._gateway_runner_ref() is None


def started_by_hermes() -> str | None:
    """Why the running turn is neither typed input nor a run's notice, or None where it is one. A spoken request is
    named too, which ``unasked`` takes for the person's. An accessor the runtime renamed raises."""
    from gateway.session_context import _SESSION_TURN_EVENT

    event = _SESSION_TURN_EVENT.get()
    if event is not None:
        return _reason(event)
    return None if _runs_the_persons_chats() else UNBOUND


def unasked() -> str | None:
    """Why the person neither typed nor spoke what started the running turn, or None where they did, and in a run's own
    notice. For a caller to whom a spoken request is the person's; a turn that cannot be read counts as nobody's."""
    try:
        reason = started_by_hermes()
    except Exception:  # noqa: BLE001 - fail closed: an accessor the runtime renamed raises
        return UNBOUND
    return None if reason == VOICE else reason


def refusal(tool: str, reason: str) -> str:
    """The message a refused write ends with: what did not happen, why, and what lets the work go on."""
    return (f"{tool}: not done: {reason}. An OpenCode run is changed only in a turn the person typed or spoke, one a "
            "run's own notice started, a scheduled job or a card's run. Nothing was started, sent or changed. Report "
            "what arrived and what you would do next, then end the turn: a message the person types or speaks in this "
            "chat lets the work go on.")
