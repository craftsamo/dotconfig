"""No live agents: mocked dispatch plus real runner/resident integration with a fake CLI."""

import contextvars
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import signal
import socket
import sys
import threading
import time
import urllib.error
from types import SimpleNamespace

import pytest
import hermes_yaml as yaml


PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
spec = importlib.util.spec_from_file_location("specialist_call_test", PLUGIN)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
A2A = p._a2a
EXECUTE_SYNC = p._execute_sync
RESIDENT_IMPL = p._resident
LOCAL_TARGETS = p.LOCAL_TARGETS
CREATOR_TARGETS = ("researcher", "searcher")
HANDS_TARGETS = ("image-creator", "video-creator", "audio-creator")
MARKETER_TARGETS = ("researcher", "searcher")
# Targets with an inbound A2A endpoint; Searcher has none, so even an inquiry runs resident.
PEERS = ("researcher",)


def expected_backend(target, kind):
    return "a2a" if kind == "inquiry" and target in PEERS else "resident"


# A real runner judges a stop on the runtime it runs on. Where the CLI is a gateway client the
# turn runs inside the gateway, so a cancel is never confirmed (see the gateway-client tests).
cli_process_runtime = pytest.mark.skipif(
    p.turn_env.gateway_client_runtime(), reason="this runtime runs CLI turns inside the gateway")


@pytest.fixture(autouse=True)
def no_local_targets(tmp_path, monkeypatch):
    """A private overlay may link local_targets.json in; the tests run on the public roster."""
    monkeypatch.setattr(p, "LOCAL_TARGETS", tmp_path / "no-local-targets.json")
    monkeypatch.setattr(p, "ROSTER", p._roster({}))


@pytest.fixture
def caller(tmp_path, monkeypatch):
    home = tmp_path / "profiles" / "assistant"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text(yaml.safe_dump({
        "specialist_call": {"resident_targets": sorted(p.TARGETS["assistant"])},
        "a2a_agents": {"creator": {"url": "http://127.0.0.1:9903", "timeout": 2}},
    }))
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-one", False, False))
    monkeypatch.setattr(p, "_execute_sync", p._run)
    calls = []

    def resident(home, data, message):
        calls.append(("resident", data["target"], message))
        data.update(status="completed", resident_id="resident-sid", result="resident reply")

    def a2a(home, data, message, peer):
        calls.append(("a2a", data["target"], message))
        data.update(status="completed", backend_id="task-id", result="peer reply")

    monkeypatch.setattr(p, "_resident", resident)
    monkeypatch.setattr(p, "_a2a", a2a)
    return home, calls


def call(target="creator", **args):
    return json.loads(p.specialist_call({"target": target, "message": "hello", "kind": "inquiry", **args}, task_id="task-owner"))


def session(action, cid=None):
    return json.loads(p.specialist_session(dict(action=action, **({"conversation_id": cid} if cid else {}))))


def reconcile(cid, evidence="Inspected outputs, child jobs and external effects; nothing new observed."):
    return json.loads(p.specialist_session({"action": "reconcile", "conversation_id": cid, "evidence": evidence}))


def _dead_pgid():
    # A real process group that a confirmed-stopped signal-0 probe can observe as gone.
    proc = subprocess.Popen(["/bin/sh", "-c", "exit 0"], start_new_session=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc.wait()
    return proc.pid


def test_routes_pins_and_never_upgrades_inquiry(caller):
    _, calls = caller
    inquiry = call()
    work = call(kind="work")
    search = call("searcher")
    assert [x["backend"] for x in [inquiry, work, search]] == ["a2a", "resident", "resident"]
    assert call(conversation_id=inquiry["conversation_id"])["context_id"] == inquiry["context_id"]
    assert call(conversation_id=work["conversation_id"])["backend"] == "resident"
    before = len(calls)
    assert "error" in call(conversation_id=inquiry["conversation_id"], kind="work")
    assert "error" in call("writer", conversation_id=work["conversation_id"])
    assert len(calls) == before


@pytest.mark.parametrize("target", ["assistant", "default", "../creator", "http://localhost", "creator/../../writer"])
def test_target_policy(caller, target):
    assert "error" in call(target)
    assert not caller[1]


def test_assistant_can_call_researcher_resident_and_inquiry(caller):
    home, calls = caller
    res = call("researcher", kind="work")
    assert res["status"] == "completed" and res["backend"] == "resident"
    # without a2a_agents entry, inquiry falls back to resident
    res_inquiry = call("researcher", kind="inquiry")
    assert res_inquiry["status"] == "completed" and res_inquiry["backend"] == "resident"
    # with a2a_agents entry, inquiry dispatches over a2a
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["a2a_agents"]["researcher"] = {"url": "http://127.0.0.1:9906", "timeout": 2}
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    a2a_res = call("researcher", kind="inquiry")
    assert a2a_res["status"] == "completed" and a2a_res["backend"] == "a2a"


@pytest.fixture
def creator_caller(caller, monkeypatch):
    home = caller[0].parent / "creator"
    home.mkdir()
    config = yaml.safe_load((PLUGIN.parents[3] / "profiles/creator/config.example.yaml").read_text())
    assert set(config["a2a_agents"]) == set(PEERS)
    assert set(config["specialist_call"]["resident_targets"]) == set(CREATOR_TARGETS) == p.TARGETS["creator"]
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    monkeypatch.setattr(p, "_scope", lambda: (home, "creator-owner", False, False))
    return home, caller[1]


@pytest.mark.parametrize("target", CREATOR_TARGETS)
@pytest.mark.parametrize("kind", ["inquiry", "work"])
def test_creator_configured_targets(creator_caller, target, kind):
    backend = expected_backend(target, kind)
    result = call(target, kind=kind)
    assert result["status"] == "completed" and result["backend"] == backend
    continued = call(target, conversation_id=result["conversation_id"])
    assert continued["backend"] == backend
    assert creator_caller[1] == [(backend, target, "hello")] * 2
    assert session("close", result["conversation_id"])["status"] == "closed"


@pytest.mark.parametrize("target", ["assistant", "creator", "engineer", "marketer", "writer", "image-creator", "video-creator", "audio-creator", "arbitrary", "../writer", "http://127.0.0.1:9907"])
def test_creator_arbitrary_targets_cannot_be_enabled(creator_caller, target):
    home, calls = creator_caller
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].append(target)
    config["a2a_agents"][target] = {"url": "http://127.0.0.1:9999"}
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in call(target)
    assert "error" in call(target, kind="work")
    assert not calls


@pytest.mark.parametrize("target", CREATOR_TARGETS)
@pytest.mark.parametrize("kind", ["inquiry", "work"])
def test_creator_revoked_targets_cannot_dispatch(creator_caller, target, kind):
    home, calls = creator_caller
    result = call(target, kind=kind)
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].remove(target)
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in call(target, kind=kind)
    assert "error" in call(target, conversation_id=result["conversation_id"])
    for action in ["status", "close"]:
        assert "error" in session(action, result["conversation_id"])
    assert session("list") == []
    assert len(calls) == 1


@pytest.mark.parametrize("target", CREATOR_TARGETS)
def test_creator_unconfigured_targets_cannot_dispatch(creator_caller, target):
    home, calls = creator_caller
    (home / "config.yaml").write_text("{}")
    assert "error" in call(target)
    assert "error" in call(target, kind="work")
    assert not calls


@pytest.mark.parametrize("target", CREATOR_TARGETS)
def test_creator_inbound_cannot_launch_work(creator_caller, monkeypatch, target):
    home, calls = creator_caller
    monkeypatch.setattr(p, "_scope", lambda: (home, "creator-owner", False, True))
    assert "reissue" in call(target, kind="work")["error"]
    assert not calls
    if target in PEERS:
        assert call(target)["backend"] == "a2a"
    else:  # no endpoint: an inbound turn cannot open a resident conversation either
        assert "reissue" in call(target)["error"] and not calls


@pytest.fixture
def marketer_caller(caller, monkeypatch):
    home = caller[0].parent / "marketer"
    home.mkdir()
    config = yaml.safe_load((PLUGIN.parents[3] / "profiles/marketer/config.example.yaml").read_text())
    assert set(config["specialist_call"]["resident_targets"]) == set(MARKETER_TARGETS) == p.TARGETS["marketer"]
    assert set(config["a2a_agents"]) == set(PEERS)
    (home / "config.yaml").write_text(yaml.safe_dump({
        "specialist_call": {"resident_targets": sorted(p.TARGETS["marketer"])},
        "a2a_agents": {t: {"url": "http://127.0.0.1:990{}".format(i)}
                       for i, t in enumerate(PEERS, start=3)},
    }))
    monkeypatch.setattr(p, "_scope", lambda: (home, "marketer-owner", False, False))
    return home, caller[1]


@pytest.mark.parametrize("target", MARKETER_TARGETS)
@pytest.mark.parametrize("kind", ["inquiry", "work"])
def test_marketer_configured_targets(marketer_caller, target, kind):
    backend = expected_backend(target, kind)
    result = call(target, kind=kind)
    assert result["status"] == "completed" and result["backend"] == backend
    continued = call(target, conversation_id=result["conversation_id"])
    assert continued["backend"] == backend
    assert marketer_caller[1] == [(backend, target, "hello")] * 2
    assert session("close", result["conversation_id"])["status"] == "closed"


@pytest.mark.parametrize("target", ["assistant", "engineer", "creator", "writer", "image-creator", "arbitrary",
                                    "../creator", "http://127.0.0.1:9907"])
def test_marketer_arbitrary_targets_cannot_be_enabled(marketer_caller, target):
    home, calls = marketer_caller
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].append(target)
    config["a2a_agents"][target] = {"url": "http://127.0.0.1:9999"}
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in call(target)
    assert "error" in call(target, kind="work")
    assert not calls


@pytest.mark.parametrize("target", MARKETER_TARGETS)
@pytest.mark.parametrize("kind", ["inquiry", "work"])
def test_marketer_revoked_targets_cannot_dispatch(marketer_caller, target, kind):
    home, calls = marketer_caller
    result = call(target, kind=kind)
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].remove(target)
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in call(target, kind=kind)
    assert "error" in call(target, conversation_id=result["conversation_id"])
    for action in ["status", "close"]:
        assert "error" in session(action, result["conversation_id"])
    assert session("list") == []
    assert len(calls) == 1


@pytest.mark.parametrize("target", MARKETER_TARGETS)
def test_marketer_unconfigured_targets_cannot_dispatch(marketer_caller, target):
    home, calls = marketer_caller
    (home / "config.yaml").write_text("{}")
    assert "error" in call(target)
    assert "error" in call(target, kind="work")
    assert not calls


@pytest.mark.parametrize("target", MARKETER_TARGETS)
def test_marketer_inbound_cannot_launch_work(marketer_caller, monkeypatch, target):
    home, calls = marketer_caller
    monkeypatch.setattr(p, "_scope", lambda: (home, "marketer-owner", False, True))
    assert "reissue" in call(target, kind="work")["error"]
    assert not calls
    if target in PEERS:
        assert call(target)["backend"] == "a2a"
    else:  # no endpoint: an inbound turn cannot open a resident conversation either
        assert "reissue" in call(target)["error"] and not calls


def test_marketer_cross_profile_ownership_rejected(marketer_caller, monkeypatch):
    home, calls = marketer_caller
    data = call("researcher")
    cid = data["conversation_id"]
    monkeypatch.setattr(p, "_scope", lambda: (home, "marketer-owner-two", False, False))
    assert session("list") == []
    for action in ["status", "close"]:
        assert "error" in session(action, cid)
    assert "error" in call(conversation_id=cid)
    assert len(calls) == 1


def test_owner_and_profile_isolation(caller, monkeypatch):
    home, calls = caller
    data = call()
    cid = data["conversation_id"]
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-two", False, False))
    assert session("list") == []
    for action in ["status", "close"]:
        assert "error" in session(action, cid)
    assert "error" in call(conversation_id=cid)
    creator = home.parent / "creator"
    creator.mkdir()
    (creator / "config.yaml").write_text("specialist_call:\n  resident_targets: [researcher]\n")
    monkeypatch.setattr(p, "_scope", lambda: (creator, "owner-one", False, False))
    assert "error" in session("status", cid)
    assert "error" in call()
    assert call("researcher")["backend"] == "resident"
    assert len(calls) == 2


@pytest.mark.parametrize("backend", ["a2a", "resident"])
def test_policy_rechecked_on_every_operation(caller, backend):
    home, calls = caller
    data = call(kind="work" if backend == "resident" else "inquiry")
    (home / "config.yaml").write_text("specialist_call: {resident_targets: []}\n")
    for action in ["status", "close"]:
        assert "error" in session(action, data["conversation_id"])
    assert session("list") == []
    assert "error" in call(conversation_id=data["conversation_id"])
    assert len(calls) == 1


@pytest.mark.parametrize("field,value", [("url", "http://localhost:9999"), ("tenant", "another-agent")])
def test_changed_endpoint_does_not_fallback(caller, field, value):
    home, calls = caller
    data = call()
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["a2a_agents"]["creator"][field] = value
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in call(conversation_id=data["conversation_id"])
    assert len(calls) == 1


def test_timeout_is_unknown_no_second_dispatch(caller, monkeypatch):
    calls = []

    def timeout(*args):
        calls.append(1)
        raise TimeoutError("not proof of remote cancellation")

    monkeypatch.setattr(p, "_a2a", timeout)
    result = call()
    assert result["status"] == "unknown"
    assert result["context_id"] and result["job_id"]
    assert "error" in call(conversation_id=result["conversation_id"])
    assert "error" in session("close", result["conversation_id"])
    assert calls == [1]


def test_inbound_rejects_work_and_resident_before_launch(caller, monkeypatch):
    home, calls = caller
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-one", False, True))
    assert "reissue" in call(kind="work")["error"]
    assert "reissue" in call("searcher")["error"]
    assert not calls
    assert call()["status"] == "completed"


@pytest.mark.parametrize("value", ["..", "../../other", "http://host", "", "f" * 31])
def test_bad_session_paths(caller, value):
    assert "error" in session("status", value)


def test_identity_cannot_be_supplied(caller):
    assert "error" in call(profile="assistant")
    assert "error" in call(home="/tmp", owner="owner-one")
    assert not caller[1]


def test_initial_kind_must_be_explicit(caller):
    result = json.loads(p.specialist_call({"target": "creator", "message": "render this"}))
    assert "Initial calls require" in result["error"]
    assert not caller[1]
    started = call(kind="work")
    continued = json.loads(p.specialist_call({"target": "creator", "message": "next",
                                            "conversation_id": started["conversation_id"]}))
    assert continued["backend"] == "resident" and continued["status"] == "completed"


def background(caller, monkeypatch):
    home, _ = caller
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-one", True, False))
    commands = []

    def terminal(**kwargs):
        commands.append(kwargs)
        return json.dumps({"session_id": "process-one", "notify_on_complete": True})

    import tools.terminal_tool
    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", terminal)
    return commands


