"""Every operating contract is short instructions under a heading, and says nothing a conversation is given anyway.

Hermes adds ``agent.system_prompt`` whole to every conversation of an agent, beside the persona, the kernel that
``skills.auto_load`` names, its own guidance, the section of ``teamwork``, the tools' descriptions and the workspace's
``AGENTS.md`` (docs/decisions/contracts-say-once.md). The overlay's real configurations are held to the same when
``HERMES_PRIVATE_ROOT`` names a checkout of it. What a contract of its own decides is checked by its agent's tests.
"""

from __future__ import annotations

import importlib.util
import os
import re
from pathlib import Path

import hermes_yaml as yaml
import pytest

HERMES = Path(__file__).resolve().parents[2]
EXAMPLE = "config.example.yaml"
REAL = "config.yaml"
EXAMPLES = [HERMES / EXAMPLE, *sorted(HERMES.glob(f"agents/*/{EXAMPLE}"))]
spec = importlib.util.spec_from_file_location("teamwork_contracts", HERMES / "plugins/orchestration/teamwork/__init__.py")
teamwork = importlib.util.module_from_spec(spec)
spec.loader.exec_module(teamwork)

TITLE = "# Operating contract\n"
# A kernel holds an agent's procedure, so the contract beside one is a few lines; without one it is all there is.
MAX_CHARS_BESIDE_A_KERNEL = 1_500
MAX_CHARS_ALONE = 5_500
# Creator makes pictures, films and sounds on one contract: it holds what three contracts of 5,500 held.
MAX_CHARS_OF_THREE_CRAFTS = 9_500
TAG_LINE = re.compile(r"^</?[A-Za-z][^>]*>$", re.MULTILINE)
# What a conversation is given beside the contract, each with a word that would mark a copy of it.
GIVEN_ELSEWHERE = {
    "SOUL.md": "the persona is injected first",
    ".agent/": "`~/Workspaces/AGENTS.md` holds the folders",
    "platform hint": "the hint itself says how the app renders a reply",
    "MEDIA:": "the platform hint and `~/Workspaces/AGENTS.md` say how a file is delivered",
    "message_agent": "a Bot Chat is given the roster and how to write to a teammate",
    "[SILENT]": "Hermes says it to every scheduled run",
    "skill_view": "the skills index says how a skill is loaded",
    "-pipeline": "the kernel is injected whole",
    "teammate nothing": "the section of `teamwork` says how a teammate's request is taken",
}
# As many words in a row as the contract and a text beside it may not share: more than an idiom, less than a rule.
COPY_WORDS = 8
# The rules no kernel holds, the same for every agent that has one.
MEMORY_RULES = (
    "Save to memory what the person asks you to remember and a preference of theirs that keeps coming back.",
    "Say in a line what you saved.",
    "Never save a secret,",
    "a third party's private information",
)
ANSWER_RULES = (
    "Keep a reply to the person to one phone screen, and offer the rest.",
    "into your own words. Never paste it raw.",
)


def overlay() -> Path | None:
    """The overlay's ``hermes/`` directory; none without a checkout of it."""
    root = os.environ.get("HERMES_PRIVATE_ROOT")
    return Path(root) / "hermes" if root else None


def overlay_configs() -> list[Path]:
    hermes = overlay()
    return [hermes / REAL, *sorted(hermes.glob(f"agents/*/{REAL}"))] if hermes else []


def label(config: Path) -> str:
    return f"{config.parent.name}/{config.name}"


def is_agent(config: Path) -> bool:
    """Whether the configuration is an agent's; the root one is the neutral host's."""
    return config.parent.parent.name == "agents"


def read(config: Path) -> dict:
    data = yaml.safe_load(config.read_text(encoding="utf-8"))
    assert isinstance(data, dict), config
    return data


def contract(config: Path) -> str:
    return read(config)["agent"]["system_prompt"]


def folded(text: str) -> str:
    return " ".join(text.split())


def kernel(config: Path) -> Path | None:
    """The kernel Hermes loads into every conversation of the agent, from whichever tree holds it; None without one."""
    agent = config.parent.name
    names = read(config)["skills"].get("auto_load") or []
    if not names:
        return None
    assert names == [f"{agent}-pipeline"], config
    trees = [root / "agents" / agent / "skills" / "pipeline" / "SKILL.md" for root in (HERMES, overlay()) if root]
    found = [path for path in trees if path.is_file()]
    assert len(found) == 1, f"{config} loads {names[0]}, found {len(found)} times"
    return found[0]


def given_beside(config: Path) -> dict[str, str]:
    """Each tracked text a conversation of the agent is given beside its contract, by what it is."""
    files = {"the persona": config.with_name("SOUL.md" if config.name == REAL else "SOUL.example.md")}
    if config in KERNEL_CONFIGS:
        files["the kernel"] = kernel(config)
    if overlay():
        files["~/Workspaces/AGENTS.md"] = overlay().parent / "workspaces" / "AGENTS.md"
    texts = {name: path.read_text(encoding="utf-8") for name, path in files.items()}
    if is_agent(config):
        texts["the section of teamwork"] = teamwork.SECTION
    return texts


