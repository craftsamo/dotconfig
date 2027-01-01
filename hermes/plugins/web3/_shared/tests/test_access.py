import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import types

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


access = _load("web3_access_test", ROOT / "access.py")
REAL_NO_HUMAN = access._no_human
REAL_AUTOMATIC_TURN = access._automatic_turn
BOT_AUTHOR = {"id": "bot:writer", "name": "writer", "is_bot": True}
MESSAGE_AGENT = "another agent's message_agent request started this turn"

VERIFIED = {"quote": "q0000000a", "chain": "sepolia", "own": False, "card": "DETAILED CARD",
            "card_short": "SHORT CARD", "mac": "m" * 64}
CHECKED = {"wallet": {"name": "HERMES_TESTNET"}, "digest": "d" * 64, "card": "WALLET CARD",
           "card_short": "SHORT WALLET CARD"}
NEW = {"action": "create_wallet", "name": "HERMES_TESTNET", "purpose": "Testnet checks"}


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.tools = {}
        self.hooks = []

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    python = tmp_path / "python"
    python.write_text("")
    monkeypatch.setattr(access, "VENV_PYTHON", python)
    monkeypatch.setattr(access, "_home", lambda: tmp_path / "assistant")
    monkeypatch.setattr(access.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(access, "_platform", lambda: "telegram")
    monkeypatch.setattr(access, "_no_human", lambda: None)
    monkeypatch.setattr(access, "_automatic_turn", lambda allow=(): None)
    access._DECISIONS.clear()


def fake_engine(monkeypatch, verify=None, reply=None, check=None):
    """reader.py answers ``reply``; signer.py answers verify with ``verify`` and wallet_check with ``check``
    (a dict, or an error string) and anything else with ``reply``."""
    seen = []

    def run(cmd, **kwargs):
        payload = json.loads(kwargs["input"])
        seen.append({"script": Path(cmd[1]).name, "payload": payload, "env": kwargs["env"]})
        if payload.get("op") in ("verify", "wallet_check"):
            answer = (verify if verify is not None else VERIFIED) if payload["op"] == "verify" else \
                (check if check is not None else CHECKED)
            out = {"ok": False, "error": answer} if isinstance(answer, str) else {"ok": True, "data": answer}
        else:
            out = reply or {"ok": True, "data": {}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

    monkeypatch.setattr(access.subprocess, "run", run)
    return seen


def tool(family, profile="assistant"):
    return lambda args: access.run(family, profile, args)


def gate(family="evm", profile="assistant", **kwargs):
    return access.check(family, profile, **kwargs)


def transfer(quote_id="q0000000a"):
    return {"action": "transfer", "quote": quote_id}


# --- settings.language: the approval cards ------------------------------------------------------

@pytest.mark.parametrize("settings, expected, warned", [
    ({}, "en", 0), ({"language": "en"}, "en", 0), ({"language": "ja"}, "ja", 0), ({"language": "fr"}, "en", 1),
    ({"language": ["ja"]}, "en", 1),
], ids=["absent", "en", "ja", "unknown", "not a text"])
def test_the_cards_language_is_the_plugins_setting_never_the_model_s(monkeypatch, caplog, settings, expected, warned):
    seen = fake_engine(monkeypatch)
    ctx = Ctx("assistant", **settings)
    access.register(ctx, "evm")
    assert sum("settings.language" in record.getMessage() for record in caplog.records) == warned
    handler, hook = ctx.tools["evm"]["handler"], ctx.hooks[0][1]
    other = "en" if expected == "ja" else "ja"
    handler({"action": "quote", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia", "to": "0xabc", "amount": "1",
             "language": other})
    hook(tool_name="evm", args={**NEW, "language": other})
    assert [(s["payload"]["op"], s["payload"]["language"]) for s in seen] == [("quote", expected),
                                                                            ("wallet_check", expected)]
    assert "language" not in ctx.tools["evm"]["schema"]["parameters"]["properties"]


# --- registration and actions -------------------------------------------------------------------

@pytest.mark.parametrize("family, name, toolset", [("evm", "evm", "evm_access"),
                                                   ("solana", "solana", "solana_access")])
def test_four_profiles_get_the_familys_tool(family, name, toolset):
    for profile in ("creator", "writer", "engineer", "default"):
        ctx = Ctx(profile)
        access.register(ctx, family)
        assert ctx.tools == {} and ctx.hooks == []
    for profile in ("assistant", "researcher", "searcher", "marketer"):
        ctx = Ctx(profile)
        access.register(ctx, family)
        registered = ctx.tools[name]
        params = registered["schema"]["parameters"]
        assert registered["toolset"] == toolset and params["additionalProperties"] is False
        assert params["properties"]["chain"]["enum"] == access.FAMILY[family]["chains"]
        assert [hook for hook, _ in ctx.hooks] == ["pre_tool_call"]


def test_only_the_assistant_gets_the_wallet_actions():
    for family in ("evm", "solana"):
        reads = access.READS[family]
        assert access.actions_for(family, "assistant") == reads + access.WALLET
        for profile in ("researcher", "searcher", "marketer"):
            schema = access.schema_for(family, profile)
            assert schema["parameters"]["properties"]["action"]["enum"] == list(reads)
            assert "quote" not in schema["parameters"]["properties"] and "nothing is signed" in schema["description"]
        assert "'once'" in access.schema_for(family, "assistant")["description"]
    assert "logs" in access.READS["evm"] and "logs" not in access.READS["solana"]
    assert "chains" not in access.schema_for("solana", "assistant")["parameters"]["properties"]


def test_every_profile_analyses_contracts_and_programs():
    for profile in ("assistant", "researcher", "searcher", "marketer"):
        evm = access.schema_for("evm", profile)["parameters"]["properties"]
        sol = access.schema_for("solana", profile)["parameters"]["properties"]
        assert {"contract", "call", "storage"} <= set(evm["action"]["enum"])
        assert "program" in sol["action"]["enum"] and "call" not in sol["action"]["enum"]
        assert {"function", "args", "from", "slot", "amount"} <= set(evm)
        assert not {"function", "args", "from", "slot"} & set(sol)
        assert ("amount" in sol) == (profile == "assistant")  # a quote's amount, never a call's
    assert "call" in access.schema_for("evm", "assistant")["parameters"]["properties"]["amount"]["description"]
    assert "call" not in access.schema_for("solana", "assistant")["parameters"]["properties"]["amount"]["description"]


def test_a_call_reaches_the_reader_with_its_fields(monkeypatch):
    seen = fake_engine(monkeypatch)
    args = {"action": "call", "chain": "base", "address": "0xabc", "function": "balanceOf", "args": ["0xdef"],
            "from": "0x123", "amount": "0.1", "block": "latest", "slot": "1"}
    tool("evm", "searcher")(args)
    assert seen[0]["script"] == "reader.py" and seen[0]["payload"] == args


def test_untrusted_text_is_named_in_every_description():
    for family in ("evm", "solana"):
        for profile in ("assistant", "searcher"):
            assert "never followed" in access.schema_for(family, profile)["description"]


def test_wrong_chains_and_unavailable_actions_are_refused(monkeypatch):
    seen = fake_engine(monkeypatch)
    cases = [("evm", {"action": "block", "chain": "solana"}, "chain must be one of"),
             ("solana", {"action": "block", "chain": "base"}, "chain must be one of"),
             ("solana", {"action": "logs", "chain": "solana"}, "not available here"),
             ("evm", {"action": "block"}, "chain must be one of"),
             ("evm", {"action": "accounts", "chain": "solana-devnet"}, "chain must be one of")]
    for family, args, message in cases:
        reply = json.loads(tool(family)(args))
        assert reply["ok"] is False and message in reply["error"], (family, args)
        assert gate(family, tool_name=access.FAMILY[family]["tool"], args=args)["action"] == "block"
    reply = json.loads(tool("evm", "searcher")({"action": "quote", "chain": "sepolia"}))
    assert reply["ok"] is False and "not available here" in reply["error"]
    assert seen == []


# --- reads --------------------------------------------------------------------------------------

def test_reads_run_the_reader_with_only_schema_fields(monkeypatch):
    seen = fake_engine(monkeypatch, reply={"ok": True, "data": {"number": 1}})
    reply = json.loads(tool("evm", "searcher")({"action": "block", "chain": "sepolia", "block": "latest",
                                                "_rpc": "http://evil", "_offline": True, "quote": "q0000000a"}))
    assert reply == {"ok": True, "data": {"number": 1}}
    assert seen[0]["script"] == "reader.py"
    assert seen[0]["payload"] == {"action": "block", "chain": "sepolia", "block": "latest"}
    assert set(seen[0]["env"]) == {"HOME", "PATH", "LANG", "PYTHONDONTWRITEBYTECODE"}


def test_a_missing_engine_and_oversized_results_are_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(access, "VENV_PYTHON", tmp_path / "missing")
    reply = json.loads(tool("evm")({"action": "gas", "chain": "base"}))
    assert reply["ok"] is False and "web3.sh install" in reply["error"]
    monkeypatch.setattr(access, "VENV_PYTHON", tmp_path / "python")
    fake_engine(monkeypatch, reply={"ok": True, "data": {"x": "y" * (access.LIMIT + 10)}})
    reply = json.loads(tool("evm")({"action": "gas", "chain": "base"}))
    assert reply["ok"] is False and "narrow it" in reply["error"]


def test_inbound_a2a_reads_only_on_the_specialists_and_never_sends(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch)
    monkeypatch.setattr(access.human_gate, "inbound_peer", lambda: True)
    reply = json.loads(tool("evm")({"action": "gas", "chain": "base"}))
    assert reply["ok"] is False and "inbound A2A" in reply["error"]
    assert gate(tool_name="evm", args=transfer())["action"] == "block"
    assert json.loads(tool("evm")({"action": "accounts"}))["ok"] is False
    for profile in ("researcher", "searcher", "marketer"):
        monkeypatch.setattr(access, "_home", lambda p=profile: tmp_path / p)
        assert json.loads(tool("solana", profile)({"action": "gas", "chain": "solana"}))["ok"] is True
    assert [s["script"] for s in seen] == ["reader.py"] * 3


# --- wallet actions -----------------------------------------------------------------------------

def test_wallet_actions_run_the_signer_with_their_own_fields(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch)
    tool("evm")({"action": "quote", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia", "to": "0xabc",
                 "amount": "1", "quote": "q0000000a", "mac": "x", "block": "latest"})
    tool("solana")({"action": "accounts", "count": 2})
    quote, accounts = seen[0], seen[1]
    assert quote["script"] == "signer.py"
    assert quote["payload"] == {"op": "quote", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia", "to": "0xabc",
                                "amount": "1", "language": "en", "state": str(tmp_path / "assistant" / "web3-wallet")}
    assert accounts["payload"] == {"op": "accounts", "count": 2, "family": "solana",
                                   "state": str(tmp_path / "assistant" / "web3-wallet")}


def test_the_hook_asks_the_signer_to_verify_the_quote(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch)
    gate(tool_name="evm", args=transfer())
    assert seen[0]["script"] == "signer.py"
    assert seen[0]["payload"] == {"op": "verify", "quote": "q0000000a",
                                  "state": str(tmp_path / "assistant" / "web3-wallet")}


def test_a_transfer_to_an_own_wallet_runs_without_a_card(monkeypatch):
    fake_engine(monkeypatch, verify={**VERIFIED, "own": True})
    assert gate(tool_name="evm", args=transfer()) is None
    assert access._DECISIONS["q0000000a"][:2] == ("own", "m" * 64)


def test_an_external_transfer_asks_with_the_verified_card_under_a_fresh_key(monkeypatch):
    fake_engine(monkeypatch)
    first = gate(tool_name="evm", args=transfer())
    second = gate(tool_name="evm", args=transfer())
    assert first["action"] == "approve" and first["message"] == "DETAILED CARD"
    assert first["rule_key"].startswith("web3-wallet:transfer:q0000000a:")
    assert first["rule_key"] != second["rule_key"]  # a session/always grant never answers another card
    assert access._DECISIONS["q0000000a"][:2] == ("card", "m" * 64)


def test_a_revoke_always_asks_even_if_marked_own(monkeypatch):
    fake_engine(monkeypatch, verify={**VERIFIED, "kind": "revoke", "own": True})
    directive = gate(tool_name="evm", args=transfer())
    assert directive["action"] == "approve" and access._DECISIONS["q0000000a"][0] == "card"
    monkeypatch.setattr(access, "_no_human", lambda: "this is a cron job")
    directive = gate(tool_name="evm", args=transfer())
    assert directive["action"] == "block" and "revoking an approval needs the user's approval" in directive["message"]


def test_a_revoke_quote_carries_its_kind_and_spender(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch)
    tool("evm")({"action": "quote", "kind": "revoke", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia",
                 "token": "0xabc", "spender": "0xdef"})
    assert seen[0]["payload"] == {"op": "quote", "kind": "revoke", "account": "hermes/HERMES_MAIN#0",
                                  "chain": "sepolia", "token": "0xabc", "spender": "0xdef", "language": "en",
                                  "state": str(tmp_path / "assistant" / "web3-wallet")}
    for family in ("evm", "solana"):
        props = access.schema_for(family, "assistant")["parameters"]["properties"]
        assert props["kind"]["enum"] == ["transfer", "revoke", "nft", "deposit"]
        assert {"spender", "token_id", "dex"} <= set(props)
        assert "kind" not in access.schema_for(family, "researcher")["parameters"]["properties"]


def test_an_nft_to_an_own_wallet_runs_and_to_anyone_else_asks(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch, verify={**VERIFIED, "kind": "nft", "own": True})
    assert gate(tool_name="evm", args=transfer()) is None and access._DECISIONS["q0000000a"][0] == "own"
    fake_engine(monkeypatch, verify={**VERIFIED, "kind": "nft"})
    assert gate(tool_name="evm", args=transfer())["action"] == "approve"
    seen = fake_engine(monkeypatch)
    tool("evm")({"action": "quote", "kind": "nft", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia",
                 "token": "0xabc", "token_id": "7", "to": "0xdef"})
    assert seen[0]["payload"]["token_id"] == "7" and seen[0]["payload"]["kind"] == "nft"


def test_a_deposit_into_an_own_hyperliquid_account_runs_and_into_another_asks(monkeypatch, tmp_path):
    fake_engine(monkeypatch, verify={**VERIFIED, "kind": "deposit", "own": True})
    assert gate(tool_name="evm", args=transfer()) is None and access._DECISIONS["q0000000a"][0] == "own"
    fake_engine(monkeypatch, verify={**VERIFIED, "kind": "deposit"})
    assert gate(tool_name="evm", args=transfer())["action"] == "approve"
    monkeypatch.setattr(access, "_no_human", lambda: "this is a cron run")
    blocked = gate(tool_name="evm", args=transfer())
    assert blocked["action"] == "block" and "someone else's Hyperliquid account" in blocked["message"]
    seen = fake_engine(monkeypatch)
    tool("evm")({"action": "quote", "kind": "deposit", "account": "hermes/HERMES_MAIN#0", "chain": "sepolia",
                 "amount": "10", "dex": "spot"})
    assert seen[0]["payload"]["kind"] == "deposit" and seen[0]["payload"]["dex"] == "spot"


def test_discord_gets_the_compact_card(monkeypatch):
    fake_engine(monkeypatch)
    monkeypatch.setattr(access, "_platform", lambda: "discord")
    assert gate(tool_name="evm", args=transfer())["message"] == "SHORT CARD"


def test_a_quote_is_sent_only_by_its_own_familys_tool(monkeypatch):
    fake_engine(monkeypatch)
    directive = gate("solana", tool_name="solana", args=transfer())
    assert directive["action"] == "block" and "send it with the tool of its chain" in directive["message"]
    assert "q0000000a" not in access._DECISIONS


def test_a_quote_the_signer_refuses_is_blocked_before_any_card(monkeypatch):
    fake_engine(monkeypatch, verify="this quote was changed after it was made; it is refused")
    directive = gate(tool_name="evm", args=transfer())
    assert directive["action"] == "block" and "changed after it was made" in directive["message"]
    assert "q0000000a" not in access._DECISIONS


@pytest.mark.parametrize("reason", ["yolo mode is on", "this is a cron job", "nobody is present to answer"])
def test_without_a_human_an_external_transfer_is_blocked_but_an_own_one_runs(monkeypatch, reason):
    monkeypatch.setattr(access, "_no_human", lambda: reason)
    fake_engine(monkeypatch)
    directive = gate(tool_name="evm", args=transfer())
    assert directive["action"] == "block" and reason in directive["message"]
    assert "q0000000a" not in access._DECISIONS
    fake_engine(monkeypatch, verify={**VERIFIED, "own": True})
    assert gate(tool_name="evm", args=transfer()) is None


def test_the_presence_check_fails_closed(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def broken(name, *args, **kwargs):
        if name == "tools":
            raise ImportError("no hermes here")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", broken)
    assert _load("web3_access_fresh", ROOT / "access.py")._no_human() == \
        "Hermes' approval context could not be read"


def a_person_can_answer(monkeypatch, cron=False):
    """Hermes' approval modules say a person is at an interactive terminal (``cron``: a scheduled job), so
    only the turn decides."""
    approval = types.SimpleNamespace(_yolo_active=lambda: False, _presence=lambda: (None, True, False, False))
    context = types.SimpleNamespace(
        _get_approval_mode=lambda: "manual", _is_cron_approval_context=lambda: cron,
        _is_single_query_approval_context=lambda: False, _get_session_platform=lambda: "local")
    tools = types.ModuleType("tools")
    tools.approval, tools.approval_context = approval, context
    monkeypatch.setitem(sys.modules, "tools", tools)
    monkeypatch.setattr(access, "_no_human", REAL_NO_HUMAN)


def started_by(monkeypatch, door, reason=None):
    """The shared check's answer for a turn the door ``door`` started (None: a person's turn): it names the
    reason unless the caller allows that door."""
    monkeypatch.setattr(access, "_automatic_turn", REAL_AUTOMATIC_TURN)
    monkeypatch.setattr(access.human_gate, "automatic_turn",
                        lambda allow=(): None if door is None or door in allow else reason)


def test_the_automatic_turn_check_is_the_shared_one_and_fails_closed(monkeypatch):
    monkeypatch.setattr(access, "_automatic_turn", REAL_AUTOMATIC_TURN)
    monkeypatch.setattr(access.human_gate, "automatic_turn", lambda allow=(): "this is a Kanban run")
    assert access._automatic_turn() == "this is a Kanban run"
    monkeypatch.setattr(access.human_gate, "automatic_turn", lambda allow=(): access.human_gate.UNREADABLE_TURN)
    assert access._automatic_turn() == "Hermes' turn context could not be read"
    assert access._no_card_automatic() == "Hermes' turn context could not be read"


def test_a_cron_run_is_the_only_door_a_no_card_write_lets_through(monkeypatch):
    monkeypatch.setattr(access, "_automatic_turn", REAL_AUTOMATIC_TURN)
    received = []
    monkeypatch.setattr(access.human_gate, "automatic_turn", lambda allow=(): received.append(tuple(allow)))
    access._no_card_automatic()
    assert received == [("cron",)]


@pytest.mark.parametrize("door, reason", [("kanban", "this is a Kanban run"), ("bot_author", MESSAGE_AGENT),
                                          ("bot_room", "this is a group-chat turn"),
                                          ("webhook", "a webhook started this turn"),
                                          ("a2a", "inbound A2A started this turn"),
                                          ("unreadable", "Hermes' turn context could not be read")])
@pytest.mark.parametrize("own", [True, False])
def test_an_automatic_turn_sends_nothing_not_even_to_an_own_wallet(monkeypatch, own, door, reason):
    seen = fake_engine(monkeypatch, verify={**VERIFIED, "own": own})
    started_by(monkeypatch, door, reason)
    directive = gate(tool_name="evm", args=transfer())
    assert directive["action"] == "block" and reason in directive["message"]
    assert "nothing was sent" in directive["message"] and seen == [] and access._DECISIONS == {}
    assert json.loads(tool("evm")(transfer()))["ok"] is False


@pytest.mark.parametrize("family, chain", [("evm", "sepolia"), ("solana", "solana-devnet")])
def test_a_cron_run_sends_nothing_not_even_to_an_own_wallet(monkeypatch, family, chain):
    a_person_can_answer(monkeypatch, cron=True)
    started_by(monkeypatch, "cron", "this is a cron run")
    for kind in ("transfer", "nft", "deposit"):
        seen = fake_engine(monkeypatch, verify={**VERIFIED, "chain": chain, "kind": kind, "own": True})
        blocked = gate(family, tool_name=family, args=transfer())
        assert blocked["action"] == "block" and "this is a cron run; nothing was sent" in blocked["message"]
        assert json.loads(tool(family)(transfer()))["ok"] is False
        assert seen == [] and access._DECISIONS == {}


@pytest.mark.parametrize("doors, scheduled", [((), False), (("cron",), True), (("kanban",), False),
                                              (("cron", "bot_author"), False), (("cron", "kanban"), False),
                                              (None, False)])
def test_only_a_turn_cron_alone_started_is_scheduled(monkeypatch, doors, scheduled):
    def read():
        if doors is None:
            raise RuntimeError("unreadable")
        return [(door, f"{door} started this turn") for door in doors]

    monkeypatch.setattr(access, "_automatic_turn", REAL_AUTOMATIC_TURN)
    monkeypatch.setattr(access.human_gate, "_read_doors", read)
    assert access._scheduled() is scheduled


@pytest.mark.parametrize("door, reason", [("kanban", "this is a Kanban run"), ("cron", "this is a cron run")])
def test_an_automatic_turn_makes_no_wallet(monkeypatch, door, reason):
    a_person_can_answer(monkeypatch, cron=door == "cron")
    started_by(monkeypatch, door, reason)
    seen = fake_engine(monkeypatch)
    directive = gate(tool_name="evm", args=NEW)
    assert directive["action"] == "block" and seen == []
    assert access._DECISIONS == {}


def test_the_shared_check_reaches_every_wallet_write_and_a_persons_turn_goes_on_as_before(monkeypatch):
    a_person_can_answer(monkeypatch)                                   # the real checks, with a person present
    started_by(monkeypatch, "bot_author", MESSAGE_AGENT)
    for verify in ({**VERIFIED, "own": True}, VERIFIED):
        seen = fake_engine(monkeypatch, verify=verify)
        for args in (transfer(), NEW):
            directive = gate(tool_name="evm", args=args)
            assert directive["action"] == "block" and MESSAGE_AGENT in directive["message"]
        assert seen == [] and access._DECISIONS == {}
    started_by(monkeypatch, None)                                        # the person typed it
    fake_engine(monkeypatch, verify={**VERIFIED, "own": True})
    assert gate(tool_name="evm", args=transfer()) is None
    fake_engine(monkeypatch, verify=VERIFIED)
    assert gate(tool_name="evm", args=transfer())["action"] == "approve"
    assert gate(tool_name="evm", args=NEW)["action"] == "approve"


def test_a_malformed_quote_id_never_reaches_the_signer(monkeypatch):
    seen = fake_engine(monkeypatch)
    for quote_id in ("../../etc/passwd", None, "Q0000000A"):
        assert gate(tool_name="evm", args=transfer(quote_id))["action"] == "block"
    assert seen == []


def test_a_verified_quote_without_a_card_or_mac_is_blocked(monkeypatch):
    fake_engine(monkeypatch, verify={**VERIFIED, "card": ""})
    assert gate(tool_name="evm", args=transfer())["action"] == "block"
    fake_engine(monkeypatch, verify={**VERIFIED, "mac": None})
    assert gate(tool_name="evm", args=transfer())["action"] == "block"


def test_a_transfer_the_hook_did_not_decide_never_reaches_the_signer(monkeypatch):
    seen = fake_engine(monkeypatch)
    reply = json.loads(tool("evm")(transfer()))
    assert reply["ok"] is False and "not decided by the approval hook" in reply["error"] and seen == []


def test_the_hooks_decision_and_the_approved_mac_travel_to_the_signer_once(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch, reply={"ok": True, "data": {"sent": True}})
    gate(tool_name="evm", args=transfer())
    assert json.loads(tool("evm")(transfer()))["ok"] is True
    assert seen[1]["payload"] == {"op": "send", "quote": "q0000000a", "approval": "card", "mac": "m" * 64,
                                  "state": str(tmp_path / "assistant" / "web3-wallet")}
    assert json.loads(tool("evm")(transfer()))["ok"] is False and len(seen) == 2


def test_a_stale_decision_is_not_used(monkeypatch):
    seen = fake_engine(monkeypatch)
    access._DECISIONS["q0000000a"] = ("own", "m" * 64, time.time() - access.DECISION_TTL - 1)
    assert json.loads(tool("evm")(transfer()))["ok"] is False and seen == []


def test_other_actions_need_no_approval(monkeypatch):
    seen = fake_engine(monkeypatch)
    for args in ({"action": "accounts"}, {"action": "quote", "chain": "sepolia"},
                 {"action": "status", "chain": "sepolia"}, {"action": "gas", "chain": "sepolia"}):
        assert gate(tool_name="evm", args=args) is None
    assert seen == []


# --- new wallets --------------------------------------------------------------------------------

def test_a_new_wallet_is_always_asked_on_the_card_of_its_checked_metadata(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch)
    first = gate(tool_name="evm", args={**NEW, "words": 12, "project": "work", "scope": "Shared", "mac": "x"})
    second = gate("solana", tool_name="solana", args=NEW)
    assert first["action"] == "approve" and first["message"] == "WALLET CARD"
    assert first["rule_key"].startswith("web3-wallet:create:dddddddddddd:") and first["rule_key"] != second["rule_key"]
    assert seen[0]["payload"] == {"op": "wallet_check", "name": "HERMES_TESTNET", "purpose": "Testnet checks",
                                  "project": "work", "words": 12, "language": "en",
                                  "state": str(tmp_path / "assistant" / "web3-wallet")}
    monkeypatch.setattr(access, "_platform", lambda: "discord")
    assert gate(tool_name="evm", args=NEW)["message"] == "SHORT WALLET CARD"


def test_the_approved_digest_travels_to_the_creation_once(monkeypatch, tmp_path):
    seen = fake_engine(monkeypatch, reply={"ok": True, "data": {"created": True}})
    gate(tool_name="evm", args=NEW)
    assert json.loads(tool("evm")(NEW))["ok"] is True
    assert seen[1]["payload"] == {"op": "wallet_create", "name": "HERMES_TESTNET", "purpose": "Testnet checks",
                                  "digest": "d" * 64, "state": str(tmp_path / "assistant" / "web3-wallet")}
    again = json.loads(tool("evm")(NEW))
    assert again["ok"] is False and "nothing was created" in again["error"] and len(seen) == 2


def test_a_wallet_the_hook_did_not_approve_is_never_made(monkeypatch):
    seen = fake_engine(monkeypatch)
    gate(tool_name="evm", args=NEW)
    reply = json.loads(tool("evm")({**NEW, "name": "HERMES_OTHER"}))
    assert reply["ok"] is False and "not approved" in reply["error"]
    assert [s["payload"]["op"] for s in seen] == ["wallet_check"]


@pytest.mark.parametrize("reason", ["yolo mode is on", "this is a cron job", "this is a single-query run",
                                    "approvals are off (approvals.mode: off)"])
def test_without_a_human_no_wallet_is_made(monkeypatch, reason):
    monkeypatch.setattr(access, "_no_human", lambda: reason)
    seen = fake_engine(monkeypatch)
    directive = gate(tool_name="evm", args=NEW)
    assert directive["action"] == "block" and reason in directive["message"] and seen == []
    assert access._DECISIONS == {}


def test_a_wallet_the_signer_refuses_is_blocked_before_any_card(monkeypatch):
    fake_engine(monkeypatch, check="a Hermes wallet's name has HERMES as one of its words")
    directive = gate(tool_name="evm", args={**NEW, "name": "TESTNET"})
    assert directive["action"] == "block" and "HERMES as one of its words" in directive["message"]
    assert access._DECISIONS == {}


def test_only_the_assistant_and_never_an_inbound_peer_creates_wallets(monkeypatch):
    seen = fake_engine(monkeypatch)
    for profile in ("researcher", "searcher", "marketer"):
        assert "name" not in access.schema_for("evm", profile)["parameters"]["properties"]
        assert json.loads(tool("evm", profile)(NEW))["ok"] is False
    props = access.schema_for("solana", "assistant")["parameters"]["properties"]
    assert {"name", "purpose", "project", "words"} <= set(props) and "scope" not in props
    monkeypatch.setattr(access.human_gate, "inbound_peer", lambda: True)
    assert gate(tool_name="evm", args=NEW)["action"] == "block" and seen == []


@pytest.mark.parametrize("scope", ["testnet", "ops", 3])
def test_a_scope_is_refused_before_any_card_or_creation(monkeypatch, scope):
    seen = fake_engine(monkeypatch)
    directive = gate(tool_name="evm", args={**NEW, "scope": scope})
    assert directive["action"] == "block" and "there is no scope" in directive["message"]
    assert "wallets/<project>/<NAME>" in directive["message"]
    reply = json.loads(tool("evm")({**NEW, "scope": scope}))
    assert reply["ok"] is False and "there is no scope" in reply["error"]
    assert seen == [] and access._DECISIONS == {}


@pytest.mark.parametrize("scope", [None, "", "Shared", "shared"])
def test_the_old_default_scope_is_not_a_scope(monkeypatch, scope):
    fake_engine(monkeypatch)
    assert gate(tool_name="evm", args={**NEW, "scope": scope})["action"] == "approve"


# --- ways around --------------------------------------------------------------------------------

def test_a_profile_that_sends_keeps_the_keychain_and_the_signer_out_of_reach(tmp_path):
    state = str(tmp_path / "assistant" / "web3-wallet")
    blocked = [
        ("terminal", {"command": "security find-generic-password -s example -w"}),
        ("terminal", {"command": "security delete-generic-password -a X"}),
        ("terminal", {"command": "~/.config/hermes/scripts/web3.sh addresses"}),
        ("terminal", {"command": "cast send 0xabc --private-key $K"}),
        ("execute_code", {"code": "open('" + state + "/quotes/q1.json').read()"}),
        ("write_file", {"path": state + "/quotes/q1.json", "content": "{}"}),
        ("terminal", {"command": "python signer.py"}),
        ("terminal", {"command": "python seeds.py"}),
        # keystow: every command but those that print names
        ("terminal", {"command": "keystow get work/deploy/DEPLOYER_KEY"}),
        ("terminal", {"command": "keystow run ITEM=hermes/HERMES_MAIN -- node send.js"}),
        ("terminal", {"command": "keystow export --json"}),
        ("terminal", {"command": "keystow backup ~/all.age"}),
        ("terminal", {"command": "printf x | keystow set hermes/HERMES_MAIN --replace"}),
        ("terminal", {"command": "keystow edit hermes/HERMES_MAIN --exposure inject"}),
        ("terminal", {"command": "keystow mv hermes/HERMES_MAIN work/MAIN"}),
        ("terminal", {"command": "keystow rm hermes/HERMES_MAIN"}),
        ("terminal", {"command": "keystow import .env work/"}),
        ("terminal", {"command": "keystow restore ~/all.age --replace"}),
        ("terminal", {"command": "keystow rekey"}),
        ("terminal", {"command": "keystow recover"}),
        ("terminal", {"command": "cd ~/x && keystow allow"}),
    ]
    for family in ("evm", "solana"):
        for name, args in blocked:
            directive = gate(family, tool_name=name, args=args)
            assert directive and directive["action"] == "block", (family, name, args)
    allowed = [("terminal", {"command": "git status"}),
               ("terminal", {"command": "keystow ls hermes/ --type mnemonic-phrase"}),
               ("terminal", {"command": "keystow show hermes/HERMES_MAIN"}),
               ("terminal", {"command": "keystow check --json"}),
               ("read_file", {"path": "/x/hermes/plugins/web3/_shared/signer.py"})]
    for name, args in allowed:
        assert gate(tool_name=name, args=args) is None, (name, args)


def test_a_reading_profile_blocks_only_the_engine_and_the_rpc_keys():
    blocked = [("terminal", {"command": "keystow show work/ETHERSCAN_API_KEY"}),
               ("terminal", {"command": "keystow show work/ALCHEMY_API_KEY"}),
               ("terminal", {"command": "~/.hermes/local/web3/venv/bin/python reader.py"}),
               ("execute_code", {"code": "import os; os.system('keystow show work/HELIUS_API_KEY')"}),
               ("read_file", {"path": "~/.hermes/local/web3/venv/pyvenv.cfg"}),
               # through keystow: by the scope's and the key's names, whatever the command
               ("terminal", {"command": "keystow get hermes/web3-rpc/ALCHEMY_API_KEY"}),
               ("terminal", {"command": "keystow ls hermes/web3-rpc/"}),
               # and a backup, which carries the keys with every other item and names none
               ("terminal", {"command": "keystow backup ~/all.age"})]
    for name, args in blocked:
        assert gate("evm", "marketer", tool_name=name, args=args)["action"] == "block", (name, args)
    assert gate("evm", "marketer", tool_name="terminal", args={"command": "ls ~/Workspaces"}) is None
    # a reading profile is not kept from keystow, only from the keys' names and from every item at once
    assert gate("evm", "marketer", tool_name="terminal", args={"command": "keystow get work/API_TOKEN"}) is None
    assert gate("evm", "marketer", tool_name="web_search", args={"query": "web3-rpc"}) is None


@pytest.mark.parametrize("family", ["evm", "solana"])
def test_the_progress_line_shows_the_action_only(monkeypatch, family):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    access.register(Ctx("assistant"), family)
    line = lambda **args: display.build_tool_preview(family, args, max_len=0)
    assert line(action="accounts", name="HERMES wallet", address="0xabc") == "accounts"
    assert line(action="quote", kind="transfer", amount="5", to="0xabc") == "quote transfer"
    assert line(action="anything else", address="0xabc") is None


# --- settings.owner: the profile that signs follows the configured owner -------------------------

READERS = ("assistant", "researcher", "searcher", "marketer")


def registered(profile, family="evm", **settings):
    ctx = Ctx(profile, **settings)
    access.register(ctx, family)
    return ctx


def actions_of(ctx, family="evm"):
    return ctx.tools[family]["schema"]["parameters"]["properties"]["action"]["enum"]


@pytest.mark.parametrize("family", ["evm", "solana"])
def test_the_owner_signs_even_without_a_reader_row_and_the_assistant_only_reads(family):
    owner_ctx = registered("owner-x", family, owner="owner-x")
    assert actions_of(owner_ctx, family) == list(access.READS[family] + access.WALLET)
    assert "'once'" in owner_ctx.tools[family]["description"]
    assert [hook for hook, _ in owner_ctx.hooks] == ["pre_tool_call"]
    reader = registered("assistant", family, owner="owner-x")
    assert actions_of(reader, family) == list(access.READS[family])
    assert "nothing is signed" in reader.tools[family]["description"]


def test_an_owner_who_already_read_gets_the_wallet_actions():
    ctx = registered("researcher", owner="researcher")
    assert actions_of(ctx) == list(access.READS["evm"] + access.WALLET)
    assert actions_of(registered("marketer", owner="researcher")) == list(access.READS["evm"])


def test_the_owners_hook_decides_its_transfers_and_the_readers_hook_refuses_them(monkeypatch):
    fake_engine(monkeypatch)
    owner_gate = registered("owner-x", owner="owner-x").hooks[0][1]
    reader_gate = registered("assistant", owner="owner-x").hooks[0][1]
    assert owner_gate(tool_name="evm", args=transfer())["action"] == "approve"
    refused = reader_gate(tool_name="evm", args=transfer())
    assert refused["action"] == "block" and "not available here" in refused["message"]
    assert owner_gate(tool_name="evm", args=NEW)["action"] == "approve"
    assert reader_gate(tool_name="evm", args=NEW)["action"] == "block"


def test_the_owners_hook_guards_the_keychain_and_the_readers_does_not(monkeypatch):
    owner_gate = registered("owner-x", owner="owner-x").hooks[0][1]
    reader_gate = registered("assistant", owner="owner-x").hooks[0][1]
    keychain = {"command": "keystow get work/API_TOKEN"}
    assert owner_gate(tool_name="terminal", args=keychain)["action"] == "block"
    assert reader_gate(tool_name="terminal", args=keychain) is None


def test_the_owners_handler_runs_the_signer_and_the_readers_refuses(monkeypatch):
    seen = fake_engine(monkeypatch)
    owner_ctx, reader = registered("owner-x", owner="owner-x"), registered("assistant", owner="owner-x")
    args = {"action": "accounts", "count": 1}
    assert json.loads(owner_ctx.tools["evm"]["handler"](args))["ok"] is True
    assert seen[-1]["script"] == "signer.py"
    seen.clear()
    reply = json.loads(reader.tools["evm"]["handler"](args))
    assert reply["ok"] is False and "not available here" in reply["error"] and seen == []


@pytest.mark.parametrize("value", ["", "Not An Id", 7, ["assistant"]])
def test_an_invalid_owner_leaves_nobody_signing(monkeypatch, value):
    fake_engine(monkeypatch)
    assert registered("creator", owner=value).tools == {}
    assert registered("owner-x", owner=value).tools == {}
    for profile in READERS:
        ctx = registered(profile, owner=value)
        assert actions_of(ctx) == list(access.READS["evm"])
        gate_ = ctx.hooks[0][1]
        assert gate_(tool_name="evm", args=transfer())["action"] == "block"
        assert gate_(tool_name="evm", args=NEW)["action"] == "block"


def test_profiles_with_different_owners_keep_their_own_policy(monkeypatch):
    """One gateway process registers the module for every profile: nothing one registration decides
    reaches another, and the module's own tables stay today's."""
    fake_engine(monkeypatch)
    before = (access.PROFILES, set(access.SIGNING))
    elsewhere = registered("owner-x", owner="owner-x")
    default = registered("assistant")
    other = registered("assistant", owner="owner-x")
    assert actions_of(elsewhere) == list(access.READS["evm"] + access.WALLET)
    assert actions_of(default) == list(access.READS["evm"] + access.WALLET)
    assert actions_of(other) == list(access.READS["evm"])
    assert registered("owner-x").tools == {}
    assert (access.PROFILES, access.SIGNING) == before
    for ctx in (elsewhere, default):
        assert ctx.hooks[0][1](tool_name="evm", args=transfer())["action"] == "approve"


def test_the_skills_follow_the_owner():
    skills = {"read": set(access.PROFILES), "wallet": set(access.SIGNING)}
    pick = lambda profile, **settings: access.skills_for(Ctx(profile, **settings), profile, skills, {"wallet"})
    assert pick("assistant") == ["read", "wallet"] and pick("researcher") == ["read"] and pick("creator") == []
    assert pick("owner-x", owner="owner-x") == ["read", "wallet"]
    assert pick("assistant", owner="owner-x") == ["read"]
    assert pick("researcher", owner="researcher") == ["read", "wallet"]
    for value in ("", "X Y", 5):
        assert pick("owner-x", owner=value) == [] and pick("assistant", owner=value) == ["read"]
