"""team_state_apply.py and ``team-state-migrate.py --apply / --reconcile``: carry the reviewed state, then reconcile.

Fixtures reuse the helpers of ``test_team_state.py`` (fixture maps and tables under ``tmp_path``, neutral names:
``lead`` is a divided old home, ``writer`` an ordinary one, ``teller`` an agent only the overlay knows).
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


helpers = load("hermes_test_team_state_helpers", "tests/test_team_state.py")
cli = helpers.cli
state = helpers.state
applying = sys.modules["hermes_team_state_apply"]
team = state.team
yaml = state.yaml
build_sources, make_home, put, snapshot, write_data = helpers.build_sources, helpers.make_home, helpers.put, helpers.snapshot, helpers.write_data

DELIMITER = "\n§\n"
SECRET = "needle-text-of-a-private-memory"
LEAD_ENTRIES = ["lead alpha", "lead beta", "shared entry", f"dropped entry {SECRET}"]
OWNERS = {
    ("lead", "lead alpha"): "lead",
    ("lead", "lead beta"): "writer",
    ("lead", "shared entry"): "teller",
    ("lead", f"dropped entry {SECRET}"): "drop",
    ("lead", "# alpha"): "writer",
}
# What each new MEMORY.md holds after the run: the owner's entries, source homes by name, then file order.
EXPECTED_MEMORY = {
    "lead": ["lead alpha"],
    "writer": ["lead beta", "writer one", "shared entry"],
    "teller": ["shared entry"],
}


class World(NamedTuple):
    old: Path
    work: Path
    new: Path
    sources: object


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> World:
    """Old homes ``lead`` and ``writer``, new homes for ``lead``, ``writer`` and ``teller`` (made as the
    installers would), and a dry run whose review file has every owner filled in."""
    previous = os.umask(0o022)
    sources = build_sources(tmp_path)
    monkeypatch.setattr(team, "default_sources", lambda: sources)
    old, new, work = tmp_path / "old", tmp_path / "new", tmp_path / "work"
    make_home(old, "lead", {
        "memories/MEMORY.md": DELIMITER.join(LEAD_ENTRIES),
        "memories/USER.md": "the person",
        "skills/learned/alpha/SKILL.md": "# alpha",
        "skills/learned/alpha/references/r.md": "ref",
        "records/a.json": "{}",
        "web3-wallet/ledger.jsonl": json.dumps({"quote": "q", "outcome": "unknown"}) + "\n",
        "plans/p.md": "plan of lead",
        "pets/rex/sprite": "pixels",
        "pets/.thumbs/t.png": "thumb",
        "sessions/s1": "stays",
        "memories/MEMORY.md.lock": "",
    })
    make_home(old, "writer", {
        "memories/MEMORY.md": "writer one\n§\nshared entry",
        "plans/w.md": "plan of writer",
        "skills/learned/cat/note/SKILL.md": "# note",
    })
    for agent in ("lead", "writer", "teller"):
        (new / "profiles" / agent).mkdir(parents=True)
    made = World(old, work, new, sources)
    review(made)
    yield made
    os.umask(previous)


def review(world: World, edits: dict | None = None) -> None:
    """Run the dry run and fill in the review file: the owners of ``OWNERS`` (and ``edits``), as a person would."""
    result = state.dry_run(world.old, world.work, world.new, world.sources)
    assert result.errors == [], result.errors
    state.write_outputs(world.work, result)
    path = world.work / "review.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    owners = {**OWNERS, **(edits or {})}
    for kind in ("memories", "skills"):
        for item in data[kind]:
            if (item["from"], item["preview"]) in owners:
                item["owner"] = owners[(item["from"], item["preview"])]
    path.write_text(state.review_text(data), encoding="utf-8")


def apply(world: World, dest: Path | None = None):
    return applying.apply(world.old, world.work, dest or world.new, world.sources)


def reconcile(world: World):
    return applying.reconcile_only(world.old, world.work, world.new, world.sources)


def entries_of(path: Path) -> list[str]:
    return state.memory_entries(path.read_bytes())


def home(world: World, agent: str) -> Path:
    return world.new / "profiles" / agent


def refused(world: World, *fragments: str, before=None) -> list[str]:
    """Apply must refuse with an error naming each fragment, and leave ``--to`` exactly as it was."""
    before = snapshot(world.new) if before is None else before
    outcome = apply(world)
    assert outcome.report is None and outcome.errors, "the run did not refuse"
    for fragment in fragments:
        assert any(fragment in error for error in outcome.errors), (fragment, outcome.errors)
    assert snapshot(world.new) == before
    return outcome.errors


# --- the run -----------------------------------------------------------------------------------------


def test_the_run_carries_every_rule_into_the_new_homes(world: World):
    outcome = apply(world)
    assert outcome.errors == [] and outcome.ok, outcome.report
    for agent, expected in EXPECTED_MEMORY.items():
        raw = (home(world, agent) / "memories" / "MEMORY.md").read_bytes()
        assert raw == DELIMITER.join(expected).encode("utf-8"), agent
    everywhere = "\n".join(path.read_text() for path in world.new.rglob("MEMORY.md"))
    assert "dropped entry" not in everywhere
    for agent in ("lead", "writer", "teller"):
        assert (home(world, agent) / "memories" / "USER.md").read_text() == "the person"
    assert (home(world, "writer") / "skills/learned/alpha/SKILL.md").read_text() == "# alpha"
    assert (home(world, "writer") / "skills/learned/alpha/references/r.md").read_text() == "ref"
    assert (home(world, "writer") / "skills/learned/cat/note/SKILL.md").read_text() == "# note"
    assert not (home(world, "lead") / "skills").exists()
    assert (home(world, "teller") / "records/a.json").read_text() == "{}"
    assert (home(world, "teller") / "web3-wallet/ledger.jsonl").is_file()
    assert (home(world, "lead") / "plans/p.md").read_text() == "plan of lead"
    assert (home(world, "lead") / "pets/rex/sprite").read_text() == "pixels"
    assert (home(world, "writer") / "plans/w.md").read_text() == "plan of writer"
    assert not (home(world, "lead") / "pets/.thumbs").exists() and not (home(world, "lead") / "sessions").exists()
    assert not list(world.new.rglob("*.lock"))
    assert outcome.report["plan"]["create"] > 0 and outcome.report["plan"]["append"] == 0


def test_a_second_run_writes_nothing(world: World):
    assert apply(world).ok
    before = snapshot(world.new)
    again = apply(world)
    assert again.ok and again.report["plan"]["create"] == 0 and again.report["plan"]["append"] == 0
    assert again.report["plan"]["skip"] == again.report["plan"]["steps"]
    assert snapshot(world.new) == before


def test_files_keep_their_bytes_modes_and_times_and_new_memory_files_follow_the_umask(world: World):
    source = world.old / "lead" / "plans" / "p.md"
    source.chmod(0o640)
    os.utime(source, ns=(1_000_000_000, 2_000_000_000))
    (world.old / "lead" / "plans" / "run.sh").write_text("#!/bin/sh\n")
    (world.old / "lead" / "plans" / "run.sh").chmod(0o755)
    review(world)
    assert apply(world).ok
    copied = home(world, "lead") / "plans" / "p.md"
    assert copied.stat().st_mode & 0o777 == 0o640 and copied.stat().st_mtime_ns == 2_000_000_000
    assert (home(world, "lead") / "plans" / "run.sh").stat().st_mode & 0o777 == 0o755
    assert (home(world, "teller") / "memories" / "MEMORY.md").stat().st_mode & 0o777 == 0o644


def test_the_memory_file_is_in_the_runtimes_own_format(world: World):
    store = pytest.importorskip("tools.memory_tool_store", reason="needs the Hermes runtime").MemoryStore
    assert pytest.importorskip("tools.memory_tool_store").ENTRY_DELIMITER == state.MEMORY_DELIMITER
    assert apply(world).ok
    for agent, expected in EXPECTED_MEMORY.items():
        path = home(world, agent) / "memories" / "MEMORY.md"
        assert store._read_file(path) == expected
    store._write_file(world.new / "runtime-written.md", EXPECTED_MEMORY["writer"])
    assert (world.new / "runtime-written.md").read_bytes() == (home(world, "writer") / "memories" / "MEMORY.md").read_bytes()


def test_entries_are_appended_to_a_memory_file_that_already_holds_others(world: World):
    existing = put(home(world, "writer"), "memories/MEMORY.md", "existing one\n§\nwriter one")
    existing.chmod(0o600)
    outcome = apply(world)
    assert outcome.ok and outcome.report["plan"]["append"] == 1
    assert entries_of(existing) == ["existing one", "writer one", "lead beta", "shared entry"]
    assert existing.stat().st_mode & 0o777 == 0o600
    assert not [path for path in (home(world, "writer") / "memories").iterdir() if path.name != "MEMORY.md" and path.name != "USER.md"]


def test_the_memories_directory_is_made_in_an_existing_home(world: World):
    assert not (home(world, "teller") / "memories").exists()
    assert apply(world).ok and (home(world, "teller") / "memories" / "MEMORY.md").is_file()


def test_a_link_inside_a_skill_is_recreated_as_a_link_and_never_followed(world: World, tmp_path: Path):
    skill = world.old / "lead" / "skills" / "learned" / "alpha"
    (skill / "shortcut").symlink_to("references/missing-target")
    (skill / "outside").symlink_to(tmp_path / "never-read")
    (skill / "run.sh").write_text("#!/bin/sh\n")
    (skill / "run.sh").chmod(0o750)
    review(world)
    assert apply(world).ok
    target = home(world, "writer") / "skills/learned/alpha"
    assert (target / "shortcut").is_symlink() and os.readlink(target / "shortcut") == "references/missing-target"
    assert os.readlink(target / "outside") == str(tmp_path / "never-read")
    assert (target / "run.sh").stat().st_mode & 0o777 == 0o750
    before = snapshot(world.new)
    assert apply(world).report["plan"]["create"] == 0 and snapshot(world.new) == before


def test_a_seed_file_that_is_empty_is_filled_and_an_identical_one_is_left(world: World):
    empty = put(home(world, "writer"), "memories/USER.md", "")
    same = put(home(world, "lead"), "memories/USER.md", "the person")
    os.utime(same, ns=(5, 5))
    assert apply(world).ok
    assert empty.read_text() == "the person" and same.stat().st_mtime_ns == 5


def test_an_agent_without_a_home_is_skipped_for_the_seed_and_listed(world: World):
    write_data(world.sources.hermes / "agents" / "ownership.yaml", {"agents": {"lead": {}, "writer": {}, "default": {}, "idle": {}}})
    review(world)
    outcome = apply(world)
    assert outcome.ok and outcome.report["skipped_agents"] == ["idle"]
    assert not (world.new / "profiles" / "idle").exists()


def test_a_seed_with_no_home_to_seed_is_a_refusal(tmp_path: Path, monkeypatch):
    sources = build_sources(tmp_path)
    monkeypatch.setattr(team, "default_sources", lambda: sources)
    make_home(tmp_path / "old", "lead", {"memories/USER.md": "the person"})
    (tmp_path / "new").mkdir()
    made = World(tmp_path / "old", tmp_path / "work", tmp_path / "new", sources)
    review(made)
    refused(made, "no agent home exists under --to to seed")


# --- refusals: nothing is written --------------------------------------------------------------------


def test_a_missing_review_file_is_a_refusal(world: World):
    (world.work / "review.yaml").unlink()
    refused(world, "the review file is missing", "run the dry run again and review")


def test_the_review_file_must_match_the_old_homes(world: World):
    put(world.old / "lead", "memories/MEMORY.md", DELIMITER.join([*LEAD_ENTRIES, "brand new entry"]))
    errors = refused(world, "1 memories in the old homes but not in the review file", "run the dry run again and review")
    assert not any("brand new entry" in error for error in errors)


def test_an_entry_the_old_homes_no_longer_have_is_a_refusal(world: World):
    put(world.old / "writer", "memories/MEMORY.md", "writer one")
    refused(world, "1 memories in the review file but no longer in the old homes")


def test_a_skill_changed_since_the_review_is_a_refusal(world: World):
    put(world.old / "lead", "skills/learned/alpha/SKILL.md", "# alpha, edited")
    refused(world, "1 skills changed since the review")


def test_a_review_line_without_an_owner_is_a_refusal(world: World):
    review(world, {("lead", "lead alpha"): None})
    refused(world, "1 memories without an owner")


def test_a_store_that_needs_review_is_a_refusal(world: World, tmp_path: Path, monkeypatch):
    bare = build_sources(tmp_path / "bare", overlay=False)
    monkeypatch.setattr(team, "default_sources", lambda: bare)
    made = World(world.old, world.work, world.new, bare)
    (world.work / "review.yaml").unlink()
    review(made, {("lead", "shared entry"): "writer"})
    refused(made, "store records in lead needs review", "private overlay")


def test_a_home_that_is_no_agent_of_the_team_is_a_refusal(world: World):
    make_home(world.old, "stranger", {"plans/x.md": "x"})
    review(world)
    refused(world, "store own-work in stranger needs review", "the home is not an agent of the team")


def test_an_incomplete_scan_is_a_refusal(world: World):
    memory = world.old / "writer" / "memories" / "MEMORY.md"
    memory.chmod(0)
    try:
        refused(world, "the old home writer could not be scanned completely")
    finally:
        memory.chmod(0o600)


def test_a_new_home_that_a_write_needs_must_exist(world: World):
    os.rmdir(home(world, "teller"))
    refused(world, f"the new home of teller does not exist: {home(world, 'teller')}")


def test_a_new_home_that_is_a_link_is_not_used(world: World, tmp_path: Path):
    os.rmdir(home(world, "teller"))
    (tmp_path / "elsewhere").mkdir()
    home(world, "teller").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    before = snapshot(tmp_path / "elsewhere")
    refused(world, "the new home of teller does not exist")
    assert snapshot(tmp_path / "elsewhere") == before


def test_to_and_from_may_not_lie_inside_one_another(world: World):
    inner = world.old / "newroot"
    inner.mkdir()
    assert any("lie inside one another" in e for e in apply(world, dest=inner).errors)
    outer = World(world.new / "oldhomes", world.work, world.new, world.sources)
    shutil.copytree(world.old, outer.old)
    assert any("lie inside one another" in e for e in apply(outer).errors)


def test_the_work_rules_hold_for_a_run_too(world: World, tmp_path: Path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    outcome = applying.apply(world.old, tmp_path / "repo" / "work", world.new, world.sources)
    assert any("Git work tree" in e for e in outcome.errors)
    inside = applying.apply(world.old, world.new / "work", world.new, world.sources)
    assert any("--work is inside --to" in e for e in inside.errors)
    linked = world.work / "reconcile.json"
    linked.symlink_to(tmp_path / "elsewhere.json")
    assert any("reconcile.json is not a regular file" in e for e in apply(world).errors)
    assert not (tmp_path / "elsewhere.json").exists()


# --- conflicts ---------------------------------------------------------------------------------------


def test_a_differing_file_at_the_destination_is_a_conflict_and_nothing_is_written(world: World):
    mine = put(home(world, "lead"), "plans/p.md", "something else entirely")
    errors = refused(world, f"conflict: {mine}")
    assert mine.read_text() == "something else entirely"
    assert not any("plan of lead" in error for error in errors)


def test_every_conflict_is_listed_with_its_path(world: World):
    put(home(world, "lead"), "plans/p.md", "x")
    put(home(world, "writer"), "plans/w.md", "y")
    put(home(world, "writer"), "memories/USER.md", "someone else")
    outcome = apply(world)
    listed = sorted(error for error in outcome.errors if error.startswith("conflict: "))
    assert [error.split(" (")[0] for error in listed] == sorted(
        f"conflict: {home(world, agent) / rel}" for agent, rel in (("lead", "plans/p.md"), ("writer", "plans/w.md"), ("writer", "memories/USER.md"))
    )


def test_a_link_at_the_destination_or_among_its_parents_is_a_conflict(world: World, tmp_path: Path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (home(world, "lead") / "plans").symlink_to(elsewhere, target_is_directory=True)
    (home(world, "writer") / "plans").mkdir()
    (home(world, "writer") / "plans" / "w.md").symlink_to(elsewhere / "w.md")
    before = snapshot(tmp_path / "elsewhere")
    refused(world, f"conflict: {home(world, 'lead') / 'plans/p.md'}", f"conflict: {home(world, 'writer') / 'plans/w.md'}")
    assert snapshot(tmp_path / "elsewhere") == before and not (elsewhere / "w.md").exists()


def test_a_skill_directory_with_a_differing_or_extra_file_is_a_conflict(world: World):
    skill = home(world, "writer") / "skills/learned/alpha"
    put(skill, "SKILL.md", "# alpha")
    put(skill, "references/r.md", "ref")
    put(skill, "extra.md", "not in the skill")
    refused(world, f"conflict: {skill / 'extra.md'}")
    (skill / "extra.md").unlink()
    put(skill, "references/r.md", "different")
    refused(world, f"conflict: {skill / 'references/r.md'}")


def test_an_identical_skill_directory_is_left_as_it_is(world: World):
    skill = home(world, "writer") / "skills/learned/alpha"
    put(skill, "SKILL.md", "# alpha")
    put(skill, "references/r.md", "ref")
    outcome = apply(world)
    assert outcome.ok and (skill / "SKILL.md").read_text() == "# alpha"


def test_a_memory_file_that_cannot_be_read_is_a_conflict(world: World):
    broken = put(home(world, "writer"), "memories/MEMORY.md", b"\xff\xfe\x00broken")
    refused(world, f"conflict: {broken}")
    assert broken.read_bytes() == b"\xff\xfe\x00broken"


def test_a_memory_file_that_is_a_link_is_a_conflict(world: World, tmp_path: Path):
    (home(world, "writer") / "memories").mkdir()
    (home(world, "writer") / "memories" / "MEMORY.md").symlink_to(tmp_path / "elsewhere.md")
    refused(world, f"conflict: {home(world, 'writer') / 'memories/MEMORY.md'}")
    assert not (tmp_path / "elsewhere.md").exists()


# --- what a run leaves alone ---------------------------------------------------------------------------


def test_nothing_is_written_outside_to_and_work_and_the_old_homes_are_untouched(world: World, tmp_path: Path):
    def outside() -> dict:
        return {key: value for key, value in snapshot(tmp_path).items() if not key.startswith(("new", "work"))}

    before = outside()
    assert apply(world).ok
    assert outside() == before and snapshot(world.old) == {key.removeprefix("old/"): value for key, value in before.items() if key.startswith("old/")}


# --- reconcile ----------------------------------------------------------------------------------------


def test_a_reconcile_after_the_run_matches_and_writes_only_its_report(world: World, capsys):
    assert apply(world).ok
    old_before, new_before = snapshot(world.old), snapshot(world.new)
    work_before = snapshot(world.work)
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--reconcile"]) == 0
    out = capsys.readouterr().out
    assert "reconciles: yes" in out and str(world.work / "reconcile.json") in out
    assert SECRET not in out and "lead alpha" not in out and "the person" not in out
    assert snapshot(world.old) == old_before and snapshot(world.new) == new_before
    after = snapshot(world.work)
    assert set(after) - set(work_before) == {"reconcile.json"}
    assert {key: after[key] for key in work_before} == work_before
    report = json.loads((world.work / "reconcile.json").read_text())
    assert report["ok"] is True and report["plan"] is None and all(row["match"] for row in report["stores"])
    assert {row["store"] for row in report["stores"]} == {"profile", "records", "own-work", "learned"}
    assert sorted(report["user_profiles"]) == ["lead", "teller", "writer"]


def test_a_reconcile_finds_a_tampered_file(world: World, capsys):
    assert apply(world).ok
    put(home(world, "lead"), "plans/p.md", "tampered text")
    (home(world, "teller") / "records/a.json").unlink()
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--reconcile"]) == 3
    assert "reconciles: NO" in capsys.readouterr().out
    report = json.loads((world.work / "reconcile.json").read_text())
    rows = {(row["store"], row["agent"]): row for row in report["stores"]}
    assert rows[("own-work", "lead")]["match"] is False and rows[("own-work", "lead")]["mismatched"] == ["plans/p.md"]
    assert rows[("records", "teller")]["missing"] == ["records/a.json"]
    assert rows[("own-work", "writer")]["match"] is True
    assert rows[("own-work", "lead")]["source"]["sha256"] != rows[("own-work", "lead")]["destination"]["sha256"]


def test_a_reconcile_finds_a_missing_and_a_misplaced_memory_entry(world: World):
    assert apply(world).ok
    put(home(world, "writer"), "memories/MEMORY.md", DELIMITER.join(["lead beta", "writer one"]))
    teller = home(world, "teller") / "memories" / "MEMORY.md"
    put(home(world, "teller"), "memories/MEMORY.md", DELIMITER.join(["shared entry", "writer one"]))
    outcome = reconcile(world)
    assert not outcome.ok
    ids = {text: state._item_id(text) for text in ("shared entry", "writer one")}
    memories = outcome.report["memories"]
    assert memories["writer"]["missing"] == [ids["shared entry"]] and memories["writer"]["misplaced"] == []
    assert memories["teller"]["misplaced"] == [ids["writer one"]] and memories["teller"]["missing"] == []
    assert teller.is_file() and "writer one" not in json.dumps(outcome.report)


def test_a_reconcile_without_a_new_home_reports_it_instead_of_refusing(world: World):
    assert apply(world).ok
    shutil.rmtree(home(world, "writer"))
    outcome = reconcile(world)
    assert outcome.errors == [] and not outcome.ok and outcome.report["missing_homes"] == ["writer"]


def test_character_limits_are_read_from_the_new_homes_config_and_only_warn(world: World):
    assert apply(world).ok
    put(home(world, "writer"), "config.yaml", json.dumps({"memory": {"memory_char_limit": 10, "user_char_limit": 3}}))
    put(home(world, "lead"), "config.yaml", "memory: [not, a, mapping")
    big = put(home(world, "teller"), "memories/MEMORY.md", DELIMITER.join(["shared entry", "x" * 2300]))
    outcome = reconcile(world)
    memories = outcome.report["memories"]
    assert memories["writer"]["limit"] == 10 and memories["lead"]["limit"] == 2200 and memories["teller"]["limit"] == 2200
    warnings = outcome.report["warnings"]
    assert any(w.startswith("writer: MEMORY.md holds") and "limit of 10" in w for w in warnings)
    assert any(w.startswith("writer: USER.md holds") and "limit of 3" in w for w in warnings)
    assert any(w.startswith("teller: MEMORY.md holds") and "limit of 2200" in w for w in warnings)
    assert not any(w.startswith("lead:") and "holds" in w for w in warnings)
    assert any(w.startswith("lead: the character limits were not read from config.yaml") for w in warnings)
    assert memories["lead"]["limit_read"] is False and memories["writer"]["limit_read"] is True
    assert outcome.report["user_profiles"]["lead"]["limit"] == 1375
    assert big.is_file() and "x" * 50 not in json.dumps(outcome.report)


# --- the command --------------------------------------------------------------------------------------


def test_the_command_applies_prints_counts_and_exits_0(world: World, capsys):
    argv = ["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--apply"]
    assert cli.main(argv) == 0
    out = capsys.readouterr()
    assert "reconciles: yes" in out.out and out.err == ""
    assert "created" in out.out and str(world.work / "reconcile.json") in out.out
    assert SECRET not in out.out and "lead alpha" not in out.out and "the person" not in out.out
    assert json.loads((world.work / "reconcile.json").read_text())["ok"] is True
    before = snapshot(world.new)
    assert cli.main(argv) == 0 and snapshot(world.new) == before
    assert "0 created, 0 appended" in capsys.readouterr().out


def test_the_command_exits_1_on_a_refusal_and_writes_nothing(world: World, capsys):
    (world.work / "review.yaml").unlink()
    before = snapshot(world.new)
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--apply"]) == 1
    assert "team-state-migrate: the review file is missing" in capsys.readouterr().err
    assert snapshot(world.new) == before and not (world.work / "reconcile.json").exists()


def test_the_command_exits_3_when_the_new_homes_do_not_reconcile(world: World, capsys):
    argv = ["--from", str(world.old), "--work", str(world.work), "--to", str(world.new)]
    assert cli.main([*argv, "--apply"]) == 0
    put(home(world, "lead"), "plans/p.md", "tampered")
    assert cli.main([*argv, "--reconcile"]) == 3
    assert cli.main([*argv, "--apply"]) == 1
    assert "conflict: " in capsys.readouterr().err


def test_apply_and_reconcile_need_to_and_exclude_each_other(world: World, capsys):
    for flag in ("--apply", "--reconcile"):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--from", str(world.old), "--work", str(world.work), flag])
        assert exc.value.code == 2
    with pytest.raises(SystemExit) as exc:
        cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--apply", "--reconcile"])
    assert exc.value.code == 2


def test_the_dry_run_with_to_still_writes_nothing_under_to(world: World):
    before = snapshot(world.new)
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new)]) == 0
    assert snapshot(world.new) == before


def test_the_script_runs_the_apply_as_a_program(world: World, tmp_path: Path):
    env = {**os.environ, state.source_tree.OVERLAY_ENV: str(tmp_path / "no-overlay")}
    # the real public map and table, with the fixture homes named for real agents
    old, new, work = tmp_path / "real-old", tmp_path / "real-new", tmp_path / "real-work"
    make_home(old, "assistant", {"memories/MEMORY.md": "one", "memories/USER.md": "the person"})
    for agent in ("assistant", "writer", "marketer"):
        (new / "profiles" / agent).mkdir(parents=True)
    dry = subprocess.run(
        [sys.executable, str(SCRIPTS / "team-state-migrate.py"), "--from", str(old), "--work", str(work)],
        env=env, capture_output=True, text=True,
    )
    assert dry.returncode == 0, dry.stderr
    argv = [sys.executable, str(SCRIPTS / "team-state-migrate.py"), "--from", str(old), "--work", str(work), "--to", str(new), "--apply"]
    unreviewed = subprocess.run(argv, env=env, capture_output=True, text=True)
    assert unreviewed.returncode == 1 and "without an owner" in unreviewed.stderr
    (work / "review.yaml").write_text((work / "review.yaml").read_text().replace("owner: null", 'owner: "writer"'))
    done = subprocess.run(argv, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "reconciles: yes" in done.stdout and "the person" not in done.stdout
    assert (new / "profiles" / "writer" / "memories" / "MEMORY.md").read_text() == "one"
    assert (new / "profiles" / "marketer" / "memories" / "USER.md").read_text() == "the person"


# --- links between --to and a written path ------------------------------------------------------------


def test_a_link_at_profiles_is_a_refusal_and_nothing_is_written_through_it(world: World, tmp_path: Path):
    elsewhere = tmp_path / "elsewhere-profiles"
    os.rename(world.new / "profiles", elsewhere)
    (world.new / "profiles").symlink_to(elsewhere, target_is_directory=True)
    before = snapshot(elsewhere)
    errors = refused(world, "the new home of lead does not exist as a real directory (a link lies on its path)")
    assert sum("a link lies on its path" in error for error in errors) == 3 and snapshot(elsewhere) == before
    assert not reconcile(world).ok


def test_a_link_between_a_home_and_a_written_directory_is_a_conflict(world: World, tmp_path: Path):
    (tmp_path / "elsewhere").mkdir()
    (home(world, "writer") / "memories").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    refused(world, f"conflict: {home(world, 'writer') / 'memories/MEMORY.md'}")
    assert not list((tmp_path / "elsewhere").iterdir())


def test_to_is_resolved_once_so_a_link_given_as_to_is_followed_to_its_target(world: World, tmp_path: Path):
    alias = tmp_path / "alias-of-new"
    alias.symlink_to(world.new, target_is_directory=True)
    outcome = apply(world, dest=alias)
    assert outcome.ok and outcome.report["to"] == str(world.new)
    assert (home(world, "lead") / "plans/p.md").is_file()


def test_a_to_inside_a_git_work_tree_is_refused(world: World, tmp_path: Path):
    inside = tmp_path / "repo" / "new"
    inside.mkdir(parents=True)
    (tmp_path / "repo" / ".git").mkdir()
    assert any("--to is inside a Git work tree" in error for error in apply(world, dest=inside).errors)
    assert any("--to is inside a Git work tree" in error for error in applying.reconcile_only(world.old, world.work, inside, world.sources).errors)
    assert not list(inside.iterdir())


# --- the destinations are judged together -------------------------------------------------------------


def two_skills(world: World, lead_text: str, writer_text: str) -> None:
    put(world.old / "lead", "skills/learned/notes/SKILL.md", lead_text)
    put(world.old / "writer", "skills/learned/notes/SKILL.md", writer_text)
    review(world, {("lead", lead_text): "writer"})


def test_two_skills_of_one_name_with_different_content_for_one_agent_are_refused(world: World):
    two_skills(world, "# notes of lead", "# notes of writer")
    errors = refused(world, f"conflict: {home(world, 'writer') / 'skills/learned/notes/SKILL.md'} (two sources write different content here)")
    assert not any("notes of" in error for error in errors)


def test_two_skills_of_one_name_with_the_same_content_are_written_once(world: World, monkeypatch):
    two_skills(world, "# notes", "# notes")
    written: list[str] = []
    real = applying._write_want

    def spy(step):
        written.append(str(step.path))
        real(step)

    monkeypatch.setattr(applying, "_write_want", spy)
    outcome = apply(world)
    assert outcome.ok, outcome.report
    notes = home(world, "writer") / "skills/learned/notes/SKILL.md"
    assert written.count(str(notes)) == 1 and notes.read_text() == "# notes"
    before = snapshot(world.new)
    assert apply(world).report["plan"]["create"] == 0 and snapshot(world.new) == before


def test_skills_whose_names_differ_only_by_case_are_refused(world: World):
    put(world.old / "lead", "skills/learned/Notes/SKILL.md", "# upper")
    put(world.old / "writer", "skills/learned/notes/SKILL.md", "# lower")
    review(world, {("lead", "# upper"): "writer"})
    refused(world, "differs only by case from another path")


def test_shapes_that_cannot_share_a_volume_are_conflicts():
    assert applying._shape_conflicts({"a", "a/b", "c/d"}) == {"a": "a file and a directory share a path"}
    assert applying._shape_conflicts({"Notes/a.md", "notes/b.md"}) == {"notes": "differs only by case from another path"}
    assert applying._shape_conflicts({"plans/p.md", "plans/q.md"}) == {}
    assert applying._shape_conflicts({"café", "café"}) != {}


def test_namespace_coalesces_equal_writes_and_conflicts_on_the_rest(tmp_path: Path):
    def want(name: str, rel: str, text: str, link: bool = False):
        path = tmp_path / name
        if link:
            path.symlink_to(text)
        else:
            path.write_text(text)
        return applying.Want("store", "writer", rel, path, path.lstat(), tmp_path / "new" / "profiles" / "writer")

    new = tmp_path / "new"
    kept, conflicts = applying._namespace([want("a", "x/y", "same"), want("b", "x/y", "same")], set(), new)
    assert len(kept) == 1 and conflicts == []
    kept, conflicts = applying._namespace([want("c", "x/y", "one"), want("d", "x/y", "two")], set(), new)
    assert len(kept) == 1 and conflicts == [f"conflict: {new / 'profiles' / 'writer' / 'x/y'} (two sources write different content here)"]
    kept, conflicts = applying._namespace([want("e", "x/y", "link:t"), want("f", "x/y", "t", link=True)], set(), new)
    assert len(conflicts) == 1
    kept, conflicts = applying._namespace([want("g", "memories/MEMORY.md", "x")], {"writer"}, new)
    assert conflicts == [f"conflict: {new / 'profiles' / 'writer' / 'memories/MEMORY.md'} (memory entries are written here)"]
    kept, conflicts = applying._namespace([want("h", "p", "x"), want("i", "p/q", "y")], set(), new)
    assert conflicts == [f"conflict: {new / 'profiles' / 'writer' / 'p'} (a file and a directory share a path)"]


# --- reconcile finds what apply would have refused ----------------------------------------------------------


def test_a_reconcile_finds_an_extra_file_in_a_migrated_skill_directory(world: World, capsys):
    assert apply(world).ok
    put(home(world, "writer"), "skills/learned/alpha/extra.md", "not in the skill")
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--reconcile"]) == 3
    assert "1 unexpected files in skills" in capsys.readouterr().out
    rows = {(row["store"], row["agent"]): row for row in json.loads((world.work / "reconcile.json").read_text())["stores"]}
    assert rows[("learned", "writer")]["unexpected"] == ["skills/learned/alpha/extra.md"] and rows[("learned", "writer")]["match"] is False
    assert rows[("own-work", "lead")]["unexpected"] == []


def test_the_character_limits_are_read_through_a_linked_config(world: World, tmp_path: Path):
    assert apply(world).ok
    configs = tmp_path / "configs"
    put(configs, "writer.yaml", json.dumps({"memory": {"memory_char_limit": 10, "user_char_limit": 3}, "other": "never used"}))
    (home(world, "writer") / "config.yaml").symlink_to(configs / "writer.yaml")
    (home(world, "lead") / "config.yaml").symlink_to(configs / "missing.yaml")
    before = snapshot(configs)
    outcome = reconcile(world)
    memories = outcome.report["memories"]
    assert memories["writer"]["limit"] == 10 and memories["writer"]["limit_read"] is True
    assert outcome.report["user_profiles"]["writer"]["limit"] == 3
    assert memories["lead"]["limit"] == 2200 and memories["lead"]["limit_read"] is False
    assert any(w.startswith("lead: the character limits were not read from config.yaml (it is absent)") for w in outcome.report["warnings"])
    assert not any(w.startswith("writer: the character limits were not read") for w in outcome.report["warnings"])
    assert snapshot(configs) == before


def test_a_config_that_cannot_be_parsed_gives_the_defaults_and_says_so(world: World):
    assert apply(world).ok
    put(home(world, "writer"), "config.yaml", "memory: [unclosed")
    put(home(world, "lead"), "config.yaml", json.dumps({"memory": {"memory_char_limit": "many"}}))
    warnings = reconcile(world).report["warnings"]
    assert any(w.startswith("writer: the character limits were not read") and "cannot be read" in w for w in warnings)
    assert any(w.startswith("lead: the character limits were not read") and "not a number" in w for w in warnings)


# --- the report files ---------------------------------------------------------------------------------------


def test_a_failure_writing_the_report_after_the_writes_is_no_traceback(world: World, monkeypatch, capsys):
    def full(path, text):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(state, "_write_private", full)
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--apply"]) == 1
    err = capsys.readouterr().err
    assert "apply finished its writes (" in err and "created" in err and "could not write reconcile.json" in err and "No space left" in err
    assert "Traceback" not in err and (home(world, "lead") / "plans/p.md").is_file()


def test_a_failure_writing_the_report_of_a_reconcile_says_nothing_was_written_under_to(world: World, monkeypatch, capsys):
    assert apply(world).ok

    def denied(path, text):
        raise OSError(13, "Permission denied")

    monkeypatch.setattr(state, "_write_private", denied)
    assert cli.main(["--from", str(world.old), "--work", str(world.work), "--to", str(world.new), "--reconcile"]) == 1
    err = capsys.readouterr().err
    assert "could not write reconcile.json: " in err and "nothing was written under --to" in err and "apply finished" not in err


def test_a_work_directory_that_takes_no_file_is_refused_before_the_first_write(world: World):
    before = snapshot(world.new)
    world.work.chmod(0o500)
    try:
        errors = apply(world).errors
    finally:
        world.work.chmod(0o700)
    assert any("--work cannot be written" in e and "nothing was written under --to" in e for e in errors)
    assert snapshot(world.new) == before


def test_a_failure_writing_the_dry_runs_files_is_no_traceback(world: World, monkeypatch, capsys):
    def full(path, text):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(state, "_write_private", full)
    assert cli.main(["--from", str(world.old), "--work", str(world.work)]) == 1
    assert "could not write the review file and the report" in capsys.readouterr().err


# --- what the review authorizes ------------------------------------------------------------------------------


@pytest.mark.parametrize("run", [apply, reconcile])
def test_a_carried_store_that_changed_since_the_dry_run_is_a_refusal(world: World, run):
    put(world.old / "lead", "plans/p.md", "changed after the dry run")
    outcome = run(world)
    assert outcome.report is None
    assert "the store own-work in lead changed since the dry run" in outcome.errors and "run the dry run again" in outcome.errors


def test_a_store_that_appeared_since_the_dry_run_is_a_refusal(world: World):
    put(world.old / "writer", "pets/new-pet", "x")
    assert "the store own-work in writer changed since the dry run" in apply(world).errors


@pytest.mark.parametrize("run", [apply, reconcile])
def test_a_missing_report_is_a_refusal(world: World, run):
    (world.work / "report.json").unlink()
    assert any("report.json is missing" in e and "run the dry run again" in e for e in run(world).errors)


@pytest.mark.parametrize("run", [apply, reconcile])
def test_a_report_that_names_another_from_is_a_refusal(world: World, tmp_path: Path, run):
    path = world.work / "report.json"
    data = json.loads(path.read_text())
    data["from"] = str(tmp_path / "some-other-homes")
    path.write_text(json.dumps(data))
    assert any("report.json names another --from" in e for e in run(world).errors)


def test_a_seed_whose_source_file_is_missing_is_a_refusal_and_is_reported(world: World):
    (world.old / "lead" / "memories" / "USER.md").unlink()
    review(world)
    refused(world, "the seed store profile (from lead) has nothing to seed")
    outcome = reconcile(world)
    assert outcome.errors == [] and not outcome.ok and outcome.report["missing_seeds"] == ["profile (from lead)"]


# --- shared entry text ----------------------------------------------------------------------------------------


def test_an_entry_two_sources_share_is_not_misplaced_where_either_assigns_it(world: World):
    assert apply(world).ok
    outcome = reconcile(world)
    assert outcome.ok
    assert entries_of(home(world, "teller") / "memories/MEMORY.md") == ["shared entry"]
    assert "shared entry" in entries_of(home(world, "writer") / "memories/MEMORY.md")
    assert outcome.report["memories"]["teller"]["misplaced"] == [] and outcome.report["memories"]["writer"]["misplaced"] == []


def test_a_dropped_line_does_not_make_an_entry_misplaced_where_another_line_assigns_it(world: World):
    review(world, {("lead", "shared entry"): "drop"})
    assert apply(world).ok
    shared = state._item_id("shared entry")
    assert "shared entry" in entries_of(home(world, "writer") / "memories/MEMORY.md")
    assert not (home(world, "teller") / "memories/MEMORY.md").exists()
    clean = reconcile(world)
    assert clean.ok and clean.report["memories"]["writer"]["misplaced"] == []
    put(home(world, "teller"), "memories/MEMORY.md", "shared entry")
    outcome = reconcile(world)
    assert not outcome.ok and outcome.report["memories"]["teller"]["misplaced"] == [shared]
    assert outcome.report["memories"]["writer"]["misplaced"] == [] and outcome.report["memories"]["writer"]["missing"] == []
