"""Japanese inspection comes from the third-party writing-tools plugin: config wiring only."""

from pathlib import Path

import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
RETIRED = ("writing-inspection", "writing_inspect")
AGENT_EXAMPLES = sorted((HERMES / "agents").glob("*/config.example.yaml"))
EXAMPLES = [HERMES / "config.example.yaml", *AGENT_EXAMPLES]
PLUGIN = "writing-tools"
TOOLSET = "writing-tools-text"


def load(path):
    return yaml.safe_load(path.read_text())


def enables_the_plugin(config):
    return PLUGIN in config["plugins"]["enabled"]


def enablers():
    found = {path.parent.name: load(path) for path in AGENT_EXAMPLES}
    return {agent: config for agent, config in found.items() if enables_the_plugin(config)}


def test_at_least_one_agent_enables_the_plugin():
    assert enablers()


def test_every_agent_with_the_plugin_has_its_guard_and_reads_japanese_only():
    for agent, config in enablers().items():
        assert "writing-tools-guard" in config["plugins"]["enabled"], agent
        assert config["plugins"]["entries"][PLUGIN]["settings"] == {
            "toolsets": ["text"],
            "read_only": True,
            "language": "ja",
            "latin_spacing": "spaced",
            "unit_spacing": "spaced",
            "require_plugins": ["writing-tools-guard"],
        }, agent


def test_the_toolset_is_listed_by_the_agents_with_the_plugin_alone():
    for path in AGENT_EXAMPLES:
        config = load(path)
        agent = path.parent.name
        if enables_the_plugin(config):
            assert TOOLSET in config["toolsets"], agent
            assert TOOLSET in config["platform_toolsets"]["cli"], agent
        else:
            lists = [config["toolsets"], *config["platform_toolsets"].values()]
            assert not any(TOOLSET in names for names in lists), agent


def test_the_retired_inspector_is_named_nowhere():
    for path in EXAMPLES:
        text = path.read_text()
        assert not any(name in text for name in RETIRED), path
    for path in (HERMES / "plugins").rglob("*"):
        if path.is_file() and path.suffix in (".py", ".yaml", ".md", ".json"):
            text = path.read_text()
            assert not any(name in text for name in RETIRED), path
