"""Skills a plugin ships reach only the profiles that can do what they describe.

Plugin skills are registered as ``<plugin>:<skill>`` and are read-only to Hermes. A profile
that can only read must not be shown the procedure for writing, so this table is the review
point: a new skill or a wider audience has to be added here on purpose.

A registered skill's description is also read on every turn by every profile in its audience
(the available-skills index), so it carries only when to use the skill and where it stops;
what the skill does is the body's. ``DESCRIPTION_BUDGET`` keeps it that way.
"""

import importlib.util
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
PROFILES_DIR = HERMES / "profiles"
DESCRIPTION_BUDGET = 260

ALL_READERS = {"assistant", "marketer", "searcher", "researcher"}
EXPECTED = {
    "social/youtube-access": {
        "read": ALL_READERS | {"creator", "video-creator"},
        "configure-studio": {"assistant"},
    },
    "social/note-access": {
        "read": ALL_READERS,
        "check-format": {"assistant", "marketer", "writer"},
        "draft": {"assistant"},
    },
    "web3/evm-access": {
        "read": {"assistant", "researcher", "searcher", "marketer"},
        "manage-wallets": {"assistant"},
    },
    "web3/solana-access": {
        "read": {"assistant", "researcher", "searcher", "marketer"},
        "wallet": {"assistant"},
    },
    "web3/hyperliquid-access": {
        "read": {"assistant", "researcher", "searcher", "marketer"},
        "trade": {"assistant"},
        "configure-strategy": {"assistant"},
        "run-strategy": {"assistant"},
        "manage-strategy": {"assistant"},
    },
    "stripe-access": {"read": {"assistant", "researcher", "marketer"}, "manage": {"assistant"}},
    "workspace/workspace-drafts": {"inventory": {"assistant"}},
    "workspace/workspace-registry": {"manage": {"assistant"}},
    "inspection/screen-listen": {"listen": {"assistant"}, "attend-discord": {"assistant"}},
    "orchestration/specialist-call": {"manage-conversations": {"assistant", "creator", "marketer"}},
}


@pytest.fixture(autouse=True)
def public_roster(tmp_path, monkeypatch):
    """A private overlay may add callers to specialist-call's roster; the table is the public one."""
    monkeypatch.setenv("HOME", str(tmp_path))


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.skills = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_skill(self, name, path, description="", frontmatter=None):
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path


def load(plugin):
    spec = importlib.util.spec_from_file_location(
        "plugin_skills_" + plugin.replace("/", "_").replace("-", "_"), HERMES / "plugins" / plugin / "__init__.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def profiles():
    return sorted(p.name for p in PROFILES_DIR.iterdir() if (p / "config.yaml").is_file() or (p / "config.example.yaml").is_file())


def shipped_skills():
    return sorted(
        path for path in (HERMES / "plugins").rglob("skills/*/SKILL.md") if "tests" not in path.parts
    )


def qualified(path):
    """``<plugin>:<skill>``, the name the runtime registers the skill under."""
    return f"{path.parents[2].name}:{path.parent.name}"


@pytest.mark.parametrize("path", shipped_skills(), ids=qualified)
def test_the_description_stays_within_the_index_budget(path):
    from agent.skill_utils import parse_frontmatter

    meta, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
    assert len(meta["description"]) <= DESCRIPTION_BUDGET, len(meta["description"])
    # The runtime files every plugin skill under the "plugin" category; a category in the
    # frontmatter is never read and would only suggest a shelf the skill is not on.
    assert "category" not in ((meta.get("metadata") or {}).get("hermes") or {})


def test_every_shipped_skill_is_in_the_table():
    shipped = {
        f"{path.parents[2].relative_to(HERMES / 'plugins')}": set()
        for path in (HERMES / "plugins").rglob("skills/*/SKILL.md")
        if "tests" not in path.parts
    }
    for path in (HERMES / "plugins").rglob("skills/*/SKILL.md"):
        if "tests" not in path.parts:
            shipped[str(path.parents[2].relative_to(HERMES / "plugins"))].add(path.parent.name)
    assert shipped == {plugin: set(skills) for plugin, skills in EXPECTED.items()}


@pytest.mark.parametrize("plugin", sorted(EXPECTED))
def test_each_profile_gets_exactly_its_skills(plugin):
    module = load(plugin)
    assert set(profiles()) >= set().union(*EXPECTED[plugin].values())
    for profile in profiles():
        ctx = Ctx(profile)
        module.register_skills(ctx, profile)
        assert set(ctx.skills) == {n for n, who in EXPECTED[plugin].items() if profile in who}, (plugin, profile)


OWNER = "example"
# Plugins whose Assistant row is also a reader's: when another profile is the configured owner the
# Assistant keeps the skills it reads with, and only the owner-only ones move. Everywhere else the
# Assistant's row is the owner's, and every skill of it moves with the owner.
READER_ROW_PLUGINS = {"social/youtube-access", "web3/evm-access", "web3/solana-access", "web3/hyperliquid-access"}
# specialist-call has a roster of its own, not an owner.
NOT_OWNED = {"orchestration/specialist-call"}
OWNED = sorted(set(EXPECTED) - NOT_OWNED)


def audience_with_owner(plugin, who, owner):
    """``who``, the default audience of a skill, once ``owner`` is the plugin's configured owner."""
    if plugin in READER_ROW_PLUGINS and who != {"assistant"}:
        return who | {owner}
    return {owner if profile == "assistant" else profile for profile in who}


def audience_without_owner(plugin, who):
    """``who`` when the configured owner is invalid: nobody holds the owner's row."""
    return who if plugin in READER_ROW_PLUGINS and who != {"assistant"} else who - {"assistant"}


@pytest.mark.parametrize("plugin", OWNED)
def test_a_configured_owner_gets_the_assistants_skills(plugin):
    module = load(plugin)
    for profile in [*profiles(), OWNER]:
        ctx = Ctx(profile, owner=OWNER)
        module.register_skills(ctx, profile)
        assert set(ctx.skills) == {
            n for n, who in EXPECTED[plugin].items() if profile in audience_with_owner(plugin, who, OWNER)
        }, (plugin, profile)


@pytest.mark.parametrize("plugin", OWNED)
@pytest.mark.parametrize("value", ["", "Not An Id", 7])
def test_an_invalid_owner_leaves_the_owner_only_skills_with_nobody(plugin, value):
    module = load(plugin)
    for profile in [*profiles(), OWNER]:
        ctx = Ctx(profile, owner=value)
        module.register_skills(ctx, profile)
        assert set(ctx.skills) == {
            n for n, who in EXPECTED[plugin].items() if profile in audience_without_owner(plugin, who)
        }, (plugin, profile)


@pytest.mark.parametrize("plugin", sorted(EXPECTED))
def test_a_skill_never_reaches_a_profile_without_the_tool(plugin):
    module = load(plugin)
    profiles_with_tool = set(getattr(module, "PROFILES", None) or module.access.PROFILES)
    for name, who in EXPECTED[plugin].items():
        assert who <= profiles_with_tool, (plugin, name)
