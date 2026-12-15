"""The Assistant's entry and workflow skills as the pipeline tests expect them on disk.

One row each: skill name -> (mode, capability). A capability has only the
modes with an entry of their own, so a row is added or removed on purpose.
Tests reach the kernel, an entry and a workflow only through this module.
"""

import os
from pathlib import Path

ENTRIES = {}

KERNEL = Path(__file__).resolve().parents[1]
SKILLS = KERNEL.parent
# The directory ENTRY_DIRS is relative to.
ENTRY_ROOT = SKILLS
# Where each entry lives under ENTRY_ROOT: the one place this suite writes an
# entry's location (the validator keeps the same table; a test holds them equal).
ENTRY_DIRS = {}
# Where each workflow lives under ENTRY_ROOT: the one place this suite writes a
# workflow's location (the validator keeps the same table; a test holds them equal).
WORKFLOW_DIRS = {
    "github-issue": "writing/github/issue",
    "github-pull-request": "writing/github/pull-request",
    "mail-message": "writing/mail/message",
    "chat-message": "writing/chat/message",
    "note-article": "writing/note/article",
    "substack-article": "writing/substack/article",
    "x-article": "writing/x/article",
    "x-post": "writing/x/post",
    "zenn-article": "writing/zenn/article",
    "investigate-evidence-pack": "research/investigate/evidence-pack",
    "compare-tradeoff-matrix": "research/compare/tradeoff-matrix",
    "verify-fact-check": "research/verify/fact-check",
    "verify-claim-check": "research/verify/claim-check",
    "verify-evidence-screen": "research/verify/evidence-screen",
    "advise-guidance": "research/advise/guidance",
    "lookup-answer": "research/lookup/answer",
    "lookup-fact-pack": "research/lookup/fact-pack",
    "sweep-list": "research/sweep/list",
    "hunt-source-map": "research/hunt/source-map",
    "explain-code": "engineering/explain/code",
    "survey-report": "engineering/survey/report",
    "diagnose-failure": "engineering/diagnose/failure",
    "review-change": "engineering/review/change",
    "change-repository": "engineering/change/repository",
    "build-product": "engineering/build/product",
    "create-repository": "engineering/create/repository",
    "commission-card": "creative/commission/card",
    "commission-icon": "creative/commission/icon",
    "commission-emoji": "creative/commission/emoji",
    "commission-mascot": "creative/commission/mascot",
    "commission-reimagine": "creative/commission/reimagine",
    "commission-kit": "creative/commission/kit",
    "commission-diagram": "creative/commission/diagram",
    "commission-pixel-art": "creative/commission/pixel-art",
    "commission-illustration": "creative/commission/illustration",
    "commission-clip": "creative/commission/clip",
    "commission-music-video": "creative/commission/music-video",
    "commission-ad": "creative/commission/ad",
    "commission-tour": "creative/commission/tour",
    "commission-explainer-video": "creative/commission/explainer-video",
    "commission-promotion": "creative/commission/promotion",
    "commission-master": "creative/commission/master",
    "commission-story": "creative/commission/story",
    "commission-pixel-animation": "creative/commission/pixel-animation",
    "commission-speech": "creative/commission/speech",
    "commission-sfx": "creative/commission/sfx",
    "commission-music": "creative/commission/music",
    "commission-mix": "creative/commission/mix",
    "plan-discovery": "marketing/plan/discovery",
    "plan-positioning": "marketing/plan/positioning",
    "plan-offer": "marketing/plan/offer",
    "plan-channels": "marketing/plan/channels",
    "plan-campaign": "marketing/plan/campaign",
    "review-strategy": "marketing/review/strategy",
    "review-content": "marketing/review/content",
    "analyze-outcomes": "marketing/analyze/outcomes",
}
# The creative workflows' subjects by the hands profile that owns each (the validator derives them from the
# hands leaves; a test holds the two equal), in the registry's order.
CREATIVE_HANDS = {
    "card": "image-creator", "icon": "image-creator", "emoji": "image-creator", "mascot": "image-creator",
    "reimagine": "image-creator", "kit": "image-creator", "diagram": "image-creator",
    "pixel-art": "image-creator", "illustration": "image-creator",
    "clip": "video-creator", "music-video": "video-creator", "ad": "video-creator", "tour": "video-creator",
    "explainer-video": "video-creator", "promotion": "video-creator", "master": "video-creator",
    "story": "video-creator", "pixel-animation": "video-creator",
    "speech": "audio-creator", "sfx": "audio-creator", "music": "audio-creator", "mix": "audio-creator",
}
CREATIVE_SUBJECTS = tuple(CREATIVE_HANDS)
CREATIVE_WORKFLOWS = tuple(f"commission-{subject}" for subject in CREATIVE_SUBJECTS)
# The subjects whose workflow carries no Client guide (their opener says so).
CREATIVE_UNGUIDED = ("diagram", "pixel-art", "illustration", "promotion", "master", "story", "pixel-animation")
# The Client guide's sections, and where the commissioning that follows it begins.
CREATIVE_GUIDE_HEADINGS = ("Use", "Client decisions", "References", "Acceptance")
CREATIVE_COMMISSIONING_START = "\n## Leaves\n"
# The technic every creative workflow loads, and the references it holds.
CREATIVE_TECHNIC = "creative-commissioning"
CREATIVE_REFERENCES = ("reference-research.md", "ui-design.md", "inspection.md", "media-ops.md")
# How a creative workflow documents the path of its technic, relative to its own directory.
CREATIVE_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md"
# What named the creative Plan and Execute entries, which no longer exist: no document may point at them.
RETIRED_CREATIVE_ENTRIES = ("plan-creative", "execute-creative")
# The technic every marketing workflow loads, and how a workflow documents the path of it, relative to its own
# directory.
MARKETING_TECHNIC = "marketing-commissioning"
MARKETING_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md"
# The kind technics the engineering workflows name beside engineering-commissioning, each declaring one
# archetype of its inspection reference (the validator keeps the same table; a test holds them equal).
ENGINEERING_KIND_TECHNICS = ("content-site", "stateful-webapp", "script-automation", "rendered-web-ui")
# What named the Plan, Execute and QA entries of the writing domain, which no longer exist: no document may point at them.
RETIRED_WRITING_POINTERS = tuple(
    pointer for mode in ("plan", "execute", "qa") for pointer in (f"{mode}-writing", f"writing/{mode}")
)


