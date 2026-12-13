"""The Assistant's entry and workflow skills as the pipeline tests expect them on disk.

One row each: skill name -> (mode, capability). A capability has only the
modes with an entry of their own, so a row is added or removed on purpose.
Tests reach the kernel, an entry and a workflow only through this module.
"""

import os
from pathlib import Path

ENTRIES = {
    "plan-creative": ("plan", "creative"),
    "execute-creative": ("execute", "creative"),
    "plan-engineering": ("plan", "engineering"),
    "execute-engineering": ("execute", "engineering"),
    "qa-engineering": ("quality-assurance", "engineering"),
    "plan-marketing": ("plan", "marketing"),
    "execute-marketing": ("execute", "marketing"),
}

KERNEL = Path(__file__).resolve().parents[1]
SKILLS = KERNEL.parent
# The directory ENTRY_DIRS is relative to.
ENTRY_ROOT = SKILLS
# Where each entry lives under ENTRY_ROOT: the one place this suite writes an
# entry's location (the validator keeps the same table; a test holds them equal).
ENTRY_DIRS = {
    "plan-creative": "creative/plan",
    "execute-creative": "creative/execute",
    "plan-engineering": "engineering/plan",
    "execute-engineering": "engineering/execute",
    "qa-engineering": "engineering/qa",
    "plan-marketing": "marketing/plan",
    "execute-marketing": "marketing/execute",
}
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
}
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
