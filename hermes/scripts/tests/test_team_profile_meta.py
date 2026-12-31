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


def test_the_roster_line_fits_exactly_160_characters_and_never_more(tmp_path: Path):
    public = tmp_path / "hermes"
    # "Fits — " and "Long — " take 7 of the line's characters.
    fits, too_long = "x" * 153, "x" * 154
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


APP_EDITED = """\
display_name: 例の人
description: 編集された説明
description_auto: true
unknown_top: {nested: [1, two]}
ui_meta:
  hermes-bots:
    title: Edited
    hidden: true
  other-plugin:
    note: kept
_ui_meta_revisions:
  hermes-bots: 1
  other-plugin: 7
"""


def home_with(tmp_path: Path, text: str) -> tuple[Path, Path]:
    home = tmp_path / "home"
    home.mkdir()
    path = home / "profile.yaml"
    path.write_text(text, encoding="utf-8")
    return home, path


def stamp(path: Path) -> tuple[bytes, int, int]:
    info = path.stat()
    return path.read_bytes(), info.st_mtime_ns, info.st_ino


def names(home: Path) -> list[str]:
    return sorted(p.name for p in home.iterdir())


def test_an_absent_file_is_written_and_a_changed_row_reaches_it(tmp_path: Path):
    home = tmp_path / "home"
    home.mkdir()
    path = home / "profile.yaml"
    assert meta.write_profile(home, meta.Agent("Example", "Examples.")) == f"wrote {path}"
    assert path.read_text() == meta.profile_text(meta.Agent("Example", "Examples."))
    assert meta.write_profile(home, meta.Agent("Renamed", "Else.")) == f"updated {path}"
    assert yaml.safe_load(path.read_text()) == {
        "description": "Else.",
        "description_auto": False,
        "ui_meta": {"hermes-bots": {"title": "Renamed"}},
        "_ui_meta_revisions": {"hermes-bots": 1},
    }
    assert names(home) == ["profile.yaml"]


def test_an_update_keeps_every_other_key_its_order_and_the_mode(tmp_path: Path):
    home, path = home_with(tmp_path, APP_EDITED)
    path.chmod(0o640)
    long_description = "説明 " * 40 + "end"
    assert meta.write_profile(home, meta.Agent("例", long_description)) == f"updated {path}"
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    assert data == {
        "display_name": "例の人",
        "description": long_description,
        "description_auto": False,
        "unknown_top": {"nested": [1, "two"]},
        "ui_meta": {"hermes-bots": {"title": "例", "hidden": True}, "other-plugin": {"note": "kept"}},
        "_ui_meta_revisions": {"hermes-bots": 2, "other-plugin": 7},
    }
    assert list(data) == list(yaml.safe_load(APP_EDITED))
    assert list(data["ui_meta"]["hermes-bots"]) == ["title", "hidden"]
    assert "\\u" not in text and f"description: {long_description}\n" in text
    assert path.stat().st_mode & 0o777 == 0o640
    assert names(home) == ["profile.yaml"]


@pytest.mark.parametrize(("revisions", "after"), [
    ("", 1),
    ("_ui_meta_revisions: nonsense\n", 1),
    ("_ui_meta_revisions: {hermes-bots: true}\n", 1),
    ("_ui_meta_revisions: {hermes-bots: -3}\n", 1),
    ("_ui_meta_revisions: {hermes-bots: 41}\n", 42),
])
def test_a_changed_title_advances_the_revision_as_the_gateway_counts_it(tmp_path: Path, revisions: str, after: int):
    home, path = home_with(tmp_path, "description: D.\nui_meta: {hermes-bots: {title: Old}}\n" + revisions)
    meta.write_profile(home, meta.Agent("New", "D."))
    assert yaml.safe_load(path.read_text())["_ui_meta_revisions"] == {"hermes-bots": after}


def test_a_changed_description_alone_leaves_the_revision(tmp_path: Path):
    home, path = home_with(tmp_path, APP_EDITED)
    meta.write_profile(home, meta.Agent("Edited", "From the table."))
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["description"] == "From the table."
    assert data["_ui_meta_revisions"] == {"hermes-bots": 1, "other-plugin": 7}


@pytest.mark.parametrize("text", ["description: D.\n", "description: D.\nui_meta:\n", "ui_meta: {hermes-bots: }\n"])
def test_a_file_without_the_bots_block_gets_one(tmp_path: Path, text: str):
    home, path = home_with(tmp_path, text)
    assert meta.write_profile(home, meta.Agent("Example", "D.")) == f"updated {path}"
    assert yaml.safe_load(path.read_text())["ui_meta"] == {"hermes-bots": {"title": "Example"}}


