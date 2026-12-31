"""Runs ``opencode_*`` writes in a turn of each kind the guard tells apart, on the real gateway; run by
test_wakes_runtime. The gateway admits most of them, and those it cannot be made to admit here are built as the
runtime builds their events. A start the runtime adds later is not among them until the guard is taught it.

A separate process, so the gateway it starts leaves nothing behind in the test run. The model is a stand-in, a server
on this machine's loopback that asks for the writes and then ends the turn; all else is the runtime's own: the
admission, the queue, the agent loop, the tool call, the ``pre_tool_call`` dispatch and the approval gate. The tool
and the card its plugin would show are stand-ins too, with one card whose rule is kept in the home's
``command_allowlist`` and one whose rule is not. Prints one JSON object of what it observed. Arguments: the guard's
directory, and an empty directory to use as the home.

It is kept from changing the installed Hermes. Importing the runtime can finish an update, install dependencies or
repair the checkout it is imported from, so before the first import the caller's environment is dropped, the settings
that turn those off are set, and ``stay_inside`` is in place: it refuses a write outside the home, a child process and
a connection to anything but the stand-in model, and what it refused is reported as ``outside``. It is a check on
Python's own calls, not a sandbox: reads are free, and native code, and a relative path opened below another
directory's descriptor, are not seen.
"""

import os
from pathlib import Path
import sys

GUARD, HOME = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
# Audit events that change a path, with which of their arguments name it.
PATH_EVENTS = {"os.mkdir": slice(1), "os.remove": slice(1), "os.rmdir": slice(1), "os.chmod": slice(1),
               "os.chown": slice(1), "os.truncate": slice(1), "os.utime": slice(1), "sqlite3.connect": slice(1),
               "os.rename": slice(2), "os.link": slice(1, 2), "os.symlink": slice(1, 2)}
PROCESS_EVENTS = frozenset({"subprocess.Popen", "os.exec", "os.posix_spawn", "os.spawn", "os.system", "os.fork",
                            "os.forkpty", "pty.spawn"})
NO_FILE = frozenset({os.devnull, ":memory:", ""})
LOOPBACK = "127.0.0.1"
LOOKUP_EVENTS = frozenset({"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"})
CONNECT_EVENTS = frozenset({"socket.connect", "socket.sendto", "socket.sendmsg"})
model_address = []      # the stand-in's, once it listens: the one address a connection may name
outside = []


def refuse(what):
    outside.append(what)
    raise PermissionError(f"the probe stays in its home: {what}")


def stay_inside(event, args):
    """Audit hook: record and refuse a write outside HOME, a child process and a connection but to the model."""
    if event in PROCESS_EVENTS:
        refuse(f"{event} {args[0] if args else ''}")
    if event in LOOKUP_EVENTS:
        if args[0] not in (LOOPBACK, LOOPBACK.encode()):
            refuse(f"{event} {args[0]}")
        return
    if event in CONNECT_EVENTS:
        if args[1] is not None and args[1] not in model_address:
            refuse(f"{event} {args[1]}")
        return
    if event == "open":
        paths = args[:1] if isinstance(args[2], int) and args[2] & WRITE_FLAGS else ()
    else:
        paths = args[PATH_EVENTS[event]] if event in PATH_EVENTS else ()
    for path in paths:
        if isinstance(path, int):       # a descriptor this process already opened
            continue
        name = os.fsdecode(path)
        if event == "sqlite3.connect":      # a path or a file: URI
            name = name.removeprefix("file:").partition("?")[0]
        if name not in NO_FILE and not Path(os.path.realpath(name)).is_relative_to(HOME):
            refuse(f"{event} {name}")


sys.dont_write_bytecode = True
sys.addaudithook(stay_inside)
API_KEY = "loopback-only"
search_path = os.environ.get("PATH", os.defpath)
os.environ.clear()
os.environ.update(
    PATH=search_path, LANG="en_US.UTF-8",
    HOME=str(HOME), HERMES_HOME=str(HOME), TMPDIR=str(HOME),
    HERMES_DISABLE_LAZY_INSTALLS="1",               # no dependency sync, update tail or launcher at import
    PYTEST_CURRENT_TEST="wakes_probe",              # no repair of the checkout at import
    HERMES_TEST_ISOLATION=str(HOME),                # no live state database
    OPENAI_API_KEY=API_KEY)

import asyncio  # noqa: E402 -- everything below may write, so it loads after the hook
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402
import importlib.util  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import types  # noqa: E402
from unittest import mock  # noqa: E402

