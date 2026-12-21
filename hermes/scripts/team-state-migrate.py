#!/usr/bin/env python3
"""team-state-migrate — the state migration of the agent team's switch: a dry run, the run and its reconcile.

At the switch the old profile homes move to a recovery location and fresh agent homes are made
(``hermes/agents/build.md`` "The switch"). Without ``--apply`` or ``--reconcile`` this script is a dry run:
it reads the old homes against the state map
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

  team-state-migrate.py --from DIR --work DIR [--to DIR]              the dry run
  team-state-migrate.py --from DIR --work DIR --to DIR --apply        carry the reviewed state, then reconcile
  team-state-migrate.py --from DIR --work DIR --to DIR --reconcile    compare the old homes with the new ones

``--from`` is the directory holding the old homes (each child directory is a home, named for its agent),
``--to`` the Hermes root the new homes are made under (``<root>/profiles/<agent>/``), and ``--work`` a
directory outside every Git work tree, ``--from`` and ``--to``, where the dry run writes ``review.yaml`` and
``report.json``. The dry run writes nothing else: the old homes are only read (a store that stays, and an
unmapped entry, are measured and never opened) and nothing is created under ``--to``.

``--apply`` and ``--reconcile`` read the ``review.yaml`` and ``report.json`` the dry run wrote and never
rewrite them. ``--apply`` refuses (exit 1, nothing written under ``--to``) until the review file matches the
old homes and every line has an owner, the report still vouches for each carried store, no store needs
review, every new home a write needs is a real directory (no link at ``profiles``, at a home or below it),
``--to`` is outside any Git work tree, and no planned write conflicts with what is there or with another
planned write; it then creates files and appends memory entries in the new homes, never deleting or
overwriting anything, and reconciles. A clean rerun of ``--apply`` finds everything in place and writes
nothing under ``--to`` (it refreshes ``reconcile.json``). ``--reconcile`` only reads: it compares the
checksums of what was carried, finds each memory entry in its owner's ``MEMORY.md``, and warns where a file
exceeds the runtime's character limit. Both write ``reconcile.json`` into ``--work``.

Exit status: 0 done (even when entries need review), 1 an error or a refusal (each is printed), 2 usage,
3 the new homes do not reconcile with the old state (``--apply`` and ``--reconcile``).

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
applying = _load_sibling("hermes_team_state_apply", "team_state_apply.py")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("--from", dest="source", metavar="DIR", required=True, help="the directory holding the old homes")
    parser.add_argument("--to", metavar="DIR", help="the Hermes root the new homes are made under (written only by --apply)")
    parser.add_argument("--work", metavar="DIR", required=True, help="where review.yaml and report.json (and reconcile.json) are written")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="carry the reviewed state into the new homes, then reconcile (needs --to)")
    mode.add_argument("--reconcile", action="store_true", help="compare the old homes with the new ones, writing only reconcile.json (needs --to)")
    return parser


def _migrate(args: argparse.Namespace) -> int:
    """``--apply`` or ``--reconcile``: the refusals and errors, the report file, the summary and the exit status."""
    run = applying.apply if args.apply else applying.reconcile_only
    outcome = run(Path(args.source), Path(args.work), Path(args.to))
    for error in outcome.errors:
        print(f"team-state-migrate: {error}", file=sys.stderr)
    if outcome.errors:
        return 1
    try:
        path = applying.write_report(Path(args.work), outcome)
    except (state.OutputError, OSError) as exc:
        if args.apply:
            landed = applying.counts_text(outcome.report["plan"])
            print(f"team-state-migrate: apply finished its writes ({landed}) but could not write {applying.RECONCILE_FILE}: {exc}", file=sys.stderr)
        else:
            print(f"team-state-migrate: could not write {applying.RECONCILE_FILE}: {exc}; nothing was written under --to", file=sys.stderr)
        return 1
    print("\n".join(applying.summary_lines(outcome.report, path)))
    return 0 if outcome.ok else applying.EXIT_MISMATCH


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if (args.apply or args.reconcile) and not args.to:
        parser.error("--apply and --reconcile need --to")
    if args.apply or args.reconcile:
        return _migrate(args)
    result = state.dry_run(Path(args.source), Path(args.work), Path(args.to) if args.to else None)
    for error in result.errors:
        print(f"team-state-migrate: {error}", file=sys.stderr)
    if result.errors:
        return 1
    try:
        review_path, report_path = state.write_outputs(Path(args.work), result)
    except (state.OutputError, OSError) as exc:
        print(f"team-state-migrate: could not write the review file and the report: {exc}", file=sys.stderr)
        return 1
    print("\n".join(state.summary_lines(result.report, review_path, report_path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
