"""The Writer's tree of the agent team: the writing kernel, its rule for writes, and its configuration.

Reads the real tree under ``agents/writer/``; nothing is written. The kernel's key phrases are pinned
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

AGENT = "writer"
TREE = source_tree.team_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
KERNEL = SKILLS / "pipeline" / "SKILL.md"
KERNEL_NAME = "writer-pipeline"
SOUL = TREE / "SOUL.example.md"

# The skills the tree holds, by their place below ``skills/``: the kernel, the destination workflows (articles and
# posts that are saved as drafts, and the five script kinds) and the technics. A workflow's name is its path with
# the slash made a hyphen (``note/article`` is ``note-article``).
ARTICLE_WORKFLOWS = ("note/article", "substack/article", "zenn/article", "x/article")
SAVING_WORKFLOWS = (*ARTICLE_WORKFLOWS, "x/post")
SCRIPT_WORKFLOWS = (
    "script/narration", "script/screenplay", "script/storyboard", "script/comic", "script/slides",
)
WORKFLOWS = (*SAVING_WORKFLOWS, *SCRIPT_WORKFLOWS)
TECHNICS = (
    "article-approach", "article-assets", "script-production", "service-drafts", "x-draft-post", "x-draft-article",
    "zenn-dev",
)
SKILL_PATHS = ("pipeline", *WORKFLOWS, *(f"technic/{name}" for name in TECHNICS))
# What each saving workflow loads for its route, by the literal call it makes (the validator resolves each).
SAVE_ROUTES = {
    "note/article": ("note-access:read", "note-access:check-format", "note-access:draft", "service-drafts"),
    "substack/article": ("substack-tools:publishing", "service-drafts"),
    "zenn/article": ("zenn-dev", "service-drafts"),
    "x/article": ("x-draft-article", "service-drafts"),
    "x/post": ("x-draft-post", "service-drafts"),
}
# The browser routes: the technics that open an editor of X or Zenn.
BROWSER_ROUTES = ("x-draft-post", "x-draft-article", "zenn-dev")

CONFIG = TREE / "config.example.yaml"
LIVE_WRITER_CONFIG = source_tree.live_dir(HERMES) / AGENT / "config.example.yaml"
LIVE_ASSISTANT_CONFIG = source_tree.live_dir(HERMES) / "assistant" / "config.example.yaml"
ASSISTANT_CONFIG = source_tree.team_dir(HERMES) / "assistant" / "config.example.yaml"
HUMANIZER_MOUNT = "~/ghq/github.com/NousResearch/hermes-agent/skills/creative/humanizer"
SECRETS_HELPER = f'"$HOME/.config/hermes/scripts/profile-secrets.sh" {AGENT}'
SECRETS_HELPER_TIMEOUT_SECONDS = 60
WORKSPACES = "~/Workspaces"

# The plugins the agent enables, in the order its configuration lists them.
ENABLED_PLUGINS = (
    "note-access", "substack-tools", "substack-tools-guard", "x-tools", "x-tools-guard", "writing-tools",
    "writing-tools-guard", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "skill-topology",
    "keystow-interactive", "clarify-context", "cascade", "hermes-mobile-app-connector",
)
# The access plugins whose guard the agent enables and requires in their settings.
GUARDED_PLUGINS = ("substack-tools", "x-tools", "writing-tools")
SUBSTACK_TOOLSETS = ("account", "posts", "inbox", "publication", "drafts", "publishing", "notes")
TOOLSETS = (
    "web", "browser", "file", "vision", "x_search", "skills", "memory", "clarify", "delegation", "note_access",
    "writing-tools-text", *(f"substack-tools-{name}" for name in SUBSTACK_TOOLSETS), "x-tools-posts",
)
# What belongs to another agent's domain: the Assistant's, Engineer's and Marketer's tools and services.
FOREIGN_TOOLSETS = (
    "terminal", "cronjob", "todo", "session_search", "computer_use", "audio_analyze", "screen_listen",
    "workspace_repos", "workspace_registry", "workspace_drafts", "session_history", "stripe_access",
    "youtube_access", "characters",
)  # `characters` is the overlay's capability: the public example names no plugin of it.
FOREIGN_TOOLSET_PREFIXES = (
    "google-tools", "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools",
    "opencode-tools", "cloudflare-tools",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "stripe-access",
    "audio-analyze", "signal-tools", "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools",
    "github-tools", "git-tools", "cloudflare-tools", "google-tools", "youtube-access", "cron-manifests",
    "characters",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents")
# Browser keys that name a real profile: Writer's own is added once the person has created and signed it in,
# and a real profile with no pin would open the person's last-used one.
REAL_PROFILE_KEYS = ("use_real_profile", "real_profile_pin", "real_profile_binary")
# The layers of web search that cost nothing, and the vendors the keyless ring walk may start at.
FREE_SEARCH_LAYERS = ("searxng", "ddgs", "local", "ring")
RING_VENDORS = ("exa", "parallel", "firecrawl", "keenable")
CONFIG_PROMPT_SECTIONS = (
    "Answer shape", "Reply delivery", "Sources", "Memory", "Pipeline", "Workspaces", "Coordination", "Writing",
    "External writes",
)

KERNEL_SECTIONS = (
    "Goal", "Scope", "UserInteraction", "Pipeline", "Operations", "Units", "Voice", "StateLifecycle", "Accounts",
    "Coordination", "QualityAssurance", "Delivery", "AntiPatterns",
)

# Names of the structure the team replaces. Matched case-insensitively as plain substrings, so a longer word
# that holds one of them (a "president" holds "resident") is caught as well.
OLD_STRUCTURE_TERMS = (
    "specialist_call", "specialist-call", "specialist_session", "resident", "a2a", "writer-commissioning",
    "sessionbrief", "front door", "assistant-pipeline", "engineer-pipeline",
    # The Assistant as counterpart, its briefs, its acceptance and its rubric.
    "requester", "client reading this workflow", "draft-only", "no outbound peers", "units released",
    "your chat counterpart", "first message is the brief", "peer endpoint", "tone-gate", "article-commissioning",
    "correction ceiling", "scorecard", "second set of writing mechanics",
    # The Assistant's workflows and technics that the leaves and routes used to hand a save to.
    "plan-campaign", "account-operations", "self-review", "no substack tool", "marketer conversation",
)
# (path below the Writer's tree, term) -> why this one use is meant. Empty: the tree has none.
ALLOWED_OLD_TERMS: dict[tuple[str, str], str] = {}

# What the kernel says about a write; each phrase is read with its line breaks folded into spaces.
WRITE_RULE_PHRASES = (
    "An external write is a write to an outside service",
    "happens only in a turn the person started in a conversation with you",
    "your Bot Chat, another app chat or the CLI",
    "A browser route has no card",
    "an approval of one write never covers another",
    "In a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a cron run you make no"
    " external write",
    "the person approves it in your own chat",
    "A reply that wakes you (<Coordination>) is never a fresh approval",
    "Never use another agent's browser identity",
    "Note, Zenn and X offer no publishing tool: the person publishes those drafts",
)
# What the operating prompt says about a write.
PROMPT_WRITE_PHRASES = (
    "An external write is a write to an outside service",
    "It happens only in a turn the person started in a conversation with you",
    "your own Bot Chat, another app chat or the CLI",
    "needs the person's exact consent to the text, the images, the account and the target in that chat before the"
    " editor opens",
    "Never write externally in a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a"
    " cron run",
    "the person approves it in your own chat",
    "Asked for another domain's write, hand the request to its owner and tell the person where to approve it",
)
LOCAL_WRITE_PHRASES = (
    "The files of a job in a Group's `.agent/` directory (<StateLifecycle>) are not external writes",
    "They follow their own lifecycle and approval rules",
)
# What a teammate asking for the wording of a piece gets back, in the prompt and in the kernel.
TEAMMATE_REQUEST_PHRASES = (
    "may ask you for the wording of a piece",
    "with the text and the path of its file, and never save or publish in that turn",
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
# What a message to another agent may carry: composed by the Writer, minimal, nothing private.
HANDOFF_PRIVACY_PHRASES = (
    "It is newly written by you for that owner alone",
    "Put the limits in `constraints`",
    "what you need back in `expecting`",
    "Hand over the minimum the owner needs",
    "Never paste the person's words verbatim",
    "never carry private one-to-one content",
    "into the text, an attachment or a link",
)
# The brief and the check the Writer keeps as its own: must-pass items, evidence rules, no scores.
WRITING_PHRASES = (
    "You settle the brief yourself, with the person",
    "Ask what only the person can answer",
    "your report says what was checked and what could not be",
    "there is no second acceptance by another agent, no numeric score and no scorekeeping",
    "The person decides on the card",
    "**Purpose.**",
    "**Fidelity.**",
    "Either failure fails the piece",
    "Defects are named at their place",
    "Quote the passage or point to the section or unit",
    "**Cannot verify is not a pass.**",
    "For a text in a named person's own name",
    "report the voice as unverified",
    "`scope`: `proofread`, `wording` (default), `structure` or `rewrite`",
    "A checked result with no change is a valid proofreading result",
    "Compare real examples only when asked",
    "Keep factual sources apart from examples of expression or structure",
    "wait for the person's approval before drafting the pieces that depend on it",
    "Passing your check authorizes neither a save nor a release",
)
# What the operating prompt says of the other domains' owners and of how a message to them is composed.
PROMPT_OWNER_PHRASES = (
    "the Assistant for messages, mail, files, records, money",
    "Engineer for repositories and GitHub",
    "Marketer for strategy and the channels",
    "Researcher or Searcher for research",
    "the media agents for images, video and audio",
    "`message_agent` to the owner. It is fire-and-forget",
    "Compose every message to a teammate yourself",
    "never carry private one-to-one content",
)
# What the operating prompt says of the Writer's own check.
PROMPT_WRITING_PHRASES = (
    "Settle the brief yourself with the person",
    "Check each piece yourself before you show it",
    "its purpose, and its fidelity to the sources and to the meaning that must be kept, must pass",
    "Name a defect at its place, with the passage",
    "what was checked and what could not be",
    "There is no numeric score and no second acceptance: the person decides on the card",
    "the person publishes note, Zenn and X drafts",
    "Humanizer is used only on an explicit request",
)
# Where the kernel keeps a piece's files, and the Assistant's part of them.
WORKSPACE_PHRASES = (
    "`<Group>/.agent/<YYYYMMDD>-<job>/`",
    "`~/Workspaces/.agent/<YYYYMMDD>-<job>/` only when no single Group owns it",
    "everything under a `.agent/` directory is a draft, never canon",
    "list the Group's `.agent/` for an existing directory of the same work and continue it",
    "Never overwrite source material",
    "Promotion into canon is the Assistant's",
)
# Where the kernel sends a request of another domain, and what it declines.
UNSUPPORTED_PHRASES = (
    "chat messages and mail are written and sent by the Assistant",
    "the text of an issue or a pull request is Engineer's",
    "say plainly that Writer has no workflow for it",
)
# The package's own skills the kernel reads for a Substack release, a schedule and a Note.
PLUGIN_SKILL_CALLS = (
    'skill_view(name="writing-tools:japanese-writing")',
    'skill_view(name="substack-tools:publishing")',
    'skill_view(name="substack-tools:notes")',
)
# The skills the kernel names by their name, in backticks; none is read by a literal `skill_view` call, since
# the leaves and technics are not all in the tree yet and the validator resolves every literal call.
NAMED_SKILLS = (
    "note-article", "substack-article", "zenn-article", "x-article", "x-post", "script-narration",
    "script-screenplay", "script-storyboard", "script-comic", "script-slides", "article-approach", "article-assets",
    "script-production", "service-drafts", "x-draft-post", "x-draft-article", "zenn-dev",
)
# Words of a numeric rubric the Writer's own check must not carry.
RUBRIC_WORDS = ("at least 90", "mean of", "92", "pass mark", "corrective return")

# What every browser route (X post, X Article, Zenn) says of a teammate's turn and of the browser being the
# Writer's own; each is read with its line breaks folded into spaces.
BROWSER_PHRASES = (
    "A teammate's `message_agent` turn never saves",
    "Writer's browser is not set up yet",
    "never open or ask for another agent's browser",
    "never sign in or type credentials yourself",
)
# What each browser route says of the person's exact consent, before any editor opens.
CONSENT_PHRASES = {
    "x-draft-post": (
        "Only on request, only approved text",
        "Opening the composer can autosave, so the consent comes first",
    ),
    "x-draft-article": (
        "Exact consent, risk disclosed",
        "approved the exact text and images for this draft before you open the editor (autosave writes at once)",
    ),
    "zenn-dev": (
        "Exact consent.",
        "Opening a new editor can itself create a draft, so the consent comes first",
    ),
}
# What the X routes say of the account risk, and what every browser route keeps once the draft is saved.
X_RISK_PHRASES = ("prohibit scripting the website", "once per job", "a risk they accept")
BROWSER_PROOF_PHRASES = {
    "x-draft-post": ("Keep one composer tab as the only writer", "`save-uncertain`", "Never create a second draft"),
    "x-draft-article": ("Keep one editor tab as the only writer", "`save-uncertain`", "Never delete or repost silently"),
    "zenn-dev": ("Keep one editor tab as the only writer", "`save-uncertain`", "never create a second draft"),
}
# What a saving workflow says of a teammate's request for a piece: the text and its file, and no save.
TEAMMATE_SAVE_PHRASES = ("`message_agent`", "the path of its file", "claims and legal evidence are inputs you carry")
# What service-drafts keeps for every route.
SERVICE_DRAFT_PHRASES = (
    "approval of an outline or a local file is not consent to save",
    "never opens or asks for another agent's browser and never signs in itself",
    "In a turn another agent's `message_agent` started",
    "you save nothing",
)
PUBLISH_OPS_PHRASES = (
    "the person's approving message (not your own summary of it)",
    "Never overwrite a human edit",
    "`save-uncertain`",
    "never create a second draft to recover and never delete one as cleanup",
    "do not repeat the write",
    "An unexpected publication, send or other public effect is an incident",
    "A saved badge, typed-text screenshot, local file, guessed URL, sharing or preview link, or HTTP success alone",
)
# What each destination leaf says of its own save, and what a browser save waits for.
NOTE_SAVE_PHRASES = (
    "Preview the card with `preview=true`",
    "the card, or a standing answer the plugin skill allows for that action, is the person's consent",
    "a fresh read showing `status: draft`",
    "`edit_url`",
    "never create a second draft to recover",
    "Nothing is published",
)
SUBSTACK_SAVE_PHRASES = (
    "`substack_draft_read` `view`",
    "names the `revision` it read",
    "this job never sets it",
    "Releasing it now, scheduling it and posting a Note are separate decisions, each with its own card",
    "`substack-tools:notes`",
    "A saved draft is not a published post",
)
BROWSER_SAVE_WORKFLOWS = ("zenn/article", "x/article", "x/post")
BROWSER_SAVE_PHRASES = (
    "only after their exact consent in that chat",
    "Where Writer's browser is not set up yet",
    "never use another agent's browser",
    "stop and tell the person that it is not",
)
# The one marker contract of an X Article: what its leaf says, and how its editor technic maps the markers.
X_ARTICLE_MARKER_PHRASES = (
    "One marker contract", "`[[image:id]]`", "`[[embed:id]]`", "`[[table:id]]`", "That is the only marker form",
)
X_ARTICLE_EDITOR_PHRASES = (
    "figure markers in Writer's one form: `[[image:id]]` and `[[embed:id]]`",
    "The markers map to editor steps by ID",
    "no `[[image:` or `[[embed:` text",
)
# The checks of the acceptance that the X post leaf and the article leaves fold into themselves.
X_POST_CHECK_PHRASES = (
    "**Each unit alone.**",
    "never invent a registration URL",
    "**Separable bodies.**",
    "not ready to publish",
    "**Claims of a piece asked for by another agent.**",
    "platform and legal review stay with the asker and the person",
    "has no textual proof",
)
ARTICLE_CHECK_PHRASES = (
    "**Article.**",
    "**Approach.**",
    "**Edit.**",
    "**Analysis.**",
    "A title that outruns its evidence fails fidelity",
    "an experience with an emotion, event or lesson invented as the person's",
    "a deliberate narrative opening is not wrong merely because it is not conclusion-first",
    "is not called publication-ready while assets or editor work remain",
)
# The technics that read through the X tools, and the routes service-drafts names.
X_ROUTES = ("x-draft-post", "x-draft-article")
SERVICE_DRAFT_ROUTES = (
    "x-draft-post", "x-draft-article", "zenn-dev", "note-access:draft", "substack-tools:publishing",
)

# A sentence of a skill that has Writer press or choose a publishing control, or says it publishes or schedules,
# and holds no word of refusal. The browser routes' own sentences about these controls are refusals.
PUBLISHING_ACTS = re.compile(
    r"\b(press|presses|click|clicks|hit|tap)\b[^.;:]*\b(publish|post|reply|schedule)\b"
    r"|\byou (may |can |then |also )?(publish|schedule)\b",
    re.IGNORECASE,
)
# The start of an X handle: an ``@`` that opens a name, not one inside a word, a path or an address.
HANDLE = re.compile(r"(?<![\w@./])@[A-Za-z0-9_]{2,15}\b")

# A sentence that lets a scheduled run or a cron job do an outside write: it names the run, a write and a
# permission, and holds no word of refusal. The tree's own sentences about cron are refusals, so none may match.
# A job's directory is where a job keeps its files, not a scheduled job, and a Substack schedule is a release.
SCHEDULED_WORDS = re.compile(r"\bcron\b|\bscheduled (run|job)s?\b|\broutines?\b", re.IGNORECASE)
# Writer's own writes besides the generic ones: a note save, a Substack draft, release or Note, a draft in the browser.
WRITE_WORDS = re.compile(
    r"\b(send|sends|sent|write|writes|post|posts|publish|publishes|save|saves|release|releases|start|starts"
    r"|reply|replies|answer|answers|push|pushes|open|opens)\b",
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


def skill_name_of(workflow: str) -> str:
    """The name of a workflow skill: its place below ``skills/`` with the slash made a hyphen."""
    return workflow.replace("/", "-")


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_writer_tree_holds_the_kernel_and_its_skills() -> None:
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


def test_the_persona_names_itself_writer() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Writer —" in soul
    assert '<Role name="writer">' in soul


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert re.search(rf"^name: {KERNEL_NAME}$", text, re.MULTILINE)
    assert re.search(r"^version: 1\.0\.0$", text, re.MULTILINE)
    assert re.search(r"^    category: writing$", text, re.MULTILINE)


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
    text = KERNEL.read_text(encoding="utf-8")
    for section in ("Client", "Selection", "Tiers"):
        assert not re.search(rf"^<{section}>$", text, re.MULTILINE), section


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


def test_the_kernel_keeps_the_job_files_out_of_the_external_rule() -> None:
    text = folded(KERNEL)
    for phrase in LOCAL_WRITE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_answers_a_teammates_request_with_text_and_file_and_never_a_write() -> None:
    text = folded(KERNEL)
    for phrase in TEAMMATE_REQUEST_PHRASES:
        assert phrase in text, phrase
    assert "A request that needs a write (a save, a release, a Note, a draft in the browser)" in text
    assert "A request outside your domain: say whose it is and stop" in text


def test_the_kernel_composes_its_messages_to_other_agents_without_private_content() -> None:
    text = folded(KERNEL)
    for phrase in HANDOFF_PRIVACY_PHRASES:
        assert phrase in text, phrase
    assert "paste or link what matters" not in text


def test_the_kernel_does_not_wait_for_an_answer_in_the_dispatching_turn() -> None:
    text = folded(KERNEL)
    for stale in ("wait up to 30 minutes", "within 30 minutes", "after 30 minutes you stop waiting"):
        assert stale not in text, stale


def test_the_kernel_keeps_the_brief_and_the_check_as_the_writers_own() -> None:
    text = folded(KERNEL)
    for phrase in WRITING_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_carries_no_numeric_rubric() -> None:
    text = folded(KERNEL).lower()
    for word in RUBRIC_WORDS:
        assert word not in text, word


def test_the_kernel_keeps_the_job_files_in_the_groups_drafts() -> None:
    text = folded(KERNEL)
    for phrase in WORKSPACE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_sends_another_domains_text_to_its_owner_and_declines_a_format_with_no_leaf() -> None:
    text = folded(KERNEL)
    for phrase in UNSUPPORTED_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_names_each_leaf_and_technic_it_selects() -> None:
    text = folded(KERNEL)
    for name in NAMED_SKILLS:
        assert f"`{name}`" in text, name


def test_the_kernel_reads_a_substack_release_and_a_note_through_the_packages_own_skills() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    for call in PLUGIN_SKILL_CALLS:
        assert call in text, call


def test_the_kernel_reads_a_skill_only_by_a_name_a_plugin_holds() -> None:
    """A literal ``skill_view`` call of the kernel names a plugin skill, never a skill of the tree still to come."""
    calls = re.findall(r'skill_view\(name="([^"]*)"', KERNEL.read_text(encoding="utf-8"))
    assert calls
    assert [name for name in calls if ":" not in name] == []


def test_the_kernel_keeps_nothing_beside_its_own_file() -> None:
    assert not (KERNEL.parent / "tests").exists()


# ── the skills ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_workflow_requires_the_kernel(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert f'skill_view(name="{KERNEL_NAME}")' in text


@pytest.mark.parametrize("technic", TECHNICS)
def test_a_technic_is_a_skill_of_its_own_name(technic: str) -> None:
    text = (SKILLS / "technic" / technic / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(rf"^name: {re.escape(technic)}$", text, re.MULTILINE)


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_a_workflow_is_a_skill_named_for_its_place(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(rf"^name: {re.escape(skill_name_of(workflow))}$", text, re.MULTILINE)


def test_the_kernel_names_exactly_the_skills_the_tree_holds() -> None:
    declared = {
        match.group(1)
        for path in SKILLS.rglob("SKILL.md")
        if (match := re.search(r"^name: (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE))
    }
    assert set(NAMED_SKILLS) <= declared
    assert declared - {KERNEL_NAME} == {skill_name_of(workflow) for workflow in WORKFLOWS} | set(TECHNICS)


@pytest.mark.parametrize("workflow", ARTICLE_WORKFLOWS)
def test_an_article_workflow_loads_the_approach_and_asset_technics(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    assert 'skill_view(name="article-approach")' in text
    assert 'skill_view(name="article-assets")' in text


# ── the destination workflows and their saves ────────────────────────────────


@pytest.mark.parametrize("workflow", SAVING_WORKFLOWS)
def test_a_saving_workflow_loads_the_route_it_saves_through(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    for name in SAVE_ROUTES[workflow]:
        assert f'skill_view(name="{name}")' in text, name


@pytest.mark.parametrize("workflow", SAVING_WORKFLOWS)
def test_a_saving_workflow_holds_its_own_checks_and_its_save(workflow: str) -> None:
    text = (SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8")
    for heading in ("## Checks", "## Save"):
        assert len(re.findall(rf"^{heading}$", text, re.MULTILINE)) == 1, heading
    assert "`<QualityAssurance>`" in text
    assert "none is scored" in " ".join(text.split())


@pytest.mark.parametrize("workflow", SAVING_WORKFLOWS)
def test_a_saving_workflow_saves_nothing_in_a_teammates_turn(workflow: str) -> None:
    text = " ".join((SKILLS / workflow / "SKILL.md").read_text(encoding="utf-8").split())
    for phrase in TEAMMATE_SAVE_PHRASES:
        assert phrase in text, phrase
    assert "neither an approved outline nor a file on disk is consent to save" in text


def test_a_note_save_goes_through_the_plugins_card_and_is_read_back() -> None:
    text = folded(SKILLS / "note" / "article" / "SKILL.md")
    for phrase in NOTE_SAVE_PHRASES:
        assert phrase in text, phrase


def test_a_substack_save_is_a_draft_and_its_release_is_a_decision_of_its_own() -> None:
    text = folded(SKILLS / "substack" / "article" / "SKILL.md")
    for phrase in SUBSTACK_SAVE_PHRASES:
        assert phrase in text, phrase


@pytest.mark.parametrize("workflow", BROWSER_SAVE_WORKFLOWS)
def test_a_browser_save_waits_for_the_persons_exact_consent_and_writers_own_browser(workflow: str) -> None:
    text = folded(SKILLS / workflow / "SKILL.md")
    for phrase in BROWSER_SAVE_PHRASES:
        assert phrase in text, phrase


def test_the_x_article_marker_is_the_writers_one_contract_and_the_editor_technic_maps_it() -> None:
    leaf = folded(SKILLS / "x" / "article" / "SKILL.md")
    for phrase in X_ARTICLE_MARKER_PHRASES:
        assert phrase in leaf, phrase
    route = folded(SKILLS / "technic" / "x-draft-article" / "SKILL.md")
    for phrase in X_ARTICLE_EDITOR_PHRASES:
        assert phrase in route, phrase
    for path in (SKILLS / "x" / "article" / "SKILL.md", SKILLS / "technic" / "x-draft-article" / "SKILL.md"):
        assert "[IMAGE" not in path.read_text(encoding="utf-8"), relative(path)


def test_an_x_post_leaf_folds_the_post_checks_of_the_acceptance_it_replaces() -> None:
    text = folded(SKILLS / "x" / "post" / "SKILL.md")
    for phrase in X_POST_CHECK_PHRASES:
        assert phrase in text, phrase


@pytest.mark.parametrize("workflow", ARTICLE_WORKFLOWS)
def test_an_article_leaf_folds_the_article_checks_of_the_acceptance_it_replaces(workflow: str) -> None:
    text = folded(SKILLS / workflow / "SKILL.md")
    for phrase in ARTICLE_CHECK_PHRASES:
        assert phrase in text, phrase


# ── the technics ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("technic", BROWSER_ROUTES)
def test_a_browser_route_requires_the_exact_consent_and_writers_own_browser(technic: str) -> None:
    text = folded(SKILLS / "technic" / technic / "SKILL.md")
    for phrase in (*BROWSER_PHRASES, *CONSENT_PHRASES[technic], *BROWSER_PROOF_PHRASES[technic]):
        assert phrase in text, phrase


@pytest.mark.parametrize("technic", X_ROUTES)
def test_an_x_route_discloses_the_account_risk_and_reads_through_the_x_tools(technic: str) -> None:
    text = folded(SKILLS / "technic" / technic / "SKILL.md")
    for phrase in X_RISK_PHRASES:
        assert phrase in text, phrase
    assert 'skill_view(name="x-tools:posts")' in text
    assert "`x_post_read`" in text
    assert "never write a handle into a skill" in text


def test_zenn_dev_keeps_its_note_that_the_route_has_had_no_live_trial() -> None:
    text = folded(SKILLS / "technic" / "zenn-dev" / "SKILL.md")
    assert "The save path has no approved live trial yet" in text
    assert "web extract before the browser" in text


def test_service_drafts_keeps_the_consent_the_last_gate_and_writers_own_browser() -> None:
    text = folded(SKILLS / "technic" / "service-drafts" / "SKILL.md")
    for phrase in SERVICE_DRAFT_PHRASES:
        assert phrase in text, phrase
    for route in SERVICE_DRAFT_ROUTES:
        assert route in text, route


def test_service_drafts_keeps_the_record_the_proof_and_the_incident_rules() -> None:
    text = folded(SKILLS / "technic" / "service-drafts" / "references" / "publish-ops.md")
    for phrase in PUBLISH_OPS_PHRASES:
        assert phrase in text, phrase


# ── what no skill of the tree may carry ──────────────────────────────────────


def skill_files_of_tree() -> list[Path]:
    """The skills and the references below them, the files a skill is read from."""
    return [path for path in tree_files() if path.is_relative_to(SKILLS) and path.suffix == ".md"]


def presses_a_publishing_control(text: str) -> list[str]:
    """The sentences of ``text`` that read as having the Writer press a publishing control or publish."""
    folded_text = " ".join(text.split())
    return [
        sentence
        for sentence in SENTENCE_BREAK.split(folded_text)
        if PUBLISHING_ACTS.search(sentence) and not REFUSAL_WORDS.search(sentence)
    ]


def test_no_skill_or_reference_carries_a_numeric_rubric() -> None:
    found = [
        f"{relative(path)}: {word}"
        for path in skill_files_of_tree()
        for word in RUBRIC_WORDS
        if word in path.read_text(encoding="utf-8").lower()
    ]
    assert found == []


def test_no_skill_publishes_a_note_a_zenn_or_an_x_draft() -> None:
    found = [
        f"{relative(path)}: {sentence}"
        for path in skill_files_of_tree()
        for sentence in presses_a_publishing_control(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_the_publishing_check_reads_an_act_and_passes_a_refusal() -> None:
    assert presses_a_publishing_control("Then press Publish to finish the draft.")
    assert presses_a_publishing_control("Click Post when the text is entered.")
    assert presses_a_publishing_control("You may publish the draft once it reloads.")
    assert not presses_a_publishing_control("Never press Post, Reply, schedule, or change the audience.")
    assert not presses_a_publishing_control("The person publishes in the browser.")
    assert not presses_a_publishing_control("Stop at a saved draft: nothing is published.")


def test_no_skill_or_reference_names_a_real_x_handle() -> None:
    found = [
        f"{relative(path)}: {handle}"
        for path in skill_files_of_tree()
        for handle in HANDLE.findall(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_the_handle_check_reads_a_handle_and_passes_a_path_or_an_address() -> None:
    assert HANDLE.findall("the timeline of @someone is read")
    assert HANDLE.findall("(@someone)")
    assert not HANDLE.findall("write to name@example.com")
    assert not HANDLE.findall("https://example.com/@someone")
    assert not HANDLE.findall("a decorator `@@` or the symbol @ alone")


def grants_a_scheduled_write(text: str) -> list[str]:
    """The sentences of ``text`` that read as letting a scheduled run make an outside write."""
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
    assert grants_a_scheduled_write("A scheduled run can save the draft on note.")
    assert grants_a_scheduled_write("A cron run may release the Substack draft.")
    assert grants_a_scheduled_write("The scheduled job can post a Note on its own.")
    assert not grants_a_scheduled_write("A cron run makes no external write: it never saves.")
    assert not grants_a_scheduled_write("The person can release the draft from your own chat.")
    assert not grants_a_scheduled_write("A scheduled run reads and reports; it saves nothing.")
    assert not grants_a_scheduled_write("Scheduling a Substack release is its own card, which the person can answer.")


def test_the_validators_team_pass_reports_the_writers_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "the Writer has a configuration to check its skills against"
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


def prompt_of(config: dict) -> str:
    return " ".join(config["agent"]["system_prompt"].split())


def test_the_ownership_check_passes_the_configuration() -> None:
    sources = team.default_sources()
    errors: list[str] = []
    table = team.build_table(sources, errors)
    assert table is not None
    team.validate_agent_config(AGENT, CONFIG, table, team.plugin_ids(sources.hermes), errors)
    assert errors == []


def test_the_model_chain_is_the_live_writers() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_WRITER_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]


def test_the_agent_answers_a_voice_message_with_voice_as_the_assistant_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["tts"] == assistant["tts"]
    assert config["stt"] == assistant["stt"]


def test_web_search_is_the_live_writers_free_layers_only() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_WRITER_CONFIG)
    settings = plugin_entry(config, "cascade")["settings"]
    assert settings == plugin_entry(live, "cascade")["settings"]
    assert config["web"]["search_backend"] == "cascade"
    assert settings["search"][0] == "searxng"
    assert set(settings["search"]) | set(settings["extract"]) <= set(FREE_SEARCH_LAYERS)
    assert config["web"]["provider_tier"] == live["web"]["provider_tier"]
    (vendor, tier), = config["web"]["provider_tier"].items()
    assert vendor in RING_VENDORS
    assert tier == "free"


def test_the_skills_come_from_the_humanizer_mount_only() -> None:
    config = read_config(CONFIG)
    assert config["skills"]["external_dirs"] == [HUMANIZER_MOUNT]
    assert config["skills"]["external_dirs"] == read_config(LIVE_WRITER_CONFIG)["skills"]["external_dirs"]


def test_the_kernel_is_loaded_into_every_session() -> None:
    assert read_config(CONFIG)["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_writing_toolsets() -> None:
    config = read_config(CONFIG)
    assert config["toolsets"] == list(TOOLSETS)


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert set(config["platform_toolsets"]["cli"]) == set(config["toolsets"]) | {"no_mcp"}
    assert len(config["platform_toolsets"]["cli"]) == len(config["toolsets"]) + 1
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    assert set(config["platform_toolsets"]) == {"cli", "telegram", "discord"}


def test_the_agent_has_the_browser_but_no_terminal() -> None:
    config = read_config(CONFIG)
    assert "browser" in config["toolsets"]
    assert "terminal" not in config["toolsets"]
    assert config["terminal"]["cwd"] == WORKSPACES


def test_the_browser_names_no_real_profile() -> None:
    config = read_config(CONFIG)
    assert set(REAL_PROFILE_KEYS).isdisjoint(keys_of(config))
    assert set(REAL_PROFILE_KEYS).isdisjoint(config["browser"])


def test_the_agent_takes_part_in_bot_mode_and_keeps_the_webapp_toolsets_off() -> None:
    config = read_config(CONFIG)
    agent = config["agent"]
    assert agent["bot_mode_protocol"] is True
    assert set(DISABLED_TOOLSETS) <= set(agent["disabled_toolsets"])
    assert "hermes-mobile-app-connector" in config["plugins"]["enabled"]
    assert "mobile_device" not in config["toolsets"]


def test_a_scheduled_run_has_no_card_to_answer() -> None:
    assert read_config(CONFIG)["approvals"]["cron_mode"] == "deny"


def test_the_agent_keeps_a_memory_of_the_person_as_every_agent_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["memory"]["user_profile_enabled"] is True
    assert config["memory"]["memory_enabled"] is True
    for key in ("write_approval", "memory_char_limit", "user_char_limit"):
        assert config["memory"][key] == assistant["memory"][key]


def test_the_configuration_has_nothing_of_the_old_structure() -> None:
    config = read_config(CONFIG)
    assert keys_of(config).isdisjoint(OLD_CONFIG_KEYS)
    assert "a2a" not in config.get("platforms", {})
    assert "specialist-call" not in config["plugins"]["enabled"]


def test_the_agent_enables_exactly_the_writing_plugins() -> None:
    assert read_config(CONFIG)["plugins"]["enabled"] == list(ENABLED_PLUGINS)


@pytest.mark.parametrize("plugin", GUARDED_PLUGINS)
def test_a_writing_plugin_is_enabled_with_its_guard(plugin: str) -> None:
    config = read_config(CONFIG)
    enabled = config["plugins"]["enabled"]
    assert plugin in enabled
    assert f"{plugin}-guard" in enabled
    assert plugin_entry(config, plugin)["settings"]["require_plugins"] == [f"{plugin}-guard"]


def test_the_writer_is_the_owner_of_note() -> None:
    config = read_config(CONFIG)
    assert "note-access" in config["plugins"]["enabled"]
    assert plugin_entry(config, "note-access") == {"settings": {"owner": AGENT}}
    assert "note_access" in config["toolsets"]


def test_substack_is_the_live_assistants_entry_with_its_writes_behind_cards() -> None:
    config = read_config(CONFIG)
    entry = plugin_entry(config, "substack-tools")
    assert entry == plugin_entry(read_config(LIVE_ASSISTANT_CONFIG), "substack-tools")
    assert entry["settings"]["toolsets"] == list(SUBSTACK_TOOLSETS)
    assert entry["settings"]["upload_dirs"] == [WORKSPACES]
    assert {"grants", "unattended", "read_only"}.isdisjoint(keys_of(entry))
    assert [name for name in config["toolsets"] if name.startswith("substack-tools-")] == [
        f"substack-tools-{name}" for name in SUBSTACK_TOOLSETS
    ]


def test_x_tools_is_a_reader_of_posts_with_no_media_download() -> None:
    config = read_config(CONFIG)
    settings = plugin_entry(config, "x-tools")["settings"]
    assert settings["toolsets"] == ["posts"]
    assert settings["read_only"] is True
    assert "media" not in settings["toolsets"]
    assert {"download_dir", "grants", "unattended"}.isdisjoint(keys_of(settings))
    assert [name for name in config["toolsets"] if name.startswith("x-tools")] == ["x-tools-posts"]


def test_x_search_is_the_live_assistants() -> None:
    config = read_config(CONFIG)
    assert "x_search" in config["toolsets"]
    assert config["x_search"] == read_config(LIVE_ASSISTANT_CONFIG)["x_search"]


def test_writing_tools_is_a_reader_as_the_live_writers() -> None:
    config = read_config(CONFIG)
    assert plugin_entry(config, "writing-tools") == plugin_entry(read_config(LIVE_WRITER_CONFIG), "writing-tools")
    settings = plugin_entry(config, "writing-tools")["settings"]
    assert settings["toolsets"] == ["text"]
    assert settings["read_only"] is True


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert "screen_listen" not in config
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])
    assert {key.rsplit("/", 1)[-1] for key in config["plugins"]["entries"]}.isdisjoint(FOREIGN_PLUGINS)


def test_the_secrets_helper_is_the_writers_own_and_the_only_path_into_the_live_checkout() -> None:
    """The staging installer points this one path at the tree in use; no other path may reach a live home."""
    text = CONFIG.read_text(encoding="utf-8")
    secrets = read_config(CONFIG)["secrets"]["command"]
    assert secrets == {
        "enabled": True, "command": SECRETS_HELPER, "helper_timeout_seconds": SECRETS_HELPER_TIMEOUT_SECONDS,
    }
    assert [line for line in text.splitlines() if ".config/hermes" in line] == [f"    command: '{SECRETS_HELPER}'"]


def test_no_path_of_the_configuration_names_a_live_home() -> None:
    assert "~/.hermes" not in CONFIG.read_text(encoding="utf-8")


# ── the operating prompt ─────────────────────────────────────────────────────


def test_the_prompt_has_the_sections_of_the_operating_contract_in_order() -> None:
    prompt = read_config(CONFIG)["agent"]["system_prompt"]
    assert "## Operating contract — writer" in prompt
    headings = re.findall(r"^### (.+)$", prompt, re.MULTILINE)
    assert headings == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_loads_the_kernel_and_names_its_domain() -> None:
    prompt = prompt_of(read_config(CONFIG))
    assert f"The `{KERNEL_NAME}` kernel is loaded into every session and governs every request" in prompt
    assert "Substack publishing, scheduling and Notes" in prompt
    assert "articles, posts and scripts; note, Substack, Zenn and X drafts" in prompt
    assert "reload it with skill_view" in prompt


def test_the_prompt_lets_a_write_run_only_in_a_turn_the_person_started() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_WRITE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_with_text_and_file_and_never_a_write() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in TEAMMATE_REQUEST_PHRASES:
        assert phrase in prompt, phrase
    assert "A message you receive from a teammate is answered as that turn's final response" in prompt


def test_the_prompt_keeps_the_pieces_files_in_the_groups_drafts() -> None:
    prompt = prompt_of(read_config(CONFIG))
    assert "`.agent/<YYYYMMDD>-<job>/`" in prompt
    assert "`~/Workspaces/.agent/`" in prompt
    assert "everything under a `.agent/` directory is a draft, never canon" in prompt
    assert "The promotion of a draft into canon is the Assistant's: ask it with `message_agent`" in prompt


def test_the_prompt_sends_each_domain_to_its_owner_and_composes_its_messages() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_OWNER_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_has_the_writers_own_check_with_no_score() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_WRITING_PHRASES:
        assert phrase in prompt, phrase
    for word in RUBRIC_WORDS:
        assert word not in prompt.lower(), word
