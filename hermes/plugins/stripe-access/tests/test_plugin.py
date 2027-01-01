import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stripe_access_plugin_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
sta = plugin.sta


CUSTOMER = {"id": "cus_1", "object": "customer", "name": "Ada", "email": "ada@example.com"}
OWNER = "assistant"   # the profile the contexts name as ``settings.owner``


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(sta, "STORE", tmp_path)  # never the real ~/.stripe-access
    calls = []

    def fake_bridge(op, **fields):
        calls.append({"op": op, **fields})
        if op == "keys":
            return {"ok": True, "data": [], "requests": 0}
        if op == "key":
            return {"ok": True, "account": "work", "mode": fields.get("mode"), "fingerprint": "f" * 12,
                    "key_kind": "restricted", "requests": 0}
        data = {"object": "list", "data": [], "has_more": False}
        if fields.get("path", "").startswith("/v1/customers") and fields.get("method") in ("GET", "POST") \
                and fields.get("path") != "/v1/customers":
            data = dict(CUSTOMER)
        if fields.get("method") == "POST" and fields.get("path") == "/v1/customers":
            data = {**CUSTOMER, "id": "cus_new"}
        return {"ok": True, "account": "work", "mode": fields.get("mode"), "requests": 1, "fingerprint": "f" * 12,
                "data": data}
    monkeypatch.setattr(sta, "bridge", fake_bridge)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(plugin, "_home", lambda: None)
    monkeypatch.setattr(plugin, "_call_id", lambda: "call-1")
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)   # a person is there to answer cards
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: None)        # the agent's own call
    sta._approved.clear()
    return calls


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.tools = {}
        self.hooks = []
        self.skills = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_skill(self, name, path, description="", frontmatter=None):
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def registered(profile, owner=OWNER):
    ctx = Ctx(profile, owner=owner)
    plugin.register(ctx)
    return ctx


def handler_and_gate(profile, owner=OWNER):
    ctx = registered(profile, owner=owner)
    return ctx.tools["stripe"]["handler"], ctx.hooks[0][1]


def test_the_progress_line_shows_the_action_and_mode_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    registered(OWNER)
    line = lambda **args: display.build_tool_preview("stripe", args, max_len=0)
    assert line(action="customers", mode="live", query="email:'someone@example.com'") == "customers live"
    assert line(action="status") == "status"
    assert line(action="anything", mode="prod", query="secret") is None


