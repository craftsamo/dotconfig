# Specialist calls and work continuity

How callers open, continue and close conversations with specialists and hands
(`plugins/orchestration/specialist-call`), and what survives a failure. Read it
before changing call, wait, cancel or deadline behavior. Part of the Hermes
design docs — index: [`PROFILES.md`](../../PROFILES.md). Install/enable steps
live in [`ops/plugins.md`](../ops/plugins.md) "Transports". How a caller uses
the two tools while working is the plugin skill
`specialist-call:manage-conversations`
(`plugins/orchestration/specialist-call/skills/manage-conversations/`),
registered for every caller on the roster; this page is the contract behind it.

## Specialist calls

The shared plugin exposes the `specialist` toolset to assistant, creator and
marketer; it is their only outbound path (the raw `a2a_*` tools stay off, see
[topology](../topology.md) "Toolsets"). Each caller has an explicit
`specialist_call.resident_targets` allowlist:

| Caller    | Targets                                                                                                    |
| --------- | ---------------------------------------------------------------------------------------------------------- |
| assistant | creator, marketer, writer, researcher, image-creator, video-creator, audio-creator; searcher resident-only |
| creator   | researcher; searcher resident-only                                                                         |
| marketer  | researcher; searcher resident-only (keeps inbound A2A for its clients)                                     |

A caller may call a target only when both the plugin's roster and the caller's
`resident_targets` name it: the roster is code (`TARGETS`), so editing a
profile's config never widens its reach. A profile that exists only in the
private overlay joins through `local_targets.json` in the plugin's data
directory, `~/.hermes/plugin-data/specialist-call/` (the overlay links it
there; nothing lands in this tree): `{"<caller>": ["<target>", …]}`
adds callers and targets to the roster and never removes any; a malformed file
adds nothing. Like `TARGETS` it is read once when the plugin loads, so a later
write changes nothing until a gateway restart. The tracked tree names no such
profile. Such a profile serves
A2A like the tracked workers: `scripts/profile-secrets.sh` grants the
localhost peer identity to every profile but the Assistant and the root one.

Short inquiries use an allowed target's existing `a2a_agents` RPC endpoint when
one exists; no endpoint is ever discovered from model text or a supplied URL.
Work always uses the resident script (`assistant/scripts/resident-session.sh`).
The plugin is its only caller: no profile is told to run it, so a profile
outside the roster (default included) opens no resident session.

Call `specialist_call(target, message, kind="inquiry"|"work")`, then continue
with the same `target`, the returned `conversation_id` and the next `message`;
route and target stay pinned for the conversation. `inquiry` is for free,
bounded, single-reply requests; `work` is for metered, multi-turn or long work.
Pass purpose/consumer/constraints/budget for Researcher/Searcher framing, or the
explicitly authorized settled brief for execution, and preserve any released
unit, inputs, permissions and grant unchanged. Transport selection grants no
authority or budget. `kind="reconcile"` is the only call an interrupted
conversation accepts (see "Failure and reconciliation").

`specialist_session` (`status`, `list`, `wait`, `cancel`, `close`, `reconcile`)
works only in the same originating session and profile. The registry lives under
the caller's real Hermes home in `specialist-sessions/`.

### Parallel conversations, wait and cancel

Independent conversations run in parallel; one conversation never does (its
lock refuses a second turn). Each originating session may have at most
`specialist_call.max_active` conversations accepted or running; a call over the
cap dispatches nothing. An optional `group` label ties a batch together for
`wait` and for the `group_progress` in each completion.

- **Launch.** Live callers (Telegram, Discord and Hermes app chats, see
  "Completion and deadlines") are always background. A CLI caller passes
  `wait=false` to get the `conversation_id` at once (upstream runs plugin tools
  one at a time, so a parallel batch would not launch in parallel); the runner stays its child,
  so it dies with a one-shot caller — collect before the turn ends.
- **`wait`** blocks without model turns until the work settles, the limit
  passes, or a new user message / interrupt arrives; it never stops a
  specialist. Its limit is the smallest of `specialist_call.wait_timeout`, the
  request, the caller's tool deadline minus 30 s and the inherited resident
  deadline. For a live caller it marks settled completions consumed so they do
  not return as extra turns (best effort).
