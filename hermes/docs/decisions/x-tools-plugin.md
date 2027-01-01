# X runs on an upstream package, guarded here

Status: in force
Owner doc: docs/x-tools.md

## Decision

Hermes reads X through the third-party package craft-agent/x-tools, pinned to a
release commit. The person's OpenCode loads the same release from npm.

- **Reads go to FxTwitter alone.** The package can fall back to a reading
  account, a sub-account's session cookies used outside the X API. None is set
  up, since X's automation rules forbid it. Lists, communities, protected
  accounts and the package's own searches are given up for that (`x_search`
  finds posts instead), and a read fails while FxTwitter is down.
- **The daily count is the package's and shared.** One count of FxTwitter
  reads serves every profile and OpenCode.
- **Every profile runs it read-only.** `read_only` registers no write tool and
  no write skill ([Profiles and toolsets](../x-tools.md#profiles-and-toolsets)):
  its one write, a post's media saved to the local disk, is selected by no
  agent. A profile that selects it gets the package's card, not `card.py`, which
  pins what it showed into the call.
- **No grants.** No scheduled job saves media, so the `grants` toolset stays
  off.
- **The guard is ours.** `plugins/guards/x-tools-guard` refuses the package's
  writes where no person can answer and every call of an inbound A2A request,
  blocks the ways around the tools and draws the progress lines. It names the reads
  explicitly, so a tool the package adds later counts as a write; Hermes' own
  `x_search` is named as foreign and left alone. The pin `requires` the guard,
  and the package's `require_plugins` setting names it.
- **The ranking watch is a script of this repository**, since the package has no
  counterpart for it.

## Why

One implementation serves every harness the person uses, and reads quotes,
conversations, timelines, followers and trends. The package owns its tools, card
and skills; this repository keeps only the guard, the settings and the ranking
watch.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` and
  `opencode/opencode.jsonc` together; a test keeps them equal. The package's
  engine serves a reading account alone, so it needs no install.
- Marketer reads the public counts of the user's posts, with no history kept
  between reads.

## Do not

- Set up a reading account without a decision of its own, or put its cookies in
  an environment variable or a layer `profile-secrets.sh` emits: every profile
  would hold them.
- Name a read by a `_read` suffix in the guard, or let a new x-tools tool
  through until it is named.
- Deny `x_*` as a pattern anywhere: it takes `x_search` with it.
- Turn on `grants` without a decision of its own.
