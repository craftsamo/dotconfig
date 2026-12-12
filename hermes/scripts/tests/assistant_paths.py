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


def entry(name: str) -> Path:
    """The directory of the Assistant entry skill ``name``."""
    return VALIDATOR.assistant_entry_path(name)


def workflow(name: str) -> Path:
    """The directory of the Assistant workflow skill ``name``."""
    return VALIDATOR.assistant_workflow_path(name)


def owned_dirs() -> list[Path]:
    """The directories that hold the kernel, the entries and the workflows."""
    return VALIDATOR.assistant_owned_dirs()
