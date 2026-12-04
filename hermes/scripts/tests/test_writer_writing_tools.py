"""Writer's Japanese inspection comes from the third-party writing-tools plugin: config wiring only."""

from pathlib import Path

import hermes_yaml as yaml


ROOT = Path(__file__).resolve().parents[3]
HERMES = ROOT / "hermes"
RETIRED = ("writing-inspection", "writing_inspect")
EXAMPLES = [HERMES / "config.example.yaml", *sorted((HERMES / "profiles").glob("*/config.example.yaml"))]


def load(path):
    return yaml.safe_load(path.read_text())


def writer():
    return load(HERMES / "profiles/writer/config.example.yaml")


def test_writer_enables_the_plugin_and_its_guard():
    enabled = writer()["plugins"]["enabled"]
    assert "writing-tools" in enabled
    assert "writing-tools-guard" in enabled


def test_writer_toolset_reaches_cli_and_a2a_only():
    config = writer()
    assert "writing-tools-text" in config["toolsets"]
    for platform, names in config["platform_toolsets"].items():
        assert ("writing-tools-text" in names) == (platform in ("cli", "a2a")), platform


def test_writer_settings_are_read_only_japanese_and_guarded():
    settings = writer()["plugins"]["entries"]["writing-tools"]["settings"]
    assert settings == {
        "toolsets": ["text"],
        "read_only": True,
        "language": "ja",
        "latin_spacing": "spaced",
        "unit_spacing": "spaced",
        "require_plugins": ["writing-tools-guard"],
    }


def test_no_other_profile_enables_writing_tools():
    for path in EXAMPLES:
        if path.parent.name == "writer":
            continue
        enabled = load(path).get("plugins", {}).get("enabled", [])
        assert "writing-tools" not in enabled, path


def test_the_retired_inspector_is_named_nowhere():
    for path in EXAMPLES:
        text = path.read_text()
        assert not any(name in text for name in RETIRED), path
    for path in (HERMES / "plugins").rglob("*"):
        if path.is_file() and path.suffix in (".py", ".yaml", ".md", ".json"):
            text = path.read_text()
            assert not any(name in text for name in RETIRED), path
