import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = _load("web3_hyperliquid_access_plugin_test", ROOT / "__init__.py")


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


def test_the_plugin_registers_the_hyperliquid_tool_from_the_shared_logic():
    for profile in ("assistant", "researcher", "searcher", "marketer"):
        ctx = Ctx(profile)
        plugin.register(ctx)
        assert set(ctx.tools) == {"hyperliquid"} and ctx.tools["hyperliquid"]["toolset"] == "hyperliquid_access"
        assert "review" in ctx.tools["hyperliquid"]["schema"]["parameters"]["properties"]["action"]["enum"]
    ctx = Ctx("creator")
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.skills == {}


def test_the_trade_skill_reaches_only_the_profile_that_signs():
    expected = {"assistant": {"read", "trade", "configure-strategy", "run-strategy", "manage-strategy"},
                "researcher": {"read"},
                "searcher": {"read"}, "marketer": {"read"}, "creator": set()}
    for profile, names in expected.items():
        ctx = Ctx(profile)
        plugin.register(ctx)
        assert set(ctx.skills) == names
        if not ctx.tools:
            continue
        description = ctx.tools["hyperliquid"]["description"]
        assert 'hyperliquid-access:read"' in description
        assert ('hyperliquid-access:trade"' in description) == (profile == "assistant")
        assert ('hyperliquid-access:configure-strategy"' in description) == (profile == "assistant")
        actions = ctx.tools["hyperliquid"]["schema"]["parameters"]["properties"]["action"]["enum"]
        assert ("submit" in actions) == (profile == "assistant")
    for profile in ("researcher", "searcher", "marketer"):
        ctx = Ctx(profile)
        plugin.register(ctx)
        body = ctx.skills["read"].read_text().lower()
        assert not any(word in body for word in ("`quote`", "`submit`", "mandate", "approval card", "use: sign"))
        assert "trading" not in ctx.tools["hyperliquid"]["description"].lower()


OWNER_ONLY = {"trade", "configure-strategy", "run-strategy", "manage-strategy"}


def registered(profile, **settings):
    ctx = Ctx(profile, **settings)
    plugin.register(ctx)
    return ctx


def test_the_trade_skills_and_actions_follow_the_configured_owner():
    owner_ctx = registered("owner-x", owner="owner-x")
    assert set(owner_ctx.skills) == {"read"} | OWNER_ONLY
    assert "submit" in owner_ctx.tools["hyperliquid"]["schema"]["parameters"]["properties"]["action"]["enum"]
    assert 'hyperliquid-access:trade"' in owner_ctx.tools["hyperliquid"]["description"]
    reader = registered("assistant", owner="owner-x")
    assert set(reader.skills) == {"read"} and "trading" not in reader.tools["hyperliquid"]["description"].lower()
    assert set(registered("researcher", owner="researcher").skills) == {"read"} | OWNER_ONLY
    assert set(registered("marketer", owner="researcher").skills) == {"read"}


def test_an_invalid_owner_leaves_nobody_the_trade_skills():
    for value in ("", "Not An Id", 7):
        assert registered("owner-x", owner=value).skills == {}
        for profile in ("assistant", "researcher", "searcher", "marketer"):
            ctx = registered(profile, owner=value)
            assert set(ctx.skills) == {"read"}
            assert "submit" not in ctx.tools["hyperliquid"]["schema"]["parameters"]["properties"]["action"]["enum"]


def test_profiles_with_different_owners_keep_their_own_skills():
    elsewhere, default, other = (registered("owner-x", owner="owner-x"), registered("assistant"),
                                 registered("assistant", owner="owner-x"))
    assert set(elsewhere.skills) == set(default.skills) == {"read"} | OWNER_ONLY and set(other.skills) == {"read"}
    assert plugin.SKILLS["trade"] == {"assistant"}
