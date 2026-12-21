"""The Marketer's tree of the agent team: the marketing kernel, its rule for writes, and its configuration.

Reads the real tree under ``agents/marketer/``; nothing is written. The kernel's key phrases are pinned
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

AGENT = "marketer"
TREE = source_tree.team_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
KERNEL = SKILLS / "pipeline" / "SKILL.md"
BROWSING = SKILLS / "pipeline" / "references" / "browsing.md"
STATE = SKILLS / "pipeline" / "references" / "state.md"
LEASE = SKILLS / "pipeline" / "scripts" / "browser-lease.py"
KERNEL_NAME = "marketer-pipeline"
SOUL = TREE / "SOUL.example.md"

# The skills the tree holds, by their place below ``skills/``. The kernel alone is built; the workflows and
# technics of the marketing domain are added to these lists as they land.
WORKFLOWS: tuple[str, ...] = ()
TECHNICS: tuple[str, ...] = ()
SKILL_PATHS = ("pipeline", *WORKFLOWS, *(f"technic/{name}" for name in TECHNICS))

CONFIG = TREE / "config.example.yaml"
LIVE_MARKETER_CONFIG = source_tree.live_dir(HERMES) / AGENT / "config.example.yaml"
LIVE_MARKETER_LEASE = source_tree.live_dir(HERMES) / AGENT / "skills" / "pipeline" / "scripts" / "browser-lease.py"
LIVE_ASSISTANT_CONFIG = source_tree.live_dir(HERMES) / "assistant" / "config.example.yaml"
ASSISTANT_CONFIG = source_tree.team_dir(HERMES) / "assistant" / "config.example.yaml"
ENGINEER_CONFIG = source_tree.team_dir(HERMES) / "engineer" / "config.example.yaml"
WRITER_CONFIG = source_tree.team_dir(HERMES) / "writer" / "config.example.yaml"
SECRETS_HELPER = f'"$HOME/.config/hermes/scripts/profile-secrets.sh" {AGENT}'
SECRETS_HELPER_TIMEOUT_SECONDS = 60
WORKSPACES = "~/Workspaces"
X_DOWNLOAD_DIR = "~/Workspaces/.inbox/x"
TOOL_TIMEOUT_SECONDS = 960
# The `sequential_call` timeout of the structure the team drops; none may appear in the configuration.
OLD_SEQUENTIAL_CALL_TIMEOUT = "5460"
GUARDED_PLUGIN_LANGUAGE = "ja"
GRANT_KEYS = ("grants", "unattended")

# The plugins the agent enables, in the order its configuration lists them.
ENABLED_PLUGINS = (
    "note-access", "youtube-access", "stripe-access", "x-tools", "x-tools-guard", "substack-tools",
    "substack-tools-guard", "google-tools", "google-tools-guard",
    "cloudflare-tools", "cloudflare-tools-guard", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback",
    "skill-topology", "keystow-interactive", "clarify-context", "cascade", "cron-manifests",
    "hermes-mobile-app-connector",
)
# The access plugins whose guard the agent enables and requires in their settings.
GUARDED_PLUGINS = ("x-tools", "substack-tools", "google-tools", "cloudflare-tools")
X_TOOLSETS = ("account", "posts", "users", "lists", "communities", "trends", "media")
SUBSTACK_TOOLSETS = ("account", "posts", "inbox", "publication", "drafts")
GOOGLE_TOOLSETS = ("account", "youtube")
CLOUDFLARE_TOOLSETS = (
    "account", "zones", "dns", "rules", "analytics", "workers", "pages", "storage", "tunnels", "email", "queues",
    "hyperdrive", "vectorize", "turnstile", "access", "registrar",
)
# The wallet and Hyperliquid reads are the overlay's: the private table names their owner, every plugin that
# enables one needs `settings.owner` naming it, and a tracked example cannot. The overlay's configuration adds them.
OVERLAY_READS = ("evm-access", "solana-access", "hyperliquid-access")
TOOLSETS = (
    "web", "browser", "terminal", "file", "vision", "x_search", "skills", "memory", "clarify", "delegation",
    "cronjob", "note_access", "youtube_access", "stripe_access",
    *(f"x-tools-{name}" for name in X_TOOLSETS),
    *(f"substack-tools-{name}" for name in SUBSTACK_TOOLSETS),
    *(f"google-tools-{name}" for name in GOOGLE_TOOLSETS),
    *(f"cloudflare-tools-{name}" for name in CLOUDFLARE_TOOLSETS),
)
# What belongs to another agent's domain: the Assistant's, Engineer's, Writer's and the media agents' tools.
FOREIGN_TOOLSETS = (
    "todo", "session_search", "computer_use", "audio_analyze", "screen_listen", "workspace_repos",
    "workspace_registry", "workspace_drafts", "session_history", "characters", "specialist", "connections",
    "image_gen", "video_gen", "writing-tools-text", "substack-tools-publishing", "substack-tools-notes",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "image_gen", "video_gen",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen",
    "audio-analyze", "signal-tools", "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools",
    "github-tools", "git-tools", "writing-tools", "writing-tools-guard", "characters", "specialist-call",
    "image-fallback", "video-fallback", "music-gen", "sfx-gen", "character-voice",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents")
# Browser keys that name a real profile: Marketer's own is added in the switch pull requests, with its identity.
REAL_PROFILE_KEYS = ("use_real_profile", "real_profile_pin", "real_profile_binary")
# The layers of web search that cost nothing, and the vendors the keyless ring walk may start at.
FREE_SEARCH_LAYERS = ("searxng", "ddgs", "local", "ring")
RING_VENDORS = ("exa", "parallel", "firecrawl", "keenable")
CONFIG_PROMPT_SECTIONS = (
    "Answer shape", "Reply delivery", "Sources", "Memory", "Pipeline", "Workspaces", "Coordination", "Marketing",
    "External writes",
)

KERNEL_SECTIONS = (
    "Goal", "Scope", "UserInteraction", "Pipeline", "Plan", "Campaign", "Review", "Analyze", "Operate", "WatchRun",
    "StateLifecycle", "Coordination", "Browser", "ExternalWrites", "QualityAssurance", "Delivery", "AntiPatterns",
)
OLD_KERNEL_SECTIONS = ("Client", "Workflows", "Boundaries", "Selection", "Tiers")
KERNEL_MODES = ("Plan", "Review", "Analyze", "Operate")
# Operating policy words the persona must not carry.
PERSONA_POLICY_WORDS = ("message_agent", "skill_view", "clarify", "lease")
# Phrases the kernel must not carry: a wait for the answer inside the dispatching turn, a second acceptance.
STALE_WAIT_PHRASES = ("wait up to 30 minutes", "within 30 minutes", "after 30 minutes you stop waiting")
SECOND_ACCEPTANCE_PHRASES = ("accept the piece", "accepts the piece", "second acceptance of the piece")
ACCESS_TOOLSETS = ("youtube_access", "note_access", "stripe_access")
# The memory settings the agent shares with the Assistant's.
SHARED_MEMORY_KEYS = ("write_approval", "memory_char_limit", "user_char_limit")

# Names of the structure the team replaces. Matched case-insensitively as plain substrings, so a longer word
# that holds one of them (a "president" holds "resident") is caught as well.
OLD_STRUCTURE_TERMS = (
    "specialist_call", "specialist-call", "specialist_session", "resident", "a2a", "assistant-pipeline",
    "writer-commissioning", "marketing-commissioning", "creative-commissioning", "engineer-pipeline",
    "sessionbrief", "front door", 'kind="work"', 'kind="inquiry"', "read-only toward every service",
    "advisor, not an operator", "the client", "your client", "its client", "conversation handle",
    "browser-relaunch", "never commissions writer",
)
# (path below the Marketer's tree, term) -> why this one use is meant. Empty: the tree has none.
ALLOWED_OLD_TERMS: dict[tuple[str, str], str] = {}

# What the kernel says about a write; each phrase is read with its line breaks folded into spaces.
WRITE_RULE_PHRASES = (
    "The YouTube channel is the one service you write to",
    "Every write happens only in a turn the person started in a conversation with you",
    "your Bot Chat, another app chat or the CLI",
    "That route has no card",
    "an approval of one change never covers another",
    "In a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a cron run you make no"
    " write, even where a card could appear",
    "the person approves it in your own chat",
    "A reply that wakes you is never a fresh approval",
    "never open, attach to or ask for another agent's browser or tab",
    "X, note, Substack and Zenn are read, and their drafts and posts are Writer's",
    "Stripe and Cloudflare are read",
)
# What the operating prompt says about a write.
PROMPT_WRITE_PHRASES = (
    "The YouTube channel is the one service you write to",
    "goes through the google-tools YouTube tools, behind the package's card",
    "`youtube-access:configure-studio` in your own browser: one setting per clear yes from the person in your chat,"
    " read back after; that route has no card",
    "Every write happens only in a turn the person started in a conversation with you (your own Bot Chat, another"
    " app chat or the CLI)",
    "Never write in a turn another agent's `message_agent` started, a group-chat turn, a Kanban run or a cron run",
    "the person approves it in your own chat",
    "No other service is written: X, note, Substack and Zenn are read, and their drafts and posts are Writer's;"
    " Stripe and Cloudflare are read",
    "Asked for another domain's write, hand the request to its owner and tell the person where to approve it",
    "hold the lease helper's lease on every navigation",
)
LOCAL_WRITE_PHRASES = (
    "The files of a job in a Group's `.agent/` directory (<StateLifecycle>) are not external writes",
    "They follow their own lifecycle and approval rules",
)
# What a teammate asking gets back, in the prompt and in the kernel: findings, never a write.
TEAMMATE_REQUEST_PHRASES = (
    "A message you receive from a teammate is answered as that turn's final response, with no write in that turn",
)
KERNEL_TEAMMATE_PHRASES = (
    "A message from a teammate is answered as this turn's final response, never with `message_agent`",
    "answer with the findings or the proposed scope",
    "A request that needs a write (a change on the channel): say what you would do, with the exact change, and that"
    " the person approves it in your own chat; make no write in that turn",
    "A request outside your domain: say whose it is and stop",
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
    "A cron run asks no agent",
)
# What a message to another agent may carry: composed by the Marketer, minimal, nothing private.
HANDOFF_PRIVACY_PHRASES = (
    "It is newly written by you for that owner alone",
    "Put the limits in `constraints`",
    "what you need back in `expecting`",
    "Hand over the minimum the owner needs",
    "Never paste the person's words verbatim",
    "never carry private one-to-one content",
    "into the text, an attachment or a link",
)
# What the kernel keeps for a campaign: its intake, its commissions to Writer and the media agents, its fit check.
CAMPAIGN_PHRASES = (
    "the goal and the decision it serves",
    "the context, and the evidence already in hand",
    "the priorities and non-goals",
    "the constraints (time, budget, channels, voice the person decided)",
    "the existing record, which you reuse in place",
    "An offer or an audience that is not settled goes to `plan-discovery` first",
    "One request per owner and piece",
    "Writer for every piece's wording",
    "a media agent for each image, video or audio asset",
    "Carry the decided claims with their evidence",
    "A required claim the evidence does not support blocks that piece",
    "An optional proof slot with no evidence stays empty and is never filled by eloquence",
    "Carry the positioning terms",
    "Name the receipt you expect",
    "from Writer, the text and the path of its file",
    "from a media agent, the paths and the owner's own checks",
    "Dependent work waits for the reply",
    "Check what comes back for campaign fit only",
    "the claims, the terms, the audience, the destination",
    "A defect goes back to the same owner as one itemized new message",
    "never shorten, patch or re-word the piece yourself",
    "Saving a draft is Writer's",
    "in the person's turn with Writer. Tell the person where to approve it",
)
# The Operate procedure: read, show, card, one yes per Studio setting, read back, no blind retry, private upload.
OPERATE_PHRASES = (
    "Read the current state first",
    "Show the exact change",
    "before → after in full",
    "An API change goes behind the package's card",
    "A Studio-only setting is one setting per clear yes",
    "never batch several settings behind one yes",
    "That route has no card: the yes you asked for is the only gate",
    "Read it back and report what is live now",
    "An uncertain outcome is read back, never retried blindly",
    "An upload starts private",
    "on the card of `google_youtube_privacy_set` itself",
    "Say nothing is changed until the read-back shows it",
)
# The X ranking watch's run: report to the Inbox, name the change, give Engineer a request, do nothing else.
WATCH_PHRASES = (
    "The X ranking watch is a cron run in your home",
    "its report lands in your Inbox",
    "say which ranking value changed, and from what to what",
    "say what that changes in your X advice",
    "give a request the person can paste into Engineer's chat to update the `x-ranking` technic and its baseline",
    "It starts nothing, asks no agent and writes nothing",
)
# What the kernel keeps of the evidence discipline and of the check of a piece another agent returned.
QUALITY_PHRASES = (
    "Facts, metrics and testimonials need traceable evidence",
    "Missing facts remain unknown; hypotheses remain labeled",
    "An unavailable measurement is not zero",
    "Check each proposal with the `strategy-check` technic before you offer it",
    "Cannot verify is not a pass",
    "There is no numeric score and no second acceptance",
    "A piece another agent returned",
    "is checked only for fit with the campaign or the question",
    "you neither repeat that nor accept it a second time",
    "Passing your check authorizes neither a save nor a change on the channel",
)
# The Browser section: the lease, the Marketer's own browser, the person's sign-in, an incident.
BROWSER_KERNEL_PHRASES = (
    "Hold the lease on every navigation, public pages included",
    "`pipeline/scripts/browser-lease.py`",
    "never steal a lease or wait it out",
    "It is your own browser only",
    "A sign-in challenge (a login, a CAPTCHA, a two-step check) goes to the person",
    "never type credentials or bypass it",
    "An unexpected state change on a service is an incident: stop with the lease held",
)
# What the operating prompt says of the other domains' owners and of how a message to them is composed.
PROMPT_OWNER_PHRASES = (
    "Writer for the wording of every piece (articles, posts, scripts)",
    "the media agents for images, video and audio",
    "Researcher or Searcher for evidence",
    "Engineer for repositories and GitHub (an update of your own X ranking technic included)",
    "the Assistant for messages, mail, files, records, money",
    "`message_agent` to the owner. It is fire-and-forget",
    "Compose every message to a teammate yourself",
    "never carry private one-to-one content",
)
# What the operating prompt says of the Marketer's own work.
PROMPT_MARKETING_PHRASES = (
    "Separate evidence, hypothesis and unknown, and never fabricate demand, evidence or metrics",
    "The person decides commitments: offers, prices, spend and what ships",
    "An approval chooses a proposal; it does not validate demand, approve spend or authorize an upload",
    "what comes back is checked against the campaign only (claims, terms, audience, destination)",
    "with no second acceptance",
    "Saving a draft is Writer's, in the person's turn with Writer",
    "you tell the person where to approve it",
)
# Where the kernel keeps a job's files, and the Assistant's part of them.
WORKSPACE_PHRASES = (
    "`<Group>/.agent/<YYYYMMDD>-<job>/`",
    "`~/Workspaces/.agent/<YYYYMMDD>-<job>/` only when no single Group owns it",
    "everything under a `.agent/` directory is a draft, never canon",
    "list the Group's `.agent/` for a record of the same work and reuse it in place",
    "Never overwrite source material",
    "Promotion into canon is the Assistant's",
)
# Where the kernel sends a request of another domain, and what it declines.
UNSUPPORTED_PHRASES = (
    "the wording of every piece (article, post, script) is Writer's",
    "images, video and audio belong to the media agents",
    "repositories and GitHub are Engineer's",
    "messages, mail, files, records and money are the Assistant's",
)
# The package's own skills the kernel reads for a channel change and a Studio setting.
PLUGIN_SKILL_CALLS = (
    'skill_view(name="google-tools:youtube")',
    'skill_view(name="youtube-access:configure-studio")',
)
# The skills the kernel names by their name, in backticks; none is read by a literal `skill_view` call, since
# the workflows and technics are not all in the tree yet and the validator resolves every literal call.
NAMED_SKILLS = (
    "plan-discovery", "plan-positioning", "plan-offer", "plan-channels", "plan-campaign", "review-strategy",
    "review-content", "analyze-outcomes", "operate-youtube", "strategy-check", "x-ranking", "x-channel",
    "note-channel", "substack-channel", "zenn-channel",
)
# Words of a numeric rubric the Marketer's own check must not carry.
RUBRIC_WORDS = ("at least 90", "mean of", "pass mark", "corrective return")

# What the references say; each is read with its line breaks folded into spaces.
BROWSING_PHRASES = (
    "makes the Studio-only channel changes `youtube-access:configure-studio` describes",
    "Never open or ask for another agent's browser or tab",
    "never type credentials or bypass the check yourself",
    "All navigation, including public pages, holds the profile-wide lease",
    "Exit 3 means another job holds the lease",
    "exit 5 means untrusted state",
    "No timeout-based stealing",
    "one setting per clear yes in that chat, read back after",
    "never click post, publish, schedule, send, reply, quote, repost, like, follow, subscribe, comment, react or DM",
    "is an incident: stop, keep the lease",
    "browser-lease.py",
)
STATE_PHRASES = (
    "`.agent/<YYYYMMDD>-<job>/`",
    "continue it in place: one job, one record, never a second",
    "never overwrite source material",
    "Promotion into canon",
    "is the Assistant's",
    "Writer keeps its own save receipts",
    "The briefs you sent to Writer and the media agents",
    "the artifacts that came back",
    "the verified draft or channel state",
    "They authorize nothing now",
)

# A sentence of a skill that has the Marketer press or choose a posting control, or says it publishes or
# schedules, and holds no word of refusal. The browsing reference's own sentences about these controls are refusals.
PUBLISHING_ACTS = re.compile(
    r"\b(press|presses|click|clicks|hit|tap)\b[^.;:]*\b(publish|post|reply|schedule)\b"
    r"|\byou (may |can |then |also )?(publish|schedule)\b",
    re.IGNORECASE,
)
# The start of an X handle: an ``@`` that opens a name, not one inside a word, a path or an address.
HANDLE = re.compile(r"(?<![\w@./])@[A-Za-z0-9_]{2,15}\b")

# A sentence that lets a scheduled run or a cron job do an outside write: it names the run, a write and a
# permission, and holds no word of refusal. The tree's own sentences about cron are refusals, so none may match.
# A job's directory is where a job keeps its files, not a scheduled job.
SCHEDULED_WORDS = re.compile(r"\bcron\b|\bscheduled (run|job)s?\b|\broutines?\b", re.IGNORECASE)
WRITE_WORDS = re.compile(
    r"\b(send|sends|sent|write|writes|post|posts|publish|publishes|save|saves|release|releases|start|starts"
    r"|reply|replies|answer|answers|push|pushes|open|opens|change|changes|edit|edits|upload|uploads|update|updates)\b",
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


def test_the_marketer_tree_holds_the_kernel_and_its_skills() -> None:
    assert KERNEL.is_file()
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(SKILL_PATHS)


def test_the_kernel_carries_its_references_and_its_lease_helper() -> None:
    for path in (BROWSING, STATE, LEASE):
        assert path.is_file(), path
    assert sorted(relative(path) for path in KERNEL.parent.rglob("*") if path.is_file()) == [
        "skills/pipeline/SKILL.md",
        "skills/pipeline/references/browsing.md",
        "skills/pipeline/references/state.md",
        "skills/pipeline/scripts/browser-lease.py",
    ]


def test_the_lease_helper_is_the_live_one_and_resolves_the_marketer_home() -> None:
    assert LEASE.read_bytes() == LIVE_MARKETER_LEASE.read_bytes()
    assert 'home.name != "marketer" or home.parent.name != "profiles"' in LEASE.read_text(encoding="utf-8")


def test_the_tree_holds_a_configuration_and_a_persona_example() -> None:
    assert CONFIG.is_file()
    assert SOUL.is_file()


def test_the_persona_names_itself_marketer() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Marketer —" in soul
    assert '<Role name="marketer">' in soul
    assert "advisor, not an operator" not in soul.lower()


def test_the_persona_is_a_frank_strategist_and_carries_no_operating_policy() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "frank strategist" in soul
    assert "Say plainly when a piece should not ship" in soul
    assert "Evidence over instinct: separate what was observed from what you suspect" in soul
    for policy in PERSONA_POLICY_WORDS:
        assert policy not in soul, policy


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert re.search(rf"^name: {KERNEL_NAME}$", text, re.MULTILINE)
    assert re.search(r"^version: 1\.0\.0$", text, re.MULTILINE)
    assert re.search(r"^    category: marketing$", text, re.MULTILINE)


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
    for section in OLD_KERNEL_SECTIONS:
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


def test_the_kernel_answers_a_teammates_request_with_findings_and_never_a_write() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_TEAMMATE_PHRASES:
        assert phrase in text, phrase
    assert "You return findings or a proposed scope, never a change on the channel" in text


def test_the_kernel_composes_its_messages_to_other_agents_without_private_content() -> None:
    text = folded(KERNEL)
    for phrase in HANDOFF_PRIVACY_PHRASES:
        assert phrase in text, phrase
    assert "paste or link what matters" not in text


def test_the_kernel_does_not_wait_for_an_answer_in_the_dispatching_turn() -> None:
    text = folded(KERNEL)
    for stale in STALE_WAIT_PHRASES:
        assert stale not in text, stale


def test_a_campaign_commissions_writer_and_the_media_agents_and_checks_fit_only() -> None:
    text = folded(KERNEL)
    for phrase in CAMPAIGN_PHRASES:
        assert phrase in text, phrase
    assert "<Campaign>" in text and "`plan-campaign`" in text
    for second_acceptance in SECOND_ACCEPTANCE_PHRASES:
        assert second_acceptance not in text, second_acceptance


def test_a_youtube_api_write_is_behind_the_card_and_a_studio_setting_takes_one_yes_each() -> None:
    text = folded(KERNEL)
    for phrase in OPERATE_PHRASES:
        assert phrase in text, phrase


def test_the_watch_run_starts_nothing_and_gives_a_request_for_engineer() -> None:
    text = folded(KERNEL)
    for phrase in WATCH_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_the_evidence_discipline_and_checks_a_returned_piece_for_fit_only() -> None:
    text = folded(KERNEL)
    for phrase in QUALITY_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_carries_no_numeric_rubric() -> None:
    text = folded(KERNEL).lower()
    for word in RUBRIC_WORDS:
        assert word not in text, word


def test_the_kernel_keeps_the_job_files_in_the_groups_drafts() -> None:
    text = folded(KERNEL)
    for phrase in WORKSPACE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_sends_another_domains_work_to_its_owner() -> None:
    text = folded(KERNEL)
    for phrase in UNSUPPORTED_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_the_browser_to_its_own_lease_and_its_own_profile() -> None:
    text = folded(KERNEL)
    for phrase in BROWSER_KERNEL_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_lists_each_mode_workflow_and_technic_by_name() -> None:
    text = folded(KERNEL)
    for name in NAMED_SKILLS:
        assert f"`{name}`" in text, name
    for mode in KERNEL_MODES:
        assert re.search(rf"\| {mode} \|", text), mode


def test_the_kernel_reads_a_channel_change_and_a_studio_setting_through_the_packages_own_skills() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    for call in PLUGIN_SKILL_CALLS:
        assert call in text, call


def test_the_kernel_reads_a_skill_only_by_a_name_a_plugin_holds() -> None:
    """A literal ``skill_view`` call of the kernel names a plugin skill, never a skill of the tree still to come."""
    calls = re.findall(r'skill_view\(name="([^"]*)"', KERNEL.read_text(encoding="utf-8"))
    assert calls
    assert [name for name in calls if ":" not in name] == []


def test_the_kernel_keeps_nothing_beside_its_own_files() -> None:
    assert not (KERNEL.parent / "tests").exists()


# ── the references ───────────────────────────────────────────────────────────


def test_the_browsing_reference_is_the_agents_own_browser_with_the_lease_and_the_studio_route() -> None:
    text = folded(BROWSING)
    for phrase in BROWSING_PHRASES:
        assert phrase in text, phrase


def test_the_state_reference_keeps_the_record_in_the_groups_drafts_with_the_briefs_and_what_came_back() -> None:
    text = folded(STATE)
    for phrase in STATE_PHRASES:
        assert phrase in text, phrase
    assert "execut" not in text.lower()


# ── what no skill of the tree may carry ──────────────────────────────────────


def skill_files_of_tree() -> list[Path]:
    """The skills and the references below them, the files a skill is read from."""
    return [path for path in tree_files() if path.is_relative_to(SKILLS) and path.suffix == ".md"]


def presses_a_publishing_control(text: str) -> list[str]:
    """The sentences of ``text`` that read as having the Marketer press a posting control or publish."""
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


def test_no_skill_presses_a_posting_control_or_publishes() -> None:
    found = [
        f"{relative(path)}: {sentence}"
        for path in skill_files_of_tree()
        for sentence in presses_a_publishing_control(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_the_publishing_check_reads_an_act_and_passes_a_refusal() -> None:
    assert presses_a_publishing_control("Then press Publish to finish the draft.")
    assert presses_a_publishing_control("Click Post when the text is entered.")
    assert presses_a_publishing_control("You may publish the video once it reloads.")
    assert not presses_a_publishing_control("Never press Post, Reply, schedule, or change the audience.")
    assert not presses_a_publishing_control("The person publishes in the browser.")
    assert not presses_a_publishing_control("An upload starts private: nothing is published.")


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
    assert grants_a_scheduled_write("A scheduled run can change the playlist on the channel.")
    assert grants_a_scheduled_write("A cron run may post on X.")
    assert grants_a_scheduled_write("The scheduled job can reply to a comment on its own.")
    assert not grants_a_scheduled_write("A cron run makes no external write: it never saves.")
    assert not grants_a_scheduled_write("The person can approve the change from your own chat.")
    assert not grants_a_scheduled_write("A scheduled run reads and reports; it changes nothing.")
    assert not grants_a_scheduled_write("It starts nothing, asks no agent and writes nothing.")


def test_the_validators_team_pass_reports_the_marketers_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "the Marketer has a configuration to check its skills against"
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


def test_the_model_chain_is_the_live_marketers() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_MARKETER_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]


def test_the_agent_answers_a_voice_message_with_voice_as_the_assistant_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["tts"] == assistant["tts"]
    assert config["stt"] == assistant["stt"]


def test_web_search_is_the_live_marketers_free_layers_only() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_MARKETER_CONFIG)
    settings = plugin_entry(config, "cascade")["settings"]
    assert settings == plugin_entry(live, "cascade")["settings"]
    assert config["web"]["search_backend"] == "cascade"
    assert settings["search"][0] == "searxng"
    assert set(settings["search"]) | set(settings["extract"]) <= set(FREE_SEARCH_LAYERS)
    assert config["web"]["provider_tier"] == live["web"]["provider_tier"]
    (vendor, tier), = config["web"]["provider_tier"].items()
    assert vendor in RING_VENDORS
    assert tier == "free"


def test_x_search_is_the_live_marketers() -> None:
    config = read_config(CONFIG)
    assert "x_search" in config["toolsets"]
    assert config["x_search"] == read_config(LIVE_MARKETER_CONFIG)["x_search"]


def test_no_skill_mount_comes_with_the_example_and_no_skill_is_disabled() -> None:
    config = read_config(CONFIG)
    assert config["skills"]["external_dirs"] == []
    assert config["skills"]["disabled"] == []


def test_the_kernel_is_loaded_into_every_session() -> None:
    assert read_config(CONFIG)["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_marketing_toolsets() -> None:
    config = read_config(CONFIG)
    assert config["toolsets"] == list(TOOLSETS)


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert set(config["platform_toolsets"]["cli"]) == set(config["toolsets"]) | {"no_mcp"}
    assert len(config["platform_toolsets"]["cli"]) == len(config["toolsets"]) + 1
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    assert set(config["platform_toolsets"]) == {"cli", "telegram", "discord"}


def test_the_agent_has_the_browser_and_the_terminal_the_lease_helper_needs() -> None:
    config = read_config(CONFIG)
    assert "browser" in config["toolsets"]
    assert "terminal" in config["toolsets"]
    assert config["terminal"]["cwd"] == WORKSPACES


def test_the_browser_names_no_real_profile_and_no_endpoint() -> None:
    config = read_config(CONFIG)
    assert set(REAL_PROFILE_KEYS).isdisjoint(keys_of(config))
    assert set(REAL_PROFILE_KEYS).isdisjoint(config["browser"])
    assert config["browser"]["cdp_url"] == ""


def test_the_agent_takes_part_in_bot_mode_and_keeps_the_webapp_toolsets_off() -> None:
    config = read_config(CONFIG)
    agent = config["agent"]
    assert agent["bot_mode_protocol"] is True
    assert set(DISABLED_TOOLSETS) <= set(agent["disabled_toolsets"])
    assert "hermes-mobile-app-connector" in config["plugins"]["enabled"]
    assert "mobile_device" not in config["toolsets"]


def test_a_scheduled_run_has_no_card_to_answer() -> None:
    assert read_config(CONFIG)["approvals"]["cron_mode"] == "deny"


def test_the_agent_manages_its_own_routines_as_engineer_does() -> None:
    config, engineer = read_config(CONFIG), read_config(ENGINEER_CONFIG)
    assert "cronjob" in config["toolsets"]
    assert "cronjob" in config["platform_toolsets"]["cli"]
    assert "cron-manifests" in config["plugins"]["enabled"]
    assert plugin_entry(config, "cron-manifests") == plugin_entry(engineer, "cron-manifests")
    assert config["cron"] == engineer["cron"]
    assert config["approvals"] == engineer["approvals"]


def test_the_timeouts_and_the_session_grace_are_the_writers() -> None:
    config, writer = read_config(CONFIG), read_config(WRITER_CONFIG)
    assert config["timeouts"] == writer["timeouts"] == {
        "tools": {"sequential_call": TOOL_TIMEOUT_SECONDS, "concurrent_batch": TOOL_TIMEOUT_SECONDS}
    }
    assert config["sessions"]["orphan_end_grace_s"] == writer["sessions"]["orphan_end_grace_s"]


def test_the_agent_keeps_a_memory_of_the_person_as_every_agent_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["memory"]["user_profile_enabled"] is True
    assert config["memory"]["memory_enabled"] is True
    for key in SHARED_MEMORY_KEYS:
        assert config["memory"][key] == assistant["memory"][key]


def test_the_configuration_has_nothing_of_the_old_structure() -> None:
    config = read_config(CONFIG)
    assert keys_of(config).isdisjoint(OLD_CONFIG_KEYS)
    assert "a2a" not in config.get("platforms", {})
    assert "specialist-call" not in config["plugins"]["enabled"]
    assert OLD_SEQUENTIAL_CALL_TIMEOUT not in CONFIG.read_text(encoding="utf-8")


def test_the_agent_enables_exactly_the_marketing_plugins() -> None:
    assert read_config(CONFIG)["plugins"]["enabled"] == list(ENABLED_PLUGINS)


def test_the_public_example_leaves_the_overlays_wallet_reads_to_the_overlay() -> None:
    config = read_config(CONFIG)
    assert set(OVERLAY_READS).isdisjoint(config["plugins"]["enabled"])
    assert not {name.replace("-", "_") for name in OVERLAY_READS} & set(config["toolsets"])


@pytest.mark.parametrize("plugin", GUARDED_PLUGINS)
def test_an_access_plugin_is_enabled_with_its_guard(plugin: str) -> None:
    config = read_config(CONFIG)
    enabled = config["plugins"]["enabled"]
    assert plugin in enabled
    assert f"{plugin}-guard" in enabled
    assert plugin_entry(config, plugin)["settings"]["require_plugins"] == [f"{plugin}-guard"]
    assert plugin_entry(config, plugin)["settings"]["language"] == GUARDED_PLUGIN_LANGUAGE


def test_youtube_access_is_the_marketers_and_note_and_stripe_belong_to_their_owners() -> None:
    config = read_config(CONFIG)
    assert plugin_entry(config, "youtube-access") == {"settings": {"owner": AGENT}}
    assert plugin_entry(config, "note-access") == {"settings": {"owner": "writer"}}
    assert plugin_entry(config, "stripe-access") == {"settings": {"owner": "assistant"}}
    for toolset in ACCESS_TOOLSETS:
        assert toolset in config["toolsets"]


def test_google_tools_selects_the_youtube_toolset_and_is_not_read_only() -> None:
    config = read_config(CONFIG)
    settings = plugin_entry(config, "google-tools")["settings"]
    assert settings["toolsets"] == list(GOOGLE_TOOLSETS)
    assert settings["upload_dirs"] == [WORKSPACES]
    assert {"read_only", *GRANT_KEYS, "encrypt_dirs", "age_recipients"}.isdisjoint(settings)
    assert [name for name in config["toolsets"] if name.startswith("google-tools-")] == [
        f"google-tools-{name}" for name in GOOGLE_TOOLSETS
    ]


def test_substack_and_cloudflare_are_the_live_marketers_read_only_entries() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_MARKETER_CONFIG)
    for plugin, names in (("substack-tools", SUBSTACK_TOOLSETS), ("cloudflare-tools", CLOUDFLARE_TOOLSETS)):
        entry = plugin_entry(config, plugin)
        assert entry == plugin_entry(live, plugin)
        assert entry["settings"]["toolsets"] == list(names)
        assert entry["settings"]["read_only"] is True
        assert set(GRANT_KEYS).isdisjoint(keys_of(entry))
        assert [name for name in config["toolsets"] if name.startswith(f"{plugin}-")] == [
            f"{plugin}-{name}" for name in names
        ]


def test_x_tools_reads_and_downloads_media_as_the_live_assistant_does() -> None:
    config = read_config(CONFIG)
    entry = plugin_entry(config, "x-tools")
    assert entry == plugin_entry(read_config(LIVE_ASSISTANT_CONFIG), "x-tools")
    settings = entry["settings"]
    assert settings["toolsets"] == list(X_TOOLSETS)
    assert "media" in settings["toolsets"]
    assert settings["download_dir"] == X_DOWNLOAD_DIR
    assert {"read_only", *GRANT_KEYS}.isdisjoint(settings)
    assert [name for name in config["toolsets"] if name.startswith("x-tools")] == [
        f"x-tools-{name}" for name in X_TOOLSETS
    ]


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert "screen_listen" not in config
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])
    assert {key.rsplit("/", 1)[-1] for key in config["plugins"]["entries"]}.isdisjoint(FOREIGN_PLUGINS)


def test_the_secrets_helper_is_the_marketers_own_and_the_only_path_into_the_live_checkout() -> None:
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
    assert "## Operating contract — marketer" in prompt
    headings = re.findall(r"^### (.+)$", prompt, re.MULTILINE)
    assert headings == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_loads_the_kernel_and_names_its_domain() -> None:
    prompt = prompt_of(read_config(CONFIG))
    assert f"The `{KERNEL_NAME}` kernel is loaded into every session and governs every request" in prompt
    assert "choose the mode (Plan, Review, Analyze or Operate)" in prompt
    assert (
        "discovery, positioning, offer, channels, campaigns, reviews and outcome analysis, and the operation of the"
        " YouTube channel" in prompt
    )
    assert "You neither do nor accept another domain's work" in prompt
    assert "reload it with skill_view" in prompt
    assert "a cron run follows its job's prompt" in prompt


def test_the_prompt_lets_a_write_run_only_in_a_turn_the_person_started() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_WRITE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_with_no_write() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in TEAMMATE_REQUEST_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_keeps_the_job_files_in_the_groups_drafts() -> None:
    prompt = prompt_of(read_config(CONFIG))
    assert "`.agent/<YYYYMMDD>-<job>/`" in prompt
    assert "`~/Workspaces/.agent/`" in prompt
    assert "everything under a `.agent/` directory is a draft, never canon" in prompt
    assert "continue it in place, never a second; never overwrite source material" in prompt
    assert "The promotion of a draft into canon is the Assistant's: ask it with `message_agent`" in prompt


def test_the_prompt_sends_each_domain_to_its_owner_and_composes_its_messages() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_OWNER_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_has_the_marketers_own_rules_with_no_score() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_MARKETING_PHRASES:
        assert phrase in prompt, phrase
    for word in RUBRIC_WORDS:
        assert word not in prompt.lower(), word


def test_the_prompt_names_nothing_of_the_old_structure() -> None:
    prompt = prompt_of(read_config(CONFIG)).lower()
    for term in OLD_STRUCTURE_TERMS:
        assert term not in prompt, term
