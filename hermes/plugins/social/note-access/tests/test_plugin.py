import importlib.util
import json
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("note_access_plugin_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
na = plugin.na
CHILD_REFUSAL = plugin.human_gate.child_refusal   # the real one: ``isolated`` stands in for it
NEW_DRAFT_KEY = "note-access:new-draft:writer"

DRAFT = {"id": 5, "key": "n0000000000a1", "status": "draft", "is_my_note": True, "is_published": False,
         "separator": None, "user": {"urlname": "writer"}, "name": "T",
         "note_draft": {"name": "T", "body": '<p name="u" id="u">old</p>', "updated_at": "t1"}}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(na, "STORE", tmp_path)  # never the real ~/.note-access
    monkeypatch.setattr(na, "MIN_GAP", 0)
    calls = []

    def fake_bridge(op, **fields):
        calls.append(op)
        if op == "check":
            return {"ok": True, "fingerprint": "f", "requests": 0}
        if op == "draft":
            return {"ok": True, "data": json.loads(json.dumps(DRAFT)), "fingerprint": "f", "requests": 1}
        if op == "save":
            return {"ok": True, "data": {"updated_at": "t2"}, "fingerprint": "f", "requests": 1}
        if op == "me":
            return {"ok": True, "data": {"id": 1, "urlname": "writer"}, "fingerprint": "f", "requests": 1}
        if op == "create":
            return {"ok": True, "data": {"id": DRAFT["id"], "key": DRAFT["key"]}, "fingerprint": "f", "requests": 1}
        return {"ok": False, "kind": "error", "error": f"unexpected {op}", "requests": 0}
    monkeypatch.setattr(na, "bridge", fake_bridge)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(plugin, "_unattended", lambda: False)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)   # a person is there to answer cards
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: None)      # the agent's own call
    monkeypatch.setattr(plugin, "_home", lambda: None)
    na._approved.clear()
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


def registered(profile, **settings):
    ctx = Ctx(profile, **settings)
    plugin.register(ctx)
    return ctx


def test_the_progress_line_shows_the_action_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    registered("writer")
    registered("marketer")
    line = lambda **args: display.build_tool_preview("note", args, max_len=0)
    assert line(action="check", text="the private message") == "check"
    assert line(action="stats", query="someone's name") == "stats"
    assert line(action="anything else", query="someone's name") is None


