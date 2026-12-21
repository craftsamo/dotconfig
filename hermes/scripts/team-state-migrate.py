#!/usr/bin/env python3
"""team-state-migrate — dry run of the state migration of the agent team's switch.

At the switch the old profile homes move to a recovery location and fresh agent homes are made
(``hermes/agents/build.md`` "The switch"). This script reads the old homes against the state map
(``hermes/agents/state-map.yaml``, with the private overlay's own map merged in when the overlay is present)
and says what would be carried, seeded or left, so the person can review it first:

  * every top-level entry of each old home is classified by the map; what no row covers is listed as
    unmapped, for review;
  * each ``MEMORY.md`` entry and each learned skill gets a line in ``review.yaml`` for its new owner (an
    agent, or ``drop``); the owner an old home's own name suggests is filled in, and an entry that has none
    needs the person's answer. A rerun keeps the owners already filled in and adds or removes the rest;
  * ``report.json`` holds, per home and store, the rule, status, destination, and file count and bytes, with
    a checksum for the stores that would be carried or seeded; the sends the wallet's ledger leaves
    `unknown`, the work still in flight, and the homes the new state would be written to (with ``--to``).

  team-state-migrate.py --from DIR --work DIR [--to DIR]

``--from`` is the directory holding the old homes (each child directory is a home, named for its agent),
``--to`` the Hermes root the new homes are made under (``<root>/profiles/<agent>/``), and ``--work`` a
directory outside every Git work tree, ``--from`` and ``--to``, where the two files are written. Nothing is
written anywhere else: the old homes are only read (a store that stays, and an unmapped entry, are measured
and never opened) and nothing is created under ``--to``. ``--apply``, which carries the reviewed state into
the new homes, arrives later.

Exit status: 0 done (even when entries need review), 1 an error (each is printed), 2 usage.

Run on ``hermes-python`` (the map is read with Hermes' YAML reader).
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

# Nothing is written outside --work, so the sibling modules loaded below leave no bytecode beside themselves.
sys.dont_write_bytecode = True


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


state = _load_sibling("hermes_team_state", "team_state.py")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("--from", dest="source", metavar="DIR", required=True, help="the directory holding the old homes")
    parser.add_argument("--to", metavar="DIR", help="the Hermes root the new homes are made under (checked, never written)")
    parser.add_argument("--work", metavar="DIR", required=True, help="where review.yaml and report.json are written")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    result = state.dry_run(Path(args.source), Path(args.work), Path(args.to) if args.to else None)
    for error in result.errors:
        print(f"team-state-migrate: {error}", file=sys.stderr)
    if result.errors:
        return 1
    try:
        review_path, report_path = state.write_outputs(Path(args.work), result)
    except state.OutputError as exc:
        print(f"team-state-migrate: {exc}", file=sys.stderr)
        return 1
    print("\n".join(state.summary_lines(result.report, review_path, report_path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
