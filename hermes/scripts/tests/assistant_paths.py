"""Where the Assistant's kernel, entry and workflow skills live, for tests.

Tests reach the kernel, an Assistant entry and a workflow only through this
module, so a move of them changes the validator's ``ASSISTANT_KERNEL_DIR``,
``ASSISTANT_ENTRY_DIRS`` and ``ASSISTANT_WORKFLOW_DIRS``, not the tests.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

VALIDATOR_SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
VALIDATOR_SPEC = importlib.util.spec_from_file_location("validate_profile_skills_assistant_paths", VALIDATOR_SCRIPT)
assert VALIDATOR_SPEC and VALIDATOR_SPEC.loader
VALIDATOR = importlib.util.module_from_spec(VALIDATOR_SPEC)
VALIDATOR_SPEC.loader.exec_module(VALIDATOR)

SKILLS: Path = VALIDATOR.ASSISTANT_SKILLS
KERNEL: Path = VALIDATOR.assistant_kernel()
ENTRY_NAMES: tuple[str, ...] = tuple(sorted(VALIDATOR.ASSISTANT_ENTRIES))
WORKFLOW_NAMES: tuple[str, ...] = tuple(sorted(VALIDATOR.ASSISTANT_WORKFLOW_DIRS))
# The workflows under research/, and the technic that holds what they share.
RESEARCH_WORKFLOW_NAMES: tuple[str, ...] = tuple(
    name for name in WORKFLOW_NAMES if VALIDATOR.assistant_workflow_rel(name).parts[0] == "research"
)
RESEARCH_COMMISSIONING: Path = SKILLS / VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR
# The technic every creative workflow loads: its Plan and Execute, and the references they share.
CREATIVE_COMMISSIONING: Path = SKILLS / VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR
# Where a creative workflow's commissioning begins: the Client guide, when it has one, comes before it.
CREATIVE_COMMISSIONING_START = "\n## Leaves\n"


def entry(name: str) -> Path:
    """The directory of the Assistant entry skill ``name``."""
    return VALIDATOR.assistant_entry_path(name)


def workflow(name: str) -> Path:
    """The directory of the Assistant workflow skill ``name``."""
    return VALIDATOR.assistant_workflow_path(name)


def owned_dirs() -> list[Path]:
    """The directories that hold the kernel, the entries and the workflows."""
    return VALIDATOR.assistant_owned_dirs()


def creative_workflow(subject: str) -> Path:
    """The SKILL.md of the creative workflow that commissions the hands subject ``subject``."""
    return workflow(f"commission-{subject}") / "SKILL.md"


def creative_parts(subject: str) -> tuple[str, str]:
    """A creative workflow's Client guide and its commissioning, each as written.

    The guide runs from ``## Use`` to the commissioning's first section, ``## Leaves``, and is empty for a
    subject with no guide.
    """
    head, commissioning = creative_workflow(subject).read_text(encoding="utf-8").split(
        CREATIVE_COMMISSIONING_START, 1
    )
    guide = "## Use\n" + head.split("\n## Use\n", 1)[1] if "\n## Use\n" in head else ""
    return guide, CREATIVE_COMMISSIONING_START.lstrip("\n") + commissioning


def creative_section(name: str) -> str:
    """The commissioning technic's ``plan`` or ``execute`` section, as written.

    Plan runs from ``## Plan`` to ``## Execute``; Execute runs to the end of the file.
    """
    text = (CREATIVE_COMMISSIONING / "SKILL.md").read_text(encoding="utf-8")
    plan, execute = text.split("\n## Plan\n", 1)[1].split("\n## Execute\n", 1)
    return {"plan": plan, "execute": execute}[name]
