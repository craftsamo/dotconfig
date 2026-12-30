import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = _load("web3_evm_access_plugin_test", ROOT / "__init__.py")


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


def test_the_plugin_registers_the_evm_tool_from_the_shared_logic():
    ctx = Ctx("assistant")
    plugin.register(ctx)
    assert set(ctx.tools) == {"evm"} and ctx.tools["evm"]["toolset"] == "evm_access"
    actions = ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert "logs" in actions and "transfer" in actions
    ctx = Ctx("researcher")
    plugin.register(ctx)
    assert "transfer" not in ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    ctx = Ctx("creator")
    plugin.register(ctx)
    assert ctx.tools == {}


def test_the_wallet_skill_reaches_only_the_profile_that_signs():
    expected = {"assistant": {"read", "manage-wallets"}, "researcher": {"read"}, "searcher": {"read"},
                "marketer": {"read"}, "creator": set()}
    for profile, names in expected.items():
        ctx = Ctx(profile)
        plugin.register(ctx)
        assert set(ctx.skills) == names
        if ctx.tools:
            assert 'evm-access:read"' in ctx.tools["evm"]["description"]
    for profile in ("researcher", "searcher", "marketer"):
        ctx = Ctx(profile)
        plugin.register(ctx)
        body = ctx.skills["read"].read_text().lower()
        assert not any(word in body for word in ("`quote`", "`transfer`", "`accounts`", "approval card", "use: sign"))
        assert "wallet" not in ctx.tools["evm"]["description"].lower()


def registered(profile, **settings):
    ctx = Ctx(profile, **settings)
    plugin.register(ctx)
    return ctx


def test_the_wallet_skill_and_actions_follow_the_configured_owner():
    owner_ctx = registered("owner-x", owner="owner-x")
    assert set(owner_ctx.skills) == {"read", "manage-wallets"}
    assert "transfer" in owner_ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert 'evm-access:manage-wallets"' in owner_ctx.tools["evm"]["description"]
    reader = registered("assistant", owner="owner-x")
    assert set(reader.skills) == {"read"} and "wallet" not in reader.tools["evm"]["description"].lower()
    assert set(registered("researcher", owner="researcher").skills) == {"read", "manage-wallets"}
    assert set(registered("marketer", owner="researcher").skills) == {"read"}


def test_an_invalid_owner_leaves_nobody_the_wallet_skill():
    for value in ("", "Not An Id", 7):
        assert registered("owner-x", owner=value).skills == {}
        for profile in ("assistant", "researcher", "searcher", "marketer"):
            ctx = registered(profile, owner=value)
            assert set(ctx.skills) == {"read"}
            assert "transfer" not in ctx.tools["evm"]["schema"]["parameters"]["properties"]["action"]["enum"]


def test_profiles_with_different_owners_keep_their_own_skills():
    elsewhere, default, other = (registered("owner-x", owner="owner-x"), registered("assistant"),
                                 registered("assistant", owner="owner-x"))
    assert set(elsewhere.skills) == set(default.skills) == {"read", "manage-wallets"} and set(other.skills) == {"read"}
    assert plugin.SKILLS["manage-wallets"] == {"assistant"}
