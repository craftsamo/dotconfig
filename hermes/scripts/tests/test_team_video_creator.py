"""Video Creator's tree of the agent team: the kernel, its thirteen leaves and nine subject briefs, its references and
helper scripts, the ``video-inspection`` technic, its configuration and its operating prompt.

Reads the real tree under ``agents/video-creator/``, the live hands under ``profiles/video-creator/`` and the live
Assistant's technic under ``profiles/assistant/``; nothing is written. The leaves, the option references and the
helper scripts are the live ones, changed only where they assumed a caller; the key phrases of the kernel, the briefs,
the technic and the prompt are pinned here so that rewording them is a decision, not an accident.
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
TECHNIC_NAME = "video-inspection"
TECHNIC = SKILLS / "technic" / TECHNIC_NAME
TECHNIC_SKILL = TECHNIC / "SKILL.md"
EXPLAINER_REFERENCE = TECHNIC / "references" / "explainer.md"
LIVE_TECHNIC = source_tree.live_dir(HERMES) / "assistant" / "skills" / "technic" / TECHNIC_NAME
SOUL = TREE / "SOUL.example.md"
CONFIG = TREE / "config.example.yaml"
LIVE_CONFIG = LIVE / "config.example.yaml"
ASSISTANT_CONFIG = source_tree.team_dir(HERMES) / "assistant" / "config.example.yaml"
WRITER_CONFIG = source_tree.team_dir(HERMES) / "writer" / "config.example.yaml"
MARKETER_CONFIG = source_tree.team_dir(HERMES) / "marketer" / "config.example.yaml"
SEARCHER_CONFIG = source_tree.team_dir(HERMES) / "searcher" / "config.example.yaml"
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
# The files of the ``video-inspection`` technic, below ``skills/technic/video-inspection/``: two the team wrote for
# Video Creator and two byte-identical to the live Assistant's copies.
TECHNIC_WRITTEN = ("SKILL.md", "references/explainer.md")
TECHNIC_COPIED = ("references/explainer.json", "scripts/inspection.py")
TECHNIC_FILES = tuple(f"skills/technic/{TECHNIC_NAME}/{name}" for name in (*TECHNIC_WRITTEN, *TECHNIC_COPIED))
# The live files the tree leaves out: the roster generates the profile description.
LEFT_OUT_FILES = (".no-bundled-skills", "profile.yaml")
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
    "video-fallback", "video-analyze-mimo", "youtube-access", "irodori-tts",
    "qwen3-tts", "stt-fallback", "tts-fallback", "media-spend", "skill-topology", "keystow-interactive",
    "clarify-context", "vision-window", "hermes-mobile-app-connector",
)
TOOLSETS = (
    "terminal", "file", "vision", "video_gen", "video", "skills", "memory", "clarify", "youtube_access",
)
# The inspection's only read: YouTube (status, transcript, downloads). The confirmation list is a file in the chat.
INSPECTION_PLUGINS = ("youtube-access",)
INSPECTION_TOOLSETS = ("youtube_access",)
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
    "web", "browser", "cronjob", "x_search", "note_access", "todo", "session_search",
    "computer_use", "screen_listen", "workspace_repos", "workspace_registry", "workspace_drafts", "session_history",
    "characters", "specialist", "connections", "tts", "sfx_gen", "music_gen", "audio_analyze", "image_gen",
    "writing-tools-text", "delegation", "stripe_access", "evm_access", "solana_access", "hyperliquid_access",
)
FOREIGN_TOOLSET_PREFIXES = (
    "signal", "telegram-tools", "discord-tools", "whatsapp", "github-tools", "git-tools", "opencode-tools",
    "writing-tools", "x-tools", "substack-tools", "image_gen", "cloudflare-tools", "google-tools",
)
# Every Google toolset is another domain's: the account and Sheets (the Assistant's), mail, files, comments,
# scripts and the channel's YouTube. The inspection's confirmation list is a file in the chat, so none is read.
FOREIGN_GOOGLE_TOOLSETS = (
    "google-tools-account", "google-tools-sheets", "google-tools-gmail", "google-tools-drive",
    "google-tools-comments", "google-tools-youtube", "google-tools-run",
)
FOREIGN_PLUGINS = (
    "google-tools", "google-tools-guard",
    "workspace-registry", "workspace-drafts", "workspace-repos", "session-history", "screen-listen", "signal-tools",
    "telegram-tools", "discord-tools", "whatsapp-tools", "opencode-tools", "github-tools", "git-tools",
    "writing-tools", "writing-tools-guard", "characters", "specialist-call", "image-fallback", "note-access",
    "x-tools", "x-tools-guard", "substack-tools", "substack-tools-guard", "cron-manifests", "stripe-access",
    "cloudflare-tools", "cloudflare-tools-guard", "cascade", "character-voice", "audio-analyze", "sfx-gen",
    "music-gen",
)
# What a Webapp or mobile session would add to an agent's tools; every agent keeps them off.
DISABLED_TOOLSETS = ("catalog", "project", "mobile_device")
# Keys of the structure the team drops; none may appear anywhere in the configuration.
OLD_CONFIG_KEYS = ("specialist_call", "a2a", "a2a_agents", "webapp")
CONFIG_PROMPT_SECTIONS = (
    "Pipeline", "Briefs", "What you make", "Inspection", "Approvals and spend", "Teammates", "Asking other agents",
    "Long work", "Files and delivery", "QA and evidence", "Memory", "Boundaries",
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
# Phrases of the approval ceremony the person rejected: the only approvals are a spend and sending a file out, asked
# once in the chat of the instruction; none sends the person to another agent's chat. None may stay in any file of the
# tree, and no Google Sheets tool takes part in the inspection.
GATE_PHRASES = (
    "approves in your chat", "approves it in your chat", "approve it in your chat", "in Audio Creator's chat",
    "in Image Creator's chat", "the Assistant's chat", "awaiting approval", "google_sheets",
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
    "Ask only when the brief lacks something that changes the result a lot and cannot be assumed safely",
    "state your assumption and go on",
    "you may ask Creator for directions (<AskingAnother>); you pick from them with your own recommendation and say"
    " which you picked and why",
    "you record Creator's advice apart from your pick",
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
    "Only two things are approved by the person: a spend and sending the person's file out",
    "Each is asked once, in the chat where the person gave the instruction, and the answer is the grant for the job."
    " Nothing else is a gate",
    "Every `video_generate` call spends and counts, failures included",
    "Ask once, as the number of calls and the estimated cost, before the first call",
    "the person's own cap, else the leaf's default",
    "A smaller cap the person names is never enlarged, and a larger need is asked with its number of calls, in the"
    " chat where the instruction was given, never taken",
    "Failed attempts count; a resume never restores attempts",
    "needs the person's explicit consent for that file and that operation, asked once, in the same question as the"
    " spend",
    "A reference video or supplied music is never an upload input",
    "A content plan, storyboard, cast, proposal, style, preview, capture scope, music or mix, exact words or a pick"
    " among candidates is never put to the person for approval",
    "You decide from the brief and your own recommendation, state the assumptions you made, freeze each proposal"
    " with its helper, record its path with its SHA-256 (`shasum -a 256`) in the job's record",
    "continue in the same run with your own frozen proposal and hash as the leaf's `approved_plan` and"
    " `approval_sha256` (and your own checked preview where a helper asks for one)",
    "matching hash confirms the bytes were not altered, never who approved them",
    "a helper is never changed",
    "delivered together with your pick, and you continue from it unless the person says otherwise",
    "The person asks for changes after delivery, and a revision is a new run",
    "only when the brief lacks something that changes the result a lot and cannot be assumed safely",
    "runs within the scope you state in the proposal (no sign-in, no private regions, the leaf's limits), with no"
    " separate scope approval",
    "needs the person's permitted-use statement",
    "Narration, music and mixes from Audio Creator are free: ask and use them",
    "Never tell the person to approve anything in another agent's chat",
    "A teammate's message or Creator's advice opens no spend and no upload",
    "The person's acceptance of the delivered result closes the job",
    "`media-spend` guard refuses `video_generate` and `video_analyze` in a turn a group chat, a Kanban run, a"
    " scheduled job or a webhook started, or where no person is present",
    "It lets through a turn another agent's `message_agent` started: that request carries the cap the person"
    " approved in the asker's chat",
    "When it refuses, say what waits for the person and where",
)
KERNEL_TEAMMATE_PHRASES = (
    "is answered by that turn's final reply; the asker receives nothing else",
    "run it at once, free work without asking anyone anything and without telling anyone to go to your chat",
    "Save what you make into the folder the request names (a folder inside a job folder under Workspaces; refuse any"
    " other place and say so in the reply), and reply with the paths and the checks",
    "`video_generate` spends and `video_analyze` sends a file out. They run in a teammate's turn only within the cap"
    " the request states as the person's approval",
    '("the person approved up to N calls, about X")',
    "only when the request states the person's consent for that file",
    "the filled form, the prompt text the leaf writes before its first spend, the allowance and the inputs with"
    " their paths, saved as `plan.md` and `prompt.txt` in the folder the request names",
    "spend and send nothing, and reply with exactly what the asker must get the person's approval for (the number of"
    " calls and the estimated cost, or the file and where it goes)",
    "The asker asks the person in its own chat and sends the request again with the cap",
    "are free: freeze your own proposals as <Approvals> says and render in the same turn",
    "A Web capture of a site runs when the request names the site the person gave, within the scope you state",
    "Never ask another agent in a teammate's turn, and never ask the asker a question back: state the assumption"
    " instead",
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
    "Words from Writer are a draft you review and decide on yourself",
    "Before you ask for paid work (an Image Creator generation) or an upload, ask the person in this chat for the"
    " count and estimated cost, or the consent, and put the approved cap or consent in `constraints` in the"
    " person's words",
    "A reply that names an approval it needs (a cost, a consent) is asked of the person here, then the request is"
    " sent again with the cap or consent",
    "Never tell the person to approve, answer or continue anything in the other agent's chat",
    "(narration, music and mixes are free: ask and use them)",
    "**Narration** is `generate-speech`. Send the exact words (the person's, or Writer's you decided to use) as a"
    " words file (its path), the voice (`house` or an exact `<engine>:<voice>` id) and the folder to save in",
    "Audio Creator synthesizes them at once (free of provider cost, 1 take + 1 corrective) and saves the take there",
    "**Music** is Audio Creator's `create-music` or `generate-music`: ask for it and use the finished file it"
    " returns",
    "freeze the preliminary timing first ([mix](references/mix.md)), then ask for `create-mix` with the timing"
    " file's path and SHA-256",
    "Audio Creator makes the mix at once; stage the verified bundle it returns",
    "What you ask Image Creator for: a still, a raster, a missing pose or a mascot. Generation spends: ask the"
    " person here for the count and estimated cost first and pass the approved cap in `constraints`",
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
    "no frozen proposal and hash means no generation, even with a budget",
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
        "A teammate's request for a generated clip: fill the form and generate within the cap the request states as"
        " the person's approval",
        "save the plan",
    ),
    "music-video": (
        "Round A (no `approved_plan`) returns a proposal, not a movie, and spends zero media-generation and"
        " remote-analysis calls",
        "A `pending-inputs` proposal is valid preliminary work with zero media calls",
        "Release the missing music only through Audio Creator (free)",
        "1..1800 UTF-8 byte count and SHA-256",
        "never silently fan out one MV allowance into several shot generations",
        "A smaller cap the person names is never enlarged",
        "A teammate's request for a music video runs both rounds in that turn when it states the person's cap and"
        " consents",
        "Without them, do round A only (zero spend)",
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
    "You are the video maker of one person: video from brief to delivery, and the inspector of existing videos",
    "You take a brief directly from the person in your own Bot Chat",
    "requests from teammates through `message_agent`",
    "You neither do nor accept another domain's work",
    "Findings on one existing video come from the analyze leaves, and inspecting existing videos for defects is your"
    " `video-inspection` technic",
    "SOUL.md is authoritative for the persona's voice",
    "What you can make is exactly the leaves under your `video-creator-pipeline` skill",
    "front-matter `form` that you fill yourself from the brief and never show to the person",
    "Reselection does not release a different leaf, scope or grant, restart production or reset spent attempts",
    "Ask only what changes the outcome or a permission",
    "one batched `Q<n>:` block with 2-4 options and your recommendation",
    "A reference-only request ends at the comparison",
    "you may ask Creator for directions and pick from them yourself",
    "otherwise state your assumption and go on",
    "You resolve a character yourself",
    "only approved package content is canon, never a draft or an archive",
    "never scan the home directory or invent a character",
)
PROMPT_VIDEO_PHRASES = (
    "`generate-music-video` writes and freezes a proposal first, with no generation and no upload, and generates"
    " only from that frozen proposal and its SHA-256, within the spend the person answered",
    "Both default to 2 variants + 1 corrective in total, every `video_generate` call counted, failures included",
    "Never upload a reference video or supplied music, never promise exact text, beat or lip sync",
    "never call a silent visual master that awaits assembly a completed musical MV",
    "the final render is made from the exact preview you checked",
    "A generated ad arrives as text-free `generate-clip` shots composed as muted footage",
    "the mix is free, and the verified bundle is staged when the reply wakes you",
    "Play only the master, never its source stems",
    "Never make dummy WAVs",
    "An explicit mode never changes silently",
    "never `browser_exec`, the shared Brave, CDP, copied logins, eval or `computer_use`",
    "A capture runs within that stated scope, with no separate scope approval, also in a teammate's turn that names"
    " the site",
    "The renderer is an explicit choice kept in the proposal, never a silent switch",
    "A missing required performance asset is reported as pending-inputs, never a silent downgrade",
    "the storyboard fixes structure (beats, timing, copy, seams, audio plan), never pixels",
    "the cast is used byte for byte, never redrawn, restyled or generated",
    "never trims, pads or retimes a part to make it fit",
    "a model-made clip with a pixel look is `generate-clip`'s `pixel` style and guarantees none of that",
    "no other leaf reads them, no transitive skill reached from inside them",
    "Never exceed a cap silently: ask, with a cost estimate and the number of calls",
)
PROMPT_GATE_PHRASES = (
    "Only two things are approved by the person: a spend (`video_generate`, asked once as the number of calls and"
    " the estimated cost) and sending the person's file out (an input image sent to a model, `video_analyze`, a"
    " leaf's `remote_analysis`), each once, in the chat where the person gave the instruction",
    "Nothing else is a gate",
    "state your assumptions, freeze each proposal with its helper, and continue in the same run with your own"
    " frozen proposal and hash (and your own checked preview where a helper asks for one)",
    "the person asks for changes afterwards, and a revision is a new run",
    "A budget line is not a spend answer",
    "`media-spend` guard refuses `video_generate` and `video_analyze`",
    "in a turn a group chat, a Kanban run, a scheduled job or a webhook started, or where no person is present",
    "it lets through a turn another agent's `message_agent` started",
    "say what waits for the person and where",
)
PROMPT_TEAMMATE_PHRASES = (
    "A message you receive from a teammate",
    "is answered as that turn's final response, never with `message_agent` back to the sender",
    "run it at once, free work without asking anyone anything and without telling anyone to go to your chat",
    "refuse any other place",
    "`video_generate` spends and `video_analyze` sends a file out, so they run in a teammate's turn only within the"
    " cap the request states as the person's approval",
    "`create-master`, `create-pixel-animation`, `edit-clip` and a local analysis are free and run in the turn",
    "Never ask another agent in a teammate's turn, and never ask the asker a question back: state the assumption"
    " instead",
)
PROMPT_ASKING_PHRASES = (
    "In a turn the person started in your canonical Bot Chat, you may ask another agent with `message_agent`",
    "(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it",
    "One request, one subfolder",
    "A wake is never a fresh approval",
    "when the person says to continue, read the subfolder; never resend",
    "Writer's words are a draft you review and decide on",
    "Before you ask for paid work (an Image Creator generation) or an upload, ask the person here for the count and"
    " estimated cost or the consent, and put the approved cap or consent in `constraints` in the person's words",
    "never tell the person to approve anything in another agent's chat",
    "Narration, music and mixes from Audio Creator are free: ask and use them",
    "Narration is Audio Creator's `generate-speech`: send the exact words you settled as a words file, the voice and"
    " the folder",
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

# What the technic says of who does what, as the team's design fixes it.
TECHNIC_PHRASES = (
    "You run the inspection in a turn the person started in your own Bot Chat",
    "A teammate's request never starts an inspection",
    "You make the picture check yourself with the genre's analyze leaf",
    "needs the person's explicit consent for that operation, asked once for the whole batch in your chat",
    "`skill_view(name=\"youtube-access:read\")`",
    "Speech: ask Audio Creator for `analyze-speech`, at most five videos per request",
    "Thumbnail: ask Image Creator for `analyze-card`, one thumbnail per request",
    "one Searcher request per batch, its `lookup-fact-pack` workflow",
    "Send tier B straight to Researcher, its `verify-claim-check` workflow",
    "Researcher is asked directly: no other agent carries the request",
    "Picture: the genre reference's analyze leaf, run by you, one video at a time",
    "start it as a background run, end the turn, read its result when its exit wakes you",
    "The person answers a Markdown list, one per round, which you make and deliver in your chat; no spreadsheet, no"
    " other agent takes part",
    "Deliver `confirmation-list.md` as a file in your chat (a `MEDIA:/absolute/path` line)",
    "ask the person to answer each ID of the second group with YES, NO or can't tell, a memo if they like, in plain"
    " words in their own language",
    "write their words into `values.json` in the job folder, in the shape `readback` reads",
    '`{"values": [["ID", "Answer", "Memo"], ["F001", "YES", ""], ["F002", "NO", "the caption is right"],'
    ' ["F003", "Can\'t tell", ""]]}`',
    "a YES row for each \"Certain\" finding they left alone",
    "A finding they did not answer gets no row; ask for those in one batched question naming their IDs, never fill"
    " an answer in for them",
    "Work each of those in your chat",
    "ask them in your chat, in one batched question naming the finding ids",
    "the row in `values.json` stays as it was",
    "You write it yourself, in your own turn, as a file",
    "you never send it yourself: the person sends it",
)
# What no file of the technic may carry: the old structure's transport, relay, commissioning and delegation.
TECHNIC_FORBIDDEN = (
    "specialist_call", "kind=", "creative-commissioning", "writer-commissioning", "delegate_task", "through Creator",
    "Creator relay", "carries the tier-B", "resident", "caller", "relay ",
)
# The commands of the live procedure, kept as they are. The spreadsheet's `export` is the one the team drops: the
# confirmation list is the Markdown form `sheet` writes.
TECHNIC_COMMANDS = (
    "inspection.py aspects <genre>",
    "inspection.py script <NN>/src/<id>.<lang>.txt <NN>/src/script.txt",
    "inspection.py init ledger.json --genre <genre> --aspects <a,b,c> --job <job> --language <tag> --sheet-language <tag>",
    "inspection.py focus ledger.json focus-video.txt --route video-creator",
    "inspection.py focus ledger.json focus-audio.txt --route audio-creator",
    "inspection.py import ledger.json <label> <NN>/visual/review-<n>/findings.md --source video-creator",
    "inspection.py triage-speech ledger.json <label> <NN>/speech",
    "inspection.py ask-draft ledger.json asks.md",
    "inspection.py ask-import ledger.json asks.md",
    "inspection.py kinds ledger.json",
    "inspection.py readback ledger.json values.json",
    "inspection.py validate ledger.json --final",
    "inspection.py check ledger.json <report path>",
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
    return sorted({KERNEL, SOUL, CONFIG, *(leaf_file(leaf) for leaf in LEAF_PATHS), *changed, *technic_prose()})


def technic_prose() -> list[Path]:
    """The technic's two files the team wrote; its catalog and script are the live ones, with their own words."""
    return [TECHNIC / name for name in TECHNIC_WRITTEN]


