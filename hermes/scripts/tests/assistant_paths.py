"""Where the Assistant's entry skills live, for tests.

Tests reach an Assistant entry only through this module, so a move of the
entries changes the validator's ``ASSISTANT_ENTRY_DIRS`` table, not the tests.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

VALIDATOR_SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
VALIDATOR_SPEC = importlib.util.spec_from_file_location("validate_profile_skills_assistant_paths", VALIDATOR_SCRIPT)
assert VALIDATOR_SPEC and VALIDATOR_SPEC.loader
VALIDATOR = importlib.util.module_from_spec(VALIDATOR_SPEC)
VALIDATOR_SPEC.loader.exec_module(VALIDATOR)

KERNEL: Path = VALIDATOR.ASSISTANT_PIPELINE
ENTRY_NAMES: tuple[str, ...] = tuple(sorted(VALIDATOR.ASSISTANT_ENTRIES))


def entry(name: str) -> Path:
    """The directory of the Assistant entry skill ``name``."""
    return VALIDATOR.assistant_entry_path(name)
