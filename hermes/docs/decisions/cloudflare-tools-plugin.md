# Cloudflare runs on an upstream package, guarded here

Status: in force
Owner doc: docs/cloudflare-tools.md

## Decision

Engineer and Marketer reach Cloudflare, with API tokens the user creates (one
label per account), through the third-party package
craft-agent/cloudflare-tools, pinned to a release commit. Engineer writes;
Marketer reads the account, zones and analytics. The person's OpenCode loads the
same release from npm.

- **Its card is the package's, not `card.py`.** The package draws the card
  from what each write tool says the call will do, fitted to the surface, and
  pins what the card showed into the call. That is the guarantee `card.py`
  and a digest check give our own plugins, so its shape is accepted as it is.
- **A standing answer covers the tool and its targets, for every write.**
  "Always" or "session" lets later calls of that tool on the same zone,
  record or Worker run unasked, deletes and a purge of a whole zone included;
  the old plugin gave every 🚨 change a fresh key. The user answers "once" to
  a write they want asked again.
- **No zone mandates, no grants.** No scheduled
  job writes to Cloudflare, so the `grants` toolset stays off. Writes need a
  person who can answer the card; a standing answer never allows a write where
  nobody can answer.
- **The guard is ours.** `plugins/guards/cloudflare-tools-guard` refuses
  writes where no person can answer and every write of an inbound A2A request,
  blocks the ways around the tools and draws the progress lines. It names the
  reads explicitly, so a tool the package adds later counts as a write. A block
  from any plugin wins over the package's approve. The pin `requires` the
  guard, and the package's `require_plugins` setting names it, so the package
  refuses every write while the guard is not loaded; the profile validator
  refuses a config without either.
- **Researcher and Marketer run it read-only.** `read_only` registers no
  write tool and no write skill there, as their old action lists kept them to
  reads.
- **The tokens are secrets of the profiles that have the tools, and of no
  other.** The package reads the calling profile's secret scope, as Hermes'
  plugin contract asks, so each of those profiles gets the pairs of the keystow
  folder `hermes/cloudflare-tools/` from its own `secrets.command`.

## Why

One implementation serves every harness the person uses, with more of
Cloudflare than the old plugin covered (rules, Queues, Hyperdrive, Vectorize,
Turnstile, Access, Registrar). The package owns its tools, card and skills;
this repository keeps only the guard and the token's way into those profiles'
secrets.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` and
  `opencode/opencode.jsonc` together; a test keeps them equal.
- The package's skills are its own; nothing here repeats how the tools are
  used.
- Changing a token needs a gateway restart.
- The webhook tunnel's connector token is not the tools' and stays where
  [ops/services.md](../ops/services.md) "Webhook tunnel" keeps it.

## Do not

- Put the tokens in a shared folder, which every profile receives, or store
  them `explicit` (the helper takes `inject` items only).
- Name a read by a `_read` suffix in the guard, or let a new tool through
  until it is named.
- Turn on `grants` without a decision of its own.