# ── the tree is there ────────────────────────────────────────────────────────


def test_the_tree_holds_the_live_hands_files_less_the_profile_description_plus_the_teams_new_ones() -> None:
    live = {relative(path, LIVE) for path in files_of(LIVE)} - set(LEFT_OUT_FILES)
    assert {relative(path) for path in files_of(TREE)} == live | set(NEW_FILES) | set(TECHNIC_FILES)


def test_the_tree_holds_one_kernel_thirteen_leaves_the_inspection_technic_and_nine_briefs() -> None:
    found = sorted(path.relative_to(SKILLS).parent.as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted([*(f"pipeline/{path}".rstrip("/") for path in SKILL_PATHS), f"technic/{TECHNIC_NAME}"])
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
    assert "You take the person's brief and decide within it, saying what you assumed; the person asks for changes" in text
    assert "Fill nothing in from taste that the brief or the person did not settle when it changes the outcome a lot" in text
    assert "the person decides" not in text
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


def test_no_phrase_of_the_approval_ceremony_is_left_in_the_tree() -> None:
    """Nothing sends the person to another agent's chat or to a spreadsheet to approve what they asked for here."""
    found = [
        f"{relative(path)}: {phrase}"
        for path in files_of(TREE)
        for phrase in GATE_PHRASES
        if phrase in " ".join(path.read_text(encoding="utf-8").split())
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
    """The inspection's confirmation list is Video Creator's own file: the Assistant takes no part in it."""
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
    prose = [KERNEL, SOUL, CONFIG, *(TREE / rel for rel in (*CHANGED_REFERENCES, *NEW_FILES)), *technic_prose()]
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
    held = sorted(
        relative(path) for path in files_of(TREE)
        if "scripts" in path.relative_to(TREE).parts and TECHNIC not in path.parents
    )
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
def test_a_metered_leaf_asks_the_spend_once_and_a_teammates_request_runs_only_within_its_cap(leaf: str) -> None:
    text = " ".join(leaf_file(leaf).read_text(encoding="utf-8").split())
    assert "kernel `<Approvals>`" in text
    assert "kernel `<Teammates>`" in text
    assert "ask the spend once" in text
    assert "the cap" in text
    assert "the client" not in text and "client approval" not in text


def test_generate_music_video_freezes_its_own_proposal_and_takes_its_music_free_from_audio_creator() -> None:
    text = " ".join(leaf_file("music-video/generate").read_text(encoding="utf-8").split())
    assert "copied from your own frozen proposal and its recorded hash (not from the person)" in text
    assert "You first obtain the music from Audio Creator" in text
    assert "the music is free and Audio Creator saves it where you ask" in text
    assert "it never stands for the person's spend answer" in text
    assert "The person may explicitly accept disclosed residual QA gaps and close the job" in text
    assert "proposal frozen" in text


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
    assert "**Inspection** - findings on existing videos." in flat
    assert "is the `video-inspection` technic, loaded with `skill_view(name=\"video-inspection\")`, not a leaf" in flat
    assert "It returns findings only: nothing is edited, uploaded or sent" in flat
    assert "It starts only in a turn the person started in your Bot Chat" in flat


def test_the_kernel_approves_only_a_spend_and_a_file_sent_out_and_gates_nothing_else() -> None:
    text = folded(KERNEL)
    for phrase in KERNEL_APPROVAL_PHRASES:
        assert phrase in text, phrase


def test_the_kernel_answers_a_teammates_request_as_the_final_reply_and_spends_only_within_the_cap_it_states() -> None:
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
        r'skill_view\(name="(?!media-craft|video-inspection|video-creator-pipeline")', KERNEL.read_text(encoding="utf-8")
    )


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
def test_a_brief_runs_a_teammates_request_at_once_and_spends_only_within_the_cap_it_states(subject: str) -> None:
    text = folded(PIPELINE / subject / "references" / "brief.md")
    assert "A teammate's request for" in text
    bullet = text.split("A teammate's request for", 1)[1]
    assert any(phrase in bullet for phrase in ("free local work", "free and runs at once", "the cap the request states",
                                                "states the person's cap")), subject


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
    assert "frozen proposal and checked preview, which you make in this run" in text
    assert (
        "Put a direction change the brief cannot settle, and dependencies, to the person as a question, or ask"
        " Creator for directions"
    ) in text
    assert "Keep required bodies in current context" in text
    assert "`skill_view(name=\"media-craft-motion\")`" in text


def test_the_mix_reference_routes_the_mix_through_audio_creator_and_keeps_its_helper_commands() -> None:
    path = PIPELINE / "references" / "mix.md"
    text = folded(path)
    assert "You do not mix: Audio Creator owns Mix design and rendering, a free job" in text
    assert "ask Audio Creator for `create-mix` with the frozen `timing.json`'s absolute path and its SHA-256" in text
    assert "Audio Creator makes it at once: end the turn, and its reply wakes you with the bundle" in text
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
    assert live["plugins"]["entries"] == {"inspection/video-analyze-mimo": {"allow_tool_override": True}}
    assert config["plugins"]["entries"]["inspection/video-analyze-mimo"] == {"allow_tool_override": True}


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
                   "keystow-interactive", "vision-window", "clarify-context", *INSPECTION_PLUGINS):
        assert plugin in config["plugins"]["enabled"], plugin


