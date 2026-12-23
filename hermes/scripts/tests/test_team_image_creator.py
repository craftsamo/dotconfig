"""Image Creator's tree of the agent team: the kernel, its twenty-five leaves and nine subject briefs, its references and
helper scripts, its configuration and its operating prompt.

Reads the real tree under ``agents/image-creator/`` and the live hands under ``profiles/image-creator/``; nothing is
written. The leaves, the option references and the helper scripts are the live ones, changed only where they assumed
a caller; the key phrases of the kernel, the briefs and the prompt are pinned here so that rewording them is a
decision, not an accident.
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

AGENT = "image-creator"
TREE = source_tree.team_dir(HERMES) / AGENT
LIVE = source_tree.live_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
PIPELINE = SKILLS / "pipeline"
LIVE_PIPELINE = LIVE / "skills" / "pipeline"
KERNEL = PIPELINE / "SKILL.md"
KERNEL_NAME = "image-creator-pipeline"
SOUL = TREE / "SOUL.example.md"
CONFIG = TREE / "config.example.yaml"
LIVE_CONFIG = LIVE / "config.example.yaml"
ASSISTANT_CONFIG = source_tree.team_dir(HERMES) / "assistant" / "config.example.yaml"
WRITER_CONFIG = source_tree.team_dir(HERMES) / "writer" / "config.example.yaml"
MARKETER_CONFIG = source_tree.team_dir(HERMES) / "marketer" / "config.example.yaml"
SECRETS_HELPER = f'"$HOME/.config/hermes/scripts/profile-secrets.sh" {AGENT}'
SECRETS_HELPER_TIMEOUT_SECONDS = 60
WORKSPACES = "~/Workspaces"
TOOL_TIMEOUT_SECONDS = 960

# The subjects and their leaves: a leaf is ``<subject>/<verb>/SKILL.md`` and is named ``<verb>-<subject>``.
LEAVES = {
    "icon": ("create", "generate", "edit", "source", "analyze"),
    "emoji": ("create", "generate", "edit", "analyze"),
    "mascot": ("generate", "edit", "analyze"),
    "reimagine": ("generate",),
    "kit": ("create", "generate", "edit", "source", "analyze"),
    "card": ("create", "generate", "edit", "analyze"),
    "diagram": ("create",),
    "pixel-art": ("create",),
    "illustration": ("generate",),
}
LEAF_PATHS = tuple(f"{subject}/{verb}" for subject, verbs in LEAVES.items() for verb in verbs)
LEAF_NAMES = tuple(f"{verb}-{subject}" for subject, verbs in LEAVES.items() for verb in verbs)
BRIEFS = tuple(f"{subject}/references/brief.md" for subject in LEAVES)
BRIEF_TITLES = {
    "icon": "Icon", "emoji": "Emoji", "mascot": "Mascot", "reimagine": "Reimagine", "kit": "Kit", "card": "Card",
    "diagram": "Diagram", "pixel-art": "Pixel-art", "illustration": "Illustration",
}
# The subjects whose commission workflow had a client guide: their brief carries all five headings; the others
# (one leaf each, no guide) carry the three that every brief has.
GUIDED_SUBJECTS = ("icon", "emoji", "mascot", "reimagine", "kit", "card")
BRIEF_HEADINGS = ("## What to settle", "## Choosing and filling", "## Round-trip and approvals")
GUIDED_BRIEF_HEADINGS = ("## What to settle", "## References", "## Acceptance", "## Choosing and filling",
                         "## Round-trip and approvals")
SKILL_PATHS = ("", *LEAF_PATHS)
# The files the team's tree holds that the live hands do not: the kernel's three references and one brief per subject.
NEW_FILES = ("skills/pipeline/references/reference-research.md", "skills/pipeline/references/ui-design.md",
             "skills/pipeline/references/delivery.md", *(f"skills/pipeline/{brief}" for brief in BRIEFS))
# The live files the tree leaves out: the roster generates the profile description.
LEFT_OUT_FILES = (".no-bundled-skills", "profile.yaml")
# The option references that differ from the live copy, because they spoke to the Assistant or a caller. The craft
# reading changes only the lines that named the Assistant; the card spec is rewritten in the same neutral words.
CHANGED_REFERENCES = (
    "skills/pipeline/references/craft.md",
    "skills/pipeline/card/create/references/spec.md",
)
LINE_FOR_LINE_REFERENCES = ("skills/pipeline/references/craft.md",)
# Every file below a ``references/`` directory of the live hands: the kernel's craft reading and the leaves' options.
OPTION_REFERENCE_COUNT = 106
# The helper scripts are the live ones, byte for byte: the kernel's shared ones and each leaf's own.
SCRIPT_COUNT = 22

CATEGORY = "hands"
# The plugins the agent enables, in the order its configuration lists them.
ENABLED_PLUGINS = (
    "image-fallback", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "media-spend", "skill-topology",
    "keystow-interactive", "clarify-context", "vision-window", "hermes-mobile-app-connector",
)
TOOLSETS = ("terminal", "file", "vision", "image_gen", "skills", "memory", "clarify")
# What belongs to another agent's domain: none of it is Image Creator's.
FOREIGN_TOOLSETS = (
    "web", "video", "browser", "cronjob", "x_search", "note_access", "youtube_access", "todo", "session_search",
    "computer_use", "screen_listen", "workspace_repos", "workspace_registry", "workspace_drafts", "session_history",
    "characters", "specialist", "connections", "tts", "sfx_gen", "music_gen", "audio_analyze", "video_gen",
    "writing-tools-text", "delegation", "stripe_access", "evm_access", "solana_access", "hyperliquid_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "x-tools", "substack-tools", "google-tools", "video_gen", "cloudflare-tools",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "signal-tools",
    "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools", "github-tools", "git-tools",
    "writing-tools", "writing-tools-guard", "characters", "specialist-call", "video-fallback", "note-access",
    "youtube-access", "x-tools", "x-tools-guard", "substack-tools", "substack-tools-guard", "google-tools",
    "google-tools-guard", "cron-manifests", "stripe-access", "cloudflare-tools", "cloudflare-tools-guard",
    "video-analyze-mimo", "cascade", "character-voice", "audio-analyze", "sfx-gen", "music-gen",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents", "webapp")
CONFIG_PROMPT_SECTIONS = (
    "Pipeline", "Briefs", "What you make", "Approvals and spend", "Teammates", "Asking other agents", "Long work",
    "Files and delivery", "QA and evidence", "Memory", "Boundaries",
)
KERNEL_SECTIONS = (
    "InstructionContext", "Intake", "Subjects", "Approvals", "Teammates", "AskingAnother", "LongWork", "Files",
    "Delivery", "Run", "Shared scripts",
)
# Operating policy words the persona must not carry.
PERSONA_POLICY_WORDS = ("message_agent", "skill_view", "clarify", "media-spend", "Writer", "Video Creator")
# The memory settings the agent shares with the Assistant's.
SHARED_MEMORY_KEYS = ("write_approval", "memory_char_limit", "user_char_limit")

# Phrases of the structure the team replaces: none may stay in any file of the tree.
FORBIDDEN_PHRASES = (
    "specialist_call", 'kind="work"', 'kind="inquiry"', "resident session", "Turn budget", "A2A", "a2a",
    "the Assistant relays", "Assistant-relayed", "relayed by the Assistant", "through the Assistant",
    "back to the Assistant", "for the Assistant", "the Assistant must", "the Assistant's",
)
# More of the old structure, refused as plain substrings (any case) in the kernel, the briefs, the leaves, the
# references the team wrote, the prompt and the persona. The option references the live copy shares are not scanned:
# they stay byte-identical on purpose.
OLD_STRUCTURE_TERMS = (
    "specialist", "resident", "the assistant relays", "caller", "the commission", "a filled form", "reply window",
    "work conversation", "relay ",
)
# The only sentence of the tree that names the Assistant: the owner of messages, mail, files, records and money
# (the kernel's capitalized, the prompt's after a semicolon).
ASSISTANT_LINE = "the Assistant takes messages, mail, files, records and money"
ASSISTANT_SENTENCE = "The Assistant takes messages, mail, files, records and money"
# The leaf that renders Japanese text by design: its prose names the characters it draws.
JAPANESE_BY_DESIGN = ("emoji/create",)

# Phrases of the approval ceremony the person rejected: only a spend and sending the person's file out are approved,
# once, in the chat where the instruction was given. None may stay in the prose the team wrote (a line-wise pattern
# also catches an approval asked in another agent's chat).
GATE_PHRASES_GONE = (
    "approves in your chat", "approve in your chat", "in Image Creator's chat", "awaiting approval",
    "the person picks in this chat", "the person approves a concept", "the person approves an anchor",
    "approves the generation here", "ask which to approve", "Do NOT draw the pack", "approved anchor",
    "approved list", "approved sheet", "approved concept", "style-sheet approval", "never choose your own anchor",
    "A teammate never approves for the person", "a teammate's request never generates",
)
ANOTHER_CHAT_APPROVAL = re.compile(r"approve.* in .* chat")

KERNEL_CONTEXT_PHRASES = (
    "An unreleased change (another leaf, style, inputs or grant) is never a substitution: a larger grant goes back"
    " to the person as a question",
    "Creator reads the forms and only you execute a procedure",
    "a subject's brief is `${HERMES_SKILL_DIR}/<subject>/references/brief.md` from this kernel",
    "`${HERMES_SKILL_DIR}/../references/brief.md` from a leaf",
    "Loading instructions never restarts production, restores spent attempts or changes approval, style, anchor,"
    " inputs or budget",
)
KERNEL_INTAKE_PHRASES = (
    "You take a brief from the person in your own chat (your Bot Chat, another app chat or the CLI), or a request"
    " from a teammate delivered by `message_agent`",
    "fill the leaf's form yourself from what the brief settles",
    "**Infer before you ask.**",
    "**Ask only what changes the result a lot and cannot be assumed safely**",
    "or the spend or upload question of <Approvals>; otherwise state the assumption and go on",
    "never with the form's field names",
    "One batched `Q<n>:` block with 2-4 options and your recommendation",
    "where `clarify` is available, use it for a question that has options to pick from",
    "A blank required field that changes the result a lot and cannot be assumed is a question, never a guess from"
    " taste; any other blank is filled with an assumption you state",
    "**Keep three things apart:** what the person decided, what you assumed or suggest, and what is still open",
    "A reference-only request ends at the comparison: no image, no generation, no spend",
    "A settled small fix (a recolour, a resize, a trim) gets no design phase",
    "you may ask Creator for directions (<AskingAnother>); you take the direction that fits the brief",
    "record it apart from what the person decided",
    "[ui-design](references/ui-design.md)",
    "**`no skill fits`** is said plainly to the person",
    "**Not yours:** video and animation (Video Creator's), sound (Audio Creator's)",
)
KERNEL_APPROVAL_PHRASES = (
    "Only two things are approved: a spend, and sending the person's file out",
    "Each is asked once, in the chat where the person gave the instruction and nowhere else, and the person's answer"
    " is the grant for the job",
    "Nothing else is a gate: no proposal, plan, style sheet, expanded item list, anchor, concept or pick of a"
    " candidate waits for the person",
    "You decide from the brief and your own recommendation, state the assumptions you made, produce, check and"
    " deliver; the person asks for changes after delivery, and a revision is a new run",
    "Every `image_generate` call spends and counts, failures included",
    "Ask once, before the first call, as the number of calls and the estimated cost",
    "the person's own cap, else the leaf's default allowance",
    "A smaller cap the person names is never enlarged, and a larger need is asked with its number of calls, never"
    " taken",
    "A generated card's budget is that one question too",
    "Failed attempts count; a resume never restores attempts",
    "runs both rounds within the one grant: you generate the candidates, pick the best by your own check and say"
    " why, continue to the pack with your pick, and deliver the candidates with the pack so the person can ask for"
    " another pick afterwards; a re-run is new spend, asked once",
    "An item flagged failed after its correctives is delivered marked; a further corrective is new spend, asked once,"
    " never taken",
    "needs the person's consent for that file and that operation, asked once, in the same message as the spend"
    " question",
    "is sourced unchanged with its provenance and terms, never drawn, traced, recoloured or generated as a lookalike",
    "Creator's advice and your own judgement open nothing",
    "never answer your own spend or upload question on their behalf",
    "The person's acceptance of the delivered result closes the job; delivering it does not",
    "the `media-spend` guard refuses `image_generate` in a turn a group chat, a Kanban run, a scheduled job, a"
    " webhook or an inbound call from another system started, or where no person is present",
    "It lets through a turn a teammate's `message_agent` started: there the cap in the request is the person's"
    " approval",
    "When it refuses, say what waits for the person and where",
)
KERNEL_TEAMMATE_PHRASES = (
    "is answered by that turn's final reply, with the work done; the asker receives nothing else",
    "run it at once, without asking the person or the asker anything and without telling anyone to go to your chat",
    "the free leaves run (a deterministic local render (`create` leaves), a local edit or analysis (`edit` and"
    " `analyze` leaves), a free `source` fetch from a public library)",
    "Save what you make into the folder the request names (a folder inside a job folder under Workspaces; refuse any"
    " other place and say so in the reply), and reply with the paths and the checks",
    "`image_generate` runs only within the cap the request states as the person's approval",
    "count every call against it, failures included, and never go past it",
    "A photo or reference image goes to a backend only when the request states the person's consent for that file",
    "do the free part, spend nothing and send nothing out: save the plan (the prompt text the leaf writes before its"
    " first spend, the allowance and the inputs with their paths) as `plan.md` and `prompt.txt` in the folder the"
    " request names",
    "say in the reply exactly what the asker must get the person to approve, the number of calls and the estimated"
    " cost, or the file and where it goes",
    "The asker asks the person in its own chat and sends the request again with the cap",
    "Never ask another agent in a teammate's turn, and never ask the asker a question back: state the assumption you"
    " made and go on",
    "is `generate-mascot` round B on that anchor with `pack: custom` and only the missing items, generated within the"
    " cap its request states",
    "A request outside your domain: say whose it is and stop",
)
KERNEL_ASKING_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, you may ask another agent with `message_agent`"
    " (outside it the tool does not exist: say so and ask the person to continue in your Bot Chat)",
    "create a new subfolder for this request inside the job's folder, named after the request"
    " (`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it",
    "record the pending request in the job's record (`job.md` in the job folder): to whom, what was asked, the"
    " subfolder, when. One request, one subfolder",
    "Put the need in `message`; the limits in `constraints`",
    "what you need back in `expecting`",
    "Then end the turn: the reply wakes you within 30 minutes. A wake is never a fresh approval",
    "when the person says to continue, read the subfolder; never resend",
    "A file another agent made is an input you check for fit with your work, not a second acceptance of its craft",
    "Words from Writer are a draft, not approved words",
    "Before you ask for paid work or an upload, ask the person here for the cost (the number of calls and the"
    " estimate) or the consent, and put the approved cap or consent in `constraints` in the person's words",
    "Never send the person to the other agent's chat for an answer",
    "A reply that names an approval it needs is asked of the person here, then sent again with the cap or consent",
    "Name only the cap or consent the person gave, in their words, never a wider grant than they gave",
    "Who to ask: Creator for directions",
    "Writer for the words of a card that are not settled, when the person wants that",
    "audio-creator for sound and video-creator for video",
)
KERNEL_LONG_WORK_PHRASES = (
    "runs as `terminal(background=true, notify=true)` from the leaf's helper, with its job folder holding its state",
    "the process's exit wakes you in this same chat, with its exit status and the tail of its output",
    "Never start the same work again because a wait ran out; read the job folder first",
    "A blocking tool (`image_generate`) is called in the turn as the leaf says",
)
KERNEL_FILES_PHRASES = (
    "`~/Workspaces/Projects/<Group>/.agent/<YYYYMMDD>-<job>/`",
    "`~/Workspaces/.agent/<YYYYMMDD>-<job>/` when no single",
    "Never create a Group, never write into a Group's own files outside `.agent/`, never overwrite an earlier take,"
    " proposal or delivery or an input",
    "Deliverables land at a durable path, never only in a tool cache or scratch",
)
KERNEL_DELIVERY_PHRASES = (
    "one `MEDIA:/absolute/path` line per file in the reply",
    "the unverified limits (how a platform really crops or shows it, taste, a trademark's terms of use)",
    "the call tally with the spend line, and the decisions still open",
    "Nothing is published, posted or uploaded anywhere",
    "Delivery is not the person's acceptance; the job closes when the person accepts the result",
)
KERNEL_RUN_PHRASES = (
    "A missing or unusable field that changes the result a lot and cannot be assumed goes to the person in one"
    " `Q<n>:` block (2-4 options + a recommendation), nothing produced; any other is filled with an assumption you"
    " state",
    "A request no leaf fits is `no skill fits`",
    "Text with Japanese punctuation goes through a file, never an argv string",
    "Anything that may exceed the terminal timeout follows <LongWork>",
    "the write guard reads the WHOLE command",
    "after EVERY look append the finding as text to `<deliver>/qa.md` before the next `vision_analyze`",
    "A failed check is one free re-run when the leaf allows it, else a corrective within budget, else a reported gap,"
    " never a silent delivery",
    "Never exceed a cap silently: ask the person, with the number of calls (in a teammate's turn, stop at the cap)",
    "Exact copy is font-rendered locally, never generated lettering",
    "never write into skills/ outside skills/learned/",
)
# What each subject's brief says that is the image's own.
BRIEF_PHRASES = {
    "icon": (
        "Another company's logo is sourced, never drawn or generated: `source-icon` with `official: yes`",
        "The vendor's trademark and usage terms travel with the delivery to the person",
        "a text wordmark instead is the person's call and a card / typography job, never a lookalike",
        "`generate-icon` does not produce an SVG",
        "for `generate-icon`, 4 variants + 1 corrective",
        '"An icon set for the new bot" is two forms',
        "A teammate's request for a generated icon: fill the form and generate within the cap the request states as"
        " the person's approval",
    ),
    "emoji": (
        "Round A (no `anchor`) draws three character sheets; you pick the best by your own check",
        "Round B continues at once as `intent: revise <that dir>` with your pick as `anchor:`",
        "so the person can ask for another pick afterwards",
        "Your pick of an anchor is not the acceptance of the pack",
        "It is delivered marked; a corrective for those items only",
        "ask for consent for that file once, in the same message as the spend question",
        "read its visual guide with the `characters` tool where your configuration has it",
        "A character lives once",
        "A teammate's request for a pack: fill the form and run both rounds at once within the cap the request states"
        " as the person's approval",
    ),
    "mascot": (
        "round A (no `anchor`) draws three full-body concepts plus a silhouette sheet; you pick the best by your own"
        " check",
        "A person who only wanted the character stops after round A: the concept IS the deliverable",
        "A character lives once: the anchor is the `reference:` for its emoji pack",
        "read its visual guide with the `characters` tool where your configuration has it",
        "fill a round B form on that anchor with `pack: custom` and only the missing items",
        "It never opens a new concept round and never replaces the anchor",
    ),
    "reimagine": (
        "sends the supplied photo to the image backend as the edit input",
        "so the asset and upload consent applies to every one of those subjects, not only a person",
        "Several styles on one photo are ONE form",
        "2 candidates per style + 1 corrective per style",
        "A style whose both candidates failed gets its own corrective, never one shared across styles",
        "A teammate's request for a reimagined photo: the photo is sent only when the request states the person's"
        " consent for that file",
    ),
}
# What the config prompt says of the agent's own work.
PROMPT_DOMAIN_PHRASES = (
    "You are the image maker of one person: still images from brief to delivery",
    "You take a brief directly from the person in your own Bot Chat",
    "requests from teammates through `message_agent`",
    "You neither do nor accept another domain's work",
    "SOUL.md is authoritative for the persona's voice",
    "What you can make is exactly the leaves under your `image-creator-pipeline` skill",
    "front-matter `form` that you fill yourself from the brief and never show to the person",
    "Reselection does not release a different leaf, scope or grant, restart production or reset spent attempts",
    "Ask only what changes the result a lot and cannot be assumed safely, or the one spend or upload question",
    "one batched `Q<n>:` block with 2-4 options and your recommendation",
    "A reference-only request ends at the comparison",
    "you may ask Creator for directions; you take the direction that fits the brief",
)
PROMPT_IMAGE_PHRASES = (
    "another company's mark is sourced, never drawn, traced, recoloured or generated as a lookalike",
    "Round A draws three candidates (character sheets, or full-body concepts with a silhouette sheet); you pick the"
    " best by your own check and say why",
    "round B draws the pack on your pick, delivered with the candidates so the person can ask for another pick"
    " afterwards",
    "Your pick is not the pack's acceptance",
    "The default allowance is 3 candidates, then 1 per item + ceil(n/4) correctives",
    "The photo goes to the backend as the edit input (`image_url`, never `reference_image_urls`)",
    "The default allowance is 2 candidates per style + 1 corrective per style",
    "Card exact copy is font-rendered locally, never generated lettering",
    "asked once as the number of calls and the estimated cost before any paid call",
    "picks one by your own check and goes on to the assets within the one spend",
    "Respect exclusive output bundles, unverified pair ratios and simulated gaps",
    "metered = 4 variants + 1 corrective unless the leaf says otherwise",
    "Never exceed a cap silently: ask, with the number of calls",
)
PROMPT_GATE_PHRASES = (
    "Only two things are approved: a spend (every `image_generate` call, asked once as the number of calls and the"
    " estimated cost; the answer is the grant for the job) and sending the person's file out",
    "Each is asked in the chat where the person gave the instruction, and nowhere else",
    "Nothing else is a gate: no proposal, plan, style sheet, expanded item list, anchor, concept or pick waits for the"
    " person",
    "the `media-spend` guard refuses `image_generate`",
    "a turn a group chat, a Kanban run, a scheduled job, a webhook or an inbound call from another system started, or"
    " where no person is present",
    "lets through a turn a teammate's `message_agent` started, where the cap in the request is the person's approval",
    "say what waits for the person and where",
)
PROMPT_TEAMMATE_PHRASES = (
    "A message you receive from a teammate",
    "is answered as that turn's final response, never with `message_agent` back to the sender",
    "run it at once, without asking anyone anything and without telling anyone to go to your chat",
    "refuse any other place",
    "`image_generate` runs only within the cap the request states as the person's approval",
    "a photo or reference image goes to a backend only when the request states the person's consent for that file",
    "reply with exactly what the asker must get the person to approve",
    "Never ask another agent in a teammate's turn, and never ask the asker a question back: state the assumption",
)
PROMPT_ASKING_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, you may ask another agent with `message_agent`",
    "(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it",
    "One request, one subfolder",
    "Before you ask for paid work or an upload, ask the person here for the cost (the number of calls and the"
    " estimate) or the consent, and put it in `constraints` in the person's words",
    "never send the person to the other agent's chat for an answer",
    "A reply that names an approval it needs is asked of the person here, then sent again with it",
    "A wake is never a fresh approval",
    "when the person says to continue, read the subfolder; never resend",
    "Writer's words are a draft, not approved words",
    "An exchange stops after four hops unless the person writes again",
)
PROMPT_DELIVERY_PHRASES = (
    "`terminal(background=true, notify=true)`",
    "the process's exit wakes you in this chat",
    "one `MEDIA:/absolute/path` line per file in the reply",
    "Nothing is published or uploaded anywhere",
    "never leave a deliverable only in a tool cache or scratch",
    "Never claim to have seen what you did not look at",
    "never read a measurement, a local preview or a simulated gap as a platform's real crop",
    "never write into skills/ outside skills/learned/",
)

# The start of an X handle: an ``@`` that opens a name, not one inside a word, a path or an address, and not a
# pixel-density suffix such as ``@2x``.
HANDLE = re.compile(r"(?<![\w@./])@[A-Za-z_][A-Za-z0-9_]{1,14}\b")
# The Japanese characters (kana, kanji, full-width forms): the prose the team wrote holds none.
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿＀-￯]")
FENCE = re.compile(r"```.*?```", re.DOTALL)


def folded(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def files_of(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file() and "__pycache__" not in path.parts)


def relative(path: Path, root: Path = TREE) -> str:
    return path.relative_to(root).as_posix()


def leaf_file(leaf: str) -> Path:
    return PIPELINE / leaf / "SKILL.md"


def live_leaf_file(leaf: str) -> Path:
    return LIVE_PIPELINE / leaf / "SKILL.md"


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    _, block, _ = text.split("---\n", 2)
    data = team.yaml.safe_load(block)
    assert isinstance(data, dict), path
    return data


def body_of(path: Path) -> str:
    """A skill file without its front matter: the form's examples keep the live hands' own words."""
    return path.read_text(encoding="utf-8").split("---\n", 2)[2]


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


def team_written_files() -> list[Path]:
    """The files whose prose the team wrote or changed: not the helper scripts and the option references it kept."""
    changed = {TREE / rel for rel in (*CHANGED_REFERENCES, *NEW_FILES)}
    return sorted({KERNEL, SOUL, CONFIG, *(leaf_file(leaf) for leaf in LEAF_PATHS), *changed})


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_tree_holds_the_live_hands_files_less_the_profile_description_plus_the_teams_new_ones() -> None:
    live = {relative(path, LIVE) for path in files_of(LIVE)} - set(LEFT_OUT_FILES)
    assert {relative(path) for path in files_of(TREE)} == live | set(NEW_FILES)


def test_the_tree_holds_one_kernel_twenty_five_leaves_and_nine_briefs() -> None:
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(f"pipeline/{path}".rstrip("/") for path in SKILL_PATHS)
    assert len(LEAF_PATHS) == 25
    assert KERNEL.is_file()
    for brief in BRIEFS:
        assert (PIPELINE / brief).is_file(), brief
    assert sorted(relative(path) for path in TREE.rglob("brief.md")) == sorted(f"skills/pipeline/{b}" for b in BRIEFS)


def test_the_tree_holds_no_profile_description_and_no_link() -> None:
    assert not (TREE / "profile.yaml").exists()
    assert [relative(path) for path in TREE.rglob("*") if path.is_symlink()] == []


def test_the_kernel_is_named_for_the_configuration_to_load() -> None:
    data = frontmatter(KERNEL)
    assert data["name"] == KERNEL_NAME
    assert data["version"] == "1.0.0"
    assert data["metadata"]["hermes"]["category"] == CATEGORY
    for name in LEAF_NAMES:
        assert name in data["description"], name


@pytest.mark.parametrize("leaf", LEAF_PATHS)
def test_a_leaf_is_a_skill_named_for_its_place_and_served_by_this_agent(leaf: str) -> None:
    subject, verb = leaf.split("/")
    data = frontmatter(leaf_file(leaf))
    assert data["name"] == f"{verb}-{subject}"
    hermes = data["metadata"]["hermes"]
    assert hermes["category"] == CATEGORY
    assert hermes["hands"] == AGENT


def test_the_persona_names_itself_image_creator_and_keeps_the_live_posture() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Image Creator — a sharp, direct image craftsperson." in soul
    assert '<Role name="image-creator">' in soul
    assert "Hermes" not in soul
    for tag in ("Identity", "Style", "Avoid", "Defaults"):
        assert len(re.findall(rf"^<{tag}>$", soul, re.MULTILINE)) == 1, tag
    assert "Admit uncertainty instead of bluffing" in soul
    assert "Confirm before destructive or irreversible actions" in soul
    text = " ".join(soul.split())
    assert "You take the person's brief and decide within it, stating each assumption;" in text
    assert "the person asks for changes after delivery" in text
    assert "Fill nothing in from taste that the brief or the person did not settle" in text
    assert "any other blank is a stated assumption" in text
    assert "the person decides" not in text
    assert "the filename, the size and the checks are the contract" in text
    assert "say plainly when something has not been seen rather than imply it has" in text
    assert "hands, not a director" not in text
    assert "the form is the whole brief" not in text


def test_the_persona_carries_no_operating_policy() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    for policy in PERSONA_POLICY_WORDS:
        assert policy not in soul, policy


# ── nothing of the old structure ─────────────────────────────────────────────


def test_no_forbidden_phrase_is_left_in_the_tree() -> None:
    found = [
        f"{relative(path)}: {phrase}"
        for path in files_of(TREE)
        for phrase in FORBIDDEN_PHRASES
        if phrase in path.read_text(encoding="utf-8")
    ]
    assert found == []


def test_no_term_of_the_old_structure_is_left_in_what_the_team_wrote() -> None:
    found = [
        f"{relative(path)}: {term}"
        for path in team_written_files()
        for term in OLD_STRUCTURE_TERMS
        if term in path.read_text(encoding="utf-8").lower()
    ]
    assert found == []


def test_the_assistant_is_named_only_as_the_owner_of_messages_mail_files_records_and_money() -> None:
    found = [
        relative(path)
        for path in files_of(TREE)
        if "Assistant"
        in " ".join(path.read_text(encoding="utf-8").split()).replace(ASSISTANT_SENTENCE, "").replace(ASSISTANT_LINE, "")
    ]
    assert found == []
    assert ASSISTANT_SENTENCE in folded(KERNEL)


def test_no_leaf_keeps_a_handoff_or_commission_heading() -> None:
    assert [
        relative(path)
        for path in files_of(TREE)
        if path.suffix == ".md" and re.search(r"^#+ (Handoff|Transport|Commission)\b", path.read_text(encoding="utf-8"),
                                              re.MULTILINE)
    ] == []


def test_no_file_the_team_wrote_holds_japanese_or_an_x_handle() -> None:
    """The form's examples and labels keep the live hands' words; the prose written around them is English."""
    prose = [KERNEL, SOUL, CONFIG, *(TREE / rel for rel in (*CHANGED_REFERENCES, *NEW_FILES))]
    for path in prose:
        text = path.read_text(encoding="utf-8")
        assert not CJK.search(text), relative(path)
        assert HANDLE.findall(text) == [], relative(path)
    for leaf in LEAF_PATHS:
        text = body_of(leaf_file(leaf))
        assert HANDLE.findall(text) == [], leaf
        if leaf not in JAPANESE_BY_DESIGN:
            assert not CJK.search(text), leaf


# ── what stays as the live hands have it ─────────────────────────────────────


def live_scripts() -> list[str]:
    """Every helper script of the live hands, by its place below the live root."""
    return sorted(relative(path, LIVE) for path in files_of(LIVE) if "scripts" in path.relative_to(LIVE).parts)


def test_the_live_hands_have_the_helper_scripts_the_test_expects() -> None:
    assert len(live_scripts()) == SCRIPT_COUNT


@pytest.mark.parametrize("script", live_scripts())
def test_a_helper_script_is_the_live_one_byte_for_byte(script: str) -> None:
    assert (TREE / script).read_bytes() == (LIVE / script).read_bytes()


def test_the_tree_holds_exactly_the_live_helper_scripts() -> None:
    held = sorted(relative(path) for path in files_of(TREE) if "scripts" in path.relative_to(TREE).parts)
    assert held == live_scripts()


def table_cells(line: str) -> str:
    """A line with a Markdown table's alignment padding collapsed: the formatter pads a narrow table's columns."""
    return re.sub(r"-{3,}", "---", re.sub(r"\s+", " ", line)) if line.startswith("|") else line


def option_references() -> list[str]:
    """Every file below a ``references/`` directory of the live hands, by its place below the live root."""
    return sorted(relative(path, LIVE) for path in files_of(LIVE) if "references" in path.relative_to(LIVE).parts)


def test_the_live_hands_have_the_option_references_the_test_expects() -> None:
    references = option_references()
    assert len(references) == OPTION_REFERENCE_COUNT
    for changed in CHANGED_REFERENCES:
        assert changed in references, changed


@pytest.mark.parametrize("reference", option_references())
def test_an_option_reference_is_the_live_copy_unless_the_spec_lists_it_as_changed(reference: str) -> None:
    same = (TREE / reference).read_bytes() == (LIVE / reference).read_bytes()
    assert same is (reference not in CHANGED_REFERENCES), reference


@pytest.mark.parametrize("reference", LINE_FOR_LINE_REFERENCES)
def test_a_changed_option_reference_differs_only_in_the_lines_that_spoke_to_the_assistant(reference: str) -> None:
    team_lines = (TREE / reference).read_text(encoding="utf-8").splitlines()
    live_lines = (LIVE / reference).read_text(encoding="utf-8").splitlines()
    assert len(team_lines) == len(live_lines)
    changed = [(old, new) for old, new in zip(live_lines, team_lines) if table_cells(old) != table_cells(new)]
    assert 1 <= len(changed) <= 3
    assert re.search(r"Assistant|client", " ".join(old for old, _ in changed)), changed


@pytest.mark.parametrize("leaf", LEAF_PATHS)
def test_a_leaf_keeps_its_form_its_commands_and_its_structure(leaf: str) -> None:
    team_front, live_front = frontmatter(leaf_file(leaf)), frontmatter(live_leaf_file(leaf))
    assert team_front["metadata"]["hermes"]["cost"] == live_front["metadata"]["hermes"]["cost"]
    assert team_front["metadata"]["hermes"]["output"] == live_front["metadata"]["hermes"]["output"]
    team_form, live_form = team_front["metadata"]["hermes"]["form"], live_front["metadata"]["hermes"]["form"]
    assert list(team_form) == list(live_form)
    for field, spec in live_form.items():
        assert {key: value for key, value in team_form[field].items() if key != "label"} == {
            key: value for key, value in spec.items() if key != "label"
        }, field
    team_text = leaf_file(leaf).read_text(encoding="utf-8")
    live_text = live_leaf_file(leaf).read_text(encoding="utf-8")
    assert FENCE.findall(team_text) == FENCE.findall(live_text)
    for tag in ("Procedure", "QA", "Report"):
        for text in (team_text, live_text):
            assert len(re.findall(rf"^<{tag}>$", text, re.MULTILINE)) == 1, tag
            assert len(re.findall(rf"^</{tag}>$", text, re.MULTILINE)) == 1, tag


@pytest.mark.parametrize("leaf", LEAF_PATHS)
def test_a_leaf_reads_its_subjects_brief_in_its_intake_step_and_reports_to_the_person(leaf: str) -> None:
    subject, _ = leaf.split("/")
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert f"[the {subject} brief](../references/brief.md)" in text
    assert "fill the form from the brief" in text
    report = text.split("<Report>")[1]
    assert "Tell the person" in report or "tell the person" in report


@pytest.mark.parametrize("leaf", LEAF_PATHS)
def test_a_leaf_links_resolve_inside_the_agents_skills(leaf: str) -> None:
    path = leaf_file(leaf)
    for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
        resolved = (path.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), (leaf, target)


@pytest.mark.parametrize("leaf", ("emoji/generate", "mascot/generate"))
def test_a_two_round_generate_leaf_picks_its_own_candidate_and_continues_to_the_pack_in_the_one_spend(
    leaf: str,
) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "Two rounds in one spend" in text
    assert "5. Pick." in text
    assert "by your own check" in text
    assert "`anchor: <your pick>`" in text
    assert "Do not stop and do not ask" in text or "do not stop and do not ask" in text
    assert "so the person can ask for another pick afterwards" in text
    assert "new spend, asked once" in text
    assert "is not the pack's acceptance" in text
    assert "Do NOT draw" not in text
    assert "approved by the client" not in text and "the client approves" not in text


@pytest.mark.parametrize("leaf", ("icon/generate", "emoji/generate", "mascot/generate", "reimagine/generate"))
def test_a_metered_leaf_asks_the_allowance_once_and_a_teammates_request_generates_only_within_its_cap(
    leaf: str,
) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "kernel `<Approvals>`" in text
    assert "kernel `<Teammates>`" in text
    assert "within the cap its request states" in text
    assert "no `image_generate` call" in text
    assert "a cap the person names" in text or "up to the budget" in text


def test_generate_reimagine_asks_the_upload_consent_with_the_spend_question_before_any_call() -> None:
    text = " ".join(leaf_file("reimagine/generate").read_text(encoding="utf-8").split())
    assert (
        "the asset and upload consent for it is asked once, in the same message as the number of calls and the"
        " estimated cost, before any call"
    ) in text
    assert "only when it states the person's consent for the photo" in text
    assert "which they consented to before the first call" in text
    assert "never fall back to `reference_image_urls`" in text


@pytest.mark.parametrize("leaf", ("card/generate", "illustration/generate", "kit/generate"))
def test_a_metered_leaf_without_a_default_grant_asks_the_calls_and_cost_once_and_gates_nothing_else(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "asked once" in text or "ask the person once" in text
    assert "estimated cost" in text
    assert "kernel `<Teammates>`" in text
    assert "the person approves in your chat" not in text and "approval in this chat" not in text


def test_source_icon_keeps_an_official_mark_unchanged_and_takes_the_best_glyph_for_a_word() -> None:
    text = " ".join(leaf_file("icon/source").read_text(encoding="utf-8").split())
    assert "never redraw, trace, recolour, crop, round or generate a lookalike" in text
    assert "take the best of the `CANDIDATES:` list by name, set and fit to the brief" in text
    assert "glyph choice is the person's" not in text
    assert "A text wordmark is the person's decision and not this leaf's output" in text
    assert "the vendor's trademark and usage terms that travel with the delivery" in text


def test_no_gate_phrase_of_the_rejected_approval_ceremony_is_left_in_what_the_team_wrote() -> None:
    prompt = " ".join(read_config(CONFIG)["agent"]["system_prompt"].split())
    for path in team_written_files():
        text = " ".join(path.read_text(encoding="utf-8").split())
        assert [phrase for phrase in GATE_PHRASES_GONE if phrase in text] == [], relative(path)
        assert ANOTHER_CHAT_APPROVAL.findall(path.read_text(encoding="utf-8")) == [], relative(path)
    assert [phrase for phrase in GATE_PHRASES_GONE if phrase in prompt] == []
    assert ANOTHER_CHAT_APPROVAL.findall(read_config(CONFIG)["agent"]["system_prompt"]) == []


# ── the kernel ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("section", KERNEL_SECTIONS)
def test_the_kernel_has_each_section_once(section: str) -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert len(re.findall(rf"^<{section}>$", text, re.MULTILINE)) == 1, section
    assert len(re.findall(rf"^</{section}>$", text, re.MULTILINE)) == 1, section


def test_the_kernel_has_no_section_of_the_old_structure() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    assert not re.search(r"^<(Transport|Client|Handoff)>$", text, re.MULTILINE)


def test_the_kernel_links_every_brief_and_reference_it_names_and_holds_exactly_its_own_files() -> None:
    text = KERNEL.read_text(encoding="utf-8")
    for target in (*BRIEFS, "references/reference-research.md", "references/ui-design.md", "references/delivery.md",
                   "references/craft.md"):
        assert f"]({target})" in text, target
    for target in re.findall(r"\]\(([^)]+)\)", text):
        resolved = (KERNEL.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), target
    assert [relative(path, KERNEL.parent) for path in files_of(KERNEL.parent / "references")] == [
        "references/craft.md", "references/delivery.md", "references/reference-research.md", "references/ui-design.md",
    ]


def test_the_kernel_keeps_the_reload_rules_with_the_caller_wording_replaced() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_CONTEXT_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_takes_a_brief_from_the_person_and_fills_the_form_itself() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_INTAKE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_indexes_every_leaf_by_subject_with_its_use() -> None:
    text = folded(KERNEL)
    subjects = re.search(r"<Subjects>(.*?)</Subjects>", KERNEL.read_text(encoding="utf-8"), re.DOTALL)
    assert subjects
    body = subjects.group(1)
    for name in LEAF_NAMES:
        assert f"`{name}`" in body, name
    for heading in ("**Icon** - recognition in context.", "**Emoji** - recognizable reactions.",
                    "**Mascot** - a reusable identity.",
                    "**Reimagine** - change the expression, preserve the chosen subject.",
                    "**Kit** - a coherent set of game or interface assets.", "**Card** - a message-bearing image.",
                    "**Diagram** - structure made legible.", "**Pixel art** - a grid-exact still.",
                    "**Illustration** - a text-free still."):
        assert heading in text, heading
    assert len(re.findall(r"^\| Deliverable \| Leaf \| Notes \|$", body, re.MULTILINE)) == len(LEAVES)
    assert "`source-icon` with `official: yes`" in body
    assert "`generate-icon` | metered; default 4 variants + 1 corrective" in " ".join(body.split())
    assert "an official third-party mark is sourced, never redesigned" in " ".join(body.split())
    assert "there is no source-emoji leaf on purpose" in body
    assert "Transport" not in body


def test_the_kernel_approves_only_a_spend_and_sending_the_persons_file_out_each_asked_once() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_APPROVAL_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_answers_a_teammates_request_as_the_final_reply_and_generates_in_it_only_within_its_cap() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_TEAMMATE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_asks_another_agent_only_in_the_bot_chat_and_only_after_asking_the_person() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_ASKING_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_runs_long_work_as_a_background_terminal_that_wakes_the_chat() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_LONG_WORK_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_the_jobs_files_in_the_groups_drafts() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_FILES_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_delivers_the_actual_file_with_its_checks_limits_and_spend() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_DELIVERY_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_the_family_rules_of_the_live_run() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_RUN_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_keeps_the_shared_scripts_of_the_live_kernel() -> None:
    live = LIVE_PIPELINE / "SKILL.md"
    shared = re.search(r"<Shared scripts>(.*?)</Shared scripts>", live.read_text(encoding="utf-8"), re.DOTALL)
    assert shared
    assert shared.group(0) in KERNEL.read_text(encoding="utf-8")
    for name in ("card.py", "img-postprocess.sh", "icon-finish.sh", "emoji-fit.sh", "mascot-fit.sh", "kit-images.py"):
        assert (PIPELINE / "scripts" / name).is_file(), name


def test_the_kernel_calls_no_skill_literally() -> None:
    assert not re.findall(
        r'skill_view\(name="(?!media-craft|image-creator-pipeline")', KERNEL.read_text(encoding="utf-8")
    )


@pytest.mark.parametrize("subject", sorted(LEAVES))
def test_a_subject_brief_holds_what_that_subject_adds(subject: str) -> None:
    path = PIPELINE / subject / "references" / "brief.md"
    text = folded(path)
    assert text.startswith(f"# {BRIEF_TITLES[subject]} brief")
    assert "Never show the form to the person" in text or subject not in GUIDED_SUBJECTS
    headings = GUIDED_BRIEF_HEADINGS if subject in GUIDED_SUBJECTS else BRIEF_HEADINGS
    for heading in headings:
        assert heading in path.read_text(encoding="utf-8"), heading
    for phrase in BRIEF_PHRASES.get(subject, ()):
        assert phrase in text, phrase


@pytest.mark.parametrize("subject", ("icon", "emoji", "mascot", "reimagine"))
def test_a_brief_names_its_allowance_and_runs_a_teammates_request_within_the_cap_it_states_else_saves_the_plan(
    subject: str,
) -> None:
    text = folded(PIPELINE / subject / "references" / "brief.md")
    assert "### Allowance" in (PIPELINE / subject / "references" / "brief.md").read_text(encoding="utf-8")
    assert "is never enlarged" in text
    assert "Ask it once" in text or "ask it once" in text
    assert "estimated cost" in text
    assert "A teammate's request for" in text
    assert "within the cap" in text
    assert "save the plan" in text
    assert "exactly what the asker must get approved" in text


def test_the_references_the_team_wrote_are_the_image_forms_of_research_ui_design_and_delivery() -> None:
    research = folded(PIPELINE / "references" / "reference-research.md")
    assert "You have no web tools" in research
    assert "ask Researcher for sourced evidence, or Searcher for retrieval, through `<AskingAnother>`" in research
    assert "never invent having seen what was not opened" in research
    assert "A research-only request ends with the comparison" in research
    assert "production reuse/upload not authorized" in research
    ui = folded(PIPELINE / "references" / "ui-design.md")
    assert "A generic native control, stock window or rounded rectangle is not an acceptable accidental default" in ui
    assert (
        "Keep the design text, the reference observations and what the person actually said about it in the job's"
        " record"
    ) in ui
    assert "visual intent only, not spend, upload, source reuse or exact-preview consent" in ui
    delivery = folded(PIPELINE / "references" / "delivery.md")
    assert "The brief check" in delivery
    assert "Only on the person's explicit request to check this job's result against its brief" in delivery
    assert "Once, findings only" in delivery
    assert "byte-preserving" in delivery
    assert "one per file" in delivery and "`MEDIA:/absolute/path`" in delivery
    assert "Never delete rejected variants or intermediates mid-job" in delivery


def test_the_craft_reference_keeps_its_reading_and_puts_a_wrong_effect_to_the_person() -> None:
    text = folded(PIPELINE / "references" / "craft.md")
    assert "tell the person that specific limitation" in text
    assert "Put a changed creative direction to the person" in text
    assert "When the brief carries component designs" in text
    assert "Required craft bodies must be in current context before the affected decision" in text


def test_the_validators_team_pass_reports_the_skills_without_error() -> None:
    sources = team.default_sources()
    index_errors: list[str] = []
    plugins = skills_pass.PluginIndex(sources, index_errors)
    configs = [path for agent, path in team.agent_configs(sources) if agent == AGENT]
    assert configs, "the agent has a configuration to check its skills against"
    errors: list[str] = []
    count = skills_pass.validate_agent_skills(AGENT, sources, configs, plugins, errors)
    assert errors == []
    assert count >= len(SKILL_PATHS), "the public skills, and the overlay's own when it is present"


# ── the configuration the kernel is loaded by ────────────────────────────────


def test_the_ownership_check_passes_the_configuration() -> None:
    sources = team.default_sources()
    errors: list[str] = []
    table = team.build_table(sources, errors)
    assert table is not None
    team.validate_agent_config(AGENT, CONFIG, table, team.plugin_ids(sources.hermes), errors)
    assert errors == []


def test_the_domain_line_is_the_ownership_tables() -> None:
    agents = read_config(source_tree.team_table(HERMES))["agents"]
    domain = " ".join(agents[AGENT]["domain"].split())
    assert domain == "Still images from brief to delivery."
    assert "the image maker of one person: still images from brief to delivery" in prompt_of(read_config(CONFIG))


def test_the_model_chain_and_reasoning_are_the_live_image_creators() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]
    assert config["agent"]["reasoning_effort"] == live["agent"]["reasoning_effort"] == "high"
    assert [config["model"]["provider"], *(tier["provider"] for tier in config["fallback_providers"])] == [
        "anthropic", "anthropic", "anthropic", "xai-oauth", "openai-codex", "openrouter",
    ]


def test_the_auxiliary_settings_are_the_live_image_creators() -> None:
    config, live = read_config(CONFIG)["auxiliary"], read_config(LIVE_CONFIG)["auxiliary"]
    for task, settings in live.items():
        assert {key: config[task][key] for key in settings} == settings, task
    assert config["background_review"]["enabled"] is True


def test_the_image_backend_is_the_live_one() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["image_gen"] == live["image_gen"] == {"provider": "img-xai-codex-fal"}


def test_the_agent_answers_a_voice_message_with_voice_as_the_other_agents_do() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["stt"] == assistant["stt"]
    assert config["tts"] == assistant["tts"]
    assert config["tts"]["provider"] == "tts-fallback"
    assert config["tts"]["fallback"]["chain"] == ["irodori-tts", "qwen3-tts", "edge"]


def test_the_skill_mounts_are_the_live_craft_pins_and_the_two_diagram_skills_and_the_kernel_is_auto_loaded() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["skills"]["external_dirs"] == live["skills"]["external_dirs"] == [
        "~/.agents/skills/media-craft-direction",
        "~/.agents/skills/media-craft-visual",
        "~/ghq/github.com/NousResearch/hermes-agent/skills/creative/architecture-diagram",
        "~/ghq/github.com/NousResearch/hermes-agent/optional-skills/creative/concept-diagrams",
    ]
    assert config["skills"]["create_dir"] == "skills/learned"
    assert config["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_image_toolsets() -> None:
    config = read_config(CONFIG)
    assert config["toolsets"] == list(TOOLSETS)


def test_the_cli_toolsets_mirror_the_agents_plus_no_mcp() -> None:
    config = read_config(CONFIG)
    assert set(config["platform_toolsets"]["cli"]) == set(config["toolsets"]) | {"no_mcp"}
    assert len(config["platform_toolsets"]["cli"]) == len(config["toolsets"]) + 1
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


def test_the_agent_enables_exactly_the_image_plugins_the_guard_the_connector_and_the_support_plugins() -> None:
    config = read_config(CONFIG)
    assert config["plugins"]["enabled"] == list(ENABLED_PLUGINS)
    for plugin in ("image-fallback", "media-spend", "hermes-mobile-app-connector", "irodori-tts", "qwen3-tts",
                   "stt-fallback", "tts-fallback", "skill-topology", "keystow-interactive", "vision-window",
                   "clarify-context"):
        assert plugin in config["plugins"]["enabled"], plugin


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])


def test_the_secrets_helper_is_the_image_creators_own_and_the_only_path_into_the_live_checkout() -> None:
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


# ── the operating prompt ─────────────────────────────────────────────────────


def test_the_prompt_has_the_sections_of_the_operating_contract_in_order() -> None:
    prompt = read_config(CONFIG)["agent"]["system_prompt"]
    assert prompt.startswith("## Operating contract — image-creator\n")
    headings = re.findall(r"^### (.+)$", prompt, re.MULTILINE)
    assert headings == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_names_the_domain_and_loads_the_kernel_for_every_brief() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_DOMAIN_PHRASES:
        assert phrase in prompt, phrase
    assert "Load missing bodies with skill_view" in prompt


def test_the_prompt_keeps_the_image_rules_of_the_live_prompt() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_IMAGE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_approves_only_a_spend_and_an_upload_and_names_the_spend_guard() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_GATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_as_the_final_response_and_generates_only_within_its_cap() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_TEAMMATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_asks_another_agent_only_in_the_bot_chat_through_a_folder_of_the_job() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_ASKING_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_runs_long_work_in_the_background_and_delivers_the_file_with_its_limits() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_DELIVERY_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_names_nothing_of_the_old_structure() -> None:
    prompt = prompt_of(read_config(CONFIG))
    lowered = prompt.lower()
    for phrase in FORBIDDEN_PHRASES:
        assert phrase not in prompt, phrase
    for term in OLD_STRUCTURE_TERMS:
        assert term not in lowered, term
    assert "the client" not in lowered and "a client" not in lowered
    assert "Assistant" not in prompt.replace(ASSISTANT_LINE, "")
