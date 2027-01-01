# Design docs — index

How this machine runs Hermes agents that work for one person. Each agent is a
profile of Hermes: a separate `HERMES_HOME` (`~/.hermes/profiles/<agent>/`) with its
own `config.yaml`, `SOUL.md`, skills and state, built from `agents/<agent>/`. The
person talks to each in its own chat in the Hermes app, and the agents ask each
other. The root home, `~/.hermes` itself, is the profile `default`: it hosts the one
gateway and owns no work.

This is the one index of the documentation. Start with
[`README.md`](./README.md) (entry point and commands) and
[`AGENTS.md`](./AGENTS.md) (rules for editing). Section names in the docs are
stable, so a pointer such as `docs/ops/skills.md "Skill placement"` keeps resolving.

## The agents (`agents/`)

| Doc                                      | Covers                                                                                      |
| ---------------------------------------- | ------------------------------------------------------------------------------------------- |
| [The team](./agents/README.md)           | who owns what, what each agent does and how, how they work together, what none of them does |
| [Sources and staging](./agents/build.md) | what an agent is built from, what the validator checks, trying a change before it is live   |

## Design docs (`docs/`)

| Doc                                                         | Covers                                                                                                         |
| ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| [Models, authentication and secrets](./docs/models-auth.md) | model and fallback chains, Console credit lanes, authentication inheritance, secrets layering                  |
| [Gateway and tracking](./docs/operations.md)                | the one gateway as a LaunchAgent: launcher, restart and stop, which tools a turn gets                          |
| [Session history](./docs/session-history.md)                | reading past OpenCode and Hermes sessions                                                                      |
| [Workspace layout](./docs/workspace-layout.md)              | where the Workspaces root is and which areas it holds                                                          |
| [Workspace repos](./docs/workspace-repos.md)                | the read-only view of the repositories                                                                         |
| [Screen listen](./docs/screen-listen.md)                    | hearing what an allowed app (Discord) plays on this Mac: the helper, its consent, bounds and the STT handoff   |
| [OpenCode tools](./docs/opencode-tools.md)                  | the package Engineer has its changes made with: its pin, its guard, its settings, and what else reads that guard |

## Access plugins (`docs/`)

Shared contract first: [Access plugins — common contract](./docs/access-common.md)
(risk acceptance, secret scoping, approval gate, bypass guard, shared setup).
Each doc then holds only its own deltas.

[Google](./docs/google-tools.md) · [GitHub](./docs/github-tools.md) ·
[WhatsApp](./docs/whatsapp-tools.md) ·
[Signal](./docs/signal-tools.md) · [Discord](./docs/discord-tools.md) ·
[Telegram](./docs/telegram-tools.md) · [X](./docs/x-tools.md) ·
[note](./docs/note-access.md) · [Substack](./docs/substack-tools.md) ·
[YouTube transcripts](./docs/youtube-access.md) · [Stripe](./docs/stripe-access.md) ·
[Cloudflare](./docs/cloudflare-tools.md) · [Web3](./docs/web3.md) ·
[Hyperliquid](./docs/hyperliquid.md) · [Writing tools](./docs/writing-tools.md) ·
[Desk tools](./docs/desk-tools.md)

## Mechanics (`docs/ops/`)

