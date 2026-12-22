"""Video Creator's tree of the agent team: the kernel, its thirteen leaves and nine subject briefs, its references and
helper scripts, its configuration and its operating prompt.

Reads the real tree under ``agents/video-creator/`` and the live hands under ``profiles/video-creator/``; nothing is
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

AGENT = "video-creator"
TREE = source_tree.team_dir(HERMES) / AGENT
LIVE = source_tree.live_dir(HERMES) / AGENT
SKILLS = TREE / "skills"
PIPELINE = SKILLS / "pipeline"
LIVE_PIPELINE = LIVE / "skills" / "pipeline"
KERNEL = PIPELINE / "SKILL.md"
KERNEL_NAME = "video-creator-pipeline"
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
    "clip": ("generate", "edit", "analyze"),
    "music-video": ("generate",),
    "ad": ("create", "analyze"),
    "tour": ("create",),
    "explainer-video": ("create", "analyze"),
    "promotion": ("create",),
    "story": ("create",),
    "master": ("create",),
    "pixel-animation": ("create",),
}
LEAF_PATHS = tuple(f"{subject}/{verb}" for subject, verbs in LEAVES.items() for verb in verbs)
LEAF_NAMES = tuple(f"{verb}-{subject}" for subject, verbs in LEAVES.items() for verb in verbs)
BRIEFS = tuple(f"{subject}/references/brief.md" for subject in LEAVES)
BRIEF_TITLES = {
    "clip": "Clip", "music-video": "Music-video", "ad": "Ad", "tour": "Tour", "explainer-video": "Explainer video",
    "promotion": "Promotion", "story": "Story", "master": "Master", "pixel-animation": "Pixel-animation",
}
# What a leaf calls its subject's brief in the link of its intake step.
BRIEF_LINK_NAMES = {"explainer-video": "explainer"}
# The subjects whose commission workflow had a client guide: their brief carries all five headings; the others
# carry the three that every brief has.
GUIDED_SUBJECTS = ("clip", "music-video", "ad", "tour", "explainer-video")
BRIEF_HEADINGS = ("## What to settle", "## Choosing and filling", "## Round-trip and approvals")
GUIDED_BRIEF_HEADINGS = ("## What to settle", "## References", "## Acceptance", "## Choosing and filling",
                         "## Round-trip and approvals")
SKILL_PATHS = ("", *LEAF_PATHS)
# The files the team's tree holds that the live hands do not: the kernel's two references and one brief per subject.
NEW_FILES = ("skills/pipeline/references/reference-research.md", "skills/pipeline/references/delivery.md",
             *(f"skills/pipeline/{brief}" for brief in BRIEFS))
# The live files the tree leaves out: the roster generates the profile description.
LEFT_OUT_FILES = ("profile.yaml",)
# The option references that differ from the live copy, because they spoke to the Assistant or a caller: the
# kernel's craft reading, mix timing and Three graphics, and the leaves' own authoring, study, capture and
# character references.
CHANGED_REFERENCES = (
    "skills/pipeline/references/craft.md",
    "skills/pipeline/references/mix.md",
    "skills/pipeline/references/three-graphics.md",
    "skills/pipeline/ad/create/references/study.md",
    "skills/pipeline/tour/create/references/authoring.md",
    "skills/pipeline/tour/create/references/screen-mode/capture.md",
    "skills/pipeline/tour/create/references/capture/web.md",
    "skills/pipeline/tour/create/references/capture/macos.md",
    "skills/pipeline/explainer-video/create/references/character.md",
    "skills/pipeline/explainer-video/create/references/motion-canvas.md",
    "skills/pipeline/promotion/create/references/authoring.md",
)
# Every file below a ``references/`` directory of the live hands: the kernel's four and the leaves' options.
OPTION_REFERENCE_COUNT = 95
# The helper scripts are the live ones, byte for byte: the kernel's shared ones and each leaf's own.
SCRIPT_COUNT = 20
# The assets the tour leaf ships (a vendored library with its license and provenance), byte for byte.
ASSET_COUNT = 3

CATEGORY = "hands"
# The plugins the agent enables, in the order its configuration lists them.
ENABLED_PLUGINS = (
    "video-fallback", "video-analyze-mimo", "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "media-spend",
    "skill-topology", "keystow-interactive", "clarify-context", "vision-window", "hermes-mobile-app-connector",
)
TOOLSETS = ("terminal", "file", "vision", "video_gen", "video", "skills", "memory", "clarify")
EXTERNAL_DIRS = [
    "~/.agents/skills/hyperframes-core",
    "~/.agents/skills/hyperframes-animation",
    "~/.agents/skills/cut-the-curve",
    "~/.agents/skills/oversized-cursor",
    "~/.agents/skills/media-craft-direction",
    "~/.agents/skills/media-craft-visual",
    "~/.agents/skills/media-craft-motion",
    "~/.agents/skills/motion-vocabulary",
]
# What belongs to another agent's domain: none of it is Video Creator's.
FOREIGN_TOOLSETS = (
    "web", "browser", "cronjob", "x_search", "note_access", "youtube_access", "todo", "session_search",
    "computer_use", "screen_listen", "workspace_repos", "workspace_registry", "workspace_drafts", "session_history",
    "characters", "specialist", "connections", "tts", "sfx_gen", "music_gen", "audio_analyze", "image_gen",
    "writing-tools-text", "delegation", "stripe_access", "evm_access", "solana_access", "hyperliquid_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "x-tools", "substack-tools", "google-tools", "image_gen", "cloudflare-tools",
)
FOREIGN_PLUGINS = (
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "signal-tools",
    "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools", "github-tools", "git-tools",
    "writing-tools", "writing-tools-guard", "characters", "specialist-call", "image-fallback", "note-access",
    "youtube-access", "x-tools", "x-tools-guard", "substack-tools", "substack-tools-guard", "google-tools",
    "google-tools-guard", "cron-manifests", "stripe-access", "cloudflare-tools", "cloudflare-tools-guard",
    "cascade", "character-voice", "audio-analyze", "sfx-gen", "music-gen",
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
PERSONA_POLICY_WORDS = (
    "message_agent", "skill_view", "clarify", "media-spend", "Writer", "Image Creator", "Audio Creator",
)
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
# The leaves that carry Japanese in their own prose by design.
JAPANESE_BY_DESIGN: tuple[str, ...] = ()
# The leaves whose encodes, renders or joins follow the kernel's long-work rule.
LONG_WORK_LEAVES = ("clip/generate", "clip/edit", "music-video/generate", "master/create", "pixel-animation/create")

KERNEL_CONTEXT_PHRASES = (
    "An unreleased change (another leaf, style, engine, inputs, cast or grant) goes back to the person as a"
    " question, never a substitution",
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
    "**Ask only what changes the outcome or a permission**",
    "never with the form's field names",
    "One batched `Q<n>:` block with 2-4 options and your recommendation",
    "where `clarify` is available, use it for a question that has options to pick from",
    "A blank required field is a question, never a guess from taste",
    "**Keep three things apart:** what the person decided, what you suggest, and what is still open",
    "A reference-only request ends at the comparison: no clip, no generation, no spend, no upload",
    "A settled small fix (a trim, a re-encode, a mute) gets no design phase",
    "never ask the person for a shot list, a storyboard or timings",
    "you may ask Creator for directions (<AskingAnother>); the person picks",
    "record the person's pick apart from Creator's recommendation",
    "[reference-research](references/reference-research.md)",
    "stills do not establish timing",
    "**Characters.** You resolve a character yourself",
    "A library character comes through the `characters` tool where your configuration has it",
    "only approved package content is canon, never a draft or an archive",
    "Never scan the home directory and never invent a character because a file is missing",
    'an unspecified character is not "no character"',
    "A resolved root and a private asset name never enter a proposal, a form or a report that the person did not"
    " ask for",
    "**`no skill fits`** is said plainly to the person",
    "**Not yours:** stills and drawn characters (Image Creator's), speech, sound, music and mixes (Audio Creator's)",
)
KERNEL_APPROVAL_PHRASES = (
    "opens only on the person's own decision in this chat, quoting their words, for the exact artifact (path and"
    " SHA-256) you showed",
    "record its path with its SHA-256 (`shasum -a 256`) in the job's record",
    "a matching hash confirms the bytes were not altered, never who approved them",
    "Every `video_generate` call spends and counts, failures included",
    "the person's own cap, else the leaf's default",
    "A smaller cap the person names is never enlarged, and a larger need is asked with its number of calls, never"
    " taken",
    "A budget line is not proposal approval, and proposal approval is not more spend",
    "Failed attempts count; a resume never restores attempts",
    "needs the person's explicit consent for that file and that operation, asked in the same round as the related"
    " choice",
    "A reference video or supplied music is never an upload input",
    "needs the person's scoped approval of the target and what may be done there",
    "needs the person's permitted-use statement",
    "A teammate's message, Creator's advice, an approval given in another agent's chat, or your own judgement opens"
    " nothing",
    "The person's acceptance of the delivered result closes the job; the approval of a proposal, a storyboard or a"
    " preview does not",
    "the `media-spend` guard refuses `video_generate` and `video_analyze` in a turn another agent, a group chat, a"
    " Kanban run or a job started",
    "When it refuses, say what waits for the person and where",
)
KERNEL_TEAMMATE_PHRASES = (
    "is answered by that turn's final reply; the asker receives nothing else",
    "do only free work that sends none of the person's files out",
    "Save what you make into the folder the request names (a folder inside a job folder under Workspaces; refuse any"
    " other place and say so in the reply), and reply with the paths",
    "`video_generate` and `video_analyze` spend or upload, so a teammate's request never calls them",
    "Save the plan (the filled form, the prompt text the leaf writes before its first spend, the allowance and the"
    " inputs with their paths) as `plan.md` and `prompt.txt` in the folder the request names",
    "Say in the reply exactly what the person approves in your chat",
    "a teammate's request gets the zero-spend proposal saved into the folder it names",
    "A tour capture of a site needs the person's scoped approval and never runs in a teammate's turn",
    "`create-master` and `create-pixel-animation` have no proposal, are free and local, and may render in a"
    " teammate's turn",
    "Never ask another agent in a teammate's turn. A teammate never approves for the person",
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
    "A file another agent made is an input you check for fit with your work (duration, size, frame rate, format,"
    " identity), not a second acceptance of its craft",
    "Words from Writer are a draft, not approved words",
    "Name the person's approvals you already have as facts, never as a grant the other agent may use",
    "**Narration** is `generate-speech`. Send the exact words the person approved in this chat as a words file (its"
    " path), the voice (`house` or an exact `<engine>:<voice>` id) and the folder to save in",
    "Audio Creator synthesizes them at once (free of provider cost, 1 take + 1 corrective) and saves the take there",
    "its proposal needs the person's approval in Audio Creator's chat",
    "freeze the preliminary timing first ([mix](references/mix.md)), then ask for `create-mix` with the timing"
    " file's path and SHA-256",
    "The person approves the mix proposal in Audio Creator's chat; when they say to continue, stage the verified"
    " bundle",
    "What you ask Image Creator for: a still, a raster, a missing pose or a mascot. Generation spends, so the person"
    " approves it in Image Creator's chat",
    "Who else to ask: Creator for directions",
    "Writer for words that are not settled, when the person wants that",
    "Researcher or Searcher for facts",
)
KERNEL_LONG_WORK_PHRASES = (
    "runs as `terminal(background=true, notify=true)` from the leaf's helper, with its job folder holding its state",
    "the process's exit wakes you in this same chat, with its exit status and the tail of its output",
    "A production that runs past 30 minutes keeps going and delivers in this chat when its last process exits",
    "Never start the same work again because a wait ran out; read the job folder first",
    "A blocking tool (`video_generate`, `video_analyze`) is called in the turn as the leaf says",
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
    "the unverified limits (continuous motion, sound, sync, how a platform really plays it, taste, a brand's terms of"
    " use)",
    "the call tally with the spend line, and the decisions still open",
    "Nothing is published, posted or uploaded anywhere",
    "Delivery is not the person's acceptance; the job closes when the person accepts the result",
)
KERNEL_RUN_PHRASES = (
    "Missing or unusable fields go to the person in one `Q<n>:` block (2-4 options + a recommendation), nothing"
    " produced",
    "an unknown leaf is `no skill fits`",
    "Anything that may exceed the terminal timeout follows <LongWork>",
    "Text with Japanese punctuation goes through a file, never an argv string",
    "the write guard reads the WHOLE command",
    "after EVERY look append the finding as text to `<deliver>/qa.md` before the next `vision_analyze`",
    "A failed check is one free re-run when the leaf allows it, else a corrective within budget, else a reported gap,"
    " never a silent delivery",
    "Never exceed a cap silently: ask the person, with the number of calls",
    "never write into skills/ outside skills/learned/",
    "A missing required performance asset (character art, script, narration) is a dependency: report it as"
    " pending-inputs and ask for it as <AskingAnother> says",
    "no approved proposal and hash means no generation, even with a budget",
    "an explicit engine choice made and preserved in the proposal, never a silent switch on failure",
    "never redraw or generate a character, never claim lip sync",
    "never trims, pads or retimes a part to make it fit",
    "there is a proposal only, not a render",
    "asks Audio Creator for `create-mix`",
    "Only your scoped wrapper records sanitized Web demos; no browser, computer_use or other fallback",
    "python3 ${HERMES_SKILL_DIR}/scripts/clip-media.py --help",
)
# What each subject's brief says that is the video's own.
BRIEF_PHRASES = {
    "clip": (
        "Record whether an example was viewed as moving footage or only as sampled frames",
        "2 variant attempts + 1 corrective total, including failed `video_generate` invocations",
        "A smaller cap the person names is never enlarged",
        "Both require `upload_inputs: yes` before generation",
        "never infer consent from a bare local file path",
        "A teammate's request for a generated clip: no `video_generate` call",
        "save the plan",
    ),
    "music-video": (
        "Round A (no `approved_plan`) returns a proposal, not a movie, and spends zero media-generation and"
        " remote-analysis calls",
        "A `pending-inputs` proposal is valid preliminary work with zero media calls",
        "Release the missing music only through Audio Creator and the person's approval there",
        "1..1800 UTF-8 byte count and SHA-256",
        "never silently fan out one MV allowance into several shot generations",
        "A smaller cap the person names is never enlarged",
        "A teammate's request for a music video: do round A only (zero spend)",
    ),
    "master": (
        "It decides nothing creative",
        "Every part must already be approved by the person",
        "Never trim, pad or stretch a part to make it fit",
        "There is no proposal round",
        "A revision is a new build from the original parts into a new directory",
        "A teammate's request for a master is free local work",
    ),
    "pixel-animation": (
        "A model-made clip with a pixel look is not",
        "It spends no generation call and needs no budget or upload consent",
        "ask for it as the kernel's `<AskingAnother>` says",
        "There is no proposal round",
        "A teammate's request for a pixel animation is free local work",
    ),
}
# What the config prompt says of the agent's own work.
PROMPT_DOMAIN_PHRASES = (
    "You are the video maker of one person: video from brief to delivery",
    "You take a brief directly from the person in your own Bot Chat",
    "requests from teammates through `message_agent`",
    "You neither do nor accept another domain's work",
    "Findings on an existing video come only from the analyze leaves",
    "SOUL.md is authoritative for the persona's voice",
    "What you can make is exactly the leaves under your `video-creator-pipeline` skill",
    "front-matter `form` that you fill yourself from the brief and never show to the person",
    "Reselection does not release a different leaf, scope or grant, restart production or reset spent attempts",
    "Ask only what changes the outcome or a permission",
    "one batched `Q<n>:` block with 2-4 options and your recommendation",
    "A reference-only request ends at the comparison",
    "you may ask Creator for directions; the person picks",
    "You resolve a character yourself",
    "only approved package content is canon, never a draft or an archive",
    "never scan the home directory or invent a character",
)
PROMPT_VIDEO_PHRASES = (
    "`generate-music-video` writes a proposal first, with no generation and no upload, and generates only on the"
    " person's approval of that exact proposal and its SHA-256",
    "Both default to 2 variants + 1 corrective in total, every `video_generate` call counted, failures included",
    "Never upload a reference video or supplied music, never promise exact text, beat or lip sync",
    "never call a silent visual master that awaits assembly a completed musical MV",
    "the final render needs the person's approval of the exact preview",
    "A generated ad arrives as text-free `generate-clip` shots composed as muted footage",
    "the person approves its proposal in Audio Creator's chat",
    "Play only the master, never its source stems",
    "Never make dummy WAVs",
    "An explicit mode never changes silently",
    "never `browser_exec`, the shared Brave, CDP, copied logins, eval or `computer_use`",
    "A capture never runs in a teammate's turn",
    "The renderer is an explicit choice kept in the proposal, never a silent switch",
    "A missing required performance asset is reported as pending-inputs, never a silent downgrade",
    "the storyboard approves structure (beats, timing, copy, seams, audio plan), never pixels",
    "the cast is used byte for byte, never redrawn, restyled or generated",
    "never trims, pads or retimes a part to make it fit",
    "a model-made clip with a pixel look is `generate-clip`'s `pixel` style and guarantees none of that",
    "no other leaf reads them, no transitive skill reached from inside them",
    "Never exceed a cap silently: ask, with a cost estimate and the number of calls",
)
PROMPT_GATE_PHRASES = (
    "A gate (a proposal, a storyboard, a content plan, a preview, spend, an upload of the person's file, a remote"
    " analysis, a capture scope) opens only on the person's own decision in this chat",
    "A budget line is not proposal approval, and proposal approval is not more spend",
    "the `media-spend` guard refuses `video_generate` and `video_analyze`",
    "a turn another agent, a group chat, a Kanban run or a job started",
    "say what waits for the person and where",
)
PROMPT_TEAMMATE_PHRASES = (
    "A message you receive from a teammate",
    "is answered as that turn's final response, never with `message_agent` back to the sender",
    "do only free work that sends none of the person's files out",
    "refuse any other place",
    "`video_generate` and `video_analyze` spend or upload, so a teammate's request never calls them",
    "`create-master`, `create-pixel-animation`, `edit-clip` and a local analysis may run",
    "A teammate never approves for the person, and you never ask another agent in a teammate's turn",
)
PROMPT_ASKING_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, you may ask another agent with `message_agent`",
    "(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it",
    "One request, one subfolder",
    "A wake is never a fresh approval",
    "when the person says to continue, read the subfolder; never resend",
    "Writer's words are a draft, not approved words",
    "Narration is Audio Creator's `generate-speech`: send the exact words the person approved in this chat as a"
    " words file, the voice and the folder",
    "the person approves the mix proposal in Audio Creator's chat",
    "A still, a raster, a missing pose or a mascot is Image Creator's",
    "An exchange stops after four hops unless the person writes again",
)
PROMPT_DELIVERY_PHRASES = (
    "`terminal(background=true, notify=true)`",
    "the process's exit wakes you in this chat",
    "A production that runs past 30 minutes keeps going and delivers in this chat when its last process exits",
    "one `MEDIA:/absolute/path` line per file in the reply",
    "Nothing is published or uploaded anywhere",
    "never leave a deliverable only in a tool cache or scratch",
    "Never claim to have seen or heard what you did not look at or listen to",
    "never read a sampled frame, a hash or a stream's presence as whole-video verification",
    "never write into skills/ outside skills/learned/",
)

# The start of an X handle: an ``@`` that opens a name, not one inside a word, a path or an address, and not a
# pixel-density suffix such as ``@2x``, a CSS at-rule such as ``@font-face`` or an npm scope such as
# ``@motion-canvas/core``.
HANDLE = re.compile(r"(?<![\w@./])@(?![A-Za-z0-9_]*[-/])[A-Za-z_][A-Za-z0-9_]{1,14}\b")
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


def table_cells(line: str) -> str:
    """A line with a Markdown table's alignment padding collapsed: the formatter pads a table's columns."""
    return re.sub(r"-{3,}", "---", re.sub(r"\s+", " ", line)) if line.startswith("|") else line


def code_shape(fence: str) -> str:
    """A code fence as its tokens: the formatter re-wraps JSON and JavaScript and adds trailing commas."""
    return re.sub(r",(?=[)}\]])", "", re.sub(r"\s+", "", fence))


def prose_lines(path: Path) -> list[str]:
    """A Markdown file's lines outside its code fences."""
    return FENCE.sub("", path.read_text(encoding="utf-8")).splitlines()


