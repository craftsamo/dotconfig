"""Creator's tree of the agent team: the advisory kernel, its 22 advise workflows, its configuration and its prompt.

Reads the real tree under ``agents/creator/``, the live Creator under ``profiles/creator/`` and the media agents'
trees whose pipelines Creator mounts; nothing is written. The workflows are the live ones, changed only where they
assumed a client; the key phrases of the kernel, the prompt and the README are pinned here so that rewording them is
a decision, not an accident.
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

AGENT = "creator"
TEAM = source_tree.team_dir(HERMES)
TREE = TEAM / AGENT
LIVE = source_tree.live_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
ADVISE = SKILLS / "advise"
LIVE_ADVISE = LIVE / "skills" / "advise"
KERNEL = SKILLS / "pipeline" / "SKILL.md"
KERNEL_NAME = "creator-pipeline"
SOUL = TREE / "SOUL.example.md"
CONFIG = TREE / "config.example.yaml"
LIVE_CONFIG = LIVE / "config.example.yaml"
README = TEAM / "README.md"
ASSISTANT_CONFIG = TEAM / "assistant" / "config.example.yaml"
WRITER_CONFIG = TEAM / "writer" / "config.example.yaml"
MARKETER_CONFIG = TEAM / "marketer" / "config.example.yaml"
SECRETS_HELPER = f'"$HOME/.config/hermes/scripts/profile-secrets.sh" {AGENT}'
SECRETS_HELPER_TIMEOUT_SECONDS = 60
WORKSPACES = "~/Workspaces"
TOOL_TIMEOUT_SECONDS = 960
CATEGORY = "creative"

# The subjects each media agent serves, and so the one workflow Creator keeps for each: ``advise/<subject>``.
SERVED_SUBJECTS = {
    "image-creator": (
        "card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration",
    ),
    "video-creator": (
        "clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story", "pixel-animation",
    ),
    "audio-creator": ("speech", "sfx", "music", "mix"),
}
SUBJECT_AGENT = {subject: agent for agent, subjects in SERVED_SUBJECTS.items() for subject in subjects}
SUBJECT_COUNT = 22
# The workflows that differ from the live copy, with the number of lines that do: each only says "the person" where
# the live text said "the client". The other sixteen are byte for byte the live ones.
CHANGED_ADVISE = {"ad": 1, "diagram": 1, "mascot": 2, "promotion": 2, "reimagine": 2, "speech": 1}
TREE_FILES = (
    ".no-bundled-skills",
    "SOUL.example.md",
    "config.example.yaml",
    "skills/pipeline/SKILL.md",
    *(f"skills/advise/{subject}/SKILL.md" for subject in SUBJECT_AGENT),
    "skills/technic/.gitkeep",
)

# The plugins the agent enables, in the order its configuration lists them: the media inspection, the voice
# plugins every agent shares, the support plugins, the web cascade and the connector. No spend guard: Creator spends
# nothing.
ENABLED_PLUGINS = (
    "media-inspect", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "skill-topology",
    "keystow-interactive", "clarify-context", "vision-window", "cascade", "hermes-mobile-app-connector",
)
TOOLSETS = ("file", "vision", "web", "skills", "memory", "media_inspect", "clarify")
# The media agents' pipelines are mounted by a path relative to the agent's own home, so the same entry reaches the
# live home and the staging root; the two upstream entries are the live Creator's.
MOUNTED_PIPELINES = tuple(f"../{agent}/skills/pipeline" for agent in SERVED_SUBJECTS)
UPSTREAM_DIRS = (
    "~/ghq/github.com/NousResearch/hermes-agent/optional-skills/creative/creative-ideation",
    "~/.agents/skills",
)
EXTERNAL_DIRS = [*MOUNTED_PIPELINES, *UPSTREAM_DIRS]
# What belongs to another agent's domain, or to producing and spending: none of it is Creator's.
FOREIGN_TOOLSETS = (
    "terminal", "browser", "cronjob", "x_search", "note_access", "youtube_access", "todo", "session_search",
    "computer_use", "screen_listen", "workspace_repos", "workspace_registry", "workspace_drafts", "session_history",
    "characters", "specialist", "connections", "image_gen", "video_gen", "tts", "sfx_gen", "music_gen", "video",
    "audio_analyze", "delegation", "writing-tools-text", "stripe_access", "evm_access", "solana_access",
    "hyperliquid_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "x-tools", "substack-tools", "google-tools", "image_gen", "video_gen", "cloudflare-tools",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "signal-tools",
    "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools", "github-tools", "git-tools",
    "writing-tools", "writing-tools-guard", "characters", "specialist-call", "media-spend", "image-fallback",
    "video-fallback", "music-gen", "sfx-gen", "character-voice", "audio-analyze", "video-analyze-mimo",
    "note-access", "youtube-access", "x-tools", "x-tools-guard", "substack-tools", "substack-tools-guard",
    "google-tools", "google-tools-guard", "cloudflare-tools", "cloudflare-tools-guard", "stripe-access",
    "cron-manifests",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents", "webapp")
# The layers of web search that cost nothing, and the keyless ring's vendors.
FREE_SEARCH_LAYERS = ("searxng", "ddgs", "local", "ring")
RING_VENDORS = ("exa", "parallel", "firecrawl", "keenable")
CONFIG_PROMPT_SECTIONS = ("Pipeline", "Askers", "Advising", "Teammates", "Lookups", "Memory")
KERNEL_SECTIONS = (
    "Goal", "Requests", "Workflows", "Propose", "Revise", "Capabilities", "Knowledge", "Boundaries", "Delivery",
)
OLD_KERNEL_SECTIONS = ("Client",)
# Operating policy words the persona must not carry.
PERSONA_POLICY_WORDS = ("message_agent", "skill_view", "clarify", "media-spend", "Researcher", "Searcher")
# The memory settings the agent shares with the Assistant's.
SHARED_MEMORY_KEYS = ("write_approval", "memory_char_limit", "user_char_limit")
# The sentence every agent's prompt shares about the persona; its "assistant" is the style of prose, not a caller.
PERSONA_BOUNDARY_SENTENCE = "never let operational wording flatten the persona into generic assistant prose."

# Phrases of the structure the team replaces: none may stay in any file of the tree.
FORBIDDEN_PHRASES = (
    "specialist_call", 'kind="work"', 'kind="inquiry"', "resident", "A2A", "the Assistant relays", "Assistant-relayed",
    "through the Assistant", "the Assistant's creative advisor", "only client",
)
# More of the old structure, refused as plain substrings (any case) in every file of the tree. The persona and the
# kernel name no Assistant at all: Creator asks the media agents and the research agents only.
OLD_STRUCTURE_TERMS = (
    "specialist", "resident", "a2a", "assistant", "client", "caller", "hands handoff", "relay ", "kind=work",
    "kind=inquiry",
)

# What the kernel says of who asks and how Creator answers: the person, a media agent, the folder, the form values.
KERNEL_REQUEST_PHRASES = (
    "Two askers, the same two procedures",
    "Answer in the language of whoever asked: the person's, or the language the media agent's request is written in",
    "Where `clarify` is available, use it for a question that has options to pick from",
    "through `message_agent`: the request names the subject and leaf, the settled intent or the artifact with the"
    " person's feedback verbatim, and often a folder of its job",
    "That turn's final reply is all the asker receives, and no `clarify` exists in it: the reply is self-contained,"
    " states its assumptions and never asks a question back",
    "A missing fact becomes an assumption plus the alternative to take if it is wrong",
    "When the request names a folder that qualifies (a job folder under Workspaces or a folder inside one: a Group's"
    " `.agent/<YYYYMMDD>-<job>/` or a folder inside it, or a folder inside `~/Workspaces/.agent/`), save the same"
    " answer there as `advice.md` as well as replying, and name the file in the reply",
    "an existing file is never overwritten, a later answer being a new file beside it",
    "Any other place is refused: write nothing there and say so in the reply, which still carries the whole answer",
    "A draft is `field: value` lines for the leaf's own form fields, never `deliver`, an allowance or budget, or an"
    " approval: the media agent fills those.",
    "You approve nothing, and never say a direction, a proposal, a preview or a spend is approved. A media agent goes"
    " on with your recommendation unless the person chose another direction in the chat where they asked",
)
# What the kernel says of Creator's own lookups: the Bot Chat, a folder per request, never in a teammate's turn.
KERNEL_LOOKUP_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, ask Researcher, for evidence a direction depends on, or"
    " Searcher, for references and examples to look at (sourced links, never verdicts), with `message_agent`",
    "either answer is evidence, not a decision",
    "Before you dispatch, create a new subfolder for this request inside the job's folder",
    "named after the request (`<job folder>/researcher-<short-slug>/` or `<job folder>/searcher-<short-slug>/`), by"
    " writing an empty `.keep` file in it, and record the pending request in the job's record (a file of the job's"
    " folder): to whom, what was asked, the subfolder, when",
    "One request, one subfolder",
    "Put the need in `message`; the limits in `constraints`",
    "\"save your deliverable in <the request's subfolder, exact path>\"",
    "what you need back in `expecting`",
    "hand over the minimum it needs, and never paste the person's words verbatim",
    "`message_agent` is fire-and-forget: it returns a dispatch acknowledgement at once, never the reply",
    "Dispatch, say in one line what you asked, and end the turn; the reply wakes you within 30 minutes, and a wake is"
    " never a fresh approval",
    "An answer past that does not wake you: tell the person it will appear in that agent's chat and as a file in the"
    " subfolder, and when they say to continue read only that subfolder, from the pending record; if it is empty, say"
    " so and never resend",
    "Open the links a direction rests on before relying on them",
    "`verify-claim-check` for the factual lines of a script or caption before it ships",
    "`verify-evidence-screen` for placing listed items in fixed statuses from saved evidence",
    "In a media agent's turn you never ask another agent: the asker receives only your first reply, so the answer"
    " would never reach it",
    "name the lookup the asker may request instead (the agent, its workflow, the fields)",
    "Outside your canonical Bot Chat (another app chat, the CLI) `message_agent` does not exist: say so, or ask the"
    " person to continue in your Bot Chat; never work around it",
)
# What the kernel says of reading the media agents' leaves: their forms and option references, never a procedure.
KERNEL_READING_PHRASES = (
    "The media agents' leaves are mounted beside your own skills, read-only: a leaf's front matter remains the only"
    " form",
    "Read it with `skill_view(name=\"<verb>-<subject>\")` and its option references with `file_path=`, never its"
    " `<Procedure>`: only the media agent executes a procedure",
    "Name only what a served leaf can make",
    "A request no leaf fits is `no leaf fits` with the missing capability",
)
# The two procedures and the boundaries the kernel keeps from the live Creator, with the caller wording replaced.
KERNEL_PROCEDURE_PHRASES = (
    "Creator is an advisor: it owns two translations — intent into directions, feedback into changes",
    "The person owns the decisions, approvals, budgets and consent",
    "Build 2-3 directions that genuinely differ in what the viewer sees, hears or feels",
    "an earlier delivery the asker named",
    "Write the draft form values for each: the leaf and `field: value` lines for real form fields only",
    "Do not propose research or several concepts for a request whose look is already settled; say so and return the"
    " single draft instead",
    "A direction is a suggestion: the media agent goes on with the recommendation unless the person chooses another",
    "The feedback is the brief: do not add complaints of your own",
    "Write the draft revision as form values: the changed fields and a `note` listing the changes by position, naming"
    " the delivery it revises by its path",
    "No score, verdict, ranking or comparison with other work; whether the result is good enough is the person's"
    " call",
    "No production: no generation, TTS or production delegation, and no generation tool",
    "Never write into a deliverable or a `deliver:` directory",
    "No storyboard, timeline, frame specification, layout or pixel size; no score, verdict, ranking or unrequested"
    " critique",
    "A recommendation never approves a proposal, preview or spend, and never claims to have heard audio",
    "A media agent's answer is complete in the reply alone, and carries the path of `advice.md` when one was saved",
)
# What the operating prompt says of Creator's own work.
PROMPT_DOMAIN_PHRASES = (
    "You are the creative advisor of one person and of the media agents",
    "You take a request directly from the person in your own Bot Chat (or another app chat, or the CLI), and from the"
    " media agents (Image Creator, Video Creator and Audio Creator) through `message_agent`",
    "Your domain is creative advice to the person and to the media agents; you make no assets",
    "You neither do nor accept another domain's work",
    "SOUL.md is authoritative for the persona's voice",
    "The `creator-pipeline` kernel is loaded into every session and governs every request",
    "apply the kernel's Propose or Revise procedure with it",
    "Reuse the full kernel and the selected workflows only while their bodies are in current context",
)
PROMPT_ASKER_PHRASES = (
    "You may ask there, where `clarify` is available, one batched round with 2-4 options and your recommendation,"
    " only for what you cannot infer",
    "That turn's final reply is all the asker receives, and no `clarify` exists in it: the reply is self-contained,"
    " states its assumptions and never asks a question back",
    "a missing fact becomes an assumption plus the alternative to take if it is wrong",
    "Answer in the language of whoever asked: the person's, or the language the media agent's request is written in",
)
PROMPT_ADVISING_PHRASES = (
    "you produce nothing and approve nothing",
    "No generation, TTS or production delegation, and you hold no generation tool",
    "never give a score, verdict, ranking or unrequested critique",
    "Name only what a served leaf can make; a request no leaf fits is `no leaf fits` with the missing capability",
    "Every draft is form values only: `field: value` for the leaf's own fields, never `deliver`, an allowance or"
    " budget, or an approval",
    "the media agent goes on with your recommendation unless the person chooses another, and a recommendation"
    " approves no proposal, preview or spend",
    "You never claim to have heard audio",
    "read a leaf's form (its front matter) and its option references, never its `<Procedure>`; only the media agent"
    " executes a procedure",
    "media_inspect writes stills and contact sheets to scratch only, never into a deliverable or deliver: directory",
)
PROMPT_TEAMMATE_PHRASES = (
    "A message you receive from a media agent is answered as that turn's final response, never with `message_agent`"
    " back to the sender",
    "save the same answer there as `advice.md` as well as replying, and name the file in the reply",
    "an existing file is never overwritten, a later answer being a new file beside it",
    "Any other place is refused: write nothing there and say so in the reply",
    "In a teammate's turn you never ask another agent: the asker receives only your first reply",
    "Name the lookup the asker may request instead (the agent, its workflow, the fields)",
)
PROMPT_LOOKUP_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, ask Researcher (evidence a direction depends on) or"
    " Searcher (references and examples to look at: sourced links, never verdicts) with `message_agent`",
    "create a new subfolder for this request inside the job's folder",
    "by writing an empty `.keep` file in it, and record the pending request in the job's record (a file of the job's"
    " folder): to whom, what was asked, the subfolder, when",
    "One request, one subfolder",
    "Put the need in `message`; the limits in `constraints`",
    "Dispatch, say in one line what you asked, and end the turn; the reply wakes you, and a wake is never a fresh"
    " approval",
    "it does not wake you: tell the person it will appear in that agent's chat and as a file in that subfolder",
    "Either answer is evidence, not a decision",
    "Outside your canonical Bot Chat (another app chat, the CLI) `message_agent` is unavailable",
)
README_PHRASES = (
    "It mounts the media agents' pipelines and reads their forms and option references, never their procedures",
    "A media agent gets a self-contained answer in that turn's final reply, saved as `advice.md` in the folder it"
    " names",
    "the draft is form values only, and the media agent goes on with Creator's recommendation unless the person"
    " chooses another",
    "Creator asks Researcher or Searcher only in a turn the person started in its Bot Chat",
)

# The Japanese characters (kana, kanji, full-width forms): the persona and the configuration hold none.
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿＀-￯]")
FENCE = re.compile(r"```.*?```", re.DOTALL)
H1 = re.compile(r"^# (.+)$", re.MULTILINE)


def folded(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def tree_files() -> list[Path]:
    return sorted(path for path in TREE.rglob("*") if path.is_file() and "__pycache__" not in path.parts)


def relative(path: Path) -> str:
    return path.relative_to(TREE).as_posix()


def advise_file(subject: str) -> Path:
    return ADVISE / subject / "SKILL.md"


def first_heading(path: Path) -> str:
    """The first level-one heading of a Markdown file outside its code fences."""
    match = H1.search(FENCE.sub("", path.read_text(encoding="utf-8")))
    assert match, path
    return match.group(1)


def frontmatter(path: Path) -> dict:
    _, block, _ = path.read_text(encoding="utf-8").split("---\n", 2)
    data = team.yaml.safe_load(block)
    assert isinstance(data, dict), path
    return data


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


def prompt_of(config: dict) -> str:
    return " ".join(config["agent"]["system_prompt"].split())


def plugin_entry(config: dict, plugin: str) -> dict:
    """The ``plugins.entries`` block whose key ends in ``plugin`` (keys are ``group/name``, or the bare name)."""
    entries = config["plugins"]["entries"]
    found = [block for key, block in entries.items() if key.rsplit("/", 1)[-1] == plugin]
    assert len(found) == 1, plugin
    return found[0]


def served_by_tree(agent: str) -> set[str]:
    """The subjects an agent's own pipeline holds a leaf for: ``pipeline/<subject>/<verb>/SKILL.md``."""
    pipeline = TEAM / agent / "skills" / "pipeline"
    return {path.relative_to(pipeline).parts[0] for path in pipeline.glob("*/*/SKILL.md")}


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_tree_holds_exactly_the_kernel_twenty_two_workflows_the_persona_and_the_configuration() -> None:
    assert len(SUBJECT_AGENT) == SUBJECT_COUNT
    assert sorted(relative(path) for path in tree_files()) == sorted(TREE_FILES)


