# Writing tools

A read-only inspector for Japanese text, used by Writer, and by the Assistant,
Engineer and Marketer for what they write themselves: notation, expression,
readability, outline and terms checks of a draft, and a comparison of a
revision against its original. Nothing is written and nothing asks a person.
It runs on the third-party package
[craft-agent/writing-tools](https://github.com/craft-agent/writing-tools), the
same release the person's OpenCode loads, and a dotconfig guard adds what this
setup requires of every plugin. It has no account and no network service. Why
the package: [decision](decisions/writing-tools-plugin.md). Writer uses it for
every Japanese text, as its operating contract says
(`agents/writer/config.example.yaml`). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                              | Home                                                                        | Reader       |
| -------------------------------------------------- | --------------------------------------------------------------------------- | ------------ |
| Tools, skill, engine                               | the package, installed at `~/.hermes/plugins/writing-tools`                 | each profile |
| The pinned release                                 | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py` | people       |
| Refusal where no person can answer, progress lines | `plugins/guards/writing-tools-guard`                                        | each profile |
| Settings (toolsets, read-only, spacing, guard)     | `plugins.entries.writing-tools.settings` in each profile's config           | each profile |
| How the inspection is read                         | the package's skill, `writing-tools:japanese-writing`                       | each profile |
| OpenCode                                           | `opencode/opencode.jsonc` (the npm package), same settings                  | OpenCode     |

One implementation serves both harnesses, and both pin the same release: a
test holds `external-plugins.json` and `opencode.jsonc` to one version.

## Tools and skill

`writing_text_read` is the one tool they hold:

- `inspect` runs the notation, expression, readability, outline and terms
  checks over a text.
- `compare` sets a revision against its `original` and reports numbers and
  names lost or added, hedges and stance endings.

It reports findings; it never edits a text and never decides acceptance. It
computes no score: the skill's diagnosis is qualitative, and the six 0–100
viewpoint scores of its thorough review are judgement, not output of the tool.

The package registers `japanese-writing` as `writing-tools:japanese-writing`
only while the `text` toolset is on; a profile loads it with
`skill_view(name="writing-tools:japanese-writing")`. The skill holds no house
style: it takes the request, then the target's conventions, then the package
settings, then the document's own consistency. The only conventions set here
are the spacing of Latin words and of units.

## Profiles and toolsets

Writer, the Assistant, Engineer and Marketer enable it: `writing-tools` and
`writing-tools-guard` in `plugins.enabled`, the toolset `writing-tools-text` in
`toolsets` and in `platform_toolsets.cli` and `cron` (a scheduled text is
checked as well), the Assistant's and Engineer's in `api_server` too. A private
overlay may give it to any other agent, set up as Writer's:
`test_core_agents.py` holds it to that.

| Setting (`plugins.entries.writing-tools.settings`) | Value                   |
| -------------------------------------------------- | ----------------------- |
| `toolsets`                                         | `[text]`                |
| `read_only`                                        | `true`                  |
| `language`                                         | `ja`                    |
| `latin_spacing`, `unit_spacing`                    | `spaced`                |
| `require_plugins`                                  | `[writing-tools-guard]` |

The `grants` toolset (`writing_grant_create`, `writing_grant_read`,
`writing_grant_revoke`) stays off, and `read_only: true` registers no write
tool. OpenCode loads the same options but `require_plugins`, which is
Hermes's own.

## Guard

The guard (`writing-tools-guard`) adds:

- **Progress lines** that show only the method of `writing_text_read`, never
  the manuscript; the grant tools show fixed labels.
- **No card where no person can answer.** Every `writing_*` tool that is not a
  read is refused under YOLO, `approvals.mode: off`, cron, a single query and
  the unattended platforms (`plugins/_shared/human_gate.py`).
- **Nothing for inbound A2A.** Every call of the package's tools, reads
  included, is refused for an inbound A2A request.

There are no terminal or file bypass rules: the package reaches no account or
network service. The pin `requires` the guard and `require_plugins` names it.

## Engine

The morphology rules need an engine: `writing-tools-cli engine install` builds
a uv venv under the package's state directory (default
`~/.local/state/writing-tools`, shared with OpenCode). Without it those rules
come back in `not_run` and the other checks still report. Installing it is the
person's one-time job, never the agent's (for example `npx -y -p
@craftsamo/writing-tools@<version> writing-tools-cli engine install`); it
needs Node 24 or later and `uv`.

## Install and update

`scripts/external-plugins.py install writing-tools` (from the live checkout)
installs the commit `scripts/external-plugins.json` pins; `status` compares it
with the installed one. Never install another commit by hand or link a
checkout.

A new release: change `version` and `commit` in `external-plugins.json` and the
npm version in `opencode.jsonc` together, run `install`, then restart the
gateway (`launchd/gateway-launchctl.sh restart`) and `opencode service
restart`.

## Setup

1. Run `../install.sh` on the merged checkout, so the guard is linked into
   `~/.hermes/plugins`. `require_plugins` refuses only writes: without the
   guard loaded, the read still registers and its progress line would show
   the manuscript.
2. Install the plugin (above) and, as the person, the engine.
3. Enable `writing-tools` and `writing-tools-guard` in the `plugins.enabled` of
   Writer, the Assistant, Engineer and Marketer (the profile validator refuses
   the first without the second, and without the guard in `require_plugins`),
   with `writing-tools-text` in `toolsets` and the platforms above, and the
   settings table above.
4. Restart the gateway, and check that `hermes -p <agent> plugins list` shows
   both plugins loaded for each of the four before it handles real text.