def team_written_files() -> list[Path]:
    """The files whose prose the team wrote or changed: not the helper scripts and the option references it kept."""
    changed = {TREE / rel for rel in (*CHANGED_REFERENCES, *NEW_FILES)}
    return sorted({KERNEL, SOUL, CONFIG, *(leaf_file(leaf) for leaf in LEAF_PATHS), *changed})


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_tree_holds_the_live_hands_files_less_the_profile_description_plus_the_teams_new_ones() -> None:
    live = {relative(path, LIVE) for path in files_of(LIVE)} - set(LEFT_OUT_FILES)
    assert {relative(path) for path in files_of(TREE)} == live | set(NEW_FILES)


def test_the_tree_holds_one_kernel_thirteen_leaves_and_nine_briefs() -> None:
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(f"pipeline/{path}".rstrip("/") for path in SKILL_PATHS)
    assert len(LEAF_PATHS) == 13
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


def test_the_persona_names_itself_video_creator_and_keeps_the_live_posture() -> None:
    soul = SOUL.read_text(encoding="utf-8")
    assert "You are Video Creator — a sharp, direct video craftsperson." in soul
    assert '<Role name="video-creator">' in soul
    assert "Hermes" not in soul
    for tag in ("Identity", "Style", "Avoid", "Defaults"):
        assert len(re.findall(rf"^<{tag}>$", soul, re.MULTILINE)) == 1, tag
    assert "Admit uncertainty instead of bluffing" in soul
    assert "Confirm before destructive or irreversible actions" in soul
    text = " ".join(soul.split())
    assert "You take the person's brief and propose within it; the person decides" in text
    assert "Fill nothing in from taste that the brief or the person did not settle" in text
    assert "the filename, the size, the duration and the checks are the contract" in text
    assert "say plainly when motion, sound or sync has not been seen or heard rather than imply it has" in text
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