def test_an_up_to_date_file_is_not_touched(tmp_path: Path):
    text = "# as the app left it\nui_meta: {hermes-bots: {title: Example, hidden: true}}\ndescription_auto: false\ndescription: Examples.\n"
    home, path = home_with(tmp_path, text)
    os.utime(path, ns=(1_000_000_000, 1_000_000_000))
    before = stamp(path)
    for dry_run in (False, True):
        assert meta.write_profile(home, meta.Agent("Example", "Examples."), dry_run) == f"kept {path} (up to date)"
    assert stamp(path) == before and names(home) == ["profile.yaml"]


def test_a_dry_run_names_an_update_and_writes_nothing(tmp_path: Path):
    home, path = home_with(tmp_path, APP_EDITED)
    before = stamp(path)
    assert meta.write_profile(home, meta.Agent("Example", "Examples."), dry_run=True) == f"would update {path}"
    assert stamp(path) == before and names(home) == ["profile.yaml"]


@pytest.mark.parametrize("text", [
    "ui_meta: [unclosed\n",
    "",
    "- a list\n",
    "just text\n",
    "description: one\ndescription: two\n",
    "created: 2026-13-45\n",
    "ui_meta: a string\n",
    "ui_meta: {hermes-bots: 7}\n",
])
def test_a_file_that_cannot_be_taken_as_a_mapping_is_an_error_and_stays(tmp_path: Path, text: str):
    home, path = home_with(tmp_path, text)
    before = stamp(path)
    for run_it in (meta.write_profile, meta.check_profile):
        with pytest.raises(meta.ProfileMetaError) as caught:
            run_it(home, meta.Agent("Example", "Examples."))
        assert str(path) in str(caught.value) and "\n" not in str(caught.value)
    assert stamp(path) == before and names(home) == ["profile.yaml"]