def test_background_receipt_locks_and_runner(caller, monkeypatch):
    commands = background(caller, monkeypatch)
    result = call(message="untrusted ' ; $(whoami)")
    cid = result["conversation_id"]
    command = commands[0]
    assert command["background"] and command["notify_on_complete"] and command["_host_local"]
    assert command["task_id"] == "task-owner"
    assert "untrusted" not in command["command"]
    assert "error" in call(conversation_id=cid)
    request = Path(shlex.split(command["command"])[-1])
    assert request.stat().st_mode & 0o777 == 0o600
    assert request.parent.stat().st_mode & 0o777 == 0o700
    with p._locked(request.parent, cid):
        with pytest.raises(ValueError, match="busy"):
            p._run(request)
    assert p._run(request)["status"] == "completed"
    assert session("status", cid)["process_session_id"] == "process-one"
    assert not request.exists()
    with pytest.raises(FileNotFoundError):
        p._run(request)
    assert session("close", cid)["status"] == "closed"
    assert "error" in call(conversation_id=cid)


def test_runner_rechecks_policy_and_request_integrity(caller, monkeypatch):
    commands = background(caller, monkeypatch)
    result = call()
    path = Path(shlex.split(commands[0]["command"])[-1])
    req = p._read(path)
    req["owner"] = "spoofed"
    p._write(path, req)
    with pytest.raises(ValueError, match="another"):
        p._run(path)
    req["owner"] = "owner-one"
    req["message"] = "changed"
    p._write(path, req)
    with pytest.raises(ValueError, match="altered"):
        p._run(path)
    req["message"] = "hello"
    p._write(path, req)
    (caller[0] / "config.yaml").write_text("{}")
    assert p._run(path)["status"] == "failed"
    assert not caller[1]


def test_launch_exception_retains_queryable_identity(caller, monkeypatch):
    background(caller, monkeypatch)
    import tools.terminal_tool

    def broken(**kwargs):
        raise TimeoutError()

    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", broken)
    result = call()
    assert result["status"] == "unknown"
    assert result["conversation_id"] and not result["notify_on_complete"]
    assert session("status", result["conversation_id"])["status"] == "unknown"
    assert (caller[0] / "specialist-sessions" / (result["job_id"] + ".request")).exists()
    assert "error" in session("close", result["conversation_id"])
    assert "error" in call(conversation_id=result["conversation_id"])


@pytest.mark.parametrize("profile,platform,source,policy,matching,expected", [
    ("assistant", "local", "", "gui", True, True),
    ("creator", "local", "local", "gui", True, True),
    ("assistant", "local", "cli", "gui", True, None),
    ("assistant", "local", "", "gui", False, None),
    ("creator", "", "cli", None, True, False),
    ("creator", "local", "", None, True, False),  # a CLI that is a gateway client binds platform `local`
    ("assistant", "local", "telegram", "gui", True, None),
    ("creator", "a2a", "", None, True, False),
    ("assistant", "telegram", "", "gui", True, None),  # a retired messaging platform is never live
    ("creator", "discord", "discord", "gui", True, None),
    ("assistant", "telegram", "", None, True, None),
    ("writer", "telegram", "", None, True, None),
])
def test_actual_context_scope(tmp_path, monkeypatch, profile, platform, source, policy, matching, expected):
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    from gateway import session_context as sc

    home = tmp_path / "profiles" / profile
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "wrong"))
    app_policy(monkeypatch, policy)

    def check():
        token = set_hermes_home_override(home)
        sc.set_session_vars(platform=platform, source=source, profile=profile if matching else "wrong",
                            session_id="sid", session_key="key", chat_id="chat")
        try:
            if expected is None:
                with pytest.raises(ValueError):
                    p._scope()
            else:
                actual_home, owner, live, inbound = p._scope()
                assert actual_home == home
                assert live is expected
                assert inbound == (platform == "a2a")
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


def test_unbound_multiplex_cannot_use_process_routing(tmp_path, monkeypatch):
    from gateway import session_context as sc
    monkeypatch.setattr(sc, "_session_context_engaged", True)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "assistant"))
    monkeypatch.setenv("HERMES_SESSION_ID", "stale")
    with pytest.raises(ValueError, match="task-local"):
        contextvars.Context().run(p._scope)


def test_reset_context_sentinel_cannot_fall_back_to_inherited_route(tmp_path, monkeypatch):
    from gateway import session_context as sc
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    monkeypatch.setattr(sc, "_session_context_engaged", True)
    monkeypatch.setenv("HERMES_SESSION_ID", "stale-owner")
    monkeypatch.setenv("HERMES_SESSION_PLATFORM", "local")
    monkeypatch.setenv("HERMES_SESSION_PROFILE", "assistant")

    def check():
        token = set_hermes_home_override(tmp_path / "profiles" / "assistant")
        try:
            sc.reset_session_vars()
            with pytest.raises(ValueError, match="caller context"):
                p._scope()
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


def fake_turn_client(home, body):
    """A ``~/.config/bin/hermes-python`` under ``home`` that runs ``body`` instead of resident-turn.py:
    resident-session.sh resolves that path first, before PATH (the Hermes bootstrap puts its own
    launcher ahead of everything else there). Returns the HOME to run the shell under."""
    bindir = home / ".config" / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    (bindir / "hermes-python").write_text(f"#!{sys.executable}\n" + body)
    (bindir / "hermes-python").chmod(0o755)
    return home


@pytest.mark.parametrize("exit_code", [0, 3])
def test_runner_real_subprocess_scrubs_injected_scope(caller, monkeypatch, tmp_path, exit_code):
    commands = background(caller, monkeypatch)
    result = call(kind="work")
    # resident-session.sh runs the turn client on ~/.config/bin/hermes-python, resolved from an
    # isolated HOME before PATH (never the real resolver); a PATH decoy proves that path wins.
    user_home = tmp_path / "home"
    decoy = tmp_path / "path-bin"
    decoy.mkdir()
    (decoy / "hermes-python").write_text("#!/bin/sh\necho 'PATH hermes-python used' >&2\nexit 97\n")
    (decoy / "hermes-python").chmod(0o755)
    fake_turn_client(user_home, "import json, os, sys\n"
                     "print(json.dumps({'args': sys.argv[2:], 'env': {k:v for k,v in os.environ.items() "
                     "if k.startswith(('HERMES_', 'RESIDENT_')) or k == 'TURN_TIMEOUT'}}))\n"
                     "print('session_id: child-session', file=sys.stderr)\n"
                     f"sys.exit({exit_code})\n")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env = {**env, "HOME": str(user_home), "PATH": f"{decoy}:/usr/bin:/bin", "HERMES_PYTHON": "/not/a/binary",
           "HERMES_HOME": "/spoof/profiles/writer", "HERMES_SESSION_PROFILE": "writer",
           "HERMES_SESSION_PLATFORM": "local", "HERMES_SESSION_ID": "stale-owner",
           "HERMES_SESSION_SOURCE": "local", "HERMES_KANBAN_TASK": "spoofed",
           "RESIDENT_SESSION_DIR": str(tmp_path / "wrong"), "TURN_TIMEOUT": "0"}
    run = subprocess.run(shlex.split(commands[0]["command"]), env=env, capture_output=True, text=True, timeout=15)
    assert run.returncode == exit_code, run.stderr
    data = json.loads(run.stdout)
    assert data["status"] == ("completed" if exit_code == 0 else "failed")
    assert data["exit_code"] == exit_code
    if exit_code:
        assert "rc=3" in data["error"]
        assert "child-session" in Path(data["log"]).read_text()
        return
    assert data["resident_id"] == "child-session"
    child = json.loads(data["result"])
    assert child["args"][:2] == ["--profile", "creator"]
    # The client gets the target profile's home and nothing else of the caller's.
    assert child["env"]["HERMES_HOME"] == str(user_home / ".hermes" / "profiles" / "creator")
    assert not any(k.startswith("HERMES_") and k != "HERMES_HOME" for k in child["env"])
    assert child["env"]["RESIDENT_SESSION_DIR"] == str(caller[0] / "resident-sessions")
    assert child["env"]["TURN_TIMEOUT"] == "5400"
    registry = caller[0] / "resident-sessions" / (result["conversation_id"] + ".json")
    assert p._read(registry)["session_id"] == "child-session"
    assert not (tmp_path / "wrong").exists()

    # Execute a continuation synchronously through the real resident adapter,
    # as a one-shot CLI caller would, without using the terminal seam at all.
    monkeypatch.setattr(p, "_scope", lambda: (caller[0], "owner-one", False, False))
    monkeypatch.setattr(p, "_execute_sync", EXECUTE_SYNC)
    # The child runner loaded a fresh module; use that same implementation here.
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)
    monkeypatch.setattr(p, "_resident", fresh._resident)
    monkeypatch.setenv("HOME", env["HOME"])
    monkeypatch.setenv("PATH", env["PATH"])
    resumed = call(conversation_id=result["conversation_id"])
    assert resumed["status"] == "completed"
    assert "--resume" in json.loads(resumed["result"])["args"]
    assert len(commands) == 1


def test_registration_is_role_gated():
    for profile in ["assistant", "creator", "writer", "engineer", "marketer", "researcher", "searcher", "default",
                    "image-creator", "video-creator", "audio-creator"]:
        tools = []
        p.register(SimpleNamespace(profile_name=profile, register_tool=lambda **kw: tools.append(kw)))
        assert len(tools) == (2 if profile in p.TARGETS else 0)
        for tool in tools:
            assert tool["toolset"] == "specialist"
            assert tool["schema"]["parameters"]["additionalProperties"] is False


def test_progress_lines_show_the_kind_and_a_roster_target_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    p.register(SimpleNamespace(profile_name="assistant", register_tool=lambda **kw: None))
    line = lambda tool, **args: display.build_tool_preview(tool, args, max_len=0)
    assert line("specialist_call", target="writer", kind="work", message="the private brief") == "work → writer"
    assert line("specialist_call", target="writer", conversation_id="c1", message="more") == "continue → writer"
    assert line("specialist_call", target="someone@example.com", kind="inquiry", message="x") == "inquiry"
    assert line("specialist_call", target="not a profile", message="x") is None
    assert line("specialist_session", action="wait", group="client-comparison") == "wait"
    assert line("specialist_session", action="the private brief") is None


def test_a_local_roster_adds_private_callers_and_targets_and_removes_nothing(caller, tmp_path, monkeypatch):
    home, calls = caller
    local = tmp_path / "local_targets.json"
    local.write_text(json.dumps({"assistant": ["advisor"], "advisor": ["researcher", "searcher"]}))
    monkeypatch.setattr(p, "ROSTER", p._roster(p._local_targets(local)))
    merged = p._targets()
    assert merged["assistant"] == p.TARGETS["assistant"] | {"advisor"}
    assert merged["advisor"] == {"researcher", "searcher"} and merged["creator"] == p.TARGETS["creator"]
    tools = []
    p.register(SimpleNamespace(profile_name="advisor", register_tool=lambda **kw: tools.append(kw)))
    assert len(tools) == 2
    assert "resident_targets" in call("advisor")["error"]  # the caller's config must still enable it
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].append("advisor")
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert call("advisor", kind="work")["status"] == "completed"
    assert calls == [("resident", "advisor", "hello")]
    advisor = home.parent / "advisor"
    advisor.mkdir()
    (advisor / "config.yaml").write_text(yaml.safe_dump({"specialist_call": {"resident_targets": ["researcher",
                                                                                                    "writer"]}}))
    monkeypatch.setattr(p, "_scope", lambda: (advisor, "advisor-owner", False, False))
    assert call("researcher", kind="work")["status"] == "completed"
    assert "not permitted" in call("writer", kind="work")["error"]


@pytest.mark.parametrize("content", [
    "not json", "[]", '{"assistant": "advisor"}', '{"Advisor": ["researcher"]}', '{"advisor": ["advisor"]}',
    '{"advisor": ["../writer"]}', '{"default": ["researcher"]}', '{"advisor": ["default"]}',
    '{"advisor": [1]}', '{"assistant": ["advisor"], "advisor": ["http://127.0.0.1:9999"]}',
])
def test_a_malformed_local_roster_adds_nothing(tmp_path, monkeypatch, content):
    local = tmp_path / "local_targets.json"
    local.write_text(content)
    assert p._roster(p._local_targets(local)) == p.TARGETS


def test_the_roster_is_read_once_so_a_later_write_widens_nothing(caller, tmp_path, monkeypatch):
    home, calls = caller
    local = tmp_path / "local_targets.json"
    monkeypatch.setattr(p, "LOCAL_TARGETS", local)
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].append("advisor")
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    local.write_text(json.dumps({"assistant": ["advisor"]}))  # written while the process runs
    assert "not permitted" in call("advisor", kind="work")["error"]
    assert not calls and p._local_targets() == {"assistant": {"advisor"}}  # only a reload would read it


def test_the_local_roster_lives_in_the_root_home_plugin_data():
    # One roster for every profile, outside the repository: nothing private lands in the tree.
    assert LOCAL_TARGETS == Path.home() / ".hermes" / "plugin-data" / "specialist-call" / "local_targets.json"
    assert not LOCAL_TARGETS.is_relative_to(PLUGIN.parents[4])


@pytest.mark.parametrize("state,status", [
    ("TASK_STATE_COMPLETED", "completed"),
    ("TASK_STATE_INPUT_REQUIRED", "input_required"),
    ("TASK_STATE_REJECTED", "failed"),
    ("TASK_STATE_FAILED", "unknown"),
    ("TASK_STATE_WORKING", "unknown"),
])
def test_real_a2a_wire_and_structured_identity(caller, monkeypatch, state, status):
    from plugins.platforms.a2a import protocol
    monkeypatch.setattr(p, "_a2a", A2A)
    sent = []

    def open_request(request, timeout):
        body = json.loads(request.data)
        sent.append((request, timeout, body))
        context_id = body["params"]["message"]["contextId"]
        payload = protocol.build_task("server-task", context_id, state,
                                      "reply text claiming context FAKE must not affect routing")
        response = {"jsonrpc": "2.0", "id": body["id"], "result": {"task": payload}}
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(p.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=open_request))
    result = call()
    assert result["status"] == status
    assert result["backend_id"] == "server-task"
    request, timeout, body = sent[0]
    assert request.full_url == "http://127.0.0.1:9903"
    assert timeout == 2 and request.method == "POST"
    assert body["method"] == "SendMessage"
    assert body["id"] == result["job_id"]
    assert body["params"]["message"]["contextId"] == result["context_id"]
    assert len(sent) == 1
    if status == "unknown":
        assert "error" in call(conversation_id=result["conversation_id"])
        assert len(sent) == 1