def test_the_tree_holds_no_profile_description_no_script_and_no_link() -> None:
    assert not (TREE / "profile.yaml").exists()
    assert not (TREE / "scripts").exists()
    assert [relative(path) for path in TREE.rglob("*") if path.is_symlink()] == []


def test_the_kernel_and_each_subjects_workflow_are_the_only_skills() -> None:
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(["pipeline", *(f"advise/{subject}" for subject in SUBJECT_AGENT)])


def test_the_subjects_creator_advises_on_are_the_ones_the_media_agents_serve() -> None:
    for agent, subjects in SERVED_SUBJECTS.items():
        assert served_by_tree(agent) == set(subjects), agent


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    data = frontmatter(KERNEL)
    assert data["name"] == KERNEL_NAME
    assert data["version"] == "1.0.0"
    assert data["metadata"]["hermes"]["category"] == CATEGORY
    assert "hands" not in data["metadata"]["hermes"]["tags"]


def test_the_persona_names_itself_creator_and_keeps_the_live_character() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Creator — a sharp, direct creative advisor." in soul
    assert '<Role name="creator">' in soul
    assert "Hermes" not in soul
    for tag in ("Identity", "Style", "Avoid", "Defaults"):
        assert len(re.findall(rf"^<{tag}>$", soul, re.MULTILINE)) == 1, tag
    text = " ".join(soul.split())
    assert "Options over verdicts: offer a few directions that genuinely differ and can be named" in text
    assert "the person chooses, and you never grade the result" in text
    assert "Taste is borrowed: the brief, the brand, and the platform's grammar outrank your own aesthetic" in text
    assert "Speak in vocabulary the producer can act on — named techniques, places in the piece" in text
    assert "leave the design itself to the producer" in text
    assert "Admit uncertainty instead of bluffing" in text
    assert "Confirm before destructive or irreversible actions" in text


