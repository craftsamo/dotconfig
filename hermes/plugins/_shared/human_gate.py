"""human_gate: keep a write off the approval card's bypass paths.

An account plugin escalates every write to Hermes' human-approval gate with a ``pre_tool_call``
``approve`` directive. That gate auto-approves, without asking anyone, whenever Hermes runs in a mode
where nobody can answer: ``--yolo``, ``approvals.mode: off``, and ``hermes -z`` (which switches YOLO
on by itself because "an approval prompt would hang forever"). A write the card was meant to guard
would then run unasked. ``no_human`` names that situation so the plugin can refuse the write itself,
before any card is built: the same checks as the web3 tools' ``_no_human``.

A card is not enough on its own: a write also needs a turn a person started in a conversation with the
agent (its Bot Chat, another app chat or the CLI). ``automatic_turn`` names the turns an automatic door
started instead (another agent's ``message_agent`` delivery or any bot-authored one, a ``hermes chat -q`` that
a command of another Hermes turn ran, counted as that same door, a group-chat member, a Kanban run, the report
of a card, whose text another agent wrote, cron, a webhook or API-server run, inbound A2A), where the runtime could
still show a card; ``no_human`` includes it, so every caller refuses those turns too unless it passes ``allow``. A
door a caller lets through is named there: web3's Hyperliquid submit alone, for its no-card write in a cron run (a
reduce or a mandate order the strategy gate listed), passes ``allow={CRON}``, media-spend lets a
``message_agent`` turn spend within the cap its request carries (``allow={BOT_AUTHOR}``), and where a number a
day holds the pictures it lets a group chat, a Kanban run, a card's report and a cron run ask for one as well,
``card_saves`` lets a Kanban run through for the saves in its table that the person kept an answer for, and
``opencode-tools-guard`` a cron run and a Kanban run that work with OpenCode runs on such an answer; no other door and
no unreadable signal is let through. A door the runtime adds later is not recognized and
passes as a person's turn: after a Hermes re-pin, teach ``automatic_turn`` the new one (hermes/AGENTS.md "After
`hermes update`").

``child_refusal`` is for an agent that makes its writes itself: a ``delegate_task`` child runs inside the person's
turn, with its parent's tools and none of its rules. ``write_refusal`` is both checks in one, for a write that
waits for a card. ``inbound_peer`` is for a plugin whose reads are not for another agent's A2A request either.

Shared by the plugins that return an ``approve`` directive (each loads this file by path; it is not a
plugin and has no manifest). It fails closed: if Hermes' approval context or the turn's signals cannot
be read, nobody is assumed present and the turn counts as automatic.
"""

from __future__ import annotations

from collections.abc import Collection

# Programmatic platforms: a session there never has a person who can answer a card.
UNATTENDED = {"webhook", "msgraph_webhook", "api_server"}

# The automatic doors, by the code ``automatic_turn(allow=...)`` takes.
A2A, BOT_ROOM, KANBAN, CRON, BOT_AUTHOR = "a2a", "bot_room", "kanban", "cron", "bot_author"
KANBAN_WAKE = "kanban_wake"  # the runtime's name for the turn a card's report starts

# A session source or platform a turn carries when an automatic door started it, with what to tell.
AUTOMATIC_LABELS = {
    A2A: "inbound A2A started this turn",
    BOT_ROOM: "this is a group-chat turn",
    KANBAN: "this is a Kanban run",
    KANBAN_WAKE: "the report of a card started this turn",
    CRON: "this is a cron run",
    "webhook": "a webhook started this turn",
    "msgraph_webhook": "a webhook started this turn",
    "api_server": "an API-server request started this turn",
}
BOT_AUTHOR_PREFIX = "bot:"
TRUTHY = {"1", "true", "yes", "on"}
UNREADABLE_TURN = "Hermes' turn context could not be read"


def _truthy(value: str) -> bool:
    return value.strip().lower() in TRUTHY


def _labelled_doors(*labels: str) -> list[tuple[str, str]]:
    """The ``(door, reason)`` of each label that names an automatic door."""
    return [(label, AUTOMATIC_LABELS[label]) for label in labels if label in AUTOMATIC_LABELS]


def _bot_authored(author) -> bool:
    """Whether the turn's admitted author is a bot (``{"id": "bot:<profile>", "is_bot": True}``, which a
    ``message_agent`` delivery, a bot-authored Bot Chat delivery and a forwarded A2A peer all carry); a
    person's author, or none, is not. An author that is neither a mapping nor absent cannot be read."""
    if author is None:
        return False
    if not isinstance(author, dict):
        raise TypeError("the turn's author is not a mapping")
    return bool(author.get("is_bot")) or str(author.get("id") or "").startswith(BOT_AUTHOR_PREFIX)


