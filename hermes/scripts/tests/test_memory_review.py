"""memory-review: what the agents learned by themselves, listed and taken out of their homes.

Homes are built under ``tmp_path`` and the public file of the memory kept in Git is one there too; every removal goes
through the runtime's own store.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
SCRIPT = HERMES / "scripts" / "memory-review.py"

spec = importlib.util.spec_from_file_location("memory_review", SCRIPT)
assert spec and spec.loader
review = importlib.util.module_from_spec(spec)
sys.modules["memory_review"] = review
spec.loader.exec_module(review)

WAITING = "  waiting for an answer in its chat (/memory approve <id> or /memory reject <id>):\n"


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "root"
    (home / "profiles").mkdir(parents=True)
    public = tmp_path / "public"
    public.mkdir()
    for target in review.memory_file.TARGETS:
        (public / review.memory_file.filename(target)).write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(review.memory_file, "PUBLIC_DIR", public)
    monkeypatch.setenv("HERMES_HOME", str(home))
    return home


def agent(root: Path, name: str, memory: list[str] | None = None, user: list[str] | None = None) -> Path:
    home = root if name == "default" else root / "profiles" / name
    (home / "memories").mkdir(parents=True, exist_ok=True)
    for filename, entries in (("MEMORY.md", memory), ("USER.md", user)):
        if entries is not None:
            (home / "memories" / filename).write_bytes("\n§\n".join(entries).encode("utf-8"))
    return home


def tracked(path: Path, *lines: tuple[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"- text: {text}\n  agents: {agents}\n" for text, agents in lines), encoding="utf-8")


def stage(home: Path, record_id: str, summary: str, created_at: float) -> None:
    path = home / "pending" / "memory" / f"{record_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"id": record_id, "summary": summary, "created_at": created_at}
    path.write_text(json.dumps(record), encoding="utf-8")


def ident(target: str, entry: str) -> str:
    return hashlib.sha256(f"{target}\n{entry}".encode("utf-8")).hexdigest()[:8]


def run(capsys: pytest.CaptureFixture[str], root: Path, *args: str) -> tuple[int, str, str]:
    status = review.main(["--root", str(root), *args])
    captured = capsys.readouterr()
    return status, captured.out, captured.err


def content(home: Path, filename: str) -> bytes:
    return (home / "memories" / filename).read_bytes()


@pytest.mark.parametrize("command", [(), ("list",)])
def test_the_listing_of_two_agents(root: Path, capsys, command) -> None:
    agent(root, "writer", memory=["Drafts go in one file."], user=["Likes short titles.", "Two lines,\nas written."])
    agent(root, "searcher", memory=["Cites the source."])
    agent(root, "assistant")
    status, out, err = run(capsys, root, *command)
    assert (status, err) == (0, "")
    assert out == (
        "searcher\n"
        "  MEMORY.md: 17 of 2,200 characters\n"
        f"    {ident('memory', 'Cites the source.')}  Cites the source.\n"
        "writer\n"
        "  USER.md: 44 of 1,375 characters\n"
        f"    {ident('user', 'Likes short titles.')}  Likes short titles.\n"
        f"    {ident('user', 'Two lines,' + chr(10) + 'as written.')}  Two lines,\n"
        "              as written.\n"
        "  MEMORY.md: 22 of 2,200 characters\n"
        f"    {ident('memory', 'Drafts go in one file.')}  Drafts go in one file.\n"
        "nothing learned: default, assistant\n"
    )


def test_a_line_the_agent_reads_from_git_is_marked(root: Path, capsys) -> None:
    agent(root, "writer", memory=["Said in   public.", "Said in the\noverlay.", "Said to another.", "Not said."])
    public = review.memory_file.PUBLIC_DIR / "memory.yaml"
    tracked(public, ("Said in public.", "all"), ("Said to another.", "[searcher]"))
    tracked(root / review.memory_file.OVERLAY_DIR / "memory.yaml", ("Said in the overlay.", "[writer]"))
    status, out, err = run(capsys, root, "list", "writer")
    assert (status, err) == (0, "")
    assert out.splitlines()[2:] == [
        f"    {ident('memory', 'Said in   public.')}  [in Git] Said in   public.",
        f"    {ident('memory', 'Said in the' + chr(10) + 'overlay.')}  [in Git] Said in the",
        "              overlay.",
        f"    {ident('memory', 'Said to another.')}  Said to another.",
        f"    {ident('memory', 'Not said.')}  Not said.",
    ]


def test_a_line_about_the_person_is_marked(root: Path, capsys) -> None:
    agent(root, "writer", user=["Likes short titles."])
    tracked(review.memory_file.PUBLIC_DIR / "user.yaml", ("Likes short titles.", "all"))
    status, out, err = run(capsys, root, "list", "writer")
    assert (status, err) == (0, "")
    assert out.splitlines()[-1] == f"    {ident('user', 'Likes short titles.')}  [in Git] Likes short titles."


def test_a_file_in_git_that_cannot_be_read_is_reported_and_left_out(root: Path, capsys) -> None:
    agent(root, "writer", memory=["Said in the overlay."])
    agent(root, "searcher", memory=["Cites the source."])
    public = review.memory_file.PUBLIC_DIR / "memory.yaml"
    public.write_text("not: a list\n", encoding="utf-8")
    tracked(root / review.memory_file.OVERLAY_DIR / "memory.yaml", ("Said in the overlay.", "all"))
    status, out, err = run(capsys, root)
    assert status == 0
    assert err == f"{public} must be a list of entries\n"
    assert "[in Git] Said in the overlay." in out
    assert "Cites the source." in out


def test_waiting_records_are_listed_oldest_first(root: Path, capsys) -> None:
    home = agent(root, "writer")
    stage(home, "9c0d1e2f", "add to memory: later", 200)
    stage(home, "5e6f7a8b", "add to user:\n  earlier", 100)
    (home / "pending" / "memory" / "1a2b3c4d.json").write_text("{", encoding="utf-8")
    status, out, err = run(capsys, root, "list", "writer")
    assert (status, err) == (0, "")
    assert out == f"writer\n{WAITING}    5e6f7a8b  add to user: earlier\n    9c0d1e2f  add to memory: later\n"


def test_a_learned_file_that_cannot_be_read_is_named(root: Path, capsys) -> None:
    home = agent(root, "writer", user=["Likes short titles."])
    path = home / "memories" / "MEMORY.md"
    path.write_bytes(b"One.\xff\xfe")
    status, out, err = run(capsys, root, "list", "writer")
    assert (status, err) == (0, "")
    assert out.splitlines()[-1] == f"  MEMORY.md: cannot be read, so the agent has nothing of it: {path}"
    assert "Likes short titles." in out


def test_agents_with_nothing_are_named_in_one_line(root: Path, capsys) -> None:
    agent(root, "creator", memory=[])
    agent(root, "assistant")
    assert run(capsys, root) == (0, "nothing learned: default, assistant, creator\n", "")


def test_the_named_agents_alone_are_listed_in_the_order_of_the_homes(root: Path, capsys) -> None:
    for name in ("assistant", "creator", "writer"):
        agent(root, name)
    assert run(capsys, root, "list", "writer", "assistant") == (0, "nothing learned: assistant, writer\n", "")


@pytest.mark.parametrize("args", [("list", "nobody"), ("remove", "nobody", "00000000")])
def test_an_unknown_agent_is_an_error(root: Path, capsys, args) -> None:
    with pytest.raises(SystemExit) as caught:
        run(capsys, root, *args)
    assert caught.value.code == 2
    assert "unknown agent: nobody" in capsys.readouterr().err


def test_one_entry_is_removed_and_the_rest_stays_byte_for_byte(root: Path, capsys) -> None:
    home = agent(root, "writer", memory=["One.", "Two,\nof two lines.", "Three."], user=["Likes short titles."])
    status, out, err = run(capsys, root, "remove", "writer", ident("memory", "Two,\nof two lines."))
    assert (status, err) == (0, "")
    assert out == f"removed {ident('memory', 'Two,' + chr(10) + 'of two lines.')} from writer's MEMORY.md: " \
        "Two,\nof two lines.\n"
    assert content(home, "MEMORY.md") == "One.\n§\nThree.".encode("utf-8")
    assert content(home, "USER.md") == b"Likes short titles."


def test_several_entries_are_removed_in_the_order_given_the_last_of_a_file_included(root: Path, capsys) -> None:
    home = agent(root, "writer", memory=["One.", "Two."], user=["Likes short titles."])
    ids = [ident("user", "Likes short titles."), ident("memory", "Two."), ident("memory", "One.")]
    status, out, err = run(capsys, root, "remove", "writer", *ids)
    assert (status, err) == (0, "")
    assert out == (
        f"removed {ids[0]} from writer's USER.md: Likes short titles.\n"
        f"removed {ids[1]} from writer's MEMORY.md: Two.\n"
        f"removed {ids[2]} from writer's MEMORY.md: One.\n"
    )
    assert (content(home, "MEMORY.md"), content(home, "USER.md")) == (b"", b"")


def test_the_root_home_is_default(root: Path, capsys) -> None:
    agent(root, "default", memory=["One.", "Two."])
    status, _, err = run(capsys, root, "remove", "default", ident("memory", "One."))
    assert (status, err) == (0, "")
    assert content(root, "MEMORY.md") == b"Two."


def test_the_same_id_twice_counts_once(root: Path, capsys) -> None:
    home = agent(root, "writer", memory=["One.", "Two."])
    removed = ident("memory", "One.")
    status, out, err = run(capsys, root, "remove", "writer", removed, removed)
    assert (status, err) == (0, "")
    assert out == f"removed {removed} from writer's MEMORY.md: One.\n"
    assert content(home, "MEMORY.md") == b"Two."


def test_an_unknown_id_beside_a_good_one_removes_nothing(root: Path, capsys) -> None:
    home = agent(root, "writer", memory=["One.", "Two."])
    status, out, err = run(capsys, root, "remove", "writer", ident("memory", "One."), "00000000")
    assert (status, out) == (1, "")
    assert err == "00000000 names no entry of writer: list again, it may have changed\n"
    assert content(home, "MEMORY.md") == "One.\n§\nTwo.".encode("utf-8")


def test_an_entry_changed_since_the_listing_has_another_id(root: Path, capsys) -> None:
    home = agent(root, "writer", memory=["One."])
    listed = ident("memory", "One.")
    agent(root, "writer", memory=["One, now changed."])
    status, out, err = run(capsys, root, "remove", "writer", listed)
    assert (status, out) == (1, "")
    assert err == f"{listed} names no entry of writer: list again, it may have changed\n"
    assert content(home, "MEMORY.md") == b"One, now changed."


def test_a_write_of_the_runtime_since_the_listing_survives(root: Path, capsys, monkeypatch) -> None:
    from tools.memory_tool import load_on_disk_store

    home = agent(root, "writer", memory=["One.", "Two."])
    _, listed, _ = run(capsys, root, "list", "writer")
    assert ident("memory", "One.") in listed
    monkeypatch.setenv("HERMES_HOME", str(home))
    assert load_on_disk_store().add("memory", "Written meanwhile.")["success"]
    monkeypatch.setenv("HERMES_HOME", str(root))
    status, _, err = run(capsys, root, "remove", "writer", ident("memory", "One."))
    assert (status, err) == (0, "")
    assert content(home, "MEMORY.md") == "Two.\n§\nWritten meanwhile.".encode("utf-8")


def test_a_refused_removal_is_reported_and_the_others_are_tried(root: Path, capsys, monkeypatch) -> None:
    from tools.memory_tool import MemoryStore

    home = agent(root, "writer", memory=["One.", "Two."])
    original = MemoryStore.remove

    def refuse_one(self, target, old_text, matched_entry=None):
        if matched_entry == "One.":
            return {"success": False, "error": "refused"}
        return original(self, target, old_text, matched_entry)

    monkeypatch.setattr(MemoryStore, "remove", refuse_one)
    ids = [ident("memory", "One."), ident("memory", "Two.")]
    status, out, err = run(capsys, root, "remove", "writer", *ids)
    assert (status, err) == (1, "refused\n")
    assert out == f"removed {ids[1]} from writer's MEMORY.md: Two.\n"
    assert content(home, "MEMORY.md") == b"One."