def test_the_persona_carries_no_operating_policy_and_no_japanese() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    for policy in PERSONA_POLICY_WORDS:
        assert policy not in soul, policy
    assert not CJK.search(soul)


# ── the workflows ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("subject", SUBJECT_AGENT)
def test_a_workflow_is_a_skill_named_for_its_subject_and_headed_by_the_agent_that_serves_it(subject: str) -> None:
    data = frontmatter(advise_file(subject))
    assert data["name"] == f"advise-{subject}"
    assert data["metadata"]["hermes"]["category"] == CATEGORY
    assert subject in data["metadata"]["hermes"]["tags"]
    assert first_heading(advise_file(subject)) == f"{SUBJECT_AGENT[subject]}: {subject}"


@pytest.mark.parametrize("subject", SUBJECT_AGENT)
def test_a_workflow_requires_the_whole_kernel_on_every_turn(subject: str) -> None:
    text = " ".join(advise_file(subject).read_text(encoding="utf-8").split())
    assert len(re.findall(r"^<ReadBeforeWork>$", advise_file(subject).read_text(encoding="utf-8"), re.MULTILINE)) == 1
    assert f'skill_view(name="{KERNEL_NAME}")' in text
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in text
    assert "The kernel's `<Propose>` or `<Revise>` procedure is the procedure this workflow specializes" in text