def test_the_agent_has_no_toolset_or_plugin_of_another_domain() -> None:
    config = read_config(CONFIG)
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
    assert set(FOREIGN_GOOGLE_TOOLSETS).isdisjoint(config["toolsets"])
    assert set(FOREIGN_GOOGLE_TOOLSETS).isdisjoint(config["platform_toolsets"]["cli"])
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


def test_the_prompt_approves_only_a_spend_and_a_file_sent_out_and_names_the_spend_guard() -> None:
    prompt = prompt_of(read_config(CONFIG))
    for phrase in PROMPT_GATE_PHRASES:
        assert phrase in prompt, phrase


def test_the_prompt_answers_a_teammates_request_as_the_final_response_and_spends_only_within_its_cap() -> None:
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
    for phrase in GATE_PHRASES:
        assert phrase not in prompt, phrase


def test_the_prompt_has_an_inspection_paragraph_that_makes_a_list_in_the_chat_and_sends_nothing() -> None:
    prompt = prompt_of(read_config(CONFIG))
    section = prompt.split("### Inspection")[1].split("### Approvals and spend")[0]
    for phrase in (
        "is the `video-inspection` technic: load it with skill_view and follow it",
        "You fetch through `youtube_access` (status, transcript, video and audio download)",
        "run the picture check yourself with the genre's analyze leaf, one video at a time",
        "you ask Audio Creator for speech, Image Creator for the thumbnail and Searcher or Researcher for facts",
        "The confirmation list is a Markdown file you make with `inspection.py sheet` and deliver in your chat",
        "the person answers it there in plain words",
        "you write those answers as the `values.json` that `inspection.py readback` reads",
        "no spreadsheet and no other agent takes part",
        "Rechecks are worked in your chat",
        "A remote analysis of a video needs the person's consent, asked once for the batch",
        "Findings only: nothing is edited, uploaded or sent, and a report reaches a requester only through the person",
    ):
        assert phrase in section, phrase
    for gone in ("Google", "Assistant", "export.json"):
        assert gone not in section, gone


