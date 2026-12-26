"""What bounds the agents that stand on a contract alone holds in the configuration that runs, too.

Nobody agrees to what they do (docs/decisions/core-agents.md), so their tool lists, guards and read-only settings are
the only limit. Their own tests read the public example; the configuration in use is the overlay's. It may differ in the
account a model is paid by, in this machine's settings and in the chain reads it adds, and in nothing else. The second
half is checked where ``HERMES_PRIVATE_ROOT`` names a checkout of the overlay.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path

import hermes_yaml as yaml
import pytest

HERMES = Path(__file__).resolve().parents[2]
AGENTS = ("researcher", "searcher")
MISSING = object()

# The dotted keys the overlay sets for itself.
OWN_KEYS = re.compile(r"""(?x)
    (?:model|delegation|auxiliary\.\w+) \. (?:provider|base_url)
  | approvals\.timeout
  | curator\.(?:stale|archive)_after_days
  | display\.background_process_notifications
  | kanban\.max_in_progress_per_profile
  | plugins\.entries\.web3/[a-z-]+\.settings\.owner
  | security\.context_file_trusted_roots
  | stt\.language
  | voice\.tts_prebuffer_chunks
  | _default_plugins_installed
""")
CHAIN_TOOLSETS = {"evm_access", "solana_access", "hyperliquid_access"}
# The lists the overlay adds to, with what it may add. It takes nothing out of one.
ADDED = {
    "toolsets": CHAIN_TOOLSETS,
    "platform_toolsets.cli": CHAIN_TOOLSETS,
    "platform_toolsets.cron": CHAIN_TOOLSETS,
    "plugins.enabled": {name.replace("_", "-") for name in CHAIN_TOOLSETS},
    "skills.disabled": {"google-workspace"},
}
# The chains, compared by their models: a tier's provider says which account pays.
CHAINS = re.compile(r"(?:.+\.)?fallback_providers")


def flat(value: object, at: str = "") -> Iterator[tuple[str, object]]:
    """Every leaf of a configuration with its dotted key; a list is a leaf."""
    if isinstance(value, dict) and value:
        for key, inner in value.items():
            yield from flat(inner, f"{at}.{key}" if at else str(key))
    else:
        yield at, value


def read(config: Path) -> dict:
    return yaml.safe_load(config.read_text(encoding="utf-8"))


def example(agent: str) -> dict:
    return read(HERMES / "agents" / agent / "config.example.yaml")


@pytest.mark.parametrize("agent", AGENTS)
def test_nothing_widens_what_a_core_agent_reaches_unseen(agent: str) -> None:
    config = example(agent)
    assert config["plugins"]["auto_apply"] is False
    assert config["security"]["allow_private_urls"] is False and config["browser"]["allow_private_urls"] is False
    # A job with a tool list of its own takes every server that is configured, ``no_mcp`` or not.
    assert not config.get("mcp_servers")


@pytest.mark.parametrize("agent", AGENTS)
def test_the_overlay_changes_no_limit_of_a_core_agent(agent: str) -> None:
    root = os.environ.get("HERMES_PRIVATE_ROOT")
    if not root:
        pytest.skip("needs a checkout of the overlay")
    public = dict(flat(example(agent)))
    real = dict(flat(read(Path(root) / "hermes" / "agents" / agent / "config.yaml")))
    unexplained = []
    for key in sorted(public.keys() | real.keys()):
        ours, theirs = public.get(key, MISSING), real.get(key, MISSING)
        if ours == theirs or OWN_KEYS.fullmatch(key):
            continue
        if MISSING in (ours, theirs):
            explained = False
        elif CHAINS.fullmatch(key):
            explained = [tier["model"] for tier in ours] == [tier["model"] for tier in theirs]
        else:
            explained = key in ADDED and set(ours) <= set(theirs) <= set(ours) | ADDED[key]
        if not explained:
            unexplained.append(key)
    assert not unexplained