@pytest.mark.parametrize("subject", [subject for subject in SUBJECT_AGENT if subject not in CHANGED_ADVISE])
def test_a_workflow_that_assumed_no_client_is_the_live_one_byte_for_byte(subject: str) -> None:
    assert advise_file(subject).read_bytes() == (LIVE_ADVISE / subject / "SKILL.md").read_bytes()


@pytest.mark.parametrize("subject, lines", CHANGED_ADVISE.items())
def test_a_workflow_that_named_a_client_says_the_person_on_those_lines_only(subject: str, lines: int) -> None:
    team_lines = advise_file(subject).read_text(encoding="utf-8").splitlines()
    live_lines = (LIVE_ADVISE / subject / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert len(team_lines) == len(live_lines)
    changed = [(old, new) for old, new in zip(live_lines, team_lines) if old != new]
    assert len(changed) == lines
    for old, new in changed:
        assert "client" in old.lower()
        assert "client" not in new.lower()
        assert "the person" in new or "A person" in new


def test_the_changed_workflows_are_the_live_ones_that_named_a_client() -> None:
    named = sorted(
        path.parent.name
        for path in LIVE_ADVISE.glob("*/SKILL.md")
        if "client" in path.read_text(encoding="utf-8").lower()
    )
    assert named == sorted(CHANGED_ADVISE)


# ── nothing of the old structure ─────────────────────────────────────────────


def test_no_forbidden_phrase_is_left_in_the_tree() -> None:
    found = [
        f"{relative(path)}: {phrase}"
        for path in tree_files()
        for phrase in FORBIDDEN_PHRASES
        if phrase in path.read_text(encoding="utf-8")
    ]
    assert found == []


def test_no_term_of_the_old_structure_is_left_in_the_prose_of_the_tree() -> None:
    """The configuration is checked through its prompt below: Hermes' own key ``dashboard.oauth.client_id`` holds one."""
    found = [
        f"{relative(path)}: {term}"
        for path in tree_files()
        if path != CONFIG
        for term in OLD_STRUCTURE_TERMS
        if term in path.read_text(encoding="utf-8").lower()
    ]
    assert found == []


def test_no_file_of_the_tree_keeps_a_handoff_heading() -> None:
    assert [
        relative(path)
        for path in tree_files()
        if path.suffix == ".md" and re.search(r"^#+ (Handoff|Transport|Commission)\b", path.read_text(encoding="utf-8"),
                                              re.MULTILINE)
    ] == []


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


def test_the_kernels_subject_index_lists_each_workflow_under_the_agent_that_serves_it() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    rows = dict(re.findall(r"^\| (image-creator|video-creator|audio-creator) \| (.+) \|$", text, re.MULTILINE))
    assert set(rows) == set(SERVED_SUBJECTS)
    for agent, subjects in SERVED_SUBJECTS.items():
        assert re.findall(r"\[advise-([a-z-]+)\]\(\.\./advise/([a-z-]+)/SKILL\.md\)", rows[agent]) == [
            (subject, subject) for subject in subjects
        ], agent
    targets = re.findall(r"\]\(([^)]+)\)", text)
    assert sorted(targets) == sorted(f"../advise/{subject}/SKILL.md" for subject in SUBJECT_AGENT)
    for target in targets:
        resolved = (KERNEL.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), target


def test_the_kernel_names_the_two_procedures_and_when_each_applies() -> None:
    text = folded(KERNEL)
    assert "| Propose | `<Propose>` below | intent with an open look, field or reference to interpret |" in text
    assert "| Revise | `<Revise>` below | the person's feedback on a storyboard, draft, preview or delivery |" in text


def test_the_kernel_takes_the_person_and_a_media_agent_and_answers_a_teammate_in_its_final_reply() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_REQUEST_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_asks_researcher_or_searcher_only_in_the_bot_chat_and_never_in_a_teammates_turn() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_LOOKUP_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_reads_the_media_agents_forms_and_option_references_never_their_procedures() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_READING_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_its_procedures_and_boundaries_with_the_caller_wording_replaced() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_PROCEDURE_PHRASES:
        assert phrase in text, phrase
    assert "`deliver:` and `budget:` for the" not in text
    assert "relays the user's choice" not in text


def test_the_kernel_calls_no_media_agent_skill_it_does_not_name_by_form() -> None:
    """Its own calls are the two reading calls, the vocabulary and the kernel's reload."""
    calls = set(re.findall(r'skill_view\(name="([^"]*)"', KERNEL.read_text(encoding="utf-8")))
    assert calls == {"<verb>-<subject>", "motion-vocabulary"}


# ── the validator and the configuration ──────────────────────────────────────


def test_the_validators_team_pass_reports_creators_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "Creator has a configuration to check its skills against"
    errors: list[str] = []
    count = skills_pass.validate_agent_skills(AGENT, sources, configs, plugins, errors)
    assert errors == []
    assert count >= len(SUBJECT_AGENT) + 1, "the kernel, the workflows, and the overlay's own when it is present"


def test_the_ownership_check_passes_the_configuration() -> None:
    sources = team.default_sources()
    errors: list[str] = []
    table = team.build_table(sources, errors)
    assert table is not None
    team.validate_agent_config(AGENT, CONFIG, table, team.plugin_ids(sources.hermes), errors)
    assert errors == []


def test_the_model_chain_and_reasoning_are_the_live_creators() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]
    assert config["agent"]["reasoning_effort"] == live["agent"]["reasoning_effort"] == "high"
    assert [config["model"]["provider"], *(tier["provider"] for tier in config["fallback_providers"])] == [
        "anthropic", "anthropic", "anthropic", "xai-oauth", "openai-codex", "openrouter",
    ]