# ── the inspection technic ───────────────────────────────────────────────────


def test_the_technic_is_a_skill_of_the_technic_shelf_named_for_what_it_does() -> None:
    data = frontmatter(TECHNIC_SKILL)
    assert data["name"] == TECHNIC_NAME
    assert data["metadata"]["hermes"]["category"] == "technic"
    description = " ".join(data["description"].split())
    assert "Runs the picture itself and asks Audio Creator, Image Creator, Searcher and Researcher" in description
    assert "Findings only: nothing is edited, uploaded or sent" in description
    assert "Orchestrates" not in description


@pytest.mark.parametrize("name", TECHNIC_COPIED)
def test_the_technics_catalog_and_script_are_the_live_assistants_byte_for_byte(name: str) -> None:
    assert (TECHNIC / name).read_bytes() == (LIVE_TECHNIC / name).read_bytes()


def test_the_technic_holds_exactly_its_four_files() -> None:
    held = sorted(relative(path, TECHNIC) for path in files_of(TECHNIC))
    assert held == sorted((*TECHNIC_WRITTEN, *TECHNIC_COPIED))


def test_the_technic_keeps_the_ten_steps_and_every_command_of_the_live_procedure() -> None:
    text = folded(TECHNIC_SKILL)
    live = folded(LIVE_TECHNIC / "SKILL.md")
    source = TECHNIC_SKILL.read_text(encoding="utf-8")
    live_source = (LIVE_TECHNIC / "SKILL.md").read_text(encoding="utf-8")
    steps = re.findall(r"^(\d+)\. \*\*([^*]+)\*\*", source, re.MULTILINE)
    assert [number for number, _ in steps] == [str(n) for n in range(1, 11)]
    for command in TECHNIC_COMMANDS:
        assert command in text, command
        assert command in live, command
    # The one step the team changes: the live step 7 exports the spreadsheet, the team's makes the Markdown list.
    export_line, sheet_line = "inspection.py export ledger.json export.json", "inspection.py sheet ledger.json confirmation-list.md"
    assert export_line in live and export_line not in text
    assert sheet_line in text and sheet_line not in live
    swapped = [fence.replace(export_line, sheet_line) for fence in FENCE.findall(live_source)]
    assert [code_shape(fence) for fence in FENCE.findall(source)] == [code_shape(fence) for fence in swapped]


