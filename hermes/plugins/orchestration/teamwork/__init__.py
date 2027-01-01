"""teamwork: when an agent asks a teammate, when it finishes alone, and how it works in a group chat.

A short section of the system prompt says it. In a group chat, where no teammate is written to, another one stands in
its place: how to lead a request, and how to answer when asked for a part of one. It holds for any request, so it names
no agent, tool, service or kind of request. Who speaks when is the runtime's (docs/ops/rooms.md), and each turn's
prompt says who leads; neither is repeated here.

Two kinds of ``message_agent`` calls are refused, each with what to do instead:

- in a turn a teammate's message or another turn's command started, every call but the one that takes back the agent's
  own request, since the answer goes back to the asker by itself. A turn that cannot be read counts as such a turn;
- a call that names the root agent, which owns no work.

The turn that brings a teammate's answer carries no author, so a question can follow it. The turn a finished background
command starts carries none either: there the guard does not see that a teammate stands behind it, a known limit that
the section's line on passing nothing on covers.

Targets are read by the runtime's own resolver, so that the guard and the delivery agree. Where it cannot be used, the
root agent is known by its plain names only. A delegated child gets no section. The plugin takes no setting and
registers no tool.
"""

from __future__ import annotations

from collections.abc import Mapping
import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]

PLUGIN = "teamwork"
# The platform the runtime gives a delegated child, and the one it gives a member of a group chat.
CHILD = "subagent"
GROUP = "bot_room"
MESSAGE_AGENT = "message_agent"
# The folder of the root agent, and the names it is known by where no roster can be read.
ROOT_AGENT = "default"
ROOT_NAMES = (ROOT_AGENT, "hermes")

SECTION = "\n".join((
    "# Working with the other agents",
    "",
    "- Finish alone whatever your own tools can do. A second opinion is no reason to ask.",
    "- Ask a teammate for one thing that only it can make or reach and that comes back within 30 minutes. Say what the"
    " answer must respect and what you need back.",
    "- A change of code is asked of no teammate: it goes on a card, whatever it takes.",
    "- Where you can write to no teammate, answer with what is missing and whose work it is.",
    "- A question several of you should weigh is for a group chat the person opens: say so, and name who should be in"
    " it.",
    "- When a file changes hands, name the job's folder and the file, and leave it there.",
    "- What needs the person's yes is asked for in the chat of the agent that does it: say which, and what to ask it"
    " for.",
    "- When a teammate asked you, answer it and ask nothing back: take the likeliest reading and name it. Do your"
    " part, and say what is left and whose work it is. Never pass the request on.",
    "- `hermes` owns no work. Ask it for nothing.",
))
# A message is to have some 400 characters, and the agents write more than the number they are given.
GROUP_SECTION = "\n".join((
    "# Working in a group chat",
    "",
    "Several of you finish one request here. Your turn says whether you lead it or were asked for a part; where it"
    " names no leader, answer for yourself. That goes before this, and this before what your contract says on taking a"
    " request and answering it.",
    "",
    "- The person follows it all on a phone, what you write to each other too. Keep a message to 300 characters,"
    " beside a text to paste. Findings, a brief or a review go into a file that it names.",
    "",
    "## When you lead",
    "",
    "- You answer for what the person ends up with. Start there: what it has to do for them, what decides whether it"
    " does, and what you lack for it.",
    "- Open within a few minutes, since the person is watching: say what you take the aim to be, and ask for the first"
    " thing you lack.",
    "- Ask first whether what you build on holds, which takes somebody a few minutes, and for no work yet. Settle the"
    " direction on the answer, and only then ask for what takes long. Read each answer before you ask for what rests on"
    " it.",
    "- Direct, and leave the making to the member whose craft it is, the words too, even what you make yourself"
    " elsewhere: the person chose who sits here. Say what is settled and why, and what you need back, in which form.",
    "- Send back what does not fit the aim or the other parts, with the reason.",
    "- Bring it to its end here. For what cannot be had, take the nearest that can, and name it as that. What only the"
    " person can do comes after the result, never in its place.",
    "- End with one message that stands by itself: the result with its texts and files, and what you settled for the"
    " person.",
    "- Finish alone, at once, what has no part for anybody else, such as a small change to one piece.",
    "",
    "## When you were asked",
    "",
    "- Give your part whole, on what the leader settled, or the nearest to it that can be made here. Say in a line"
    " what does not hold, or what you would settle otherwise: the leader decides.",
    "- Asked for facts, come back within a few minutes with what you know, and say what more time would show.",
    "",
    "## In every message",
    "",
    "- A file opens in the chat, up to 15 MB, when a line of its own says MEDIA:/its/full/path. Beside a larger one,"
    " deliver a version that fits.",
    "- Keep all files of the request in one job's folder, and give a member the full path of what it needs there.",
    "- Ask the person only what nobody here can settle: one question, with what you go by until they answer.",
    "- What needs the person's yes is asked for in the chat of the agent that does it: say which, and what to ask it"
    " for.",
))
# The most characters a section asks the runtime for. In place of a longer one a prompt gets a pointer to a file.
MAX_CHARS = 2_500

