"""jobs: what a scheduled job and a card's run may do with runs, where no person is there to answer a card.

They start a run, go on with it, answer it and stop it, each on an answer the person kept for that tool, and the two
start a number of runs a day together. The package alone knows the key of such an answer, so the runtime's gate compares
the call's target with it afterwards (``plugins/_shared/kept_answers.py``).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[1] / "_shared"


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", SHARED / "human_gate.py")
kept_answers = _load("hermes_kept_answers", SHARED / "kept_answers.py")
daily_count = _load("hermes_daily_count", SHARED / "daily_count.py")
place = _load("hermes_opencode_tools_place", HERE / "place.py")

DOORS = frozenset({human_gate.CRON, human_gate.KANBAN})
TOOLS = frozenset({*place.STARTS, "opencode_run_steer", "opencode_run_interrupt", "opencode_request_reply"})
RUNS_PER_DAY = 20
COUNT_FOLDER = Path("plugin-data", "opencode-tools-guard")   # in the agent's home, so each agent has its own number
COUNTED_IN = "runs"


def running() -> bool:
    """Whether a scheduled job or a card's run started this turn, and no other door beside them."""
    return bool(human_gate.automatic_turn()) and human_gate.automatic_turn(allow=DOORS) is None


def refusal(tool: str) -> str | None:
    """Why a write of a job is not made, or None where the person's kept answers let it on to the runtime's gate."""
    if tool not in TOOLS:
        return (f"{tool}: not done. A scheduled job and a card's run start runs, go on with them, answer them and stop "
                f"them; this call is made in the person's chat with {human_gate._agent()}. Nothing was sent or "
                "changed; say in your answer what waits.")
    if child := human_gate.child_refusal(tool):
        return child
    if not kept_answers.gate_refuses_uncovered():
        return human_gate.refusal(tool, human_gate.no_human() or human_gate.automatic_turn())
    if kept_answers.kept_for(place.PACKAGE, tool):
        return None
    return (f"{tool}: not done. In a scheduled job or a card's run this goes through only where the person has allowed "
            f"it. They allow it by answering \"always\" on the same kind of call in their own chat with "
            f"{human_gate._agent()}. Nothing was started, sent or changed; say in your answer what waits and how to "
            "allow it.")


def count(tool: str, session_id, tool_call_id) -> str | None:
    """Count a call that starts a new session against today's number: None where it may run, else the refusal. A count
    that cannot be read or written raises."""
    from hermes_constants import get_hermes_home

    used = daily_count.add(Path(get_hermes_home()) / COUNT_FOLDER, COUNTED_IN, RUNS_PER_DAY,
                           daily_count.call_id(session_id, tool_call_id))
    if used is None:
        return None
    return (f"{tool}: not done. {used} of today's {RUNS_PER_DAY} runs that scheduled jobs and cards start are used, "
            "and the next ones open at midnight. Nothing was started; say in your answer what waits.")
