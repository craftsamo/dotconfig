"""team-profile-meta.py: each agent's profile.yaml, written from the ownership table.

Fixture tables are written under ``tmp_path`` (JSON, a YAML subset, or YAML text where folding is the
point); the real tables are read as they are. Agent names in fixtures are neutral.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES = SCRIPTS.parent


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


meta = load("hermes_team_profile_meta", "team-profile-meta.py")
team = sys.modules["hermes_team_ownership"]
yaml = team.yaml

PUBLIC = {"agents": {"example": {"title": "Example", "domain": "Examples of every kind."}, "other": {"title": "Other Agent", "domain": "Other things."}, "default": {"title": "Hermes", "domain": "Neutral host."}}}
OVERLAY = {"agents": {"extra": {"title": "Extra", "domain": "Private things."}}}


def write_table(hermes: Path, data) -> Path:
    path = hermes / "agents" / "ownership.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture
def trees(tmp_path: Path, monkeypatch):
    """A public ``hermes/`` and an overlay's, each with its table; the overlay is the one the environment names."""
    public, overlay = tmp_path / "public" / "hermes", tmp_path / "overlay" / "hermes"
    write_table(public, PUBLIC)
    write_table(overlay, OVERLAY)
    monkeypatch.setenv(meta.source_tree.OVERLAY_ENV, str(overlay.parent))
    return public, overlay


def sources(public: Path, overlay: Path | None):
    return team.Sources(public, overlay)


def agents_of(public: Path, overlay: Path | None = None):
    errors: list[str] = []
    found = meta.read_agents(sources(public, overlay), errors)
    return found, errors


def test_a_profile_carries_the_roster_fields_and_nothing_to_overwrite_them():
    text = meta.profile_text(meta.Agent('Image "Maker"', "Stills: from brief to delivery."))
    data = yaml.safe_load(text)
    assert data == {
        "description": "Stills: from brief to delivery.",
        "description_auto": False,
        "ui_meta": {"hermes-bots": {"title": 'Image "Maker"'}},
    }


def test_the_domain_becomes_one_line_of_description(tmp_path: Path):
    public = tmp_path / "hermes"
    write_table(public, "agents:\n  folded:\n    title: Folded\n    domain: >-\n      A domain written\n      over two lines.\n")
    found, errors = agents_of(public)
    assert errors == [] and found["folded"].description == "A domain written over two lines."


def test_the_description_fits_exactly_160_characters_and_never_more(tmp_path: Path):
    public = tmp_path / "hermes"
    fits, too_long = "x" * 160, "x" * 161
    write_table(public, {"agents": {"fits": {"title": "Fits", "domain": fits}, "long": {"title": "Long", "domain": too_long}}})
    found, errors = agents_of(public)
    assert found["fits"].description == fits and "long" not in found
    assert len(errors) == 1 and "agent long" in errors[0] and "161" in errors[0] and "160" in errors[0]


def test_an_agent_without_a_title_or_a_domain_is_an_error(tmp_path: Path):
    public = tmp_path / "hermes"
    write_table(public, {"agents": {"a": {"domain": "d"}, "b": {"title": "B"}, "c": {"title": " ", "domain": "d"}}})
    found, errors = agents_of(public)
    assert found == {} and [e.split(":")[0] for e in errors] == ["agent a has no title", "agent b has no domain", "agent c has no title"]


def test_a_missing_table_is_one_error(tmp_path: Path):
    found, errors = agents_of(tmp_path / "hermes")
    assert found == {} and len(errors) == 1 and "ownership table not found" in errors[0]


def test_the_overlays_agents_follow_the_public_ones(trees):
    public, overlay = trees
    found, errors = agents_of(public, overlay)
    assert errors == [] and list(found) == ["example", "other", "default", "extra"]
    assert found["extra"] == meta.Agent("Extra", "Private things.")


def test_an_overlay_without_its_own_table_adds_nothing(tmp_path: Path):
    public, bare = tmp_path / "public" / "hermes", tmp_path / "bare" / "hermes"
    write_table(public, PUBLIC)
    bare.mkdir(parents=True)
    found, errors = agents_of(public, bare)
    assert errors == [] and "extra" not in found


def test_an_agent_in_both_tables_is_an_error(trees):
    public, overlay = trees
    write_table(overlay, {"agents": {"example": {"title": "Again", "domain": "Again."}}})
    found, errors = agents_of(public, overlay)
    assert any("agent example is in both ownership tables" in e for e in errors)
    assert found["example"].title == "Example"


