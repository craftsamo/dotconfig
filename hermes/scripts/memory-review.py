#!/usr/bin/env python3
"""Review what the agents learned by themselves, and take out of an agent's home what has been dealt with.

In a review each learned entry moves into the memory kept in Git, goes elsewhere, or is dropped; one that moved or was
dropped is then removed from the home of its agent.

    memory-review.py [--root DIR] list [AGENT ...]          what the agents learned (the default command)
    memory-review.py [--root DIR] remove AGENT ID [ID ...]  takes entries out of that agent's home

Run it with ``bin/hermes-python``. AGENT is a profile name, ``default`` the root home; the root is ``$HERMES_DIR`` or
``~/.hermes`` unless ``--root`` names another. An id names a text, so an entry that changed since it was listed has
another one. A removal goes through the runtime's own store, which takes the lock the agent's writes take and reads the
file again. Contract: docs/ops/memory.md.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
MEMORY_MODULE = SCRIPTS.parent / "plugins" / "context" / "tracked-memory" / "memory_file.py"
ID_CHARS = 8
# The id the runtime gives a write that waits for an answer.
RECORD_ID_RE = re.compile(r"[0-9a-f]{8}")
IN_GIT = "[in Git] "
# The column the text of a listed entry starts in: its indent, its id and two spaces.
TEXT_COLUMN = 4 + ID_CHARS + 2


def _load_sibling(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


manifestlib = _load_sibling("hermes_manifestlib", SCRIPTS / "manifestlib.py")
learned_memory = _load_sibling("hermes_learned_memory", SCRIPTS / "learned_memory.py")
memory_file = _load_sibling("hermes_tracked_memory_file", MEMORY_MODULE)


def entry_id(target: str, entry: str) -> str:
    return hashlib.sha256(f"{target}\n{entry}".encode("utf-8")).hexdigest()[:ID_CHARS]


def tracked_lines(root: Path) -> list:
    """The lines of the memory kept in Git. A file that cannot be read is reported and left out."""
    lines = []
    for _, path in memory_file.files(root):
        try:
            lines += memory_file.read(path)
        except memory_file.MemoryFileError as error:
            print(error, file=sys.stderr)
    return lines


def waiting_records(home: Path) -> list[tuple[str, str]]:
    """``(id, summary)`` of the memory writes that wait for an answer, oldest first."""
    found = []
    for path in sorted((home / "pending" / "memory").glob("*.json")):
        if not RECORD_ID_RE.fullmatch(path.stem):
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict) or record.get("id") != path.stem:
            continue
        created, summary = record.get("created_at"), record.get("summary")
        text = " ".join(summary.split()) if isinstance(summary, str) else ""
        found.append((created if isinstance(created, (int, float)) else 0, path.stem, text or "(no summary)"))
    return [(record_id, summary) for _, record_id, summary in sorted(found)]


def agent_block(home: Path, in_git: set[str]) -> list[str]:
    """The lines listed below an agent's name, none where it has nothing."""
    lines = []
    for store in reversed(learned_memory.stores(home)):
        if not store.readable:
            lines.append(f"  {store.path.name}: cannot be read, so the agent has nothing of it: {store.path}")
        if not store.entries:
            continue
        lines.append(f"  {store.path.name}: {store.used:,} of {store.limit:,} characters")
        for entry in store.entries:
            mark = IN_GIT if " ".join(entry.split()) in in_git else ""
            text = entry.replace("\n", "\n" + " " * TEXT_COLUMN)
            lines.append(f"    {entry_id(store.target, entry)}  {mark}{text}")
    records = waiting_records(home)
    if records:
        lines.append("  waiting for an answer in its chat (/memory approve <id> or /memory reject <id>):")
        lines += [f"    {record_id}  {summary}" for record_id, summary in records]
    return lines


def list_learned(root: Path, homes: list[tuple[str, Path]]) -> int:
    tracked = tracked_lines(root)
    nothing = []
    for agent, home in homes:
        block = agent_block(home, set(memory_file.lines_for(agent, tracked)))
        if block:
            print("\n".join([agent, *block]))
        else:
            nothing.append(agent)
    if nothing:
        print(f"nothing learned: {', '.join(nothing)}")
    return 0


def remove_entries(agent: str, home: Path, ids: list[str]) -> int:
    """Remove the named entries one by one, or none when an id names no entry."""
    named = {
        entry_id(store.target, entry): (store, entry)
        for store in learned_memory.stores(home)
        for entry in store.entries
    }
    wanted = list(dict.fromkeys(ids))
    unknown = [wanted_id for wanted_id in wanted if wanted_id not in named]
    for wanted_id in unknown:
        print(f"{wanted_id} names no entry of {agent}: list again, it may have changed", file=sys.stderr)
    if unknown:
        return 1

    def apply() -> int:
        from tools.memory_tool import load_on_disk_store

        memory = load_on_disk_store()
        status = 0
        for wanted_id in wanted:
            store, entry = named[wanted_id]
            # One at a time, as the runtime refuses a batch that empties a file; matched whole, so only this text goes.
            result = memory.remove(store.target, entry, entry)
            if result.get("success"):
                print(f"removed {wanted_id} from {agent}'s {store.path.name}: {entry}")
            else:
                print(result.get("error"), file=sys.stderr)
                status = 1
        return status

    return manifestlib.with_home(home, apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review what the Hermes agents learned by themselves.")
    parser.add_argument("--root", type=Path, help="the Hermes root (default: $HERMES_DIR or ~/.hermes)")
    parser.set_defaults(command="list", agents=[])
    commands = parser.add_subparsers(dest="command")
    listing = commands.add_parser("list", help="what the agents learned (the default)")
    listing.add_argument("agents", nargs="*", metavar="AGENT")
    removal = commands.add_parser("remove", help="take entries out of an agent's home")
    removal.add_argument("agent", metavar="AGENT")
    removal.add_argument("ids", nargs="+", metavar="ID")
    args = parser.parse_args(argv)

    root = args.root or manifestlib.hermes_dir()
    homes = dict(learned_memory.profile_homes(root))
    asked = [args.agent] if args.command == "remove" else args.agents
    for agent in asked:
        if agent not in homes:
            parser.error(f"unknown agent: {agent} (one of {', '.join(homes)})")
    if args.command == "remove":
        return remove_entries(args.agent, homes[args.agent], args.ids)
    return list_learned(root, [(agent, home) for agent, home in homes.items() if not asked or agent in asked])


if __name__ == "__main__":
    sys.exit(main())