def test_the_owner_gets_the_tool_others_nothing():
    for profile in ("searcher", "researcher", "marketer", "writer", "creator", "default", "engineer"):
        ctx = registered(profile)
        assert ctx.tools == {} and ctx.hooks == [] and ctx.skills == {}
    ctx = registered(OWNER)
    tool = ctx.tools["stripe"]
    assert tool["toolset"] == "stripe_access" and tool["schema"]["name"] == "stripe"
    params = tool["schema"]["parameters"]
    assert params["additionalProperties"] is False and params["required"] == ["action"]
    assert params["properties"]["action"]["enum"] == list(sta.ACTIONS)
    assert params["properties"]["mode"]["enum"] == ["live", "test"]
    assert 'skill_view(name="stripe-access:read")' in tool["description"]
    assert [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert set(ctx.skills) == {"read", "manage"}
    properties = params["properties"]
    assert {"items", "metadata", "percent_off", "proration", "preview", "reason"} <= set(properties)
    assert "refund_create" in tool["description"] and 'name="stripe-access:manage"' in tool["description"]
    assert "refund_create" in properties["payment"]["description"]


def test_a_read_reaches_the_engine(isolated):
    handler, gate = handler_and_gate(OWNER)
    args = {"action": "invoices", "mode": "live", "status": "open"}
    assert gate(tool_name="stripe", args=args) is None
    result = json.loads(handler(args))
    assert result["ok"] is True and result["action"] == "invoices"
    assert isolated[-1]["path"] == "/v1/invoices" and ["status", "open"] in isolated[-1]["params"]


def test_an_action_that_does_not_exist_is_refused_by_gate_handler_and_engine(isolated):
    handler, gate = handler_and_gate(OWNER)
    args = {"action": "payout_create", "mode": "live"}
    assert gate(tool_name="stripe", args=args)["message"].startswith("stripe: action must be one of status, ")
    assert json.loads(handler(args))["error"].startswith("action must be one of status, ")
    with pytest.raises(sta.StripeError, match="action must be one of"):
        sta.execute(args)
    assert isolated == []


def test_an_inbound_peer_gets_nothing(monkeypatch, isolated):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles") / OWNER)
    handler, gate = handler_and_gate(OWNER)
    refusal = "stripe is not available to inbound A2A requests"
    for args in ({"action": "balance", "mode": "live"}, {"action": "status"},
                 {"action": "customer_update", "mode": "live", "id": "cus_1", "email": "a@b.example"}):
        assert gate(tool_name="stripe", args=args, tool_call_id="p1") == {"action": "block", "message": refusal}
        assert json.loads(handler(args)) == {"ok": False, "error": refusal}
    assert isolated == []


def test_a_result_too_long_asks_to_narrow(monkeypatch):
    monkeypatch.setattr(plugin, "LIMIT", 10)
    handler, _ = handler_and_gate(OWNER)
    result = json.loads(handler({"action": "customers", "mode": "live"}))
    assert result["ok"] is False and "narrow it" in result["error"]


def test_engine_errors_come_back_as_json():
    handler, _ = handler_and_gate(OWNER)
    result = json.loads(handler({"action": "customers"}))
    assert result == {"ok": False, "error": "mode is required: live (real money) or test (a test or sandbox key)"}
    assert json.loads(handler(None))["ok"] is False


UPDATE = {"action": "customer_update", "mode": "live", "id": "cus_1", "email": "ada@new.example"}


def sends(calls):
    return [c for c in calls if c["op"] == "call" and c["method"] != "GET"]


def test_a_change_runs_only_after_its_card(isolated):
    handler, gate = handler_and_gate(OWNER)
    assert json.loads(handler(dict(UPDATE)))["error"].startswith("not done: this write did not pass its approval card")
    assert sends(isolated) == []
    directive = gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")
    assert directive["action"] == "approve" and directive["rule_key"].startswith("stripe-access:customer_update:")
    assert directive["message"].startswith("Stripe · Update a customer\n⚠️ Replaces the customer's details\n"
                                           "Account: work\nMode: LIVE, real money\n\n--- Change ---\n")
    assert "Email: ada@example.com → ada@new.example" in directive["message"]
    result = json.loads(handler(dict(UPDATE)))
    assert result["ok"] is True and result["result"]["id"] == "cus_1"
    [sent] = sends(isolated)
    assert sent["path"] == "/v1/customers/cus_1" and sent["params"] == [["email", "ada@new.example"]]
    assert sent["expect"] == "f" * 12 and sent["idempotency_key"].startswith("hermes-")
    # the approval is spent: the same call again is not covered
    assert "did not pass its approval card" in json.loads(handler(dict(UPDATE)))["error"]


def test_an_approval_covers_only_its_own_call(isolated):
    handler, gate = handler_and_gate(OWNER)
    gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="another-call")
    assert "did not pass" in json.loads(handler(dict(UPDATE)))["error"]
    gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")
    assert "did not pass" in json.loads(handler({**UPDATE, "email": "eve@example.com"}))["error"]
    assert sends(isolated) == []


def test_money_moving_cards_are_never_covered_by_always(isolated, monkeypatch):
    _, gate = handler_and_gate(OWNER)
    keys = {gate(tool_name="stripe", args=dict(UPDATE), tool_call_id=str(n))["rule_key"] for n in range(2)}
    assert len(keys) == 1   # an identical customer edit may repeat under "always"
    plan = {"action": "refund_create"}
    assert sta.rule_key(plan, "d" * 64) != sta.rule_key(plan, "d" * 64)
    assert sta.ONCE == {"refund_create", "invoice_finalize", "invoice_send", "invoice_void",
                        "subscription_update", "subscription_cancel", "coupon_delete"}