| Doc                                                  | Covers                                                                                    |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| [Install](./docs/ops/install.md)                     | installing the binary, secrets mechanics, capabilities and dependencies                   |
| [Tracking](./docs/ops/tracking.md)                   | what is tracked vs ignored, profiles and adopting one, cron                               |
| [Cron](./docs/ops/cron.md)                           | tracked jobs as `cron.d/<name>/` directories, cron-sync, orphans and adoption, local jobs |
| [Webhooks](./docs/ops/webhook.md)                    | tracked inbound routes as `webhook.d/<name>/` directories, the listener, webhook-sync     |
| [Hermes Mobile](./docs/ops/mobile.md)                | the gateway Webapp over Tailscale Serve, sign-in, app sessions' tools, push pairing       |
| [Group Chat rooms](./docs/ops/rooms.md)              | setting a room up and using it, routing, what a member can do, limits                     |
| [Kanban board](./docs/ops/kanban.md)                 | the cards agents hand each other: limits, seeing, stopping and releasing them             |
| [Skills](./docs/ops/skills.md)                       | where each kind of skill lies, what an agent writes itself, upstream skills               |
| [Memory](./docs/ops/memory.md)                       | what the agents remember: the lines kept in Git, what an agent learns, reviewing it       |
| [Plugins](./docs/ops/plugins.md)                     | enabling plugins, groups, media-stack configuration                                       |
| [Services](./docs/ops/services.md)                   | LaunchAgents, launchers, engine scripts, work continuity                                  |
| [Local TTS engines](./docs/ops/tts-engines.md)       | Qwen3-TTS and Irodori-TTS runtimes and voice registration                                 |
| [Audio tooling](./docs/ops/audio-tooling.md)         | speech-to-text chain, the local Stable Audio engine                                       |
| [Web search](./docs/ops/web-search.md)               | backends and tier pinning                                                                 |
| [Browser](./docs/ops/browser.md)                     | the per-profile Brave clone and attach                                                    |
| [Telegram markdown](./docs/ops/telegram-markdown.md) | the helper for a text that goes to Telegram's rich path, and its limits                   |

## Decisions (`docs/decisions/`)

Short records of why a design was fixed, for rules whose reason would otherwise
look arbitrary.

- **The team**: [Agent team](./docs/decisions/agent-team.md), whose design is
  [`agents/README.md`](./agents/README.md) ·
  [Core agents](./docs/decisions/core-agents.md) ·
  [Working together](./docs/decisions/working-together.md) ·
  [Contracts say once](./docs/decisions/contracts-say-once.md) ·
  [Questions stand alone](./docs/decisions/questions-stand-alone.md) ·
  [Memory in two layers](./docs/decisions/memory-in-two-layers.md) ·
  [Skill writes wait](./docs/decisions/skill-writes-wait.md) ·
  [One Creator](./docs/decisions/one-creator.md) ·
  [Engineer commissions from OpenCode](./docs/decisions/engineer-commissions-opencode.md) ·
  [Researcher's and the Assistant's models](./docs/decisions/researcher-fable-assistant-astra.md)
- **What asks, and what holds**:
  [Approvals by reversibility](./docs/decisions/approvals-by-reversibility.md) ·
  [Approval tiers](./docs/decisions/approval-tiers.md) ·
  [Checks are not approvals](./docs/decisions/checks-are-not-approvals.md) ·
  [Sandboxed shell](./docs/decisions/sandboxed-shell.md) ·
  [Drive upload encryption](./docs/decisions/drive-upload-encryption.md)
- **Packages**: [Google](./docs/decisions/google-tools-plugin.md) ·
  [GitHub](./docs/decisions/github-tools-plugin.md) ·
  [WhatsApp](./docs/decisions/whatsapp-tools-plugin.md) ·
  [Signal](./docs/decisions/signal-tools-plugin.md) ·
  [Discord](./docs/decisions/discord-tools-plugin.md) ·
  [Telegram](./docs/decisions/telegram-tools-plugin.md) ·
  [X](./docs/decisions/x-tools-plugin.md) ·
  [Substack](./docs/decisions/substack-tools-plugin.md) ·
  [Cloudflare](./docs/decisions/cloudflare-tools-plugin.md) ·
  [Writing](./docs/decisions/writing-tools-plugin.md) ·
  [Desk](./docs/decisions/desk-tools-plugin.md) ·
  [OpenCode](./docs/decisions/opencode-tools-plugin.md)
- **Hyperliquid**: [Strategies](./docs/decisions/hyperliquid-strategies.md) ·
  [Mandates](./docs/decisions/hyperliquid-mandates.md) ·
  [Breaker](./docs/decisions/hyperliquid-breaker.md) ·
  [USDC through CCTP](./docs/decisions/hyperliquid-cctp.md)
- **Ways in and providers**: [Mobile access](./docs/decisions/mobile-access.md) ·
  [No Antigravity client](./docs/decisions/antigravity-provider.md)
- **Shared skills**:
  [The motion vocabulary stays rule-free](./docs/decisions/storyboard-vocabulary-rule-free.md)