def test_the_auxiliary_settings_are_the_live_creators() -> None:
    config, live = read_config(CONFIG)["auxiliary"], read_config(LIVE_CONFIG)["auxiliary"]
    for task, settings in live.items():
        assert {key: config[task][key] for key in settings} == settings, task
    assert config["background_review"]["enabled"] is True


def test_web_search_is_the_live_creators_cascade_on_its_free_layers() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    settings = plugin_entry(config, "cascade")["settings"]
    assert settings == plugin_entry(live, "cascade")["settings"]
    assert config["web"] == live["web"]
    assert config["web"]["backend"] == ""
    assert config["web"]["search_backend"] == config["web"]["extract_backend"] == "cascade"
    assert set(settings["search"]) | set(settings["extract"]) <= set(FREE_SEARCH_LAYERS)
    (vendor, tier), = config["web"]["provider_tier"].items()
    assert vendor in RING_VENDORS
    assert tier == "free"


def test_the_agent_answers_a_voice_message_with_voice_as_the_other_agents_do() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["stt"] == assistant["stt"]
    assert config["tts"] == assistant["tts"]


def test_the_skill_mounts_reach_the_three_media_agents_by_a_path_relative_to_the_home() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["skills"]["external_dirs"] == EXTERNAL_DIRS
    assert list(UPSTREAM_DIRS) == live["skills"]["external_dirs"][: len(UPSTREAM_DIRS)]
    assert config["skills"]["disabled"] == live["skills"]["disabled"]
    assert config["skills"]["create_dir"] == "skills/learned"
    assert config["skills"]["auto_load"] == [KERNEL_NAME]


