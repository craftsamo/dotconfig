"""team_state.py and team-state-migrate.py: the state map, its overlay merge and the dry run over old homes.

Fixture maps and tables are written as JSON (a YAML subset) under ``tmp_path``; the real public map is
only loaded and checked as it is. Agent and file names in fixtures are neutral.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import shutil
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


cli = load("hermes_team_state_migrate", "team-state-migrate.py")
state = sys.modules["hermes_team_state"]
team = state.team
yaml = state.yaml

PUBLIC_TABLE = {"agents": {"lead": {}, "writer": {}, "default": {}}}
OVERLAY_TABLE = {"agents": {"teller": {}}}
PUBLIC_MAP = {
    "divided": ["lead"],
    "stores": {
        "memories": {"paths": ["memories/MEMORY.md"], "rule": "split"},
        "profile": {"paths": ["memories/USER.md"], "rule": "seed", "from": "lead"},
        "learned": {"paths": ["skills/learned"], "rule": "split"},
        "records": {"paths": ["web3-wallet/ledger.jsonl", "records"], "rule": "copy", "from": "lead", "to": "overlay"},
        "wallet-quotes": {"paths": ["web3-wallet/quotes"], "rule": "keep", "reason": "made again"},
        "locks": {"paths": ["memories/*.lock"], "rule": "keep", "reason": "locks"},
        "managed": {"paths": ["config.yaml", "skills/*"], "rule": "keep", "reason": "installed"},
        "credentials": {"paths": ["auth.json*", "vault"], "rule": "keep", "reason": "set up again"},
        "sessions": {"paths": ["sessions", "state.db*", "specialist-sessions", "resident-sessions"], "rule": "keep", "reason": "stay"},
        "runtime-state": {"paths": ["home", "state", "projects.db*"], "rule": "keep", "reason": "stays"},
        "caches": {"paths": ["*_cache.json*", "pets/.thumbs"], "rule": "keep", "reason": "rebuilt"},
        "own-work": {"paths": ["plans", "pets"], "rule": "carry"},
    },
    "remake": [{"what": "a rule", "by": "overlay"}, {"what": "pairing", "by": "all"}],
}
OVERLAY_MAP = {
    "stores": {"records": {"to": "teller"}},
    "remake": [{"what": "a rule", "by": "teller"}],
}
SECRET = "needle-text-of-a-private-memory"


def write_data(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def put(root: Path, rel: str, content: str | bytes = "x") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return path


def build_sources(base: Path, public_map=PUBLIC_MAP, overlay_map=OVERLAY_MAP, overlay: bool = True):
    """``Sources`` of a fixture public tree and, when asked, an overlay with its own table and map."""
    public, private = base / "public" / "hermes", base / "overlay" / "hermes"
    write_data(public / "agents" / "ownership.yaml", PUBLIC_TABLE)
    write_data(public / "agents" / "state-map.yaml", public_map)
    if not overlay:
        return team.Sources(public, None)
    write_data(private / "agents" / "ownership.yaml", OVERLAY_TABLE)
    if overlay_map is not None:
        write_data(private / "agents" / "state-map.yaml", overlay_map)
    return team.Sources(public, private)


def with_store(name: str, row: dict | None, base=PUBLIC_MAP) -> dict:
    data = copy.deepcopy(base)
    if row is None:
        del data["stores"][name]
    else:
        data["stores"][name] = row
    return data


def loaded(sources) -> tuple[object, list[str]]:
    errors: list[str] = []
    return state.load_map(sources, errors), errors


def make_home(root: Path, name: str, files: dict[str, str | bytes]) -> Path:
    home = root / name
    home.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        put(home, rel, content)
    return home


def snapshot(root: Path) -> dict:
    """Every path under ``root`` with its mode, size, mtime and bytes: what a read-only run must leave alone."""
    found = {}
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        body = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        found[str(path.relative_to(root))] = (info.st_mode, info.st_size, info.st_mtime_ns, body)
    return found


def run(tmp_path: Path, homes: Path, sources, dest: Path | None = None, work: Path | None = None):
    return state.dry_run(homes, work or tmp_path / "work", dest, sources)


def entries_of(review_file: Path) -> dict:
    return yaml.safe_load(review_file.read_text(encoding="utf-8"))


@pytest.fixture
def sources(tmp_path: Path):
    return build_sources(tmp_path)


@pytest.fixture
def old(tmp_path: Path) -> Path:
    """Old homes: a divided one (``lead``), one named for an agent, and one the roster does not know."""
    root = tmp_path / "old"
    make_home(root, "lead", {
        "memories/MEMORY.md": f"alpha entry\n§\nbeta {SECRET}",
        "memories/USER.md": "the person",
        "config.yaml": "installed",
    })
    make_home(root, "writer", {"memories/MEMORY.md": "writer entry", "memories/USER.md": "another copy"})
    make_home(root, "stranger", {"memories/MEMORY.md": "stray entry"})
    return root


# --- the map ---------------------------------------------------------------------------------------


def test_the_public_map_loads_and_names_only_roster_agents():
    sources = team.Sources(HERMES, None)
    errors: list[str] = []
    table = team.build_table(sources, errors)
    smap = state.load_map(sources, errors)
    assert errors == [] and smap is not None and table is not None
    named = set(smap.divided)
    for store in smap.stores:
        named |= {name for name in (store.source, store.to) if name}
    named |= {row.by for row in smap.remake}
    assert named - {state.OVERLAY, state.ALL} <= table.roster
    assert not smap.with_overlay and any(store.to == state.OVERLAY for store in smap.stores)


def test_the_public_map_splits_what_the_review_is_made_from():
    smap, errors = loaded(team.Sources(HERMES, None))
    assert errors == []
    for path in (state.MEMORY_FILE, state.LEARNED_DIR):
        assert state._verdict(smap.stores, path, False).rule == state.SPLIT


def test_the_overlay_fills_the_rows_that_name_it(tmp_path: Path):
    smap, errors = loaded(build_sources(tmp_path))
    assert errors == [] and smap.with_overlay
    assert {s.name: s.to for s in smap.stores}["records"] == "teller"
    assert [(r.what, r.by) for r in smap.remake] == [("a rule", "teller"), ("pairing", "all")]


def test_without_the_overlay_those_rows_stay_for_review_and_are_no_error(tmp_path: Path):
    smap, errors = loaded(build_sources(tmp_path, overlay=False))
    assert errors == [] and not smap.with_overlay
    assert {s.name: s.to for s in smap.stores}["records"] == state.OVERLAY


def test_an_overlay_checkout_without_a_map_reads_as_absent(tmp_path: Path):
    smap, errors = loaded(build_sources(tmp_path, overlay_map=None))
    assert errors == [] and not smap.with_overlay


def test_an_overlay_may_add_a_store_of_its_own(tmp_path: Path):
    mine = {"paths": ["mine"], "rule": "copy", "from": "lead", "to": "teller"}
    overlay_map = {**OVERLAY_MAP, "stores": {**OVERLAY_MAP["stores"], "mine": mine}}
    smap, errors = loaded(build_sources(tmp_path, overlay_map=overlay_map))
    assert errors == [] and "mine" in {s.name for s in smap.stores}


@pytest.mark.parametrize(
    "overlay_map, fragment",
    [
        ({"stores": {"memories": {"rule": "keep"}}}, "not replace"),
        ({"stores": {"profile": {"from": "writer"}}}, "not replace"),
        ({"stores": {"records": {"to": "nobody"}}}, "not an agent of the roster"),
        ({"stores": {"records": {"to": "overlay"}}}, "whose map does not fill it"),
        ({"stores": {"memories": {"reason": "extra"}}}, "not replace"),
        ({"remake": [{"what": "pairing", "by": "writer"}]}, "can only fill"),
        ({"remake": [{"what": "a rule", "by": "overlay"}]}, "whose map does not fill it"),
        ({"divided": ["writer"]}, "unknown top-level key"),
    ],
)
def test_an_overlay_may_not_replace_what_the_public_map_says(tmp_path: Path, overlay_map, fragment):
    _smap, errors = loaded(build_sources(tmp_path, overlay_map=overlay_map))
    assert any(fragment in error for error in errors), errors


def test_an_overlay_cannot_replace_a_public_destination(tmp_path: Path):
    public = with_store("records", {"paths": ["records"], "rule": "copy", "from": "lead", "to": "writer"})
    _smap, errors = loaded(build_sources(tmp_path, public_map=public))
    assert any("store records: the overlay can only fill `to: overlay`, not replace to ('teller')" in error for error in errors), errors


@pytest.mark.parametrize(
    "row, fragment",
    [
        ({"paths": ["x"], "rule": "keep"}, "needs `reason`"),
        ({"paths": ["x"], "rule": "seed"}, "needs `from`"),
        ({"paths": ["x"], "rule": "copy", "from": "lead"}, "needs `to`"),
        ({"paths": ["x"], "rule": "split", "reason": "no"}, "does not belong"),
        ({"paths": ["x"], "rule": "keep", "reason": "r", "to": "lead"}, "does not belong"),
        ({"paths": ["x"], "rule": "carry", "from": "lead"}, "`from` does not belong to a carry row"),
        ({"paths": ["x"], "rule": "carry", "to": "lead"}, "`to` does not belong to a carry row"),
        ({"paths": ["x"], "rule": "carry", "reason": "r"}, "`reason` does not belong to a carry row"),
        ({"paths": ["x"], "rule": "move"}, "rule must be one of"),
        ({"paths": [], "rule": "split"}, "non-empty list"),
        ({"paths": ["/abs"], "rule": "split"}, "must be relative"),
        ({"paths": ["a/../b"], "rule": "split"}, "must be relative"),
        ({"paths": ["a//b"], "rule": "split"}, "must be relative"),
        ({"paths": ["x"], "rule": "seed", "from": "nobody"}, "not an agent of the roster"),
        ({"paths": ["x"], "rule": "seed", "from": "overlay"}, "not an agent of the roster"),
        ({"paths": ["x"], "rule": "keep", "reason": "r", "colour": "red"}, "unknown field"),
    ],
)
def test_a_malformed_row_is_an_error(tmp_path: Path, row, fragment):
    _smap, errors = loaded(build_sources(tmp_path, with_store("extra", row), overlay_map=None))
    assert any(fragment in error for error in errors), errors


def test_the_map_must_split_the_review_sources(tmp_path: Path):
    public = with_store("memories", {"paths": ["memories/MEMORY.md"], "rule": "keep", "reason": "stay"})
    _smap, errors = loaded(build_sources(tmp_path, public_map=public, overlay_map=None))
    assert any("memories/MEMORY.md must be a split one" in error for error in errors), errors


def test_a_missing_map_or_an_unknown_remake_agent_is_an_error(tmp_path: Path):
    sources = build_sources(tmp_path)
    (sources.hermes / "agents" / "state-map.yaml").unlink()
    assert any("state map not found" in e for e in loaded(sources)[1])
    public = {**PUBLIC_MAP, "remake": [{"what": "x", "by": "nobody"}]}
    assert any("not an agent of the roster" in e for e in loaded(build_sources(tmp_path / "again", public_map=public, overlay_map=None))[1])


# --- classifying homes -------------------------------------------------------------------------------


def test_every_entry_is_classified_or_unmapped_nested_ones_included(tmp_path: Path):
    smap, _ = loaded(build_sources(tmp_path))
    home = make_home(tmp_path / "old", "lead", {
        "memories/MEMORY.md": "a", "memories/MEMORY.md.lock": "", "memories/USER.md": "u", "memories/stray.txt": "s",
        "web3-wallet/ledger.jsonl": "", "web3-wallet/quotes/q1.json": "{}", "web3-wallet/odd.txt": "o",
        "skills/learned/alpha/SKILL.md": "# a", "skills/.usage.json": "{}", "skills/pipeline/p/SKILL.md": "# p",
        "sessions/s1": "s", "state.db": "d", "state.db-wal": "w", "auth.json": "{}", "vault/k": "k",
        "workspace/notes.txt": "n", "x_cache.json": "{}", "config.yaml": "c", "records/a": "r",
    })
    matched, unmapped = state.classify(smap.stores, home)
    assert {name: sorted(paths) for name, paths in matched.items()} == {
        "memories": ["memories/MEMORY.md"],
        "profile": ["memories/USER.md"],
        "locks": ["memories/MEMORY.md.lock"],
        "records": ["records", "web3-wallet/ledger.jsonl"],
        "wallet-quotes": ["web3-wallet/quotes"],
        "learned": ["skills/learned"],
        "managed": ["config.yaml", "skills/.usage.json", "skills/pipeline"],
        "sessions": ["sessions", "state.db", "state.db-wal"],
        "credentials": ["auth.json", "vault"],
        "caches": ["x_cache.json"],
    }
    assert sorted(unmapped) == ["memories/stray.txt", "web3-wallet/odd.txt", "workspace"]


def test_a_link_is_classified_by_its_path_and_never_looked_into(tmp_path: Path):
    smap, _ = loaded(build_sources(tmp_path))
    outside = tmp_path / "outside"
    put(outside, "learned/SKILL.md", "# elsewhere")
    home = make_home(tmp_path / "old", "lead", {})
    (home / "skills").symlink_to(outside, target_is_directory=True)
    (home / "sessions").symlink_to(outside, target_is_directory=True)
    matched, unmapped = state.classify(smap.stores, home)
    assert matched == {"sessions": ["sessions"]} and unmapped == ["skills"]


def test_the_first_matching_store_in_file_order_wins(tmp_path: Path):
    smap, _ = loaded(build_sources(tmp_path))
    assert state._verdict(smap.stores, "skills/learned", True).name == "learned"
    assert state._verdict(smap.stores, "skills/other", True).name == "managed"
    assert state._verdict(smap.stores, "skills", True) is state._DESCEND
    assert state._verdict(smap.stores, "skills", False) is None


def test_a_carry_row_loads_and_a_path_below_it_can_still_be_kept(tmp_path: Path):
    smap, errors = loaded(build_sources(tmp_path))
    assert errors == []
    own = next(store for store in smap.stores if store.name == "own-work")
    assert (own.rule, own.source, own.to, own.reason) == ("carry", None, None, None)


def test_pets_are_looked_into_so_thumbnails_stay_and_the_rest_is_carried(tmp_path: Path):
    smap, _ = loaded(build_sources(tmp_path))
    home = make_home(tmp_path / "old", "writer", {
        "pets/.thumbs/a.png": "t", "pets/rex/sprite.png": "p", "pets/index.json": "{}", "plans/p.md": "plan",
        "home/.config/tool": "c", "state/marker": "m", "projects.db": "d", "projects.db-wal": "w", "workspace/n": "n",
    })
    matched, unmapped = state.classify(smap.stores, home)
    assert {name: sorted(paths) for name, paths in matched.items()} == {
        "caches": ["pets/.thumbs"],
        "own-work": ["pets/index.json", "pets/rex", "plans"],
        "runtime-state": ["home", "projects.db", "projects.db-wal", "state"],
    }
    assert unmapped == ["workspace"]


# --- memory entries ----------------------------------------------------------------------------------


def test_memory_entries_split_as_the_runtime_reader_does():
    raw = "﻿alpha\n§\n  beta  \n§\n\n§\nalpha\n§\nmulti\nline\n§\n\n§\n".encode("utf-8")
    assert state.memory_entries(raw) == ["alpha", "beta", "multi\nline"]
    assert state.memory_entries(b"") == [] and state.memory_entries(b"\n\n") == []
    assert state.memory_entries("a § b\n§\nc".encode()) == ["a § b", "c"]


def test_memory_entries_read_newlines_as_the_runtime_does():
    """A text-mode read turns ``\\r\\n`` and ``\\r`` into ``\\n`` before the split."""
    assert state.memory_entries(b"alpha\r\n\xc2\xa7\r\nbeta\r\nline two") == ["alpha", "beta\nline two"]
    assert state.memory_entries(b"alpha\r\xc2\xa7\rbeta") == ["alpha", "beta"]
    assert state.memory_entries(b"a\r\n\xc2\xa7\nb\n\xc2\xa7\r\nc\r\nd\r\xc2\xa7\r a") == ["a", "b", "c\nd"]
    assert [state._item_id(e) for e in state.memory_entries(b"x\r\ny")] == [state._item_id("x\ny")]


def test_memory_entries_match_the_runtime_reader(tmp_path: Path):
    """The split mirrors the runtime's own reader; a re-pin that changes its delimiter or parsing fails here
    (the continuity check runs this file) instead of dividing the memories wrongly at the switch."""
    store = pytest.importorskip("tools.memory_tool_store", reason="needs the Hermes runtime").MemoryStore
    assert pytest.importorskip("tools.memory_tool_store").ENTRY_DELIMITER == state.MEMORY_DELIMITER
    samples = [
        "﻿alpha\n§\n  beta  \n§\n\n§\nalpha\n§\nmulti\nline\n§\n\n§\n",
        "only one entry, no delimiter",
        "a § b\n§\nc\n§\n§\n§\n  \n§\nd",
        "",
        "alpha\r\n§\r\nbeta\r\nline two\r\n§\r\nalpha\r\n",
        "a\r\n§\nb\n§\r\nc\r\nd\r§\r a\n§\ne\rf",
    ]
    for index, text in enumerate(samples):
        path = tmp_path / f"MEMORY-{index}.md"
        path.write_bytes(text.encode("utf-8"))
        assert state.memory_entries(path.read_bytes()) == list(dict.fromkeys(store._read_file(path))), text


def test_an_entry_id_is_the_first_16_hex_of_its_stripped_bytes():
    assert state._item_id("beta") == hashlib.sha256(b"beta").hexdigest()[:16]
    assert [state._item_id(e) for e in state.memory_entries(b"  beta \n")] == [state._item_id("beta")]


def fixture_stores(tmp_path: Path, **kwargs):
    smap, errors = loaded(build_sources(tmp_path / "trees", **kwargs))
    assert errors == []
    return smap.stores


def test_an_undecodable_memory_file_is_a_problem_and_no_entries(tmp_path: Path):
    home = make_home(tmp_path / "old", "lead", {"memories/MEMORY.md": b"\xff\xfe\x00bad"})
    scan = state._memory_items("lead", home, fixture_stores(tmp_path))
    assert scan.items == [] and "was not read" in scan.problem


# --- review items, owners and reruns -------------------------------------------------------------------


def test_owners_are_prefilled_from_the_home_unless_it_is_divided_or_unknown(tmp_path: Path, sources, old: Path):
    result = run(tmp_path, old, sources)
    assert result.errors == []
    owners = {(item["from"], item["id"]): item["owner"] for item in entries_of_text(result.review)["memories"]}
    by_home = {home: {o for (h, _), o in owners.items() if h == home} for home in ("lead", "writer", "stranger")}
    assert by_home == {"lead": {None}, "writer": {"writer"}, "stranger": {None}}
    counts = result.report["review"]["memories"]
    assert counts == {"total": 4, "owned": 1, "dropped": 0, "needs_review": 3, "gone_since_review": 0, "changed_since_review": 0}


def entries_of_text(text: str) -> dict:
    return yaml.safe_load(text)


def test_learned_skills_are_found_with_and_without_a_category(tmp_path: Path):
    home = make_home(tmp_path / "old", "lead", {
        "skills/learned/alpha/SKILL.md": "---\nname: alpha\ndescription: >-\n  Does\n  a thing.\n---\nbody\n",
        "skills/learned/alpha/references/r.md": "ref",
        "skills/learned/cat/beta/SKILL.md": "\n# Beta skill\nmore",
        "skills/learned/cat/notes.txt": "not a skill",
        "skills/learned/empty/readme.txt": "none",
    })
    scan = state._skill_items("lead", home, fixture_stores(tmp_path))
    items = scan.items
    assert scan.problem is None and [item["id"] for item in items] == ["alpha", "cat/beta"]
    assert [item["preview"] for item in items] == ["Does a thing.", "# Beta skill"]
    assert all(len(item["checksum"]) == 64 and item["owner"] is None for item in items)


def test_a_skill_checksum_follows_content_and_not_time_or_links(tmp_path: Path):
    home = make_home(tmp_path / "old", "lead", {"skills/learned/alpha/SKILL.md": "# a"})
    skill = home / "skills" / "learned" / "alpha"

    stores = fixture_stores(tmp_path)

    def checksum() -> str:
        return state._skill_items("lead", home, stores).items[0]["checksum"]

    first = checksum()
    os.utime(skill / "SKILL.md", (1, 1))
    assert checksum() == first
    put(skill, "extra.md", "more")
    second = checksum()
    assert second != first
    (skill / "dangling").symlink_to(tmp_path / "nowhere-one")
    third = checksum()
    (skill / "dangling").unlink()
    (skill / "dangling").symlink_to(tmp_path / "nowhere-two")
    assert len({second, third, checksum()}) == 3
    assert not (tmp_path / "nowhere-one").exists()


def test_a_rerun_keeps_owners_adds_new_items_and_drops_gone_ones(tmp_path: Path, sources, old: Path):
    first = run(tmp_path, old, sources)
    work = tmp_path / "work"
    review_path, _ = state.write_outputs(work, first)
    data = entries_of(review_path)
    by_text = {item["preview"]: item for item in data["memories"]}
    by_text["alpha entry"]["owner"] = "writer"
    by_text["stray entry"]["owner"] = "drop"
    review_path.write_text(state.review_text(data), encoding="utf-8")

    put(old / "lead", "memories/MEMORY.md", f"alpha entry\n§\nfresh one")
    put(old / "stranger", "skills/learned/s/SKILL.md", "# s")
    second = run(tmp_path, old, sources)
    assert second.errors == []
    memories = {item["preview"]: item["owner"] for item in entries_of_text(second.review)["memories"]}
    assert memories == {"alpha entry": "writer", "fresh one": None, "writer entry": "writer", "stray entry": "drop"}
    counts = second.report["review"]
    assert counts["memories"]["gone_since_review"] == 1 and counts["memories"]["dropped"] == 1
    assert counts["memories"]["owned"] == 2 and counts["memories"]["needs_review"] == 1
    assert counts["skills"] == {"total": 1, "owned": 0, "dropped": 0, "needs_review": 1, "gone_since_review": 0, "changed_since_review": 0}


def test_a_changed_skill_keeps_its_owner_and_is_counted(tmp_path: Path, sources):
    old = tmp_path / "old"
    make_home(old, "writer", {"skills/learned/alpha/SKILL.md": "# one"})
    state.write_outputs(tmp_path / "work", run(tmp_path, old, sources))
    put(old / "writer", "skills/learned/alpha/SKILL.md", "# two")
    again = run(tmp_path, old, sources)
    skills = entries_of_text(again.review)["skills"]
    assert [(i["owner"], i["preview"]) for i in skills] == [("writer", "# two")]
    assert again.report["review"]["skills"]["changed_since_review"] == 1


@pytest.mark.parametrize("owner", ["nobody", True, 3, "overlay"])
def test_an_invalid_owner_is_an_error_naming_the_item(tmp_path: Path, sources, old: Path, owner):
    first = run(tmp_path, old, sources)
    review_path, _ = state.write_outputs(tmp_path / "work", first)
    data = entries_of(review_path)
    data["memories"][0]["owner"] = owner
    write_data(review_path, data)
    again = run(tmp_path, old, sources)
    item = data["memories"][0]
    assert again.report is None and len(again.errors) == 1
    assert item["id"] in again.errors[0] and item["from"] in again.errors[0] and "owner" in again.errors[0]


def test_the_review_file_round_trips_awkward_text(tmp_path: Path, sources):
    old = tmp_path / "old"
    awkward = 'quote " and \\ slash\x7f del\x9f c1﻿ bom￾ 日本語 😀 : # - [x] {y}'
    make_home(old, "writer", {"memories/MEMORY.md": awkward})
    result = run(tmp_path, old, sources)
    item = entries_of_text(result.review)["memories"][0]
    assert item["preview"] == awkward and item["chars"] == len(awkward) and item["owner"] == "writer"


# --- wallet and work in flight -----------------------------------------------------------------------


def test_unknown_sends_are_listed_with_quote_chain_and_time_only(tmp_path: Path, sources):
    old = tmp_path / "old"
    rows = [
        {"time": 1000, "attempt": "a1", "quote": "q1", "chain": "c-one", "to": "SECRET-ADDRESS", "amount": "9", "outcome": "unknown"},
        {"time": 1001, "attempt": "a1", "quote": "q1", "chain": "c-one", "to": "SECRET-ADDRESS", "amount": "9", "outcome": "sent"},
        {"time": 2000, "attempt": "a2", "quote": "q2", "network": "n-two", "to": "SECRET-ADDRESS", "outcome": "unknown"},
        {"time": 3000, "quote": "q3", "outcome": "unknown"},
        {"time": 3001, "quote": "q3", "outcome": "rejected"},
    ]
    make_home(old, "lead", {"web3-wallet/ledger.jsonl": "\n".join([*map(json.dumps, rows), "not json", "[1]"]) + "\n"})
    make_home(old, "writer", {})
    result = run(tmp_path, old, sources)
    assert result.report["unknown_sends"] == [
        {"home": "lead", "quote": "q2", "chain": "n-two", "time": "1970-01-01T00:33:20+00:00"}
    ]
    assert "SECRET-ADDRESS" not in json.dumps(result.report)


def test_work_in_flight_lists_unsettled_records_only(tmp_path: Path, sources):
    old = tmp_path / "old"
    make_home(old, "lead", {
        "specialist-sessions/c1.json": json.dumps({"status": "running", "owner": "SECRET", "result": "SECRET"}),
        "specialist-sessions/c2.json": json.dumps({"status": "completed"}),
        "specialist-sessions/c3.json": "{broken",
        "specialist-sessions/c4.json": json.dumps({"status": "unknown"}),
        "specialist-sessions/c5.json": json.dumps({"status": "input_required"}),
        "specialist-sessions/c6.json": json.dumps({"note": "no status"}),
        "specialist-sessions/c1.lock": "", "specialist-sessions/c1.log": "running", "specialist-sessions/j.receipt": "{}",
        "resident-sessions/k1.json": json.dumps({"status": "idle"}),
        "resident-sessions/k2.json": json.dumps({"status": "starting"}),
        "resident-sessions/k3.json": json.dumps({"status": "timeout"}),
        "resident-sessions/k4.json": json.dumps({"status": "unknown"}),
    })
    rows = run(tmp_path, old, sources).report["work_in_flight"]
    assert [(r["kind"], r["id"], r["status"]) for r in rows] == [
        ("specialist", "c1", "running"), ("specialist", "c3", "unreadable"), ("specialist", "c4", "unknown"),
        ("specialist", "c6", "missing"), ("resident", "k2", "starting"), ("resident", "k4", "unknown"),
    ]
    assert all(set(r) == {"home", "kind", "id", "status"} and r["home"] == "lead" for r in rows)
    assert "SECRET" not in json.dumps(rows)


def test_a_record_that_is_a_link_is_listed_unreadable_and_not_followed(tmp_path: Path, sources):
    old = tmp_path / "old"
    home = make_home(old, "lead", {})
    put(tmp_path, "target.json", json.dumps({"status": "completed"}))
    (home / "specialist-sessions").mkdir()
    (home / "specialist-sessions" / "c1.json").symlink_to(tmp_path / "target.json")
    assert [r["status"] for r in run(tmp_path, old, sources).report["work_in_flight"]] == ["unreadable"]


# --- the report ----------------------------------------------------------------------------------------


def test_the_report_gives_each_store_its_rule_status_destination_and_counts(tmp_path: Path, sources, old: Path):
    put(old / "lead", "sessions/s1", "12345")
    put(old / "lead", "sessions/deep/s2", "123")
    put(old / "lead", "records/a.json", "{}")
    put(old / "lead", "workspace/notes.txt", "1234567")
    put(old / "writer", "records/b.json", "{}")
    report = run(tmp_path, old, sources).report
    lead = report["homes"]["lead"]["stores"]
    assert lead["sessions"]["status"] == "not-moved" and lead["sessions"]["reason"] == "stay"
    assert (lead["sessions"]["files"], lead["sessions"]["bytes"]) == (2, 8) and "sha256" not in lead["sessions"]
    assert lead["managed"]["status"] == "not-moved" and "sha256" not in lead["managed"]
    assert lead["memories"]["status"] == "needs-review" and lead["memories"]["to"] == []
    assert len(lead["memories"]["sha256"]) == 64 and lead["memories"]["paths"] == ["memories/MEMORY.md"]
    assert lead["profile"]["status"] == "seeded" and lead["profile"]["to"] == ["lead", "teller", "writer"]
    assert lead["records"]["status"] == "carried" and lead["records"]["to"] == "teller" and len(lead["records"]["sha256"]) == 64
    writer = report["homes"]["writer"]["stores"]
    assert writer["profile"]["status"] == "not-moved" and "sha256" not in writer["profile"]
    assert writer["profile"]["reason"] == "read from the lead home only"
    assert writer["records"]["status"] == "not-moved" and writer["records"]["to"] is None
    assert writer["memories"]["status"] == "carried" and writer["memories"]["to"] == ["writer"]
    assert report["homes"]["stranger"]["in_roster"] is False and report["homes"]["lead"]["unmapped"] == 1
    assert report["unmapped"] == [{"home": "lead", "path": "workspace", "kind": "dir", "bytes": 7}]
    assert report["overlay_read"] is True and report["missing_sources"] == [] and report["destinations"] is None
    assert [(r["what"], r["by"], r["needs_review"]) for r in report["remake"]] == [("a rule", "teller", False), ("pairing", "all", False)]


def test_a_carry_row_goes_to_the_agent_of_the_same_name(tmp_path: Path, sources):
    old = tmp_path / "old"
    for name in ("lead", "writer", "stranger"):
        make_home(old, name, {"plans/p.md": f"plan of {name}", "pets/rex/sprite": "p", "pets/.thumbs/t": "t", "home/cfg": "c", "projects.db": "d"})
    new = tmp_path / "new"
    (new / "profiles" / "writer").mkdir(parents=True)
    report = run(tmp_path, old, sources, dest=new).report
    for name in ("lead", "writer"):
        stores = report["homes"][name]["stores"]
        own = stores["own-work"]
        assert (own["status"], own["rule"], own["to"]) == ("carried", "carry", name)
        assert own["paths"] == ["pets/rex", "plans"] and (own["files"], len(own["sha256"])) == (2, 64)
        assert stores["caches"]["status"] == "not-moved" and "sha256" not in stores["caches"]
        assert stores["runtime-state"]["files"] == 2 and "sha256" not in stores["runtime-state"]
    assert report["homes"]["lead"]["stores"]["own-work"]["sha256"] != report["homes"]["writer"]["stores"]["own-work"]["sha256"]
    stranger = report["homes"]["stranger"]["stores"]["own-work"]
    assert (stranger["status"], stranger["to"], stranger["review"]) == ("needs-review", None, "the home is not an agent of the team")
    assert "sha256" not in stranger and stranger["files"] == 2
    destinations = report["destinations"]
    assert destinations["writer"]["exists"] is True and "own-work" in destinations["writer"]["stores"]
    assert "own-work" in destinations["lead"]["stores"] and "stranger" not in destinations
    assert report["missing_sources"] == []


def test_a_carried_store_checksum_follows_its_content(tmp_path: Path, sources):
    old = tmp_path / "old"
    make_home(old, "writer", {"plans/p.md": "one"})

    def sha() -> str:
        return run(tmp_path, old, sources).report["homes"]["writer"]["stores"]["own-work"]["sha256"]

    first = sha()
    assert sha() == first
    put(old / "writer", "plans/p.md", "two")
    assert sha() != first


def test_a_store_checksum_follows_its_content(tmp_path: Path, sources, old: Path):
    def sha() -> str:
        return run(tmp_path, old, sources).report["homes"]["lead"]["stores"]["profile"]["sha256"]

    first = sha()
    assert sha() == first
    put(old / "lead", "memories/USER.md", "the person, changed")
    assert sha() != first


def test_without_the_overlay_the_overlay_rows_need_review(tmp_path: Path, old: Path):
    put(old / "lead", "records/a.json", "{}")
    report = run(tmp_path, old, build_sources(tmp_path, overlay=False)).report
    records = report["homes"]["lead"]["stores"]["records"]
    assert report["overlay_read"] is False
    assert records["status"] == "needs-review" and records["to"] == "overlay" and "private overlay" in records["review"]
    assert [r["needs_review"] for r in report["remake"]] == [True, False]


def test_a_missing_source_home_is_reported(tmp_path: Path, sources):
    old = tmp_path / "old"
    make_home(old, "writer", {})
    report = run(tmp_path, old, sources).report
    assert report["missing_sources"] == [{"store": "profile", "from": "lead"}, {"store": "records", "from": "lead"}]


def test_destination_homes_are_checked_only_when_to_is_given(tmp_path: Path, sources, old: Path):
    new = tmp_path / "new"
    (new / "profiles" / "writer").mkdir(parents=True)
    report = run(tmp_path, old, sources, dest=new).report
    destinations = report["destinations"]
    assert destinations["writer"] == {"home": str(new / "profiles" / "writer"), "exists": True, "stores": ["memories", "profile"]}
    assert destinations["lead"]["exists"] is False and destinations["teller"]["stores"] == ["profile", "records"]
    assert "default" not in destinations
    assert sorted(path.name for path in new.rglob("*")) == ["profiles", "writer"]


# --- safety ------------------------------------------------------------------------------------------


def test_a_work_directory_in_a_git_tree_is_refused(tmp_path: Path, sources, old: Path):
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    work = tmp_path / "repo" / "deep" / "work"
    result = run(tmp_path, old, sources, work=work)
    assert result.report is None and any("Git work tree" in e for e in result.errors)
    assert not work.exists()


def test_a_work_directory_inside_from_or_to_is_refused(tmp_path: Path, sources, old: Path):
    new = tmp_path / "new"
    new.mkdir()
    inside_from = run(tmp_path, old, sources, work=old / "lead" / "work")
    inside_to = run(tmp_path, old, sources, dest=new, work=new / "profiles" / "work")
    same = run(tmp_path, old, sources, work=old)
    assert any("inside --from" in e for e in inside_from.errors) and any("inside --from" in e for e in same.errors)
    assert any("inside --to" in e for e in inside_to.errors)
    assert not (old / "lead" / "work").exists() and not (new / "profiles").exists()


def test_a_missing_from_is_an_error(tmp_path: Path, sources):
    result = run(tmp_path, tmp_path / "nowhere", sources)
    assert result.report is None and any("--from does not exist" in e for e in result.errors)


def test_the_old_homes_and_the_destination_are_left_untouched(tmp_path: Path, sources, old: Path):
    put(old / "lead", "web3-wallet/ledger.jsonl", json.dumps({"quote": "q", "outcome": "unknown"}) + "\n")
    put(old / "lead", "specialist-sessions/c1.json", json.dumps({"status": "running"}))
    put(old / "lead", "skills/learned/alpha/SKILL.md", "# a")
    put(old / "lead", "sessions/s1", "data")
    put(old / "lead", "plans/p.md", "plan")
    put(old / "lead", "pets/rex/sprite", "p")
    put(old / "lead", "home/cfg", "c")
    new = tmp_path / "new"
    new.mkdir()
    before, before_new = snapshot(old), snapshot(new)
    result = run(tmp_path, old, sources, dest=new)
    state.write_outputs(tmp_path / "work", result)
    assert snapshot(old) == before and snapshot(new) == before_new == {}
    assert sorted(path.name for path in (tmp_path / "work").iterdir()) == ["report.json", "review.yaml"]


def test_kept_and_unmapped_files_are_never_opened(tmp_path: Path, sources, old: Path, monkeypatch):
    for rel in ("auth.json", "vault/key", "sessions/s1", "state.db", "workspace/notes", "web3-wallet/quotes/q.json", "config.yaml"):
        put(old / "lead", rel, "private")
    opened: list[str] = []
    real_open, real_read = open, Path.read_bytes

    def spy_open(file, *args, **kwargs):
        opened.append(str(file))
        return real_open(file, *args, **kwargs)

    def spy_read(self):
        opened.append(str(self))
        return real_read(self)

    monkeypatch.setattr(state, "open", spy_open, raising=False)
    monkeypatch.setattr(Path, "read_bytes", spy_read)
    assert run(tmp_path, old, sources).errors == []
    assert opened and not [p for p in opened if any(part in p for part in ("auth.json", "vault", "sessions", "state.db", "workspace", "quotes", "config.yaml"))]


def test_unreadable_credentials_do_not_stop_the_run(tmp_path: Path, sources, old: Path):
    secret = put(old / "lead", "auth.json", "{}")
    vault = old / "lead" / "vault"
    put(vault, "key", "k")
    secret.chmod(0)
    vault.chmod(0)
    try:
        result = run(tmp_path, old, sources)
    finally:
        vault.chmod(0o700)
        secret.chmod(0o600)
    credentials = result.report["homes"]["lead"]["stores"]["credentials"]
    assert result.errors == [] and credentials["status"] == "not-moved" and "sha256" not in credentials
    assert credentials["files"] == 1 and credentials["unreadable"] == 1


def test_a_link_in_an_old_home_is_never_followed_for_content(tmp_path: Path, sources):
    old = tmp_path / "old"
    home = make_home(old, "lead", {})
    put(tmp_path / "outside", "MEMORY.md", f"{SECRET}")
    (home / "memories").symlink_to(tmp_path / "outside", target_is_directory=True)
    put(tmp_path / "outside2", "x", "data")
    (old / "linked-home").symlink_to(tmp_path / "outside2", target_is_directory=True)
    result = run(tmp_path, old, sources)
    assert result.report["review"]["memories"]["total"] == 0 and list(result.report["homes"]) == ["lead"]
    assert any("linked-home is a link" in w for w in result.report["warnings"])
    assert SECRET not in result.review


def test_a_hidden_directory_beside_the_homes_is_not_an_old_home(tmp_path: Path, sources):
    old = tmp_path / "old"
    make_home(old, "lead", {})
    put(old / ".deleted", "marker", "x")
    result = run(tmp_path, old, sources)
    assert list(result.report["homes"]) == ["lead"]
    assert not any(item["home"] == ".deleted" for item in result.report["unmapped"])
    assert any(".deleted is hidden" in w for w in result.report["warnings"])


# --- the command ---------------------------------------------------------------------------------------


@pytest.fixture
def team_sources(sources, monkeypatch):
    monkeypatch.setattr(team, "default_sources", lambda: sources)
    return sources


def test_the_command_prints_counts_and_paths_and_never_a_memory(tmp_path: Path, team_sources, old: Path, capsys):
    work = tmp_path / "work"
    assert cli.main(["--from", str(old), "--work", str(work)]) == 0
    out = capsys.readouterr()
    assert SECRET not in out.out and "alpha entry" not in out.out and out.err == ""
    assert str(work / "review.yaml") in out.out and str(work / "report.json") in out.out
    assert "review memories: 4 total, 1 owned, 0 dropped, 3 need review, 0 gone since review" in out.out
    report = json.loads((work / "report.json").read_text())
    assert report["review"]["memories"]["total"] == 4
    assert SECRET in (work / "review.yaml").read_text()
    assert (work / "review.yaml").stat().st_mode & 0o077 == 0


def test_the_command_exits_1_and_prints_each_error(tmp_path: Path, team_sources, old: Path, capsys):
    assert cli.main(["--from", str(tmp_path / "nowhere"), "--work", str(tmp_path / "work")]) == 1
    err = capsys.readouterr().err
    assert err.startswith("team-state-migrate: --from does not exist")
    assert not (tmp_path / "work").exists()
    assert cli.main(["--from", str(old), "--work", str(old / "work")]) == 1
    assert "inside --from" in capsys.readouterr().err


def test_the_command_requires_from_and_work(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--from", "x"])
    assert exc.value.code == 2


def test_the_script_runs_as_a_program(tmp_path: Path):
    old = tmp_path / "old"
    make_home(old, "assistant", {"memories/MEMORY.md": "one\n§\ntwo", "memories/USER.md": "u", "sessions/s": "s"})
    make_home(old, "writer", {"memories/MEMORY.md": "three"})
    work = tmp_path / "work"
    env = {**os.environ, state.source_tree.OVERLAY_ENV: str(tmp_path / "no-overlay")}
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "team-state-migrate.py"), "--from", str(old), "--work", str(work)],
        env=env, capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    assert "overlay:  its state map not present" in done.stdout
    report = json.loads((work / "report.json").read_text())
    assert report["review"]["memories"]["total"] == 3 and report["review"]["memories"]["needs_review"] == 2
    assert report["homes"]["assistant"]["stores"]["user-profile"]["status"] == "seeded"


# --- review items follow the classification ------------------------------------------------------------


def keeping_archives() -> dict:
    """The fixture map with a keep row before the learned-skills row that cuts into skills/learned."""
    data = copy.deepcopy(PUBLIC_MAP)
    archived = {"paths": ["skills/learned/archive", "skills/learned/cat/old"], "rule": "keep", "reason": "stays"}
    data["stores"] = {"archived": archived, **data["stores"]}
    return data


@pytest.fixture
def opened(monkeypatch) -> list[str]:
    """Every path a run opens or reads, as text."""
    seen: list[str] = []
    real_open, real_os_open, real_read = open, os.open, Path.read_bytes

    def spy_open(file, *args, **kwargs):
        seen.append(str(file))
        return real_open(file, *args, **kwargs)

    def spy_os_open(path, *args, **kwargs):
        seen.append(str(path))
        return real_os_open(path, *args, **kwargs)

    def spy_read(self):
        seen.append(str(self))
        return real_read(self)

    monkeypatch.setattr(state, "open", spy_open, raising=False)
    monkeypatch.setattr(os, "open", spy_os_open)
    monkeypatch.setattr(Path, "read_bytes", spy_read)
    return seen


def test_skills_another_store_covers_are_not_reviewed_or_hashed(tmp_path: Path, opened):
    sources = build_sources(tmp_path, public_map=keeping_archives())
    old = tmp_path / "old"
    make_home(old, "writer", {
        "skills/learned/alpha/SKILL.md": "# alpha",
        "skills/learned/archive/SKILL.md": "# archived flat",
        "skills/learned/archive/sub/SKILL.md": "# archived nested",
        "skills/learned/cat/new/SKILL.md": "# new",
        "skills/learned/cat/old/SKILL.md": "# old",
    })
    result = run(tmp_path, old, sources)
    assert result.errors == []
    assert [item["id"] for item in entries_of_text(result.review)["skills"]] == ["alpha", "cat/new"]
    stores = result.report["homes"]["writer"]["stores"]
    assert stores["archived"]["status"] == "not-moved" and "sha256" not in stores["archived"]
    assert stores["archived"]["paths"] == ["skills/learned/archive", "skills/learned/cat/old"]
    assert stores["archived"]["files"] == 3 and stores["learned"]["paths"] == ["skills/learned/alpha", "skills/learned/cat/new"]
    assert not [path for path in opened if "archive" in path or "cat/old" in path]


# --- the working files are never reached through a link -------------------------------------------------


@pytest.mark.parametrize("name", ["review.yaml", "report.json"])
def test_a_work_file_that_is_a_link_is_an_error_and_its_target_is_left_alone(tmp_path: Path, sources, old: Path, opened, name):
    work = tmp_path / "work"
    work.mkdir()
    target = put(tmp_path / "elsewhere", "target.txt", "memories: []\n")
    (work / name).symlink_to(target)
    before = (target.read_bytes(), target.stat().st_mtime_ns)
    start = len(opened)
    result = run(tmp_path, old, sources, work=work)
    during = opened[start:]
    assert result.report is None and any(f"{name} is not a regular file" in e and str(work / name) in e for e in result.errors)
    assert (target.read_bytes(), target.stat().st_mtime_ns) == before
    assert not [path for path in during if "elsewhere" in path or path == str(work / name)]


def test_reading_an_earlier_review_file_does_not_follow_a_link_either(tmp_path: Path, sources, old: Path):
    work = tmp_path / "work"
    work.mkdir()
    target = put(tmp_path / "elsewhere", "target.txt", "memories: []\n")
    (work / "review.yaml").symlink_to(target)
    errors: list[str] = []
    assert state.read_review(work / "review.yaml", frozenset({"writer"}), errors) == {"memories": {}, "skills": {}}
    assert len(errors) == 1 and "is not a regular file" in errors[0] and str(work / "review.yaml") in errors[0]


def test_outputs_are_not_written_over_a_link_or_a_directory(tmp_path: Path, sources, old: Path):
    good = run(tmp_path, old, sources)
    work = tmp_path / "work"
    work.mkdir()
    target = put(tmp_path / "elsewhere", "target.txt", "keep me")
    (work / "report.json").symlink_to(target)
    (work / "review.yaml").mkdir()
    with pytest.raises(state.OutputError) as exc:
        state.write_outputs(work, good)
    assert "report.json is not a regular file" in str(exc.value) and "review.yaml is not a regular file" in str(exc.value)
    assert target.read_text() == "keep me" and (work / "report.json").is_symlink()


def test_the_command_exits_1_for_a_linked_work_file(tmp_path: Path, team_sources, old: Path, capsys):
    work = tmp_path / "work"
    work.mkdir()
    (work / "review.yaml").symlink_to(tmp_path / "elsewhere.yaml")
    assert cli.main(["--from", str(old), "--work", str(work)]) == 1
    assert "review.yaml is not a regular file" in capsys.readouterr().err


# --- a scan that could not complete keeps the review decisions --------------------------------------------


def reviewed_writer(tmp_path: Path, sources, old: Path) -> Path:
    """A first run written to ``work``, with the writer's memory entries and skill given owners by hand."""
    put(old / "writer", "skills/learned/alpha/SKILL.md", "# alpha")
    state.write_outputs(tmp_path / "work", run(tmp_path, old, sources))
    review_path = tmp_path / "work" / "review.yaml"
    data = entries_of(review_path)
    for kind in ("memories", "skills"):
        for item in data[kind]:
            if item["from"] == "writer":
                item["owner"] = "lead"
    review_path.write_text(state.review_text(data), encoding="utf-8")
    return review_path