@pytest.mark.parametrize("problem", ["timeout", "wrong_id", "wrong_context", "rpc_error"])
def test_a2a_uncertain_transport_never_dispatches_again(caller, monkeypatch, problem):
    monkeypatch.setattr(p, "_a2a", A2A)
    sent = []

    def open_request(request, timeout):
        body = json.loads(request.data)
        sent.append(body)
        if problem == "timeout":
            raise TimeoutError()
        response = {"id": "wrong" if problem == "wrong_id" else body["id"],
                    "result": {"message": {"messageId": "server-id", "contextId": "wrong"}}}
        if problem == "rpc_error":
            response["error"] = {"code": -32603, "message": "Internal error"}
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(p.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=open_request))
    result = call()
    assert result["status"] == "unknown"
    assert not caller[1]
    assert "error" in call(conversation_id=result["conversation_id"])
    assert len(sent) == 1


def test_redirect_is_refused():
    with pytest.raises(ValueError, match="redirect"):
        p._NoRedirect().redirect_request(None, None, 302, "", {}, "http://other")


def test_initial_and_continuation_are_locked_during_dispatch(caller, monkeypatch):
    seen = []

    def dispatch(home, data, message):
        cid = data["conversation_id"]
        assert "error" in call(conversation_id=cid, kind="work")
        assert "error" in session("close", cid)
        assert session("status", cid)["status"] == "running"
        seen.append(cid)
        data.update(status="completed", resident_id="sid")

    monkeypatch.setattr(p, "_resident", dispatch)
    result = call(kind="work")
    assert result["status"] == "completed"
    assert call(conversation_id=result["conversation_id"])["status"] == "completed"
    assert seen == [result["conversation_id"]] * 2


def test_registry_symlink_is_refused(caller, tmp_path):
    home, calls = caller
    other = tmp_path / "other"
    other.mkdir()
    (home / "specialist-sessions").symlink_to(other, target_is_directory=True)
    assert "error" in call()
    assert not calls and not list(other.iterdir())


def test_live_requires_explicit_home_and_async_support(tmp_path, monkeypatch):
    from gateway import session_context as sc
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    home = tmp_path / "profiles" / "assistant"
    monkeypatch.setenv("HERMES_HOME", str(home))
    app_policy(monkeypatch)

    def check():
        sc.set_session_vars(platform="local", profile="assistant", session_id="sid", session_key="key", chat_id="chat")
        with pytest.raises(ValueError, match="profile home"):
            p._scope()
        token = set_hermes_home_override(home)
        try:
            assert p._scope()[2] is True
            sc.declare_stateless_channel()
            assert p._scope()[2] is False
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


@pytest.mark.parametrize("platform", ["telegram", "discord"])
@pytest.mark.parametrize("policy", ["gui", None])
def test_a_retired_messaging_caller_is_never_live(tmp_path, monkeypatch, platform, policy):
    from gateway import session_context as sc
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    home = tmp_path / "profiles" / "assistant"
    monkeypatch.setenv("HERMES_HOME", str(home))
    app_policy(monkeypatch, policy)

    def check():
        token = set_hermes_home_override(home)
        try:
            sc.set_session_vars(platform=platform, source=platform, profile="assistant", session_id="sid",
                                session_key="key", chat_id="chat")
            with pytest.raises(ValueError, match="Unverified caller delivery context"):
                p._scope()
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


def test_cli_has_no_ambient_async_promise(tmp_path, monkeypatch):
    from gateway import session_context as sc
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    for name in sc._VAR_MAP:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "creator"))
    monkeypatch.setenv("HERMES_SESSION_ID", "nested-sid")
    monkeypatch.setenv("HERMES_SESSION_SOURCE", "cli")
    assert contextvars.Context().run(p._scope)[2:] == (False, False)


def app_policy(monkeypatch, source="gui"):
    """The frozen launch policy the gateway binds for a turn, as `_scope` reads it (None: no policy)."""
    from gateway import session_policy
    monkeypatch.setattr(session_policy, "active_policy", lambda: SimpleNamespace(source=source) if source else None)


# (policy source, platform, source, session key, chat id, matching profile, stateless channel) -> live,
# or None where the caller is refused. An app chat that cannot be verified live is not refused:
# `local` is an accepted polling context, as for a CLI that is a gateway client. A messaging
# platform is refused whatever the policy says.
@pytest.mark.parametrize("policy,platform,source,key,chat,matching,stateless,expected", [
    ("gui", "local", "", "key", "chat", True, False, True),
    ("gui", "local", "local", "key", "chat", True, False, True),
    (None, "local", "", "key", "chat", True, False, False),
    ("cli", "local", "", "key", "chat", True, False, False),
    ("tui", "local", "", "key", "chat", True, False, False),
    ("gui", "local", "", "key", "chat", False, False, None),
    ("gui", "local", "", "", "chat", True, False, False),
    ("gui", "local", "", "key", "", True, False, False),
    ("gui", "local", "", "key", "chat", True, True, False),
    ("gui", "local", "cli", "key", "chat", True, False, None),
    ("gui", "", "", "key", "chat", True, False, False),
    ("gui", "", "gui", "key", "chat", True, False, None),
    ("gui", "cli", "", "key", "chat", True, False, False),
    ("gui", "telegram", "", "key", "chat", True, False, None),
    ("gui", "discord", "discord", "key", "chat", True, False, None),
    ("gui", "slack", "", "key", "chat", True, False, None),
])
def test_app_chat_context_scope(tmp_path, monkeypatch, policy, platform, source, key, chat, matching, stateless,
                                expected):
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    from gateway import session_context as sc

    home = tmp_path / "profiles" / "assistant"
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "wrong"))
    app_policy(monkeypatch, policy)

    def check():
        token = set_hermes_home_override(home)
        sc.set_session_vars(platform=platform, source=source, profile="assistant" if matching else "wrong",
                            session_id="agent-1", session_key=key, chat_id=chat)
        if stateless:
            sc.declare_stateless_channel()
        p._TURN_SESSION.set("turn-1")
        try:
            if expected is None:
                with pytest.raises(ValueError):
                    p._scope()
                return
            actual_home, owner, live, inbound = p._scope()
            assert actual_home == home and live is expected and not inbound
            assert owner["session_id"] == "agent-1"
            assert owner.get("turn_session_id") == ("turn-1" if live else None)
            assert owner.get("surface") == (p.APP_SURFACE if live else None)
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


def test_an_app_chat_without_a_task_scoped_home_is_refused(tmp_path, monkeypatch):
    from gateway import session_context as sc
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "profiles" / "assistant"))
    app_policy(monkeypatch)

    def check():
        sc.set_session_vars(platform="local", profile="assistant", session_id="sid", session_key="key", chat_id="chat")
        with pytest.raises(ValueError, match="profile home"):
            p._scope()

    contextvars.Context().run(check)


def test_owner_matching_is_exact_except_for_an_app_conversation_older_than_live_app_chats():
    base = {"profile": "assistant", "session_id": "s", "routing_digest": "d"}
    app = {**base, "surface": p.APP_SURFACE, "turn_session_id": "t"}
    assert p._owner_matches(app, app) and p._owner_matches(base, base)
    assert p._owner_matches(base, app)
    # A caller without the app mark, a plain CLI included, never inherits a record that lacks a turn id.
    assert not p._owner_matches(base, {**base, "turn_session_id": "t"})
    assert not p._owner_matches(app, base)
    assert not p._owner_matches({**base, "turn_session_id": "old"}, app)
    assert not p._owner_matches({**base, "routing_digest": "other"}, app)
    assert not p._owner_matches(base, {**app, "session_id": "other"})
    assert not p._owner_matches(base, "owner-one")


@pytest.fixture
def app_chat(tmp_path, monkeypatch):
    """A gateway-hosted Hermes app chat of the Assistant calling Creator, with the terminal tool and the
    resident turn stubbed. `bind(chat, policy)` binds the chat's session context in the current context."""
    import tools.process_registry as registry
    import tools.terminal_tool
    from gateway import session_context as sc
    from hermes_constants import set_hermes_home_override

    home = tmp_path / "profiles" / "assistant"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text(yaml.safe_dump({"specialist_call": {"resident_targets": ["creator"]}}))
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    monkeypatch.setattr(p, "_execute_sync", p._run)
    monkeypatch.setattr(p, "_resident", lambda home, data, message: data.update(
        status="completed", resident_id="resident-sid", result="reply"))
    launches, consumed = [], []

    def terminal(**kwargs):
        launches.append(kwargs)
        return json.dumps({"session_id": f"process-{len(launches)}", "notify_on_complete": True})

    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", terminal)
    monkeypatch.setattr(registry, "process_registry",
                        SimpleNamespace(wait=lambda process_id, timeout=None: consumed.append(process_id)))
    handlers = {}
    p.register(SimpleNamespace(profile_name="assistant",
                               register_tool=lambda **kw: handlers.update({kw["name"]: kw["handler"]})))

    def bind(chat="chat-1", policy="gui", platform="local"):
        set_hermes_home_override(home)
        sc.set_session_vars(platform=platform, chat_id=chat, session_key=f"agent:assistant:local:dm:{chat}",
                            profile="assistant")
        app_policy(monkeypatch, policy)

    def run(name, args, turn="turn-1", agent="agent-1"):
        return json.loads(handlers[name](args, task_id=turn, session_id=agent))

    def settle(index):
        return p._run(Path(shlex.split(launches[index]["command"])[-1]))

    return SimpleNamespace(home=home, bind=bind, run=run, settle=settle, launches=launches, consumed=consumed)


WORK = {"target": "creator", "message": "make it", "kind": "work"}


def test_an_app_chat_gets_the_accepted_job_and_keeps_its_conversation(app_chat):
    def check():
        app_chat.bind()
        first = app_chat.run("specialist_call", WORK)
        cid = first["conversation_id"]
        assert first["status"] == "accepted" and first["notify_on_complete"] is True
        launch = app_chat.launches[0]
        assert launch["background"] and launch["notify_on_complete"] and launch["_host_local"]
        assert launch["task_id"] == "turn-1"
        owner = p._read(app_chat.home / "specialist-sessions" / (cid + ".json"))["owner"]
        assert owner["surface"] == p.APP_SURFACE and owner["turn_session_id"] == "turn-1"
        assert app_chat.settle(0)["status"] == "completed"
        status = {"action": "status", "conversation_id": cid}
        assert app_chat.run("specialist_session", status)["status"] == "completed"
        assert [r["conversation_id"] for r in app_chat.run("specialist_session", {"action": "list"})] == [cid]
        # The same chat continues it as another accepted job.
        again = app_chat.run("specialist_call", {**WORK, "conversation_id": cid, "message": "next"})
        assert again["status"] == "accepted" and again["notify_on_complete"] is True
        assert len(app_chat.launches) == 2

    contextvars.Context().run(check)


@pytest.mark.parametrize("who", ["reset turn", "reset agent", "another chat", "no policy", "no agent"])
def test_an_app_conversation_reaches_nobody_but_its_owning_chat(app_chat, who):
    def check():
        app_chat.bind()
        cid = app_chat.run("specialist_call", WORK)["conversation_id"]
        app_chat.settle(0)
        status = {"action": "status", "conversation_id": cid}
        close = {"action": "close", "conversation_id": cid}
        cancel = {"action": "cancel", "conversation_id": cid}
        wait = {"action": "wait", "conversation_id": cid}
        mine = app_chat.run("specialist_session", status)
        assert mine["status"] == "completed"
        if who == "another chat":
            app_chat.bind("chat-2")
        elif who == "no policy":
            app_chat.bind(policy=None)  # a CLI or TUI client of the same gateway chat route
        kwargs = {"reset turn": dict(turn="reset-turn"), "reset agent": dict(agent="reset-agent"),
                  "no agent": dict(agent=None)}.get(who, {})
        for args in (status, close, cancel, wait):
            assert "error" in app_chat.run("specialist_session", args, **kwargs)
        assert "error" in app_chat.run("specialist_call", {**WORK, "conversation_id": cid}, **kwargs)
        listed = app_chat.run("specialist_session", {"action": "list"}, **kwargs)
        assert listed == [] or "error" in listed  # no agent session: no scope at all
        assert len(app_chat.launches) == 1

    contextvars.Context().run(check)


def test_an_app_conversation_opened_before_app_chats_were_live_stays_readable(app_chat):
    def check():
        app_chat.bind(policy=None)  # how an app chat was handled: polling, no turn id, no surface mark
        opened = app_chat.run("specialist_call", WORK)
        cid = opened["conversation_id"]
        assert opened["status"] == "completed" and not app_chat.launches
        owner = p._read(app_chat.home / "specialist-sessions" / (cid + ".json"))["owner"]
        assert "surface" not in owner and "turn_session_id" not in owner
        app_chat.bind("chat-2")
        assert "error" in app_chat.run("specialist_session", {"action": "status", "conversation_id": cid})
        app_chat.bind()
        assert app_chat.run("specialist_session", {"action": "status", "conversation_id": cid})["status"] == "completed"
        assert [r["conversation_id"] for r in app_chat.run("specialist_session", {"action": "list"})] == [cid]
        again = app_chat.run("specialist_call", {**WORK, "conversation_id": cid, "message": "next"})
        assert again["status"] == "accepted"
        assert app_chat.settle(0)["status"] == "completed"
        assert "error" in app_chat.run("specialist_session", {"action": "status", "conversation_id": cid},
                                       turn="reset-turn")

    contextvars.Context().run(check)


@pytest.mark.parametrize("platform", ["telegram", "discord"])
def test_a_retired_messaging_caller_launches_nothing(app_chat, platform):
    def check():
        app_chat.bind(platform=platform)
        refused = app_chat.run("specialist_call", WORK)
        assert "Unverified caller delivery context" in refused["error"]
        assert "error" in app_chat.run("specialist_session", {"action": "list"})
        assert not app_chat.launches
        assert not list((app_chat.home / "specialist-sessions").glob("*.json"))

    contextvars.Context().run(check)


def test_wait_in_an_app_chat_marks_the_completion_consumed_once(app_chat):
    def check():
        app_chat.bind()
        cid = app_chat.run("specialist_call", WORK)["conversation_id"]
        app_chat.settle(0)
        waited = app_chat.run("specialist_session", {"action": "wait", "conversation_id": cid})
        assert waited["pending"] == [] and waited["conversations"][0]["status"] == "completed"
        # The runner's process is the one the gateway watcher would otherwise wake this chat for.
        assert app_chat.consumed == ["process-1"]

    contextvars.Context().run(check)