def test_assistant_writes_marketer_reads_writer_checks_others_get_nothing():
    for profile in ("creator", "engineer", "default"):
        ctx = registered(profile)
        assert ctx.tools == {} and ctx.hooks == []
    ctx = registered("assistant")
    tool = ctx.tools["note"]
    assert tool["toolset"] == "note_access" and tool["schema"]["name"] == "note"
    params = tool["schema"]["parameters"]
    assert params["additionalProperties"] is False and params["required"] == ["action"]
    assert params["properties"]["action"]["enum"] == list(na.ACTIONS)
    assert {"title", "body", "eyecatch", "path", "base", "preview"} <= set(params["properties"])
    assert "create_draft" in tool["description"] and "hand over the finished draft" in tool["description"]
    assert "check (body" in tool["description"]
    assert [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    # Marketer advises: reads and the offline check, no save and no preview.
    ctx = registered("marketer")
    tool = ctx.tools["note"]
    params = tool["schema"]["parameters"]
    assert params["properties"]["action"]["enum"] == list(na.READS + na.OFFLINE)
    assert {"body", "path"} <= set(params["properties"])
    assert not {"base", "preview"} & set(params["properties"])
    assert "create_draft" not in tool["description"] and "check (body" in tool["description"]
    assert [name for name, _ in ctx.hooks] == ["pre_tool_call"]


def test_the_card_is_the_one_approval_of_a_draft():
    """Neither text a saving profile reads has it agree the draft with the user before the card."""
    skill = (Path(plugin.__file__).parent / "skills" / "draft" / "SKILL.md").read_text(encoding="utf-8")
    description = registered("assistant").tools["note"]["description"]
    assert "that card is the one approval, so ask for none before it" in description
    assert "agree nothing before the card" in skill


def test_only_a_profile_that_saves_is_sent_to_the_skill_of_a_save():
    load = 'Before a save, load skill_view(name="note-access:draft").'
    assert load in registered("assistant").tools["note"]["description"]
    assert load in registered("writer", owner="writer").tools["note"]["description"]
    assert load not in registered("marketer").tools["note"]["description"]


def test_writer_gets_the_format_check_only():
    tool = registered("writer").tools["note"]
    assert tool["toolset"] == "note_access"
    params = tool["schema"]["parameters"]["properties"]
    assert params["action"]["enum"] == ["check"]
    assert set(params) == {"action", "title", "body", "eyecatch", "path"}
    assert "never contacts note" in tool["description"] and "create_draft" not in tool["description"]
    assert "[[image|embed|table" in tool["description"]


PRIVATE_ACTIONS = ("drafts", "draft", "stats", "create_draft", "update_draft", "check")


PUBLIC_READERS = ("searcher", "researcher")


@pytest.mark.parametrize("profile", PUBLIC_READERS)
def test_a_public_reader_gets_the_public_reads_only(profile):
    ctx = registered(profile)
    tool = ctx.tools["note"]
    params = tool["schema"]["parameters"]["properties"]
    assert tool["toolset"] == "note_access" and [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert params["action"]["enum"] == list(plugin.PUBLIC_READS)
    assert set(params) == {"action", *plugin.PUBLIC_READ_PROPERTIES}
    assert not set(PRIVATE_ACTIONS) & set(params["action"]["enum"])
    for word in ("create_draft", "update_draft", "check (body", "drafts (", "stats ("):
        assert word not in tool["description"]
    assert "not available to this profile" in tool["description"]


@pytest.mark.parametrize("profile", PUBLIC_READERS)
def test_a_public_reader_reaches_the_engine_with_reads_and_not_private_actions(isolated, profile):
    handler, gate = handler_and_gate(profile)
    assert json.loads(handler({"action": "status"}))["ok"] is True
    for action in plugin.PUBLIC_READS:
        assert gate(tool_name="note", args={"action": action, "query": "q", "note": "n0000000000a1",
                                            "creator": "@a", "tag": "t"}) is None
    calls_before = list(isolated)
    for action in PRIVATE_ACTIONS:
        args = {"action": action, "draft": "n0000000000a1", "base": "t1", "title": "T", "body": "x"}
        assert gate(tool_name="note", args=args, tool_call_id="s")["action"] == "block"
        assert json.loads(handler(args))["ok"] is False
        with pytest.raises(na.NoteError):
            na.execute(args, can_write=False, allowed=plugin.PUBLIC_READS)
    assert isolated == calls_before


@pytest.mark.parametrize("profile", PUBLIC_READERS)
def test_a_public_reader_is_never_told_which_account_is_the_users(isolated, monkeypatch, profile):
    monkeypatch.setattr(na, "cached_me", lambda fingerprint: {"urlname": "someone"})
    monkeypatch.setattr(na, "public", lambda path, what: {"contents": []})
    handler, gate = handler_and_gate(profile)
    for args in ({"action": "articles"}, {"action": "articles", "creator": None, "page": 2}):
        assert "needs creator" in gate(tool_name="note", args=args)["message"]
        assert "needs creator" in json.loads(handler(args))["error"]
    assert isolated == []
    assert json.loads(handler({"action": "articles", "creator": "@a"}))["creator"] == "@a"
    assert "account" not in json.loads(handler({"action": "status"}))
    marketer = registered("marketer").tools["note"]["handler"]
    assert json.loads(marketer({"action": "articles"}))["creator"] == "@someone"
    assert json.loads(marketer({"action": "status"}))["account"] == "@someone"


@pytest.mark.parametrize("profile", PUBLIC_READERS)
def test_inbound_a2a_never_reaches_a_public_reader(monkeypatch, profile):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles") / profile)
    handler, gate = handler_and_gate(profile)
    for args in ({"action": "search", "query": "q"}, {"action": "status"}):
        directive = gate(tool_name="note", args=args)
        assert directive["action"] == "block" and "A2A" in directive["message"]
        assert "A2A" in json.loads(handler(args))["error"]


def test_a_read_only_profile_gets_no_write_schema(monkeypatch):
    monkeypatch.setitem(plugin.PROFILES, "marketer", na.READS)
    tool = registered("marketer").tools["note"]
    assert tool["schema"]["parameters"]["properties"]["action"]["enum"] == list(na.READS)
    assert not {"title", "body", "eyecatch", "base", "preview"} & set(tool["schema"]["parameters"]["properties"])
    assert "create_draft" not in tool["description"]


def handler_and_gate(profile):
    ctx = registered(profile)
    return ctx.tools["note"]["handler"], ctx.hooks[0][1]


def test_a_read_only_profile_cannot_write_through_the_handler_or_the_gate(isolated, monkeypatch):
    monkeypatch.setitem(plugin.PROFILES, "marketer", na.READS)
    handler, gate = handler_and_gate("marketer")
    args = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "x"}
    assert gate(tool_name="note", args=args)["action"] == "block"
    result = json.loads(handler(args))
    assert result["ok"] is False and "read note but not write" in result["error"]
    assert "save" not in isolated


def test_the_gate_asks_for_writes_only():
    _, gate = handler_and_gate("assistant")
    assert gate(tool_name="note", args={"action": "drafts"}) is None
    directive = gate(tool_name="note", args={"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"},
                     tool_call_id="c1")
    assert directive["action"] == "approve"
    assert directive["message"].startswith("note · Replace draft n0000000000a1\n⚠️ Replaces the whole draft; "
                                           "nothing is published\nAccount: @writer\nNow: T — old\nTitle: T\n")
    assert directive["rule_key"].startswith("note-access:update_draft:")


@pytest.mark.parametrize("args", [
    {"action": "update_draft", "draft": "nope", "body": "x"},
    {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "# h1"},
    {"action": "create_draft", "title": "", "body": "x"},
])
def test_the_gate_blocks_invalid_writes_without_asking(args):
    _, gate = handler_and_gate("assistant")
    assert gate(tool_name="note", args=args, tool_call_id="c1")["action"] == "block"


def test_an_approved_update_is_saved_once(isolated, monkeypatch):
    handler, gate = handler_and_gate("assistant")
    args = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"}
    assert gate(tool_name="note", args=args, tool_call_id="c1")["action"] == "approve"
    monkeypatch.setattr(plugin, "_call_id", lambda: "c1")
    result = json.loads(handler(dict(args)))
    assert result["ok"] is True and result["key"] == "n0000000000a1"
    assert isolated.count("save") == 1
    assert "approval card" in json.loads(handler(dict(args)))["error"]


def test_a_write_without_the_gate_is_refused(isolated):
    handler, _ = handler_and_gate("assistant")
    result = json.loads(handler({"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"}))
    assert result["ok"] is False and "approval card" in result["error"] and "save" not in isolated


def test_unattended_runs_cannot_write_and_leave_the_save_to_the_person(isolated, monkeypatch):
    monkeypatch.setattr(plugin, "_unattended", lambda: True)
    handler, gate = handler_and_gate("assistant")
    args = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"}
    directive = gate(tool_name="note", args=args)
    assert directive["action"] == "block" and "answer its card" in directive["message"]
    error = json.loads(handler(args))["error"]
    assert "nothing was saved" in error and "the user asks for the save in this agent's own chat" in error
    assert "save" not in isolated
    assert gate(tool_name="note", args={"action": "drafts"}) is None   # reads still work unattended


WRITE_CALLS = {
    "create_draft": {"action": "create_draft", "title": "T", "body": "## a\n\nb"},
    "update_draft": {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"},
}


def test_the_table_of_write_calls_covers_every_write():
    assert set(WRITE_CALLS) == set(na.WRITES)


@pytest.mark.parametrize("reason", ["yolo mode is on", "approvals are off (approvals.mode: off)",
                                    "nobody is present to answer"])
@pytest.mark.parametrize("action", sorted(WRITE_CALLS))
def test_a_write_is_refused_before_any_card_where_nobody_can_answer(isolated, monkeypatch, action, reason):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: reason)
    handler, gate = handler_and_gate("assistant")
    args = WRITE_CALLS[action]
    directive = gate(tool_name="note", args=args, tool_call_id="c1")
    assert directive["action"] == "block" and reason in directive["message"]
    assert "Nothing was sent or changed" in directive["message"]
    monkeypatch.setattr(plugin, "_call_id", lambda: "c1")
    result = json.loads(handler(dict(args)))
    assert result["ok"] is False and reason in result["error"] and "Nothing was sent or changed" in result["error"]
    assert "save" not in isolated


def test_reads_and_previews_are_not_affected_by_the_missing_person(isolated, monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: "yolo mode is on")
    handler, gate = handler_and_gate("assistant")
    for args in ({"action": "drafts"}, {"action": "check", "body": "## a\n\nb"},
                 {**WRITE_CALLS["create_draft"], "preview": True},
                 {**WRITE_CALLS["update_draft"], "preview": True}):
        assert gate(tool_name="note", args=args) is None
    assert json.loads(handler({"action": "check", "body": "## a\n\nb"}))["ready"] is True
    assert json.loads(handler({**WRITE_CALLS["update_draft"], "preview": True}))["ok"] is True


@pytest.mark.parametrize("action", sorted(WRITE_CALLS))
def test_a_delegated_child_cannot_save(isolated, monkeypatch, action):
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: f"{tool}: a delegated child")
    handler, gate = handler_and_gate("assistant")
    args = WRITE_CALLS[action]
    assert gate(tool_name="note", args=args, tool_call_id="c1") == {
        "action": "block", "message": "note: a delegated child"}
    monkeypatch.setattr(plugin, "_call_id", lambda: "c1")
    assert json.loads(handler(dict(args))) == {"ok": False, "error": "note: a delegated child"}
    assert gate(tool_name="note", args={"action": "drafts"}) is None
    assert "save" not in isolated
    assert "a delegated child cannot save" in registered("assistant").tools["note"]["description"]