def _read_doors() -> list[tuple[str, str]]:
    """Every automatic door this turn carries, as ``(door, reason)``; the first is the one named."""
    from agent.delegation_context import owned_kanban_task
    from cron.execution_identity import current_cron_execution
    from gateway.hosted_room_execution_policy import current_room_execution_policy
    from gateway.session_a2a import is_forward_policy
    from gateway.session_context import bound_session_env, bound_turn_origin, get_session_env
    from gateway.session_finite import hermes_launched_turn
    from gateway.session_ingress import admission_author
    from gateway.session_policy import active_policy
    from hermes_cli.plugin_session import session_source

    policy = active_policy()
    doors = _labelled_doors(
        session_source(), getattr(policy, "platform", "") or "", bound_session_env("HERMES_SESSION_PLATFORM"),
        get_session_env("HERMES_SESSION_SOURCE", ""))
    if is_forward_policy(policy):
        doors.append((A2A, AUTOMATIC_LABELS[A2A]))
    if current_room_execution_policy() is not None:
        doors.append((BOT_ROOM, AUTOMATIC_LABELS[BOT_ROOM]))
    if current_cron_execution() is not None or _truthy(get_session_env("HERMES_CRON_SESSION", "")):
        doors.append((CRON, AUTOMATIC_LABELS[CRON]))
    if owned_kanban_task():
        doors.append((KANBAN, AUTOMATIC_LABELS[KANBAN]))
    if bound_turn_origin() == KANBAN_WAKE:
        doors.append((KANBAN_WAKE, AUTOMATIC_LABELS[KANBAN_WAKE]))
    if _bot_authored(admission_author.get()):
        doors.append((BOT_AUTHOR, "another agent's message_agent request started this turn"))
    # The runtime marks a Kanban card's worker the same way, and that turn is the KANBAN door alone.
    if hermes_launched_turn() and all(door != KANBAN for door, _ in doors):
        doors.append((BOT_AUTHOR, "a command another Hermes turn ran started this turn"))
    return doors


def automatic_turn(allow: Collection[str] = ()) -> str | None:
    """Why this turn was started by an automatic door rather than by a person, or None for a person's turn
    (typed by the person in an app chat, a Bot Chat or the CLI, not run there by another turn's command). A card's
    report starts its turn in that same chat and is a door too (``KANBAN_WAKE``). ``allow`` names doors the caller
    lets through (``CRON`` for a write that runs with no card in a scheduled job); a turn that carries any other door,
    say a cron run another agent's delivery also started, is still named. Fails closed, and never allowed: a signal that
    cannot be read names the turn automatic, since the runtime lets a call go on when a hook raises."""
    try:
        return next((reason for door, reason in _read_doors() if door not in allow), None)
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return UNREADABLE_TURN


def inbound_peer() -> bool:
    """Whether a peer's A2A request started this turn, one that was handed on into a local session included. A run that
    has the platform from its environment alone, as a command of such a turn starts one, counts as well. It fails
    closed: a turn whose signals cannot be read counts as a peer's."""
    try:
        from gateway.session_context import get_session_env

        return (get_session_env("HERMES_SESSION_PLATFORM", "") == A2A
                or any(door == A2A for door, _ in _read_doors()))
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return True


def no_human(allow: Collection[str] = ()) -> str | None:
    """Why no person can answer an approval card here or started this turn, or None when one can. ``allow``
    names automatic doors the caller lets through, as ``automatic_turn`` takes them (``BOT_AUTHOR`` for a spend
    another agent's request carries the person's cap for); it defaults to none, so every other caller refuses
    every door as before, and the approval-mode, presence and unreadable-signal checks are never let through.
    A command another turn ran is a single-query run, so it is refused as one whatever ``allow`` names."""
    try:
        from tools import approval, approval_context
        if approval._yolo_active():
            return "yolo mode is on"
        if approval_context._get_approval_mode() == "off":
            return "approvals are off (approvals.mode: off)"
        if approval_context._is_cron_approval_context():
            return "this is a cron job"
        if approval_context._is_single_query_approval_context():
            return "this is a single-query run"
        if approval_context._get_session_platform() in UNATTENDED:
            return "this platform is unattended"
        _, is_cli, is_gateway, is_ask = approval._presence()
        if not (is_cli or is_gateway or is_ask):
            return "nobody is present to answer"
        return automatic_turn(allow=allow)
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return "Hermes' approval context could not be read"


def child_refusal(tool: str) -> str | None:
    """The message that refuses ``tool`` to a ``delegate_task`` child, or None where the agent itself calls it. It
    fails closed: where that cannot be read, the call counts as a child's."""
    try:
        from agent.delegation_context import is_delegated_child_context
        child = is_delegated_child_context()
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        child = True
    if not child:
        return None
    return (f"{tool}: not done. A delegated child does not make this write. Nothing was sent or changed; report what "
            f"you have, and the agent that delegated makes the write itself.")


def _agent() -> str:
    """How to name the agent that is running: "the <profile> agent", or "this agent" when that cannot be read."""
    try:
        from hermes_cli.profiles import get_active_profile_name
        name = get_active_profile_name()
    except Exception:  # noqa: BLE001 - the wording is never worth failing the refusal
        name = None
    return f"the {name} agent" if isinstance(name, str) and name else "this agent"


def refusal(tool: str, reason: str) -> str:
    """The message a refused write ends with: what did not happen, why, and what to do instead."""
    return (f"{tool}: not done. A write needs an approval card that a person answers in a turn they started, and "
            f"this turn offers none ({reason}). Nothing was sent or changed; ask the user to make this request "
            f"directly in their own chat with {_agent()}, where the card reaches them.")


def write_refusal(tool: str) -> str | None:
    """The message that refuses the write ``tool`` where no person can answer its card or none started the turn, and
    to a delegated child; None where its card may be shown."""
    reason = no_human()
    return refusal(tool, reason) if reason else child_refusal(tool)