def test_profile_configuration_and_plugin_api():
    from hermes_cli.plugins import PluginContext
    import inspect

    root = PLUGIN.parents[3]
    manifest = yaml.safe_load(PLUGIN.with_name("plugin.yaml").read_text())
    assert manifest["name"] == "specialist-call" and manifest["kind"] == "standalone"
    paths = [root / "profiles/assistant/config.example.yaml", root / "profiles/creator/config.example.yaml"]
    for path in paths:
        config = yaml.safe_load(path.read_text())
        assert "specialist-call" in config["plugins"]["enabled"]
        assert "specialist" in config["toolsets"]
        assert set(config["specialist_call"]["resident_targets"]) == p.TARGETS[path.parent.name]
        platforms = config["platform_toolsets"]
        if path.parent.name == "creator":
            # advisor without a bot: only the CLI and A2A surfaces carry tools
            assert platforms.get("telegram", []) == [] and platforms.get("discord", []) == []
            assert platforms["a2a"] == platforms["cli"]
        else:
            # inbound A2A gets neither local inspection, this Mac's audio, the registry, nor
            # Hyperliquid or Stripe (each refuses A2A on the Assistant), nor the
            # user's past conversations (session_search is for the chats with the user), nor
            # OpenCode runs (a run binds to a conversation with the user)
            assert platforms["a2a"] == [
                tool for tool in platforms["cli"]
                if tool not in {"media_inspect", "screen_listen", "workspace_registry", "hyperliquid_access",
                                "stripe_access", "session_search",
                                "opencode-tools-service", "opencode-tools-run", "opencode-tools-request",
                                "opencode-tools-instruction", "opencode-tools-worktree",
                                "opencode-tools-history"}
            ]
            assert "workspace_registry" not in platforms["a2a"]
        for tools in [config["toolsets"], *platforms.values()]:
            assert "a2a" not in tools
            if tools:
                assert "specialist" in tools
        registered = []
        p.register(SimpleNamespace(profile_name=path.parent.name, register_tool=lambda **kw: registered.append(kw)))
        for tool in registered:
            inspect.signature(PluginContext.register_tool).bind(None, **tool)


def test_same_session_key_does_not_merge_owners(tmp_path, monkeypatch):
    from gateway import session_context as sc
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    app_policy(monkeypatch)

    def owner(profile, session_id, chat_id):
        token = set_hermes_home_override(tmp_path / "profiles" / profile)
        try:
            sc.set_session_vars(platform="local", profile=profile, session_id=session_id,
                                session_key="same-key", chat_id=chat_id)
            return p._scope()[1]
        finally:
            reset_hermes_home_override(token)

    owners = [contextvars.Context().run(owner, *args) for args in [
        ("assistant", "session-one", "chat-one"), ("assistant", "session-two", "chat-one"),
        ("assistant", "session-one", "chat-two"), ("creator", "session-one", "chat-one"),
    ]]
    assert len({item["routing_digest"] for item in owners}) == 4
    assert owners[0]["session_id"] == "session-one"


@pytest.mark.parametrize("mode,allowed", [("single", True), ("config", False), ("env", False),
                                         ("ambiguous", False), ("runtime", False), ("mismatch", False),
                                         ("config_ambiguous", False), ("config_string_false", True)])
def test_registered_single_profile_gateway(tmp_path, monkeypatch, mode, allowed):
    from gateway import session_context as sc
    from agent import secret_scope
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    home = tmp_path / "profiles" / "assistant"
    home.mkdir(parents=True)
    # A YAML bool for single/config; a string the runtime's token parser sees for the others.
    flag = {"config": "true", "config_ambiguous": "maybe", "config_string_false": "'false'"}.get(mode, "false")
    (home / "config.yaml").write_text("gateway:\n  multiplex_profiles: " + flag)
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr(secret_scope, "is_multiplex_active", lambda: mode == "runtime")
    monkeypatch.setenv("GATEWAY_MULTIPLEX_PROFILES", {"env": "true", "ambiguous": "not-a-bool"}.get(mode, ""))
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    app_policy(monkeypatch)

    def check():
        token = set_hermes_home_override(None)
        try:
            tools = []
            p.register(SimpleNamespace(profile_name="assistant", register_tool=lambda **kw: tools.append(kw)))
            sc.set_session_vars(platform="local", source="", profile="creator" if mode == "mismatch" else "",
                                session_id="gateway-session", session_key="gateway-key", chat_id="chat")
            original = p.specialist_call
            # Exercise the registration closure and the real upstream ContextVars,
            # stopping at the scope boundary so this test cannot launch a process.
            found = []
            monkeypatch.setattr(p, "specialist_call", lambda *a, **kw: found.append(p._scope()))
            tools = []
            p.register(SimpleNamespace(profile_name="assistant", register_tool=lambda **kw: tools.append(kw)))
            if allowed:
                tools[0]["handler"]({})
                assert found[0][0] == home and found[0][2] is True
            else:
                with pytest.raises(ValueError):
                    tools[0]["handler"]({})
            monkeypatch.setattr(p, "specialist_call", original)
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


@pytest.mark.parametrize("status,expected", [(s, "failed") for s in
    ["blocked", "rejected", "error", "pending_approval", "disabled", "degraded"]])
def test_terminal_rejection_is_persisted_and_closable(caller, monkeypatch, status, expected):
    background(caller, monkeypatch)
    import tools.terminal_tool
    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", lambda **kw: json.dumps({"status": status, "exit_code": -1, "error": "refused"}))
    result = call(kind="work")
    assert result["status"] == expected and not result["notify_on_complete"]
    root = caller[0] / "specialist-sessions"
    data = p._read(root / (result["conversation_id"] + ".json"))
    assert data["status"] == expected
    assert (root / (result["job_id"] + ".request")).exists() == (expected == "unknown")
    closed = session("close", result["conversation_id"])
    if expected == "failed":
        assert closed["status"] == "closed"
    else:
        assert "error" in closed


@pytest.mark.parametrize("problem", ["url", "port", "auth", "refused", "dns", "read_timeout", "spawn"])
def test_preflight_vs_uncertain_failures(caller, monkeypatch, problem):
    home, calls = caller
    monkeypatch.setattr(p, "_a2a", A2A)
    config = yaml.safe_load((home / "config.yaml").read_text())
    if problem == "url":
        config["a2a_agents"]["creator"]["url"] = "file:///tmp/agent"
    if problem == "port":
        config["a2a_agents"]["creator"]["url"] = "http://localhost:bad"
    if problem == "auth":
        config["a2a_agents"]["creator"]["auth"] = {"type": "wrong"}
    (home / "config.yaml").write_text(yaml.safe_dump(config))

    def open_request(*a, **kw):
        if problem == "refused":
            raise urllib.error.URLError(ConnectionRefusedError())
        if problem == "dns":
            raise urllib.error.URLError(socket.gaierror())
        if problem == "read_timeout":
            raise TimeoutError()
        pytest.fail("Preflight attempted HTTP")

    monkeypatch.setattr(p.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=open_request))
    if problem == "spawn":
        monkeypatch.setattr(p, "_resident", RESIDENT_IMPL)
        monkeypatch.setattr(p.subprocess, "Popen", lambda *a, **kw: (_ for _ in ()).throw(FileNotFoundError()))
    result = call(kind="work" if problem == "spawn" else "inquiry")
    expected = "unknown" if problem == "read_timeout" else "failed"
    assert result["status"] == expected
    assert session("status", result["conversation_id"])["status"] == expected
    if expected == "failed":
        assert session("close", result["conversation_id"])["status"] == "closed"
    else:
        assert "error" in session("close", result["conversation_id"])
    assert not calls


def test_list_keeps_healthy_rows_when_one_target_is_revoked(caller):
    home, _ = caller
    revoked = call()
    healthy = call("writer", kind="work")
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"].remove("creator")
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert [row["conversation_id"] for row in session("list")] == [healthy["conversation_id"]]
    assert "error" in call(conversation_id=revoked["conversation_id"])


def test_sync_runner_spawn_failure_is_failed_and_closable(caller, monkeypatch):
    monkeypatch.setattr(p, "_execute_sync", EXECUTE_SYNC)
    monkeypatch.setattr(p.subprocess, "Popen", lambda *a, **kw: (_ for _ in ()).throw(FileNotFoundError()))
    result = call(kind="work")
    assert result["status"] == "failed"
    assert session("status", result["conversation_id"])["status"] == "failed"
    assert session("close", result["conversation_id"])["status"] == "closed"
    assert not caller[1]


@pytest.mark.parametrize("envelope,expected", [
    ({"error": "invalid tool arguments"}, "failed"),
    ({"output": "", "exit_code": -1, "error": "spawn/registration failure"}, "unknown"),
    ({"status": "error", "exit_code": -1, "error": "refused"}, "failed"),
    ({"status": "error", "exit_code": -1, "error": "process exists", "pid": 123}, "unknown"),
    ({"error": "process exists", "pid": 123}, "unknown"),
    ({"status": "error", "exit_code": -1, "session_id": "process-one"}, "accepted"),
])
def test_terminal_failure_envelopes(caller, monkeypatch, envelope, expected):
    background(caller, monkeypatch)
    import tools.terminal_tool
    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", lambda **kw: json.dumps(envelope))
    result = call(kind="work")
    assert result["status"] == expected
    assert session("status", result["conversation_id"])["status"] == expected
    request = caller[0] / "specialist-sessions" / (result["job_id"] + ".request")
    assert request.exists() == (expected in {"unknown", "accepted"})
    closed = session("close", result["conversation_id"])
    assert (closed.get("status") == "closed") == (expected == "failed")


@pytest.mark.parametrize("mutated", ["completed", "failed", "input_required"])
def test_post_dispatch_exception_cannot_become_retryable(caller, monkeypatch, mutated):
    def fail_after_dispatch(home, data, message):
        data.update(status=mutated, result="backend ran")
        raise OSError("registry read or process wait failed after execution")

    monkeypatch.setattr(p, "_resident", fail_after_dispatch)
    result = call(kind="work")
    assert result["status"] == "unknown"
    assert session("status", result["conversation_id"])["status"] == "unknown"
    assert "error" in call(conversation_id=result["conversation_id"])
    assert "error" in session("close", result["conversation_id"])


def test_sync_exit_reconciliation_reads_under_lock(caller, monkeypatch):
    commands = background(caller, monkeypatch)
    accepted = call(kind="work")
    path = Path(shlex.split(commands[0]["command"])[-1])
    record = path.parent / (accepted["conversation_id"] + ".json")
    state = p._read(record)
    state["status"] = "running"
    p._write(record, state)
    real_lock = p._locked

    @__import__("contextlib").contextmanager
    def completed_before_lock(root, cid):
        current = p._read(record)
        current.update(status="completed", result="newer durable result")
        p._write(record, current)
        with real_lock(root, cid):
            yield

    monkeypatch.setattr(p, "_locked", completed_before_lock)
    monkeypatch.setattr(p.subprocess, "Popen", lambda *a, **kw: SimpleNamespace(returncode=0, wait=lambda timeout=None: 0))
    result = EXECUTE_SYNC(path)
    assert result["status"] == "completed" and result["result"] == "newer durable result"
    assert p._read(record)["status"] == "completed"


def _call_path():
    """The runtime's tool call path and its ``CallIds``: ``tools.calls`` with ``tools.context``,
    or ``model_tools`` on an older runtime. The older one is used only when those modules (or the
    name) are absent; an import failing inside them propagates."""
    try:
        calls = importlib.import_module("tools.calls")
        context = importlib.import_module("tools.context")
    except ModuleNotFoundError as exc:
        if exc.name not in ("tools.calls", "tools.context"):
            raise
        calls = context = None
    if calls is not None and hasattr(context, "CallIds"):
        return calls, context.CallIds
    import model_tools
    return model_tools, model_tools._CallIds


@pytest.mark.parametrize("profile,target", [("assistant", "creator"), *[("assistant", t) for t in HANDS_TARGETS], *[("creator", t) for t in CREATOR_TARGETS]])
def test_real_framework_dispatch_fresh_cached_and_reset_gateway(tmp_path, monkeypatch, profile, target):
    from gateway import session_context as sc
    # The defining module, not agent.agent_init: that one runs the process bootstrap, which swaps
    # the test interpreter's site-packages for the runtime's own and strands later imports.
    from agent.agent_init_session import _publish_session_id
    from tools.registry import ToolRegistry
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    import tools.terminal_tool

    call_path, CallIds = _call_path()

    home = tmp_path / "profiles" / profile
    home.mkdir(parents=True)
    (home / "config.yaml").write_text(yaml.safe_dump({"specialist_call": {"resident_targets": [target]}}))
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HERMES_SESSION_ID", "wrong-process-session")
    monkeypatch.delenv("GATEWAY_MULTIPLEX_PROFILES", raising=False)
    monkeypatch.setattr(sc, "_session_context_engaged", False)
    registry = ToolRegistry()
    monkeypatch.setattr(call_path, "registry", registry)
    stamps = []

    def terminal(**kw):
        from tools.terminal_tool_background import _stamp_gateway_routing
        process = SimpleNamespace()
        _stamp_gateway_routing(process, sc.get_session_env)
        stamps.append(process.parent_session_id)
        assert process.watcher_chat_id == "chat1"
        p._run(Path(shlex.split(kw["command"])[-1]))
        return json.dumps({"session_id": "process", "notify_on_complete": True})

    monkeypatch.setattr(tools.terminal_tool, "terminal_tool", terminal)
    monkeypatch.setattr(p, "_resident", lambda home, data, message: data.update(status="completed", result="reply"))

    def dispatch(name, args, sid="agent-session", turn="turn-session"):
        return json.loads(call_path._execute_tool(
            name, args, args, CallIds(task_id=turn, session_id=sid),
            user_task=None, enabled_tools=None, skip_tool_execution_middleware=True))

    def bind():
        # Exact gateway shape: no session_id passed by _set_session_env.
        sc.set_session_vars(platform="local", chat_id="chat1", session_key="k", profile="")
        app_policy(monkeypatch)
        assert sc.get_session_env("HERMES_SESSION_ID") == ""

    def check():
        token = set_hermes_home_override(None)
        try:
            p.register(SimpleNamespace(profile_name=profile, register_tool=registry.register))
            bind()
            _publish_session_id("agent-session")  # fresh AIAgent constructor path
            first = dispatch("specialist_call", {"target": target, "message": "work", "kind": "work"})
            assert first["status"] == "accepted"
            cid = first["conversation_id"]
            bind()  # cached reuse: constructor/publication does not run again
            monkeypatch.setenv("HERMES_SESSION_ID", "wrong-process-session")
            second = dispatch("specialist_call", {"target": target, "message": "continue", "conversation_id": cid})
            assert second["status"] == "accepted"
            assert sc.get_session_env("HERMES_SESSION_ID") == ""  # scoped binding restored
            assert stamps == ["agent-session", "agent-session"]
            status_args = {"action": "status", "conversation_id": cid}
            assert dispatch("specialist_session", status_args)["status"] == "completed"
            # Cached agent id can survive a /new switch; gateway task/session id cannot.
            assert "error" in dispatch("specialist_session", status_args, turn="reset-session")
            assert "error" in dispatch("specialist_session", status_args, sid="reset-agent")
            assert "error" in dispatch("specialist_session", status_args, sid=None)
            assert "error" in dispatch("specialist_call", {"target": target, "message": "spoof", "kind": "work",
                                                           "session_id": "agent-session"})
            assert len(stamps) == 2
        finally:
            reset_hermes_home_override(token)

    contextvars.Context().run(check)