def word_runs(text: str) -> set[str]:
    words = re.findall(r"\w+", text.lower())
    return {" ".join(words[at:at + COPY_WORDS]) for at in range(len(words) - COPY_WORDS + 1)}


def copies(config: Path, texts: dict[str, str]) -> dict[str, list[str]]:
    """The word runs the contract shares with each of ``texts``, for those that share any."""
    runs = word_runs(contract(config))
    shared = {name: sorted(runs & word_runs(text)) for name, text in texts.items()}
    return {name: found for name, found in shared.items() if found}


CONFIGS = [*EXAMPLES, *overlay_configs()]
AGENT_CONFIGS = [config for config in CONFIGS if is_agent(config)]
KERNEL_CONFIGS = [config for config in AGENT_CONFIGS if kernel(config)]


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_a_contract_is_written_under_headings_and_not_in_tags(config: Path) -> None:
    text = contract(config)
    assert text.startswith(TITLE)
    assert re.findall(r"^# .*$", text, re.MULTILINE) == [TITLE.strip()]
    assert re.findall(r"^###+ .*$", text, re.MULTILINE) == []
    assert TAG_LINE.findall(text) == []


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_a_contract_is_short_enough_to_be_read_whole(config: Path) -> None:
    alone = MAX_CHARS_OF_THREE_CRAFTS if config.parent.name == "creator" else MAX_CHARS_ALONE
    assert len(contract(config)) <= (MAX_CHARS_BESIDE_A_KERNEL if config in KERNEL_CONFIGS else alone)


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_a_contract_names_nothing_a_conversation_is_given_elsewhere(config: Path) -> None:
    text = contract(config).lower()
    assert {word: why for word, why in GIVEN_ELSEWHERE.items() if word.lower() in text} == {}


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_a_contract_copies_no_text_given_beside_it(config: Path) -> None:
    assert copies(config, given_beside(config)) == {}


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_a_contract_copies_nothing_hermes_tells_every_model(config: Path) -> None:
    prompt_builder = pytest.importorskip("agent.prompt_builder", reason="needs the Hermes runtime")
    from tools.message_agent_tool import message_agent_tool_schema
    assert copies(config, {
        "Hermes' guidance": " ".join((
            prompt_builder.TASK_COMPLETION_GUIDANCE, prompt_builder.PARALLEL_TOOL_CALL_GUIDANCE,
            prompt_builder.MEMORY_GUIDANCE, prompt_builder.SESSION_SEARCH_GUIDANCE, prompt_builder.SKILLS_GUIDANCE,
            prompt_builder.STEER_CHANNEL_NOTE,
        )),
        "the app's hint": prompt_builder.PLATFORM_HINTS["desktop"],
        "message_agent": message_agent_tool_schema()["function"]["description"],
    }) == {}


@pytest.mark.parametrize("config", KERNEL_CONFIGS, ids=label)
def test_a_contract_beside_a_kernel_holds_the_rules_no_kernel_has(config: Path) -> None:
    text = folded(contract(config))
    for rule in (*MEMORY_RULES, *ANSWER_RULES):
        assert rule in text, rule


@pytest.mark.parametrize("config", overlay_configs(), ids=label)
def test_the_overlays_contract_is_the_examples(config: Path) -> None:
    example = HERMES.joinpath(*(("agents", config.parent.name) if is_agent(config) else ()), EXAMPLE)
    if not example.is_file():
        pytest.skip("an agent of the overlay alone")
    assert contract(config) == contract(example)


@pytest.mark.parametrize("config", AGENT_CONFIGS, ids=label)
def test_no_agent_is_given_the_brief_of_a_coding_agent(config: Path) -> None:
    """Every agent starts in ``~/Workspaces``, whose ``AGENTS.md`` makes it a code workspace to Hermes."""
    assert read(config)["agent"]["coding_context"] == "off"


@pytest.mark.parametrize("config", AGENT_CONFIGS, ids=label)
def test_every_agent_is_told_when_a_message_was_sent(config: Path) -> None:
    """Most agents have no clock, and what they remember of the person's hours is of no use without the time."""
    assert read(config)["gateway"]["message_timestamps"] == {"enabled": True}


def test_the_runtime_spares_an_app_chat_that_brief(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    coding_context = pytest.importorskip("agent.coding_context", reason="needs the Hermes runtime")
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".hermes"))
    workspaces = tmp_path / "Workspaces"
    workspaces.mkdir()
    (workspaces / "AGENTS.md").write_text("# Workspaces\n", encoding="utf-8")
    for setting, coding in (("off", False), ("auto", True)):
        config = {"agent": {"coding_context": setting}}
        mode = coding_context.resolve_runtime_mode(platform="desktop", cwd=workspaces, config=config)
        assert mode.is_coding is coding, setting