def test_the_technic_says_who_does_what_in_the_team() -> None:
    text = folded(TECHNIC_SKILL)
    for phrase in TECHNIC_PHRASES:
        assert phrase in text, phrase


def test_the_technic_has_no_transport_commissioning_relay_or_delegation() -> None:
    for path in technic_prose():
        text = path.read_text(encoding="utf-8")
        for phrase in TECHNIC_FORBIDDEN:
            assert phrase not in text, (relative(path), phrase)


def test_the_technic_names_no_assistant_and_asks_no_spreadsheet_of_anyone() -> None:
    for path in technic_prose():
        text = folded(path)
        for gone in ("Assistant", "spreadsheet_id", "export.json", "sheet.json", "Google Sheet", "google-tools"):
            assert gone not in text, (relative(path), gone)


def test_the_technic_asks_each_teammate_through_a_folder_of_its_own() -> None:
    text = folded(TECHNIC_SKILL)
    assert "its folder with an empty `.keep` first, the pending request in `job.md`" in text
    assert "An answer past 30 minutes does not wake you: when the person says to continue, read the folder; never resend" in text
    assert "A reply that names an approval it needs (a cost, a consent) is asked of the person in your chat" in text
    assert "never send the person to another agent's chat" in text
    assert "at most five videos per request" in text
    assert "split a larger batch into requests of at most five" in text
    assert "one thumbnail per request" in text
    assert "a folder per request" in text


