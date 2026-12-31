# Substack runs on an upstream package, guarded here

Status: in force
Owner doc: docs/substack-tools.md

## Decision

Hermes reaches the user's Substack account through the third-party package
craft-agent/substack-tools, pinned to a release commit, instead of the retired
dotconfig plugin substack-access. The person's OpenCode loads the same release
from npm.

- **Its card is the package's, not `card.py`.** Every write is held by the
  package's own `pre_tool_call` card, which pins what it showed into the call.
  Creating a draft, a small change to an unscheduled draft and cancelling a
  release name the publication as their target; a new body, a local image, a
  release and a Note ask every time.
- **No grants.** No scheduled job writes to Substack, so the `grants` toolset
  stays off and `unattended` unset: a write needs a person who can answer, but
  for a new draft in a Kanban run on an answer that person kept
  ([approval gate](../access-common.md#approval-gate)).
- **The guard is ours.** `plugins/guards/substack-tools-guard` refuses every
  tool not named as a read where no person can answer (but for that draft) and
  for an inbound A2A request, lets inbound A2A read only through the Marketer in
  its own home, blocks the ways around the tools and draws the progress lines.
  The pin `requires` the guard, and the package's `require_plugins` setting names
  it.
- **One profile writes, by toolset selection.** Writer has all seven toolsets;
  the others have reads alone, with `read_only`, which registers no write tool
  and no write skill
  ([Profiles and toolsets](../substack-tools.md#profiles-and-toolsets)).
- **The cookies sit in the package's state file.** The package reads a cookie
  file (mode 600) or a `SUBSTACK_TOOLS_COOKIES_*` variable, never a profile's
  secret scope. A variable would put them in the gateway's process environment
  for every profile, so the person writes the file from the Keychain item,
  which stays the original, with the package's `login` command. A copy on disk
  under the user's state directory is accepted, with the guard keeping the
  terminal and file tools out of it.
- **A confirmation is a person's command.** When Substack wants the person
  confirmed before a release, `substack-tools-cli confirm` takes the emailed
  code at a hidden prompt. No profile asks for the code or runs the command.

## Why

One implementation serves every harness the person uses, with wider tests
upstream and no Python engine or venv to keep here. The package owns its
tools, card, pacing and skills; this repository keeps only local policy: the
guard, the settings and the profile split.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` and
  `opencode/opencode.jsonc` together; a test keeps them equal.
- New cookies need `substack-tools-cli login` after the Keychain item changes.
- A release can be refused until the person runs `substack-tools-cli confirm`.
- A draft with a local image asks every time; an "always" covers only the
  writes that name the publication.

## Do not

- Put the cookies in a profile's or the gateway's environment.
- Name a read by a `_read` suffix in the guard, or let a new substack-tools
  tool through until it is named.
- Turn on `grants` or `unattended` without a decision of its own.
- Let a profile or an OpenCode run call the package's CLI.
- Open inbound A2A reads to a profile other than the Marketer.