def test_with_a_person_present_a_write_still_asks_for_its_card():
    _, gate = handler_and_gate("assistant")
    directive = gate(tool_name="note", args=WRITE_CALLS["update_draft"], tool_call_id="c1")
    assert directive["action"] == "approve" and directive["rule_key"].startswith("note-access:update_draft:")


def test_the_genuine_check_refuses_a_write_in_this_headless_test_run(isolated, monkeypatch):
    spec = importlib.util.spec_from_file_location("note_access_human_gate_genuine",
                                                  ROOT.parents[1] / "_shared" / "human_gate.py")
    genuine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(genuine)
    monkeypatch.setattr(plugin.human_gate, "no_human", genuine.no_human)
    assert genuine.no_human() is not None
    handler, gate = handler_and_gate("assistant")
    args = WRITE_CALLS["update_draft"]
    assert gate(tool_name="note", args=args, tool_call_id="c1")["action"] == "block"
    assert json.loads(handler(dict(args)))["ok"] is False
    assert "save" not in isolated


def card_run(monkeypatch, doors=None, card="t_1", child=False, kept=()):
    """A turn as the runtime would tell it: the doors it carries (a card's run where none are given, the person's turn
    where they are empty), the card it owns, whether a delegated child calls, and the rule keys the person kept an
    answer for."""
    doors = (plugin.human_gate.KANBAN,) if doors is None else doors
    agent = types.ModuleType("agent")
    agent.__path__ = []
    context = types.ModuleType("agent.delegation_context")
    context.owned_kanban_task = lambda: card
    context.is_delegated_child_context = lambda: child
    tools = types.ModuleType("tools")
    tools.__path__ = []
    approval = types.ModuleType("tools.approval")
    approval.permanently_covers = lambda keys: set(keys) <= {f"plugin_rule:{key}" for key in kept}
    for module in (agent, context, tools, approval):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: [(door, f"the {door} door") for door in doors])
    monkeypatch.setattr(plugin.human_gate, "child_refusal", CHILD_REFUSAL)
    monkeypatch.setattr(plugin.human_gate, "no_human", plugin.human_gate.automatic_turn)
    monkeypatch.setattr(plugin, "_unattended", lambda: plugin.human_gate.KANBAN in doors)   # a card is a single query


