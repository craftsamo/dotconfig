#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""Validate Hermes skill topology, metadata, routing, and Git ownership.

The assistant profile owns a kernel, the selectable entry skills listed in
`ASSISTANT_ENTRIES` and the workflows listed in `ASSISTANT_WORKFLOW_DIRS`,
under its skills directory (`ASSISTANT_SKILLS`, the one root). The kernel
sits at `ASSISTANT_KERNEL_DIR`, each entry at its `ASSISTANT_ENTRY_DIRS` row
and each workflow at its `ASSISTANT_WORKFLOW_DIRS` row, all relative to that
root; the directories that hold them (`assistant_owned_dirs`) are what the
structure, link and Git checks walk. Each entry and workflow owns its
references; the kernel holds Chat mode and what the other modes share, and
only shared lookups remain beside it. The
`default-pipeline` skill in the shared skills/ dir is a thin CLI adapter
over that tree. This validator checks the tree topology, entry reference
routing completeness, worker pipeline/technic topology, plugin enablement,
and Git ownership boundaries.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, NamedTuple

try:  # Hermes' YAML 1.1 reader when run on the Hermes test interpreter (no PyYAML there)
    import hermes_yaml as yaml
except ImportError:  # `uv run --script` with the inline PyYAML dependency
    import yaml