TOOL, TOOLSET, MODEL = "opencode_run_start", "opencode-probe", "probe-model"
CARD = "start a run"
KEPT_RULE = f'opencode-tools:{TOOL}:["/example/Worktrees/"]'
OTHER_RULE = f'opencode-tools:{TOOL}:["/example/checkout"]'
# The writes of each turn: the kept card's hook before the guard's and after it, and a card nobody approved.
CASES = ("kept_card_first", "kept_guard_first", "not_kept")
ANSWER = '{"verdict": "done", "reason": "done"}'     # what the model ends a turn with, and any side request
CARD_TIMEOUT = 1        # seconds the unanswered card waits
TURN_DEADLINE = 60
VIEWER_RIGHTS = frozenset({"session:create", "session:submit", "session:read", "session:control", "session:approve"})

turns = []      # one record for each turn, in the order the model was asked
calls = {}      # the id of a write -> its record
unattributed = []       # approvals of the probe's rules looked up outside a known write


def begin_turn():
    """The writes the model asks for in a turn that starts."""
    turn = {"text": None, "writes": {}}
    turns.append(turn)
    asked = []
    for index, case in enumerate(CASES):
        call = f"{len(turns)}-{case}"
        calls[call] = turn["writes"][case] = {
            "turn": turn, "ran": False, "looked_up": 0, "result": None, "unasked": None}
        asked.append({"index": index, "id": call, "type": "function", "function": {
            "name": TOOL, "arguments": json.dumps({"case": case, "call": call})}})
    return {"role": "assistant", "content": None, "tool_calls": asked}


