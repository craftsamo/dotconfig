# Profiles and design docs — index

> **The gateway runs the agent team**: its design is
> [`agents/README.md`](./agents/README.md). Below, the docs that describe the
> profiles themselves (the topology, the specialist calls, one per profile, the
> commissioning) still describe the setup from before the switch, until it is
> removed. The docs of the tools, models and mechanics hold for both.

How this machine runs several Hermes agents that cooperate: one messaging
**front door** a human talks to (the Assistant in the Hermes app), plus named
**worker** profiles it delegates to in the background (Creator, Marketer,
Writer, Researcher, Searcher and the three media hands image-creator,
video-creator and audio-creator). A profile is a separate `HERMES_HOME`
(`~/.hermes/profiles/<name>/`) with its own `config.yaml`, `SOUL.md`, skills and
state; the default profile is `~/.hermes` itself.

This is the one index of the documentation. Start with
[`README.md`](./README.md) (entry point and commands) and
[`AGENTS.md`](./AGENTS.md) (rules for editing). Section names in the docs are
stable, so a pointer such as `docs/topology.md "Toolsets"` keeps resolving.

## Design docs (`docs/`) — what each one decides

| Doc                                                                                          | Covers                                                                                                        |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| [Topology](./docs/topology.md)                                                               | gateway and A2A graph, the profile roster, toolsets, how entry skills load, candidate rollout and cutover     |
| [Specialist calls](./docs/profiles/specialist-calls.md)                                      | `specialist_call` / `specialist_session`: completion, deadlines, ownership, work continuity, failure handling |
| [OpenCode tools](./docs/opencode-tools.md)                                                   | how an agent drives OpenCode (none does now): the opencode-tools plugin, its settings, rendered-UI checks     |
| [Assistant](./docs/profiles/assistant.md)                                                    | quality gate, visual design, creative early delivery, workflow routing, app conversations and reports         |
| [Researcher and Searcher](./docs/profiles/research.md)                                       | research and search dialogue, entries and status                                                              |
| [Writer](./docs/profiles/writer.md)                                                          | the writing kernel and workflows, craft and independent editorial QA, the Japanese inspector                  |
| [Creator](./docs/profiles/creator.md)                                                        | Creator as creative advisor: kernel, workflows, boundaries, model                                             |
| [Marketer](./docs/profiles/marketer.md)                                                      | Marketer as strategy advisor: read-only toward services, browser lease, what outlasts a conversation          |
| [Hands commissioning](./docs/broker.md)                                                      | who does what between Assistant, Creator and hands; references each side owns; approvals, budget, consent     |
| [Hands overview](./docs/hands/overview.md)                                                   | skill tree, the form, handoff message, media craft knowledge, vision window                                   |
| [Image hands](./docs/hands/image.md)                                                         | image-creator families: generation, icon/emoji/mascot, reimagine, card, kit, diagram, pixel art, illustration |
| [Video hands](./docs/hands/video.md)                                                         | video-creator families: ad, music video, tour, explainer, promotion, story, master, clip, pixel animation     |
| [Audio hands](./docs/hands/audio.md)                                                         | audio-creator families: speech and character voices, SFX, music, mix                                          |
| [Models, authentication and secrets](./docs/models-auth.md)                                  | model and fallback chains, Console credit lanes, authentication inheritance, secrets layering                 |
| [Gateway and tracking](./docs/operations.md)                                                 | the gateway LaunchAgent mechanics and what is tracked                                                         |
| [Session history](./docs/session-history.md)                                                 | reading past OpenCode and Hermes sessions                                                                     |
| [Workspace layout](./docs/workspace-layout.md)                                               | where the Workspaces root is and which areas it holds                                                         |
| [Workspace drafts](./docs/workspace-drafts.md), [Workspace repos](./docs/workspace-repos.md) | the read-only workspace reports                                                                               |
| [Screen listen](./docs/screen-listen.md)                                                     | hearing what an allowed app (Discord) plays on this Mac: the helper, its consent, bounds and the STT handoff  |

## Access plugins (`docs/`)

Shared contract first: [Access plugins — common contract](./docs/access-common.md)
(risk acceptance, secret scoping, approval gate, bypass guard, shared setup).
Each doc then holds only its own deltas.

[Google](./docs/google-tools.md) · [GitHub](./docs/github-tools.md) ·
[Git](./docs/git-tools.md) ·
[WhatsApp](./docs/whatsapp-tools.md) ·
[Signal](./docs/signal-tools.md) · [Discord](./docs/discord-tools.md) ·
[Telegram](./docs/telegram-tools.md) · [X](./docs/x-tools.md) ·
[note](./docs/note-access.md) · [Substack](./docs/substack-tools.md) ·
[YouTube transcripts](./docs/youtube-access.md) · [Stripe](./docs/stripe-access.md) ·
[Cloudflare](./docs/cloudflare-tools.md) · [Web3](./docs/web3.md) ·
[Hyperliquid](./docs/hyperliquid.md) · [Writing tools](./docs/writing-tools.md) ·
[Desk tools](./docs/desk-tools.md)