def live_assets() -> list[str]:
    return sorted(relative(path, LIVE) for path in files_of(LIVE) if "assets" in path.relative_to(LIVE).parts)


def test_the_live_hands_have_the_helper_scripts_the_test_expects() -> None:
    assert len(live_scripts()) == SCRIPT_COUNT
    assert len(live_assets()) == ASSET_COUNT


@pytest.mark.parametrize("script", live_scripts())
def test_a_helper_script_is_the_live_one_byte_for_byte(script: str) -> None:
    assert (TREE / script).read_bytes() == (LIVE / script).read_bytes()


@pytest.mark.parametrize("asset", live_assets())
def test_an_asset_is_the_live_one_byte_for_byte(asset: str) -> None:
    assert (TREE / asset).read_bytes() == (LIVE / asset).read_bytes()


def test_the_tree_holds_exactly_the_live_helper_scripts() -> None:
    held = sorted(relative(path) for path in files_of(TREE) if "scripts" in path.relative_to(TREE).parts)
    assert held == live_scripts()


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
    name = BRIEF_LINK_NAMES.get(subject, subject)
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert f"[the {name} brief](../references/brief.md)" in text
    assert "fill the form from the brief" in text
    report = text.split("<Report>")[1]
    assert "Tell the person" in report or "tell the person" in report


