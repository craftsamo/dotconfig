"""The Engineer's tree of the agent team: the engineering kernel, its rule for writes, and its configuration.

Reads the real tree under ``agents/engineer/``; nothing is written. The kernel's key phrases are pinned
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

AGENT = "engineer"
TREE = source_tree.team_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
KERNEL = SKILLS / "pipeline" / "SKILL.md"
KERNEL_NAME = "engineer-pipeline"
KERNEL_CALL = f'skill_view(name="{KERNEL_NAME}")'
COMMISSIONING_SKILL = "engineering-commissioning"
COMMISSIONING_CALL = f'skill_view(name="{COMMISSIONING_SKILL}")'
SOUL = TREE / "SOUL.example.md"

# The skills the tree holds, by their place below ``skills/``: the kernel, the engineering workflows, the
# issue and pull-request writing workflows, and the technics.
WORKFLOWS = (
    "engineering/build/product", "engineering/change/repository", "engineering/create/repository",
    "engineering/diagnose/failure", "engineering/explain/code", "engineering/review/change",
    "engineering/survey/report", "writing/github/issue", "writing/github/pull-request",
)
TECHNICS = (
    COMMISSIONING_SKILL, "github", "github-tracking", "github-markdown", "content-site", "rendered-web-ui",
    "stateful-webapp", "script-automation",
)
# The workflows that hand the code work to OpenCode, so they load its procedure beside the kernel.
OPENCODE_WORKFLOWS = tuple(path for path in WORKFLOWS if path.startswith("engineering/"))
SKILL_PATHS = ("pipeline", *WORKFLOWS, *(f"technic/{name}" for name in TECHNICS))

CONFIG = TREE / "config.example.yaml"
LIVE_CONFIG = source_tree.live_dir(HERMES) / "assistant" / "config.example.yaml"
ASSISTANT_CONFIG = source_tree.team_dir(HERMES) / "assistant" / "config.example.yaml"
UPSTREAM = "~/ghq/github.com/NousResearch/hermes-agent"
SKILL_MOUNTS = [f"{UPSTREAM}/optional-skills/devops/watchers"]

# The plugins the agent enables, in the order its configuration lists them.
ENGINEERING_PLUGINS = (
    "opencode-tools", "github-tools", "git-tools", "cloudflare-tools", "google-tools", "writing-tools",
)
# The three whose settings are the live Assistant example's, word for word; the run settings are Engineer's
# own, pinned by `test_opencode_tools_settings.py`.
CARRIED_ENTRIES = ("github-tools", "git-tools", "cloudflare-tools")
ENABLED_PLUGINS = (
    "workspace-repos", "opencode-tools", "opencode-tools-guard", "github-tools", "github-tools-guard", "git-tools",
    "git-tools-guard", "cloudflare-tools", "cloudflare-tools-guard", "google-tools", "google-tools-guard",
    "writing-tools", "writing-tools-guard", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback",
    "skill-topology", "keystow-interactive", "clarify-context", "cascade", "cron-manifests",
    "hermes-mobile-app-connector",
)
CLOUDFLARE_TOOLSETS = (
    "account", "zones", "dns", "rules", "analytics", "workers", "pages", "storage", "tunnels", "email", "queues",
    "hyperdrive", "vectorize", "turnstile", "access", "registrar",
)
GOOGLE_TOOLSETS = ("google-tools-account", "google-tools-run")
TOOLSETS = (
    "web", "terminal", "file", "vision", "skills", "todo", "memory", "session_search", "clarify", "delegation",
    "cronjob", "workspace_repos", *GOOGLE_TOOLSETS, "writing-tools-text",
    *(f"opencode-tools-{name}" for name in ("service", "run", "request", "instruction", "worktree", "history")),
    *(f"github-tools-{name}" for name in ("issues", "pull-requests", "projects", "repos", "releases", "actions")),
    "git-tools-repo", "git-tools-worktree",
    *(f"cloudflare-tools-{name}" for name in CLOUDFLARE_TOOLSETS),
)
# What belongs to another agent's domain: the Assistant's tools and services, Writer's and Marketer's accounts.
FOREIGN_TOOLSETS = (
    "browser", "computer_use", "audio_analyze", "screen_listen", "workspace_registry", "workspace_drafts",
    "session_history", "stripe_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "google-tools-", "x-tools", "signal", "telegram-tools", "discord-tools", "whatsapp", "substack",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "session-history", "screen-listen", "stripe-access", "audio-analyze",
    "signal-tools", "telegram-tools", "discord-tools", "whatsapp-tools", "x-tools", "substack-tools",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
ORPHAN_END_GRACE_SECONDS = 7200
WAIT_MARGIN_SECONDS = 30
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents")
# The layers of web search that cost nothing, and the vendors the keyless ring walk may start at.
FREE_SEARCH_LAYERS = ("searxng", "ddgs", "local", "ring")
RING_VENDORS = ("exa", "parallel", "firecrawl", "keenable")

KERNEL_SECTIONS = (
    "Goal", "Scope", "UserInteraction", "Pipeline", "Step1Classify", "Step2Locate", "StateLifecycle", "Accounts",
    "Coordination", "Chat", "Plan", "Execute", "QualityAssurance", "Delivery", "AntiPatterns",
)

# Names of the structure the team replaces. Matched case-insensitively as plain substrings, so a longer word
# that holds one of them (a "president" holds "resident") is caught as well. `opencode` and `commission` are
# the Engineer's own words, not old ones.
OLD_STRUCTURE_TERMS = (
    "specialist_call", "specialist-call", "specialist_session", "resident", "a2a", "writer-commissioning",
    "sessionbrief", "front door", "assistant-pipeline", "writer-pipeline",
    # The Assistant's own tools and workflows, which Engineer asks of it instead of running them.
    "account-operations", "creative-commissioning", "workspace-registry:", "workspace_registry", "workspace-drafts",
)
# (path below the Engineer's tree, term) -> why this one use is meant. Empty: the tree has none.
ALLOWED_OLD_TERMS: dict[tuple[str, str], str] = {}

# What the kernel says about a write; each phrase is read with its line breaks folded into spaces.
WRITE_RULE_PHRASES = (
    "An external write is a write to an outside service",
    "happens only in a turn the person started in a conversation with you",
    "your Bot Chat, another app chat or the CLI",
    "In a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a cron run you make no"
    " external write",
    "the person approves it in your own chat",
    "A scheduled run reads and reports to the Inbox, and the person continues from there",
    "it starts no OpenCode run",
    # The OpenCode guard counts every run start as a write, so a turn no person started reads with its own tools.
    "None of these turns starts an OpenCode run, a read-only plan included",
    # A run's notice continues the person's conversation, where its cards reach them; it approves nothing.
    "A turn a run's notice starts continues the conversation the person started that run in",
    "it carries only what the person already approved, since a notice is no approval",
    "A question about a repository's code needs an OpenCode run: say so, and that the person starts it in your own"
    " chat",
    "A reply that wakes you (<Coordination>) is never a fresh approval",
)
LOCAL_WRITE_PHRASES = (
    "The job records in a Group's `.agent/` directory (<StateLifecycle>) are not external writes",
    "They follow their own lifecycle and approval rules",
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
    "You do not split a request that spans several domains",
    "Each owner checks its own work",
    "there is no second acceptance",
    "A message from a teammate is answered as this turn's final response, never with `message_agent`",
    "say what you would do, with the exact content, and that the person approves it in your own chat",
)
# What a message to another agent may carry: composed by the Engineer, minimal, nothing private.
HANDOFF_PRIVACY_PHRASES = (
    "It is newly written by you for that owner alone",
    "Put the limits in `constraints`",
    "what you need back in `expecting`",
    "Hand over the minimum the owner needs",
    "Never paste the person's words verbatim",
    "never carry private one-to-one content",
    "into the text, an attachment or a link",
)
# What the kernel keeps for OpenCode, GitHub and the Assistant's part of the job records.
ENGINEERING_PHRASES = (
    "Whatever reads or changes a repository's code, even a small question, goes to OpenCode",
    "Never edit, commit or push target code yourself",
    "A push leaves only through `git_push_send`, checked against the `git_push_read` preview the run reported",
    "the run never writes GitHub",
    "After the push you open each pull request yourself, behind its card",
    "The unit's approval releases that unit through its pull requests",
    "Planning consent does not authorize implementation",
    "Merge only when the person explicitly asks for it",
    "A notice from a run comes back to the chat that started it",
    "ask the Assistant with `message_agent` to record it and link it to its Group",
    "ask the Assistant with `message_agent` to promote them",
    "Promotion into canon is the Assistant's",
)
# Where a scheduled run is kept from writing outside: the kernel's Chat.
KERNEL_CRON_PHRASE = "reads and reports to the Inbox and makes no external write, since it is no turn the person started"
# The skills the kernel names by their name, in backticks; none is read by a literal `skill_view` call, since
# the workflows and technics are not all in the tree yet and the validator resolves every literal call.
NAMED_SKILLS = (
    "build-product", "change-repository", "create-repository", "diagnose-failure", "explain-code", "review-change",
    "survey-report", "github-issue", "github-pull-request", "engineering-commissioning", "github",
    "github-tracking", "github-markdown", "content-site", "rendered-web-ui", "stateful-webapp", "script-automation",
)

# A sentence that lets a scheduled job or run do an outside write: it names the job, a write and a permission,
# and holds no word of refusal. The tree's own sentences about cron are refusals, so none may match.
# A job's directory is where a job keeps its records, not a scheduled job.
SCHEDULED_WORDS = re.compile(r"\b(cron|scheduled|schedule)\b|\bjobs?\b(?!\s+director)", re.IGNORECASE)
# Engineer's own writes besides the generic ones: an OpenCode run start or request reply, a push, a merge, a
# pull request opened, a deploy.
WRITE_WORDS = re.compile(
    r"\b(send|sends|sent|write|writes|post|posts|publish|publishes|save|saves|start|starts|reply|replies|answer"
    r"|answers|push|pushes|merge|merges|open|opens|deploy|deploys)\b",
    re.IGNORECASE,
)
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


def test_the_engineer_tree_holds_the_kernel_and_its_skills() -> None:
    assert KERNEL.is_file()
    for workflow in WORKFLOWS:
        assert (SKILLS / workflow / "SKILL.md").is_file(), workflow
    for technic in TECHNICS:
        assert (SKILLS / "technic" / technic / "SKILL.md").is_file(), technic
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(SKILL_PATHS)


def test_the_tree_holds_a_configuration_and_a_persona_example() -> None:
    assert CONFIG.is_file()
    assert SOUL.is_file()


def test_the_persona_names_itself_engineer() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Engineer —" in soul
    assert '<Role name="engineer">' in soul


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert re.search(rf"^name: {KERNEL_NAME}$", text, re.MULTILINE)
    assert re.search(r"^version: 1\.0\.0$", text, re.MULTILINE)
    assert re.search(r"^    category: engineering$", text, re.MULTILINE)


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


def test_the_kernel_keeps_the_job_records_out_of_the_external_rule() -> None:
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


def test_the_kernel_keeps_the_code_work_in_opencode_and_the_github_writes_in_its_own_cards() -> None:
    text = folded(KERNEL)
    for phrase in ENGINEERING_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_a_scheduled_run_from_writing_outside() -> None:
    assert KERNEL_CRON_PHRASE in folded(KERNEL)


def test_the_kernel_names_each_workflow_and_technic_it_selects() -> None:
    text = folded(KERNEL)
    for name in NAMED_SKILLS:
        assert f"`{name}`" in text, name


def test_the_kernel_reads_a_skill_only_by_a_name_the_tree_or_a_plugin_holds() -> None:
    """A literal ``skill_view`` call of the kernel names a plugin skill or one of the tree's own skills."""
    calls = re.findall(r'skill_view\(name="([^"]*)"', KERNEL.read_text(encoding="utf-8"))
    assert [name for name in calls if ":" not in name and name not in NAMED_SKILLS] == []