def writer_items(result) -> dict:
    review = entries_of_text(result.review)
    return {kind: [(i["id"], i["owner"]) for i in review[kind] if i["from"] == "writer"] for kind in ("memories", "skills")}


def test_an_unreadable_store_keeps_its_review_items_and_needs_review(tmp_path: Path, sources, old: Path):
    reviewed_writer(tmp_path, sources, old)
    before = writer_items(run(tmp_path, old, sources))
    assert before["memories"][0][1] == "lead" and before["skills"][0][1] == "lead"
    memory, skill = old / "writer" / "memories" / "MEMORY.md", old / "writer" / "skills" / "learned" / "alpha"
    memory.chmod(0)
    skill.chmod(0)
    try:
        result = run(tmp_path, old, sources)
    finally:
        memory.chmod(0o600)
        skill.chmod(0o700)
    stores = result.report["homes"]["writer"]["stores"]
    assert writer_items(result) == before
    assert result.report["review"]["memories"]["gone_since_review"] == 0 and result.report["review"]["skills"]["gone_since_review"] == 0
    for name in ("memories", "learned"):
        assert stores[name]["status"] == "needs-review" and "scan was incomplete" in stores[name]["review"]
    assert any("earlier review items are kept" in w for w in result.report["warnings"])
    again = run(tmp_path, old, sources)
    assert writer_items(again) == before and "review" not in again.report["homes"]["writer"]["stores"]["memories"]
    assert again.report["homes"]["writer"]["stores"]["memories"]["status"] == "carried"
    assert again.report["homes"]["writer"]["stores"]["learned"]["status"] == "carried"