def test_the_technic_makes_the_list_with_inspection_py_and_takes_the_answers_in_the_chat() -> None:
    text = folded(TECHNIC_SKILL)
    assert "inspection.py sheet ledger.json confirmation-list.md" in text
    assert "one section per video (and an overall one)" in text
    assert "\"Certain\" (reproduced on your side) and \"Needs your eyes or ears\" (each with a checkbox)" in text
    assert "the finding's ID (`F001`)" in text
    assert "(for example \"1 YES, 2 NO, 3 can't tell\"; a bare number is the ID's number, `F001` is 1)" in text
    assert "the list is never sent to the requester" in text
    assert "nobody else is asked" in text
    assert "`--listen` adds the caption-term list" in text
    assert "The confirmation list is the channel between the person and you, nobody else" in text


def test_the_technic_reads_only_youtube_with_a_skill_and_no_google_skill() -> None:
    text = TECHNIC_SKILL.read_text(encoding="utf-8")
    assert re.findall(r'skill_view\(name="([^"]*)"', text) == ["youtube-access:read"]
    assert "google-tools:" not in text


def test_the_technic_asks_for_remote_analysis_consent_once_for_the_batch() -> None:
    text = folded(TECHNIC_SKILL)
    assert "asked once for the whole batch in your chat (kernel `<Approvals>`)" in text
    assert "the `media-spend` guard refuses it in any turn the person did not start" in text
    reference = folded(EXPLAINER_REFERENCE)
    assert "`remote_analysis`: `no` unless the person consented, once for the batch, in your chat" in reference