def saved_in(monkeypatch, args):
    """The gate's answer to ``args`` and the handler's to the same call, whatever the gate said."""
    handler, gate = handler_and_gate("assistant")
    directive = gate(tool_name="note", args=args, tool_call_id="c1")
    monkeypatch.setattr(plugin, "_call_id", lambda: "c1")
    return directive, json.loads(handler(dict(args)))


def test_a_card_saves_a_new_draft_on_the_kept_answer(isolated, monkeypatch):
    card_run(monkeypatch, kept=[NEW_DRAFT_KEY])
    directive, result = saved_in(monkeypatch, WRITE_CALLS["create_draft"])
    assert directive["action"] == "approve" and directive["rule_key"] == NEW_DRAFT_KEY
    assert result["ok"] is True and result["action"] == "create_draft"
    assert isolated.count("create") == 1 and isolated.count("save") == 1


@pytest.mark.parametrize("kept", [(), ("note-access:new-draft:someone",)], ids=repr)
def test_a_card_without_the_kept_answer_is_told_how_to_allow_it(isolated, monkeypatch, kept):
    card_run(monkeypatch, kept=kept)
    directive, result = saved_in(monkeypatch, WRITE_CALLS["create_draft"])
    assert directive["action"] == "block" and 'answering "always"' in directive["message"]
    assert result["ok"] is False and "approval card" in result["error"]
    assert na._approved == {} and not {"create", "save"} & set(isolated)