@cli_process_runtime
@pytest.mark.parametrize("end", ["deadline", "parent_killed"])
def test_nested_resident_cleanup_after_outer_exit(tmp_path, end):
    home = tmp_path / "profiles" / "creator"
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("specialist_call:\n  resident_targets: [researcher]\n")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    binary = bindir / "hermes"
    binary.write_text(f"#!{sys.executable}\n" + r'''
import os, sys, json, time, runpy, subprocess
from pathlib import Path
root = Path(os.environ["TEST_ROOT"])
profile = sys.argv[sys.argv.index("-p") + 1]
(root / (profile + ".pid")).write_text(str(os.getpid()))
print("session_id: fake-" + profile, file=sys.stderr, flush=True)
if profile == "researcher":
    (root / "nested-deadline").write_text(os.environ["RESIDENT_DEADLINE"])
    print("researcher partial output", flush=True)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    (root / "grandchild.pid").write_text(str(child.pid))
    time.sleep(60)
else:
    os.environ["HERMES_HOME"] = str(root / "profiles" / "creator")
    os.environ["HERMES_SESSION_SOURCE"] = "cli"
    os.environ["HERMES_SESSION_ID"] = "outer-session"
    plugin = runpy.run_path(os.environ["TEST_PLUGIN"])
    result = plugin["specialist_call"]({"target": "researcher", "message": "nested", "kind": "work"})
    print(result, flush=True)
    # Keep the outer CLI alive until its own timeout, even if the inner deadline won.
    time.sleep(60)
''')
    binary.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERMES_", "RESIDENT_"))}
    env.update(TEST_ROOT=str(tmp_path), TEST_PLUGIN=str(PLUGIN), HERMES=str(binary), HOME=str(tmp_path / "home"),
               PATH=f"{bindir}:{Path(sys.executable).parent}:/usr/bin:/bin",
               RESIDENT_SESSION_DIR=str(tmp_path / "outer-registry"), TURN_TIMEOUT="6", POLL_INTERVAL="1", KILL_GRACE="1")
    outer = subprocess.Popen(["/bin/sh", str(p.RESIDENT), "start", "outer", "--profile", "creator", "-q", "brief"],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        until = time.monotonic() + 8
        while not (tmp_path / "grandchild.pid").exists() and time.monotonic() < until:
            time.sleep(0.05)
        assert (tmp_path / "grandchild.pid").exists(), "Nested researcher did not launch"
        if end == "parent_killed":
            os.kill(int((tmp_path / "creator.pid").read_text()), signal.SIGKILL)
        outer.communicate(timeout=18)
        assert outer.returncode != 0
        until = time.monotonic() + 8
        records = list((home / "specialist-sessions").glob("*.json"))
        assert len(records) == 1
        while p._read(records[0])["status"] == "running" and time.monotonic() < until:
            time.sleep(0.05)
        data = p._read(records[0])
        assert data["status"] == "unknown"
        assert float((tmp_path / "nested-deadline").read_text()) <= data["deadline"]
        assert data["deadline"] < time.time() + 7, "Nested call reset the outer deadline"
        for name in ["researcher.pid", "grandchild.pid"]:
            pid = int((tmp_path / name).read_text())
            while time.monotonic() < until:
                state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
                if not state or state.startswith("Z"):
                    break
                time.sleep(0.05)
            assert not state or state.startswith("Z"), "Nested process survived outer exit"
        assert Path(data["log"]).exists()
        assert "researcher partial output" in Path(data["log"]).read_text()
    finally:
        with __import__("contextlib").suppress(ProcessLookupError):
            os.killpg(outer.pid, signal.SIGKILL)
        outer.communicate()


# -- _handoff: retained initial intent, attribution, no truncation -----------

def test_handoff_legacy_conversation_without_initial_fields():
    data = {"requester_profile": "assistant", "conversation_id": "c" * 32, "job_id": "j" * 32}
    text = p._handoff(data, "a new message")
    assert "Initial request unavailable for this older conversation" in text
    assert "do not invent lost constraints" in text
    assert "Current agent request:\na new message" in text
    assert "historical context" not in text


def test_handoff_labels_initial_job_verbatim():
    data = {"requester_profile": "assistant", "conversation_id": "c" * 32, "job_id": "j" * 32,
            "initial_job_id": "j" * 32, "initial_request": "same as current"}
    text = p._handoff(data, "same as current")
    assert "This is the initial request, recorded verbatim below." in text


def test_handoff_followup_preserves_full_initial_message_without_truncation():
    # Current request comes FIRST so a truncated (e.g. 400-char) log preview
    # of the handoff stays informative; the retained historical request is
    # last and explicitly marked non-actionable.
    long_initial = "Constraint prefix. " + ("filler " * 600) + "FINAL-CONSTRAINT-TAIL"
    assert len(long_initial) > 4000
    data = {"requester_profile": "assistant", "conversation_id": "c" * 32, "job_id": "j" * 32,
            "initial_job_id": "i" * 32, "initial_request": long_initial}
    text = p._handoff(data, "current follow-up message")
    block = "Current agent request:\ncurrent follow-up message\nEnd current agent request."
    assert block in text
    assert text.index(block) < 150  # near the very start, right after the caller-profile line
    assert "Only the current agent request is actionable." in text
    # Original text is embedded verbatim (JSON-encoded, matching the source), not summarized,
    # and stays entirely AFTER the current request -- never truncated away either.
    assert json.dumps(long_initial, ensure_ascii=False) in text
    assert "FINAL-CONSTRAINT-TAIL" in text
    assert text.index("Current agent request:") < text.index("FINAL-CONSTRAINT-TAIL")
    assert text.endswith(json.dumps(long_initial, ensure_ascii=False))
    # Attribution never claims this is itself a human approval.
    assert "not itself human approval" in text
    assert "Sender kind: agent" in text


def test_handoff_record_is_agent_request_and_unverified(caller):
    home, calls = caller
    result = call(kind="work")
    handoff = p._read(Path(result["handoff_record"]))
    assert handoff["decision_source"] == "agent-request"
    assert handoff["approval_verified"] is False
    assert handoff["message"] == "hello"
    assert handoff["conversation_id"] == result["conversation_id"]
    assert handoff["job_id"] == result["job_id"]
    assert handoff["initial_job_id"] == result["job_id"]
    assert handoff["initial_request_sha256"] == hashlib.sha256(b"hello").hexdigest()


def test_handoff_record_initial_job_id_persists_across_followups(caller):
    home, calls = caller
    first = call(kind="work")
    second = call("creator", conversation_id=first["conversation_id"], message="second message")
    first_handoff = p._read(Path(first["handoff_record"]))
    second_handoff = p._read(Path(second["handoff_record"]))
    assert first_handoff["initial_job_id"] == first["job_id"]
    assert second_handoff["initial_job_id"] == first["job_id"]
    assert second_handoff["job_id"] == second["job_id"] != first["job_id"]
    assert second_handoff["initial_request_sha256"] == first_handoff["initial_request_sha256"]
    assert second_handoff["decision_source"] == "agent-request"
    assert second_handoff["approval_verified"] is False


def test_queued_initial_request_tamper_blocks_dispatch(caller, monkeypatch):
    commands = background(caller, monkeypatch)
    result = call(kind="work")
    cid = result["conversation_id"]
    request = Path(shlex.split(commands[0]["command"])[-1])
    record = caller[0] / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data["initial_request"] = "tampered constraint removed"
    p._write(record, data)
    with pytest.raises(ValueError, match="Initial request changed"):
        p._run(request)


def test_a2a_outbound_handoff_is_redacted(caller, monkeypatch):
    from plugins.platforms.a2a import protocol, security
    monkeypatch.setattr(p, "_a2a", A2A)
    redacted = []

    def fake_redact(text):
        redacted.append(text)
        return "REDACTED:" + text

    monkeypatch.setattr(security, "redact_outbound", fake_redact)

    def open_request(request, timeout):
        body = json.loads(request.data)
        text = protocol.extract_text(body["params"]["message"])
        assert text.startswith("REDACTED:")
        context_id = body["params"]["message"]["contextId"]
        payload = protocol.build_task("server-task", context_id, "TASK_STATE_COMPLETED", "reply")
        return io.BytesIO(json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"task": payload}}).encode())

    monkeypatch.setattr(p.urllib.request, "build_opener", lambda *a: SimpleNamespace(open=open_request))
    result = call()
    assert result["status"] == "completed"
    # The whole _handoff() text -- not just the raw message -- went through redaction.
    assert redacted and redacted[0].startswith("Specialist handoff (runtime record)")
    assert "Current agent request:\nhello" in redacted[0]


def test_resident_prompt_preamble_is_handoff_text(caller, monkeypatch, tmp_path):
    # resident-session.sh reads -f <file> itself and hands the turn client the content
    # through its own --prompt-file; the fake client here echoes what it was given.
    commands = background(caller, monkeypatch)
    call(kind="work")
    home = fake_turn_client(tmp_path / "home", "import sys\n"
                            "sys.stdout.write(open(sys.argv[sys.argv.index('--prompt-file') + 1]).read())\n"
                            "print('session_id: child-session', file=sys.stderr)\n")
    env = {**os.environ, "HOME": str(home), "PATH": "/usr/bin:/bin"}
    run = subprocess.run(shlex.split(commands[0]["command"]), env=env, capture_output=True, text=True, timeout=15)
    assert run.stdout, run.stderr
    data = json.loads(run.stdout)
    logged_prompt = data["result"]
    assert logged_prompt.startswith("Specialist handoff (runtime record)"), (data["status"], data.get("error"))
    assert "Current agent request:\nhello\nEnd current agent request." in logged_prompt


def test_resident_log_preview_shows_raw_current_title_within_400_chars(caller, monkeypatch, tmp_path):
    """resident-session.sh logs `printf 'prompt: %.400s\\n' "$PROMPT"` verbatim
    (no JSON, no redaction) BEFORE launching the CLI; putting the current
    request first is what keeps that 400-char preview informative."""
    commands = background(caller, monkeypatch)
    monkeypatch.setattr(p, "_resident", RESIDENT_IMPL)
    title = "DISTINCTIVE-CURRENT-TITLE-VISIBLE-IN-THE-400-CHAR-LOG-PREVIEW"
    result = call(kind="work", message=title)
    request = Path(shlex.split(commands[0]["command"])[-1])
    fake_turn_client(tmp_path / "home", "import sys\nprint('session_id: child-session', file=sys.stderr)\n")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    outcome = p._run(request)
    assert outcome["status"] == "completed"
    log_text = Path(outcome["log"]).read_text()
    # The printf'd preview is exactly 400 raw characters of $PROMPT (embedded
    # newlines and all), not a single log "line" -- slice by character, not by line.
    marker = "prompt: "
    start = log_text.index(marker) + len(marker)
    preview = log_text[start:start + 400]
    assert title in preview


def test_resident_persists_pgid_before_wait(caller, monkeypatch, tmp_path):
    commands = background(caller, monkeypatch)
    result = call(kind="work")
    cid = result["conversation_id"]
    request = Path(shlex.split(commands[0]["command"])[-1])
    # The caller fixture stubs _resident() itself; restore the real
    # implementation so a genuine subprocess (and its pgid) is spawned.
    monkeypatch.setattr(p, "_resident", RESIDENT_IMPL)
    fake_turn_client(tmp_path / "home", "import time, sys\ntime.sleep(1)\n"
                     "print('session_id: child-session', file=sys.stderr)\n")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    record = caller[0] / "specialist-sessions" / (cid + ".json")
    thread = threading.Thread(target=p._run, args=(request,))
    thread.start()
    try:
        deadline = time.monotonic() + 5
        seen_pgid = None
        while time.monotonic() < deadline:
            try:
                data = json.loads(record.read_text())
            except (FileNotFoundError, json.JSONDecodeError):
                data = {}
            if data.get("pgid"):
                seen_pgid = data["pgid"]
                break
            time.sleep(0.02)
        assert seen_pgid, "pgid was not persisted before the subprocess completed"
    finally:
        thread.join(timeout=5)


# -- specialist_session reconcile ---------------------------------------------

def test_reconcile_schema_rejects_evidence_outside_reconcile_and_bad_evidence(caller):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    assert "error" in json.loads(p.specialist_session({"action": "status", "conversation_id": cid, "evidence": "x"}))
    assert "error" in json.loads(p.specialist_session(
        {"action": "reconcile", "conversation_id": cid, "extra": "y", "evidence": "x"}))
    for args in (
        {"action": "reconcile", "conversation_id": cid},  # missing evidence
        {"action": "reconcile", "conversation_id": cid, "evidence": ""},
        {"action": "reconcile", "conversation_id": cid, "evidence": "   "},
        {"action": "reconcile", "conversation_id": cid, "evidence": 5},
        {"action": "reconcile", "conversation_id": cid, "evidence": "x" * 8001},
    ):
        assert "error" in json.loads(p.specialist_session(args))


@pytest.mark.parametrize("in_gateway", [False, True], ids=["cli-process", "gateway-client"])
def test_reconcile_positive_marks_interrupted_and_retains_history(caller, monkeypatch, in_gateway):
    home, calls = caller
    monkeypatch.setattr(p.turn_env, "gateway_client_runtime", lambda: in_gateway)
    result = call(kind="work")
    cid = result["conversation_id"]
    root = home / "specialist-sessions"
    record = root / (cid + ".json")
    pgid = _dead_pgid()
    data = p._read(record)
    data.update(status="running", pgid=pgid, result="prior partial output", error="prior error text")
    p._write(record, data)
    request_path = root / (result["job_id"] + ".request")
    p._write(request_path, {"stub": "retained queued request"})
    killpg_calls = []
    real_killpg = os.killpg

    def spy_killpg(pgid_arg, sig):
        killpg_calls.append(sig)
        return real_killpg(pgid_arg, sig)

    monkeypatch.setattr(p.os, "killpg", spy_killpg)
    monkeypatch.setattr(p.subprocess, "Popen",
                        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("reconcile must not spawn")))
    monkeypatch.setattr(p.subprocess, "run",
                        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("reconcile must not run a subprocess")))
    reconciled = reconcile(cid, "Inspected logs and outputs; no new files; peer process absent.")
    assert reconciled["status"] == "interrupted"
    assert reconciled["reconciliation"]["previous_status"] == "running"
    # Where the CLI is a gateway client only the client is known to be gone.
    assert reconciled["reconciliation"]["transport_stopped"] is not in_gateway
    assert reconciled["reconciliation"].get("client_stopped", False) is in_gateway
    assert reconciled["reconciliation"]["effects"] == "unknown"
    assert reconciled["reconciliation"]["resume_permitted"] is False
    assert reconciled["reconciliation"]["evidence"].startswith("Inspected logs")
    assert reconciled["reconciliation"]["evidence_source"] == "caller-report"
    assert reconciled["reconciliation"]["lock"] == "absent"
    # Old durable result/error are never cleared or overwritten by reconcile.
    assert reconciled["result"] == "prior partial output"
    assert reconciled["error"] == "prior error text"
    # The queued request record is untouched by reconcile.
    assert request_path.exists()
    # Never silently marked completed; a continuation on the same conversation is refused.
    assert "error" in call(conversation_id=cid)
    assert killpg_calls and all(sig == 0 for sig in killpg_calls)


