import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = _load("web3_evm_access_plugin_test", ROOT / "__init__.py")
OWNER = "wallets"   # the profile the contexts name as ``settings.owner``


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.tools = {}
        self.hooks = []
        self.skills = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_skill(self, name, path, description="", frontmatter=None):
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def registered(profile, owner=OWNER):
    ctx = Ctx(profile, owner=owner)
    plugin.register(ctx)
    return ctx


def test_the_plugin_registers_the_evm_tool_from_the_shared_logic():
    ctx = registered(OWNER)
    assert set(ctx.tools) == {"evm"} and ctx.tools["evm"]["toolset"] == "evm_access"
    actions = ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert "logs" in actions and "transfer" in actions
    ctx = registered("researcher")
    assert "transfer" not in ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert registered("creator").tools == {}


def test_the_wallet_skill_reaches_only_the_profile_that_signs():
    expected = {OWNER: {"read", "manage-wallets"}, "researcher": {"read"}, "searcher": {"read"},
                "marketer": set(), "creator": set()}
    for profile, names in expected.items():
        ctx = registered(profile)
        assert set(ctx.skills) == names
        if ctx.tools:
            assert 'evm-access:read"' in ctx.tools["evm"]["description"]
    for profile in ("researcher", "searcher"):
        ctx = registered(profile)
        body = ctx.skills["read"].read_text().lower()
        assert not any(word in body for word in ("`quote`", "`transfer`", "`accounts`", "approval card", "use: sign"))
        assert "wallet" not in ctx.tools["evm"]["description"].lower()


def test_the_wallet_skill_and_actions_follow_the_configured_owner():
    owner_ctx = registered("owner-x", owner="owner-x")
    assert set(owner_ctx.skills) == {"read", "manage-wallets"}
    assert "transfer" in owner_ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert 'evm-access:manage-wallets"' in owner_ctx.tools["evm"]["description"]
    gone = registered(OWNER, owner="owner-x")
    assert gone.tools == {} and gone.skills == {}
    assert set(registered("researcher", owner="researcher").skills) == {"read", "manage-wallets"}
    assert set(registered("searcher", owner="researcher").skills) == {"read"}


@pytest.mark.parametrize("value", [None, "", "Not An Id", 7])
def test_without_a_usable_owner_nobody_has_the_wallet_skill(value):
    assert registered(OWNER, owner=value).skills == {}
    for profile in ("researcher", "searcher"):
        ctx = registered(profile, owner=value)
        assert set(ctx.skills) == {"read"}
        assert "transfer" not in ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]


def test_profiles_with_different_owners_keep_their_own_skills():
    elsewhere, named, other = (registered("owner-x", owner="owner-x"), registered(OWNER),
                               registered(OWNER, owner="owner-x"))
    assert set(elsewhere.skills) == set(named.skills) == {"read", "manage-wallets"} and other.skills == {}
    assert plugin.SKILLS["manage-wallets"] == plugin.access.WALLET