def test_the_kernel_keeps_nothing_beside_its_own_file() -> None:
    assert not (KERNEL.parent / "tests").exists()


# ── the skills ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_workflow_requires_the_kernel(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert KERNEL_CALL in text


@pytest.mark.parametrize("workflow", OPENCODE_WORKFLOWS)
def test_an_engineering_workflow_loads_the_opencode_procedure(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert COMMISSIONING_CALL in text


@pytest.mark.parametrize("technic", TECHNICS)
def test_a_technic_is_a_skill_of_its_own_name(technic: str) -> None:
    text = (SKILLS / "technic" / technic / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(rf"^name: {re.escape(technic)}$", text, re.MULTILINE)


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
    assert grants_a_scheduled_write("A cron job may start an OpenCode run.")
    assert grants_a_scheduled_write("The alert job can answer the run's request and push the fix.")
    assert grants_a_scheduled_write("A scheduled run may merge the pull request.")
    assert not grants_a_scheduled_write("A scheduled run makes no external write: it never sends.")
    assert not grants_a_scheduled_write("The person can send it from your own chat.")
    assert not grants_a_scheduled_write("A scheduled run reads and reports; it starts no OpenCode run.")
    assert not grants_a_scheduled_write("Save the text in the job directory, so it can be filed unchanged.")


def test_the_validators_team_pass_reports_the_engineers_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "the Engineer has a configuration to check its skills against"
    errors: list[str] = []
    count = skills_pass.validate_agent_skills(AGENT, sources, configs, plugins, errors)
    assert errors == []
    assert count >= len(SKILL_PATHS), "the public skills, and the overlay's own when it is present"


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


def test_the_agent_answers_a_voice_message_with_voice_as_the_assistant_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["tts"] == assistant["tts"]


def test_web_search_uses_the_free_layers_only() -> None:
    config = read_config(CONFIG)
    settings = plugin_entry(config, "cascade")["settings"]
    assert config["web"]["search_backend"] == "cascade"
    assert settings["search"][0] == "searxng"
    assert set(settings["search"]) | set(settings["extract"]) <= set(FREE_SEARCH_LAYERS)
    tiers = config["web"]["provider_tier"]
    assert len(tiers) == 1
    (vendor, tier), = tiers.items()
    assert vendor in RING_VENDORS
    assert tier == "free"


def test_the_skills_come_from_the_watchers_mount_only() -> None:
    assert read_config(CONFIG)["skills"]["external_dirs"] == SKILL_MOUNTS


def test_the_kernel_is_loaded_into_every_session() -> None:
    assert read_config(CONFIG)["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_engineering_toolsets() -> None:
    config = read_config(CONFIG)
    assert config["toolsets"] == list(TOOLSETS)


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert set(config["platform_toolsets"]["cli"]) == set(config["toolsets"]) | {"no_mcp"}
    assert len(config["platform_toolsets"]["cli"]) == len(config["toolsets"]) + 1
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []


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


def test_the_agent_enables_exactly_the_engineering_plugins() -> None:
    assert read_config(CONFIG)["plugins"]["enabled"] == list(ENABLED_PLUGINS)


def test_the_engineer_is_the_owner_of_the_workspace_repositories() -> None:
    config = read_config(CONFIG)
    assert "workspace-repos" in config["plugins"]["enabled"]
    assert plugin_entry(config, "workspace-repos") == {"settings": {"owner": AGENT}}


@pytest.mark.parametrize("plugin", CARRIED_ENTRIES)
def test_an_engineering_entry_is_the_live_examples(plugin: str) -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert plugin_entry(config, plugin) == plugin_entry(live, plugin)


@pytest.mark.parametrize("plugin", ENGINEERING_PLUGINS)
def test_an_engineering_plugin_is_enabled_with_its_guard(plugin: str) -> None:
    config = read_config(CONFIG)
    enabled = config["plugins"]["enabled"]
    assert plugin in enabled
    assert f"{plugin}-guard" in enabled
    assert plugin_entry(config, plugin)["settings"]["require_plugins"] == [f"{plugin}-guard"]


def test_the_runs_notices_reach_the_conversation_that_started_them() -> None:
    entry = plugin_entry(read_config(CONFIG), "opencode-tools")
    assert entry["allow_gateway_injection"] is True
    assert entry["settings"]["notify"] is True


def test_the_opencode_grants_stay_off() -> None:
    config = read_config(CONFIG)
    assert {"grants", "unattended"}.isdisjoint(keys_of(plugin_entry(config, "opencode-tools")))


def test_google_tools_gives_the_account_and_cloud_run_toolsets_only() -> None:
    assert plugin_entry(read_config(CONFIG), "google-tools")["settings"]["toolsets"] == ["account", "run"]


def test_writing_tools_is_a_reader() -> None:
    settings = plugin_entry(read_config(CONFIG), "writing-tools")["settings"]
    assert settings["toolsets"] == ["text"]
    assert settings["read_only"] is True


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert not [
        name for name in config["toolsets"]
        if name.startswith(FOREIGN_TOOLSET_PREFIXES) and name not in GOOGLE_TOOLSETS
    ]
    assert "screen_listen" not in config
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])
    assert {key.rsplit("/", 1)[-1] for key in config["plugins"]["entries"]}.isdisjoint(FOREIGN_PLUGINS)


def test_the_orphan_grace_and_the_tool_deadlines_outlast_an_opencode_wait() -> None:
    config = read_config(CONFIG)
    assert config["sessions"]["orphan_end_grace_s"] == ORPHAN_END_GRACE_SECONDS
    wait = plugin_entry(config, "opencode-tools")["settings"]["wait_seconds"]
    assert wait + WAIT_MARGIN_SECONDS < config["timeouts"]["tools"]["sequential_call"]
    assert wait + WAIT_MARGIN_SECONDS < config["timeouts"]["tools"]["concurrent_batch"]


def test_no_path_of_the_configuration_names_a_live_home() -> None:
    text = CONFIG.read_text(encoding="utf-8")
    assert "~/.hermes" not in text
    assert "secrets:\n  command" not in text