def test_the_explainer_reference_routes_the_picture_to_the_agents_own_leaf_one_video_at_a_time() -> None:
    text = folded(EXPLAINER_REFERENCE)
    live = folded(LIVE_TECHNIC / "references" / "explainer.md")
    assert "The picture goes to your own `analyze-explainer-video`" in text
    assert "../../../pipeline/explainer-video/analyze/SKILL.md" in EXPLAINER_REFERENCE.read_text(encoding="utf-8")
    assert "run by you for one video at a time" in text
    assert "`deliver` the video's `<NN>/visual/`" in text
    assert "`<deliver>/review-<n>/`" in text and "`findings.md`" in text and "`claims.md`" in text
    assert "specialist_call" in live and "specialist_call" not in text
    assert "creative/commission" not in text


def test_the_technics_links_resolve_inside_the_agents_skills() -> None:
    for path in technic_prose():
        for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
            resolved = (path.parent / target).resolve()
            assert resolved.is_file() and resolved.is_relative_to(SKILLS.resolve()), (relative(path), target)


def test_the_kernel_names_the_technic_and_the_prompt_loads_it_by_name() -> None:
    assert f"`{TECHNIC_NAME}`" in folded(KERNEL)
    assert "`video-inspection` technic: load it with skill_view and follow it" in prompt_of(read_config(CONFIG))