def test_stripe_approval_tier(isolated):
    _, gate = handler_and_gate(OWNER)

    # (a) Eligible SAFE calls in test mode share standing key per account
    plan1 = {"action": "customer_create", "mode": "test", "account": "work", "name": "Alice"}
    plan2 = {"action": "customer_create", "mode": "test", "account": "work", "name": "Bob"}
    key1 = sta.rule_key(plan1, "a" * 64)
    key2 = sta.rule_key(plan2, "b" * 64)
    assert key1 == "stripe-access:test-write:work"
    assert key2 == key1

    # via gate: test mode write gets the standing key
    test_update = {**UPDATE, "mode": "test"}
    directive = gate(tool_name="stripe", args=test_update, tool_call_id="call-1")
    assert directive["action"] == "approve" and directive["rule_key"] == "stripe-access:test-write:work"

    # (b) Different account target gives a different key
    other_target = sta.rule_key({"action": "customer_create", "mode": "test", "account": "personal"}, "a" * 64)
    assert other_target == "stripe-access:test-write:personal"
    assert other_target != key1

    # (c) Ineligible: live mode keeps exact key and differs when payload differs
    live1 = sta.rule_key({"action": "customer_create", "mode": "live", "account": "work"}, "1" * 64)
    live2 = sta.rule_key({"action": "customer_create", "mode": "live", "account": "work"}, "2" * 64)
    assert live1 == f"stripe-access:customer_create:{'1' * 16}"
    assert live2 == f"stripe-access:customer_create:{'2' * 16}"
    assert live1 != live2

    # Ineligible: without account, test mode falls back to exact key
    no_acct = sta.rule_key({"action": "customer_create", "mode": "test"}, "3" * 64)
    assert no_acct == f"stripe-access:customer_create:{'3' * 16}"

    # Ineligible: ONCE actions in test mode keep fresh random key
    refund1 = sta.rule_key({"action": "refund_create", "mode": "test", "account": "work"}, "4" * 64)
    refund2 = sta.rule_key({"action": "refund_create", "mode": "test", "account": "work"}, "4" * 64)
    assert refund1.startswith("stripe-access:refund_create:")
    assert refund2.startswith("stripe-access:refund_create:")
    assert refund1 != refund2
    assert "test-write" not in refund1


@pytest.mark.parametrize("reason", ["yolo mode is on", "this is a cron job", "nobody is present to answer"])
def test_no_person_no_change_in_the_gate_and_the_handler(isolated, monkeypatch, reason):
    handler, gate = handler_and_gate(OWNER)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: reason)
    directive = gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")
    assert directive["action"] == "block" and reason in directive["message"] and "Nothing was sent" in directive["message"]
    assert reason in json.loads(handler(dict(UPDATE)))["error"]
    assert sends(isolated) == [] and sta._approved == {}
    # reads and previews still work there
    assert json.loads(handler({"action": "customers", "mode": "live"}))["ok"] is True
    preview = json.loads(handler({**UPDATE, "preview": True}))
    assert preview["preview"] is True and "ada@new.example" in preview["card"]
    assert gate(tool_name="stripe", args={**UPDATE, "preview": True}) is None
    assert sends(isolated) == []


def test_a_delegated_child_cannot_change_anything(isolated, monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: f"{tool}: a delegated child")
    handler, gate = handler_and_gate(OWNER)
    assert gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1") == {
        "action": "block", "message": "stripe: a delegated child"}
    assert json.loads(handler(dict(UPDATE))) == {"ok": False, "error": "stripe: a delegated child"}
    assert sends(isolated) == [] and sta._approved == {}
    # reads and previews still work there
    assert json.loads(handler({"action": "customers", "mode": "live"}))["ok"] is True
    preview = json.loads(handler({**UPDATE, "preview": True}))
    assert preview["preview"] is True and "ada@new.example" in preview["card"]
    assert gate(tool_name="stripe", args={**UPDATE, "preview": True}) is None
    assert sends(isolated) == []
    assert "a delegated child change nothing" in registered(OWNER).tools["stripe"]["description"]


