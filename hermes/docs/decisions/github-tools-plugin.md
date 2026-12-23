# GitHub runs on an upstream package, guarded here

Status: in force
Owner doc: docs/github-tools.md

## Decision

The Assistant reaches GitHub through the third-party package
craft-agent/github-tools, pinned to a release commit, instead of a dotconfig
plugin of its own. The person's OpenCode loads the same release from npm.

- **Its card is the package's.** The package draws a card per write from what
  the tool says the call will change, and pins what it showed into the call;
  the call fails as stale when the target changed. That is the guarantee
  `card.py` and a digest check give our own plugins, so its shape is accepted
  as it is.
- **A standing answer covers the tool and its target.** "Always" or "session"
  on a write lets later calls of that tool on that repository or board run
  unasked, unlike the `approval_tier.py` default, which repeats only the exact
  request. The package keeps that grain on purpose: every harness it serves
  remembers an answer per tool and target, and saved answers are listed and
  revocable. The user answers "once" to a write they want asked again.
- **No mandates.** The package stays neutral across harnesses, so it knows no
  mandate. A card per write, with a "session" answer for a job's routine
  updates, replaces them. The bound mandates gave by tier is now the user's
  choice of answer plus the guard's refusals.
- **The guard is ours.** `plugins/guards/github-tools-guard` refuses writes
  where no person can answer and every call from an inbound A2A request,
  blocks the terminal's `gh` writes and the ways around the tools, and draws
  the progress lines. A block from any plugin wins over the package's
  approve, so the guard holds whatever the package does, as long as it is
  loaded: the package's handler does not refuse by itself, so the pin
  `requires` the guard and the profile validator refuses a config that
  enables the package without it.
- **The package itself refuses writes while the guard is not loaded.**
  Enabled is not loaded: a guard that fails to load would leave the package
  running unguarded. The package's `require_plugins` setting names
  `github-tools-guard`, and while Hermes has not loaded it every write is
  refused before it is approved. The pin's `requires_setting` makes the
  validator refuse a config that does not name the guard there.
- **Grants stay off on both sides.** Hermes leaves the `grants` toolset and
  `unattended` unset, and OpenCode lists its toolsets instead of `all`, so no
  GitHub write runs where no person can answer.
- **A run writes GitHub for one owner; its caller writes the rest.** On the
  person's own repositories an OpenCode run opens its pull requests and keeps
  its unit's issue current, by rules that name that owner; any other
  `github_*` request of a run can only be rejected. Its caller writes
  everything else on its own cards: a plan's issues, another owner's pull
  requests, a merge, a release
  ([approvals-by-reversibility.md](approvals-by-reversibility.md),
  [opencode-tools decision](opencode-tools-plugin.md)).
- **Its skills arrive whole.** The package registers every skill it ships;
  the Assistant's conventions are its own technics, which point to them.

## Why

One implementation serves every harness the person uses, and its card was
built for this. A write that needs a person's answer is simpler to reason
about than a write whose bounds were fixed in advance.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` and
  `opencode/opencode.jsonc` together; a test keeps them equal.
- Widening what a run may write beyond the one owner, or approving a run's
  request for the caller, opens GitHub writes with no card where the decision
  keeps one.
- Mandates for Hyperliquid and gcloud are unchanged.
