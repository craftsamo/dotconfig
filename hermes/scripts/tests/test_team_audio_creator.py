"""Audio Creator's tree of the agent team: the kernel, its fourteen leaves and four subject briefs, its references and
helper scripts, its configuration and its operating prompt.

Reads the real tree under ``agents/audio-creator/`` and the live hands under ``profiles/audio-creator/``; nothing is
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

AGENT = "audio-creator"
TREE = source_tree.team_dir(HERMES) / AGENT
LIVE = source_tree.live_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
PIPELINE = SKILLS / "pipeline"
LIVE_PIPELINE = LIVE / "skills" / "pipeline"
KERNEL = PIPELINE / "SKILL.md"
KERNEL_NAME = "audio-creator-pipeline"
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
    "speech": ("generate", "edit", "analyze"),
    "sfx": ("create", "generate", "edit", "analyze"),
    "music": ("create", "generate", "edit", "analyze"),
    "mix": ("create", "edit", "analyze"),
}
LEAF_PATHS = tuple(f"{subject}/{verb}" for subject, verbs in LEAVES.items() for verb in verbs)
LEAF_NAMES = tuple(f"{verb}-{subject}" for subject, verbs in LEAVES.items() for verb in verbs)
BRIEFS = tuple(f"{subject}/references/brief.md" for subject in LEAVES)
BRIEF_TITLES = {"speech": "Speech", "sfx": "SFX", "music": "Music", "mix": "Mix"}
SKILL_PATHS = ("", *LEAF_PATHS)
# The files the team's tree holds that the live hands do not: the kernel's two references and one brief per subject.
NEW_FILES = ("skills/pipeline/references/reference-research.md", "skills/pipeline/references/delivery.md",
             *(f"skills/pipeline/{brief}" for brief in BRIEFS))
# The live files the tree leaves out: the roster generates the profile description.
LEFT_OUT_FILES = (".no-bundled-skills", "profile.yaml")
# The option references that differ from the live copy, because they spoke to the Assistant.
CHANGED_REFERENCES = (
    "skills/pipeline/references/craft.md",
    "skills/pipeline/sfx/generate/references/engine.md",
    "skills/pipeline/music/generate/references/engine.md",
    "skills/pipeline/music/generate/references/ending/resolve.md",
)
# The most lines a changed option reference may differ from the live copy: the Assistant or client wording, and the
# sfx fal engine's spend approval line (the person's spend approval of a cap and an estimate, asked once).
CHANGED_REFERENCE_LINE_LIMIT = 5
# Every file below a ``references/`` directory of the live hands: the kernel's craft reading and the leaves' options.
OPTION_REFERENCE_COUNT = 47
# The helper scripts are the live ones, byte for byte; two carry the same neutral wording in both copies.
SCRIPT_NAMES = ("mix-media.py", "music-media.py", "music_plan.py", "prosody-ja.py", "sfx-media.py", "speech-media.py")
OLD_SCRIPT_STRINGS = (
    "The Assistant must relay", "through the Assistant", "Assistant-relayed", "client's approval in the same work",
)
NEW_SCRIPT_STRINGS = {
    "music_plan.py": (
        "The person's actual approval in the\nsame conversation releases the work",
        "Approve this exact proposal before audio work. ",
        "proposal hash differs from the approved proposal",
    ),
    "mix-media.py": (
        "The person's approval in the same conversation releases a render.",
        "Approve these exact bytes before rendering. ",
    ),
}

CATEGORY = "hands"
# The plugins the agent enables, in the order its configuration lists them.
ENABLED_PLUGINS = (
    "character-voice", "audio-analyze", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "sfx-gen",
    "music-gen", "media-spend", "skill-topology", "keystow-interactive", "clarify-context", "vision-window",
    "hermes-mobile-app-connector",
)
TOOLSETS = (
    "terminal", "file", "tts", "sfx_gen", "music_gen", "audio_analyze", "skills", "memory", "clarify",
)
# What belongs to another agent's domain: none of it is Audio Creator's.
FOREIGN_TOOLSETS = (
    "web", "vision", "video", "browser", "cronjob", "x_search", "note_access", "youtube_access", "todo",
    "session_search", "computer_use", "screen_listen", "workspace_repos", "workspace_registry", "workspace_drafts",
    "session_history", "characters", "specialist", "connections", "image_gen", "video_gen", "writing-tools-text",
    "delegation", "stripe_access", "evm_access", "solana_access", "hyperliquid_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "x-tools", "substack-tools", "google-tools", "image_gen", "video_gen", "cloudflare-tools",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "signal-tools",
    "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools", "github-tools", "git-tools",
    "writing-tools", "writing-tools-guard", "characters", "specialist-call", "image-fallback", "video-fallback",
    "note-access", "youtube-access", "x-tools", "x-tools-guard", "substack-tools", "substack-tools-guard",
    "google-tools", "google-tools-guard", "cron-manifests", "stripe-access", "cloudflare-tools",
    "cloudflare-tools-guard", "video-analyze-mimo", "cascade",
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
    "Delivery", "Run",
)
# Operating policy words the persona must not carry.
PERSONA_POLICY_WORDS = ("message_agent", "skill_view", "clarify", "media-spend", "Writer", "Video Creator")
# The memory settings the agent shares with the Assistant's.
SHARED_MEMORY_KEYS = ("write_approval", "memory_char_limit", "user_char_limit")

# The approval ceremony the person rejected: none may stay in what the team wrote (any case, whitespace folded).
APPROVAL_CEREMONY_PHRASES = (
    "approves in your chat", "approves it in your chat", "approve in your chat", "in audio creator's chat",
    "in audiocreator's chat", "awaiting approval", "the person approves the exact", "ask for approval", "words a teammate brings", "approved in that agent's chat",
    "approve something in the other agent's chat", "approve anything in the other agent's chat", "stop: end the turn", "approves the proposal",
)

# Phrases of the structure the team replaces: none may stay in any file of the tree.
FORBIDDEN_PHRASES = (
    "specialist_call", 'kind="work"', 'kind="inquiry"', "resident session", "Turn budget", "A2A", "a2a",
    "the Assistant relays", "Assistant-relayed", "relayed by the Assistant", "through the Assistant",
    "back to the Assistant", "for the Assistant", "the Assistant must", "the Assistant's",
)
# More of the old structure, refused as plain substrings (any case) in the kernel, the briefs, the leaves, the
# references the team wrote, the prompt and the persona. The option references the live copy shares are not scanned
# for "client": they stay byte-identical on purpose.
OLD_STRUCTURE_TERMS = (
    "specialist", "resident", "the assistant relays", "caller", "the commission", "a filled form", "reply window",
    "work conversation", "relay ",
)
# The only sentence of the tree that names the Assistant: the owner of messages, mail, files, records and money
# (the kernel's capitalized, the prompt's after a semicolon).
ASSISTANT_LINE = "the Assistant takes messages, mail, files, records and money"
ASSISTANT_SENTENCE = "The Assistant takes messages, mail, files, records and money"

KERNEL_CONTEXT_PHRASES = (
    "An unreleased change (another leaf, engine, voice, words or grant) goes back to the person as a question,"
    " never a substitution",
    "Creator reads the forms and only you execute a procedure",
    "a subject's brief is `${HERMES_SKILL_DIR}/<subject>/references/brief.md` from this kernel",
    "`${HERMES_SKILL_DIR}/../references/brief.md` from a leaf",
    "Loading instructions never restarts production, restores spent attempts or changes approval, engine, inputs or"
    " budget",
)
KERNEL_INTAKE_PHRASES = (
    "You take a brief from the person in your own chat (your Bot Chat, another app chat or the CLI), or a request"
    " from a teammate delivered by `message_agent`",
    "fill the leaf's form yourself from what the brief settles",
    "**Infer before you ask.**",
    "**Ask only what changes the result a lot and cannot be assumed, or a spend or an upload**",
    "never with the form's field names",
    "One batched `Q<n>:` block with 2-4 options and your recommendation",
    "where `clarify` is available, use it for a question that has options to pick from",
    "Any other blank you fill with your recommendation and state as an assumption in your reply",
    "**Keep three things apart:** what the person decided, what you suggest, and what is still open",
    "A reference-only request ends at the comparison",
    "A settled small fix or an exact trim gets no design phase",
    "you may ask Creator for directions (<AskingAnother>); you decide from the brief and Creator's recommendation,"
    " and say which direction you took",
    "**`no skill fits`** is said plainly to the person",
    "**Not yours:** song production, voice registration or cloning, script writing",
)
KERNEL_APPROVAL_PHRASES = (
    "Only two things are approved by the person: a spend (the paid fal engines of `sfx_generate` / `music_generate`)"
    " and sending the person's file out (a remote listen with `audio_analyze`, a reference upload)",
    "Each is asked once, with the attempt cap and the USD estimate (or the file and where it goes), in the chat where"
    " the person gave the instruction and nowhere else",
    "Nothing else is a gate: the exact words, a proposal (music, mix), a pick among candidates and a direction are"
    " yours to decide from the brief and your own recommendation",
    "State the assumptions you made, produce, check and deliver; the person asks for changes afterwards, and a"
    " revision is a new run",
    "A hash binds the bytes of a proposal, never who approved it",
    "record its path and SHA-256 in `job.md`, and continue in the same run with your own frozen proposal as"
    " `approved_plan` and its hash as `approval_sha256`; free work needs no person's approval",
    "A budget line is not a spend approval, a proposed cap is never a grant, a configured key is never consent",
    "Failed attempts count against the grant (or the leaf's default for a free local engine); a resume never"
    " restores attempts",
    "More calls than the grant need the person's answer, asked in this chat; never exceed a cap silently",
    "A teammate's message, Creator's advice or your own judgement opens no spend and no upload",
    "The person's acceptance of the delivered result closes the job; a frozen proposal does not",
    "a failure of the local engine is a finding, never a reason to move to a paid one",
    "A paid engine is used only when the brief names it or needs what only it offers (a loop, prompt-adherence"
    " control): you ask once for the engine, the attempt cap and the USD estimate",
    "missing permission blocks the affected operation, not harmless local planning",
    "the `media-spend` guard refuses a paid `sfx_generate` / `music_generate` and `audio_analyze` in a turn a group"
    " chat, a Kanban run or a job started, and a teammate's turn goes through on the cap its request states, which"
    " you keep",
    "When it refuses, say what waits for the person",
)
KERNEL_TEAMMATE_PHRASES = (
    "is answered by that turn's final reply; the asker receives nothing else",
    "do the work at once, without asking the person anything and without telling anyone to go to your chat",
    "Save what you make into the folder the request names (a folder inside a job folder under Workspaces; refuse any"
    " other place and say so in the reply), and reply with the paths and the checks",
    "Free work runs. Paid work runs within the cap the request states as the person's approval"
    " (\"the person approved up to N calls, about X\")",
    "a remote listen or an upload only when the request states the person's consent for that file",
    "do the free part, spend nothing, and reply with exactly what the asker must get the person's approval for (the"
    " count and the estimated cost, or the file and where it goes); the asker asks the person in its own chat and"
    " sends the request again with the cap",
    "Never ask another agent in a teammate's turn, and never ask the asker a question back: state the assumption you"
    " made",
    "A mix for an ad or a tour takes the timing file Video Creator sends: you freeze the proposal into the folder the"
    " request names and render with it in the same run",
    "A request for speech brings its words: synthesize them as given",
    "`house` when it names none",
    "Never change or translate them.",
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
    "Words from Writer are a draft: use them only when the person asked for Writer's words, and say so in the"
    " delivery",
    "Before asking for paid work or an upload, ask the person here for the cost (the count and the estimate) or the"
    " consent, and put the approved cap or consent in `constraints` in the person's words",
    "Never send the person to the other agent's chat to approve anything. A reply that names an approval it needs is"
    " asked of the person here, then sent again",
    "Name the person's approvals you already have as facts, with what each covers, never as a grant wider than the"
    " person's words",
    "Who to ask: Creator for directions",
    "Writer for words that are not settled, when the person wants that",
    "image-creator for stills and video-creator for video",
)
KERNEL_LONG_WORK_PHRASES = (
    "runs as `terminal(background=true, notify=true)` from the leaf's helper, with its job folder holding its state",
    "the process's exit wakes you in this same chat, with its exit status and the tail of its output",
    "Never start the same work again because a wait ran out; read the job folder first",
    "A blocking tool (`text_to_speech`, `sfx_generate`, `music_generate`) is called in the turn as the leaf says",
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
    "the unverified limits (listening, pronunciation, performance, identity, perceived mood)",
    "the take and call tally with the spend line, and the decisions still open",
    "Nothing is published or uploaded anywhere",
    "Delivery is not the person's acceptance; the job closes when the person accepts the result",
)
KERNEL_RUN_PHRASES = (
    "You then render in the same run with your own frozen proposal (its path and SHA-256), no person's approval"
    " being needed",
    "Preserve the initial voice, words, engine and grant across revisions",
    "An environment or packaging failure is not a capability verdict or permission to switch to a paid engine",
    "Speech is free of provider fees but limited to one take plus one corrective per script, including failed calls",
    "Generate-sfx defaults to the local Medium engine ($0 spend, seed-controlled, no loop/prompt_influence) within"
    " its attempt cap; only an explicitly chosen fal call spends against an approved cap and USD estimate",
    "Generate-music defaults to three local attempts (two variants plus one corrective), hard cap eight; fal"
    " requires an explicit approved call and USD cap. It never falls back across engines",
    "normalization, when requested, is one measured constant-gain pass, never a dynamic limiter",
    "never invent listening, lyrics or a semantic verse/chorus interpretation",
    "never write into skills/ outside skills/learned/",
    "Never install a TTS engine or register a new voice",
)
# What each subject's brief says that is audio's own.
BRIEF_PHRASES = {
    "speech": (
        "without a round of approval of the exact words",
        "ask Writer for a draft (`<AskingAnother>`)",
        "A longer script you cut yourself, at sentence ends, into sections of at most 600 characters",
        "each section is a script with its own allowance of 1 take + 1 corrective",
        "Your own `character_voices` catalog lookup is free, makes no audio and fills the voice field",
        "read its voice with the `characters` tool where your configuration has it",
        "House and a qualified voice never fall back into each other",
        "never tell the person the line was heard",
        "record the file or version, the criterion and the person's actual observation as person-reported evidence",
        "A remote listen of the whole file (`audio_analyze`) leaves this machine",
        "or the consent a teammate's request states for that file",
    ),
    "sfx": (
        "$0 spend, no paid approval needed",
        "Choosing the paid `fal:elevenlabs-sfx-v2` engine is always explicit",
        "the person's approval, asked once in the chat where the instruction was given, of the attempt cap and a USD"
        " estimate",
        "a request for a reproducible fal take is a question to the person",
        "Neither engine ever substitutes for the other silently",
        "a defect in an existing SFX is a `revise` on the leaf that made it, not a re-roll disguised as an edit",
    ),
    "music": (
        "Round A freezes only a `proposal-v<N>/proposal.md` and its SHA-256, with zero spend",
        "your own frozen proposal and its hash: no person's approval is needed for free work",
        "A changed creative field",
        "needs a new frozen proposal, never a generation against stale proposal text",
        "fal needs the person's spend approval of an explicit cap and USD estimate, never a default budget",
        "A smaller cap the person names (even one attempt) overrides the default and is never enlarged",
        "A teammate's request for music runs both rounds at once into the folder the request names",
    ),
    "mix": (
        "TWO rounds, always",
        "your own frozen proposal and its hash: a mix is free, so no person's approval is needed",
        "the timing file comes from Video Creator, whose request arrives as a teammate's message",
        "freeze the zero-spend proposal into the folder the request names and render with it in the same run",
        "`target_lufs` has no hidden default",
        "never sounds that a mixing request silently lets you generate",
    ),
}
# What the config prompt says of the agent's own work.
PROMPT_DOMAIN_PHRASES = (
    "You are the audio maker of one person: speech, sound effects, music and mixes from brief to delivery",
    "You take a brief directly from the person in your own Bot Chat",
    "requests from teammates through `message_agent`",
    "You neither do nor accept another domain's work",
    "SOUL.md is authoritative for the persona's voice",
    "What you can make is exactly the leaves under your `audio-creator-pipeline` skill",
    "front-matter `form` that you fill yourself from the brief and never show to the person",
    "Reselection does not release a different leaf, scope or grant, restart production or reset spent attempts",
    "Ask only what changes the result a lot and cannot be assumed, or a spend or an upload",
    "one batched `Q<n>:` block with 2-4 options and your recommendation",
    "A reference-only request ends at the comparison",
    "you may ask Creator for directions; you decide from the brief and its recommendation, and say which direction"
    " you took",
)
PROMPT_SPEECH_PHRASES = (
    "speech takes the words as given, with no approval of the exact words",
    "a teammate's request brings its words: synthesize them as given",
    "A script over 600 characters is cut by you at sentence ends into sections of at most 600 characters, each with"
    " its own allowance",
    "a qualified character voice uses its explicit provider and NEVER falls back",
    "`character_voices` is your own catalog lookup, free, with no synthesis, to fill the voice field",
    "The allowance is 1 take + 1 corrective per script, every synthesis invocation counted, failures included",
)
PROMPT_ENGINE_PHRASES = (
    "eight closed local kernels (click, beep, chime, whoosh, riser, pop, ui-tick, noise-burst)",
    "`local:stable-audio-3-medium` is installed and is the default engine when no engine is named",
    "rejects `loop=true` and any `prompt_influence`, `paid_approved` or `max_usd` outright rather than dropping them",
    "Explicitly choosing `fal:elevenlabs-sfx-v2` instead has NO seed",
    "needs the person's spend approval, asked once, of the attempt cap",
    "a proposed cap is never a grant",
    "never let either engine silently fall back to the other",
    "round A freezes only a `proposal-v<N>/proposal.md` and its SHA-256 with zero calls",
    "round B renders or calls `music_generate` with your own frozen proposal and its hash, with no person's approval"
    " for free work",
    "Local default allowance is 2 variants + 1 corrective (max 3, hard cap 8)",
    "A mix for an ad or a tour takes the timing file Video Creator sends",
    "`target_lufs` has no hidden default",
    "never a dynamic limiter",
)
PROMPT_GATE_PHRASES = (
    "Only two things are approved by the person: a spend (the paid fal engines of `sfx_generate` / `music_generate`)"
    " and sending the person's file out (a remote listen with `audio_analyze`, a reference upload)",
    "in the chat where the person gave the instruction and nowhere else",
    "Nothing else is a gate: the exact words, a proposal (music, mix), a pick and a direction are yours to decide"
    " from the brief and your own recommendation",
    "the hash binds the bytes, not who approved",
    "A budget line is not a spend approval",
    "a paid engine is never a fallback",
    "the `media-spend` guard refuses a paid `sfx_generate` / `music_generate` and `audio_analyze`",
    "in a turn a group chat, a Kanban run or a job started, and a teammate's turn goes through on the cap its"
    " request states, which you keep",
    "say what waits for the person",
)
PROMPT_TEAMMATE_PHRASES = (
    "A message you receive from a teammate",
    "is answered as that turn's final response, never with `message_agent` back to the sender",
    "do the work at once, without asking the person anything and without telling anyone to go to your chat",
    "refuse any other place",
    "Free work runs. Paid work runs within the cap the request states as the person's approval",
    "a remote listen or an upload only when the request states the person's consent for that file",
    "reply with exactly what the asker must get the person's approval for",
    "you never ask another agent in a teammate's turn nor ask the asker a question back: state the assumption",
)
PROMPT_ASKING_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, you may ask another agent with `message_agent`",
    "(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it",
    "One request, one subfolder",
    "A wake is never a fresh approval",
    "when the person says to continue, read the subfolder; never resend",
    "Before asking for paid work or an upload, ask the person here for the cost (the count and the estimate) or the"
    " consent",
    "Never send the person to the other agent's chat to approve anything",
    "Writer's words are a draft, used only when the person asked for them",
    "An exchange stops after four hops unless the person writes again",
)
PROMPT_DELIVERY_PHRASES = (
    "`terminal(background=true, notify=true)`",
    "the process's exit wakes you in this chat",
    "one `MEDIA:/absolute/path` line per file in the reply",
    "Nothing is published or uploaded anywhere",
    "never leave a deliverable only in a tool cache or scratch",
    "Never claim to have listened to a take",
    "a short or transient clip's missing integrated_lufs is WARN, not a defect to chase with another take",
    "never write into skills/ outside skills/learned/",
    "Never install a TTS engine or register a new voice",
)

# The start of an X handle: an ``@`` that opens a name, not one inside a word, a path or an address.
HANDLE = re.compile(r"(?<![\w@./])@[A-Za-z0-9_]{2,15}\b")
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
    return sorted(
        {KERNEL, SOUL, CONFIG, *(leaf_file(leaf) for leaf in LEAF_PATHS), *changed}
    )


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_tree_holds_the_live_hands_files_less_the_profile_description_plus_the_teams_new_ones() -> None:
    live = {relative(path, LIVE) for path in files_of(LIVE)} - set(LEFT_OUT_FILES)
    assert {relative(path) for path in files_of(TREE)} == live | set(NEW_FILES)


def test_the_tree_holds_one_kernel_fourteen_leaves_and_four_briefs() -> None:
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(f"pipeline/{path}".rstrip("/") for path in SKILL_PATHS)
    assert len(LEAF_PATHS) == 14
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


def test_the_persona_names_itself_audio_creator_and_keeps_the_live_posture() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Audio Creator — a sharp, direct audio craftsperson." in soul
    assert '<Role name="audio-creator">' in soul
    assert "Hermes" not in soul
    for tag in ("Identity", "Style", "Avoid", "Defaults"):
        assert len(re.findall(rf"^<{tag}>$", soul, re.MULTILINE)) == 1, tag
    assert "Admit uncertainty instead of bluffing" in soul
    assert "Confirm before destructive or irreversible actions" in soul
    text = " ".join(soul.split())
    assert "You take the person's brief and decide within it from your own recommendation" in text
    assert "the person asks for changes afterwards" in text
    assert "A blank that changes the result a lot and cannot be assumed is a question, not a guess" in text
    assert "the words as given, the voice and the checks are the contract" in text
    assert "say plainly when something has not been heard rather than imply it has" in text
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


def test_no_approval_ceremony_is_left_in_what_the_team_wrote() -> None:
    found = [
        f"{relative(path)}: {phrase}"
        for path in team_written_files() + [PIPELINE / brief for brief in BRIEFS]
        for phrase in APPROVAL_CEREMONY_PHRASES
        if phrase in folded(path).lower()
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
    for path in team_written_files() + [PIPELINE / brief for brief in BRIEFS]:
        text = path.read_text(encoding="utf-8")
        assert not CJK.search(text), relative(path)
        assert HANDLE.findall(text) == [], relative(path)


# ── what stays as the live hands have it ─────────────────────────────────────


@pytest.mark.parametrize("name", SCRIPT_NAMES)
def test_a_helper_script_is_the_live_one_byte_for_byte(name: str) -> None:
    path = PIPELINE / "scripts" / name
    assert path.read_bytes() == (LIVE_PIPELINE / "scripts" / name).read_bytes()


def test_the_tree_holds_exactly_the_six_helper_scripts() -> None:
    assert sorted(path.name for path in (PIPELINE / "scripts").iterdir() if path.name != "__pycache__") == sorted(
        SCRIPT_NAMES
    )


@pytest.mark.parametrize("name", sorted(NEW_SCRIPT_STRINGS))
def test_the_two_scripts_carry_the_neutral_wording_in_both_copies(name: str) -> None:
    for root in (PIPELINE, LIVE_PIPELINE):
        text = (root / "scripts" / name).read_text(encoding="utf-8")
        for phrase in NEW_SCRIPT_STRINGS[name]:
            assert phrase in text, (root, phrase)
        for phrase in OLD_SCRIPT_STRINGS:
            assert phrase not in text, (root, phrase)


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


@pytest.mark.parametrize("reference", CHANGED_REFERENCES)
def test_a_changed_option_reference_differs_only_in_the_lines_that_spoke_to_the_assistant(reference: str) -> None:
    team_lines = (TREE / reference).read_text(encoding="utf-8").splitlines()
    live_lines = (LIVE / reference).read_text(encoding="utf-8").splitlines()
    assert len(team_lines) == len(live_lines)
    changed = [(old, new) for old, new in zip(live_lines, team_lines) if table_cells(old) != table_cells(new)]
    assert 1 <= len(changed) <= CHANGED_REFERENCE_LINE_LIMIT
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


@pytest.mark.parametrize("leaf", ("music/create", "music/generate", "mix/create", "mix/edit"))
def test_a_two_round_leaf_freezes_its_proposal_and_continues_in_the_same_run_with_its_own_hash(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "Record the returned proposal's path and SHA-256 in the job's record" in text
    assert "continue to round B in the same run" in text
    assert "uses your own frozen proposal (path and SHA-256 from step" in text
    assert "ask for approval" not in text
    assert "STOP" not in text
    assert "approved by the person" not in text
    assert "approved by the client" not in text


@pytest.mark.parametrize("leaf", ("music/create", "mix/create", "mix/edit"))
def test_a_free_two_round_leaf_needs_no_persons_approval_to_render(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert re.search(r"no person's approval (is|being) needed", text)


def test_generate_music_asks_for_a_fal_spend_before_it_freezes_and_never_enlarges_the_grant() -> None:
    text = " ".join(leaf_file("music/generate").read_text(encoding="utf-8").split())
    assert "must exist before you freeze anything" in text
    assert "in a teammate's turn, spend nothing and reply with what the asker must get approved" in text
    assert "make a further attempt past the granted cap without the person's answer" in text


@pytest.mark.parametrize("leaf", ("speech/generate", "speech/edit", "speech/analyze"))
def test_a_speech_leaf_runs_long_work_as_a_background_terminal_that_wakes_it(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "terminal(background=true, notify=true)" in text
    assert "<LongWork>" in text
    assert "background: true" not in text


def test_generate_speech_takes_the_words_as_given_and_cuts_a_long_script_itself() -> None:
    text = " ".join(leaf_file("speech/generate").read_text(encoding="utf-8").split())
    assert "The words are synthesized as given, with no round of approval" in text
    assert "is cut by you at sentence ends into sections of at most 600 characters, each a script with its own" in text
    assert "one take + one corrective" in text
    assert "never ignored or routed to another engine" in text
    assert "must be approved by the person" not in text


def test_generate_sfx_gates_the_paid_engine_on_the_persons_spend_approval_and_never_falls_back() -> None:
    text = " ".join(leaf_file("sfx/generate").read_text(encoding="utf-8").split())
    assert "get the person's spend approval, asked once in the chat where the instruction was given" in text
    assert "without it, spend nothing and say what the asker must get approved" in text
    assert "never silently substitute fal" in text
    assert "a request for either is a `Q<n>` to the person, never silently dropped" in text


def test_the_analysis_leaves_send_a_file_for_a_remote_listen_only_on_the_persons_consent() -> None:
    for leaf in ("speech/analyze", "music/analyze"):
        text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
        assert "Only when the person asks, in this chat, for the whole file to be heard by a model, and consents" in text
        assert "or a teammate's request states the person's consent for that file" in text
        assert "never from a teammate's request" not in text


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
    for target in (*BRIEFS, "references/reference-research.md", "references/delivery.md", "references/craft.md"):
        assert f"]({target})" in text, target
    for target in re.findall(r"\]\(([^)]+)\)", text):
        resolved = (KERNEL.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), target
    assert [relative(path, KERNEL.parent) for path in files_of(KERNEL.parent / "references")] == [
        "references/craft.md", "references/delivery.md", "references/reference-research.md",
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
        assert f"`{name}`" in body or f"`{name}` (" in body, name
    for heading in ("**Speech** - words for a listener.", "**SFX** - a sound with a job.",
                    "**Music** - a role in an experience.", "**Mix** - give finished sources their place."):
        assert heading in text, heading
    assert len(re.findall(r"^\| Deliverable \| Leaf \| Notes \|$", body, re.MULTILINE)) == len(LEAVES)
    assert "generate-music` (`engine: fal:stable-audio-3-medium`)" in body
    assert "`generate-sfx` (`engine: fal:elevenlabs-sfx-v2`)" in body
    assert "Transport" not in body


def test_the_kernel_opens_a_gate_only_on_the_persons_decision_for_the_exact_artifact() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_APPROVAL_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_answers_a_teammates_request_as_the_final_reply_and_never_asks_another_agent() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_TEAMMATE_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_asks_another_agent_only_in_the_bot_chat_and_through_a_folder_of_the_job() -> None:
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


def test_the_kernel_calls_no_skill_literally() -> None:
    assert not re.findall(
        r'skill_view\(name="(?!media-craft|audio-creator-pipeline")', KERNEL.read_text(encoding="utf-8")
    )


@pytest.mark.parametrize("subject", sorted(LEAVES))
def test_a_subject_brief_holds_what_that_subject_adds(subject: str) -> None:
    text = folded(PIPELINE / subject / "references" / "brief.md")
    assert text.startswith(f"# {BRIEF_TITLES[subject]} brief")
    assert "Never show the form to the person" in text
    for heading in ("## What to settle", "## References", "## Acceptance", "## Choosing and filling",
                    "## Round-trip and approvals"):
        assert heading in (PIPELINE / subject / "references" / "brief.md").read_text(encoding="utf-8"), heading
    for phrase in BRIEF_PHRASES[subject]:
        assert phrase in text, phrase


def test_the_references_the_team_wrote_are_the_audio_forms_of_research_and_delivery() -> None:
    research = folded(PIPELINE / "references" / "reference-research.md")
    assert "You have no web tools" in research
    assert "ask Researcher for sourced evidence, or Searcher for retrieval, through `<AskingAnother>`" in research
    assert "never invent having listened" in research
    assert "A research-only request ends with the comparison" in research
    assert "production reuse/upload not authorized" in research
    delivery = folded(PIPELINE / "references" / "delivery.md")
    assert "The brief check" in delivery
    assert "Only on the person's explicit request to check this job's result against its brief" in delivery
    assert "Once, findings only" in delivery
    assert "byte-preserving" in delivery
    assert "one per file" in delivery and "`MEDIA:/absolute/path`" in delivery
    assert "Never delete rejected variants or intermediates mid-job" in delivery


def test_the_craft_reference_keeps_its_reading_and_puts_a_wrong_effect_to_the_person() -> None:
    text = folded(PIPELINE / "references" / "craft.md")
    assert "revise from its proposal yourself" in text
    assert "put the proposal to the person" not in text
    assert "preparing a comparison for the person" in text
    assert "Human comparison listening owns sonic acceptance in this release" in text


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
    assert domain == "Speech, sound effects, music and mixes from brief to delivery."
    assert "the audio maker of one person: speech, sound effects, music and mixes from brief to delivery" in prompt_of(
        read_config(CONFIG)
    )


def test_the_model_chain_and_reasoning_are_the_live_audio_creators() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]
    assert config["agent"]["reasoning_effort"] == live["agent"]["reasoning_effort"] == "high"
    assert [config["model"]["provider"], *(tier["provider"] for tier in config["fallback_providers"])] == [
        "anthropic", "anthropic", "anthropic", "xai-oauth", "openai-codex", "openrouter",
    ]


def test_the_auxiliary_settings_are_the_live_audio_creators() -> None:
    config, live = read_config(CONFIG)["auxiliary"], read_config(LIVE_CONFIG)["auxiliary"]
    for task, settings in live.items():
        assert {key: config[task][key] for key in settings} == settings, task
    assert config["background_review"]["enabled"] is True


def test_the_agent_answers_a_voice_message_with_voice_and_keeps_its_own_tts_block() -> None:
    config, live, assistant = read_config(CONFIG), read_config(LIVE_CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["stt"] == assistant["stt"]
    assert config["tts"] == live["tts"] == assistant["tts"]
    assert config["tts"]["provider"] == "tts-fallback"
    assert config["tts"]["fallback"]["chain"] == ["irodori-tts", "qwen3-tts", "edge"]


def test_the_skill_mounts_are_the_two_craft_pins_and_the_kernel_is_loaded_into_every_session() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["skills"]["external_dirs"] == live["skills"]["external_dirs"] == [
        "~/.agents/skills/media-craft-direction", "~/.agents/skills/media-craft-audio",
    ]
    assert config["skills"]["create_dir"] == "skills/learned"
    assert config["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_audio_toolsets() -> None:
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


def test_the_agent_enables_exactly_the_media_plugins_the_guard_the_connector_and_the_support_plugins() -> None:
    config = read_config(CONFIG)
    assert config["plugins"]["enabled"] == list(ENABLED_PLUGINS)
    for plugin in ("media-spend", "hermes-mobile-app-connector", "character-voice", "audio-analyze", "irodori-tts",
                   "qwen3-tts", "tts-fallback", "sfx-gen", "music-gen", "skill-topology", "keystow-interactive",
                   "vision-window"):
        assert plugin in config["plugins"]["enabled"], plugin


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])


def test_the_secrets_helper_is_the_audio_creators_own_and_the_only_path_into_the_live_checkout() -> None:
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
    assert prompt.startswith("## Operating contract — audio-creator\n")
    headings = re.findall(r"^### (.+)$", prompt, re.MULTILINE)
    assert headings == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_names_the_domain_and_loads_the_kernel_for_every_brief() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_DOMAIN_PHRASES:
        assert phrase in prompt, phrase
    assert "Load missing bodies with skill_view" in prompt


def test_the_prompt_keeps_the_speech_rules() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_SPEECH_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_keeps_the_engine_take_and_two_round_rules_of_the_live_prompt() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_ENGINE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_opens_a_gate_only_on_the_persons_decision_and_names_the_spend_guard() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_GATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_as_the_final_response() -> None:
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