@pytest.mark.parametrize("leaf", LEAF_PATHS)
def test_a_leaf_links_resolve_inside_the_agents_skills(leaf: str) -> None:
    path = leaf_file(leaf)
    for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
        resolved = (path.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), (leaf, target)


@pytest.mark.parametrize("leaf", ("clip/generate", "music-video/generate"))
def test_a_metered_leaf_asks_the_allowance_first_and_a_teammates_request_never_reaches_a_call(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "kernel `<Approvals>`" in text
    assert "kernel `<Teammates>`" in text
    assert "no `video_generate` call" in text
    assert "the client" not in text and "client approval" not in text


def test_generate_music_video_takes_its_approval_from_the_person_and_its_music_from_audio_creator() -> None:
    text = " ".join(leaf_file("music-video/generate").read_text(encoding="utf-8").split())
    assert "copied from the person's approval of that exact proposal in this chat" in text
    assert "You first obtain the separate music production release from Audio Creator" in text
    assert "the person approves its proposal in Audio Creator's chat" in text
    assert "never manufacture the person's approval" in text
    assert "The person may explicitly accept disclosed residual QA gaps and close the job" in text


@pytest.mark.parametrize("leaf", LONG_WORK_LEAVES)
def test_a_leaf_that_encodes_or_renders_follows_the_kernels_long_work_rule(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "`<LongWork>`" in text
    assert "and poll" not in text and "background/poll" not in text


def test_create_master_asks_the_person_and_asks_audio_creator_for_a_soundtrack_that_does_not_fit() -> None:
    text = " ".join(leaf_file("master/create").read_text(encoding="utf-8").split())
    assert "is one batched `Q<n>:` to the person, never a local choice" in text
    assert "is a dependency on Audio Creator (`edit-music` / `edit-mix`, asked for as kernel `<AskingAnother>` says)" in text
    assert "is never cut, padded or stretched here" in text
    assert "never trims, reorders, retimes, crops, grades, speeds up, loops, pads or rewrites a part" in text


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
    for target in (*BRIEFS, "references/reference-research.md", "references/delivery.md", "references/craft.md",
                   "references/hyperframes.md", "references/mix.md", "references/three-graphics.md"):
        assert f"]({target})" in text, target
    for target in re.findall(r"\]\(([^)]+)\)", text):
        resolved = (KERNEL.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), target
    assert [relative(path, KERNEL.parent) for path in files_of(KERNEL.parent / "references")] == [
        "references/craft.md", "references/delivery.md", "references/hyperframes.md", "references/mix.md",
        "references/reference-research.md", "references/three-graphics.md",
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
    for heading in ("**Clip** - a moving moment.", "**Music video** - music, performance and a visual world.",
                    "**Ad** - a promise to an audience.", "**Tour** - show a task and its outcome.",
                    "**Explainer video** - make understanding possible.", "**Promotion** - authored motion design.",
                    "**Story** - a character story.", "**Master** - finishing.",
                    "**Pixel animation** - grid-exact motion."):
        assert heading in text, heading
    assert len(re.findall(r"^\| Deliverable \| Leaf \| Notes \|$", body, re.MULTILINE)) == len(LEAVES)
    flat = " ".join(body.split())
    assert "`generate-clip` | metered, 1-15 seconds, 720p request, default 2 variants + 1 corrective" in flat
    assert "A generated ad is not a leaf of its own" in flat
    assert "A PV primarily introduces qualities, experience or world" in flat
    assert "a model-made clip with a pixel look is not this leaf" in flat.lower() or "A model-made clip with a pixel look is not this leaf" in flat
    assert "`graphics: three-webgl2`" in flat and "(references/three-graphics.md)" in flat
    assert "Transport" not in body
    assert "kind=" not in body


def test_the_kernel_opens_a_gate_only_on_the_persons_decision_for_the_exact_artifact() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_APPROVAL_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_answers_a_teammates_request_as_the_final_reply_and_never_spends_or_uploads_in_it() -> None:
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
    assert not re.findall(r'skill_view\(name="(?!media-craft)', KERNEL.read_text(encoding="utf-8"))


def test_the_kernel_replaces_the_never_call_rule_with_the_route_to_audio_and_image_creator() -> None:
    text = folded(KERNEL)
    assert "never call image-creator, writer, researcher or audio-creator directly" not in text
    asking = re.search(r"<AskingAnother>(.*?)</AskingAnother>", KERNEL.read_text(encoding="utf-8"), re.DOTALL)
    assert asking
    body = " ".join(asking.group(1).split())
    for name in ("Audio Creator", "Image Creator", "Creator", "Writer", "Researcher", "Searcher"):
        assert name in body, name
    for leaf in ("`generate-speech`", "`create-music`", "`generate-music`", "`create-mix`", "`edit-music`", "`edit-mix`"):
        assert leaf in body, leaf


@pytest.mark.parametrize("subject", sorted(LEAVES))
def test_a_subject_brief_holds_what_that_subject_adds(subject: str) -> None:
    path = PIPELINE / subject / "references" / "brief.md"
    text = folded(path)
    assert text.startswith(f"# {BRIEF_TITLES[subject]} brief")
    assert "Never show the form to the person" in text
    headings = GUIDED_BRIEF_HEADINGS if subject in GUIDED_SUBJECTS else BRIEF_HEADINGS
    for heading in headings:
        assert heading in path.read_text(encoding="utf-8"), heading
    for phrase in BRIEF_PHRASES.get(subject, ()):
        assert phrase in text, phrase


@pytest.mark.parametrize("subject", sorted(LEAVES))
def test_a_brief_hands_a_teammates_request_a_plan_or_a_free_local_run_never_a_spend(subject: str) -> None:
    text = folded(PIPELINE / subject / "references" / "brief.md")
    assert "A teammate's request for" in text
    assert "in this chat" in text or "in your chat" in text or "free local" in text


@pytest.mark.parametrize("subject", sorted(LEAVES))
def test_a_brief_links_resolve_inside_the_agents_skills(subject: str) -> None:
    path = PIPELINE / subject / "references" / "brief.md"
    for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
        resolved = (path.parent / target).resolve()
        assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), (subject, target)


def test_the_references_the_team_wrote_are_the_video_forms_of_research_and_delivery() -> None:
    research = folded(PIPELINE / "references" / "reference-research.md")
    assert "You have no web tools" in research
    assert "ask Researcher for sourced evidence, or Searcher for retrieval, through `<AskingAnother>`" in research
    assert "never invent having seen what was not opened" not in research
    assert "do not invent colours, layout or motion from its description" in research
    assert "sampled frames do not prove a whole film" in research
    assert "A research-only request ends with the comparison" in research
    assert "production reuse/upload not authorized" in research
    assert "Ordinary Folk" in research and "Art of the Title" in research
    delivery = folded(PIPELINE / "references" / "delivery.md")
    assert "The brief check" in delivery
    assert "Only on the person's explicit request to check this job's result against its brief" in delivery
    assert "Once, findings only" in delivery
    assert "byte-preserving" in delivery
    assert "one per file" in delivery and "`MEDIA:/absolute/path`" in delivery
    assert "Never delete rejected variants or intermediates mid-job" in delivery
    assert "Sampled frames do not prove continuous motion, cut cadence or sync" in delivery


def test_the_craft_reference_keeps_its_reading_and_puts_a_wrong_effect_to_the_person() -> None:
    text = folded(PIPELINE / "references" / "craft.md")
    assert "When the person agrees a concrete visual design" in text
    assert "go to the person as a question before production, naming what is lost" in text
    assert "which the person gives in this chat" in text
    assert "Put direction changes and dependencies to the person as a question, or ask Creator for directions" in text
    assert "Keep required bodies in current context" in text
    assert "`skill_view(name=\"media-craft-motion\")`" in text


def test_the_mix_reference_routes_the_mix_through_audio_creator_and_keeps_its_helper_commands() -> None:
    path = PIPELINE / "references" / "mix.md"
    text = folded(path)
    assert "You do not mix: Audio Creator owns Mix design, approval and rendering" in text
    assert "ask Audio Creator for `create-mix` with the frozen `timing.json`'s absolute path and its SHA-256" in text
    assert "approved in Audio Creator's chat" in text
    assert "In a teammate's turn, freeze the timing into the folder the request names" in text
    assert "You never ask another agent there" in text
    assert "The person never needs to write the JSON" in text
    assert "must match the preliminary timing hash recorded in this job" in text
    assert "never brokers" not in text and "hands never call each other" not in text
    live = (LIVE_PIPELINE / "references" / "mix.md").read_text(encoding="utf-8")
    team_fences, live_fences = FENCE.findall(path.read_text(encoding="utf-8")), FENCE.findall(live)
    assert [code_shape(fence) for fence in team_fences] == [code_shape(fence) for fence in live_fences]
    assert any("mix_audio.py" in fence and "timing --spec-file" in fence for fence in team_fences)


def test_the_three_graphics_reference_differs_from_the_live_one_only_where_it_spoke_of_the_assistant_or_a_caller() -> None:
    path, live = PIPELINE / "references" / "three-graphics.md", LIVE_PIPELINE / "references" / "three-graphics.md"
    team_fences = FENCE.findall(path.read_text(encoding="utf-8"))
    live_fences = FENCE.findall(live.read_text(encoding="utf-8"))
    assert [code_shape(fence) for fence in team_fences] == [code_shape(fence) for fence in live_fences]
    team_lines, live_lines = prose_lines(path), prose_lines(live)
    assert len(team_lines) == len(live_lines)
    changed = [(old, new) for old, new in zip(live_lines, team_lines) if table_cells(old) != table_cells(new)]
    assert 1 <= len(changed) <= 3
    assert re.search(r"Assistant|caller", " ".join(old for old, _ in changed)), changed


def test_the_hyperframes_reference_is_the_live_one_and_names_no_caller() -> None:
    path = PIPELINE / "references" / "hyperframes.md"
    assert path.read_bytes() == (LIVE_PIPELINE / "references" / "hyperframes.md").read_bytes()
    assert "Assistant" not in path.read_text(encoding="utf-8")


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
    assert domain == "Video from brief to delivery, and inspection of existing videos."
    assert "the video maker of one person: video from brief to delivery" in prompt_of(read_config(CONFIG))


def test_the_model_chain_and_reasoning_are_the_live_video_creators() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["model"] == live["model"]
    assert config["fallback_providers"] == live["fallback_providers"]
    assert config["agent"]["reasoning_effort"] == live["agent"]["reasoning_effort"] == "high"
    assert [config["model"]["provider"], *(tier["provider"] for tier in config["fallback_providers"])] == [
        "anthropic", "anthropic", "anthropic", "xai-oauth", "openai-codex", "openrouter",
    ]


def test_the_auxiliary_settings_are_the_live_video_creators() -> None:
    config, live = read_config(CONFIG)["auxiliary"], read_config(LIVE_CONFIG)["auxiliary"]
    for task, settings in live.items():
        assert {key: config[task][key] for key in settings} == settings, task
    assert config["background_review"]["enabled"] is True


def test_the_video_backend_and_its_analysis_are_the_live_ones() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["video_gen"] == live["video_gen"] == {"provider": "vid-xai-fal", "xai": {"storage": {"enabled": False}}}
    assert config["video_analyze"] == live["video_analyze"] == {"provider": "openrouter", "model": "xiaomi/mimo-v2.5"}
    assert config["plugins"]["entries"] == live["plugins"]["entries"] == {
        "inspection/video-analyze-mimo": {"allow_tool_override": True}
    }


def test_the_agent_answers_a_voice_message_with_voice_as_the_other_agents_do() -> None:
    config, assistant = read_config(CONFIG), read_config(ASSISTANT_CONFIG)
    assert config["voice"]["auto_tts"] is True
    assert config["voice"] == assistant["voice"]
    assert config["stt"] == assistant["stt"]
    assert config["tts"] == assistant["tts"]
    assert config["tts"]["provider"] == "tts-fallback"
    assert config["tts"]["fallback"]["chain"] == ["irodori-tts", "qwen3-tts", "edge"]


def test_the_skill_mounts_are_the_live_pins_and_the_kernel_is_auto_loaded() -> None:
    config, live = read_config(CONFIG), read_config(LIVE_CONFIG)
    assert config["skills"]["external_dirs"] == live["skills"]["external_dirs"] == EXTERNAL_DIRS
    assert config["skills"]["disabled"] == live["skills"]["disabled"] == ["video-render-environment"]
    assert config["skills"]["create_dir"] == "skills/learned"
    assert config["skills"]["auto_load"] == [KERNEL_NAME]


def test_the_agent_has_exactly_the_video_toolsets() -> None:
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


def test_the_agent_enables_exactly_the_video_plugins_the_guard_the_connector_and_the_support_plugins() -> None:
    config = read_config(CONFIG)
    assert config["plugins"]["enabled"] == list(ENABLED_PLUGINS)
    for plugin in ("video-fallback", "video-analyze-mimo", "media-spend", "hermes-mobile-app-connector",
                   "irodori-tts", "qwen3-tts", "stt-fallback", "tts-fallback", "skill-topology",
                   "keystow-interactive", "vision-window", "clarify-context"):
        assert plugin in config["plugins"]["enabled"], plugin
    assert "youtube-access" not in config["plugins"]["enabled"]


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert not [name for name in config["toolsets"] if name.startswith(FOREIGN_TOOLSET_PREFIXES)]
    assert set(FOREIGN_PLUGINS).isdisjoint(config["plugins"]["enabled"])


def test_the_secrets_helper_is_the_video_creators_own_and_the_only_path_into_the_live_checkout() -> None:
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
    assert prompt.startswith("## Operating contract — video-creator\n")
    headings = re.findall(r"^### (.+)$", prompt, re.MULTILINE)
    assert headings == list(CONFIG_PROMPT_SECTIONS)


def test_the_prompt_names_the_domain_and_loads_the_kernel_for_every_brief() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_DOMAIN_PHRASES:
        assert phrase in prompt, phrase
    assert "Load missing bodies with skill_view" in prompt


def test_the_prompt_keeps_the_video_rules_of_the_live_prompt() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_VIDEO_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_opens_a_gate_only_on_the_persons_decision_and_names_the_spend_guard() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_GATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_as_the_final_response_and_never_spends_in_it() -> None:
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
    assert "never call image-creator" not in lowered