def test_the_file_is_written_once_and_never_overwritten(tmp_path: Path):
    home = tmp_path / "home"
    home.mkdir()
    agent = meta.Agent("Example", "Examples.")
    assert meta.write_profile(home, agent) == f"wrote {home / 'profile.yaml'}"
    path = home / "profile.yaml"
    assert yaml.safe_load(path.read_text())["ui_meta"]["hermes-bots"]["title"] == "Example"
    path.write_text("description: edited in the Webapp\n")
    assert meta.write_profile(home, meta.Agent("Renamed", "Else.")).startswith("kept ")
    assert path.read_text() == "description: edited in the Webapp\n"
    assert sorted(p.name for p in home.iterdir()) == ["profile.yaml"]


def test_a_link_is_refused_and_its_target_is_left_alone(tmp_path: Path):
    home, elsewhere = tmp_path / "home", tmp_path / "elsewhere.yaml"
    home.mkdir()
    elsewhere.write_text("kept: true\n")
    (home / "profile.yaml").symlink_to(elsewhere)
    with pytest.raises(meta.ProfileMetaError, match="is a link"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert elsewhere.read_text() == "kept: true\n"


def test_a_dangling_link_is_refused_too_and_nothing_appears_behind_it(tmp_path: Path):
    home, target = tmp_path / "home", tmp_path / "nowhere.yaml"
    home.mkdir()
    (home / "profile.yaml").symlink_to(target)
    with pytest.raises(meta.ProfileMetaError, match="is a link"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert not target.exists()


def test_a_file_that_appears_while_writing_is_kept(tmp_path: Path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()

    def lost_race(source, destination):
        Path(destination).write_text("theirs\n")
        raise FileExistsError(destination)

    monkeypatch.setattr(meta.os, "link", lost_race)
    assert meta.write_profile(home, meta.Agent("Example", "Examples.")).startswith("kept ")
    assert (home / "profile.yaml").read_text() == "theirs\n"
    assert sorted(p.name for p in home.iterdir()) == ["profile.yaml"]


def test_a_missing_home_is_an_error_and_a_dry_run_touches_nothing(tmp_path: Path):
    home = tmp_path / "not-made"
    with pytest.raises(meta.ProfileMetaError, match="home does not exist"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert meta.write_profile(home, meta.Agent("Example", "Examples."), dry_run=True) == f"would write {home / 'profile.yaml'}"
    assert not home.exists()


def test_a_root_maps_default_to_itself_and_the_others_under_profiles(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    root = tmp_path / "root"
    for home in (root, root / "profiles" / "example", root / "profiles" / "other", root / "profiles" / "extra"):
        home.mkdir(parents=True)
    assert meta.main(["--hermes", str(public), "--root", str(root)]) == 0
    for home in (root, root / "profiles" / "example", root / "profiles" / "other", root / "profiles" / "extra"):
        assert (home / "profile.yaml").is_file(), home
    assert yaml.safe_load((root / "profiles" / "extra" / "profile.yaml").read_text())["ui_meta"]["hermes-bots"]["title"] == "Extra"
    assert yaml.safe_load((root / "profile.yaml").read_text())["ui_meta"]["hermes-bots"]["title"] == "Hermes"
    assert capsys.readouterr().out.count("wrote ") == 4


def test_named_agents_only_and_a_dry_run(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    root = tmp_path / "root"
    assert meta.main(["--hermes", str(public), "--root", str(root), "--dry-run", "extra", "other"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out == [f"would write {root / 'profiles' / 'extra' / 'profile.yaml'}", f"would write {root / 'profiles' / 'other' / 'profile.yaml'}"]
    assert not root.exists()


def test_an_unknown_agent_and_a_wrong_home_count_are_errors(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    assert meta.main(["--hermes", str(public), "--root", str(tmp_path / "root"), "nobody"]) == 1
    assert "not an agent of the ownership table: nobody" in capsys.readouterr().err
    assert meta.main(["--hermes", str(public), "--home", str(tmp_path / "home"), "example", "other"]) == 1
    assert "--home takes exactly one agent" in capsys.readouterr().err


def test_a_domain_that_does_not_fit_fails_the_run_before_anything_is_written(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    write_table(public, {"agents": {"long": {"title": "Long", "domain": "x" * 161}}})
    home = tmp_path / "home"
    home.mkdir()
    assert meta.main(["--hermes", str(public), "--home", str(home), "long"]) == 1
    assert "161 characters" in capsys.readouterr().err
    assert not (home / "profile.yaml").exists()


def test_a_link_makes_the_run_fail_but_the_other_homes_are_still_written(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    root = tmp_path / "root"
    for name in ("example", "other"):
        (root / "profiles" / name).mkdir(parents=True)
    (root / "profiles" / "example" / "profile.yaml").symlink_to(tmp_path / "target.yaml")
    assert meta.main(["--hermes", str(public), "--root", str(root), "example", "other"]) == 1
    assert "is a link" in capsys.readouterr().err
    assert (root / "profiles" / "other" / "profile.yaml").is_file()


def test_list_prints_the_merged_roster_and_tree_the_one_setting(trees, capsys):
    public, _overlay = trees
    assert meta.main(["--hermes", str(public), "--list"]) == 0
    assert capsys.readouterr().out.split() == ["example", "other", "default", "extra"]
    assert meta.main(["--tree"]) == 0
    assert capsys.readouterr().out.strip() == meta.source_tree.TEAM


def enabling(*names: str) -> str:
    return "plugins:\n  enabled:\n" + "".join(f"    - {name}\n" for name in names)


def manifest(path: Path, **commits: str) -> str:
    """A manifest of packages with the commit each is given (the other pin fields are the same everywhere)."""
    entries = {name: {"repo": f"o/{name}", "version": "1.0.0", "commit": commit} for name, commit in commits.items()}
    path.write_text(json.dumps(entries), encoding="utf-8")
    return str(path)


def run_meta(public: Path, argv: list[str], capsys) -> tuple[int, list[str], str]:
    code = meta.main(["--hermes", str(public), *argv])
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


def planned(public: Path, manifests: list[str], live: str, capsys) -> tuple[int, list[str], str]:
    argv = ["--live-manifest", live]
    for path in manifests:
        argv += ["--plugin-plan", path]
    return run_meta(public, argv, capsys)


A, B = "a" * 40, "b" * 40


def test_the_plan_names_the_enabled_packages_in_manifest_order_and_marks_another_live_pin(trees, tmp_path: Path, capsys):
    public, overlay = trees
    (public / "agents" / "example").mkdir()
    (public / "agents" / "example" / "config.example.yaml").write_text(enabling("pkg-c", "pkg-a", "pkg-a-guard", "stranger"))
    (public / "agents" / "default").mkdir()
    (public / "agents" / "default" / "config.example.yaml").write_text(enabling("pkg-b"))
    (public / "agents" / "other").mkdir()
    (public / "agents" / "other" / "config.example.yaml").write_text(enabling("pkg-b"))
    (overlay / "agents" / "other").mkdir()
    (overlay / "agents" / "other" / "config.yaml").write_text(enabling())
    (overlay / "agents" / "extra").mkdir()
    (overlay / "agents" / "extra" / "config.yaml").write_text(enabling("own-pkg"))
    tracked = manifest(tmp_path / "tracked.json", **{"pkg-a": A, "pkg-b": A, "pkg-c": A})
    private = manifest(tmp_path / "private.json", **{"own-pkg": B})
    live = manifest(tmp_path / "live.json", **{"pkg-a": A, "pkg-b": A, "pkg-c": B})
    assert planned(public, [tracked, private], live, capsys) == (
        0, ["install pkg-a", "differs pkg-c", "install own-pkg"], "")


def test_the_plan_and_blocked_also_take_a_package_named_as_a_model_provider(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    (public / "agents" / "example").mkdir()
    (public / "agents" / "example" / "config.example.yaml").write_text(
        "model:\n  provider: anthropic\nfallback_providers:\n  - provider: pkg-b\nauxiliary:\n  vision:\n    provider: pkg-a\n"
    )
    tracked = manifest(tmp_path / "tracked.json", **{"pkg-a": A, "pkg-b": A, "pkg-c": A})
    assert planned(public, [tracked], tracked, capsys) == (0, ["install pkg-a", "install pkg-b"], "")
    root = tmp_path / "root"
    root.mkdir()
    assert run_meta(public, ["--plugin-blocked", tracked, "--plugins-home", str(root)], capsys) == (
        0, ["example pkg-a", "example pkg-b"], "")


def test_a_private_package_is_never_compared_with_the_live_manifest_and_an_unneeded_one_is_not_read(trees, tmp_path: Path, capsys):
    public, overlay = trees
    (overlay / "agents" / "extra").mkdir()
    (overlay / "agents" / "extra" / "config.yaml").write_text(enabling("own-pkg"))
    tracked = manifest(tmp_path / "tracked.json", **{"pkg-a": A})
    private = manifest(tmp_path / "private.json", **{"own-pkg": B})
    assert planned(public, [tracked, private], str(tmp_path / "missing.json"), capsys) == (0, ["install own-pkg"], "")


def test_no_enabled_plugin_prints_nothing_and_a_bad_manifest_or_configuration_is_an_error(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    tracked = manifest(tmp_path / "tracked.json", **{"pkg-a": A})
    live = manifest(tmp_path / "live.json", **{"pkg-a": A})
    assert planned(public, [tracked], live, capsys) == (0, [], "")
    (public / "agents" / "example").mkdir()
    (public / "agents" / "example" / "config.example.yaml").write_text("plugins: [unclosed\n")
    code, lines, err = planned(public, [tracked], live, capsys)
    assert code == 1 and lines == [] and "agent config cannot be read" in err
    code, lines, err = planned(public, [str(tmp_path / "missing.json")], live, capsys)
    assert code == 1 and lines == [] and "plugin manifest cannot be read" in err
    (public / "agents" / "example" / "config.example.yaml").write_text(enabling("pkg-a"))
    code, lines, err = planned(public, [tracked], str(tmp_path / "missing.json"), capsys)
    assert code == 1 and lines == [] and "plugin manifest cannot be read" in err


def test_a_package_in_two_manifests_is_an_error(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    one = manifest(tmp_path / "one.json", **{"pkg-a": A})
    two = manifest(tmp_path / "two.json", **{"pkg-a": A})
    code, lines, err = planned(public, [one, two], one, capsys)
    assert code == 1 and lines == [] and "pkg-a is in two plugin manifests" in err


def test_blocked_names_the_agents_whose_enabled_package_is_not_in_place_at_its_pin(trees, tmp_path: Path, capsys):
    public, overlay = trees
    (public / "agents" / "example").mkdir()
    (public / "agents" / "example" / "config.example.yaml").write_text(enabling("pkg-a", "pkg-b", "pkg-c"))
    (public / "agents" / "default").mkdir()
    (public / "agents" / "default" / "config.example.yaml").write_text(enabling("pkg-b"))
    (overlay / "agents" / "extra").mkdir()
    (overlay / "agents" / "extra" / "config.yaml").write_text(enabling("pkg-c"))
    tracked = manifest(tmp_path / "tracked.json", **{"pkg-a": A, "pkg-b": A, "pkg-c": A})
    root = tmp_path / "root"
    plugins = root / "plugins"
    for name, revision in (("pkg-a", A), ("pkg-b", B)):
        package = plugins / name
        package.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(package)], check=True)
        (package / ".git" / "HEAD").write_text(revision + "\n")
    (plugins / ".install-metadata.json").write_text(json.dumps({
        "pkg-a": {"pinned": True, "revision": A, "source": "o/pkg-a"},
        "pkg-b": {"pinned": True, "revision": B, "source": "o/pkg-b"},
    }))
    blocked = ["--plugin-blocked", tracked, "--plugins-home", str(root)]
    # pkg-a is in place; pkg-b is installed at another commit; pkg-c is absent; default is not an agent of the root
    assert run_meta(public, blocked, capsys) == (0, ["example pkg-b", "example pkg-c", "extra pkg-c"], "")
    assert run_meta(public, [*blocked, "--assume", "pkg-b", "--assume", "pkg-c"], capsys) == (0, [], "")
    # a link is no install, and neither is a package behind a linked plugins directory
    moved = root / "plugins-real"
    plugins.rename(moved)
    plugins.symlink_to(moved)
    assert run_meta(public, blocked, capsys)[1] == ["example pkg-a", "example pkg-b", "example pkg-c", "extra pkg-c"]
    plugins.unlink()
    moved.rename(plugins)
    (plugins / "pkg-a").rename(plugins / "pkg-a-real")
    (plugins / "pkg-a").symlink_to(plugins / "pkg-a-real")
    assert "example pkg-a" in run_meta(public, blocked, capsys)[1]


def test_the_real_tables_name_every_agent_with_a_description_that_fits():
    errors: list[str] = []
    found = meta.read_agents(team.default_sources(), errors)
    assert errors == []
    public = yaml.safe_load((HERMES / "agents" / "ownership.yaml").read_text())["agents"]
    assert set(public) <= set(found)
    assert all(0 < len(a.description) <= meta.DESCRIPTION_MAX and a.title for a in found.values())


def test_the_script_runs_as_a_program(trees, tmp_path: Path):
    import subprocess

    public, overlay = trees
    home = tmp_path / "home"
    home.mkdir()
    env = {**os.environ, meta.source_tree.OVERLAY_ENV: str(overlay.parent)}
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "team-profile-meta.py"), "--hermes", str(public), "--home", str(home), "extra"],
        env=env, capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == f"wrote {home / 'profile.yaml'}"