# ── the inspection's reads in the configuration ──────────────────────────────


def test_the_agent_reads_youtube_as_the_marketers_reader_with_downloads() -> None:
    config = read_config(CONFIG)
    assert "youtube-access" in config["plugins"]["enabled"]
    assert "youtube_access" in config["toolsets"]
    assert config["plugins"]["entries"]["social/youtube-access"] == {"settings": {"owner": "marketer"}}


def test_the_agent_has_no_google_tool_because_the_confirmation_list_is_a_file_in_its_chat() -> None:
    config = read_config(CONFIG)
    assert not [name for name in config["toolsets"] if name.startswith("google-tools")]
    assert not [name for name in config["platform_toolsets"]["cli"] if name.startswith("google-tools")]
    assert not [name for name in config["plugins"]["enabled"] if name.startswith("google-tools")]
    assert not [name for name in config["plugins"]["entries"] if "google-tools" in name]
    assert "google" not in CONFIG.read_text(encoding="utf-8").lower()
    assert set(INSPECTION_TOOLSETS) <= set(config["toolsets"])


def test_the_inspections_youtube_read_is_the_same_as_searchers() -> None:
    config, searcher = read_config(CONFIG), read_config(SEARCHER_CONFIG)
    assert config["plugins"]["entries"]["social/youtube-access"] == searcher["plugins"]["entries"]["social/youtube-access"]
