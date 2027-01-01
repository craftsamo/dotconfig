"""evm-access: EVM chains for its owner (``settings.owner``), Researcher and Searcher.

One tool, ``evm`` (toolset ``evm_access``): blocks, transactions, addresses, portfolios, logs,
tokens, allowances, decoding, gas and prices on the EVM chains of ``_shared/chains.py`` (Ethereum,
the major L2s and sidechains, and their testnets); the owner also lists the user's wallets and sends coins and
ERC-20 tokens, each external transfer on an approval card. The logic is shared with solana-access
in ``../_shared/access.py``. The plugin ships read-only skills (``skills/``), registered as
``evm-access:<skill>``: reading for every profile with the tool, the wallet procedure for the
owner alone. Contract: docs/web3.md.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

SHARED = Path(__file__).resolve().parent.parent / "_shared"


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


access = _load("hermes_web3_access", SHARED / "access.py")
FAMILY = "evm"
PLUGIN = "evm-access"
logger = logging.getLogger(__name__)
# Skill -> the actions it describes: a profile holding one of them is given it. A skill is read-only to Hermes
# (not editable through skill_manage).
SKILLS = {"read": access.READS[FAMILY], "manage-wallets": access.WALLET}


def _register_earned(ctx, actions):
    """Register the skills ``actions`` are given; a skill that cannot be read is logged and never costs the tool."""
    for name in access.skills_for(actions, SKILLS):
        try:
            from agent.skill_utils import parse_frontmatter

            path = Path(__file__).resolve().parent / "skills" / name / "SKILL.md"
            meta, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
            ctx.register_skill(name, path, description=meta["description"], frontmatter=meta)
        except Exception as exc:
            logger.warning("%s skill %s not registered: %s", PLUGIN, name, exc)


def register_skills(ctx, profile):
    """Register this profile's skills."""
    signing = access.signing_for(ctx, profile)
    _register_earned(ctx, () if signing is None else access.actions_for(FAMILY, signing))


def register(ctx):
    _register_earned(ctx, access.register(ctx, FAMILY))