@pytest.mark.parametrize("pgid", [None, True, False, -1, -100, "missing"])
def test_reconcile_refuses_when_pgid_not_confirmed_stopped(caller, pgid):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data["status"] = "running"
    if pgid == "missing":
        data.pop("pgid", None)
    else:
        data["pgid"] = pgid
    p._write(record, data)
    assert "error" in reconcile(cid)
    assert p._read(record)["status"] == "running"


def test_reconcile_refuses_when_process_group_is_actually_alive(caller):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    proc = subprocess.Popen(["sleep", "5"], start_new_session=True)
    try:
        data = p._read(record)
        data.update(status="running", pgid=proc.pid)
        p._write(record, data)
        assert "error" in reconcile(cid)
        assert p._read(record)["status"] == "running"
    finally:
        proc.kill()
        proc.wait()


def test_reconcile_refuses_on_permission_error_probe(caller, monkeypatch):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="running", pgid=4242)
    p._write(record, data)

    def raise_permission(pgid_arg, sig):
        raise PermissionError()

    monkeypatch.setattr(p.os, "killpg", raise_permission)
    assert "error" in reconcile(cid)
    assert p._read(record)["status"] == "running"


def test_reconcile_refuses_a2a_backend_and_leaves_state_unchanged(caller, monkeypatch):
    home, calls = caller

    def timeout(*a):
        raise TimeoutError("not proof of remote cancellation")

    monkeypatch.setattr(p, "_a2a", timeout)
    result = call()  # inquiry -> a2a backend, ends status "unknown"
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    before = p._read(record)
    reconciled = reconcile(cid)
    assert "error" in reconciled
    assert "owned local liveness" in reconciled["error"]
    assert p._read(record) == before


def _prepare_running_with_dead_lock(caller):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    pgid = _dead_pgid()
    data = p._read(record)
    data.update(status="running", pgid=pgid)
    p._write(record, data)
    sessions_dir = home / "resident-sessions"
    sessions_dir.mkdir(exist_ok=True)
    lock = sessions_dir / (cid + ".lock")
    return cid, record, lock, pgid


def test_reconcile_retains_owned_dead_lock_and_files_unchanged(caller):
    """The one path reconcile allows a retained lock through: a real
    (non-symlink) lock directory whose pid file is an exact JSON integer
    matching the recorded pgid, itself confirmed dead. Reconcile never
    removes it -- the directory and its pid file survive byte-for-byte."""
    cid, record, lock, pgid = _prepare_running_with_dead_lock(caller)
    lock.mkdir()
    pid_file = lock / "pid"
    p._write(pid_file, pgid)
    before = pid_file.read_bytes()
    reconciled = reconcile(cid, "Inspected outputs; resident lock dir retained from the dead shell.")
    assert reconciled["status"] == "interrupted"
    assert reconciled["reconciliation"]["lock"] == "retained_owned_dead"
    assert lock.is_dir() and not lock.is_symlink()
    assert pid_file.read_bytes() == before


@pytest.mark.parametrize("kind", [
    "lock_is_symlink", "lock_not_a_dir", "pid_missing", "pid_malformed", "pid_foreign", "pid_is_symlink",
])
def test_reconcile_refuses_unverifiable_resident_lock(caller, kind, tmp_path):
    cid, record, lock, pgid = _prepare_running_with_dead_lock(caller)
    if kind == "lock_is_symlink":
        target = tmp_path / "elsewhere.lock"
        target.mkdir()
        p._write(target / "pid", pgid)  # even a matching pid file at the target does not help
        lock.symlink_to(target, target_is_directory=True)
    elif kind == "lock_not_a_dir":
        lock.write_text("")
        old = time.time() - 999999
        os.utime(lock, (old, old))  # even a very stale mtime never bypasses the check
    else:
        lock.mkdir()
        if kind == "pid_malformed":
            (lock / "pid").write_text("not-json")
        elif kind == "pid_foreign":
            p._write(lock / "pid", pgid + 1)
        elif kind == "pid_is_symlink":
            target = tmp_path / "foreign-pid.json"
            p._write(target, pgid)
            (lock / "pid").symlink_to(target)
        # kind == "pid_missing": lock dir created, no pid file at all.
    assert "error" in reconcile(cid)
    assert "lock" in reconcile(cid)["error"]
    assert p._read(record)["status"] == "running"


def test_reconcile_blocks_wrong_owner_and_revoked_policy(caller, monkeypatch):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="running", pgid=_dead_pgid())
    p._write(record, data)
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-two", False, False))
    assert "error" in reconcile(cid)
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-one", False, False))
    config = yaml.safe_load((home / "config.yaml").read_text())
    config["specialist_call"]["resident_targets"] = []
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    assert "error" in reconcile(cid)
    assert p._read(record)["status"] == "running"


def test_interrupted_conversation_accepts_only_a_reconcile_turn(caller, monkeypatch):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="running", pgid=_dead_pgid())
    p._write(record, data)
    assert reconcile(cid)["status"] == "interrupted"
    # Work and inquiry continuations stay refused; a fresh conversation cannot reconcile.
    assert "interrupted" in call(conversation_id=cid, kind="work")["error"]
    assert "interrupted" in call(conversation_id=cid)["error"]
    assert "conversation_id required" in call(kind="reconcile")["error"]
    before = len(calls)
    turn = call(conversation_id=cid, kind="reconcile", message="Reconcile child 197c only.")
    assert turn["status"] == "reconciled", turn
    assert turn["backend"] == "resident" and calls[before][0] == "resident"
    stored = p._read(record)
    assert stored["turn_kind"] == "reconcile" and stored["status"] == "reconciled"
    assert stored["reconciliation"]["resume_permitted"] is False
    # Bookkeeping never reopens work; a second reconcile turn and close remain available.
    assert "interrupted" in call(conversation_id=cid, kind="work")["error"]
    assert call(conversation_id=cid, kind="reconcile", message="Second look.")["status"] == "reconciled"
    assert session("close", cid)["status"] == "closed"
    assert "error" in call(conversation_id=cid, kind="reconcile", message="closed")


def test_reconcile_turn_requires_resident_backend_and_established_session(caller):
    home, calls = caller
    peer = call()  # a2a inquiry
    assert "resident" in call(conversation_id=peer["conversation_id"], kind="reconcile")["error"]
    work = call(kind="work")
    record = home / "specialist-sessions" / (work["conversation_id"] + ".json")
    data = p._read(record)
    data.update(status="interrupted", resident_id="")
    p._write(record, data)
    assert "never established" in call(conversation_id=work["conversation_id"], kind="reconcile")["error"]
    data["status"] = "completed"
    p._write(record, data)
    assert "already recorded as interrupted" in call(conversation_id=work["conversation_id"], kind="reconcile")["error"]