def test_an_undecodable_memory_file_does_not_erase_the_owners(tmp_path: Path, sources, old: Path):
    reviewed_writer(tmp_path, sources, old)
    before = writer_items(run(tmp_path, old, sources))
    original = (old / "writer" / "memories" / "MEMORY.md").read_bytes()
    put(old / "writer", "memories/MEMORY.md", b"\xff\xfe\x00broken")
    broken = run(tmp_path, old, sources)
    assert writer_items(broken)["memories"] == before["memories"]
    assert broken.report["homes"]["writer"]["stores"]["memories"]["status"] == "needs-review"
    put(old / "writer", "memories/MEMORY.md", original + b"\n\xc2\xa7\nnew entry")
    fixed = run(tmp_path, old, sources)
    assert [owner for _id, owner in writer_items(fixed)["memories"]] == ["lead", "writer"]


def test_a_store_read_completely_still_drops_what_is_gone(tmp_path: Path, sources, old: Path):
    reviewed_writer(tmp_path, sources, old)
    (old / "writer" / "memories" / "MEMORY.md").unlink()
    result = run(tmp_path, old, sources)
    assert writer_items(result)["memories"] == [] and result.report["review"]["memories"]["gone_since_review"] == 1


# --- nothing is written outside --work ----------------------------------------------------------------------


