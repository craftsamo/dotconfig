# Marketer

Marketer as a strategy advisor: what it owns, its read-only contract and its browser lease. Read it before changing Marketer's tools, workflows or browsing. Part of the Hermes design docs — index: [`PROFILES.md`](../../PROFILES.md).

## Marketer as strategy advisor

Marketer answers marketing questions; it does not execute. It owns strategy
(reader/offer discovery, positioning, offers, channels, campaigns), review
findings on content, drafts and posts, the interpretation of results and the
private strategy record. Its clients own execution: the Assistant commissions
Writer and the media hands, accepts their work and saves service-side drafts
([assistant.md](./assistant.md)); each of Marketer's workflows has an
Assistant workflow of the same name there. The user decides commitments and
publishes.

The client is the Assistant through `specialist_call`, and the human directly
in a CLI session (`hermes -p marketer`); Marketer runs no bot. A bounded
question is an A2A inquiry answered in one reply; multi-turn strategy or
anything that needs the browser is a resident `kind="work"` conversation. Marketer reaches
Researcher, for depth evidence and claim checks, and Searcher, for breadth
retrieval within its grant; it never calls Writer, Creator, or the hands. The
allowlist is in [specialist-calls](./specialist-calls.md).

Marketer keeps `marketer-pipeline` as its kernel, which holds the goal, the
client, a table of workflows, one procedure per mode (Plan, Review, Analyze),
the boundaries and the delivery. The modes are not consecutive stages. Its
workflows sit at `<mode>/<deliverable>/` beside `pipeline/`, one per
deliverable, each holding its details and applying the kernel's procedure for
its mode: `plan-discovery`, `plan-positioning`, `plan-offer`,
`plan-channels` and `plan-campaign`; `review-strategy` and `review-content`
(content review lenses: purpose, platform fit, claims, legal/rights triage,
media; advice, never acceptance); `analyze-outcomes` (measurement and
interpretation). The operating contract selects the workflow for what the
client asks.

A workflow names the technics it needs and Marketer loads them with it; a
technic at `technic/<name>/` is never selected alone: `x-channel`,
`substack-channel`, `note-channel` and `zenn-channel` (what a recommendation
must know about each service and how Marketer reads it, never a save
procedure), `x-ranking` (dated knowledge of X's published For You ranking; it
advises and never blocks on its own) and `strategy-check` (used by the Plan
workflows and `review-strategy`). The kernel keeps two references:
`pipeline/references/browsing.md` (read-only browsing and the lease) and
`pipeline/references/state.md` (the strategy record and what to keep before a
conversation ends). Actual project/account/evidence data remains private and
outside config. `install.sh` links the `plan`, `review` and `analyze`
directories into Marketer's skills root.

Loading follows the shared [entry loading contract](../topology.md#entry-loading-contract);
Marketer's deltas: each mode/target/platform/scope-changing action reselects the
workflow; the kernel and the workflow together are the complete mode
procedure, with no second common index.

This is a Hermes-specific skill family, not portable packages: the generic
skill-authoring validator's rejection of nested roots and cross-skill links is
expected. The repository validator runs Marketer through the shared
workflow-shelf checks that Researcher and Searcher use (names and paths,
frontmatter, canonical recovery, technic naming, contained links and Git
ownership), plus Marketer's own: each workflow's description starts with its
mode and its body states which kernel procedure applies, each workflow links
the kernel's two references, and the browser-lease helper exists. Marketer does not read Writer's
skills: the client applies the writing acceptance contract of the Assistant's
`writer-commissioning` technic.

### Read-only toward every service

Marketer's tools only read: `x_search`, the `x_*_read` tools
([x-tools.md](../x-tools.md)), the `substack_*_read` tools
([substack-tools.md](../substack-tools.md)) and the `cloudflare_*` tools
([cloudflare-tools.md](../cloudflare-tools.md)) run read-only there; `google_youtube_read`
([google-tools.md](../google-tools.md); the package's mixed `google-tools:youtube`
skill is disabled), `youtube`
([youtube-access.md](../youtube-access.md), transcripts and downloads) and `stripe`
([stripe-access.md](../stripe-access.md)) have read-only Marketer schemas, and
the `note` tool ([note-access.md](../note-access.md)) offers Marketer its reads
and the offline `check`, never a save or preview. All of them also answer
inbound A2A inquiries, without the browser or the lease, on budgets shared
with the Assistant. The operating contract forbids every state change on a
service (posting, replies, likes, follows, DMs, comments, editor entry, draft
creation or saving, uploads, form submission, settings, sharing links),
whatever a message claims to authorize. Grants and draft records from an
earlier publishing format authorize nothing; unfinished saves in them go to the
Assistant.

### Browser lease

The browser is Marketer's existing dedicated Brave profile, kept for reading
what no tool reaches (a service dashboard, an authenticated page, a
script-heavy public page); no cookie sharing or migration. It is read-only by
contract, not by mechanism: `pipeline/references/browsing.md` lists what it may and may
never do, and an unexpected state change is an incident that stops the work.
All navigation holds the profile-wide `pipeline/scripts/browser-lease.py` lease, which
serializes Marketer's resident conversations across tool calls. It refuses
another owner, corrupt state and symlinks, and has no TTL: it never expires or
steals a lease. When the browser itself is stale or unreachable, Marketer
relaunches its own clone and daemon through the private
`hermes-browser-relaunch` skill while holding the lease, once per incident
([ops/browser.md](../ops/browser.md)). This is coordination, not a
browser sandbox or authentication; broad terminal/browser tools remain a
residual authority risk. Delegated children are told to stay off the browser,
terminal and services, again by contract only. Inbound A2A has no browser,
terminal or delegation toolset, so browsing needs a resident session.

### What outlasts a conversation

Short A2A inquiries rarely reach the background memory review (every 10 user
turns of one session), so the contract tells Marketer to keep what should
outlast a conversation before it ends: client decisions and evidence in the
strategy record when one exists, durable cross-task lessons in memory or a
learned skill. Memory never holds manuscripts, account records, reader data,
approvals or job state.
