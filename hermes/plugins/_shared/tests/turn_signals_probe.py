"""Reads the real runtime's turn signals the way ``human_gate`` does; run by test_turn_signals.

A separate process, so importing the gateway leaves nothing behind in the test run (it changes what other
tests see loaded). Prints one JSON object of what it observed; an accessor a re-pin renamed fails here with
an import error, before any answer. Argument: the path of human_gate.py.
"""

from contextvars import ContextVar
import importlib.util
import json
import os
import sys
import types

from agent.delegation_context import delegated_child_context, owned_kanban_task
from agent.turn_author import bot_author_id, parse_turn_author
from cron.execution_identity import current_cron_execution
from gateway.hosted_room_execution_policy import (
    RoomExecutionPolicy, bind_room_execution_policy, current_room_execution_policy, reset_room_execution_policy)
from gateway.platforms.event import MessageEvent
from gateway.session_a2a import forward_author, is_forward_policy
from gateway.session_context import bound_session_env, bound_turn_origin, get_session_env, set_session_vars
from gateway.session_finite import finite_turn_scope, hermes_launched_turn
from gateway.session_ingress import admission_author
from gateway.session_policy import active_policy
from hermes_cli.plugin_session import session_source

spec = importlib.util.spec_from_file_location("human_gate_probe", sys.argv[1])
hg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hg)

BOUND_DOORS = {"a2a": {"platform": "a2a"}, "webhook": {"platform": "webhook"}, "api_server": {"platform": "api_server"},
               "kanban": {"source": "kanban"}, "cron": {"cron_session": "1"}, "telegram": {"platform": "telegram"}}
ROOM_POLICY = RoomExecutionPolicy(version=1, target_profile="example", enabled_toolsets=("bot_room",),
                                  approval_mode="manual", max_iterations=1, policy_digest="0" * 64)
FORWARD = types.SimpleNamespace(
    source="a2a", platform="a2a", request_json=json.dumps({"source": "a2a", "a2a_identity": ["a", "b", "peer", "d"]}))

seen = {
    "outside": hg.automatic_turn(),
    "author_default": isinstance(admission_author, ContextVar) and admission_author.get() is None,
    "outside_accessors": [active_policy(), session_source(), current_room_execution_policy(),
                          current_cron_execution(), owned_kanban_task(), bound_session_env("HERMES_SESSION_PLATFORM"),
                          get_session_env("HERMES_SESSION_SOURCE", ""), get_session_env("HERMES_CRON_SESSION", ""),
                          is_forward_policy(None), hermes_launched_turn(), bound_turn_origin()],
    "bot_author": parse_turn_author({"id": bot_author_id("writer"), "name": "writer", "is_bot": True}),
    "peer_bot_id": bot_author_id("writer", "host"),
    "person_author": parse_turn_author({"id": "42", "name": "A person", "is_bot": False}),
    "forward": [is_forward_policy(FORWARD), forward_author(FORWARD)],
}

for name, author in (("bot", seen["bot_author"]), ("person", seen["person_author"])):
    token = admission_author.set(author)
    seen[f"{name}_turn"] = hg.automatic_turn()
    with delegated_child_context("child"):
        seen[f"{name}_childs_turn"] = hg.automatic_turn()
    admission_author.reset(token)

seen["agents_own_call"] = hg.child_refusal("a_tool")
with delegated_child_context("child"):
    seen["childs_call"] = hg.child_refusal("a_tool")
    seen["childs_turn"] = hg.automatic_turn()

token = bind_room_execution_policy(ROOM_POLICY)
seen["room_turn"] = hg.automatic_turn()
with delegated_child_context("child"):
    seen["room_childs_turn"] = hg.automatic_turn()
reset_room_execution_policy(token)

for name, fields in BOUND_DOORS.items():
    tokens = set_session_vars(**fields)
    seen[f"{name}_turn"] = hg.automatic_turn()
    seen[f"{name}_turn_cron_allowed"] = hg.automatic_turn(allow={hg.CRON})
    with delegated_child_context("child"):
        seen[f"{name}_childs_turn"] = hg.automatic_turn()
    for token in reversed(tokens):
        token.var.reset(token)

with finite_turn_scope(True, False, True):
    seen["launched_turn"] = hg.automatic_turn()
    seen["launched_turn_bot_allowed"] = hg.automatic_turn(allow={hg.BOT_AUTHOR})
    seen["launched_turn_kanban_allowed"] = hg.automatic_turn(allow={hg.KANBAN})
    with delegated_child_context("child"):
        seen["launched_childs_turn"] = hg.automatic_turn()
    tokens = set_session_vars(source="kanban")
    seen["launched_card_turn"] = hg.automatic_turn()
    seen["launched_card_turn_kanban_allowed"] = hg.automatic_turn(allow={hg.KANBAN})
    for token in reversed(tokens):
        token.var.reset(token)
seen["after_launched"] = hg.automatic_turn()
with finite_turn_scope(True, False, False):
    seen["typed_query_turn"] = hg.automatic_turn()

for origin in ("kanban_wake", "process_notification", "delegation_result"):
    event = MessageEvent(text=origin, internal=True)
    event.set_turn_origin(origin)
    tokens = set_session_vars(turn_event=event)
    seen[f"{origin}_turn"] = hg.automatic_turn()
    seen[f"{origin}_turn_allowed"] = hg.automatic_turn(allow={hg.KANBAN_WAKE})
    with delegated_child_context("child"):
        seen[f"{origin}_childs_turn"] = hg.automatic_turn()
    for token in reversed(tokens):
        token.var.reset(token)

os.environ["HERMES_SESSION_SOURCE"] = "kanban"
seen["kanban_process"] = hg.automatic_turn()
del os.environ["HERMES_SESSION_SOURCE"]
os.environ["HERMES_KANBAN_TASK"] = "t_1"
seen["kanban_task"] = hg.automatic_turn()
del os.environ["HERMES_KANBAN_TASK"]
seen["after"] = hg.automatic_turn()

print(json.dumps(seen))