def test_the_command_leaves_no_bytecode_beside_the_scripts(tmp_path: Path):
    copied = tmp_path / "copy"
    build_sources(copied, overlay=False)
    scripts = copied / "public" / "hermes" / "scripts"
    scripts.mkdir()
    for name in ("team-state-migrate.py", "team_state.py", "team_ownership.py", "team-profile-meta.py", "source_tree.py"):
        shutil.copy(SCRIPTS / name, scripts / name)
    old = tmp_path / "old"
    make_home(old, "writer", {"memories/MEMORY.md": "one"})
    env = {key: value for key, value in os.environ.items() if key != "PYTHONDONTWRITEBYTECODE"}
    env[state.source_tree.OVERLAY_ENV] = str(tmp_path / "no-overlay")
    done = subprocess.run(
        [sys.executable, str(scripts / "team-state-migrate.py"), "--from", str(old), "--work", str(tmp_path / "work")],
        env=env, capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    assert sorted(path.name for path in scripts.iterdir()) == sorted(["team-state-migrate.py", "team_state.py", "team_ownership.py", "team-profile-meta.py", "source_tree.py"])


def test_the_command_adds_nothing_to_the_real_bytecode_directory(tmp_path: Path):
    def listing() -> dict:
        cache = SCRIPTS / "__pycache__"
        return {path.name: path.stat().st_mtime_ns for path in cache.iterdir()} if cache.is_dir() else {}

    old = tmp_path / "old"
    make_home(old, "writer", {"memories/MEMORY.md": "one"})
    env = {key: value for key, value in os.environ.items() if key != "PYTHONDONTWRITEBYTECODE"}
    env[state.source_tree.OVERLAY_ENV] = str(tmp_path / "no-overlay")
    before = listing()
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "team-state-migrate.py"), "--from", str(old), "--work", str(tmp_path / "work")],
        env=env, capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    assert listing() == before