## Mechanics (`docs/ops/`)

| Doc                                            | Covers                                                                                    |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------- |
| [Install](./docs/ops/install.md)               | installing the binary, secrets mechanics, capabilities and dependencies                   |
| [Tracking](./docs/ops/tracking.md)             | what is tracked vs ignored, profiles and adopting one, cron                               |
| [Cron](./docs/ops/cron.md)                     | tracked jobs as `cron.d/<name>/` directories, cron-sync, orphans and adoption, local jobs |
| [Webhooks](./docs/ops/webhook.md)              | tracked inbound routes as `webhook.d/<name>/` directories, the listener, webhook-sync     |
| [Hermes Mobile](./docs/ops/mobile.md)          | the gateway Webapp over Tailscale Serve, sign-in, app sessions' tools, push pairing       |
| [Group Chat rooms](./docs/ops/rooms.md)        | setting a room up and using it, routing, what a member can do, limits                     |
| [Kanban board](./docs/ops/kanban.md)           | the cards agents hand each other: limits, seeing, stopping and releasing them             |
| [Skills](./docs/ops/skills.md)                 | skill placement, skills, worker terminal approvals                                        |
| [Memory](./docs/ops/memory.md)                 | what the agents remember: the lines kept in Git, what an agent learns, reviewing it       |
| [Plugins](./docs/ops/plugins.md)               | enabling plugins, groups, media-stack configuration                                       |
| [Services](./docs/ops/services.md)             | LaunchAgents, launchers, engine scripts, work continuity                                  |
| [Local TTS engines](./docs/ops/tts-engines.md) | Qwen3-TTS and Irodori-TTS runtimes and voice registration                                 |
| [Audio tooling](./docs/ops/audio-tooling.md)   | speech-to-text chain, audio hands tooling, Stable Audio runtime                           |
| [Web search](./docs/ops/web-search.md)         | backends and tier pinning                                                                 |
| [Browser](./docs/ops/browser.md)               | the per-profile Brave clone and attach                                                    |

## Decisions (`docs/decisions/`)

Short records of why a design was fixed, for rules whose reason would otherwise
look arbitrary:
[Creator family model split](./docs/decisions/creator-family-model-split.md) ·
[Explainer structure approval](./docs/decisions/explainer-structure-approval.md) ·
[Storyboard vocabulary stays rule-free](./docs/decisions/storyboard-vocabulary-rule-free.md) ·
[Hyperliquid strategies](./docs/decisions/hyperliquid-strategies.md) ·
[Hyperliquid breaker](./docs/decisions/hyperliquid-breaker.md) ·
[No Antigravity client](./docs/decisions/antigravity-provider.md) ·
[Drive upload encryption](./docs/decisions/drive-upload-encryption.md) ·
[Approval tiers](./docs/decisions/approval-tiers.md) ·
[Approvals by reversibility](./docs/decisions/approvals-by-reversibility.md) ·
[Checks are not approvals](./docs/decisions/checks-are-not-approvals.md) ·
[Telegram tools](./docs/decisions/telegram-tools-plugin.md) ·
[Discord tools](./docs/decisions/discord-tools-plugin.md) ·
[WhatsApp tools](./docs/decisions/whatsapp-tools-plugin.md) ·
[Cloudflare tools](./docs/decisions/cloudflare-tools-plugin.md) ·
[X tools](./docs/decisions/x-tools-plugin.md) ·
[Google tools](./docs/decisions/google-tools-plugin.md) ·
[Substack tools](./docs/decisions/substack-tools-plugin.md) ·
[Writing tools](./docs/decisions/writing-tools-plugin.md) ·
[Desk tools](./docs/decisions/desk-tools-plugin.md) ·
[OpenCode tools](./docs/decisions/opencode-tools-plugin.md) ·
[Mobile access](./docs/decisions/mobile-access.md) ·
[Assistant workflows and technics](./docs/decisions/assistant-workflows-and-technics.md) ·
[Contracts say once](./docs/decisions/contracts-say-once.md) ·
[Core agents](./docs/decisions/core-agents.md) ·
[One Creator](./docs/decisions/one-creator.md) ·
[Engineer works itself](./docs/decisions/engineer-works-itself.md) ·
[Sandboxed shell](./docs/decisions/sandboxed-shell.md) ·
[Questions stand alone](./docs/decisions/questions-stand-alone.md) ·
[Skill writes wait](./docs/decisions/skill-writes-wait.md) ·
[Memory in two layers](./docs/decisions/memory-in-two-layers.md) ·
[Working together](./docs/decisions/working-together.md) ·
[Agent team](./docs/decisions/agent-team.md), whose design is
[`agents/README.md`](./agents/README.md).
