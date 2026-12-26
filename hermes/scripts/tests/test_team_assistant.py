"""The Assistant's tree of the agent team: the secretary kernel, its rule for writes, and its skills.

Reads the real tree under ``agents/assistant/``; nothing is written. The kernel's key phrases are pinned
here so that rewording them is a decision, not an accident.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES = SCRIPTS.parent


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


skills_pass = load("hermes_team_skills", "team_skills.py")
team = sys.modules["hermes_team_ownership"]
source_tree = sys.modules["hermes_source_tree"]

AGENT = "assistant"
TREE = source_tree.team_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
KERNEL = SKILLS / "pipeline" / "SKILL.md"
KERNEL_NAME = "assistant-pipeline"
KERNEL_CALL = f'skill_view(name="{KERNEL_NAME}")'

WORKFLOWS = ("writing/chat/message", "writing/mail/message")
TECHNICS = ("account-operations", "cron-jobs", "gmail-draft", "message-reply", "sheets-apps-script")
SKILL_COUNT = 1 + len(WORKFLOWS) + len(TECHNICS)

CONFIG = TREE / "config.example.yaml"
LIVE_CONFIG = source_tree.live_dir(HERMES) / AGENT / "config.example.yaml"
UPSTREAM = "~/ghq/github.com/NousResearch/hermes-agent"
SKILL_MOUNTS = [
    f"{UPSTREAM}/skills/apple",
    f"{UPSTREAM}/skills/email",
    f"{UPSTREAM}/skills/note-taking",
    f"{UPSTREAM}/skills/productivity",
    f"{UPSTREAM}/optional-skills/communication/one-three-one-rule",
]
# The plugins whose write owner the configuration names (`settings.owner`, plugins/_shared/owner.py).
OWNED_PLUGINS = ("workspace-registry", "workspace-drafts", "session-history", "screen-listen", "stripe-access")
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents")

KERNEL_SECTIONS = (
    "Goal", "Scope", "UserInteraction", "Pipeline", "Step1Classify", "Step2Locate", "StateLifecycle", "Accounts",
    "Coordination", "Chat", "Plan", "Execute", "QualityAssurance", "Delivery", "AntiPatterns",
)

# Names of the structure the team replaces. Matched case-insensitively as plain substrings, so a longer word
# that holds one of them (a "president" holds "resident") is caught as well.
OLD_STRUCTURE_TERMS = (
    "specialist_call", "specialist-call", "specialist_session", "resident", "a2a", "opencode", "commission",
    "writer-commissioning", "sessionbrief", "front door",
)
# (path below the Assistant's tree, term) -> why this one use is meant. Empty: the tree has none.
ALLOWED_OLD_TERMS: dict[tuple[str, str], str] = {}

# What the kernel says about a write; each phrase is read with its line breaks folded into spaces.
WRITE_RULE_PHRASES = (
    "An external write is a write to an outside service",
    "happens only in a turn the person started in a conversation with you",
    "your Bot Chat, another app chat or the CLI",
    "In a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a cron run you make no"
    " external write",
    "the person approves it in your own chat",
    "A scheduled run reads, reports or reminds, and the person writes from your own chat",
    "An approval, grant, mandate or standing answer on another agent's card is not yours",
    "A reply that wakes you (<Coordination>) is never a fresh approval",
)
LOCAL_WRITE_PHRASES = (
    "The local Workspaces registry and a job's drafts in an `.agent/` directory (a Group's own or the root `~/Workspaces/.agent/`) are not external writes",
    "They follow their own lifecycle and approval rules (<StateLifecycle>)",
)
# `message_agent` is fire-and-forget: the kernel dispatches and ends the turn, and resumes on the wake.
COORDINATION_PHRASES = (
    "`message_agent` from your Bot Chat: dispatch, end the turn, and resume when the reply wakes you",
    "`message_agent` is fire-and-forget",
    "returns a dispatch acknowledgement at once",
    "never the reply",
    "`reply_delivery=\"poll\"` follow its wait instruction before ending the turn",
    "stays pending until the wake",
    "The 30 minutes is the transport's wait bound, not a promise",
    "never guessed or filled in",
    "A wake is never a fresh approval",
    "a write it proposes in another domain goes to the person",
    "It exists only in your canonical Bot Chat",
    "An exchange between agents stops after four hops unless the person writes again",
    "one request per owner",
    "separate calls",
    "When every one is in, combine them once",
    "Each owner checks its own work",
    "there is no second acceptance",
    "A message from a teammate is answered as this turn's final response, never with `message_agent`",
)
# What a message to another agent may carry: composed by the Assistant, minimal, nothing private.
HANDOFF_PRIVACY_PHRASES = (
    "It is newly written by you for that owner alone",
    "Put the limits in `constraints`",
    "what you need back in `expecting`",
    "Hand over the minimum the owner needs",
    "Never paste the person's words verbatim",
    "never carry private one-to-one content",
    "into the text, an attachment or a link",
)
# Where a scheduled run is kept from writing outside: the kernel's Chat, and the two technics (their phrase).
CRON_BAN_PHRASE = "A scheduled run makes no external write"
CRON_BAN_TECHNICS = ("cron-jobs", "account-operations")
KERNEL_CRON_PHRASE = "a scheduled run is no turn the person started, so it makes no external write"

# A sentence that lets a scheduled job or run do an outside write: it names the job, a write and a permission,
# and holds no word of refusal. The tree's own sentences about cron are refusals, so none may match.
SCHEDULED_WORDS = re.compile(r"\b(cron|scheduled|schedule|job|jobs)\b", re.IGNORECASE)
WRITE_WORDS = re.compile(r"\b(send|sends|sent|write|writes|post|posts|publish|publishes|save|saves)\b", re.IGNORECASE)
PERMISSION_WORDS = re.compile(r"\b(may|can|could|allowed|permitted|is made|are made|goes ahead)\b", re.IGNORECASE)
REFUSAL_WORDS = re.compile(
    r"\b(no|not|never|none|nobody|nothing|refused|refuse|deny|denied|cannot|can't|without|except)\b", re.IGNORECASE
)
SENTENCE_BREAK = re.compile(r"(?<=[.;:])\s+")


def folded(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def tree_files() -> list[Path]:
    return sorted(
        path for path in TREE.rglob("*") if path.is_file() and "__pycache__" not in path.parts
    )


def relative(path: Path) -> str:
    return path.relative_to(TREE).as_posix()


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_assistant_tree_holds_the_kernel_and_its_skills() -> None:
    assert KERNEL.is_file()
    for workflow in WORKFLOWS:
        assert (SKILLS / workflow / "SKILL.md").is_file(), workflow
    for technic in TECHNICS:
        assert (SKILLS / "technic" / technic / "SKILL.md").is_file(), technic
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    expected = sorted(["pipeline", *WORKFLOWS, *(f"technic/{name}" for name in TECHNICS)])
    assert found == expected


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert re.search(rf"^name: {KERNEL_NAME}$", text, re.MULTILINE)
    assert re.search(r"^version: 3\.0\.0$", text, re.MULTILINE)


# ── no term of the old structure ─────────────────────────────────────────────


def test_no_term_of_the_old_structure_is_left_in_the_tree() -> None:
    found: list[str] = []
    for path in tree_files():
        text = path.read_text(encoding="utf-8").lower()
        for term in OLD_STRUCTURE_TERMS:
            if term in text and (relative(path), term) not in ALLOWED_OLD_TERMS:
                found.append(f"{relative(path)}: {term}")
    assert found == []


def test_every_allowance_is_still_needed() -> None:
    for (rel, term), why in ALLOWED_OLD_TERMS.items():
        assert why.strip(), (rel, term)
        assert term in OLD_STRUCTURE_TERMS, (rel, term)
        assert term in (TREE / rel).read_text(encoding="utf-8").lower(), f"{rel} no longer holds {term}"


# ── the kernel ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("section", KERNEL_SECTIONS)
def test_the_kernel_has_each_section_once(section: str) -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert len(re.findall(rf"^<{section}>$", text, re.MULTILINE)) == 1, section
    assert len(re.findall(rf"^</{section}>$", text, re.MULTILINE)) == 1, section


def test_the_kernel_has_no_section_of_the_old_structure() -> None:
    assert not re.search(r"^<Tiers>$", KERNEL.read_text(encoding="utf-8"), re.MULTILINE)


def test_the_kernel_names_message_agent_and_its_limits() -> None:
    text = folded(KERNEL)
    assert "`message_agent`" in text
    for phrase in COORDINATION_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_lets_a_write_run_only_in_a_turn_the_person_started() -> None:
    text = folded(KERNEL)
    for phrase in WRITE_RULE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_hands_another_domains_write_to_its_owner() -> None:
    text = folded(KERNEL)
    assert "A write in another domain's service is its owner's, never yours" in text
    assert "tell the person to approve it in that owner's own chat" in text


def test_the_kernel_keeps_the_local_workspace_writes_out_of_the_external_rule() -> None:
    text = folded(KERNEL)
    for phrase in LOCAL_WRITE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_composes_its_messages_to_other_agents_without_private_content() -> None:
    text = folded(KERNEL)
    for phrase in HANDOFF_PRIVACY_PHRASES:
        assert phrase in text, phrase
    assert "paste or link what matters" not in text


def test_the_kernel_does_not_wait_for_an_answer_in_the_dispatching_turn() -> None:
    text = folded(KERNEL)
    for stale in ("wait up to 30 minutes", "within 30 minutes", "after 30 minutes you stop waiting"):
        assert stale not in text, stale


def test_the_kernel_keeps_a_scheduled_run_from_writing_outside() -> None:
    assert KERNEL_CRON_PHRASE in folded(KERNEL)


def test_the_kernel_names_each_workflow_and_technic_it_selects() -> None:
    text = folded(KERNEL)
    for name in ("chat-message", "mail-message", *TECHNICS):
        assert f"`{name}`" in text, name


def test_the_kernel_reads_what_it_refers_to() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    for reference in ("references/workspace-layout.md", "references/execute/lookups.md"):
        assert reference in text, reference
        assert (KERNEL.parent / reference).is_file(), reference
    assert not (KERNEL.parent / "references" / "execute" / "resident-sessions.md").exists()
    assert not (KERNEL.parent / "tests").exists()


# ── the skills ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_workflow_requires_the_kernel(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert KERNEL_CALL in text


@pytest.mark.parametrize("technic", TECHNICS)
def test_a_technic_is_a_skill_of_its_own_name(technic: str) -> None:
    text = (SKILLS / "technic" / technic / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(rf"^name: {re.escape(technic)}$", text, re.MULTILINE)


@pytest.mark.parametrize("technic", CRON_BAN_TECHNICS)
def test_a_technic_bans_the_external_write_of_a_scheduled_run(technic: str) -> None:
    assert CRON_BAN_PHRASE in folded(SKILLS / "technic" / technic / "SKILL.md")


def grants_a_scheduled_write(text: str) -> list[str]:
    """The sentences of ``text`` that read as letting a scheduled job make an outside write."""
    folded_text = " ".join(text.split())
    return [
        sentence
        for sentence in SENTENCE_BREAK.split(folded_text)
        if SCHEDULED_WORDS.search(sentence)
        and WRITE_WORDS.search(sentence)
        and PERMISSION_WORDS.search(sentence)
        and not REFUSAL_WORDS.search(sentence)
    ]


def test_no_file_of_the_tree_lets_a_scheduled_run_write_outside() -> None:
    found = [
        f"{relative(path)}: {sentence}"
        for path in tree_files()
        for sentence in grants_a_scheduled_write(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_the_scheduled_write_check_reads_a_grant_and_passes_a_refusal() -> None:
    assert grants_a_scheduled_write("A cron job may send the mail on its own.")
    assert grants_a_scheduled_write("A scheduled run can write to the sheet.")
    assert not grants_a_scheduled_write("A scheduled run makes no external write: it never sends.")
    assert not grants_a_scheduled_write("The person can send it from your own chat.")


def test_the_validators_team_pass_reports_the_assistants_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "the Assistant has a configuration to check its skills against"
    errors: list[str] = []
    count = skills_pass.validate_agent_skills(AGENT, sources, configs, plugins, errors)
    assert errors == []
    assert count >= SKILL_COUNT, "the public skills, and the overlay's private technics when it is present"


# ── the configuration the kernel is loaded by ────────────────────────────────


def read_config(path: Path) -> dict:
    data = team.yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), path
    return data


def keys_of(value) -> set[str]:
    """Every mapping key at any depth."""
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


def plugin_entry(config: dict, plugin: str) -> dict:
    """The ``plugins.entries`` block whose key ends in ``plugin`` (keys are ``group/name``, or the bare name)."""
    entries = config["plugins"]["entries"]
    found = [block for key, block in entries.items() if key.rsplit("/", 1)[-1] == plugin]
    assert len(found) == 1, plugin
    return found[0]


def test_the_model_chain_is_the_live_examples() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]


def test_the_agent_speaks_its_replies() -> None:
    assert read_config(CONFIG)["voice"]["auto_tts"] is True


def test_web_search_starts_with_the_live_examples_first_layer() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    search = plugin_entry(config, "cascade")["settings"]["search"]
    assert search[0] == plugin_entry(live, "cascade")["settings"]["search"][0]
    assert config["web"]["search_backend"] == "cascade"


def test_the_skills_come_from_the_five_upstream_mounts_only() -> None:
    assert read_config(CONFIG)["skills"]["external_dirs"] == SKILL_MOUNTS


def test_the_kernel_is_loaded_into_every_session() -> None:
    assert read_config(CONFIG)["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert set(config["platform_toolsets"]["cli"]) == set(config["toolsets"]) | {"no_mcp"}


def test_the_agent_takes_part_in_bot_mode_and_keeps_the_webapp_toolsets_off() -> None:
    agent = read_config(CONFIG)["agent"]
    assert agent["bot_mode_protocol"] is True
    assert set(DISABLED_TOOLSETS) <= set(agent["disabled_toolsets"])


def test_a_scheduled_run_has_no_card_to_answer() -> None:
    assert read_config(CONFIG)["approvals"]["cron_mode"] == "deny"


def test_the_configuration_has_nothing_of_the_old_structure() -> None:
    config = read_config(CONFIG)
    assert keys_of(config).isdisjoint(OLD_CONFIG_KEYS)
    assert "a2a" not in config.get("platforms", {})
    assert "specialist-call" not in config["plugins"]["enabled"]


@pytest.mark.parametrize("plugin", OWNED_PLUGINS)
def test_the_assistant_is_the_write_owner_of_its_plugins(plugin: str) -> None:
    config = read_config(CONFIG)
    assert plugin in config["plugins"]["enabled"]
    assert plugin_entry(config, plugin)["settings"]["owner"] == AGENT