def test_a_work_directory_whose_parent_is_missing_is_an_error_and_nothing_is_made(tmp_path: Path, sources, old: Path, team_sources, capsys):
    work = tmp_path / "missing" / "work"
    result = run(tmp_path, old, sources, work=work)
    assert result.report is None and any("its parent directory does not exist" in e for e in result.errors)
    good = run(tmp_path, old, sources)
    with pytest.raises(state.OutputError, match="parent directory does not exist"):
        state.write_outputs(work, good)
    assert cli.main(["--from", str(old), "--work", str(work)]) == 1
    assert "parent directory does not exist" in capsys.readouterr().err
    assert not (tmp_path / "missing").exists()


def test_a_work_path_that_is_a_file_is_an_error(tmp_path: Path, sources, old: Path):
    work = put(tmp_path, "work", "a file")
    assert any("exists and is no directory" in e for e in run(tmp_path, old, sources, work=work).errors)


# --- input shapes -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("what", [["a", "list"], {"k": "v"}, 3, None, "", "  "])
def test_a_remake_row_needs_a_text_what_in_either_map(tmp_path: Path, what):
    overlay = {"remake": [{"what": what, "by": "teller"}]}
    _smap, errors = loaded(build_sources(tmp_path / "overlay", overlay_map=overlay))
    assert any("needs `what` as a non-empty string" in e and "overlay" in e for e in errors), errors
    public = {**PUBLIC_MAP, "remake": [{"what": what, "by": "all"}]}
    _smap, errors = loaded(build_sources(tmp_path / "public", public_map=public, overlay_map=None))
    assert any("needs `what` as a non-empty string" in e for e in errors), errors


