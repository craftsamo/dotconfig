# Writer inspects text through an upstream package, guarded here

Status: in force
Owner doc: docs/writing-tools.md

## Context

Writer had an in-repo inspector plugin and a shared Japanese-writing skill of
its own, while the person's OpenCode had no equivalent. The package
craft-agent/writing-tools offers the same inspection for both harnesses.

## Decision

Writer inspects Japanese text through the third-party package
craft-agent/writing-tools, pinned to a release commit, instead of keeping an
inspector in this repository. The person's OpenCode loads the same release
from npm.

- **One inspector, maintained upstream.** OpenCode and Hermes run the same
  checks from one implementation; this repository keeps only the guard and the
  settings.
- **Read-only, grants off.** `read_only: true` registers no write tool and the
  `grants` toolset stays off. The package reaches no account or network
  service, so nothing it does needs a card.
- **A small guard.** The guard keeps manuscripts out of the progress lines and
  fails closed on any write a later release might add; it has no terminal or
  file bypass rules, since there is nothing to get around. What it does in
  detail: [writing-tools.md](../writing-tools.md#guard).
- **No house style except two spacing conventions.** The package's skill holds
  none: the request, the target's conventions, the package settings and the
  document's own consistency decide. Only spaced Latin words and spaced units
  are set (`latin_spacing`, `unit_spacing`).
- **The acceptance rubric stays its own.** The requester acceptance
  thresholds (90 per applicable axis, 92 mean), held by the Assistant's
  `writer-commissioning` technic
  ([profiles/writer.md](../profiles/writer.md)), are independent of the skill's
  qualitative diagnosis and of its thorough review's viewpoint scores, which
  are judgement, not computed and not an acceptance gate.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` and
  `opencode/opencode.jsonc` together; a test keeps them equal.
- The morphology engine is installed by the person; without it those rules
  report `not_run` and the rest of the inspection still runs.
- The package returns findings only, so a score or an acceptance verdict is
  never taken from it.

## Do not

- Turn on `grants` or drop `read_only` without a decision of its own.
- Let a non-read `writing_*` tool through the guard, or enable the plugin
  without the guard.
- Put a house style into the package settings beyond the two spacing keys.
- Read the skill's diagnosis or review scores as Writer's acceptance score.