def test_a_card_never_changes_a_draft(isolated, monkeypatch):
    _, gate = handler_and_gate("assistant")
    key = gate(tool_name="note", args=WRITE_CALLS["update_draft"], tool_call_id="p")["rule_key"]
    for kept in ((), (key, NEW_DRAFT_KEY)):
        card_run(monkeypatch, kept=kept)
        directive, result = saved_in(monkeypatch, WRITE_CALLS["update_draft"])
        assert directive == {"action": "block", "message": f"note: {plugin.UNATTENDED}"}
        assert result == {"ok": False, "error": plugin.UNATTENDED}
    assert "save" not in isolated


NOT_A_CARDS_RUN = {
    "a message_agent turn": {"doors": ("bot_author",), "card": ""},
    "a group chat": {"doors": ("bot_room",), "card": ""},
    "a cron run": {"doors": ("cron",), "card": ""},
    "a webhook": {"doors": ("webhook",), "card": ""},
    "the report of a card": {"doors": ("kanban_wake",), "card": ""},
    "a card another agent's request also started": {"doors": ("kanban", "bot_author")},
    "a delegated child of a card": {"child": True},
    "a delegated child of the person's turn": {"doors": (), "card": "", "child": True},
}


@pytest.mark.parametrize("where", sorted(NOT_A_CARDS_RUN))
def test_no_other_turn_saves_on_the_kept_answer(isolated, monkeypatch, where):
    card_run(monkeypatch, kept=[NEW_DRAFT_KEY], **NOT_A_CARDS_RUN[where])
    directive, result = saved_in(monkeypatch, WRITE_CALLS["create_draft"])
    assert directive["action"] == "block" and result["ok"] is False
    assert not {"create", "save"} & set(isolated)