def test_a_directory_where_the_file_belongs_is_an_error(tmp_path: Path):
    home = tmp_path / "home"
    (home / "profile.yaml").mkdir(parents=True)
    with pytest.raises(meta.ProfileMetaError, match="profile.yaml"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert names(home) == ["profile.yaml"]


def test_a_failed_replacement_leaves_the_file_and_no_temporary(tmp_path: Path, monkeypatch):
    home, path = home_with(tmp_path, APP_EDITED)
    before = stamp(path)

    def refuse(source, destination):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(meta.os, "replace", refuse)
    with pytest.raises(meta.ProfileMetaError, match="cannot write"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert stamp(path) == before and names(home) == ["profile.yaml"]


def test_a_link_that_appears_between_the_read_and_the_write_is_refused(tmp_path: Path, monkeypatch):
    home, path = home_with(tmp_path, APP_EDITED)
    elsewhere = tmp_path / "elsewhere.yaml"
    elsewhere.write_text("kept: true\n")
    dump = meta.yaml.safe_dump

    def swap(data, **kwargs):
        path.unlink()
        path.symlink_to(elsewhere)
        return dump(data, **kwargs)

    monkeypatch.setattr(meta.yaml, "safe_dump", swap)
    with pytest.raises(meta.ProfileMetaError, match="is a link"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert elsewhere.read_text() == "kept: true\n"
    assert path.is_symlink() and names(home) == ["profile.yaml"]


def test_a_link_that_appears_before_the_read_is_not_read_through(tmp_path: Path, monkeypatch):
    home, path = home_with(tmp_path, APP_EDITED)
    elsewhere = tmp_path / "elsewhere.yaml"
    elsewhere.write_text("kept: true\n")
    opened = meta.os.open

    def swap(target, *args, **kwargs):
        if Path(target) == path and not path.is_symlink():
            path.unlink()
            path.symlink_to(elsewhere)
        return opened(target, *args, **kwargs)

    monkeypatch.setattr(meta.os, "open", swap)
    with pytest.raises(meta.ProfileMetaError, match="is a link"):
        meta.write_profile(home, meta.Agent("Example", "Examples."))
    assert elsewhere.read_text() == "kept: true\n"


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


def test_a_file_that_appears_while_writing_is_updated_not_overwritten(tmp_path: Path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()

    def lost_race(source, destination):
        Path(destination).write_text("theirs: true\n")
        raise FileExistsError(destination)

    monkeypatch.setattr(meta.os, "link", lost_race)
    assert meta.write_profile(home, meta.Agent("Example", "Examples.")) == f"updated {home / 'profile.yaml'}"
    data = yaml.safe_load((home / "profile.yaml").read_text())
    assert data["theirs"] is True and data["description"] == "Examples."
    assert names(home) == ["profile.yaml"]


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


def test_a_file_that_cannot_be_parsed_fails_its_agent_only(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    root = tmp_path / "root"
    for name in ("example", "other"):
        (root / "profiles" / name).mkdir(parents=True)
    broken = root / "profiles" / "example" / "profile.yaml"
    broken.write_text("ui_meta: [unclosed\n")
    assert meta.main(["--hermes", str(public), "--root", str(root), "example", "other"]) == 1
    out, err = capsys.readouterr()
    assert f"cannot parse {broken}" in err and len(err.splitlines()) == 1
    assert out.splitlines() == [f"wrote {root / 'profiles' / 'other' / 'profile.yaml'}"]
    assert broken.read_text() == "ui_meta: [unclosed\n"


def test_check_names_the_homes_that_differ_or_have_no_file_and_writes_nothing(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    root = tmp_path / "root"
    homes = {name: meta.home_of(root, name) for name in ("example", "other", "default", "extra")}
    for home in homes.values():
        home.mkdir(parents=True, exist_ok=True)
    check = ["--root", str(root), "--check"]

    code, lines, err = run_meta(public, check, capsys)
    assert (code, err) == (1, "")
    assert lines == [f"missing {home / 'profile.yaml'}" for home in homes.values()]
    assert [path for path in root.rglob("*") if path.is_file()] == []

    assert run_meta(public, ["--root", str(root)], capsys)[0] == 0
    assert run_meta(public, check, capsys) == (0, [], "")

    renamed, described, both = (homes[name] / "profile.yaml" for name in ("example", "other", "default"))
    renamed.write_text(renamed.read_text().replace('title: "Example"', "title: Renamed"))
    described.write_text(described.read_text().replace("Other things.", "Something else."))
    both.write_text("unrelated: true\n")
    (homes["extra"] / "profile.yaml").unlink()
    before = [stamp(path) for path in (renamed, described, both)]
    code, lines, err = run_meta(public, check, capsys)
    assert (code, err) == (1, "")
    assert lines == [
        f"differs {renamed} (title)",
        f"differs {described} (description)",
        f"differs {both} (title, description)",
        f"missing {homes['extra'] / 'profile.yaml'}",
    ]
    assert [stamp(path) for path in (renamed, described, both)] == before
    assert not (homes["extra"] / "profile.yaml").exists()


def test_check_takes_one_home_and_reports_a_link_or_a_broken_file_as_an_error(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    home = tmp_path / "home"
    home.mkdir()
    path = home / "profile.yaml"
    check = ["--home", str(home), "--check", "example"]
    assert run_meta(public, check, capsys) == (1, [f"missing {path}"], "")
    path.symlink_to(tmp_path / "nowhere.yaml")
    code, lines, err = run_meta(public, check, capsys)
    assert code == 1 and lines == [] and "is a link" in err
    path.unlink()
    path.write_text("- a list\n")
    code, lines, err = run_meta(public, check, capsys)
    assert code == 1 and lines == [] and "is not a YAML mapping" in err


@pytest.mark.parametrize("argv", [["--root", "root", "--check", "--dry-run"], ["--list", "--check"]])
def test_check_goes_with_a_home_or_a_root_and_no_dry_run(trees, capsys, argv: list[str]):
    with pytest.raises(SystemExit) as caught:
        meta.main(argv)
    assert caught.value.code == 2 and "--check" in capsys.readouterr().err


def test_a_domain_that_does_not_fit_fails_the_run_before_anything_is_written(trees, tmp_path: Path, capsys):
    public, _overlay = trees
    write_table(public, {"agents": {"long": {"title": "Long", "domain": "x" * 161}}})
    home = tmp_path / "home"
    home.mkdir()
    assert meta.main(["--hermes", str(public), "--home", str(home), "long"]) == 1
    assert "168 characters" in capsys.readouterr().err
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


def test_the_real_tables_name_every_agent_with_a_roster_line_that_fits():
    errors: list[str] = []
    found = meta.read_agents(team.default_sources(), errors)
    assert errors == []
    public = yaml.safe_load((HERMES / "agents" / "ownership.yaml").read_text())["agents"]
    assert set(public) <= set(found)
    assert all(a.title and a.description and len(f"{a.title} — {a.description}") <= meta.ROSTER_LINE_MAX for a in found.values())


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
