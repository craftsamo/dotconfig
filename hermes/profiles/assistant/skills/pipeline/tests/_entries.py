"""The Assistant's entry skills as the pipeline tests expect them on disk.

One row each: skill name -> (mode, capability). A capability has only the
modes with an entry of their own, so a row is added or removed on purpose.
Tests reach the kernel and an entry only through this module.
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
    "plan-research": ("plan", "research"),
    "execute-research": ("execute", "research"),
    "plan-writing": ("plan", "writing"),
    "execute-writing": ("execute", "writing"),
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
    "plan-research": "research/plan",
    "execute-research": "research/execute",
    "plan-writing": "writing/plan",
    "execute-writing": "writing/execute",
}


def entry(name):
    """The entry's directory."""
    return ENTRY_ROOT / ENTRY_DIRS[name]


def technic(name):
    """The technic's directory on the Assistant's technic shelf."""
    return SKILLS / "technic" / name


def kernel_fallback(name):
    """The kernel's SKILL.md as the entry's `${HERMES_SKILL_DIR}`-relative path."""
    return Path(os.path.relpath(KERNEL / "SKILL.md", entry(name))).as_posix()


def owned_dirs():
    """The kernel's directory and the first directory of every entry's path."""
    return sorted({KERNEL, *(ENTRY_ROOT / Path(rel).parts[0] for rel in ENTRY_DIRS.values())})


def kernel_docs():
    """The kernel's SKILL.md and every Markdown file under its references/."""
    return sorted([KERNEL / "SKILL.md", *(KERNEL / "references").rglob("*.md")])


def entry_docs(names=None):
    """Every Markdown file under the named entries (all entries when None)."""
    names = ENTRIES if names is None else names
    return sorted(path for name in names for path in entry(name).rglob("*.md"))
