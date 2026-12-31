"""A card's run as the runtime would tell it to the guard of a package: for the guard tests, which load this by path."""

import sys
import types


def card_run(monkeypatch, human_gate, child_refusal, keys, child=False):
    """Make the turn a card's run, its gate one that refuses an uncovered call, with the rule keys ``keys`` kept.
    ``human_gate`` is the module the guard asks, and ``child_refusal`` its own one, taken before a test stood in."""
    agent = types.ModuleType("agent")
    agent.__path__ = []
    context = types.ModuleType("agent.delegation_context")
    context.owned_kanban_task = lambda: "t_1"
    context.is_delegated_child_context = lambda: child
    tools = types.ModuleType("tools")
    tools.__path__ = []
    approval = types.ModuleType("tools.approval")
    approval._yolo_active = lambda: False
    approval._unattended_scan = lambda: ([], "a denial")
    approval.load_permanent_allowlist = lambda: {f"plugin_rule:{key}" for key in keys}
    approval_context = types.ModuleType("tools.approval_context")
    approval_context._get_approval_mode = lambda: "manual"
    tools.approval, tools.approval_context = approval, approval_context
    for module in (agent, context, tools, approval, approval_context):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(human_gate, "_read_doors", lambda: [(human_gate.KANBAN, "this is a Kanban run")])
    monkeypatch.setattr(human_gate, "no_human", human_gate.automatic_turn)
    monkeypatch.setattr(human_gate, "child_refusal", child_refusal)