def entry(name):
    """The entry's directory."""
    return ENTRY_ROOT / ENTRY_DIRS[name]


def workflow(name):
    """The workflow's directory."""
    return ENTRY_ROOT / WORKFLOW_DIRS[name]


def technic(name):
    """The technic's directory on the Assistant's technic shelf."""
    return SKILLS / "technic" / name


def engineering_section(name):
    """The engineering-commissioning technic's `plan`, `execute` or `qa` section, whitespace-flattened.

    The technic holds the three stages as top sections of its SKILL.md, so a test that pins one stage reads
    that section only. Plan runs from `## Plan` to `## Execute`, so it holds its own `##` sections (Who owns
    what ... Client guides).
    """
    text = (technic("engineering-commissioning") / "SKILL.md").read_text()
    plan, rest = text.split("\n## Plan\n", 1)[1].split("\n## Execute\n", 1)
    execute, qa = rest.split("\n## Quality assurance\n", 1)
    return " ".join({"plan": plan, "execute": execute, "qa": qa}[name].split())


def engineering_reference(name):
    """A reference file of the engineering-commissioning technic, whitespace-flattened."""
    return " ".join((technic("engineering-commissioning") / "references" / name).read_text().split())


def creative_section(name):
    """The creative-commissioning technic's `plan` or `execute` section, whitespace-flattened.

    The technic holds both as top sections of its SKILL.md. Plan runs from `## Plan` to `## Execute`, so it holds
    its own `##` sections (Choose the conversation ... Handoff); Execute runs to the end of the file.
    """
    text = (technic(CREATIVE_TECHNIC) / "SKILL.md").read_text()
    plan, execute = text.split("\n## Plan\n", 1)[1].split("\n## Execute\n", 1)
    return " ".join({"plan": plan, "execute": execute}[name].split())


def creative_reference(name):
    """A reference file of the creative-commissioning technic, whitespace-flattened."""
    return " ".join((technic(CREATIVE_TECHNIC) / "references" / name).read_text().split())


def creative_parts(subject):
    """A creative workflow's Client guide and its commissioning, each as written (not flattened).

    The guide runs from `## Use` to the commissioning's first section, `## Leaves`, and is empty for a subject
    with no guide.
    """
    head, commissioning = (workflow(f"commission-{subject}") / "SKILL.md").read_text().split(
        CREATIVE_COMMISSIONING_START, 1)
    guide = "## Use\n" + head.split("\n## Use\n", 1)[1] if "\n## Use\n" in head else ""
    return guide, CREATIVE_COMMISSIONING_START.lstrip("\n") + commissioning


def creative_docs():
    """Every Markdown file under the creative workflows and the creative-commissioning technic."""
    return sorted(path for directory in (*(workflow(name) for name in CREATIVE_WORKFLOWS), technic(CREATIVE_TECHNIC))
                  for path in directory.rglob("*.md"))


def campaign_sections():
    """The campaign workflow's `## Plan` and `## Execute` sections, whitespace-flattened."""
    text = " ".join((workflow("plan-campaign") / "SKILL.md").read_text().split())
    return text.split("## Plan", 1)[1].split("## Execute", 1)


def marketing_sections():
    """The marketing-commissioning technic's `## Plan` and `## Execute` sections, whitespace-flattened."""
    text = " ".join((technic(MARKETING_TECHNIC) / "SKILL.md").read_text().split())
    return text.split("## Plan", 1)[1].split("## Execute", 1)


def kernel_fallback(name):
    """The kernel's SKILL.md as the entry's or workflow's `${HERMES_SKILL_DIR}`-relative path."""
    skill = workflow(name) if name in WORKFLOW_DIRS else entry(name)
    return Path(os.path.relpath(KERNEL / "SKILL.md", skill)).as_posix()


def owned_dirs():
    """The kernel's directory and the first directory of every entry's and workflow's path."""
    rels = [*ENTRY_DIRS.values(), *WORKFLOW_DIRS.values()]
    return sorted({KERNEL, *(ENTRY_ROOT / Path(rel).parts[0] for rel in rels)})


def kernel_docs():
    """The kernel's SKILL.md and every Markdown file under its references/."""
    return sorted([KERNEL / "SKILL.md", *(KERNEL / "references").rglob("*.md")])


def entry_docs(names=None):
    """Every Markdown file under the named entries (all entries when None)."""
    names = ENTRIES if names is None else names
    return sorted(path for name in names for path in entry(name).rglob("*.md"))