- **`cancel`** stops a resident turn. Not yet picked up: cancelled in place,
  nothing ran. Otherwise it leaves a stop request for the runner that owns the
  turn; only that runner signals its group: TERM the shell once, which forwards
  it to the turn client (`resident-turn.py`), and `KILL_GRACE` for the client to
  interrupt the turn inside the gateway and come back with the receipt's
  verdict, then kill the rest. Gateway `/stop` reaping may SIGKILL the runner
  before it records the stop: such a conversation stays `running`/`unknown` and
  goes through `reconcile`.
- **`cancelled`** requires the client's 143 — the gateway's receipt for that
  turn went terminal after the interrupt — and the group confirmed gone (else
  `unknown`); the runner then removes only its own dead shell's lock. It is the
  one stopped state a conversation may continue from: the next `specialist_call`
  with a corrected message resumes the same Hermes session, and the handoff says
  the step in flight has unknown effects. A turn that finished before the stop
  reached it stays `completed`. A2A inquiries cannot be cancelled. Nested
  children (a Creator's Researcher call) are not part of the confirmed group:
  their own runners stop them on parent death, as `unknown` on the nested side.
  A cancelled reconcile turn returns to `interrupted`, so cancelling never
  reopens work.
- **The turn runs inside the multiplex gateway**, not in a CLI process: the
  resident script submits it through the gateway's own client protocol and
  keeps the admission's receipt, which is what the stop proof rests on. A
  client killed before it could report (the group is gone, the exit is not 143) proves nothing about the turn, so that cancel ends `unknown` and goes
  through `reconcile`.

### Completion and deadlines

Live contexts use the official terminal background completion notification: the
call returns the accepted job and the completion arrives later as a turn of the
same conversation. A context is live only when the plugin verifies all of: a
task-local profile home, an engaged session context, a matching profile, the
route key and chat id, and async delivery support. Which surfaces qualify:

| Context (`HERMES_SESSION_PLATFORM` / source)                                                                | Path                                                  |
| ----------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| `telegram`, `discord` (source empty or the same)                                                            | live                                                  |
| Hermes app chat: gateway-hosted `local`, source empty, launch policy source `gui` (Mobile, Webapp, Desktop) | live                                                  |
| `local` with no policy or a `cli` / `tui` policy (a CLI or TUI as gateway client), `cli`, empty             | synchronous; `wait=false` detaches with no completion |
| `a2a` inbound                                                                                               | synchronous inquiry only                              |
| any other platform or source                                                                                | refused, nothing launched                             |

An app chat's completion is a turn of that chat's conversation: with the app
connected it runs there, and with it disconnected the gateway still runs it
while the conversation is open; a conversation the user closed or reset
(`/new`, exit) keeps the result as a note on that conversation, never in
another. A TUI or CLI as gateway client stays synchronous until the same
verification is made for its policy.

A multiplex gateway must provide an explicit task-scoped home;
unbound routing or ambiguous multiplex flags fail closed. Check completions for
secondary profiles in a topic that existed before the last gateway restart: a
restored session is the case that breaks, a fresh topic hides it. Check an app
chat the same way: a conversation restored after a gateway restart, opened in
the app, and a call from it that completes while the app is closed.

CLI callers — including creator nested under the assistant's resident child —
wait for a short-lived runner with a maximum 5400-second deadline (the
`TURN_TIMEOUT` shared by `resident-session.sh` and the plugin). The resident
script's turn client enforces that deadline itself: it interrupts the turn
inside the gateway and exits `124` once the receipt confirms the stop, so an
outer turn that reaches its deadline stops, and the interrupt reaches the
nested calls its tools were waiting on. Nested calls do not inherit the outer
wall-clock deadline as a value: the shell's environment never reaches plugin
code inside the gateway (the gateway's own environment is never read for it),
so a nested call gets its own `TURN_TIMEOUT`, bounded by the caller's tool
deadline and `wait_timeout`; the opencode-tools guard's reconcile-only rule
cannot see the turn kind either, so OpenCode is refused to any profile that is
also a specialist target ([opencode-tools.md](../opencode-tools.md)). If the caller dies, the runner terminates its resident
process group, preserves an `unknown` result and exits; a nested runner's
parent is the gateway, so it outlives its outer turn until its own deadline.
Resident exit `143` (INT/TERM, `status: interrupted`) and `124` (deadline) are
never proof of completion, only of the stop.

`specialist_call` is a blocking tool for those CLI callers, so the caller's
generic tool deadline (`timeouts.tools.sequential_call`, default 420 s) would cut
it long before the runner's 5400 s and degrade it into `specialist_session`
polling. `creator` and `marketer` (CLI callers of long Researcher turns)
therefore set `sequential_call` / `concurrent_batch` to 5460 — the runner
deadline plus its cleanup allowance. The key applies to every tool of that
profile. Live
launches (Telegram, Discord, app chats) are background completions and never hit this deadline; a `wait` does,
so the Assistant sets `wait_timeout: 900` (wait in place up to 15 min, then
report progress and collect the rest by notification) under a 960 s tool
deadline, which must stay above `wait_timeout` + 30 s. `/stop` releases a stuck
tool.

Plugin tools that block on a send size their own deadline under the Assistant's
960 s, so they fail with their own error instead of being cut by the generic
one: `whatsapp-tools` gives `whatsapp_file_send` 330 s (a file send takes at most
280 s). Peer `a2a_agents` entries keep `timeout: 310`, because the 120 s caller
default undercuts the 300 s server reply window.

A2A inbound permits only synchronous inquiries and rejects `work` before launch;
it is not a durable queue.

### Ownership

Gateway ownership uses the framework-dispatched agent session ID and the gateway
turn's session ID, never a model argument or a process-environment fallback.
Resetting a chat does not grant access to its previous specialist conversations.
A live caller's owner record also carries the gateway turn's session id
(`turn_session_id`), so a cached agent that survives a reset reaches nothing of
the old conversation; an app chat's owner carries a `surface` mark besides. An
app conversation opened before app chats were live has neither: it stays
readable by the app chat of the same profile, session and route, and by no
other caller. A completion never wakes a different conversation: the gateway
pins it to the session that launched the process, so after `/new` it is dropped
or kept as a note on the closed one.

## Shared work continuity

Continuity is implemented in the plugin, not an upstream patch. Each new
conversation retains its untruncated initial agent request, and each turn has a
private `.handoff` record. Only the current request is actionable; history
supplies constraints only, never another production run or regrant. Runtime
attribution and request hashes are not human-approval authentication.

## Failure and reconciliation

- `close` is bookkeeping, not cancellation; `cancel` is the stop.
- A caller-requested, runner-confirmed `cancelled` turn may be continued (see
  "Parallel conversations, wait and cancel"); nothing else that stopped early is.
- An uncertain transport result or an interrupted runner is never retried,
  reclaimed or moved to another backend automatically: inspect retained
  status/logs and reconcile manually.
- Proven pre-dispatch failures (terminal rejection, invalid configuration,
  DNS/refused connections, spawn failures) are `failed` and closable even when no
  resident session exists.
- Ambiguous launches retain their request file and become `unknown`; they cannot
  be closed or retried.
- `specialist_session(reconcile, evidence=...)` records only a confirmed stopped
  resident process group, as `interrupted` — never `completed` or resumable.
  Missing handles, live groups and foreign locks stay blocked. A2A has no local
  liveness proof. The record says `client_stopped`, not `transport_stopped`:
  the dead group is the runner's shell and its turn client, and the turn inside
  the gateway is not known to have ended (only a confirmed cancel knows that).
- The reconciliation record, not the latest status, makes a conversation
  reconcile-only: once recorded, the only turns it dispatches are
  `kind="reconcile"` turns, whatever a later one ends as. A reconcile turn that
  ends `failed` may be tried again directly; one that ends `unknown` first
  needs `specialist_session(reconcile, evidence=...)` again, under the same
  checks, and until then it can be neither continued nor closed.
- Caller observations remain unverified external effects even after the
  bookkeeping closes.

## Specialist dialogue discipline

Each specialist's own dialogue rules live in its doc; only the common rules are
here. A brief carrying `Review: required` makes the resident session present the
exact candidate and wait for sign-off (researcher and writer honor it). Hands
take filled forms and return a missing field as one batched `Q<n>:` block
([`broker.md`](../broker.md)); writer takes released units and returns undecided
deliverable-defining choices as spec-gap or granularity findings
([`writer.md`](./writer.md)); researcher and searcher likewise
([`research.md`](./research.md)); creator and marketer are advisors that never
execute ([`creator.md`](./creator.md), [`marketer.md`](./marketer.md) "Marketer
as strategy advisor").