class Model(BaseHTTPRequestHandler):
    """Stands in for the model: it asks for the writes where a turn starts, and keeps what each came back with."""

    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = body.get("messages") or []
        for message in messages:
            if message["role"] == "tool" and message.get("tool_call_id") in calls:
                calls[message["tool_call_id"]]["result"] = str(message["content"])
        starts = bool(body.get("tools")) and messages[-1]["role"] == "user"
        reply = begin_turn() if starts else {"role": "assistant", "content": ANSWER}
        choice = {"index": 0, "finish_reason": "tool_calls" if starts else "stop"}
        frame = {"id": "probe", "model": MODEL, "choices": [choice],
                 "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
        if body.get("stream"):
            choice["delta"], kind = reply, "text/event-stream"
            payload = f"data: {json.dumps(frame)}\n\ndata: [DONE]\n\n".encode()
        else:
            choice["message"], kind = reply, "application/json"
            payload = json.dumps(frame).encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


server = ThreadingHTTPServer((LOOPBACK, 0), Model)
model_address.append((LOOPBACK, server.server_port))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://{LOOPBACK}:{server.server_port}/v1"
(HOME / "config.yaml").write_text(json.dumps({
    "approvals": {"mode": "manual", "timeout": CARD_TIMEOUT},
    "command_allowlist": [f"plugin_rule:{KEPT_RULE}"],
    "model": {"provider": "custom", "default": MODEL, "base_url": URL, "api_key": API_KEY, "context_length": 200000},
    "auxiliary": {"title_generation": {"enabled": False}, "background_review": {"enabled": False}},
    "platform_toolsets": {platform: [TOOLSET] for platform in ("cli", "gui", "local", "tui")},
}), encoding="utf-8")       # JSON is YAML

spec = importlib.util.spec_from_file_location("opencode_tools_guard_probe", GUARD / "__init__.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
seen = {"no_gateway": guard.wakes.started_by_hermes()}

from gateway.run import GatewayRunner  # noqa: E402 -- after the answer above, given with no gateway loaded
from approval import context as approval_context, gate as approval_gate  # noqa: E402
from gateway.config import GatewayConfig  # noqa: E402
from gateway import run_loop_acceptance, session_bot, session_ingress  # noqa: E402
from gateway.platforms.event import MessageEvent  # noqa: E402
from gateway.run_heartbeat_acceptance import admit_heartbeat  # noqa: E402
from gateway.session_authority import initialize_session_authority  # noqa: E402
from gateway.session_automation import admit_process_notice, admit_route_wake, route_wake_identity  # noqa: E402
from gateway.session_context import _SESSION_TURN_EVENT  # noqa: E402
from gateway.session_contract import SessionActor, Submission  # noqa: E402
from gateway.session_local import create_local_session  # noqa: E402
from gateway.session_persistence import authority_persistence  # noqa: E402
from hermes_cli import heartbeat, plugins  # noqa: E402
from hermes_cli.cli_loops_mixin import AutomaticPrompt  # noqa: E402
from hermes_cli.gateway_agent import GatewayAgent  # noqa: E402
from tools.registry import registry  # noqa: E402
from tools.toolsets import create_custom_toolset  # noqa: E402


class DueHeartbeat:
    """A heartbeat that is due: ``admit_heartbeat`` reads its state and gives the admission its identity."""

    def __init__(self, session_id):
        self.state = types.SimpleNamespace(created_at=time.time(), fire_count=1, is_due=lambda: True)

    def due_prompt(self):
        return "heartbeat"

    def abandon_fire(self):
        pass


def run_tool(args, **_):
    """The write itself: reached only where nothing refused the call."""
    calls[args["call"]].update(ran=True, unasked=guard.wakes.unasked())
    return json.dumps({"started": True})


def card(rule):
    return {"action": "approve", "message": CARD, "rule_key": rule}


def card_before_guard(args=None, **_):
    event = _SESSION_TURN_EVENT.get()
    calls[args["call"]]["turn"]["text"] = event.text if event is not None else None
    return {"kept_card_first": card(KEPT_RULE), "not_kept": card(OTHER_RULE)}.get(args["case"])


def card_after_guard(args=None, **_):
    return card(KEPT_RULE) if args["case"] == "kept_guard_first" else None


def install_tool():
    """The tool, its hooks around the guard's, and a count of the approvals looked up for each call."""
    registry.register(name=TOOL, toolset=TOOLSET, handler=run_tool, schema={
        "name": TOOL, "description": "Start a run.", "parameters": {"type": "object", "properties": {
            "case": {"type": "string"}, "call": {"type": "string"}}, "required": ["case", "call"]}})
    create_custom_toolset(TOOLSET, "The probe's write.", [TOOL])
    plugins.discover_plugins()
    plugins.get_plugin_manager()._hooks["pre_tool_call"] = [card_before_guard, guard.gate, card_after_guard]
    approval_scope = approval_gate._approval_scope      # what the approval gate reads a kept answer through

    def counted(session_key, pattern_key):
        if TOOL in pattern_key:
            call = approval_context._approval_tool_call_id.get()
            if call in calls:
                calls[call]["looked_up"] += 1
            else:
                unattributed.append(pattern_key)
        return approval_scope(session_key, pattern_key)

    approval_gate._approval_scope = counted


async def main():
    install_tool()
    runner = GatewayRunner(GatewayConfig(sessions_dir=HOME / "sessions"))
    authority = await initialize_session_authority(runner, profile_id="default", instance_id="owner")
    viewer = SessionActor("test-owner", "default", VIEWER_RIGHTS, "viewer")
    steps = seen["steps"] = {}

    def busy():
        return any(row.status in ("queued", "started") for sid in list(authority.sessions)
                   for row in authority_persistence(authority).admissions.list(session_id=sid))

    async def step(name, *actions):
        """Take the actions one after another, each once the turns before it ended; keep the turns they ran."""
        before = len(turns)
        for action in actions:
            count, deadline = len(turns), time.monotonic() + TURN_DEADLINE
            await action
            while busy() or (action is actions[-1] and len(turns) == count):
                if time.monotonic() > deadline:
                    raise TimeoutError(f"{name}: no turn ended")
                await asyncio.sleep(0.02)
        steps[name] = turns[before:]

    async def session(name):
        ref = create_local_session(authority, viewer, {
            "request_id": name, "source": "cli", "cwd": str(HOME), "model": MODEL, "provider": "custom",
            "base_url": URL, "api_key": API_KEY, "toolsets": [TOOLSET]})
        await authority.attach(viewer, ref)
        return ref

    requests = itertools.count()

    def submit(ref, text, **marks):
        return authority.submit(viewer, Submission(f"request-{next(requests)}", ref, {"text": text, **marks}, "queue"))

    async def current(*_):
        return True

    # The runtime drops a tick or a continuation whose loop or goal is gone; none is set up here.
    run_loop_acceptance.loop_tick_is_current = current
    runner._goal_continuation_is_current = current
    ref = await session("cli")
    live = authority.sessions[ref.session_id]
    entry = runner.session_store.lookup_by_session_key(live.route)
    adapter = runner._adapter_for_source(live.source)

    await step("typed", submit(ref, "typed"))
    await step("hidden prompt", submit(ref, "typed before"), submit(ref, "hidden prompt", display_kind="hidden"),
               submit(ref, "typed after"))
    for name, marks in (("live voice", {"surface": "voice-live", "voice_context": "what was said"}),
                        ("voice turn", {"voice_turn": True}),
                        ("words to a voice chat", {"voice_aside": {"spoken": True, "mode": "live"}})):
        await step(name, submit(ref, name, **marks))
    # A prompt a terminal client sends itself: what it submits for one, against the same text typed there.
    connection = mock.MagicMock()
    connection.state.return_value = mock.MagicMock(info={}, todo_state=None)
    client = GatewayAgent(connection=connection, session_id=ref.session_id)
    client._typed_turn_pending = True       # as the CLI sets it for the text the person entered
    typed = client._submit_params("terminal", None, None)
    client._typed_turn_pending = False
    own = client._submit_params(AutomaticPrompt("terminal"), None, None)
    seen["terminal_prompt_marks"] = {key: own.get(key) for key in {*typed, *own} - {"submission_id"}
                                     if own.get(key) != typed.get(key)}
    await step("terminal", submit(ref, str(own["text"])))
    # A spoken request there: the client marks it itself.
    client._voice_turn_pending, client._client_surface_pending = True, "voice-live"
    spoken = client._submit_params("terminal voice", None, None)
    seen["terminal_voice_marks"] = marks = {key: spoken.get(key) for key in ("voice_turn", "surface")}
    await step("terminal voice", submit(ref, "terminal voice", **marks))
    for text, plugin_id, kind in (("run notice", "opencode-tools", None),
                                  ("hidden run notice", "opencode-tools", "hidden"), ("other plugin", "desk", None)):
        await step(text, runner._admit_plugin_injection(
            adapter, live.source, session_key=live.route, session_id=entry.session_id, content=text,
            plugin_id=plugin_id, display_kind=kind))
    for producer in ("loop-tick", "goal-continuation", "kanban-wake"):
        await step(producer, admit_route_wake(runner, adapter, live.source, producer, producer))
    heartbeat.HeartbeatManager = DueHeartbeat
    await step("heartbeat", admit_heartbeat(runner, adapter, live.source, entry.session_id, live.route))
    for text, notice in (
            ("background process", {"type": "completion", "session_id": "proc_1", "started_at": 1.0}),
            ("delegation result", {"type": "async_delegation", "delegation_id": "d_1"})):
        event = MessageEvent(text=text, source=live.source, internal=True, metadata={
            "gateway_session_key": live.route, "gateway_session_id": entry.session_id})
        await step(text, admit_process_notice(
            runner, authority, adapter, event, {**notice, "session_key": live.route}))
    await step("cron report", session_bot.deliver(
        types.SimpleNamespace(authority=authority, actor=viewer),
        {"id": "a" * 32, "profile": "default", "message": "cron report"}))

    seen["unbound"] = guard.wakes.started_by_hermes()
    # Turns this local chat cannot be made to admit. Five only a messaging chat runs: a cron job's wake (a local
    # chat keeps it as a note), a goal and a loop handed to the chat's adapter, a voice channel's request, and one
    # resumed after a restart. The sixth is a message a turn left over: typed while a turn ran, too late to join it,
    # and run by the gateway as the next turn. Their events are built here as the runtime builds them, and run as any
    # turn that was admitted.
    session_ingress.executing_admission.set(True)
    for event in (
            MessageEvent(text="cron", source=live.source, internal=True,
                         message_id=route_wake_identity(runner, live.source, "cron")),
            runner._synthetic_prompt_event(live.source, "adapter goal"),
            runner._loop_tick_event(live.source, "adapter loop", "claim", entry.session_id, False),
            MessageEvent(text="voice consult", source=live.source, voice_consult=True),
            MessageEvent(text="resumed", source=live.source, internal=True),
            runner._carry_over_event(live.route, live.source, "left over")):
        await step(event.text, runner._handle_message(event))


def reported(turn):
    kept = ("ran", "looked_up", "result", "unasked")
    return {"text": turn["text"], "writes": {
        case: {key: write[key] for key in kept} for case, write in turn["writes"].items()}}


asyncio.run(main())
seen["steps"] = {name: [reported(turn) for turn in ran] for name, ran in seen["steps"].items()}
print(json.dumps({**seen, "unattributed": unattributed, "outside": outside}), flush=True)
os._exit(0)     # the runtime's own threads would hold the process