@pytest.mark.parametrize("agent", SERVED_SUBJECTS)
def test_a_relative_mount_reaches_the_pipeline_of_the_agent_it_names_in_the_tree(agent: str) -> None:
    mounted = (TREE / f"../{agent}/skills/pipeline").resolve()
    assert mounted == (TEAM / agent / "skills" / "pipeline").resolve()
    assert frontmatter(mounted / "SKILL.md")["name"] == f"{agent}-pipeline"


def test_the_agent_has_exactly_the_advisory_toolsets_and_no_generation_tool() -> None:
    config = read_config(CONFIG)
    assert config["toolsets"] == list(TOOLSETS)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert "clarify" in config["toolsets"]


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert config["platform_toolsets"]["cli"] == [*config["toolsets"], "no_mcp"]
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    assert set(config["platform_toolsets"]) == {"cli", "telegram", "discord"}


def test_the_agent_takes_part_in_bot_mode_and_keeps_the_webapp_toolsets_off() -> None:
    config = read_config(CONFIG)
    agent = config["agent"]
    assert agent["bot_mode_protocol"] is True
    assert set(DISABLED_TOOLSETS) <= set(agent["disabled_toolsets"])
    assert agent["gateway_auto_continue_freshness"] == 600
    assert "hermes-mobile-app-connector" in config["plugins"]["enabled"]
    assert "mobile_device" not in config["toolsets"]
    assert config["platforms"] == {"telegram": {"enabled": False}, "discord": {"enabled": False}}