def test_a_bad_image_is_refused_in_a_card_too(isolated, monkeypatch, tmp_path_factory):
    root = tmp_path_factory.mktemp("files")   # apart from the engine's state folder, which is never uploaded from
    monkeypatch.setattr(na, "DEFAULT_ATTACH_ROOT", root)
    (root / "x.png").write_text("not an image")
    card_run(monkeypatch, kept=[NEW_DRAFT_KEY])
    directive, result = saved_in(monkeypatch, {"action": "create_draft", "title": "T", "body": "![a](x.png)"})
    assert directive["action"] == "block" and "not a JPEG" in directive["message"]
    assert result["ok"] is False and not {"create", "save"} & set(isolated)


def test_marketer_can_neither_save_nor_preview_even_with_a_person(isolated, monkeypatch):
    handler, gate = handler_and_gate("marketer")
    for args in ({"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"},
                 {"action": "create_draft", "title": "T", "body": "x", "preview": True}):
        assert gate(tool_name="note", args=args, tool_call_id="m1")["action"] == "block"
        monkeypatch.setattr(plugin, "_call_id", lambda: "m1")
        result = json.loads(handler(dict(args)))
        assert result["ok"] is False and "read note but not write" in result["error"]
    assert json.loads(handler({"action": "check", "body": "## a\n\nb"}))["ready"] is True
    assert "save" not in isolated