def test_reconcile_turn_that_dies_can_be_reconciled_and_repeated(caller, monkeypatch):
    home, calls = caller
    result = call(kind="work")
    cid = result["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="running", pgid=_dead_pgid())
    p._write(record, data)
    assert reconcile(cid)["status"] == "interrupted"

    def dying_resident(home, data, message):
        data.update(status="unknown", resident_id="resident-sid", exit_code=124, pgid=_dead_pgid())

    monkeypatch.setattr(p, "_resident", dying_resident)
    dead = call(conversation_id=cid, kind="reconcile", message="Reconcile children.")
    assert dead["status"] == "unknown" and p._read(record)["turn_kind"] == "reconcile"
    # A dead reconcile turn is uncertain like any other: no work, no second reconcile turn until re-armed.
    assert "error" in call(conversation_id=cid, kind="reconcile", message="again")
    assert "error" in call(conversation_id=cid, kind="work")
    assert reconcile(cid, "Turn killed at deadline; group absent; no child changes.")["status"] == "interrupted"
    monkeypatch.setattr(p, "_resident", lambda home, data, message: data.update(status="completed", resident_id="resident-sid"))
    assert call(conversation_id=cid, kind="reconcile", message="Second attempt.")["status"] == "reconciled"


RECONCILE_TURN = dict(kind="reconcile", message="Reconcile children.")


def _interrupted_conversation(caller):
    home, _ = caller
    cid = call(kind="work")["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="running", pgid=_dead_pgid())
    p._write(record, data)
    assert reconcile(cid)["status"] == "interrupted"
    return cid, record


def _recording_resident(monkeypatch):
    dispatched = []

    def resident(home, data, message):
        dispatched.append(message)
        data.update(status="completed", resident_id="resident-sid", result="resident reply")

    monkeypatch.setattr(p, "_resident", resident)
    return dispatched


def _assert_reconcile_only(record, cid, dispatched):
    """Every ordinary continuation, whatever its kind, is refused before anything is written."""
    stored = p._read(record)
    assert stored["reconciliation"]["resume_permitted"] is False
    for kind in ({"kind": "work"}, {"kind": "inquiry"}, {}):
        reply = json.loads(p.specialist_call(
            {"target": "creator", "message": "resume work", "conversation_id": cid, **kind}, task_id="task-owner"))
        assert "accepts only kind=reconcile" in reply.get("error", ""), reply
        assert p._read(record) == stored
    assert not dispatched


def _resident_not_dispatched(home, data, message):
    raise p.NotDispatched("Resident deadline expired before launch")


def _end_with_not_dispatched(caller, m, tmp_path, cid):
    m.setattr(p, "_resident", _resident_not_dispatched)
    return call(conversation_id=cid, **RECONCILE_TURN)


def _end_with_resident_exit(code):
    def end(caller, m, tmp_path, cid):
        commands = background(caller, m)
        script = tmp_path / "resident-exit.sh"
        script.write_text(f"exit {code}\n")
        m.setattr(p, "_resident", RESIDENT_IMPL)
        m.setattr(p, "RESIDENT", script)
        assert call(conversation_id=cid, **RECONCILE_TURN)["status"] == "accepted"
        return p._run(Path(shlex.split(commands[-1]["command"])[-1]))
    return end


def _end_with_spawn_failure(caller, m, tmp_path, cid):
    m.setattr(p, "_execute_sync", EXECUTE_SYNC)
    m.setattr(p.subprocess, "Popen", lambda *a, **kw: (_ for _ in ()).throw(FileNotFoundError()))
    return call(conversation_id=cid, **RECONCILE_TURN)


def _end_with_launch_rejection(caller, m, tmp_path, cid):
    import tools.terminal_tool
    background(caller, m)
    m.setattr(tools.terminal_tool, "terminal_tool",
              lambda **kw: json.dumps({"status": "rejected", "exit_code": -1, "error": "refused"}))
    return call(conversation_id=cid, **RECONCILE_TURN)


def _end_with_runner_exit_while_accepted(caller, m, tmp_path, cid):
    m.setattr(p, "_execute_sync", EXECUTE_SYNC)
    m.setattr(p, "runner_command", lambda *a: ["/bin/sh", "-c", "exit 3"])
    return call(conversation_id=cid, **RECONCILE_TURN)


RECONCILE_TURN_ENDINGS = {
    "not-dispatched": _end_with_not_dispatched,
    "resident-exit-1": _end_with_resident_exit(1),
    "resident-exit-75": _end_with_resident_exit(75),
    "spawn-failure": _end_with_spawn_failure,
    "launch-rejection": _end_with_launch_rejection,
    "runner-exit-while-accepted": _end_with_runner_exit_while_accepted,
}


@pytest.mark.parametrize("end_turn", RECONCILE_TURN_ENDINGS.values(), ids=RECONCILE_TURN_ENDINGS.keys())
def test_failed_reconcile_turn_never_reopens_ordinary_dispatch(caller, monkeypatch, tmp_path, end_turn):
    cid, record = _interrupted_conversation(caller)
    with monkeypatch.context() as m:
        failed = end_turn(caller, m, tmp_path, cid)
    assert failed["status"] == "failed", failed
    assert p._read(record)["status"] == "failed" and p._read(record)["turn_kind"] == "reconcile"
    dispatched = _recording_resident(monkeypatch)
    _assert_reconcile_only(record, cid, dispatched)
    # The failed turn may be tried again, and a backend that succeeds ends it reconciled.
    assert call(conversation_id=cid, **RECONCILE_TURN)["status"] == "reconciled"
    assert len(dispatched) == 1


def test_settled_reconcile_failure_is_observable_and_closable(caller, monkeypatch, tmp_path):
    cid, record = _interrupted_conversation(caller)
    with monkeypatch.context() as m:
        failed = _end_with_not_dispatched(caller, m, tmp_path, cid)
    assert failed["status"] == "failed" and failed["error"]
    assert not (record.parent / (failed["job_id"] + ".request")).exists()
    status = session("status", cid)
    listed = next(row for row in session("list") if row["conversation_id"] == cid)
    for row in (status, listed):
        assert row["status"] == "failed" and row["error"] == failed["error"]
    waited = session_args(action="wait", conversation_id=cid)
    assert waited["pending"] == [] and not waited["timed_out"]
    assert waited["conversations"][0]["status"] == "failed"
    dispatched = _recording_resident(monkeypatch)
    _assert_reconcile_only(record, cid, dispatched)
    assert session("close", cid)["status"] == "closed"
    assert "error" in call(conversation_id=cid, **RECONCILE_TURN)
    assert "error" in call(conversation_id=cid, kind="work")
    assert "error" in call(conversation_id=cid)
    assert not dispatched


def test_persisted_failed_reconcile_record_remains_reconcile_only(caller, monkeypatch):
    home, _ = caller
    cid = call(kind="work")["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="failed", turn_kind="reconcile", resident_id="resident-sid",
                error="Resident deadline expired before launch", reconciliation={"resume_permitted": False})
    p._write(record, data)
    dispatched = _recording_resident(monkeypatch)
    _assert_reconcile_only(record, cid, dispatched)
    assert call(conversation_id=cid, **RECONCILE_TURN)["status"] == "reconciled"
    assert len(dispatched) == 1


@pytest.mark.parametrize("status", ["accepted", "running", "unknown", "closed"])
def test_a_recorded_reconciliation_alone_never_admits_a_reconcile_turn(caller, monkeypatch, status):
    home, _ = caller
    cid = call(kind="work")["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status=status, resident_id="resident-sid", reconciliation={"resume_permitted": False})
    p._write(record, data)
    dispatched = _recording_resident(monkeypatch)
    assert "already recorded as interrupted" in call(conversation_id=cid, **RECONCILE_TURN)["error"]
    assert p._read(record) == data and not dispatched


def test_a_failed_ordinary_turn_can_still_be_continued(caller, monkeypatch):
    home, _ = caller
    monkeypatch.setattr(p, "_resident", _resident_not_dispatched)
    failed = call(kind="work")
    cid = failed["conversation_id"]
    assert failed["status"] == "failed"
    record = home / "specialist-sessions" / (cid + ".json")
    assert "reconciliation" not in p._read(record)
    dispatched = _recording_resident(monkeypatch)
    # The refusal covers only a conversation once recorded as interrupted, not every failed one.
    assert "already recorded as interrupted" in call(conversation_id=cid, **RECONCILE_TURN)["error"]
    assert call(conversation_id=cid, kind="work", message="Try again.")["status"] == "completed"
    assert call(conversation_id=cid)["status"] == "completed"
    assert len(dispatched) == 2


def test_reconcile_turn_marks_child_environment(tmp_path):
    env = p._child_env(tmp_path, deadline=123.0, turn_kind="reconcile")
    assert env["RESIDENT_TURN_KIND"] == "reconcile" and env["RESIDENT_DEADLINE"] == "123.0"
    assert "RESIDENT_TURN_KIND" not in p._child_env(tmp_path, deadline=123.0)
    assert "RESIDENT_TURN_KIND" not in p._child_env(tmp_path, deadline=123.0, turn_kind=None)


def test_handoff_states_the_turn_budget():
    base = {"conversation_id": "a" * 32, "job_id": "b" * 32, "initial_job_id": "b" * 32,
            "initial_request": "hello", "requester_profile": "assistant", "target": "searcher"}
    plain = p._handoff(dict(base), "hello")
    assert "Turn budget" not in plain
    timed = p._handoff({**base, "deadline": time.time() + 90 * 60}, "hello")
    assert "Turn budget: this turn ends at" in timed
    assert "(~89 min from now)" in timed or "(~90 min from now)" in timed
    assert "not finished and reported by then is lost" in timed
    assert "(~1 min from now)" in p._handoff({**base, "deadline": time.time() + 65}, "hello")
    assert "RECONCILE-ONLY" not in timed
    limited = p._handoff({**base, "deadline": time.time() + 65, "turn_kind": "reconcile"}, "hello")
    assert "Turn kind: RECONCILE-ONLY" in limited and "No other opencode_* write" in limited
    assert "opencode_run_interrupt" in limited


@pytest.mark.parametrize("target", sorted(set().union(*p.TARGETS.values())))
def test_no_handoff_asks_for_a_committed_checkpoint(target):
    base = {"conversation_id": "a" * 32, "job_id": "b" * 32, "initial_job_id": "b" * 32,
            "initial_request": "hello", "requester_profile": "assistant", "deadline": time.time() + 90 * 60}
    text = p._handoff({**base, "target": target}, "hello")
    assert re.search(r"~(89|90) min from now", text)
    assert "stop with a checkpoint report rather than starting work that cannot finish" in text
    assert "commit" not in text.split("Turn budget:")[1].split("\n")[0].lower()
    assert "task branch" not in text


def test_a_handoff_without_a_target_never_asks_for_a_commit():
    base = {"conversation_id": "a" * 32, "job_id": "b" * 32, "initial_job_id": "b" * 32,
            "initial_request": "hello", "requester_profile": "assistant", "deadline": time.time() + 90 * 60}
    assert "committed checkpoint" not in p._handoff(base, "hello")


# -- parallel launch, wait and cancel ------------------------------------------

FAKE_RESIDENT_TURN = r'''
import json, os, signal, sys, time
argv = sys.argv[1:]
prompt = open(argv[argv.index("--prompt-file") + 1]).read()
resume = argv[argv.index("--resume") + 1] if "--resume" in argv else None
deadline = float(argv[argv.index("--deadline") + 1]) if "--deadline" in argv else None
sid = resume or "sid-%d" % os.getpid()
current = prompt.split("Current agent request:\n")[1].split("\n")[0]
# Like the real client: the session is reported as soon as it is known, the turn once admitted.
print("session_id: " + sid, file=sys.stderr, flush=True)
print("admission_id: adm-%d" % os.getpid(), file=sys.stderr, flush=True)
with open(os.path.join(os.environ["FAKE_ROOT"], "calls.jsonl"), "a") as log:
    log.write(json.dumps({"resume": resume, "prompt": prompt, "start": time.time(),
                          "profile": argv[argv.index("--profile") + 1]}) + "\n")

def term(*_):
    # The real client stops the turn and exits 143 once the receipt confirms the stop; FAKE_STOP_RC
    # makes it report an unconfirmed stop (125) or a turn that finished first (0, with its reply).
    rc = int(os.environ.get("FAKE_STOP_RC", "143"))
    if rc == 0:
        print("reply to " + current, flush=True)
    sys.exit(rc)

signal.signal(signal.SIGTERM, term)
delay = 60 if "SLOW" in current else float(os.environ.get("FAKE_DELAY", "0"))
if deadline is not None and time.time() + delay > deadline:
    time.sleep(max(deadline - time.time(), 0))
    sys.exit(124)
time.sleep(delay)
print("reply to " + current)
'''


@pytest.fixture
def real_cli(caller, monkeypatch, tmp_path):
    """A CLI caller driving real runners and resident-session.sh against a fake turn client."""
    home, _ = caller
    monkeypatch.setattr(p, "_execute_sync", EXECUTE_SYNC)
    monkeypatch.setattr(p, "_resident", RESIDENT_IMPL)
    # resident-session.sh runs each turn as `~/.config/bin/hermes-python resident-turn.py ...`;
    # the runners are separate processes, so the fake client is the interpreter itself, which
    # runs the fake in place of whatever script it is handed.
    fake_turn_client(tmp_path / "home", "import sys\ndel sys.argv[1]\n" + FAKE_RESIDENT_TURN)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    # No version-manager shims: with a fresh HOME they resolve tools over the network.
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    # Like the gateway: runners get no PYTHONPATH and must find Hermes by themselves.
    monkeypatch.delenv("PYTHONPATH", raising=False)
    monkeypatch.setenv("FAKE_ROOT", str(tmp_path))
    monkeypatch.setenv("FAKE_DELAY", "1.5")
    yield home, tmp_path
    for record in (home / "specialist-sessions").glob("*.json"):
        data = p._read(record)
        if type(data.get("pgid")) is int:
            with __import__("contextlib").suppress(ProcessLookupError, PermissionError):
                os.killpg(data["pgid"], signal.SIGKILL)


def fake_calls(tmp_path):
    path = tmp_path / "calls.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def session_args(**args):
    return json.loads(p.specialist_session(args))


def wait_for(predicate, seconds=20):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def test_parallel_detached_calls_settle_together_under_wait(real_cli, monkeypatch):
    home, tmp_path = real_cli
    # Long enough that one-after-another starts would be >= 3 s apart, whatever the load.
    monkeypatch.setenv("FAKE_DELAY", "3")
    started = time.monotonic()
    launched = [call("writer", kind="work", wait=False, group="tagline", message=f"draft {n}") for n in range(3)]
    assert time.monotonic() - started < 5, "wait=false must not block on the turn"
    assert all(r["detached"] and r["status"] in {"accepted", "running"} for r in launched)
    result = session_args(action="wait", group="tagline", timeout=30)
    assert not result["timed_out"] and not result["pending"] and result["released_by"] is None
    assert [r["status"] for r in result["conversations"]] == ["completed"] * 3
    assert {r["result"].strip() for r in result["conversations"]} == {f"reply to draft {n}" for n in range(3)}
    starts = sorted(c["start"] for c in fake_calls(tmp_path))
    assert len(starts) == 3 and starts[-1] - starts[0] < 2.5, "conversations ran one after another"
    progress = p._group_progress(home / "specialist-sessions", "owner-one", "tagline")
    assert progress == dict(group="tagline", settled=3, total=3, pending=[])


def test_cancel_confirms_stop_and_resumes_the_same_session(real_cli):
    home, tmp_path = real_cli
    started = call("writer", kind="work", wait=False, message="SLOW first draft")
    cid = started["conversation_id"]
    assert wait_for(lambda: len(fake_calls(tmp_path)) == 1)
    assert "error" in call("writer", conversation_id=cid, message="too early")
    cancelled = session_args(action="cancel", conversation_id=cid)
    assert cancelled["status"] == "cancelled" and cancelled["cancel_requested"]
    assert cancelled["cancel"]["graceful"] and cancelled["cancel"]["source"] == "request"
    assert not p._group_alive(cancelled["pgid"])
    first_sid = cancelled["resident_id"]
    assert first_sid.startswith("sid-"), "the shell must wait for the CLI to report its session"
    assert not (home / "resident-sessions" / (cid + ".lock")).exists()
    assert not (home / "specialist-sessions" / (cancelled["job_id"] + ".stop")).exists()
    assert "INTERRUPTED" in Path(cancelled["log"]).read_text()
    # Resend: same conversation, same resident session, told the last step is uncertain.
    resumed = call("writer", conversation_id=cid, message="shorter please")
    assert resumed["status"] == "completed" and resumed["result"].strip() == "reply to shorter please"
    second = fake_calls(tmp_path)[-1]
    assert second["resume"] == first_sid
    assert "Previous turn: CANCELLED by the caller" in second["prompt"]
    assert "after_cancel" in p._read(home / "specialist-sessions" / (cid + ".json"))
    assert session("close", cid)["status"] == "closed"


def test_a_client_that_confirms_the_stop_makes_the_cancel_cancelled(real_cli, monkeypatch):
    """143 from the shell is the client's word that the gateway's receipt confirmed the stop."""
    home, tmp_path = real_cli
    proc = subprocess.Popen(["/bin/sh", "-c", "trap 'exit 143' TERM; echo ready; sleep 30 >/dev/null 2>&1 & wait"],
                            start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert proc.stdout.readline() == "ready\n"
    cid = "c" * 32
    lock = home / "resident-sessions" / (cid + ".lock")
    lock.mkdir(parents=True)
    (lock / "pid").write_text(f"{proc.pid}\n")
    monkeypatch.setattr(p, "STOP_GRACE", 5)
    data = {"conversation_id": cid}
    p._stop_resident(home, proc, data, "signal")
    assert data["status"] == "cancelled" and data["cancel"]["graceful"] and data["exit_code"] == 143
    assert not p._group_alive(proc.pid)
    assert not lock.exists(), "the runner's own dead shell lock blocks a resend"
    # A lock that names another process is never touched.
    other = subprocess.Popen(["/bin/sh", "-c", "exit 0"], start_new_session=True)
    other.wait()
    lock.mkdir()
    (lock / "pid").write_text("1\n")
    p._drop_own_lock(home, cid, other.pid)
    assert lock.exists()


@pytest.mark.parametrize("shell", ["trap '' TERM; echo ready; sleep 30", "trap 'exit 125' TERM; echo ready; sleep 30 >/dev/null 2>&1 & wait"],
                         ids=["killed", "unconfirmed"])
def test_a_stop_the_gateway_did_not_confirm_stays_unknown(real_cli, monkeypatch, shell):
    """The group being gone proves only the client stopped; without its 143 the turn inside the
    gateway is not known to have ended, so the cancel stays unknown and the lock remains as evidence."""
    home, _ = real_cli
    proc = subprocess.Popen(["/bin/sh", "-c", shell], start_new_session=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert proc.stdout.readline() == "ready\n"
    cid = "d" * 32
    lock = home / "resident-sessions" / (cid + ".lock")
    lock.mkdir(parents=True)
    (lock / "pid").write_text(f"{proc.pid}\n")
    monkeypatch.setattr(p, "STOP_GRACE", 0.5)
    data = {"conversation_id": cid}
    p._stop_resident(home, proc, data, "request")
    assert data["status"] == "unknown" and "did not confirm" in data["error"]
    assert "cancel" not in data
    assert not p._group_alive(proc.pid)
    assert lock.exists()


def test_resident_shell_keeps_a_reply_that_beat_the_stop(real_cli, monkeypatch, tmp_path):
    """TERM reaches the shell while the turn is ending: the client answers 0 with the reply, and the
    shell passes that on (registry idle, reply on stdout) instead of recording an interruption."""
    home, _ = real_cli
    monkeypatch.setenv("FAKE_DELAY", "1")
    monkeypatch.setenv("FAKE_STOP_RC", "0")
    reg = tmp_path / "reg"
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Specialist handoff (runtime record)\nCurrent agent request:\nslow-ish\nEnd current agent request.\n")
    env = {**os.environ, "RESIDENT_SESSION_DIR": str(reg), "TURN_TIMEOUT": "30", "KILL_GRACE": "5"}
    shell = subprocess.Popen(["/bin/sh", str(p.RESIDENT), "start", "late", "--profile", "writer", "-f", str(prompt)],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    assert wait_for(lambda: len(fake_calls(tmp_path)) == 1)  # the client is up and has the turn
    shell.send_signal(signal.SIGTERM)
    out, err = shell.communicate(timeout=20)
    assert shell.returncode == 0, err
    assert out.strip() == "reply to slow-ish"
    record = json.loads((reg / "late.json").read_text())
    assert record["status"] == "idle" and record["turns"] == 1 and record["session_id"].startswith("sid-")
    assert "after a stop that came too late" in (reg / "late.log").read_text()


def test_cancel_finished_before_the_stop_keeps_the_result(tmp_path):
    proc = subprocess.Popen(["/bin/sh", "-c", "echo done"], start_new_session=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    proc.wait()
    data = {"conversation_id": "d" * 32}
    p._stop_resident(tmp_path, proc, data, "request")
    assert data["status"] == "completed" and data["cancel_too_late"] and "done" in data["result"]


def test_runner_signal_is_an_orderly_cancel(real_cli):
    # Gateway /stop reaping and shutdown signal the runner itself.
    home, tmp_path = real_cli
    launched = call("writer", kind="work", wait=False, message="SLOW draft")
    cid = launched["conversation_id"]
    assert wait_for(lambda: len(fake_calls(tmp_path)) == 1)
    runner = [line for line in subprocess.run(["ps", "-ax", "-o", "pid=,command="], capture_output=True,
                                              text=True).stdout.splitlines()
              if launched["job_id"] + ".request" in line and "specialist-call" in line]
    assert len(runner) == 1
    os.kill(int(runner[0].split()[0]), signal.SIGTERM)
    assert wait_for(lambda: session("status", cid)["status"] != "running")
    data = session("status", cid)
    assert data["status"] == "cancelled" and data["cancel"]["source"] == "signal"
    assert not p._group_alive(data["pgid"])


def test_blocking_cli_call_cancels_on_interrupt_and_detaches_on_yield(real_cli, monkeypatch):
    home, tmp_path = real_cli
    began = time.monotonic()
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: time.monotonic() - began > 1), (lambda: False)))
    interrupted = call("writer", kind="work", message="SLOW draft")
    assert interrupted["status"] == "cancelled" and not p._group_alive(interrupted["pgid"])
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: False), (lambda: True)))
    yielded = call("writer", kind="work", message="quick draft")
    assert yielded["detached"] and yielded["status"] in {"accepted", "running"}
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: False), (lambda: False)))
    done = session_args(action="wait", conversation_id=yielded["conversation_id"], timeout=30)
    assert done["conversations"][0]["status"] == "completed"


