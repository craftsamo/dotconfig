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
AGENTS_DIR = HERMES / "agents"
DESCRIPTION_BUDGET = 260

OWNER = "example"  # stands for the plugin's owner, whoever its `settings.owner` names
PUBLIC_READERS = {"searcher", "researcher"}
EXPECTED = {
    "social/youtube-access": {
        "read": {OWNER, "creator"} | PUBLIC_READERS,
    },
    "social/note-access": {
        "read": {OWNER, "marketer"} | PUBLIC_READERS,
        "check-format": {OWNER, "marketer"},
        "draft": {OWNER},
    },
    "web3/evm-access": {
        "read": {OWNER} | PUBLIC_READERS,
        "manage-wallets": {OWNER},
    },
    "web3/solana-access": {
        "read": {OWNER} | PUBLIC_READERS,
        "wallet": {OWNER},
    },
    "web3/hyperliquid-access": {
        "read": {OWNER} | PUBLIC_READERS,
        "trade": {OWNER},
        "configure-strategy": {OWNER},
        "run-strategy": {OWNER},
        "manage-strategy": {OWNER},
    },
    "stripe-access": {"read": {OWNER}, "manage": {OWNER}},
    "inspection/screen-listen": {"listen": {OWNER}, "attend-discord": {OWNER}},
}


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.tools = []
        self.skills = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_tool(self, **kwargs):
        self.tools.append(kwargs["name"])

    def register_hook(self, name, callback):
        pass

    def register_command(self, name, handler, **kwargs):
        pass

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
    return sorted(p.name for p in AGENTS_DIR.iterdir() if (p / "config.yaml").is_file() or (p / "config.example.yaml").is_file())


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
    assert set(profiles()) | {OWNER} >= set().union(*EXPECTED[plugin].values())
    for profile in [*profiles(), OWNER]:
        ctx = Ctx(profile, owner=OWNER)
        module.register_skills(ctx, profile)
        assert set(ctx.skills) == {n for n, who in EXPECTED[plugin].items() if profile in who}, (plugin, profile)


@pytest.mark.parametrize("plugin", sorted(EXPECTED))
@pytest.mark.parametrize("settings", [{}, {"owner": ""}, {"owner": "Not An Id"}, {"owner": 7}],
                         ids=["absent", "empty", "not an id", "not a text"])
def test_without_a_usable_owner_the_owners_skills_reach_nobody(plugin, settings):
    module = load(plugin)
    for profile in [*profiles(), OWNER]:
        ctx = Ctx(profile, **settings)
        module.register_skills(ctx, profile)
        assert set(ctx.skills) == {
            n for n, who in EXPECTED[plugin].items() if profile in who - {OWNER}
        }, (plugin, profile)


@pytest.mark.parametrize("plugin", sorted(EXPECTED))
def test_a_skill_never_reaches_a_profile_without_the_tool(plugin):
    module = load(plugin)
    for profile in [*profiles(), OWNER]:
        ctx = Ctx(profile, owner=OWNER)
        module.register(ctx)
        assert ctx.tools or not ctx.skills, (plugin, profile)