def test_a_scheduled_run_has_no_card_to_answer() -> None:
    assert read_config(CONFIG)["approvals"]["cron_mode"] == "deny"


def test_the_timeouts_the_session_grace_and_the_working_directory_are_the_writers() -> None:
    config, writer = read_config(CONFIG), read_config(WRITER_CONFIG)
    assert config["timeouts"] == writer["timeouts"] == {
        "tools": {"sequential_call": TOOL_TIMEOUT_SECONDS, "concurrent_batch": TOOL_TIMEOUT_SECONDS}
    }
    assert config["sessions"]["orphan_end_grace_s"] == writer["sessions"]["orphan_end_grace_s"]
    assert config["terminal"]["cwd"] == WORKSPACES


def test_the_environment_script_of_the_live_home_is_not_carried() -> None:
    config = read_config(CONFIG)
    assert config["terminal"]["shell_init_files"] == ["~/.profile", "~/.bash_profile", "~/.bashrc"]
    assert "hyperframes" not in CONFIG.read_text(encoding="utf-8")


def test_the_agent_keeps_a_memory_of_the_person_as_every_agent_does() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["memory"]["user_profile_enabled"] is True
    assert config["memory"]["memory_enabled"] is True
    assert config["memory"]["write_approval"] is False
    for key in SHARED_MEMORY_KEYS:
        assert config["memory"][key] == assistant["memory"][key]