def test_inbound_a2a_never_reaches_the_assistant(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles/assistant"))
    handler, gate = handler_and_gate("assistant")
    for args in ({"action": "drafts"}, {"action": "check", "body": "x"}):
        directive = gate(tool_name="note", args=args)
        assert directive["action"] == "block" and "A2A" in directive["message"]
        result = json.loads(handler(args))
        assert result["ok"] is False and "A2A" in result["error"]


def test_inbound_a2a_lets_marketer_read_and_check_but_never_save(isolated, monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles/marketer"))
    handler, gate = handler_and_gate("marketer")
    assert gate(tool_name="note", args={"action": "status"}) is None
    assert json.loads(handler({"action": "status"}))["ok"] is True
    assert json.loads(handler({"action": "check", "body": "## a\n\nb"}))["ready"] is True
    for args in ({"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"},
                 {"action": "create_draft", "title": "T", "body": "x", "preview": True}):
        assert gate(tool_name="note", args=args, tool_call_id="a1")["action"] == "block"
        assert json.loads(handler(args))["ok"] is False
    assert "save" not in isolated


def test_inbound_a2a_fails_closed_unless_bound_to_the_profile(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    for home in (None, Path("/h/profiles/assistant")):
        monkeypatch.setattr(plugin, "_home", lambda home=home: home)
        handler, gate = handler_and_gate("marketer")
        assert gate(tool_name="note", args={"action": "drafts"})["action"] == "block"
        assert "here" in json.loads(handler({"action": "drafts"}))["error"]


def test_writer_checks_on_a2a_and_nothing_else(isolated, monkeypatch):
    handler, gate = handler_and_gate("writer")
    for inbound in (False, True):
        monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda inbound=inbound: inbound)
        monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles/writer"))
        assert gate(tool_name="note", args={"action": "check", "body": "x"}) is None
        assert json.loads(handler({"action": "check", "body": "x"}))["ok"] is True
        for args in ({"action": "status"}, {"action": "drafts"},
                     {"action": "create_draft", "title": "T", "body": "x", "preview": True}):
            assert gate(tool_name="note", args=args, tool_call_id="w")["action"] == "block"
            assert "only check" in json.loads(handler(args))["error"]
    assert isolated == []   # nothing reached the bridge


def test_the_gate_blocks_ways_around_the_tool():
    for profile in ("assistant", "marketer", "writer", "searcher", "researcher"):
        _, gate = handler_and_gate(profile)
        directive = gate(tool_name="terminal", args={"command": "curl https://note.com/api/v2/current_user"})
        assert directive == {"action": "block", "message": na.BYPASS_MESSAGE}
        assert gate(tool_name="terminal", args={"command": "ls"}) is None


def test_handler_returns_json():
    handler, _ = handler_and_gate("assistant")
    result = json.loads(handler({"action": "status"}))
    assert result["ok"] is True and result["cookie"] is True
    assert json.loads(handler("not a dict"))["ok"] is False
    assert "action must be" in json.loads(handler({"action": "like"}))["error"]


def test_call_id_comes_from_hermes_context():
    try:
        from tools.approval_context import set_current_observability_context, reset_current_observability_context
    except ImportError:
        pytest.skip("hermes-agent not importable")
    tokens = set_current_observability_context(tool_call_id="call-9")
    try:
        assert plugin._call_id() == "call-9"
    finally:
        reset_current_observability_context(tokens)


def test_unattended_detection_uses_hermes_when_available():
    try:
        import tools.approval_context  # noqa: F401
    except ImportError:
        pytest.skip("hermes-agent not importable")
    spec2 = importlib.util.spec_from_file_location("note_access_plugin_fresh", ROOT / "__init__.py")
    fresh = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(fresh)
    assert fresh._unattended() in (True, False)


def test_oversized_results_are_refused(monkeypatch):
    monkeypatch.setattr(na, "execute", lambda args, home=None, call_id="", can_write=False, allowed=None: {"x": "y" * plugin.LIMIT})
    handler, _ = handler_and_gate("marketer")
    result = json.loads(handler({"action": "drafts"}))
    assert result["ok"] is False and "narrow" in result["error"]


def test_a_preview_runs_without_a_card_even_unattended(isolated, monkeypatch):
    monkeypatch.setattr(plugin, "_unattended", lambda: True)
    handler, gate = handler_and_gate("assistant")
    args = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new", "preview": True}
    assert gate(tool_name="note", args=args, tool_call_id="p1") is None
    result = json.loads(handler(args))
    assert result["ok"] is True and result["preview"] is True and "save" not in isolated
    assert result["card"].startswith("note · Replace draft n0000000000a1\n")


@pytest.mark.parametrize("flag", [1, "true", "yes", 0.5])
def test_a_malformed_preview_flag_is_never_a_preview(isolated, flag):
    handler, gate = handler_and_gate("assistant")
    args = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new", "preview": flag}
    assert gate(tool_name="note", args=args, tool_call_id="m")["action"] == "block"
    assert json.loads(handler(args))["ok"] is False and "save" not in isolated


def test_a_read_only_profile_cannot_preview_either(isolated, monkeypatch):
    monkeypatch.setitem(plugin.PROFILES, "marketer", na.READS)
    handler, gate = handler_and_gate("marketer")
    args = {"action": "create_draft", "title": "T", "body": "x", "preview": True}
    result = json.loads(handler(args))
    assert result["ok"] is False and "read note but not write" in result["error"]


def test_writer_inbound_a2a_fails_closed_unless_bound_and_names_only_check(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    for home in (None, Path("/h/profiles/marketer")):
        monkeypatch.setattr(plugin, "_home", lambda home=home: home)
        handler, gate = handler_and_gate("writer")
        assert gate(tool_name="note", args={"action": "check", "body": "x"})["action"] == "block"
        assert "here" in json.loads(handler({"action": "check", "body": "x"}))["error"]
    monkeypatch.setattr(plugin, "_home", lambda: Path("/h/profiles/writer"))
    handler, gate = handler_and_gate("writer")
    for args in ({"action": "like"}, "not a dict", {"action": ["check"]}):
        assert gate(tool_name="note", args=args)["action"] == "block"
        assert "only check" in json.loads(handler(args))["error"]


def test_each_skill_reaches_only_the_profiles_whose_actions_it_describes():
    expected = {"assistant": {"read", "check-format", "draft"},
                "marketer": {"read", "check-format"}, "writer": {"check-format"},
                "searcher": {"read"}, "researcher": {"read"}}
    for profile, names in expected.items():
        ctx = Ctx(profile)
        plugin.register(ctx)
        assert set(ctx.skills) == names
        first = sorted(names, key=list(plugin.SKILLS).index)[0]
        assert f'note-access:{first}"' in ctx.tools["note"]["description"]
    ctx = Ctx("creator")
    plugin.register(ctx)
    assert ctx.skills == {}
    for profile in ("marketer", "searcher", "researcher", "writer"):
        ctx = Ctx(profile)
        plugin.register(ctx)
        for path in ctx.skills.values():
            assert "note-access:draft" not in path.read_text() and "create_draft" not in path.read_text()


# --- settings.owner: the Assistant's row follows the configured owner ---------------------------

OTHERS = {"marketer": {"read", "check-format"}, "writer": {"check-format"}, "searcher": {"read"},
          "researcher": {"read"}}
DRAFT_ARGS = {"action": "update_draft", "draft": "n0000000000a1", "base": "t1", "body": "new"}


def test_the_owner_gets_the_assistants_row_and_the_assistant_loses_it():
    ctx = registered("engineer", owner="engineer")
    assert ctx.tools["note"]["schema"]["parameters"]["properties"]["action"]["enum"] == list(na.ACTIONS)
    assert "create_draft" in ctx.tools["note"]["description"]
    assert set(ctx.skills) == {"read", "check-format", "draft"} and [n for n, _ in ctx.hooks] == ["pre_tool_call"]
    gone = registered("assistant", owner="engineer")
    assert gone.tools == {} and gone.hooks == [] and gone.skills == {}


def test_the_owner_writes_through_its_gate_and_handler(isolated, monkeypatch):
    ctx = registered("engineer", owner="engineer")
    handler, gate = ctx.tools["note"]["handler"], ctx.hooks[0][1]
    assert gate(tool_name="note", args=DRAFT_ARGS, tool_call_id="c1")["action"] == "approve"
    monkeypatch.setattr(plugin, "_call_id", lambda: "c1")
    assert json.loads(handler(dict(DRAFT_ARGS)))["ok"] is True and isolated.count("save") == 1


def test_an_owner_who_was_a_reader_has_its_row_replaced():
    ctx = registered("marketer", owner="marketer")
    assert ctx.tools["note"]["schema"]["parameters"]["properties"]["action"]["enum"] == list(na.ACTIONS)
    assert set(ctx.skills) == {"read", "check-format", "draft"}
    assert set(registered("writer", owner="marketer").skills) == {"check-format"}


@pytest.mark.parametrize("value", ["", "Not An Id", 7, ["assistant"]])
def test_an_invalid_owner_leaves_nobody_with_the_owners_row(value):
    for profile in ("assistant", "creator"):
        assert registered(profile, owner=value).tools == {}
    for profile, skills in OTHERS.items():
        ctx = registered(profile, owner=value)
        assert set(ctx.skills) == skills and "create_draft" not in ctx.tools["note"]["description"]


def test_a_reader_is_unchanged_by_the_owner_setting():
    default = registered("marketer").tools["note"]["schema"]
    assert registered("marketer", owner="engineer").tools["note"]["schema"] == default


def test_profiles_with_different_owners_keep_their_own_policy(isolated):
    """One gateway process registers the module for every profile: nothing one registration decides
    reaches another, and the module's own table stays today's."""
    before = dict(plugin.PROFILES)
    writer = registered("writer", owner="writer")
    assistant = registered("assistant")                      # no setting: today's owner
    other = registered("assistant", owner="writer")
    assert set(writer.skills) == {"read", "check-format", "draft"}
    assert set(assistant.skills) == {"read", "check-format", "draft"} and other.tools == {}
    assert plugin.PROFILES == before
    for ctx in (writer, assistant):
        gate = ctx.hooks[0][1]
        assert gate(tool_name="note", args=DRAFT_ARGS, tool_call_id="c2")["action"] == "approve"
    assert registered("writer").tools["note"]["schema"]["parameters"]["properties"]["action"]["enum"] == ["check"]