NO_TARGET = "This call names no target that can be read; send it again with `target` as a string of teammate names."
OWNS_NO_WORK = ("`hermes` owns no work; do it with your own tools, or name in your answer what is missing and whose work"
                " it is.")
UNCHECKED = "This call could not be checked; do your own part, and say in your answer what is left and whose work it is."

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")


def render(session: Mapping[str, str]) -> str:
    """The section of the prompt that ``session`` describes, empty for a delegated child."""
    return {CHILD: "", GROUP: GROUP_SECTION}.get(session.get("platform"), SECTION)


def _resolved(target: str) -> list[tuple[str, bool]]:
    """Each recipient ``target`` names, with whether the delivery would hand it to the root agent."""
    from bots.dm_coordination import _destination, split_targets
    from bots.dm_delivery import Sender
    from bots.roster_probe import _peers, _roster
    from hermes_constants import get_default_hermes_root, get_hermes_home

    # Asked at every call: under the multiplex gateway the home belongs to the context, not to the process.
    home = get_hermes_home()
    root = get_default_hermes_root(home=home)
    # Reading targets takes the root, the roster and the peers; nothing is sent in this sender's name.
    sender = Sender(home=str(home), root=root, me="", roster_homes=dict(_roster(root)), peers=_peers(root),
                    teammates=[], task_id=None, agent=None)
    return [(name, _destination(name, sender) == ("local", ROOT_AGENT)) for name in split_targets(target, sender)]


def _plain(target: str) -> list[tuple[str, bool]]:
    """What ``_resolved`` gives, without the runtime: the root agent is known by ``ROOT_NAMES`` alone."""
    names = (part.strip().lstrip("@").strip() for part in target.split(","))
    return [(name, name.lower() in ROOT_NAMES) for name in names if name]


def _recipients(target: str) -> list[tuple[str, bool]]:
    try:
        return _resolved(target)
    except Exception as exc:  # noqa: BLE001 - a resolver that cannot be used still leaves the plain names refused
        logger.warning("%s could not resolve a target and knows the root agent by its plain names only: %s",
                       PLUGIN, exc)
        return _plain(target)


def _refusal(args) -> str | None:
    """Why this ``message_agent`` call is not sent, or None where it goes on."""
    if not isinstance(args, Mapping):
        return NO_TARGET
    cancel = args.get("cancel")
    # Stripped as the runtime strips it: with a blank ``cancel`` it sends the message.
    if isinstance(cancel, str) and cancel.strip():
        return None
    # Every labelled door is let through, so what is left is a teammate's message, a turn another turn's command
    # started or a turn that cannot be read.
    started = human_gate.automatic_turn(allow=human_gate.AUTOMATIC_LABELS)
    if started:
        return (f"In this turn nothing goes to another agent, since {started}. Your answer goes back to the asker by"
                " itself: do your own part, and say in it what is left and whose work it is.")
    target = args.get("target")
    if not isinstance(target, str):
        return NO_TARGET
    recipients = _recipients(target)
    roots = [name for name, is_root in recipients if is_root]
    if not roots:
        return None
    others = [name for name, is_root in recipients if not is_root]
    if not others:
        return OWNS_NO_WORK
    return f"{OWNS_NO_WORK} Send it again without {', '.join(roots)}, to {', '.join(others)} alone."


def gate(tool_name="", args=None, **_kwargs):
    """pre_tool_call: a block for a ``message_agent`` call that is not sent; every other tool goes on."""
    if tool_name != MESSAGE_AGENT:
        return None
    try:
        refused = _refusal(args)
    except Exception as exc:  # noqa: BLE001 - fail closed: the runtime lets a call go on when a hook raises
        logger.warning("%s could not check %s: %s", PLUGIN, MESSAGE_AGENT, exc)
        refused = UNCHECKED
    return {"action": "block", "message": f"{MESSAGE_AGENT}: not sent. {refused}"} if refused else None


def register(ctx):
    ctx.register_system_prompt_section(PLUGIN, render, max_chars=MAX_CHARS)
    ctx.register_hook("pre_tool_call", gate)