HERMES_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = HERMES_ROOT.parent
# Where Hermes runs: real directories holding links into this tree, and the
# skills it writes itself (learned/) beside them — never inside the repository.
HERMES_HOME_ROOT = Path.home() / ".hermes"
# The Assistant's skills directory: the root its kernel, entries, workflows and
# technics are located from, and the one global tests patch.
ASSISTANT_SKILLS = HERMES_ROOT / "profiles" / "assistant" / "skills"
# Where the kernel lives under ASSISTANT_SKILLS.
ASSISTANT_KERNEL_DIR = "pipeline"
WORKER_PROFILES = (
    "researcher",
    "searcher",
    "creator",
    "writer",
    "marketer",
)
# Creator's hands (docs/hands/overview.md "Creator hands"): receive-only A2A
# producers whose skills are `pipeline/<subject>/<verb>/SKILL.md`
# leaves, one deliverable and one form each. Add a profile here when its
# skeleton lands; subjects must stay unique across every listed hands.
HANDS_PROFILES = ("image-creator", "video-creator", "audio-creator")
HANDS_VERBS = ("create", "generate", "edit", "source", "analyze")
HANDS_COSTS = ("free", "metered")
HANDS_FIELD_TYPES = ("text", "image", "file", "path", "int")
HANDS_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
WRITER_VERBS = ("write", "edit", "analyze")
# The `##` headings every Writer workflow carries once, in this order: its inputs,
# then one section per operation. Other `##` sections may sit between them.
WRITER_OPERATION_HEADINGS = ("Inputs", *(verb.capitalize() for verb in WRITER_VERBS))
# Writer's workflows: each holds one deliverable's inputs and rules for every
# operation, at `<destination>/<format>` under Writer's skills root, beside
# `pipeline/` (the kernel, which holds no workflow) and never inside it, and named
# `<destination>-<format>`. This maps each name to its location under that root:
# the one place a Writer workflow's location is written.
WRITER_WORKFLOW_DIRS: dict[str, str] = {
    "x-post": "x/post",
    "x-article": "x/article",
    "note-article": "note/article",
    "zenn-article": "zenn/article",
    "substack-article": "substack/article",
    "mail-message": "mail/message",
    "chat-message": "chat/message",
    "github-issue": "github/issue",
    "github-pull-request": "github/pull-request",
    "script-narration": "script/narration",
    "script-screenplay": "script/screenplay",
    "script-storyboard": "script/storyboard",
    "script-comic": "script/comic",
    "script-slides": "script/slides",
}
WRITER_KERNEL_NAME = "writer-pipeline"
# Searcher's workflows, the same shape: each holds one deliverable's inputs and rules for
# Plan and Build, at `<method>/<deliverable>` under Searcher's skills root, beside
# `pipeline/` (the kernel) and technic/ (one technic per service), named
# `<method>-<deliverable>`.
SEARCHER_WORKFLOW_DIRS: dict[str, str] = {
    "lookup-answer": "lookup/answer",
    "lookup-fact-pack": "lookup/fact-pack",
    "sweep-list": "sweep/list",
    "hunt-source-map": "hunt/source-map",
}
# The `##` headings every Searcher workflow carries once, in this order: its inputs, then one
# section per stage.
SEARCHER_OPERATION_HEADINGS = ("Inputs", "Plan", "Build")
SEARCHER_KERNEL_NAME = "searcher-pipeline"
# The sections the Searcher kernel owns: workflow selection and the mechanics of both stages.
SEARCHER_KERNEL_SECTIONS = ("Workflows", "Plan", "Build")
# What every Searcher workflow's Build carries: the report's shape and the check run against it.
SEARCHER_BUILD_SECTIONS = ("### Output template", "### Verification", "### Handoff")
# Researcher's workflows, the same shape: each holds one deliverable's inputs and rules for
# Plan and Build, at `<mode>/<deliverable>` under Researcher's skills root, beside `pipeline/`
# (the kernel and its one shared reference) and technic/ (one technic per chain or venue), named
# `<mode>-<deliverable>`. Three of them verify: the two extended ones carry the fact check's blocks.
RESEARCHER_WORKFLOW_DIRS: dict[str, str] = {
    "investigate-evidence-pack": "investigate/evidence-pack",
    "compare-tradeoff-matrix": "compare/tradeoff-matrix",
    "verify-fact-check": "verify/fact-check",
    "verify-claim-check": "verify/claim-check",
    "verify-evidence-screen": "verify/evidence-screen",
    "advise-guidance": "advise/guidance",
}
# The `##` headings every Researcher workflow carries once, in this order: its inputs, then one
# section per stage.
RESEARCHER_OPERATION_HEADINGS = ("Inputs", "Plan", "Build")
RESEARCHER_KERNEL_NAME = "researcher-pipeline"
# The sections the Researcher kernel owns: workflow selection and the mechanics of both stages.
RESEARCHER_KERNEL_SECTIONS = ("Workflows", "Plan", "Build")
# What every Researcher workflow's Build carries: the report's shape and the check run against it.
RESEARCHER_BUILD_SECTIONS = ("### Output template", "### Verification", "### Handoff")
# The one document beside the kernel's SKILL.md: how to gather beyond a few direct lookups,
# named under pipeline/references/.
RESEARCHER_KERNEL_REFERENCES = ("gather.md",)
# Marketer's workflows, the same shape: each holds one deliverable's rules for its mode's kernel
# procedure (Plan, Review or Analyze), at `<mode>/<deliverable>` under Marketer's skills root, beside
# `pipeline/` (the kernel, its two references and the browser lease helper) and technic/ (one
# technic per service, the X ranking knowledge and the strategy check), named `<mode>-<deliverable>`.
MARKETER_WORKFLOW_DIRS: dict[str, str] = {
    "plan-discovery": "plan/discovery",
    "plan-positioning": "plan/positioning",
    "plan-offer": "plan/offer",
    "plan-channels": "plan/channels",
    "plan-campaign": "plan/campaign",
    "review-strategy": "review/strategy",
    "review-content": "review/content",
    "analyze-outcomes": "analyze/outcomes",
}
# A Marketer workflow holds no operation sections: the kernel's procedure for its mode is the procedure.
MARKETER_OPERATION_HEADINGS: tuple[str, ...] = ()
MARKETER_KERNEL_NAME = "marketer-pipeline"
# The sections the Marketer kernel owns: workflow selection and one procedure per mode.
MARKETER_KERNEL_SECTIONS = ("Workflows", "Plan", "Review", "Analyze")
# The documents beside the kernel's SKILL.md, named under pipeline/references/, and its one helper.
MARKETER_KERNEL_REFERENCES = ("state.md", "browsing.md")
MARKETER_KERNEL_HELPERS = ("scripts/browser-lease.py",)
# How a Marketer workflow names a technic: a service's `<service>-channel`, `x-ranking` or `strategy-check`.
MARKETER_TECHNIC_NAME = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*-channel|x-ranking|strategy-check)`")
# The technics Marketer must hold, whatever the kernel and the workflows still name: a technic deleted
# together with every mention of it is reported missing.
MARKETER_TECHNICS = (
    "x-channel", "substack-channel", "note-channel", "zenn-channel", "x-ranking", "strategy-check",
)
# The technic the Plan workflows and `review-strategy` require; every other workflow need not name it.
MARKETER_STRATEGY_CHECK = "strategy-check"
MARKETER_STRATEGY_REVIEW = "review-strategy"
# Creator's workflows, the same shape: each holds one hands subject's rules for the kernel's Propose and
# Revise procedures, at `advise/<subject>` under Creator's skills root, beside `pipeline/` (the kernel
# alone) and an empty technic/, named `advise-<subject>`. One row per hands profile's subjects; the
# hands profile that serves a subject is read from the hands leaves, never written here.
CREATOR_WORKFLOW_DIRS: dict[str, str] = {
    "advise-card": "advise/card",
    "advise-icon": "advise/icon",
    "advise-emoji": "advise/emoji",
    "advise-mascot": "advise/mascot",
    "advise-reimagine": "advise/reimagine",
    "advise-kit": "advise/kit",
    "advise-diagram": "advise/diagram",
    "advise-pixel-art": "advise/pixel-art",
    "advise-illustration": "advise/illustration",
    "advise-clip": "advise/clip",
    "advise-music-video": "advise/music-video",
    "advise-ad": "advise/ad",
    "advise-tour": "advise/tour",
    "advise-explainer-video": "advise/explainer-video",
    "advise-promotion": "advise/promotion",
    "advise-master": "advise/master",
    "advise-story": "advise/story",
    "advise-pixel-animation": "advise/pixel-animation",
    "advise-speech": "advise/speech",
    "advise-sfx": "advise/sfx",
    "advise-music": "advise/music",
    "advise-mix": "advise/mix",
}
CREATOR_KERNEL_NAME = "creator-pipeline"
# The sections the Creator kernel owns: workflow selection and one procedure per intent.
CREATOR_KERNEL_SECTIONS = ("Workflows", "Propose", "Revise")
# What a Creator workflow's text says of the kernel: both procedures apply, whichever one is running.
CREATOR_KERNEL_PROCEDURES = "The kernel's `<Propose>` or `<Revise>` procedure applies"
# The kernel's major version: the one that holds both procedures and the workflow table.
CREATOR_PIPELINE_MAJOR = 11
# Shelves of a worker's skills root that are not destinations: no workflow path may start there.
WORKFLOW_RESERVED_DIRS = ("pipeline", "technic", "learned")
SKILL_VIEW_NAME = re.compile(r'skill_view\(name="([^"]*)"\)')
# A workflow's `## Plan` section, its `###` subsections included, up to its `## Build`.
WORKFLOW_PLAN_SECTION = re.compile(r"^## Plan\s*$(.*?)^## Build\s*$", re.S | re.M)
# How a Searcher workflow names a service technic: `<platform>-retrieval` in backticks.
SEARCHER_TECHNIC_NAME = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*-retrieval)`")
# How a Researcher workflow names a chain or venue technic: `<chain>-evidence` in backticks.
RESEARCHER_TECHNIC_NAME = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)*-evidence)`")
# A path, a `skill_view` call or a link that loads Gather: all end in this path.
RESEARCHER_GATHER_PATH = re.compile(r"references/gather\.md")
ALL_PROFILES = ("assistant", *WORKER_PROFILES, *HANDS_PROFILES)
ASSISTANT_ENTRY_PREFIXES = {"plan": "plan", "execute": "execute"}
# The Assistant's entry skills, one row each: skill name -> (mode, capability).
# A capability lists only the modes that have an entry of their own, so a row
# is added or removed here on purpose.
ASSISTANT_ENTRIES: dict[str, tuple[str, str]] = {}
# Where each entry lives under ASSISTANT_SKILLS: the one place an entry's
# location is written.
ASSISTANT_ENTRY_DIRS: dict[str, str] = {}
# The Assistant's workflows: each owns one deliverable from planning to
# handoff, at `<domain>/<destination>/<format>` and named
# `<destination>-<format>`. Where each lives under ASSISTANT_SKILLS: the one
# place a workflow's location is written.
ASSISTANT_WORKFLOW_DIRS: dict[str, str] = {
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
# An Assistant workflow's path has three parts: its domain, destination and format.
ASSISTANT_WORKFLOW_PATH_PARTS = 3
# Shelves beside the kernel that are not skill domains: no entry or workflow
# may start its path there.
ASSISTANT_RESERVED_DIRS = ("technic", "learned")
# Where the writer-commissioning technic lives under ASSISTANT_SKILLS: it holds
# the Writer acceptance contracts (references/acceptance/), and its body may
# claim a contract beside the workflows'.
ASSISTANT_WRITER_COMMISSIONING_DIR = "technic/writer-commissioning"
# Where the research-commissioning technic lives under ASSISTANT_SKILLS: it holds
# the research acceptance contracts (references/acceptance/), one per unit, each
# claimed by the research workflows that declare its unit.
ASSISTANT_RESEARCH_COMMISSIONING_DIR = "technic/research-commissioning"
# Where the engineering-commissioning technic lives under ASSISTANT_SKILLS: its
# references/inspection.md holds one row per archetype, each claimed by exactly
# one engineering workflow or kind technic.
ASSISTANT_ENGINEERING_COMMISSIONING_DIR = "technic/engineering-commissioning"
# Where the creative-commissioning technic lives under ASSISTANT_SKILLS: it holds the
# Plan and Execute every creative workflow reads first, and the references they share
# (ui-design.md is the one guide among them). The workflows link into it and it links
# back, so link checks accept this directory beside the domains' own.
ASSISTANT_CREATIVE_COMMISSIONING_DIR = "technic/creative-commissioning"
# Where the marketing-commissioning technic lives under ASSISTANT_SKILLS: it holds what every
# marketing job shares and the references (funnel, marketing-state, offer-channels) the marketing
# workflows point at. The workflows link into it and it links back, so link checks accept this
# directory beside the domains' own.
ASSISTANT_MARKETING_COMMISSIONING_DIR = "technic/marketing-commissioning"
# The domain the Assistant's marketing workflows sit under: one per Marketer workflow, at
# `marketing/<verb>/<object>` for Marketer's `<verb>/<object>`, with the same name.
ASSISTANT_MARKETING_DOMAIN = "marketing"
# The creative workflows, one per hands subject, sit under `creative/commission/<subject>`.
ASSISTANT_CREATIVE_WORKFLOW_ROOT = ("creative", "commission")
# Where a creative workflow's commissioning begins; its Client guide, when it has one, comes before it.
CREATIVE_COMMISSIONING_HEADING = re.compile(r"^## Leaves\s*$", re.MULTILINE)
# The kind technics beside it: each declares the one archetype row it accepts against.
ASSISTANT_ENGINEERING_KIND_TECHNICS = (
    "content-site", "stateful-webapp", "script-automation", "rendered-web-ui",
)
# The engineering workflows that build and ship a repository change: each declares one inspection row.
ASSISTANT_ENGINEERING_BUILDING_WORKFLOWS = ("change-repository", "build-product", "create-repository")
# The engineering workflows that end in an answer: none declares an inspection row.
ASSISTANT_ENGINEERING_ANSWER_WORKFLOWS = ("explain-code", "survey-report", "diagnose-failure", "review-change")
# An engineering skill's mapping line: ``QA `<archetype>```, the line allowed to wrap after ``QA``.
ENGINEERING_QA_KEY = re.compile(r"QA\s+`([a-z-]+)`")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
# A fenced code block, fences included: a `#` line inside one is no heading.
FENCED_BLOCK = re.compile(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", re.S | re.M)
# An inline code span, opened and closed by backtick runs of the same length: a link written inside one
# is no link.
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:[^\n]|\n(?!\s*\n))+?(?<!`)\1(?!`)")
# Shared lookups beside the kernel: the workspace rules, the resident-session mechanics and in-turn lookups.
REQUIRED_KERNEL_REFERENCES = {"workspace-layout.md", "execute/resident-sessions.md", "execute/lookups.md"}
# The kernel sections: it holds Chat whole and what every domain shares in the other modes.
KERNEL_MODE_SECTIONS = ("Chat", "Plan", "Execute", "QualityAssurance")
# The mode indexes the kernel's <Plan>, <Execute> and <QualityAssurance> sections replaced.
RETIRED_MODE_INDEX = re.compile(r"references/(?:plan|execute|quality-assurance)/index\.md")
# Verification contracts that must exist (migration-loss guard), per
# technic: its directory under ASSISTANT_SKILLS, then the files under its
# references/acceptance/. Extra contracts may grow beside them as long as a
# workflow claims them.
REQUIRED_QA_CONTRACTS = {
    ASSISTANT_RESEARCH_COMMISSIONING_DIR: {
        "evidence-pack.md",
        "tradeoff-matrix.md",
        "fact-check.md",
        "guidance.md",
        "lookup.md",
        "sweep.md",
        "hunt.md",
    },
}


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8").lstrip("\ufeff")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    data = yaml.safe_load(text[4:end])
    return data if isinstance(data, dict) else {}


def hermes_category(data: dict[str, Any]) -> str | None:
    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        return None
    hermes = metadata.get("hermes")
    if not isinstance(hermes, dict):
        return None
    category = hermes.get("category")
    return str(category) if category is not None else None


# ── Assistant pipeline tree ─────────────────────────────────────────────


def rel_skills(path: Path) -> str:
    return path.relative_to(ASSISTANT_SKILLS).as_posix()


def assistant_kernel(skills: Path | None = None) -> Path:
    """The kernel's directory against the current root, never an import-time path."""
    return (ASSISTANT_SKILLS if skills is None else skills) / ASSISTANT_KERNEL_DIR


def assistant_entry_rel(name: str) -> Path:
    """Where an entry lives under ``ASSISTANT_SKILLS``, from ``ASSISTANT_ENTRY_DIRS``."""
    return Path(ASSISTANT_ENTRY_DIRS[name])


def assistant_entry_path(name: str, skills: Path | None = None) -> Path:
    """An entry's directory against the current root, never an import-time path."""
    return (ASSISTANT_SKILLS if skills is None else skills) / assistant_entry_rel(name)


def assistant_workflow_rel(name: str) -> Path:
    """Where a workflow lives under ``ASSISTANT_SKILLS``, from ``ASSISTANT_WORKFLOW_DIRS``."""
    return Path(ASSISTANT_WORKFLOW_DIRS[name])


def assistant_workflow_path(name: str, skills: Path | None = None) -> Path:
    """A workflow's directory against the current root, never an import-time path."""
    return (ASSISTANT_SKILLS if skills is None else skills) / assistant_workflow_rel(name)


def assistant_skill_rel(name: str) -> Path:
    """Where an entry or a workflow lives under ``ASSISTANT_SKILLS``; ``KeyError`` for an unknown name."""
    if name in ASSISTANT_ENTRY_DIRS:
        return assistant_entry_rel(name)
    return assistant_workflow_rel(name)


def assistant_skill_rels() -> list[Path]:
    """The directory of every entry and workflow under ``ASSISTANT_SKILLS``, entries first."""
    return [
        *(assistant_entry_rel(name) for name in ASSISTANT_ENTRIES),
        *(assistant_workflow_rel(name) for name in ASSISTANT_WORKFLOW_DIRS),
    ]


def assistant_owned_dirs(skills: Path | None = None) -> list[Path]:
    """The kernel's directory and the first directory of every entry's and workflow's path."""
    skills = ASSISTANT_SKILLS if skills is None else skills
    owned = {assistant_kernel(skills)}
    owned.update(skills / rel.parts[0] for rel in assistant_skill_rels())
    return sorted(owned)


def assistant_creative_workflows() -> dict[str, str]:
    """The creative workflows by hands subject, ``{subject: workflow name}``, from ``ASSISTANT_WORKFLOW_DIRS``."""
    return {
        rel.name: name
        for name in ASSISTANT_WORKFLOW_DIRS
        if (rel := assistant_workflow_rel(name)).parts[:2] == ASSISTANT_CREATIVE_WORKFLOW_ROOT
    }


def assistant_link_roots(skills: Path | None = None) -> list[Path]:
    """The resolved directories a link in the pipeline's documents may point into.

    The owned directories, and the creative-commissioning technic that the creative
    workflows link to and the marketing-commissioning technic that the marketing
    workflows link to; no other technic and no other domain.
    A technic directory that resolves elsewhere (itself or an ancestor a link) is no
    root: a link into it must not pass because of where the link leads.
    """
    skills = ASSISTANT_SKILLS if skills is None else skills
    roots = [directory.resolve() for directory in assistant_owned_dirs(skills)]
    for technic_dir in (ASSISTANT_CREATIVE_COMMISSIONING_DIR, ASSISTANT_MARKETING_COMMISSIONING_DIR):
        technic = skills / technic_dir
        if technic.resolve() == skills.resolve() / technic_dir:
            roots.append(technic.resolve())
    return roots


def assistant_kernel_fallback(name: str) -> str:
    """The canonical read_file fallback to the kernel's SKILL.md, from entry or workflow ``name``."""
    kernel_skill = os.path.relpath(Path(ASSISTANT_KERNEL_DIR) / "SKILL.md", assistant_skill_rel(name))
    return f"${{HERMES_SKILL_DIR}}/{Path(kernel_skill).as_posix()}"


def assistant_allowed_skill_roots() -> set[tuple[str, ...]]:
    """The SKILL.md paths (relative to ``ASSISTANT_SKILLS``) the kernel, entries and workflows own."""
    return {(ASSISTANT_KERNEL_DIR, "SKILL.md")} | {
        (*rel.parts, "SKILL.md") for rel in assistant_skill_rels()
    }


def assistant_structure_children() -> dict[Path, set[str]]:
    """Directories that hold only entries, workflows and the directories leading to them.

    Maps each such directory (relative to ``ASSISTANT_SKILLS``) to the names it
    may hold: the entry and workflow directories and the directories leading
    to one of them or more. The kernel's directory is always listed.
    """
    skills = set(assistant_skill_rels())
    groups = {parent for skill in skills for parent in skill.parents if parent != Path(".")} - skills
    members = skills | groups
    holders = sorted({Path(ASSISTANT_KERNEL_DIR), *groups})
    return {holder: {member.name for member in members if member.parent == holder} for holder in holders}


def assistant_entry_dir(mode: str, capability: str, skills: Path | None = None) -> Path:
    """Resolve an entry against the current root, never an import-time path."""
    name = f"{ASSISTANT_ENTRY_PREFIXES.get(mode)}-{capability}"
    if name not in ASSISTANT_ENTRIES:
        raise ValueError(f"unknown assistant entry: {mode}/{capability}")
    return assistant_entry_path(name, skills)


def assistant_acceptance_dir(technic: str) -> Path:
    """A technic's acceptance contracts against the current root, never an import-time path."""
    return ASSISTANT_SKILLS / technic / "references" / "acceptance"


def validate_assistant_registry(errors: list[str]) -> None:
    """Refuse a name in both skill tables, a hidden or reserved path, and registered skills that share or nest directories."""
    for name in sorted(set(ASSISTANT_ENTRIES) & set(ASSISTANT_WORKFLOW_DIRS)):
        errors.append(f"assistant skill registered as both entry and workflow: {name}")
    skills = [
        *((name, assistant_entry_rel(name)) for name in ASSISTANT_ENTRIES),
        *((name, assistant_workflow_rel(name)) for name in ASSISTANT_WORKFLOW_DIRS),
    ]
    for name, rel in skills:
        if rel.parts[0] in ASSISTANT_RESERVED_DIRS or any(part.startswith(".") for part in rel.parts):
            errors.append(
                f"assistant skill path must not use a hidden or reserved directory: {name} ({rel.as_posix()})"
            )
    registered = sorted([("assistant-pipeline", Path(ASSISTANT_KERNEL_DIR)), *skills], key=lambda item: item[1])
    for index, (name, rel) in enumerate(registered):
        for other, other_rel in registered[index + 1:]:
            if rel == other_rel or rel in other_rel.parents:
                errors.append(
                    f"assistant skills must not share or nest directories: "
                    f"{name} ({rel.as_posix()}) and {other} ({other_rel.as_posix()})"
                )


def validate_assistant_skill(
    kind: str,
    name: str,
    directory: Path,
    prefix: str,
    prefix_pattern: str,
    errors: list[str],
) -> None:
    """Validate one entry or workflow (``kind``) in ``directory``.

    The description must match ``prefix_pattern`` from its start; ``prefix``
    names what it must frontload in the error.
    """
    skill = directory / "SKILL.md"
    if not skill.is_file():
        errors.append(f"missing assistant {kind} skill: {rel_skills(skill)}")
        return
    validate_skill(skill, name, errors, expected_category="pipeline")
    data = frontmatter(skill)
    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        errors.append(f"assistant {kind} version must be a nonempty string: {name}")
    description = data.get("description", "")
    if not isinstance(description, str) or not re.match(
        rf"^{prefix_pattern}\b", description, re.I
    ):
        errors.append(f"assistant {kind} description must frontload {prefix}: {name}")
    text = skill.read_text(encoding="utf-8").split("\n---\n", 1)[-1]
    dependency = 'skill_view(name="assistant-pipeline")'
    if dependency not in text:
        errors.append(f"assistant {kind} missing dependency {dependency}: {name}")
    read_before = re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", text, re.S)
    block = " ".join(read_before.group(1).split()) if read_before else ""
    for label, pattern in (
        ("full body reuse", r"full[- ]bod(?:y|ies)"),
        ("reuse instruction", r"\bre-?use\b"),
        ("not a past summary", r"(?:not|never|no)\b[^.!?]*\bsummar(?:y|ies)"),
        ("unchanged response", r"unchanged"),
        ("missing earlier body", r"(?:earlier|previous|context)"),
        ("missing body condition", r"(?:missing|unavailable|not\s+(?:available|present))"),
        ("read_file fallback", r"read_file"),
        ("stop if unavailable", r"\bstop\b"),
    ):
        if not re.search(pattern, block, re.I):
            errors.append(f"assistant {kind} ReadBeforeWork missing {label}: {name}")
    canonical = assistant_kernel_fallback(name)
    if canonical not in block:
        errors.append(f"assistant {kind} missing canonical fallback {canonical}: {name}")
    for child in sorted(directory.iterdir()):
        if child.name.startswith("."):
            continue
        if child.name not in {"SKILL.md", "references"}:
            errors.append(f"unexpected assistant {kind} child: {rel_skills(child)}")
    own_refs = directory / "references"
    if own_refs.is_dir():
        for leaf in sorted(own_refs.iterdir()):
            if leaf.name.startswith("."):
                continue
            route = f"references/{leaf.name}" + ("/index.md" if leaf.is_dir() else "")
            if route not in text:
                errors.append(f"{kind} SKILL.md does not route {route}: {name}")
            if leaf.is_dir():
                errors.append(f"no nesting below {kind} references: {rel_skills(leaf)}")
            elif leaf.suffix != ".md":
                errors.append(f"non-markdown reference: {rel_skills(leaf)}")
            elif leaf.name == "index.md":
                errors.append(f"{kind} index must be promoted to SKILL.md: {name}")


def validate_assistant_pipeline(errors: list[str]) -> int:
    """Validate the kernel, exhaustive entry and workflow sets and owned reference trees.

    Returns the markdown reference file count.
    """
    validate_assistant_registry(errors)
    owned = assistant_owned_dirs()
    # Hermes follows nested links but pathlib's recursive validation does
    # not, so reject them first.
    links = {
        path
        for directory in owned
        for path in (directory, *directory.rglob("*"))
        if path.is_symlink()
    }
    if links:
        for path in sorted(links):
            errors.append(f"assistant pipeline must not contain symlinks: {rel_skills(path)}")
        return 0
    kernel = assistant_kernel()
    skill = kernel / "SKILL.md"
    if not skill.is_file():
        errors.append(f"missing assistant pipeline skill: {skill}")
        return 0
    validate_skill(skill, "assistant-pipeline", errors, expected_category="orchestration")
    kernel_text = skill.read_text(encoding="utf-8")
    for tag in KERNEL_MODE_SECTIONS:
        section = re.search(rf"^<{tag}>\n(.*?)^</{tag}>$", kernel_text, re.S | re.M)
        if not section or not section.group(1).strip():
            errors.append(f"assistant kernel must own the <{tag}> section")
    for rel in sorted(REQUIRED_KERNEL_REFERENCES):
        if f"references/{rel}" not in kernel_text:
            errors.append(f"assistant kernel does not route reference: references/{rel}")

    allowed = assistant_allowed_skill_roots()
    for holder, members in assistant_structure_children().items():
        directory = ASSISTANT_SKILLS / holder
        if not directory.is_dir():
            continue
        # A directory leading to entries only groups them; nothing else lives there.
        for child in sorted(directory.iterdir()):
            if child.name.startswith("."):
                continue
            if directory == kernel:
                if child.name == "tests" and child.is_dir():
                    continue
                if child.name in {"SKILL.md", "references"}:
                    continue
            if child.name in members and child.is_dir():
                continue
            errors.append(f"unexpected assistant pipeline child: {rel_skills(child)}")

    references = kernel / "references"
    required_dirs = {
        parent.as_posix()
        for rel in REQUIRED_KERNEL_REFERENCES
        for parent in Path(rel).parents
        if parent != Path(".")
    }
    for rel in sorted(REQUIRED_KERNEL_REFERENCES):
        if not (references / rel).is_file():
            errors.append(f"missing kernel reference: references/{rel}")
    if references.is_dir():
        for path in sorted(references.rglob("*")):
            rel = path.relative_to(references).as_posix()
            if any(part.startswith(".") for part in Path(rel).parts):
                continue
            if (path.is_dir() and rel in required_dirs) or rel in REQUIRED_KERNEL_REFERENCES:
                continue
            errors.append(f"unexpected shared reference: references/{rel}")

    for name, (mode, capability) in sorted(ASSISTANT_ENTRIES.items()):
        prefix = f"{mode} {capability}"
        prefix_pattern = re.escape(prefix).replace(r"\ ", r"[\s:-]+")
        validate_assistant_skill("entry", name, assistant_entry_path(name), prefix, prefix_pattern, errors)

    for name in sorted(ASSISTANT_WORKFLOW_DIRS):
        parts = assistant_workflow_rel(name).parts
        if len(parts) != ASSISTANT_WORKFLOW_PATH_PARTS:
            errors.append(
                f"assistant workflow path must be <domain>/<destination>/<format>: {name}"
            )
            continue
        destination, output_format = parts[1:]
        if name != f"{destination}-{output_format}":
            errors.append(
                f"assistant workflow name must be {destination}-{output_format}: {name}"
            )
        prefix = f"{destination} {output_format}"
        prefix_pattern = re.escape(prefix).replace(r"\ ", r"[\s:-]+")
        validate_assistant_skill(
            "workflow", name, assistant_workflow_path(name), prefix, prefix_pattern, errors
        )

    # Scan every document, including unexpected/nested directories, so an
    # invalid shelf cannot hide an escaping Markdown link.
    files = 0
    link_roots = assistant_link_roots()
    for doc in sorted({doc for directory in owned for doc in directory.rglob("*.md")}):
        files += doc.name != "SKILL.md"
        if doc.name == "SKILL.md" and doc.relative_to(ASSISTANT_SKILLS).parts not in allowed:
            errors.append(f"unexpected skill root: {rel_skills(doc)}")
        if RETIRED_MODE_INDEX.search(doc.read_text(encoding="utf-8")):
            errors.append(f"retired mode index named: {rel_skills(doc)}")
        for link, target in markdown_links(doc):
            if not any(target.is_relative_to(directory) for directory in link_roots):
                errors.append(f"assistant reference link escapes the pipeline: {link} in {rel_skills(doc)}")
            elif not target.is_file():
                errors.append(f"assistant reference link is broken: {link} in {rel_skills(doc)}")

    for technic, required in REQUIRED_QA_CONTRACTS.items():
        directory = assistant_acceptance_dir(technic)
        present = (
            {p.name for p in directory.glob("*.md")} if directory.is_dir() else set()
        )
        for name in sorted(required - present):
            errors.append(
                f"QA contract file missing: {rel_skills(directory / name)}"
            )

    return files


# ── Git ownership ───────────────────────────────────────────────────────


def relative(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def is_ignored(path: Path) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", relative(path)],
        cwd=REPO_ROOT,
        check=False,
    )
    return result.returncode == 0


def tracked_learned_files() -> list[str]:
    result = subprocess.run(
        [
            "git",
            "ls-files",
            "--",
            "hermes/skills/learned/**",
            "hermes/profiles/*/skills/learned/**",
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [line for line in result.stdout.splitlines() if line]


def workflow_destinations(workflows: dict[str, str]) -> list[str]:
    """Return the destinations a profile's workflows sit under, each a directory of its skills root.

    A path with no part (``""``, ``"."``) has no destination and is skipped; the path rule reports it.
    """
    return sorted({Path(directory).parts[0] for directory in workflows.values() if Path(directory).parts})


def writer_workflow_destinations() -> list[str]:
    """The destinations Writer's workflows sit under."""
    return workflow_destinations(WRITER_WORKFLOW_DIRS)


def searcher_workflow_destinations() -> list[str]:
    """The methods Searcher's workflows sit under."""
    return workflow_destinations(SEARCHER_WORKFLOW_DIRS)


def researcher_workflow_destinations() -> list[str]:
    """The modes Researcher's workflows sit under."""
    return workflow_destinations(RESEARCHER_WORKFLOW_DIRS)


def marketer_workflow_destinations() -> list[str]:
    """The modes Marketer's workflows sit under."""
    return workflow_destinations(MARKETER_WORKFLOW_DIRS)


def creator_workflow_destinations() -> list[str]:
    """The verbs Creator's workflows sit under."""
    return workflow_destinations(CREATOR_WORKFLOW_DIRS)


def untracked_managed_files() -> list[str]:
    patterns = [
        "hermes/skills/pipeline/**",
        "hermes/profiles/*/skills/pipeline/**",
        "hermes/profiles/*/skills/technic/**",
        "hermes/plugins/**/skills/**",
        "hermes/plugins/guards/skill-topology/**",
    ]
    patterns += (f"hermes/profiles/writer/skills/{destination}/**" for destination in writer_workflow_destinations())
    patterns += (f"hermes/profiles/searcher/skills/{method}/**" for method in searcher_workflow_destinations())
    patterns += (f"hermes/profiles/researcher/skills/{mode}/**" for mode in researcher_workflow_destinations())
    patterns += (f"hermes/profiles/marketer/skills/{mode}/**" for mode in marketer_workflow_destinations())
    patterns += (f"hermes/profiles/creator/skills/{verb}/**" for verb in creator_workflow_destinations())
    patterns += (f"{relative(directory)}/**" for directory in assistant_owned_dirs())
    result = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", *dict.fromkeys(patterns)],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [line for line in result.stdout.splitlines() if line]


# ── Skill topology ──────────────────────────────────────────────────────


def validate_skill(
    path: Path,
    expected_name: str,
    errors: list[str],
    expected_category: str | None = None,
) -> None:
    data = frontmatter(path)
    if not data:
        errors.append(f"missing or invalid frontmatter: {path}")
        return
    if data.get("name") != expected_name:
        errors.append(f"frontmatter name must be {expected_name}: {path}")
    if expected_category and hermes_category(data) != expected_category:
        errors.append(
            f"metadata.hermes.category must be {expected_category}: {path}"
        )


def learned_skill_files(learned_dir: Path) -> list[Path]:
    """``learned/<name>/SKILL.md`` and ``learned/<category>/<name>/SKILL.md`` —
    ``skill_manage`` nests an optional ``category`` under ``skills.create_dir``."""
    if not learned_dir.is_dir():
        return []
    return sorted(
        path for path in learned_dir.glob("*/SKILL.md")
    ) + sorted(
        path for path in learned_dir.glob("*/*/SKILL.md")
    )


def validate_learned_skills(
    learned_dir: Path, errors: list[str]
) -> tuple[dict[str, Path], set[tuple[str, ...]]]:
    """Validate every learned skill; return ``{name: path}`` and the allowed
    root tuples (relative to the skills dir) for :func:`validate_allowed_skill_roots`."""
    learned: dict[str, Path] = {}
    allowed: set[tuple[str, ...]] = set()
    for path in learned_skill_files(learned_dir):
        name = path.parent.name
        validate_skill(path, name, errors)
        learned[name] = path
        allowed.add(("learned", *path.relative_to(learned_dir).parts))
    return learned, allowed


def validate_allowed_skill_roots(
    skills: Path,
    allowed: set[tuple[str, ...]],
    errors: list[str],
) -> None:
    for entry in skills.iterdir():
        # Relative links into mutable stores have broken silently before; an
        # overlay link left behind by an older install is stale as well.
        if entry.is_symlink():
            errors.append(f"local skill root must not contain symlinks: {entry}")

    for path in sorted(skills.rglob("SKILL.md")):
        rel = path.relative_to(skills)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if rel.parts not in allowed:
            errors.append(f"unexpected skill root: {path}")


# The live overlay checkout, the path the real config.yaml files name in
# skills.external_dirs (a sibling ghq checkout of the public repo).
PRIVATE_OVERLAY = Path.home() / "ghq" / "github.com" / "craftsamo" / "private-dotconfig"


def validate_git_boundary(
    managed: list[Path], learned: Path, errors: list[str]
) -> None:
    for path in managed:
        if path.is_symlink():
            errors.append(f"managed skill path must be a real directory, not a symlink: {path}")
        elif path.exists() and is_ignored(path):
            errors.append(f"managed skill path is gitignored: {path}")
    if learned.resolve().is_relative_to(REPO_ROOT.resolve()):
        errors.append(f"learned skill path must be outside the repository: {learned}")


def learned_root(profile: str) -> Path:
    """The skills Hermes writes for a profile: in its home, beside the links to this tree."""
    home = HERMES_HOME_ROOT if profile == "default" else HERMES_HOME_ROOT / "profiles" / profile
    return home / "skills" / "learned"


def private_config(profile_root: Path) -> Path:
    """The profile's real config.yaml: in the private overlay, mirrored at the public
    path (``~/.hermes`` links it from there; nothing lands in this tree)."""
    return PRIVATE_OVERLAY / "hermes" / profile_root.relative_to(HERMES_ROOT) / "config.yaml"


def validate_plugin_source(errors: list[str]) -> None:
    for name in ("skill-topology",):
        plugin = HERMES_ROOT / "plugins" / "guards" / name
        manifest = plugin / "plugin.yaml"
        implementation = plugin / "__init__.py"
        if not manifest.is_file():
            errors.append(f"{name} manifest not found: {manifest}")
        elif load_yaml(manifest).get("name") != name:
            errors.append(f"{name} manifest has the wrong name: {manifest}")
        if not implementation.is_file():
            errors.append(f"{name} implementation not found: {implementation}")


_QUALIFIED_SKILL_CALL = re.compile(r'skill_view\(name="([A-Za-z0-9_-]+):([A-Za-z0-9_-]+)"')

def plugin_skill_files(errors: list[str] | None = None) -> dict[str, dict[str, Path]]:
    """``{plugin dir name: {skill: SKILL.md}}`` for skills shipped by plugins.

    A plugin sits at ``plugins/<name>`` or ``plugins/<group>/<name>`` and is recognized by its
    ``plugin.yaml``; the slot may be a symlink to an installed plugin directory. Only the
    root and one group level are scanned, and only each plugin's ``skills/*/SKILL.md`` is read.
    A dangling link in a slot is an error. Skills are read only at runtime and registered as
    ``<plugin name>:<skill>``.
    """
    found: dict[str, dict[str, Path]] = {}

    def scan(directory: Path, allow_group: bool) -> None:
        for child in sorted(directory.iterdir()):
            if child.is_symlink() and not child.exists():
                if errors is not None:
                    errors.append(f"dangling plugin directory link: {child}")
                continue
            if not child.is_dir():
                continue
            skills = sorted((child / "skills").glob("*/SKILL.md"))
            if (child / "plugin.yaml").is_file() or skills:
                for path in skills:
                    found.setdefault(child.name, {})[path.parent.name] = path
            elif allow_group and not child.is_symlink():
                scan(child, False)

    root = HERMES_ROOT / "plugins"
    if root.is_dir():
        scan(root, True)
    return found


def external_plugins() -> dict[str, dict[str, Any]]:
    """The third-party plugins ``scripts/external-plugins.json`` pins, by name; none without it."""
    pins = HERMES_ROOT / "scripts" / "external-plugins.json"
    return json.loads(pins.read_text(encoding="utf-8")) if pins.is_file() else {}


def validate_plugin_skills(errors: list[str]) -> int:
    """Skills a plugin ships must be registered by it, and every qualified
    ``skill_view`` call in a profile must name one that exists."""
    import ast

    existing: set[str] = set()
    count = 0
    for plugin, skills in plugin_skill_files(errors).items():
        plugin_dir = next(skills.values().__iter__()).parents[2]
        manifest = plugin_dir / "plugin.yaml"
        if not manifest.is_file():
            errors.append(f"plugin skills without a plugin.yaml: {plugin_dir}")
        elif load_yaml(manifest).get("name") != plugin:
            errors.append(f"plugin.yaml name must be {plugin}: {manifest}")
        registered: set[str] = set()
        init = plugin_dir / "__init__.py"
        if init.is_file():
            for node in ast.walk(ast.parse(init.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "SKILLS" for t in node.targets)
                    and isinstance(node.value, ast.Dict)
                ):
                    registered = {
                        key.value for key in node.value.keys
                        if isinstance(key, ast.Constant) and isinstance(key.value, str)
                    }
        else:
            errors.append(f"plugin has no __init__.py: {plugin_dir}")
        for name, path in skills.items():
            count += 1
            existing.add(f"{plugin}:{name}")
            validate_skill(path, name, errors)
            if name not in registered:
                errors.append(f"plugin skill is not in the plugin's SKILLS table: {path}")
            for entry in path.parent.rglob("*"):
                if entry.is_symlink():
                    errors.append(f"plugin skill must not contain symlinks: {entry}")
        for name in sorted(registered - skills.keys()):
            errors.append(f"SKILLS names {name} but {plugin_dir}/skills/{name}/SKILL.md is missing")
    # A third-party plugin's skills ship in its own release; its pin lists their names.
    existing |= {f"{plugin}:{name}" for plugin, entry in external_plugins().items()
                 for name in entry.get("skills", ())}
    for path in sorted((HERMES_ROOT / "profiles").rglob("*.md")):
        rel = path.relative_to(HERMES_ROOT / "profiles").parts
        if len(rel) < 3 or rel[1] != "skills" or rel[2] == "learned" or ".archive" in rel:
            continue
        for plugin, name in _QUALIFIED_SKILL_CALL.findall(path.read_text(encoding="utf-8")):
            if f"{plugin}:{name}" not in existing:
                errors.append(f"skill_view names a plugin skill that does not exist ({plugin}:{name}): {path}")
    return count


LEARNED_CREATE_DIR = "skills/learned"


def validate_plugin_enabled(profile: str, config: Path, errors: list[str]) -> None:
    if not config.is_file():
        errors.append(f"profile config not found: {config}")
        return
    data = load_yaml(config)
    enabled = data.get("plugins", {}).get("enabled", [])
    if not isinstance(enabled, list) or "skill-topology" not in enabled:
        errors.append(f"skill-topology plugin is not enabled: {config}")
    # Placement of runtime-authored skills is skills.create_dir, not the
    # plugin: skill_manage consults it on every create shape (flat and
    # operations[]), where a tool_request rewrite only saw the flat one.
    skills_cfg = data.get("skills")
    create_dir = skills_cfg.get("create_dir") if isinstance(skills_cfg, dict) else None
    if create_dir != LEARNED_CREATE_DIR:
        errors.append(
            f"skills.create_dir must be {LEARNED_CREATE_DIR!r}, got {create_dir!r}: {config}"
        )
    # A third-party plugin whose writes only a dotconfig guard holds is enabled with that guard.
    # A package that can refuse its own writes while a plugin is not loaded
    # (`requires_setting`) names its guard there too: enabled is not loaded.
    if isinstance(enabled, list):
        entries = (data.get("plugins") or {}).get("entries") or {}
        for plugin, entry in external_plugins().items():
            if plugin not in enabled:
                continue
            for needed in entry.get("requires", ()):
                if needed not in enabled:
                    errors.append(f"{plugin} is enabled without {needed}: {config}")
            setting = entry.get("requires_setting")
            if setting:
                settings = ((entries.get(plugin) or {}).get("settings") or {})
                listed = settings.get(setting)
                for needed in entry.get("requires", ()):
                    if not isinstance(listed, list) or needed not in listed:
                        errors.append(f"{plugin} does not name {needed} in {setting}: {config}")


def validate_profile_configs(profile: str, profile_root: Path, errors: list[str]) -> None:
    """The tracked ``config.example.yaml`` always; the private ``config.yaml`` when linked."""
    validate_plugin_enabled(profile, profile_root / "config.example.yaml", errors)
    real = private_config(profile_root)
    if real.is_file():
        validate_plugin_enabled(profile, real, errors)


def validate_assistant_messaging_config(
    config: Path, errors: list[str]
) -> None:
    """Pin the Assistant's Telegram/Discord front-door parity and routing."""
    if not config.is_file():
        errors.append(f"profile config not found: {config}")
        return

    data = load_yaml(config)
    platform_toolsets = data.get("platform_toolsets", {})
    if not isinstance(platform_toolsets, dict):
        errors.append(f"platform_toolsets must be a mapping: {config}")
        return

    telegram_tools = platform_toolsets.get("telegram")
    discord_tools = platform_toolsets.get("discord")
    if not isinstance(discord_tools, list) or not discord_tools:
        errors.append(f"Assistant Discord toolset must be non-empty: {config}")
    elif discord_tools != telegram_tools:
        errors.append(
            f"Assistant Discord toolset must match Telegram exactly: {config}"
        )

    discord = data.get("discord", {})
    if not isinstance(discord, dict):
        errors.append(f"discord config must be a mapping: {config}")
        return
    allowed_raw = discord.get("allowed_channels")
    if isinstance(allowed_raw, str):
        allowed_channels = {
            channel.strip() for channel in allowed_raw.split(",") if channel.strip()
        }
    elif isinstance(allowed_raw, list):
        allowed_channels = {str(channel) for channel in allowed_raw if str(channel)}
    else:
        allowed_channels = set()
    if not allowed_channels:
        errors.append(f"Assistant Discord channels must be allowlisted: {config}")
    if discord.get("require_mention") is not True:
        errors.append(f"Assistant Discord must require channel mentions: {config}")
    if discord.get("auto_thread") is not True:
        errors.append(f"Assistant Discord auto-threading must stay enabled: {config}")

    bindings = discord.get("channel_skill_bindings", [])
    pipeline_channels: set[str] = set()
    if isinstance(bindings, list):
        for binding in bindings:
            if not isinstance(binding, dict):
                continue
            skills = binding.get("skills")
            if binding.get("skill") == "assistant-pipeline" or (
                isinstance(skills, list) and "assistant-pipeline" in skills
            ):
                pipeline_channels.add(str(binding.get("id")))
    for channel in sorted(allowed_channels - pipeline_channels):
        errors.append(
            f"Assistant Discord channel {channel} must bind assistant-pipeline: {config}"
        )

    prompts = discord.get("channel_prompts", {})
    prompt_channels: set[str] = set()
    if isinstance(prompts, dict):
        prompt_channels = {
            str(channel)
            for channel, prompt in prompts.items()
            if isinstance(prompt, str) and prompt.strip()
        }
    for channel in sorted(allowed_channels - prompt_channels):
        errors.append(
            f"Assistant Discord channel {channel} must have a channel prompt: {config}"
        )
    discord_dm_channels = pipeline_channels - allowed_channels
    if not discord_dm_channels:
        errors.append(f"Assistant Discord must bind at least one DM channel: {config}")
    for channel in sorted(pipeline_channels - prompt_channels):
        errors.append(
            f"Assistant Discord binding {channel} must have a channel prompt: {config}"
        )

    telegram = data.get("telegram", {})
    telegram_bindings = (
        telegram.get("channel_skill_bindings", [])
        if isinstance(telegram, dict)
        else []
    )
    telegram_pipeline_chats: set[str] = set()
    if isinstance(telegram_bindings, list):
        for binding in telegram_bindings:
            if not isinstance(binding, dict):
                continue
            skills = binding.get("skills")
            if binding.get("skill") == "assistant-pipeline" or (
                isinstance(skills, list) and "assistant-pipeline" in skills
            ):
                telegram_pipeline_chats.add(str(binding.get("id")))

    telegram_prompts = (
        telegram.get("channel_prompts", {}) if isinstance(telegram, dict) else {}
    )
    telegram_prompt_chats: set[str] = set()
    if isinstance(telegram_prompts, dict):
        telegram_prompt_chats = {
            str(chat)
            for chat, prompt in telegram_prompts.items()
            if isinstance(prompt, str) and prompt.strip()
        }

    platforms = data.get("platforms", {})
    telegram_platform = (
        platforms.get("telegram", {}) if isinstance(platforms, dict) else {}
    )
    telegram_extra = (
        telegram_platform.get("extra", {})
        if isinstance(telegram_platform, dict)
        else {}
    )
    dm_topics = (
        telegram_extra.get("dm_topics", [])
        if isinstance(telegram_extra, dict)
        else []
    )
    telegram_root_chats: set[str] = set()
    if isinstance(dm_topics, list):
        telegram_root_chats = {
            str(chat.get("chat_id"))
            for chat in dm_topics
            if isinstance(chat, dict) and chat.get("chat_id") is not None
        }
    if not telegram_root_chats:
        errors.append(f"Assistant Telegram root chat must be configured: {config}")
    for chat in sorted(telegram_root_chats - telegram_pipeline_chats):
        errors.append(
            f"Assistant Telegram chat {chat} must bind assistant-pipeline: {config}"
        )
    for chat in sorted(telegram_root_chats - telegram_prompt_chats):
        errors.append(
            f"Assistant Telegram chat {chat} must have a channel prompt: {config}"
        )


def validate_worker(
    profile: str,
    errors: list[str],
    dispatch: Path | None = None,
) -> tuple[int, int]:
    profile_root = HERMES_ROOT / "profiles" / profile
    skills = profile_root / "skills"
    pipeline_name = f"{profile}-pipeline"
    pipeline_dir = skills / "pipeline"
    pipeline = pipeline_dir / "SKILL.md"
    technic_dir = skills / "technic"
    learned_dir = learned_root(profile)

    if not pipeline.is_file():
        errors.append(f"missing root pipeline: {pipeline}")
    else:
        validate_skill(pipeline, pipeline_name, errors)

    if not technic_dir.is_dir():
        errors.append(f"missing technic directory: {technic_dir}")

    leaves: dict[str, Path] = {}
    if technic_dir.is_dir():
        for path in sorted(technic_dir.glob("*/SKILL.md")):
            name = path.parent.name
            validate_skill(path, name, errors, expected_category="technic")
            if name in leaves:
                errors.append(
                    f"duplicate technic name {name}: {leaves[name]} and {path}"
                )
            leaves[name] = path

    learned, learned_roots = validate_learned_skills(learned_dir, errors)

    allowed = {("pipeline", "SKILL.md")}
    allowed.update(("technic", name, "SKILL.md") for name in leaves)
    workflows: dict[str, Path] = {}
    if profile == "creator":
        validate_creator_kernel_shelf(pipeline_dir, errors)
        workflows = validate_creator_workflows(skills, errors)
        validate_creator_hands_parity(workflows, errors)
        validate_creator_kernel(skills, workflows, errors)
        validate_creator_documents(skills, leaves, workflows, errors)
        for name in workflows.keys() & (leaves.keys() | learned.keys()):
            errors.append(f"duplicate creator skill name: {name}")
        allowed.update(path.relative_to(skills).parts for path in workflows.values())
    if profile == "writer":
        validate_writer_kernel_shelf(pipeline_dir, errors)
        workflows = validate_writer_workflows(skills, errors)
        validate_writer_technics(skills, leaves, workflows, errors)
        for name in workflows.keys() & (leaves.keys() | learned.keys()):
            errors.append(f"duplicate writer skill name: {name}")
        allowed.update(path.relative_to(skills).parts for path in workflows.values())
    if profile == "marketer":
        validate_marketer_kernel_shelf(pipeline_dir, errors)
        workflows = validate_marketer_workflows(skills, errors)
        validate_marketer_technics(skills, leaves, workflows, errors)
        validate_marketer_kernel(skills, workflows, leaves, errors)
        validate_marketer_documents(skills, leaves, workflows, errors)
        for name in workflows.keys() & (leaves.keys() | learned.keys()):
            errors.append(f"duplicate marketer skill name: {name}")
        allowed.update(path.relative_to(skills).parts for path in workflows.values())
    if profile == "searcher":
        validate_searcher_kernel_shelf(pipeline_dir, errors)
        workflows = validate_searcher_workflows(skills, errors)
        validate_searcher_technics(skills, leaves, workflows, errors)
        validate_searcher_kernel(skills, workflows, errors)
        validate_searcher_documents(skills, leaves, workflows, errors)
        for name in workflows.keys() & (leaves.keys() | learned.keys()):
            errors.append(f"duplicate searcher skill name: {name}")
        allowed.update(path.relative_to(skills).parts for path in workflows.values())
    if profile == "researcher":
        validate_researcher_kernel_shelf(pipeline_dir, errors)
        workflows = validate_researcher_workflows(skills, errors)
        validate_researcher_technics(skills, leaves, workflows, errors)
        validate_researcher_kernel(skills, workflows, leaves, errors)
        validate_researcher_documents(skills, leaves, workflows, errors)
        for name in workflows.keys() & (leaves.keys() | learned.keys()):
            errors.append(f"duplicate researcher skill name: {name}")
        allowed.update(path.relative_to(skills).parts for path in workflows.values())
    allowed.update(learned_roots)
    validate_allowed_skill_roots(skills, allowed, errors)

    if dispatch:
        resolved = dispatch if dispatch.is_absolute() else HERMES_ROOT / dispatch
        if not resolved.is_file():
            errors.append(f"dispatch reference not found: {resolved}")
        else:
            dispatch_text = resolved.read_text(encoding="utf-8")
            for name in sorted(leaves):
                if f"`{name}`" not in dispatch_text:
                    errors.append(f"dispatch reference does not name {name}")

    managed = [pipeline_dir, technic_dir]
    if profile == "writer":
        managed += (skills / destination for destination in writer_workflow_destinations())
    if profile == "searcher":
        managed += (skills / method for method in searcher_workflow_destinations())
    if profile == "researcher":
        managed += (skills / mode for mode in researcher_workflow_destinations())
    if profile == "marketer":
        managed += (skills / mode for mode in marketer_workflow_destinations())
    if profile == "creator":
        managed += (skills / verb for verb in creator_workflow_destinations())
    validate_git_boundary(managed, learned_dir, errors)
    validate_profile_configs(profile, profile_root, errors)
    return len(leaves) + len(workflows), len(learned)


def writer_read_phrases(name: str, kernel_rel: str) -> tuple[str, ...]:
    """What a Writer workflow's ``<ReadBeforeWork>`` block must say; ``kernel_rel`` is the kernel's path from it."""
    return (
        'skill_view(name="writer-pipeline")',
        f"${{HERMES_SKILL_DIR}}/{kernel_rel}",
        "the full `writer-pipeline` kernel",
        "as Writer", "current context", "past load or summary", "Re-evaluate",
        "Reuse", "unchanged", "read_file", "next_offset", "stop the affected action",
        "Client reading", "inherit Writer's role",
    )


def searcher_read_phrases(name: str, kernel_rel: str) -> tuple[str, ...]:
    """What a Searcher workflow's ``<ReadBeforeWork>`` block must say.

    It names the kernel, the workflow itself and a technic, each with the path it is recovered from.
    """
    up = Path(kernel_rel).parents[1].as_posix()
    return (
        'skill_view(name="searcher-pipeline")',
        f"${{HERMES_SKILL_DIR}}/{kernel_rel}",
        "the full `searcher-pipeline` kernel",
        "as Searcher", "current context", "past load or summary",
        f'skill_view(name="{name}")', "${HERMES_SKILL_DIR}/SKILL.md",
        f"${{HERMES_SKILL_DIR}}/{up}/technic/<name>/SKILL.md",
        "unchanged", "read_file", "next_offset", "stop the affected action",
        "Client reading", "inherit Searcher's role",
    )


def researcher_read_phrases(name: str, kernel_rel: str) -> tuple[str, ...]:
    """What a Researcher workflow's ``<ReadBeforeWork>`` block must say.

    It names the kernel, the workflow itself, a technic and the Gather reference, each with the
    path it is recovered from.
    """
    up = Path(kernel_rel).parents[1].as_posix()
    return (
        'skill_view(name="researcher-pipeline")',
        f"${{HERMES_SKILL_DIR}}/{kernel_rel}",
        "the full `researcher-pipeline` kernel",
        "as Researcher", "current context", "past load, preload or summary",
        f'skill_view(name="{name}")', "${HERMES_SKILL_DIR}/SKILL.md",
        f"${{HERMES_SKILL_DIR}}/{up}/technic/<name>/SKILL.md",
        'skill_view(name="researcher-pipeline", file_path="references/gather.md")',
        f"${{HERMES_SKILL_DIR}}/{up}/pipeline/references/gather.md",
        "unchanged", "read_file", "next_offset", "stop the affected action",
        "Client reading", "inherit Researcher's role",
    )


def marketer_read_phrases(name: str, kernel_rel: str) -> tuple[str, ...]:
    """What a Marketer workflow's ``<ReadBeforeWork>`` block must say.

    It names the kernel, the workflow itself and a technic, each with the path it is recovered from,
    and keeps the kernel's rules for reuse, per-turn selection and grants.
    """
    up = Path(kernel_rel).parents[1].as_posix()
    return (
        'skill_view(name="marketer-pipeline")',
        f"${{HERMES_SKILL_DIR}}/{kernel_rel}",
        "the full `marketer-pipeline` kernel",
        "as Marketer", "on each user turn or completion",
        "before a mode, target, platform or scope-changing action",
        "current context", "reuse full-body instructions", "never a past load, preload or summary",
        "${HERMES_SKILL_DIR}/SKILL.md",
        f"${{HERMES_SKILL_DIR}}/{up}/technic/<name>/SKILL.md",
        "does not restart the job, reset approvals or expand a grant",
        "unchanged", "the earlier body is unavailable", "read_file", "next_offset",
        "If the body remains missing, stop the affected action",
    )


def creator_read_phrases(name: str, kernel_rel: str) -> tuple[str, ...]:
    """What a Creator workflow's ``<ReadBeforeWork>`` block must say.

    It names the kernel and the workflow itself, each with the path it is recovered from, and
    keeps the kernel's rules for reuse, per-turn selection and grants. A workflow serves both of
    the kernel's procedures, so the block names them rather than a technic.
    """
    return (
        'skill_view(name="creator-pipeline")',
        f"${{HERMES_SKILL_DIR}}/{kernel_rel}",
        "the full `creator-pipeline` kernel",
        "as Creator", "on each inbound turn or completion",
        "before a change of procedure, subject or scope",
        "current context", "reuse full-body instructions", "never a past load, preload or summary",
        "${HERMES_SKILL_DIR}/SKILL.md",
        "The kernel's `<Propose>` or `<Revise>` procedure",
        "does not restart the job or grant anything",
        "unchanged", "the earlier body is unavailable", "read_file", "next_offset",
        "If the body remains missing, stop the affected action",
    )


class WorkflowShelf(NamedTuple):
    """How a worker profile lays out its workflows: skills at ``<part>/<part>`` beside the kernel.

    The checks below read a shelf instead of a profile name, so each profile only states how it
    differs. ``technic_mark`` is how a workflow names a technic, with ``{name}`` for the technic, and
    is left empty where the shelf has no technics; ``templated_technics`` is set where a workflow
    names its technics by that mark and recovers them all through one ``technic/<name>/SKILL.md``
    path, instead of loading each with ``skill_view``.

    ``kernel_sections`` open and close in the kernel's ``SKILL.md``; ``build_sections`` are the lines
    every workflow's Build carries. ``technic_name`` finds the technics a workflow names in its text,
    each of which must exist. ``kernel_references`` are the only documents beside the kernel's
    ``SKILL.md``, named under ``pipeline/references/``, and the kernel links each; where
    ``kernel_links_technics`` is set it links every technic too, and where ``kernel_names_technics``
    is set it names every technic by ``technic_mark``. ``kernel_helpers`` are the only other files
    beside the kernel, each a path under ``pipeline/``. ``required_technics`` is set where a workflow
    need not name every technic: it returns, from a workflow's name and the technics that exist, the
    ones that workflow must name. ``expected_technics`` are the technics the shelf must hold: each
    one missing is reported even when no workflow names it.
    """

    role: str
    kernel_name: str
    workflows: dict[str, str]
    category: str
    part_names: tuple[str, str]
    operation_headings: tuple[str, ...]
    read_phrases: Callable[[str, str], tuple[str, ...]]
    technic_mark: str = ""
    templated_technics: bool = False
    kernel_sections: tuple[str, ...] = ()
    build_sections: tuple[str, ...] = ()
    technic_name: re.Pattern[str] | None = None
    kernel_references: tuple[str, ...] = ()
    kernel_links_technics: bool = False
    kernel_names_technics: bool = False
    kernel_helpers: tuple[str, ...] = ()
    required_technics: Callable[[str, Iterable[str]], Iterable[str]] | None = None
    expected_technics: tuple[str, ...] = ()


def writer_shelf() -> WorkflowShelf:
    """Writer's shelf against the current ``WRITER_WORKFLOW_DIRS``, never an import-time table."""
    return WorkflowShelf(
        role="writer",
        kernel_name=WRITER_KERNEL_NAME,
        workflows=WRITER_WORKFLOW_DIRS,
        category="writing",
        part_names=("destination", "format"),
        operation_headings=WRITER_OPERATION_HEADINGS,
        read_phrases=writer_read_phrases,
        technic_mark='skill_view(name="{name}")',
    )


def searcher_shelf() -> WorkflowShelf:
    """Searcher's shelf against the current ``SEARCHER_WORKFLOW_DIRS``, never an import-time table."""
    return WorkflowShelf(
        role="searcher",
        kernel_name=SEARCHER_KERNEL_NAME,
        workflows=SEARCHER_WORKFLOW_DIRS,
        category="search",
        part_names=("method", "deliverable"),
        operation_headings=SEARCHER_OPERATION_HEADINGS,
        read_phrases=searcher_read_phrases,
        technic_mark="`{name}`",
        templated_technics=True,
        kernel_sections=SEARCHER_KERNEL_SECTIONS,
        build_sections=SEARCHER_BUILD_SECTIONS,
        technic_name=SEARCHER_TECHNIC_NAME,
    )


def researcher_shelf() -> WorkflowShelf:
    """Researcher's shelf against the current ``RESEARCHER_WORKFLOW_DIRS``, never an import-time table."""
    return WorkflowShelf(
        role="researcher",
        kernel_name=RESEARCHER_KERNEL_NAME,
        workflows=RESEARCHER_WORKFLOW_DIRS,
        category="research",
        part_names=("mode", "deliverable"),
        operation_headings=RESEARCHER_OPERATION_HEADINGS,
        read_phrases=researcher_read_phrases,
        technic_mark="`{name}`",
        templated_technics=True,
        kernel_sections=RESEARCHER_KERNEL_SECTIONS,
        build_sections=RESEARCHER_BUILD_SECTIONS,
        technic_name=RESEARCHER_TECHNIC_NAME,
        kernel_references=RESEARCHER_KERNEL_REFERENCES,
        kernel_links_technics=True,
    )


def marketer_required_technics(workflow: str, technics: Iterable[str]) -> list[str]:
    """The technics Marketer workflow ``workflow`` must name: all but the strategy check, which only the
    Plan workflows and ``review-strategy`` require."""
    checks_strategy = workflow.partition("-")[0] == "plan" or workflow == MARKETER_STRATEGY_REVIEW
    return [name for name in technics if checks_strategy or name != MARKETER_STRATEGY_CHECK]


def marketer_shelf() -> WorkflowShelf:
    """Marketer's shelf against the current ``MARKETER_WORKFLOW_DIRS``, never an import-time table."""
    return WorkflowShelf(
        role="marketer",
        kernel_name=MARKETER_KERNEL_NAME,
        workflows=MARKETER_WORKFLOW_DIRS,
        category="marketing",
        part_names=("mode", "deliverable"),
        operation_headings=MARKETER_OPERATION_HEADINGS,
        read_phrases=marketer_read_phrases,
        technic_mark="`{name}`",
        templated_technics=True,
        kernel_sections=MARKETER_KERNEL_SECTIONS,
        technic_name=MARKETER_TECHNIC_NAME,
        kernel_references=MARKETER_KERNEL_REFERENCES,
        kernel_names_technics=True,
        kernel_helpers=MARKETER_KERNEL_HELPERS,
        required_technics=marketer_required_technics,
        expected_technics=MARKETER_TECHNICS,
    )


def creator_shelf() -> WorkflowShelf:
    """Creator's shelf against the current ``CREATOR_WORKFLOW_DIRS``, never an import-time table.

    It has no operation headings, technics, kernel references or helpers: the kernel's two
    procedures are the procedures, and new capability is a hands leaf.
    """
    return WorkflowShelf(
        role="creator",
        kernel_name=CREATOR_KERNEL_NAME,
        workflows=CREATOR_WORKFLOW_DIRS,
        category="creative",
        part_names=("verb", "subject"),
        operation_headings=(),
        read_phrases=creator_read_phrases,
        kernel_sections=CREATOR_KERNEL_SECTIONS,
    )


def validate_read_contract(shelf: WorkflowShelf, name: str, path: Path, kernel_rel: str, errors: list[str]) -> None:
    """Check workflow ``name``'s ``<ReadBeforeWork>`` block.

    ``kernel_rel`` is the kernel's ``SKILL.md`` from the workflow's own directory, the path
    the block names for recovering the kernel.
    """
    text = path.read_text(encoding="utf-8")
    match = re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", text, re.S)
    block = " ".join(match.group(1).split()) if match else ""
    for required in shelf.read_phrases(name, kernel_rel):
        if required not in block:
            errors.append(f"{shelf.role} ReadBeforeWork missing {required}: {path}")


def validate_kernel_shelf(shelf: WorkflowShelf, pipeline_dir: Path, errors: list[str]) -> None:
    """``pipeline/`` holds the kernel's ``SKILL.md`` only; any other skill there is a retired entry."""
    first, second = shelf.part_names
    for path in sorted(pipeline_dir.rglob("SKILL.md")):
        if path != pipeline_dir / "SKILL.md":
            errors.append(
                f"retired {shelf.role.capitalize()} entry under pipeline/ "
                f"(workflows sit at <{first}>/<{second}>): {path}"
            )


def validate_writer_kernel_shelf(pipeline_dir: Path, errors: list[str]) -> None:
    """Writer's ``pipeline/`` holds the kernel's ``SKILL.md`` only."""
    validate_kernel_shelf(writer_shelf(), pipeline_dir, errors)


def validate_kernel_documents(shelf: WorkflowShelf, pipeline_dir: Path, errors: list[str]) -> None:
    """``pipeline/`` holds the kernel's ``SKILL.md``, the ``shelf.kernel_references`` and the
    ``shelf.kernel_helpers``, no other document.

    Dotfiles are editor metadata and are not read, except a skill, which is a retired entry
    wherever it sits. A reference or helper the shelf names must exist.
    """
    role = shelf.role
    allowed = {f"references/{name}" for name in shelf.kernel_references} | set(shelf.kernel_helpers)
    found: set[str] = set()
    for path in sorted(pipeline_dir.rglob("*")):
        rel = path.relative_to(pipeline_dir)
        if path.is_file() and rel.name != "SKILL.md" and not any(part.startswith(".") for part in rel.parts):
            found.add(rel.as_posix())
            if rel.as_posix() not in allowed:
                errors.append(f"unexpected {role} document: {rel.as_posix()}")
    for rel in sorted(allowed - found):
        errors.append(f"missing {role} document: {rel}")


def validate_searcher_kernel_shelf(pipeline_dir: Path, errors: list[str]) -> None:
    """Searcher's ``pipeline/`` holds the kernel alone: its ``SKILL.md``, no other skill or document."""
    validate_kernel_shelf(searcher_shelf(), pipeline_dir, errors)
    validate_kernel_documents(searcher_shelf(), pipeline_dir, errors)


def validate_researcher_kernel_shelf(pipeline_dir: Path, errors: list[str]) -> None:
    """Researcher's ``pipeline/`` holds the kernel's ``SKILL.md`` and ``references/gather.md`` only."""
    validate_kernel_shelf(researcher_shelf(), pipeline_dir, errors)
    validate_kernel_documents(researcher_shelf(), pipeline_dir, errors)


def validate_marketer_kernel_shelf(pipeline_dir: Path, errors: list[str]) -> None:
    """Marketer's ``pipeline/`` holds the kernel's ``SKILL.md``, its two references and the browser lease helper only."""
    validate_kernel_shelf(marketer_shelf(), pipeline_dir, errors)
    validate_kernel_documents(marketer_shelf(), pipeline_dir, errors)


def validate_creator_kernel_shelf(pipeline_dir: Path, errors: list[str]) -> None:
    """Creator's ``pipeline/`` holds the kernel's ``SKILL.md`` only: no entry, reference or helper."""
    validate_kernel_shelf(creator_shelf(), pipeline_dir, errors)
    validate_kernel_documents(creator_shelf(), pipeline_dir, errors)


def uncommented_line(line: str, in_comment: bool) -> tuple[str, bool]:
    """``line`` without its HTML comment text, and whether a comment is still open at its end."""
    kept: list[str] = []
    pos = 0
    while pos < len(line):
        if in_comment:
            end = line.find("-->", pos)
            if end < 0:
                break
            pos, in_comment = end + 3, False
        else:
            start = line.find("<!--", pos)
            if start < 0:
                kept.append(line[pos:])
                break
            kept.append(line[pos:start])
            pos, in_comment = start + 4, True
    return "".join(kept), in_comment


def section_headings(text: str) -> list[str]:
    """The ``## `` headings of ``text`` outside fenced code blocks and HTML comments.

    Fences and comments are tracked in one pass, so a ``<!--`` inside a fence opens no comment and
    a fence marker inside a comment opens no fence. Trailing space is removed.
    """
    headings: list[str] = []
    fence: str | None = None
    in_comment = False
    for raw in text.splitlines():
        if fence is None:
            line, in_comment = uncommented_line(raw, in_comment)
        else:
            line = raw
        stripped = line.strip()
        marker = re.match(r"(`{3,}|~{3,})", stripped)
        if fence is None and marker:
            fence = marker.group(1)
        elif fence is not None and marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) \
                and stripped == marker.group(1):
            fence = None
        elif fence is None and line.startswith("## "):
            headings.append(line.rstrip())
    return headings


def prose_text(text: str) -> str:
    """``text`` without HTML comments, fenced code blocks and inline code spans: what a reader sees as prose.

    Comments and fences are tracked in one pass as in ``section_headings``, so a ``<!--`` inside a
    fence opens no comment and a fence marker inside a comment opens no fence. A fenced block is
    dropped line by line, marker lines included.
    """
    kept: list[str] = []
    fence: str | None = None
    in_comment = False
    for raw in text.splitlines():
        if fence is None:
            line, in_comment = uncommented_line(raw, in_comment)
        else:
            line = raw
        stripped = line.strip()
        marker = re.match(r"(`{3,}|~{3,})", stripped)
        if fence is None and marker:
            fence = marker.group(1)
        elif fence is not None:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) \
                    and stripped == marker.group(1):
                fence = None
        else:
            kept.append(line)
    return CODE_SPAN.sub("", "\n".join(kept))


def validate_operation_headings(shelf: WorkflowShelf, path: Path, errors: list[str]) -> None:
    """Check a workflow's ``## Inputs`` heading and one heading per operation of its shelf.

    Each appears exactly once as a plain heading, in that order; other ``##`` sections may sit
    between them. Headings inside a fenced code block, HTML comments and the frontmatter are
    not read.
    """
    role = shelf.role
    headings = section_headings(skill_text(path))
    plain = [f"## {name}" for name in shelf.operation_headings]
    for heading in headings:
        for name in shelf.operation_headings:
            if re.match(rf"## {name}\s*\(", heading, re.I):
                errors.append(f"{role} workflow heading must be plain ## {name}, not {heading}: {path}")
    found: list[int] = []
    for expected in plain:
        count = headings.count(expected)
        if count != 1:
            errors.append(
                f"{role} workflow must have exactly one {expected} heading, found {count}: {path}")
        else:
            found.append(headings.index(expected))
    if found != sorted(found):
        errors.append(f"{role} workflow headings must run {' → '.join(plain)}: {path}")


def validate_workflows(shelf: WorkflowShelf, skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate the workflows of ``shelf`` under the skills root ``skills``.

    Returns ``{name: SKILL.md}`` of the workflows found.
    """
    role = shelf.role
    first, second = shelf.part_names
    workflows: dict[str, Path] = {}
    pipeline_dir = skills / "pipeline"
    for name, directory in sorted(shelf.workflows.items()):
        parts = Path(directory).parts
        if (
            len(parts) != len(shelf.part_names)
            or parts[0] in WORKFLOW_RESERVED_DIRS
            or not all(HANDS_NAME.fullmatch(part) for part in parts)
        ):
            errors.append(f"{role} workflow path must be <{first}>/<{second}>: {name}")
            continue
        head, tail = parts
        if name != f"{head}-{tail}":
            errors.append(f"{role} workflow name must be {head}-{tail}: {name}")
        path = skills / directory / "SKILL.md"
        if not path.is_file():
            errors.append(f"missing {role} workflow skill: {path}")
            continue
        workflows[name] = path
        validate_skill(path, name, errors, expected_category=shelf.category)
        description = frontmatter(path).get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"{role} workflow must carry a description: {path}")
        kernel_rel = "/".join(".." for _ in parts) + f"/{pipeline_dir.name}/SKILL.md"
        validate_read_contract(shelf, name, path, kernel_rel, errors)
        validate_operation_headings(shelf, path, errors)
    listed = {Path(directory).as_posix() for directory in shelf.workflows.values()}
    shelves = [
        shelf_dir
        for shelf_dir in sorted(skills.iterdir() if skills.is_dir() else [])
        if shelf_dir.is_dir() and not shelf_dir.name.startswith(".") and shelf_dir.name not in WORKFLOW_RESERVED_DIRS
    ]
    for path in sorted(path for shelf_dir in shelves for path in shelf_dir.rglob("SKILL.md")):
        rel = path.parent.relative_to(skills)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if rel.as_posix() not in listed:
            errors.append(f"unexpected {role} workflow skill: {path}")
    return workflows


def validate_writer_workflows(skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate Writer's workflows (``WRITER_WORKFLOW_DIRS``) under the skills root ``skills``."""
    return validate_workflows(writer_shelf(), skills, errors)


def validate_searcher_workflows(skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate Searcher's workflows (``SEARCHER_WORKFLOW_DIRS``) under the skills root ``skills``."""
    return validate_workflows(searcher_shelf(), skills, errors)


def validate_researcher_workflows(skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate Researcher's workflows (``RESEARCHER_WORKFLOW_DIRS``) under the skills root ``skills``."""
    return validate_workflows(researcher_shelf(), skills, errors)


def validate_marketer_workflows(skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate Marketer's workflows (``MARKETER_WORKFLOW_DIRS``) under the skills root ``skills``.

    Beyond the shared checks, a workflow's description frontloads its mode (``Plan:``), its text
    applies the kernel's procedure for that mode, it links both kernel references and holds its
    ``SKILL.md`` only.
    """
    workflows = validate_workflows(marketer_shelf(), skills, errors)
    references = [skills / "pipeline" / "references" / name for name in MARKETER_KERNEL_REFERENCES]
    for name, path in sorted(workflows.items()):
        mode = path.parent.parent.name.capitalize()
        description = frontmatter(path).get("description")
        if not isinstance(description, str) or not description.lower().startswith(f"{mode.lower()}:"):
            errors.append(f"marketer workflow description must frontload {mode}: {name}")
        if f"The kernel's `<{mode}>` procedure applies" not in " ".join(skill_body(path).split()):
            errors.append(f"marketer workflow must apply the kernel's <{mode}> procedure: {name}")
        linked = {target for _, target in markdown_links(path)}
        for reference in references:
            if reference.resolve() not in linked:
                errors.append(f"marketer workflow does not link reference: {name}: {reference.name}")
        for child in sorted(path.parent.iterdir()):
            if not child.name.startswith(".") and child.name != "SKILL.md":
                errors.append(f"unexpected marketer workflow child: {name}/{child.name}")
    return workflows


def validate_creator_workflows(skills: Path, errors: list[str]) -> dict[str, Path]:
    """Validate Creator's workflows (``CREATOR_WORKFLOW_DIRS``) under the skills root ``skills``.

    Beyond the shared checks, a workflow's description starts ``Advise <subject>:``, its text says
    the kernel's Propose or Revise procedure applies, and it holds its ``SKILL.md`` only.
    """
    workflows = validate_workflows(creator_shelf(), skills, errors)
    for name, path in sorted(workflows.items()):
        subject = path.parent.name
        description = frontmatter(path).get("description")
        if not isinstance(description, str) or not description.startswith(f"Advise {subject}:"):
            errors.append(f'creator workflow description must start with "Advise {subject}:": {name}')
        if CREATOR_KERNEL_PROCEDURES not in " ".join(skill_body(path).split()):
            errors.append(f"creator workflow must apply the kernel's <Propose> or <Revise> procedure: {name}")
        for child in sorted(path.parent.iterdir()):
            if not child.name.startswith(".") and child.name != "SKILL.md":
                errors.append(f"unexpected creator workflow child: {name}/{child.name}")
    return workflows


def validate_workflow_technics(
    shelf: WorkflowShelf,
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check the technics (``technic/<name>``) of ``shelf`` against the workflows that name them.

    A technic is named by a workflow with ``shelf.technic_mark``, and that workflow also names
    the technic's file from its own directory and tells the reader to recover it with ``read_file``
    when ``skill_view`` came back unchanged; the technic carries a description, its line in the
    profile's skill list. Where the shelf's technics are templated, every workflow names every
    technic by its mark, loads them by ``skill_view(name="<name>")`` and recovers each through the
    one ``technic/<name>/SKILL.md`` path, which it must name. A workflow names only skills that exist:
    the kernel, a technic, another workflow, or a plugin skill (``<plugin>:<skill>``).
    A name containing ``:`` is a plugin skill and is not checked for existence.
    Workflow text is read with HTML comments removed: an instruction in a comment is not one.
    Where the shelf has a ``technic_name``, a technic a workflow names by it must exist.
    ``skills`` is the profile's skills root.
    """
    role = shelf.role
    texts = {
        name: HTML_COMMENT.sub("", path.read_text(encoding="utf-8"))
        for name, path in workflows.items()
    }
    known = {shelf.kernel_name, *technics, *workflows}

    def names(name: str, text: str) -> bool:
        return shelf.technic_mark.format(name=name) in text

    for name in sorted(set(shelf.expected_technics) - technics.keys()):
        errors.append(f"missing {role} technic: {name}")

    for name, path in sorted(technics.items()):
        description = frontmatter(path).get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"{role} technic must carry a description: {path}")
        if not any(names(name, text) for text in texts.values()):
            errors.append(f"{role} technic is named by no workflow: {name}: {path}")
    for workflow, text in sorted(texts.items()):
        path = workflows[workflow]
        up = "/".join(".." for _ in path.parent.relative_to(skills).parts)

        def require_recovery(subject: str) -> None:
            recovery = f"${{HERMES_SKILL_DIR}}/{up}/technic/{subject}/SKILL.md"
            whole = re.escape(recovery) + r"(?![\w./-])"
            if not re.search(whole, text):
                errors.append(f"{role} workflow {workflow} must name the technic file {recovery}: {path}")
            elif not re.search(rf"read_file[^.]*{whole}", text):
                errors.append(
                    f"{role} workflow {workflow} must recover the technic file with read_file {recovery}: {path}"
                )

        for name in sorted(set(SKILL_VIEW_NAME.findall(text))):
            if name in technics:
                if not shelf.templated_technics:
                    require_recovery(name)
            elif name not in known and ":" not in name and not (shelf.templated_technics and name == "<name>"):
                errors.append(f"{role} workflow {workflow} names an unknown skill: {name}: {path}")
        if shelf.templated_technics:
            required = technics if shelf.required_technics is None else shelf.required_technics(workflow, technics)
            for name in sorted(required):
                if not names(name, text):
                    errors.append(f"{role} workflow {workflow} does not name the technic {name}: {path}")
            if any(names(name, text) for name in technics):
                require_recovery("<name>")
    if shelf.technic_name:
        for workflow, text in sorted(texts.items()):
            for name in sorted(set(shelf.technic_name.findall(text)) - technics.keys()):
                errors.append(f"{role} workflow {workflow} names a missing technic: {name}: {workflows[workflow]}")


def validate_writer_technics(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check Writer's technics against the workflows that name them; ``skills`` is Writer's skills root."""
    validate_workflow_technics(writer_shelf(), skills, technics, workflows, errors)


def validate_searcher_technics(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check Searcher's technics against the workflows that name them; ``skills`` is Searcher's skills root.

    A ``<platform>-retrieval`` a workflow names must be a technic that exists.
    """
    validate_workflow_technics(searcher_shelf(), skills, technics, workflows, errors)


def validate_researcher_technics(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check Researcher's technics against the workflows that name them; ``skills`` is Researcher's skills root.

    A ``<chain>-evidence`` a workflow names must be a technic that exists.
    """
    validate_workflow_technics(researcher_shelf(), skills, technics, workflows, errors)


def validate_marketer_technics(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check Marketer's technics against the workflows that name them; ``skills`` is Marketer's skills root.

    ``MARKETER_TECHNICS`` must all exist. Every workflow names every technic but the strategy check,
    which the Plan workflows and ``review-strategy`` also name; a ``<service>-channel``,
    ``x-ranking`` or ``strategy-check`` a workflow names must be a technic that exists.
    """
    validate_workflow_technics(marketer_shelf(), skills, technics, workflows, errors)


def validate_kernel(
    shelf: WorkflowShelf,
    skills: Path,
    workflows: dict[str, Path],
    technics: dict[str, Path],
    errors: list[str],
) -> None:
    """Check the kernel of ``shelf`` owns its sections and routes every workflow, and no shelf holds a symlink.

    ``shelf.kernel_sections`` open and close in its ``SKILL.md``; each workflow of the shelf is linked
    from it as ``(../<part>/<part>/SKILL.md)``, the path its selection table names. It also links
    each of ``shelf.kernel_references`` as ``(references/<name>)`` and, where the shelf says so,
    each of ``technics`` as ``(../technic/<name>/SKILL.md)``; where it names them instead, each by
    ``shelf.technic_mark``.
    """
    role = shelf.role
    pipeline_dir = skills / "pipeline"
    if pipeline_dir.is_symlink():
        errors.append(f"{role} pipeline must not be a symlink: {pipeline_dir}")
    links = [path for path in pipeline_dir.rglob("*") if path.is_symlink()]
    for path in sorted(links):
        errors.append(f"{role} pipeline must not contain symlinks: {path}")
    for shelf_name in sorted({*workflow_destinations(shelf.workflows), "technic"}):
        root = skills / shelf_name
        if root.is_symlink():
            errors.append(f"{role} {shelf_name} shelf must not be a symlink: {root}")
        elif root.is_dir():
            for path in sorted(path for path in root.rglob("*") if path.is_symlink()):
                errors.append(f"{role} {shelf_name} shelf must not contain symlinks: {path}")
    kernel = pipeline_dir / "SKILL.md"
    if not kernel.is_file():
        return
    text = kernel.read_text(encoding="utf-8")
    for tag in shelf.kernel_sections:
        if f"<{tag}>" not in text or f"</{tag}>" not in text:
            errors.append(f"{role} kernel must own the <{tag}> section")
    for name in sorted(workflows):
        if f"(../{Path(shelf.workflows[name]).as_posix()}/SKILL.md)" not in text:
            errors.append(f"{role} kernel does not route {name}")
    for name in shelf.kernel_references:
        if f"(references/{name})" not in text:
            errors.append(f"{role} kernel does not link reference: {name}")
    if shelf.kernel_links_technics:
        for name in sorted(technics):
            if f"(../technic/{name}/SKILL.md)" not in text:
                errors.append(f"{role} kernel does not link technic: {name}")
    if shelf.kernel_names_technics:
        for name in sorted(technics):
            if shelf.technic_mark.format(name=name) not in text:
                errors.append(f"{role} kernel does not name technic: {name}")


def validate_searcher_kernel(skills: Path, workflows: dict[str, Path], errors: list[str]) -> None:
    """Check the Searcher kernel owns its sections and routes every workflow, and holds no symlink."""
    validate_kernel(searcher_shelf(), skills, workflows, {}, errors)


def validate_researcher_kernel(
    skills: Path,
    workflows: dict[str, Path],
    technics: dict[str, Path],
    errors: list[str],
) -> None:
    """Check the Researcher kernel owns its sections, links Gather, every workflow and every technic."""
    validate_kernel(researcher_shelf(), skills, workflows, technics, errors)


def validate_marketer_kernel(
    skills: Path,
    workflows: dict[str, Path],
    technics: dict[str, Path],
    errors: list[str],
) -> None:
    """Check the Marketer kernel owns its sections, links its references and every workflow, names every technic."""
    validate_kernel(marketer_shelf(), skills, workflows, technics, errors)


def validate_creator_kernel(skills: Path, workflows: dict[str, Path], errors: list[str]) -> None:
    """Check the Creator kernel is version ``CREATOR_PIPELINE_MAJOR``, owns its sections and links every workflow.

    The shared check accepts the parenthesized path anywhere in the kernel's text. Here each workflow
    must also be a Markdown link inside ``<Workflows>``, labelled with the workflow's name. Comments,
    fences and code spans are removed from the whole kernel first, then the section is found in what
    is left: a section hidden in one holds no link. Tags missing from the raw text are the shared
    check's to report.
    """
    pipeline = skills / "pipeline" / "SKILL.md"
    major = _pipeline_major_version(frontmatter(pipeline) if pipeline.is_file() else {})
    if major != CREATOR_PIPELINE_MAJOR:
        errors.append(f"creator pipeline must be version {CREATOR_PIPELINE_MAJOR}: {major}")
    validate_kernel(creator_shelf(), skills, workflows, {}, errors)
    raw = pipeline.read_text(encoding="utf-8") if pipeline.is_file() else ""
    if "<Workflows>" not in raw or "</Workflows>" not in raw:
        return  # a missing section is reported by the shared check
    section = re.search(r"^<Workflows>[ \t]*$(.*?)^</Workflows>[ \t]*$", prose_text(raw), re.S | re.M)
    text = section.group(1) if section else ""
    for name in sorted(workflows):
        if f"[{name}](../{Path(CREATOR_WORKFLOW_DIRS[name]).as_posix()}/SKILL.md)" not in text:
            errors.append(f"creator kernel does not link workflow in <Workflows>: {name}")


def validate_documents(
    shelf: WorkflowShelf,
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check what every skill document of ``shelf`` must keep: no goal_mode loop, a frontmatter
    inside the discovery prefix, and only links that exist inside the skills root.

    A workflow also carries a version and the Build sections ``shelf.build_sections``, and its
    Plan section names no technic, by name or ``skill_view``: Plan uses supplied material only.
    A reference beside the kernel keeps the first and last of these and declares no skill name.
    """
    role = shelf.role
    root = skills.resolve()
    references = [skills / "pipeline" / "references" / name for name in shelf.kernel_references]
    documents = [skills / "pipeline" / "SKILL.md", *workflows.values(), *technics.values(), *references]
    for doc in sorted(path for path in documents if path.is_file()):
        raw = doc.read_text(encoding="utf-8")
        if "goal_mode" in raw:
            errors.append(f"{role} has no goal_mode loop: {doc}")
        if doc in references:
            if "name" in frontmatter(doc):
                errors.append(f"{role} reference must not declare a skill name: {doc}")
        elif raw.find("\n---", 4) not in range(4, 4000):
            errors.append(f"{role} frontmatter exceeds discovery prefix: {doc}")
        for link, target in markdown_links(doc):
            if not target.is_relative_to(root):
                errors.append(f"{role} link escapes the skills root: {link} in {doc}")
            elif not target.is_file():
                errors.append(f"broken {role} link: {link} in {doc}")
    for name, path in sorted(workflows.items()):
        version = frontmatter(path).get("version")
        if not isinstance(version, str) or not version.strip():
            errors.append(f"{role} workflow needs a version: {name}")
        body = skill_body(path)
        for section in shelf.build_sections:
            if not re.search(rf"^{re.escape(section)}\s*$", body, re.M):
                errors.append(f"{role} workflow missing {section}: {name}")
        plan = WORKFLOW_PLAN_SECTION.search(body)
        plan_text = plan.group(1) if plan else ""
        loaded = set(SKILL_VIEW_NAME.findall(plan_text))
        for technic in sorted(technics):
            if f"`{technic}`" in plan_text or technic in loaded:
                errors.append(f"{role} workflow Plan reads supplied material only: {name} names {technic}")


def validate_searcher_documents(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check what every Searcher skill document must keep; see ``validate_documents``."""
    validate_documents(searcher_shelf(), skills, technics, workflows, errors)


def validate_researcher_documents(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check what every Researcher skill document must keep; see ``validate_documents``.

    A workflow's Plan section, its ``###`` subsections included, also never loads or links Gather
    (``references/gather.md``, as a path, a ``skill_view`` call or a link): gathering belongs to Build.
    """
    validate_documents(researcher_shelf(), skills, technics, workflows, errors)
    for name, path in sorted(workflows.items()):
        plan = WORKFLOW_PLAN_SECTION.search(skill_body(path))
        if plan and RESEARCHER_GATHER_PATH.search(plan.group(1)):
            errors.append(f"researcher workflow Plan reads supplied material only: {name} loads Gather")


def validate_marketer_documents(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check what every Marketer skill document must keep; see ``validate_documents``."""
    validate_documents(marketer_shelf(), skills, technics, workflows, errors)


def validate_creator_documents(
    skills: Path,
    technics: dict[str, Path],
    workflows: dict[str, Path],
    errors: list[str],
) -> None:
    """Check what every Creator skill document must keep; see ``validate_documents``."""
    validate_documents(creator_shelf(), skills, technics, workflows, errors)


# ── Creator hands (v3) ──────────────────────────────────────────────────
#
# One leaf = one deliverable = one form. The front matter is the ONLY
# representation of the leaf's contract (no generated index, no preset
# layer), so it is what gets validated: the path names the leaf
# (`<subject>/<verb>` ⇒ `name: <verb>-<subject>`), the verb is one of the
# closed set, the cost class is declared, and the form is a dict of fields
# each carrying `required`. A `style` field's options must be backed by
# `references/styles/<option>.md`; every leaf carries a `note` escape
# hatch. Subjects are unique across all hands because Creator reads every
# hands' tree through one `skills.external_dirs` list.


def hermes_meta(data: dict[str, Any]) -> dict[str, Any]:
    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        return {}
    hermes = metadata.get("hermes")
    return hermes if isinstance(hermes, dict) else {}


def validate_hands_form(
    form: Any, leaf_dir: Path, path: Path, errors: list[str]
) -> None:
    if not isinstance(form, dict) or not form:
        errors.append(f"hands leaf must declare a non-empty metadata.hermes.form: {path}")
        return
    if "note" not in form:
        errors.append(f"hands form must carry a `note` field: {path}")
    for key, field in form.items():
        if not HANDS_NAME.match(str(key).replace("_", "-")):
            errors.append(f"hands form field name must be a slug: {key}: {path}")
        if not isinstance(field, dict):
            errors.append(f"hands form field {key} must be a mapping: {path}")
            continue
        if not isinstance(field.get("required"), bool):
            errors.append(f"hands form field {key} must set required: true|false: {path}")
        field_type = field.get("type", "text")
        if field_type not in HANDS_FIELD_TYPES:
            errors.append(
                f"hands form field {key} has unknown type {field_type!r}: {path}"
            )
        options = field.get("options")
        if options is not None:
            if not isinstance(options, list) or not options:
                errors.append(f"hands form field {key} options must be a non-empty list: {path}")
            else:
                reference_dir = {"style": "styles", "theme": "themes"}.get(key, str(key))
                reference_root = leaf_dir / "references" / reference_dir
                if key != "style" and "references" not in field and not reference_root.is_dir():
                    continue
                for option in options:
                    if not isinstance(option, str) or not HANDS_NAME.fullmatch(option):
                        errors.append(f"{key} reference option must be a slug: {option}: {path}")
                        continue
                    backing = reference_root / f"{option}.md"
                    if not backing.is_file():
                        errors.append(
                            f"{key} option {option} has no references/{reference_dir}/{option}.md: {path}"
                        )


def validate_hands_leaves(
    pipeline_dir: Path, profile: str, errors: list[str]
) -> dict[str, Path]:
    """Validate every `<subject>/<verb>/SKILL.md` under a hands pipeline root
    and return name -> path. Support dirs (references/assets/scripts) of
    the root itself are not leaf roots."""
    leaves: dict[str, Path] = {}
    for path in sorted(pipeline_dir.rglob("SKILL.md")):
        rel = path.relative_to(pipeline_dir)
        if rel.parts == ("SKILL.md",):
            continue
        if len(rel.parts) != 3:
            errors.append(
                f"hands leaf must sit at <subject>/<verb>/SKILL.md: {path}"
            )
            continue
        subject, verb, _ = rel.parts
        if verb not in HANDS_VERBS:
            errors.append(f"hands verb must be one of {'|'.join(HANDS_VERBS)}: {path}")
            continue
        if not HANDS_NAME.match(subject):
            errors.append(f"hands subject must be a slug: {path}")
            continue
        name = f"{verb}-{subject}"
        validate_skill(path, name, errors, expected_category="hands")
        data = frontmatter(path)
        meta = hermes_meta(data)
        if not str(data.get("description", "")).strip():
            errors.append(f"hands leaf must carry a description: {path}")
        if meta.get("hands") != profile:
            errors.append(f"metadata.hermes.hands must be {profile}: {path}")
        if meta.get("cost") not in HANDS_COSTS:
            errors.append(f"metadata.hermes.cost must be one of {'|'.join(HANDS_COSTS)}: {path}")
        if not str(meta.get("output", "")).strip():
            errors.append(f"metadata.hermes.output must describe the deliverable: {path}")
        validate_hands_form(meta.get("form"), path.parent, path, errors)
        leaves[name] = path
    return leaves


def validate_hands_subjects(
    leaves_by_profile: dict[str, dict[str, Path]], errors: list[str]
) -> None:
    owners: dict[str, str] = {}
    for profile, leaves in leaves_by_profile.items():
        for name in leaves:
            subject = name.split("-", 1)[1]
            owner = owners.setdefault(subject, profile)
            if owner != profile:
                errors.append(
                    f"hands subject {subject} is owned by both {owner} and {profile}"
                )


def creative_commissioning_half(skill: Path) -> str:
    """A creative workflow's commissioning: its text from the ``## Leaves`` heading onward, empty without one."""
    text = skill.read_text(encoding="utf-8")
    found = CREATIVE_COMMISSIONING_HEADING.search(text)
    return text[found.start():] if found else ""


def validate_hands_routing(
    hands_leaves: dict[str, dict[str, Path]], errors: list[str]
) -> None:
    """Every installed hands subject has exactly one Assistant commissioning
    workflow (the creative workflow ``commission-<subject>``, registered under
    ``creative/commission/`` in ``ASSISTANT_WORKFLOW_DIRS``) and every installed
    leaf is named in its commissioning half (from its ``## Leaves`` heading
    onward, never its Client guide or frontmatter; a workflow without that
    heading names no leaf), so no leaf is unreachable from the commissioning
    side; a commissioning workflow for a subject no hands serves is an orphan. A
    registered workflow whose SKILL.md is missing is the tree validator's to
    report. Paths are derived from the current ASSISTANT_SKILLS global at call
    time so tests can patch it."""
    workflows = assistant_creative_workflows()
    subjects: dict[str, str] = {}
    for profile, leaves in hands_leaves.items():
        for name, path in leaves.items():
            subjects.setdefault(path.parent.parent.name, profile)
    for subject in sorted(subjects.keys() - workflows.keys()):
        errors.append(
            f"hands subject has no commissioning workflow: {subjects[subject]}/{subject}"
        )
    for subject in sorted(workflows.keys() - subjects.keys()):
        errors.append(f"commissioning workflow has no hands subject: {workflows[subject]}")
    for profile, leaves in hands_leaves.items():
        for name, path in sorted(leaves.items()):
            workflow = workflows.get(path.parent.parent.name)
            skill = assistant_workflow_path(workflow) / "SKILL.md" if workflow else None
            if skill is not None and skill.is_file() and not re.search(
                rf"(?<![\w-]){re.escape(name)}(?![\w-])", creative_commissioning_half(skill)
            ):
                errors.append(
                    f"commissioning workflow does not name installed leaf: {profile}: {name}"
                )


def validate_hands(profile: str, errors: list[str]) -> tuple[dict[str, Path], int]:
    profile_root = HERMES_ROOT / "profiles" / profile
    skills = profile_root / "skills"
    pipeline_name = f"{profile}-pipeline"
    pipeline_dir = skills / "pipeline"
    pipeline = pipeline_dir / "SKILL.md"
    learned_dir = learned_root(profile)

    if not pipeline.is_file():
        errors.append(f"missing root pipeline: {pipeline}")
        return {}, 0
    validate_skill(pipeline, pipeline_name, errors, expected_category="hands")
    if (skills / "technic").exists():
        errors.append(f"hands profile must not carry a technic directory: {skills / 'technic'}")

    leaves = validate_hands_leaves(pipeline_dir, profile, errors)
    learned, learned_roots = validate_learned_skills(learned_dir, errors)

    allowed = {("pipeline", "SKILL.md")}
    allowed.update(
        ("pipeline", *path.relative_to(pipeline_dir).parts) for path in leaves.values()
    )
    allowed.update(learned_roots)
    validate_allowed_skill_roots(skills, allowed, errors)
    validate_git_boundary([pipeline_dir], learned_dir, errors)
    validate_profile_configs(profile, profile_root, errors)
    return leaves, len(learned)


# ── Creator workflows (advisor tree) ────────────────────────────────────
#
# Creator advises the Assistant: a kernel holding the Propose and Revise
# procedures and one workflow per served hands subject at `advise/<subject>`
# (subjects read from the hands leaves on disk, never hardcoded).

LOCAL_LINK = re.compile(
    r"\]\(\s*(<[^>]*>|[^\s)]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)


def _pipeline_major_version(data: dict[str, Any]) -> int | None:
    """Strict leading major version (`8`, `8.0.0`, ...); `None` when the
    `version` field is missing or not a clean numeric-dot string/number
    (e.g. `v8.0.0`) — never silently treated as pre-v8."""
    version = data.get("version")
    if isinstance(version, bool):
        return None
    if isinstance(version, int):
        return version
    if isinstance(version, float):
        return int(version)
    if isinstance(version, str):
        match = re.fullmatch(r"(\d+)(?:\.\d+)*", version.strip())
        if match:
            return int(match.group(1))
    return None


def collect_hands_subjects() -> dict[str, set[str]]:
    """Subjects (deduped across verbs) served by each hands profile, read
    from `<hands>/skills/pipeline/<subject>/<verb>/SKILL.md` below HERMES_ROOT."""
    subjects: dict[str, set[str]] = {}
    for profile in HANDS_PROFILES:
        pipeline_dir = (
            HERMES_ROOT / "profiles" / profile / "skills" / "pipeline"
        )
        found: set[str] = set()
        if pipeline_dir.is_dir():
            for path in pipeline_dir.rglob("SKILL.md"):
                rel = path.relative_to(pipeline_dir)
                if rel.parts == ("SKILL.md",):
                    continue
                if len(rel.parts) != 3:
                    continue
                subject, verb, _ = rel.parts
                if verb not in HANDS_VERBS:
                    continue
                found.add(subject)
        subjects[profile] = found
    return subjects


def markdown_links(doc: Path) -> list[tuple[str, Path]]:
    """Local (non-web, non-anchor-only) Markdown links in doc, as
    (raw link text, resolved target path)."""
    text = doc.read_text(encoding="utf-8")
    links: list[tuple[str, Path]] = []
    for raw in LOCAL_LINK.findall(text):
        link = raw.strip()
        if link.startswith("<") and link.endswith(">"):
            link = link[1:-1]
        if not link or link.startswith("#"):
            continue
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link):
            continue  # scheme (http:, https:, mailto:, ...)
        target = link.split("#", 1)[0]
        if not target:
            continue
        links.append((link, (doc.parent / target).resolve()))
    return links


def validate_creator_hands_parity(workflows: dict[str, Path], errors: list[str]) -> None:
    """Every hands subject has its Creator workflow, and every registered workflow a hands subject.

    ``workflows`` is what ``validate_creator_workflows`` found. A workflow's H1 is
    ``# <hands>: <subject>``, naming the hands profile that serves its subject (the first one
    listed in ``HANDS_PROFILES`` where two do; the hands validator reports that).
    """
    served: dict[str, str] = {}
    for hands, subjects in collect_hands_subjects().items():
        for subject in sorted(subjects):
            served.setdefault(subject, hands)
    registered = {
        Path(directory).name: name for name, directory in creator_shelf().workflows.items()
    }
    for subject in sorted(served.keys() - registered.keys()):
        errors.append(f"hands subject has no creator workflow: {served[subject]}/{subject}")
    for subject in sorted(registered.keys() - served.keys()):
        errors.append(f"creator workflow has no hands subject: {registered[subject]}")
    for name, path in sorted(workflows.items()):
        subject = path.parent.name
        if subject not in served:
            continue
        heading = re.search(r"^# .+$", FENCED_BLOCK.sub("", skill_body(path)), re.M)
        if heading is None or heading.group(0) != f"# {served[subject]}: {subject}":
            errors.append(f'creator workflow must open with "# {served[subject]}: {subject}": {name}')


# ── Creative Client references ───────────────────────────────────────────
#
# A creative workflow may open with a plain-language Client guide: it carries all
# four guide headings or none, so a workflow without a guide does not mean its
# capability is unavailable. The commissioning technic's references/ui-design.md
# is a guide too and carries all four; its other references are not guides.
# Paths are derived from the current ASSISTANT_SKILLS global at call time so
# tests can patch it.

# Headings every plain-language creative guide must carry verbatim.
CREATIVE_GUIDE_HEADINGS = (
    "## Use",
    "## Client decisions",
    "## References",
    "## Acceptance",
)
# The one guide among the creative-commissioning technic's references, under that technic.
CREATIVE_TECHNIC_GUIDE = "references/ui-design.md"
# Retired creative shelves/leaves: an active reference must never point
# at them again.
CREATIVE_RETIRED_REFERENCE_SEGMENTS = (
    "house-formats",
    "expressions",
    "production-facts.md",
    "legacy",
)
# A backtick-quoted local path reference: requires a directory component
# (so bare produced-artifact names like `proposal.md` are not treated as
# references) and an .md/.md-index target; SKILL.md and non-.md paths
# (scripts, form fields) are excluded explicitly.
CREATIVE_BACKTICK_REF = re.compile(r"`([^`\s]+)`")


def validate_creative_guide(path: Path, errors: list[str], optional: bool) -> None:
    """A plain-language guide carries the four client-facing headings verbatim.

    With ``optional`` the document may carry none of them (a creative workflow
    without a Client guide); one that carries some reports each it lacks.
    """
    text = path.read_text(encoding="utf-8")
    missing = [
        heading
        for heading in CREATIVE_GUIDE_HEADINGS
        if not re.search(rf"^{re.escape(heading)}\s*$", text, re.MULTILINE)
    ]
    if optional and len(missing) == len(CREATIVE_GUIDE_HEADINGS):
        return
    for heading in missing:
        errors.append(f"creative guide missing heading {heading!r}: {rel_skills(path)}")


def creative_doc_references(doc: Path) -> list[tuple[str, Path]]:
    """Local Markdown-link and backtick-path references in a creative doc,
    as (raw link text, resolved target path). Backtick paths need a `/`
    and an .md (or .../index.md) suffix to count as a reference, so plain
    prose mentions of produced artifact names, SKILL.md, scripts and form
    fields are not treated as broken links."""
    refs = list(markdown_links(doc))
    text = doc.read_text(encoding="utf-8")
    text = re.sub(r"(?ms)^\s*(`{3,}|~{3,})[^\n]*\n.*?^\s*\1\s*$", "", text)
    for raw in CREATIVE_BACKTICK_REF.findall(text):
        link = raw.strip().split("#", 1)[0]
        if any(char in link for char in "<>${}*"):
            continue  # illustrative template, not a concrete document path
        if "/" not in link or not link.endswith(".md"):
            continue
        if Path(link).name == "SKILL.md":
            continue
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link):
            continue  # scheme (http:, https:, mailto:, ...)
        refs.append((link, (doc.parent / link).resolve()))
    return refs


def validate_creative_references(skills_dir: Path, errors: list[str]) -> None:
    """Local document references across the creative workflows and the
    creative-commissioning technic, confined to the directories the kernel,
    entries and workflows own and that technic, and never pointing at a
    retired shelf."""
    roots = assistant_link_roots(skills_dir)
    trees = [
        *(assistant_workflow_path(name, skills_dir) for name in sorted(assistant_creative_workflows().values())),
        skills_dir / ASSISTANT_CREATIVE_COMMISSIONING_DIR,
    ]
    for tree in trees:
        if not tree.is_dir():
            continue
        for doc in sorted(tree.rglob("*.md")):
            rel_doc = doc.relative_to(skills_dir).as_posix()
            for link, target in creative_doc_references(doc):
                if any(seg in Path(link.split("#", 1)[0]).parts
                       for seg in CREATIVE_RETIRED_REFERENCE_SEGMENTS):
                    errors.append(
                        f"creative reference points at a retired shelf "
                        f"{link!r}: {rel_doc}"
                    )
                    continue
                if not any(target.is_relative_to(root) for root in roots):
                    errors.append(
                        f"creative reference escapes the pipeline: "
                        f"{link} in {rel_doc}"
                    )
                    continue
                if not target.is_file():
                    errors.append(
                        f"creative reference is broken: {link} in {rel_doc}"
                    )


def validate_creative_technic_shape(commissioning: Path, errors: list[str]) -> None:
    """The creative-commissioning technic is real files only: ``SKILL.md`` and flat Markdown
    ``references/``, each named in ``SKILL.md`` as ``references/<name>`` (the checks an entry's
    own references get in ``validate_assistant_skill``)."""
    if not commissioning.is_dir() and not commissioning.is_symlink():
        return  # a missing technic is reported by the alignment
    links = sorted(path for path in (commissioning, *commissioning.rglob("*")) if path.is_symlink())
    for path in links:
        errors.append(f"creative commissioning technic must not contain symlinks: {rel_skills(path)}")
    if links:
        return
    skill = commissioning / "SKILL.md"
    text = skill.read_text(encoding="utf-8") if skill.is_file() else ""
    for child in sorted(commissioning.iterdir()):
        if child.name.startswith("."):
            continue
        if child.name not in {"SKILL.md", "references"}:
            errors.append(f"unexpected creative commissioning technic child: {rel_skills(child)}")
    references = commissioning / "references"
    if not references.is_dir():
        return
    for leaf in sorted(references.iterdir()):
        if leaf.name.startswith("."):
            continue
        route = f"references/{leaf.name}"
        if skill.is_file() and route not in text:  # a missing SKILL.md is reported once, by the alignment
            errors.append(f"creative commissioning technic SKILL.md does not route {route}")
        if leaf.is_dir():
            errors.append(f"no nesting below creative commissioning technic references: {rel_skills(leaf)}")
        elif leaf.suffix != ".md":
            errors.append(f"non-markdown reference: {rel_skills(leaf)}")
        elif leaf.name == "index.md":
            errors.append(f"creative commissioning technic index must be promoted to SKILL.md: {rel_skills(leaf)}")


def validate_creative_alignment(errors: list[str]) -> None:
    """The technic exists and keeps its shape, the guides carry their headings and the references resolve."""
    commissioning = ASSISTANT_SKILLS / ASSISTANT_CREATIVE_COMMISSIONING_DIR
    if not (commissioning / "SKILL.md").is_file():
        errors.append(f"creative commissioning technic missing: {rel_skills(commissioning / 'SKILL.md')}")
    validate_creative_technic_shape(commissioning, errors)
    for name in sorted(assistant_creative_workflows().values()):
        skill = assistant_workflow_path(name) / "SKILL.md"
        if skill.is_file():  # a missing workflow skill is reported by the tree validator
            validate_creative_guide(skill, errors, optional=True)
    guide = commissioning / CREATIVE_TECHNIC_GUIDE
    if guide.is_file():
        validate_creative_guide(guide, errors, optional=False)
    validate_creative_references(ASSISTANT_SKILLS, errors)


# ── Engineering plan-QA alignment ───────────────────────────────────────
#
# Every archetype row of the engineering-commissioning technic's
# references/inspection.md is claimed by exactly one engineering workflow
# (under engineering/) or kind technic, through the literal `QA `archetype``
# mapping line in its SKILL.md body (not its frontmatter, not an HTML
# comment). A kind technic declares exactly one archetype and a workflow at
# most one. The workflows that build (ASSISTANT_ENGINEERING_BUILDING_WORKFLOWS)
# declare exactly one; those that only answer
# (ASSISTANT_ENGINEERING_ANSWER_WORKFLOWS) declare none and are accepted for
# the requested answer. Technical decomposition belongs to
# OpenCode's plan runs, not this Assistant-side correspondence check.

def validate_engineering_alignment(errors: list[str]) -> None:
    commissioning = ASSISTANT_SKILLS / ASSISTANT_ENGINEERING_COMMISSIONING_DIR
    inspection = commissioning / "references" / "inspection.md"
    if not (commissioning / "SKILL.md").is_file():
        errors.append(f"engineering commissioning technic missing: {rel_skills(commissioning / 'SKILL.md')}")
    if not inspection.is_file():
        errors.append(f"engineering inspection reference missing: {rel_skills(inspection)}")
    claimers: list[tuple[str, str, Path]] = [
        ("workflow", name, assistant_workflow_path(name) / "SKILL.md")
        for name in sorted(ASSISTANT_WORKFLOW_DIRS)
        if assistant_workflow_rel(name).parts[0] == "engineering"
    ]
    for name in ASSISTANT_ENGINEERING_KIND_TECHNICS:
        skill = ASSISTANT_SKILLS / "technic" / name / "SKILL.md"
        if not skill.is_file():
            errors.append(f"engineering kind technic missing: {rel_skills(skill)}")
            continue
        claimers.append(("kind technic", name, skill))
    if not inspection.is_file():
        return

    keys: list[str] = []
    for line in inspection.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| ---"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells or cells[0] in ("Archetype", ""):
            continue
        keys.append(cells[0])
    rows = set(keys)
    for key in sorted({key for key in keys if keys.count(key) > 1}):
        errors.append(f"engineering QA inspection row repeated: {key}")
    claims: dict[str, list[str]] = {}
    for kind, name, skill in claimers:
        if not skill.is_file():
            continue  # a missing workflow skill is reported by the tree validator
        declared = list(dict.fromkeys(ENGINEERING_QA_KEY.findall(skill_body(skill))))
        if kind == "workflow" and name in ASSISTANT_ENGINEERING_ANSWER_WORKFLOWS:
            if declared:
                errors.append(f"engineering answer workflow names a QA inspection row: {name}")
        else:
            if not declared and (kind == "kind technic" or name in ASSISTANT_ENGINEERING_BUILDING_WORKFLOWS):
                label = "kind technic" if kind == "kind technic" else "building workflow"
                errors.append(f"engineering {label} missing QA mapping line: {name}")
            if len(declared) > 1:
                errors.append(
                    f"engineering {kind} {name} names more than one QA inspection row: {', '.join(declared)}"
                )
        for key in declared:
            if key not in rows:
                errors.append(f"engineering {kind} {name} names missing QA inspection row: {key}")
            claims.setdefault(key, []).append(name)
    for key in sorted(rows):
        owners = claims.get(key, [])
        if not owners:
            errors.append(f"engineering QA inspection row claimed by no workflow or kind technic: {key}")
        elif len(owners) > 1:
            errors.append(f"engineering QA inspection row claimed more than once: {key} ({', '.join(owners)})")


# ── Writing plan-QA alignment ───────────────────────────────────────────
#
# Every claimed QA contract is declared via a "QA `<contract>`" mapping line
# and must resolve to one of the acceptance branches the writer-commissioning
# technic holds (its references/acceptance/, index excluded), and every such
# branch must be claimed by at least one claimer — a new text type can never
# ship with an ungated contract mapping. The claimers: each workflow under
# writing/ and the writer-commissioning technic itself; a workflow or the
# technic declares its contract in its SKILL.md body (not its frontmatter, not
# an HTML comment). The contract's index must exist: writer-commissioning
# loads it before any branch.

def skill_text(skill: Path) -> str:
    """A SKILL.md's text after its frontmatter, comments kept."""
    return skill.read_text(encoding="utf-8").split("\n---\n", 1)[-1]


def skill_body(skill: Path) -> str:
    """A SKILL.md's text after its frontmatter, HTML comments removed."""
    return HTML_COMMENT.sub("", skill_text(skill))


def validate_writing_alignment(errors: list[str]) -> None:
    workflows = sorted(
        name for name in ASSISTANT_WORKFLOW_DIRS if assistant_workflow_rel(name).parts[0] == "writing"
    )
    acceptance_dir = (
        ASSISTANT_SKILLS / ASSISTANT_WRITER_COMMISSIONING_DIR / "references" / "acceptance"
    )
    index = acceptance_dir / "index.md"
    if not index.is_file():
        errors.append(f"writing acceptance contract missing: {rel_skills(index)}")
        return

    contracts = {
        path.stem for path in acceptance_dir.glob("*.md") if path.stem != "index"
    }
    claimed: set[str] = set()
    for name in workflows:
        skill = assistant_workflow_path(name) / "SKILL.md"
        if not skill.is_file():
            continue  # a missing workflow skill is reported by the tree validator
        match = re.search(r"QA `([a-z-]+)`", skill_body(skill))
        if not match:
            errors.append(f"writing workflow missing QA mapping line: {name}")
            continue
        contract = match.group(1)
        if contract not in contracts:
            errors.append(f"writing workflow {name} names missing QA contract: {contract}")
        claimed.add(contract)
    commissioning = ASSISTANT_SKILLS / ASSISTANT_WRITER_COMMISSIONING_DIR / "SKILL.md"
    if not commissioning.is_file():
        errors.append(f"writing commissioning technic missing: {rel_skills(commissioning)}")
    else:
        for contract in dict.fromkeys(re.findall(r"QA `([a-z-]+)`", skill_body(commissioning))):
            if contract not in contracts:
                errors.append(f"writing commissioning technic names missing QA contract: {contract}")
            claimed.add(contract)
    for name in sorted(contracts - claimed):
        errors.append(f"writing QA contract claimed by no writing workflow or commissioning technic: {name}")


# ── Research plan-QA alignment ──────────────────────────────────────────
#
# Every workflow under research/, retrieval and depth alike, must declare
# the one QA contract that gates its unit (the literal `QA `contract``
# mapping line, in its SKILL.md body and not in an HTML comment), and every
# research QA contract must be claimed by at least one workflow — a new unit
# can never ship with an ungated contract mapping. Several workflows may
# claim one contract (the variants of a unit). The contracts live in the
# research-commissioning technic's references/acceptance/, one per unit, and
# the technic's own SKILL.md must exist: the workflows load it before any contract.

def validate_research_alignment(errors: list[str]) -> None:
    workflows = sorted(
        name for name in ASSISTANT_WORKFLOW_DIRS if assistant_workflow_rel(name).parts[0] == "research"
    )
    contract_dir = assistant_acceptance_dir(ASSISTANT_RESEARCH_COMMISSIONING_DIR)
    if not contract_dir.is_dir():
        errors.append(f"research QA contracts missing: {rel_skills(contract_dir)}")
        return

    contracts = {path.stem for path in contract_dir.glob("*.md")}
    claimed: set[str] = set()
    for name in workflows:
        skill = assistant_workflow_path(name) / "SKILL.md"
        if not skill.is_file():
            continue  # a missing workflow skill is reported by the tree validator
        declared = list(dict.fromkeys(re.findall(r"QA `([a-z-]+)`", skill_body(skill))))
        if not declared:
            errors.append(f"research workflow missing QA mapping line: {name}")
            continue
        if len(declared) > 1:
            errors.append(f"research workflow {name} names more than one QA contract: {', '.join(declared)}")
        for contract in declared:
            if contract not in contracts:
                errors.append(f"research workflow {name} names missing QA contract: {contract}")
            claimed.add(contract)
    commissioning = ASSISTANT_SKILLS / ASSISTANT_RESEARCH_COMMISSIONING_DIR / "SKILL.md"
    if not commissioning.is_file():
        errors.append(f"research commissioning technic missing: {rel_skills(commissioning)}")
    for name in sorted(contracts - claimed):
        errors.append(f"research QA contract claimed by no research workflow: {name}")


# ── Marketing mirror ────────────────────────────────────────────────────
#
# The Assistant's marketing workflows mirror Marketer's one to one: the same name at
# `marketing/<verb>/<object>` for Marketer's `<verb>/<object>`, and each one's opening
# paragraph says "Marketer serves it through its `<name>` workflow".

def opening_paragraph(skill: Path) -> str:
    """A SKILL.md's first paragraph after its H1, whitespace-normalized; empty without an H1.

    Frontmatter, HTML comments and fenced blocks (a ``#`` line inside one is no heading) are left out.
    """
    body = FENCED_BLOCK.sub("", skill_body(skill))
    heading = re.search(r"^# .+$", body, re.M)
    if heading is None:
        return ""
    return " ".join(re.split(r"\n\s*\n", body[heading.end():].strip(), maxsplit=1)[0].split())


def validate_marketing_mirror(
    assistant: dict[str, str], marketer: dict[str, str], errors: list[str]
) -> None:
    """Every Marketer workflow has its Assistant workflow, and every Assistant marketing workflow a Marketer one.

    ``assistant`` and ``marketer`` are workflow registries (name -> directory), passed in so a test can
    feed drifted ones. Missing (no Assistant workflow of that name), wrong-path (one at another path
    than ``marketing/<marketer's path>``) and orphan (one under ``marketing/`` that Marketer has no
    workflow of that name for) are reported separately. Each Assistant marketing workflow with a
    counterpart must also say in its opening paragraph (the first after the H1) "Marketer serves it
    through its `<name>` workflow"; a registered workflow whose SKILL.md is missing is the tree
    validator's to report.
    """
    marketing = {
        name: Path(directory)
        for name, directory in assistant.items()
        if Path(directory).parts[:1] == (ASSISTANT_MARKETING_DOMAIN,)
    }
    for name in sorted(marketer):
        expected = Path(ASSISTANT_MARKETING_DOMAIN, marketer[name])
        if name not in assistant:
            errors.append(
                f"marketing workflow has no assistant mirror: {name} (expected {expected.as_posix()})"
            )
        elif Path(assistant[name]) != expected:
            errors.append(
                f"assistant marketing workflow is not at its mirror path: {name} "
                f"({Path(assistant[name]).as_posix()}, expected {expected.as_posix()})"
            )
    for name in sorted(marketing.keys() - marketer.keys()):
        errors.append(
            f"assistant marketing workflow has no marketer counterpart: {name} ({marketing[name].as_posix()})"
        )
    for name in sorted(marketing.keys() & marketer.keys()):
        skill = ASSISTANT_SKILLS / marketing[name] / "SKILL.md"
        attribution = f"Marketer serves it through its `{name}` workflow"
        if skill.is_file() and attribution not in opening_paragraph(skill):
            errors.append(
                f'assistant marketing workflow must open by attributing it to Marketer ("{attribution}"): {name}'
            )


def validate_assistant_dm_topics(config: Path, errors: list[str]) -> None:
    """Pinned Telegram DM topics are skill-less surfaces (Inbox).

    The topic-bound desk skills were retired on 2026-09-14; every pinned topic
    is governed by its ``channel_prompts`` contract only, and the chat-wide
    ``assistant-pipeline`` binding stays the single skill surface. A ``skill``
    key on a topic would silently resurrect a per-topic skill layer, so it is
    rejected outright. ``Inbox`` must keep its literal name: the secrets helper
    derives ``TELEGRAM_CRON_THREAD_ID`` from it by name.
    """
    if not config.is_file():
        return
    data = load_yaml(config)
    dm_topics = (
        data.get("platforms", {})
        .get("telegram", {})
        .get("extra", {})
        .get("dm_topics", [])
    )
    names: list[str] = []
    for chat in dm_topics if isinstance(dm_topics, list) else []:
        for topic in chat.get("topics", []) if isinstance(chat, dict) else []:
            if not isinstance(topic, dict):
                continue
            name = topic.get("name")
            if isinstance(name, str):
                names.append(name)
            if topic.get("skill"):
                errors.append(
                    f"Telegram topic {name!r} binds a skill ({topic['skill']}); "
                    "pinned topics are skill-less (desks retired 2026-09-14)"
                )
    if dm_topics and "Inbox" not in names:
        errors.append(
            "Telegram dm_topics must keep a topic named 'Inbox' "
            "(profile-secrets.sh derives TELEGRAM_CRON_THREAD_ID from it)"
        )


def validate_assistant_technic_links(technic_dir: Path, errors: list[str]) -> None:
    """Every inline link to a Markdown file in the Assistant's tracked technics
    names a file that exists; a link into the pipeline goes stale when an entry
    moves. Anchors, directories and reference-style links are not checked."""
    for doc in sorted(technic_dir.rglob("*.md")):
        for link, target in markdown_links(doc):
            if target.suffix != ".md" or any(char in link for char in "<>${}*"):
                continue  # an example in the prose, not a document of this tree
            if not target.is_file():
                errors.append(
                    f"assistant technic link is broken: {link} in {doc.relative_to(technic_dir)}"
                )


def validate_assistant(errors: list[str]) -> tuple[int, int, int]:
    profile_root = HERMES_ROOT / "profiles" / "assistant"
    skills = ASSISTANT_SKILLS
    technic_dir = skills / "technic"
    learned_dir = learned_root("assistant")

    refs = validate_assistant_pipeline(errors)
    if not technic_dir.is_dir():
        errors.append(f"missing assistant technic directory: {technic_dir}")
    if (skills / "desks").exists():
        errors.append(
            f"stale assistant desks directory: {skills / 'desks'} "
            "(desk skills retired 2026-09-14; remove the overlay link)"
        )

    technics: dict[str, Path] = {}
    if technic_dir.is_dir():
        for path in sorted(technic_dir.glob("*/SKILL.md")):
            name = path.parent.name
            validate_skill(path, name, errors, expected_category="technic")
            technics[name] = path
        validate_assistant_technic_links(technic_dir, errors)
    learned, learned_roots = validate_learned_skills(learned_dir, errors)

    allowed = assistant_allowed_skill_roots()
    allowed.update(("technic", name, "SKILL.md") for name in technics)
    allowed.update(learned_roots)
    validate_allowed_skill_roots(skills, allowed, errors)

    config = private_config(profile_root)
    private_technics = validate_assistant_private_technics(
        assistant_private_technic_dir(), config, errors, own=(skills, learned_dir)
    )
    validate_assistant_dm_topics(config, errors)

    validate_git_boundary([*assistant_owned_dirs(), technic_dir], learned_dir, errors)
    if config.is_file():
        validate_plugin_enabled("assistant", config, errors)
        validate_assistant_messaging_config(config, errors)
    example_config = profile_root / "config.example.yaml"
    validate_plugin_enabled("assistant", example_config, errors)
    validate_assistant_messaging_config(example_config, errors)
    validate_assistant_dm_topics(example_config, errors)
    return (
        refs,
        len(technics) + private_technics,
        len(learned),
    )


def assistant_private_technic_dir() -> Path:
    """The Assistant's private technic shelf, mirrored at the public path."""
    return PRIVATE_OVERLAY / "hermes" / "profiles" / "assistant" / "skills" / "technic"


_SKIPPED_SKILL_PARTS = {"__pycache__", "node_modules"}


def _skill_dir_names(root: Path) -> dict[str, Path]:
    """Name -> SKILL.md for every visible skill below ``root``, keyed by both
    directory name and frontmatter ``name`` (``skill_view`` matches either)."""
    names: dict[str, Path] = {}
    if not root.is_dir():
        return names
    for path in sorted(root.rglob("SKILL.md")):
        rel = path.relative_to(root).parts
        if any(part.startswith(".") or part in _SKIPPED_SKILL_PARTS for part in rel):
            continue
        names.setdefault(path.parent.name, path)
        try:
            declared = frontmatter(path).get("name")
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue
        if isinstance(declared, str) and declared.strip():
            names.setdefault(declared.strip(), path)
    return names


def _configured_external_dirs(config: Path) -> list[Path]:
    if not config.is_file():
        return []
    skills_cfg = load_yaml(config).get("skills")
    entries = skills_cfg.get("external_dirs") if isinstance(skills_cfg, dict) else None
    dirs: list[Path] = []
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, str) and entry.strip():
            dirs.append(Path(entry.strip()).expanduser().resolve())
    return dirs


def validate_assistant_private_technics(
    technic_dir: Path, config: Path, errors: list[str], own: tuple[Path, ...] | None = None
) -> int:
    """Validate the private technic shelf the Assistant reads via external_dirs.

    It mirrors the public ``technic/``: flat ``<name>/SKILL.md`` leaves with
    ``metadata.hermes.category: technic``, real files only, and names unique
    across every skill source the Assistant indexes (a duplicate makes
    ``skill_view`` refuse an ambiguous name). ``own`` names the Assistant's own
    skill sources (the tracked tree and its learned root); by default the
    ``skills/`` beside ``config``. Returns the leaf count.
    """
    external = _configured_external_dirs(config)
    # Listing an ancestor would index the kernel, the entries and the workflows a second time.
    kernel = assistant_kernel()
    kernel_resolved = kernel.resolve() if kernel.exists() else None
    entry_resolved = {
        name: path.resolve()
        for name in ASSISTANT_ENTRIES
        if (path := assistant_entry_path(name)).exists()
    }
    workflow_resolved = {
        name: path.resolve()
        for name in ASSISTANT_WORKFLOW_DIRS
        if (path := assistant_workflow_path(name)).exists()
    }
    for directory in external:
        if kernel_resolved is not None and kernel_resolved.is_relative_to(directory):
            errors.append(
                f"external_dirs entry also contains assistant-pipeline: {directory}"
            )
        for name, resolved_entry in entry_resolved.items():
            if resolved_entry.is_relative_to(directory):
                errors.append(
                    f"external_dirs entry also contains assistant entry {name}: {directory}"
                )
        for name, resolved_workflow in workflow_resolved.items():
            if resolved_workflow.is_relative_to(directory):
                errors.append(
                    f"external_dirs entry also contains assistant workflow {name}: {directory}"
                )
    resolved = technic_dir.resolve() if technic_dir.exists() else None
    listed = resolved is not None and resolved in external
    if not technic_dir.exists():
        target = technic_dir.expanduser().resolve()
        if target in external:
            errors.append(f"external_dirs lists a missing private technic directory: {technic_dir}")
        return 0
    if technic_dir.is_symlink() or not technic_dir.is_dir():
        errors.append(f"private technic directory must be a real directory: {technic_dir}")
        return 0

    links = sorted(path for path in technic_dir.rglob("*") if path.is_symlink())
    for path in links:
        errors.append(f"private technic must not contain symlinks: {path}")
    if links:
        return 0

    leaves: dict[str, Path] = {}
    for path in sorted(technic_dir.glob("*/SKILL.md")):
        name = path.parent.name
        if name.startswith("."):
            continue
        validate_skill(path, name, errors, expected_category="technic")
        leaves[name] = path
    for path in sorted(technic_dir.rglob("SKILL.md")):
        rel = path.relative_to(technic_dir).parts
        if any(part.startswith(".") for part in rel):
            continue
        if len(rel) != 2:
            errors.append(f"unexpected private technic root: {path}")
    if leaves and not listed:
        errors.append(
            f"private technic directory is not in skills.external_dirs: {technic_dir} ({config})"
        )

    # Every other source the Assistant indexes: its own skills dir and the
    # remaining external dirs.
    others: dict[str, Path] = {}
    if own is None:
        own = (config.parent / "skills",)
    sources = [*own, *(d for d in external if d != resolved)]
    for source in sources:
        for name, path in _skill_dir_names(source).items():
            others.setdefault(name, path)
    others.setdefault("assistant-pipeline", kernel)
    for name in ASSISTANT_ENTRIES:
        others.setdefault(name, assistant_entry_path(name))
    for name in ASSISTANT_WORKFLOW_DIRS:
        others.setdefault(name, assistant_workflow_path(name))
    for name, path in sorted(leaves.items()):
        if name in others:
            errors.append(
                f"private technic name {name} is not unique: {path} and {others[name]}"
            )
    return len(leaves)


def validate_shared(errors: list[str]) -> tuple[int, int]:
    skills = HERMES_ROOT / "skills"
    default_pipeline = skills / "pipeline"
    learned_dir = learned_root("default")

    managed: dict[str, Path] = {}
    default_skill = default_pipeline / "SKILL.md"
    if default_skill.is_file():
        validate_skill(
            default_skill,
            "default-pipeline",
            errors,
            expected_category="orchestration",
        )
        managed["default-pipeline"] = default_skill
    else:
        errors.append(f"missing default pipeline skill: {default_skill}")

    learned, learned_roots = validate_learned_skills(learned_dir, errors)

    allowed = {("pipeline", "SKILL.md")}
    allowed.update(learned_roots)
    validate_allowed_skill_roots(skills, allowed, errors)
    validate_git_boundary([default_pipeline], learned_dir, errors)
    validate_profile_configs("default", HERMES_ROOT, errors)
    return len(managed), len(learned)


# What a worker profile's PASS count covers, when it is more than its technics.
WORKER_COUNT_KINDS = {
    "searcher": "workflows and technics",
    "researcher": "workflows and technics",
    "marketer": "workflows and technics",
    "creator": "workflows and technics",
    "writer": "workflows and technics",
}


def worker_summary(profile: str, count: int, learned: int) -> str:
    """A worker profile's PASS summary: ``<profile>=<count> <kind>/<learned> learned``."""
    return f"{profile}={count} {WORKER_COUNT_KINDS.get(profile, 'technics')}/{learned} learned"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", nargs="?", choices=ALL_PROFILES)
    parser.add_argument(
        "--all", action="store_true", help="validate shared and all profiles"
    )
    parser.add_argument(
        "--strict-git",
        action="store_true",
        help="fail instead of warn when managed skill files are untracked",
    )
    parser.add_argument(
        "--dispatch",
        type=Path,
        help="optional dispatch reference that must name every profile technic",
    )
    args = parser.parse_args()

    if args.all == bool(args.profile):
        parser.error("choose exactly one profile or --all")
    if args.all and args.dispatch:
        parser.error("--dispatch requires one worker profile")
    if args.strict_git and not args.all:
        parser.error("--strict-git requires --all")
    if args.profile == "assistant" and args.dispatch:
        parser.error("--dispatch is only valid for worker profiles")

    errors: list[str] = []
    warnings: list[str] = []
    summaries: list[str] = []

    if args.all:
        validate_plugin_source(errors)
        summaries.append(f"plugin skills={validate_plugin_skills(errors)}")
        managed, learned = validate_shared(errors)
        summaries.append(f"shared={managed} managed/{learned} learned")
        refs, technics, learned = validate_assistant(errors)
        summaries.append(
            f"assistant-pipeline={refs} refs; "
            f"assistant={technics} technics/{learned} learned"
        )
        for profile in WORKER_PROFILES:
            technics, learned = validate_worker(profile, errors)
            summaries.append(worker_summary(profile, technics, learned))
        hands_leaves: dict[str, dict[str, Path]] = {}
        for profile in HANDS_PROFILES:
            leaves, learned = validate_hands(profile, errors)
            hands_leaves[profile] = leaves
            summaries.append(f"{profile}={len(leaves)} leaves/{learned} learned")
        validate_hands_subjects(hands_leaves, errors)
        validate_hands_routing(hands_leaves, errors)
        validate_creative_alignment(errors)
        validate_engineering_alignment(errors)
        validate_writing_alignment(errors)
        validate_research_alignment(errors)
        validate_marketing_mirror(ASSISTANT_WORKFLOW_DIRS, MARKETER_WORKFLOW_DIRS, errors)
        for path in tracked_learned_files():
            errors.append(f"learned skill file must not be tracked: {path}")
        for path in untracked_managed_files():
            message = f"managed skill file is untracked: {path}"
            (errors if args.strict_git else warnings).append(message)
    elif args.profile == "assistant":
        refs, technics, learned = validate_assistant(errors)
        summaries.append(
            f"assistant-pipeline={refs} refs; "
            f"assistant={technics} technics/{learned} learned"
        )
        validate_marketing_mirror(ASSISTANT_WORKFLOW_DIRS, MARKETER_WORKFLOW_DIRS, errors)
    elif args.profile in HANDS_PROFILES:
        if args.dispatch:
            parser.error("--dispatch is only valid for worker profiles")
        leaves, learned = validate_hands(args.profile, errors)
        summaries.append(f"{args.profile}={len(leaves)} leaves/{learned} learned")
    else:
        technics, learned = validate_worker(
            args.profile, errors, args.dispatch
        )
        summaries.append(worker_summary(args.profile, technics, learned))

    for warning in warnings:
        print(f"WARN: {warning}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print(f"PASS: {'; '.join(summaries)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