@pytest.mark.parametrize(
    "review, fragment",
    [
        ([], "review file must be a mapping"),
        ({"memories": "text"}, "review file memories must be a list"),
        ({"skills": {"a": 1}}, "review file skills must be a list"),
        ({"memories": None}, "review file memories must be a list"),
        ({"memories": ["x"]}, "review file memories has an item that is no mapping"),
        ({"memories": [{"from": "writer"}]}, "review file memories has an item that is no mapping"),
        ({"skills": [{"from": 1, "id": "x"}]}, "review file skills has an item that is no mapping"),
        ({"skills": [{"from": "writer", "id": ["x"]}]}, "review file skills has an item that is no mapping"),
        ({"memories": [{"from": "writer", "id": "x"}, {"from": "writer", "id": "x"}]}, "review file memories lists item x of writer twice"),
        ({"skills": [{"from": "writer", "id": "s"}, {"from": "writer", "id": "s", "owner": "lead"}]}, "review file skills lists item s of writer twice"),
    ],
)
def test_a_review_file_of_the_wrong_shape_is_an_error_naming_the_section(tmp_path: Path, sources, old: Path, review, fragment):
    work = tmp_path / "work"
    write_data(work / "review.yaml", review)
    result = run(tmp_path, old, sources, work=work)
    assert result.report is None and any(fragment in e for e in result.errors), result.errors


def test_a_review_file_may_leave_a_section_out(tmp_path: Path, sources, old: Path):
    work = tmp_path / "work"
    write_data(work / "review.yaml", {"memories": []})
    assert run(tmp_path, old, sources, work=work).errors == []