def test_cancel_before_dispatch_never_runs(caller, monkeypatch):
    home, calls = caller
    commands = background(caller, monkeypatch)
    accepted = call("writer", kind="work")
    cid = accepted["conversation_id"]
    cancelled = session_args(action="cancel", conversation_id=cid)
    assert cancelled["status"] == "cancelled" and cancelled["cancel"]["before_dispatch"]
    with pytest.raises(FileNotFoundError):
        p._run(Path(shlex.split(commands[0]["command"])[-1]))
    assert not calls
    # Queued for a runner that already holds the lock: the stop file wins before dispatch.
    second = call("writer", kind="work")
    path = Path(shlex.split(commands[1]["command"])[-1])
    p._request_stop(path.parent, second["job_id"])
    assert p._run(path)["status"] == "cancelled" and not calls
    assert not (path.parent / (second["job_id"] + ".stop")).exists()
    resumed = call("writer", conversation_id=cid, message="again")
    assert resumed["status"] == "accepted"
    assert p._read(path.parent / (cid + ".json"))["after_cancel"]["before_dispatch"]


def test_cancel_refuses_what_it_cannot_stop(caller, monkeypatch):
    inquiry = call()
    assert inquiry["backend"] == "a2a"
    assert "cannot be cancelled" in session_args(action="cancel", conversation_id=inquiry["conversation_id"])["error"]
    done = call("writer", kind="work")
    assert "Nothing to cancel" in session_args(action="cancel", conversation_id=done["conversation_id"])["error"]

    def uncertain(home, data, message):
        raise RuntimeError("lost")

    monkeypatch.setattr(p, "_resident", uncertain)
    unknown = call("writer", kind="work")
    assert "reconcile" in session_args(action="cancel", conversation_id=unknown["conversation_id"])["error"]
    # A record left running with no runner is not cancelled blind.
    record = caller[0] / "specialist-sessions" / (done["conversation_id"] + ".json")
    data = p._read(record)
    data["status"] = "running"
    p._write(record, data)
    assert "reconcile" in session_args(action="cancel", conversation_id=done["conversation_id"])["error"]


def test_active_conversations_are_capped_per_session(caller):
    home, calls = caller
    (home / "config.yaml").write_text(yaml.safe_dump({
        "specialist_call": {"resident_targets": sorted(p.TARGETS["assistant"]), "max_active": 1}}))
    first = call("writer", kind="work")
    record = home / "specialist-sessions" / (first["conversation_id"] + ".json")
    data = p._read(record)
    data["status"] = "running"
    p._write(record, data)
    before = len(calls)
    assert "limit 1" in call("writer", kind="work")["error"]
    assert len(calls) == before
    data["owner"] = "someone-else"
    p._write(record, data)
    assert call("writer", kind="work")["status"] == "completed"


def test_wait_is_released_by_a_new_message_without_stopping(caller, monkeypatch):
    home, _ = caller
    first = call("writer", kind="work", group="cmp")
    record = home / "specialist-sessions" / (first["conversation_id"] + ".json")
    data = p._read(record)
    data.update(status="running", started_at=time.time() - 5)
    p._write(record, data)
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: False), (lambda: True)))
    released = session_args(action="wait", group="cmp")
    assert released["released_by"] == "user_message" and released["pending"] == [first["conversation_id"]]
    assert not released["timed_out"] and released["conversations"][0]["elapsed_seconds"] >= 5
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: True), (lambda: False)))
    assert session_args(action="wait", conversation_ids=[first["conversation_id"]])["released_by"] == "interrupt"
    monkeypatch.setattr(p, "_interrupt_probes", lambda: ((lambda: False), (lambda: False)))
    timed = session_args(action="wait", conversation_id=first["conversation_id"], timeout=1)
    assert timed["timed_out"] and "nothing was stopped" in timed["note"]
    assert p._read(record)["status"] == "running"
    other = call("writer", kind="work")
    anyone = session_args(action="wait", conversation_ids=[first["conversation_id"], other["conversation_id"]], mode="any")
    assert not anyone["timed_out"] and anyone["pending"] == [first["conversation_id"]]


@pytest.mark.parametrize("args", [
    {"action": "wait"},
    {"action": "wait", "conversation_id": "a" * 32, "group": "x"},
    {"action": "wait", "conversation_ids": []},
    {"action": "wait", "conversation_ids": ["a" * 32], "mode": "some"},
    {"action": "wait", "conversation_ids": ["a" * 32], "timeout": 0},
    {"action": "wait", "group": "../x"},
    {"action": "wait", "group": "nothing-here"},
    {"action": "status", "conversation_id": "a" * 32, "mode": "all"},
    {"action": "cancel", "conversation_id": "a" * 32, "timeout": 5},
])
def test_wait_and_cancel_argument_validation(caller, args):
    assert "error" in session_args(**args)


@pytest.mark.parametrize("args", [{"wait": "no"}, {"group": "bad group"}, {"group": "x" * 41}])
def test_call_argument_validation(caller, args):
    assert "error" in call("writer", kind="work", **args)
    assert not caller[1]


def test_wait_limit_stays_below_the_callers_tool_deadline(tmp_path, monkeypatch):
    home = tmp_path / "profiles" / "assistant"
    home.mkdir(parents=True)
    monkeypatch.delenv("RESIDENT_DEADLINE", raising=False)

    def limit(config, requested=None):
        (home / "config.yaml").write_text(yaml.safe_dump(config))
        return p._wait_limit(home, requested)

    assert limit({}) == 390  # upstream's 420 s tool deadline, minus the margin
    assert limit({"timeouts": {"tools": {"sequential_call": 960}}, "specialist_call": {"wait_timeout": 900}}) == 900
    assert limit({"timeouts": {"tools": {"sequential_call": 300}}, "specialist_call": {"wait_timeout": 900}}) == 270
    assert limit({"timeouts": {"tools": {"concurrent_batch": 100}}}) == 70
    assert limit({"timeouts": {"tools": {"sequential_call": 960}}}, requested=60) == 60
    assert limit({"timeouts": {"tools": {"sequential_call": 0}}}) == 390
    # Upstream's coercion: numeric strings count, null/invalid fall back to the concurrent deadline.
    assert limit({"timeouts": {"tools": {"sequential_call": "300"}}, "specialist_call": {"wait_timeout": 900}}) == 270
    assert limit({"timeouts": {"tools": {"sequential_call": None, "concurrent_batch": 200}}}) == 170
    assert limit({"timeouts": {"tools": {"sequential_call": True, "concurrent_batch": "bad"}}}) == 390
    monkeypatch.setenv("HERMES_CONCURRENT_TOOL_TIMEOUT_S", "150")
    assert limit({}) == 120
    assert limit({"timeouts": {"tools": {"concurrent_batch": 600}}}) == 570
    monkeypatch.delenv("HERMES_CONCURRENT_TOOL_TIMEOUT_S")
    monkeypatch.setenv("RESIDENT_DEADLINE", str(time.time() + 100))
    monkeypatch.setattr(p.turn_env, "gateway_client_runtime", lambda: False)
    assert 90 <= limit({"timeouts": {"tools": {"sequential_call": 5460}}}) <= 95
    # Where the CLI is a gateway client the shell's deadline never arrives; the gateway's own
    # environment is not the turn's, so only the configured bounds apply.
    monkeypatch.setattr(p.turn_env, "gateway_client_runtime", lambda: True)
    assert limit({"timeouts": {"tools": {"sequential_call": 5460}}}) == 5430


def test_handoff_after_cancel_names_the_uncertain_step():
    base = {"conversation_id": "a" * 32, "job_id": "b" * 32, "initial_job_id": "c" * 32,
            "initial_request": "hello", "requester_profile": "assistant"}
    assert "Previous turn" not in p._handoff(dict(base), "next")
    resumed = p._handoff({**base, "resident_id": "sid", "after_cancel": {"graceful": True}}, "next")
    assert "Previous turn: CANCELLED by the caller" in resumed and "may or may not have taken effect" in resumed
    fresh = p._handoff({**base, "resident_id": "", "after_cancel": {"graceful": False}}, "next")
    assert "fresh session" in fresh and "self-contained" in fresh
    queued = p._handoff({**base, "resident_id": "sid", "after_cancel": {"before_dispatch": True}}, "next")
    assert "nothing of it ran" in queued


def test_cancelled_reconcile_turn_stays_reconcile_only(caller, monkeypatch):
    home, _ = caller
    commands = background(caller, monkeypatch)
    started = call("writer", kind="work")
    cid = started["conversation_id"]
    record = home / "specialist-sessions" / (cid + ".json")
    data = p._read(record)
    data.update(status="interrupted", resident_id="resident-sid", reconciliation={"resume_permitted": False})
    p._write(record, data)
    # Cancelled before dispatch.
    call("writer", conversation_id=cid, kind="reconcile", message="Reconcile children.")
    assert session_args(action="cancel", conversation_id=cid)["status"] == "interrupted"
    assert "error" in call("writer", conversation_id=cid, kind="work", message="resume work")
    # Cancelled by its runner.
    call("writer", conversation_id=cid, kind="reconcile", message="Reconcile children.")
    path = Path(shlex.split(commands[-1]["command"])[-1])
    monkeypatch.setattr(p, "_resident", lambda home, data, message: data.update(status="cancelled", cancel={}))
    assert p._run(path)["status"] == "interrupted"
    assert "error" in call("writer", conversation_id=cid, kind="work", message="resume work")
    assert "error" in call("writer", conversation_id=cid, message="resume work")


def test_inbound_inquiry_cannot_detach(caller, monkeypatch):
    home, calls = caller
    monkeypatch.setattr(p, "_scope", lambda: (home, "owner-one", False, True))
    assert "synchronous" in call(wait=False)["error"]
    assert not calls and not list((home / "specialist-sessions").glob("*.json"))



def test_runner_finds_hermes_without_pythonpath(tmp_path):
    # The gateway puts its checkout on sys.path inside its own bootstrap, so a bare
    # `sys.executable script` child could not import hermes_yaml (every runner died).
    probe = tmp_path / "probe.py"
    probe.write_text("import json, sys, hermes_yaml, tools.interrupt\n"
                     "print(json.dumps({'argv': sys.argv, 'name': __name__}))\n")
    command = p.runner_command(probe, tmp_path / "job.request")
    assert "-I" in command, "runners must not depend on the caller's environment"
    # App chat launches go through the terminal tool; an inline `python -c` there asks
    # the user to approve every specialist call.
    from tools.approval_detection import detect_dangerous_command
    assert detect_dangerous_command(shlex.join(command))[0] is False
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    run = subprocess.run(command, env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == {"argv": [str(probe), str(tmp_path / "job.request")], "name": "__main__"}


def test_runner_command_falls_back_outside_a_managed_install(monkeypatch, tmp_path):
    import builtins
    real_import = builtins.__import__

    def no_launchers(name, *args, **kwargs):
        if name == "hermes_cli" and args[2] and "_launchers" in args[2]:
            raise ImportError("no PM launcher")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_launchers)
    assert p.runner_command(tmp_path / "x.py", "r") == [sys.executable, str(tmp_path / "x.py"), "r"]


SKILL = PLUGIN.parent / "skills" / "manage-conversations" / "SKILL.md"
SKILL_TOOL_REFERENCE = 'skill_view(name="specialist-call:manage-conversations")'


class SkillCtx:
    def __init__(self, profile, fail=False):
        self.profile_name, self.tools, self.skills, self.fail = profile, [], {}, fail

    def register_tool(self, **kw):
        self.tools.append(kw)

    def register_skill(self, name, path, description="", frontmatter=None):
        if self.fail:
            raise ValueError("bad")
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path


def load_with_home(monkeypatch, home, local=None):
    """A fresh plugin module whose roster, and so its skill audience, was read under `home`."""
    monkeypatch.setenv("HOME", str(home))
    if local is not None:
        overlay = home / ".hermes/plugin-data/specialist-call/local_targets.json"
        overlay.parent.mkdir(parents=True)
        overlay.write_text(json.dumps(local))
    module_spec = importlib.util.spec_from_file_location("specialist_call_audience_test", PLUGIN)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("profile", ["assistant", "creator", "marketer"])
def test_every_caller_gets_the_conversation_skill(profile, tmp_path, monkeypatch):
    module = load_with_home(monkeypatch, tmp_path)
    ctx = SkillCtx(profile)
    module.register(ctx)
    assert len(ctx.tools) == 2
    assert ctx.skills == {"manage-conversations": SKILL}


@pytest.mark.parametrize("profile", ["writer", "researcher", "default"])
def test_a_profile_off_the_roster_gets_neither_tools_nor_skill(profile, tmp_path, monkeypatch):
    module = load_with_home(monkeypatch, tmp_path)
    ctx = SkillCtx(profile)
    module.register(ctx)
    assert ctx.tools == [] and ctx.skills == {}
    module.register_skills(ctx, profile)
    assert ctx.skills == {}


def test_an_overlay_caller_gets_the_tools_and_the_skill(tmp_path, monkeypatch):
    module = load_with_home(monkeypatch, tmp_path, {"advisor": ["researcher"]})
    ctx = SkillCtx("advisor")
    module.register(ctx)
    assert len(ctx.tools) == 2
    assert ctx.skills == {"manage-conversations": SKILL}
    other = SkillCtx("writer")
    module.register(other)
    assert other.tools == [] and other.skills == {}


def test_a_failed_skill_registration_keeps_both_tools(caplog):
    ctx = SkillCtx("assistant", fail=True)
    with caplog.at_level("WARNING", logger=p.logger.name):
        p.register(ctx)
    assert len(ctx.tools) == 2 and ctx.skills == {}
    assert any(r.levelname == "WARNING" and "specialist-call" in r.getMessage() for r in caplog.records)


def test_both_tool_descriptions_name_the_skill():
    ctx = SkillCtx("assistant")
    p.register(ctx)
    assert len(ctx.tools) == 2
    assert all(SKILL_TOOL_REFERENCE in tool["description"] for tool in ctx.tools)


def test_the_skill_keeps_the_reconcile_and_handoff_semantics():
    # Static contract check, key meaning only: what a handoff proves and what an uncertain
    # result permits. Callers' own references point here instead of restating it.
    text = " ".join(SKILL.read_text(encoding="utf-8").split())
    for phrase in (
        "distinguishes your message from direct human input",
        "does not authenticate a human approval",
        "never retry it, close it, dispatch a replacement automatically or switch its backend",
        "requires a recorded dead process group and no live, foreign or unverifiable shell lock",
        "stays as evidence, never removed",
        "records `interrupted`, keeps effects `unknown`",
        "never permits continuation of WORK in that conversation",
        "Closing it is bookkeeping, not acceptance",
        "A2A has no local liveness proof and remains blocked",
        "Do not signal stored PIDs or steal locks",
        "`interrupted` is not proof that the work stopped",
        "never send work into a conversation that was once `interrupted`",
        "waits for, cancels or reconciles each by its actual status",
    ):
        assert phrase in text