def test_the_genuine_check_refuses_a_change_in_this_headless_test_run(isolated, monkeypatch):
    spec_ = importlib.util.spec_from_file_location("stripe_genuine_human_gate", ROOT.parent / "_shared" / "human_gate.py")
    real = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(real)
    monkeypatch.setattr(plugin, "human_gate", real)
    handler, gate = handler_and_gate(OWNER)
    assert gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")["action"] == "block"
    assert json.loads(handler(dict(UPDATE)))["ok"] is False and sends(isolated) == []


def test_a_malformed_preview_counts_as_a_change(isolated):
    handler, gate = handler_and_gate(OWNER)
    directive = gate(tool_name="stripe", args={**UPDATE, "preview": "yes"}, tool_call_id="call-1")
    assert directive["action"] == "block" and "preview must be true or false" in directive["message"]


def test_a_change_that_would_fail_is_blocked_before_any_card(isolated):
    _, gate = handler_and_gate(OWNER)
    directive = gate(tool_name="stripe", args={"action": "customer_update", "mode": "live", "id": "cus_1"},
                     tool_call_id="call-1")
    assert directive["action"] == "block" and "needs a change" in directive["message"]
    directive = gate(tool_name="stripe", args={**UPDATE, "amount": 5}, tool_call_id="call-1")
    assert directive["action"] == "block" and "does not take amount" in directive["message"]
    assert sta._approved == {}


def test_the_hook_blocks_ways_around_the_tool():
    _, gate = handler_and_gate(OWNER)
    directive = gate(tool_name="terminal", args={"command": "stripe invoices list"})
    assert directive == {"action": "block", "message": sta.BYPASS_MESSAGE}
    assert gate(tool_name="read_file", args={"path": "/Users/x/.stripe-access/state.json"})["action"] == "block"
    assert gate(tool_name="terminal", args={"command": "ls"}) is None


# --- settings.owner: the owner is who the settings name -------------------------------------------

def test_the_named_owner_changes_through_its_own_card_and_nobody_else_keeps_the_tool(isolated):
    handler, gate = handler_and_gate("engineer", owner="engineer")
    ctx = registered("engineer", owner="engineer")
    assert ctx.tools["stripe"]["schema"]["parameters"]["properties"]["action"]["enum"] == list(sta.ACTIONS)
    assert set(ctx.skills) == {"read", "manage"} and 'name="stripe-access:manage"' in ctx.tools["stripe"]["description"]
    directive = gate(tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")
    assert directive["action"] == "approve" and json.loads(handler(dict(UPDATE)))["ok"] is True
    gone = registered(OWNER, owner="engineer")
    assert gone.tools == {} and gone.hooks == [] and gone.skills == {}


@pytest.mark.parametrize("value", [None, "", "Not An Id", 7, ["assistant"]])
def test_without_a_usable_owner_nobody_has_the_tool(value):
    for profile in (OWNER, "engineer", "researcher", "marketer"):
        ctx = registered(profile, owner=value)
        assert ctx.tools == {} and ctx.hooks == [] and ctx.skills == {}


def test_profiles_with_different_owners_keep_their_own_policy(isolated):
    """One gateway process registers the module for every profile: nothing one registration decides
    reaches another."""
    engineer = registered("engineer", owner="engineer")
    assistant = registered(OWNER)
    other = registered(OWNER, owner="engineer")
    assert set(engineer.skills) == {"read", "manage"} and set(assistant.skills) == {"read", "manage"}
    assert other.tools == {}
    for ctx in (engineer, assistant):
        assert ctx.hooks[0][1](tool_name="stripe", args=dict(UPDATE), tool_call_id="call-1")["action"] == "approve"
    assert registered("engineer").tools == {}