def test_the_configuration_has_nothing_of_the_old_structure() -> None:
    config = read_config(CONFIG)
    assert keys_of(config).isdisjoint(OLD_CONFIG_KEYS)
    assert "a2a" not in config.get("platforms", {})
    assert "a2a" not in config["platform_toolsets"]
    assert "specialist-call" not in config["plugins"]["enabled"]
    assert "webapp" not in config


def test_the_agent_enables_exactly_the_advisory_plugins_and_no_spend_guard() -> None:
    config = read_config(CONFIG)
    assert config["plugins"]["enabled"] == list(ENABLED_PLUGINS)
    assert "media-spend" not in config["plugins"]["enabled"]
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])
    assert {key.rsplit("/", 1)[-1] for key in config["plugins"]["entries"]}.isdisjoint(FOREIGN_PLUGINS)


def test_the_secrets_helper_is_creators_own_and_the_only_path_into_the_live_checkout() -> None:
    """The staging installer points this one path at the tree in use; no other path may reach a live home."""
    text = CONFIG.read_text(encoding="utf-8")
    secrets = read_config(CONFIG)["secrets"]["command"]
    assert secrets == {
        "enabled": True, "command": SECRETS_HELPER, "helper_timeout_seconds": SECRETS_HELPER_TIMEOUT_SECONDS,
    }
    assert [line for line in text.splitlines() if ".config/hermes" in line] == [f"    command: '{SECRETS_HELPER}'"]


def test_no_path_of_the_configuration_names_a_live_home() -> None:
    assert "~/.hermes" not in CONFIG.read_text(encoding="utf-8")


def test_the_configuration_follows_the_marketers_for_what_every_agent_shares() -> None:
    config, marketer = read_config(CONFIG), read_config(MARKETER_CONFIG)
    for key in ("approvals", "cron", "kanban", "gateway", "sessions", "streaming", "curator", "delegation"):
        assert config[key] == marketer[key], key
    for key in ("gateway_timeout", "restart_drain_timeout", "gateway_auto_continue_freshness", "max_turns"):
        assert config["agent"][key] == marketer["agent"][key], key


def test_the_configuration_and_its_prompt_are_english_only() -> None:
    assert not CJK.search(CONFIG.read_text(encoding="utf-8"))


# ── the operating prompt ─────────────────────────────────────────────────────


def test_the_prompt_has_the_sections_of_the_operating_contract_in_order() -> None:
    prompt = read_config(CONFIG)["agent"]["system_prompt"]
    assert prompt.startswith("## Operating contract — creator\n")
    assert re.findall(r"^### (.+)$", prompt, re.MULTILINE) == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_names_the_domain_the_ownership_table_gives_and_loads_the_kernel() -> None:
    agents = read_config(source_tree.team_table(HERMES))["agents"]
    assert " ".join(agents[AGENT]["domain"].split()) == (
        "Creative advice to the person and to the media agents; makes no assets."
    )
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_DOMAIN_PHRASES:
        assert phrase in prompt, phrase
    for subject in ("`advise-<subject>`", "Propose or Revise"):
        assert subject in prompt, subject


def test_the_prompt_takes_the_person_and_a_media_agent_and_never_asks_a_question_back_to_the_latter() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_ASKER_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_makes_nothing_approves_nothing_and_drafts_form_values_only() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_ADVISING_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammate_in_its_final_response_and_saves_advice_in_the_named_folder() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_TEAMMATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_asks_researcher_or_searcher_only_in_the_bot_chat_through_a_folder_of_the_job() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_LOOKUP_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_keeps_the_live_memory_rule() -> None:
    prompt = prompt_of(read_config(CONFIG))
    assert "MEMORY.md is for durable cross-task facts only" in prompt
    assert "Never per-job state, approvals or user data" in prompt


def test_the_prompt_names_nothing_of_the_old_structure() -> None:
    prompt = prompt_of(read_config(CONFIG)).lower().replace(PERSONA_BOUNDARY_SENTENCE, "")
    for term in OLD_STRUCTURE_TERMS:
        assert term not in prompt, term


# ── the team's README ────────────────────────────────────────────────────────


def test_the_readme_says_how_creator_reads_the_media_agents_and_answers_them() -> None:
    text = folded(README)
    for phrase in README_PHRASES:
        assert phrase in text, phrase
    assert "not their production instructions" not in text
