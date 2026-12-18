---
name: manage-conversations
description: "Use before opening, continuing, waiting for, cancelling or closing a specialist conversation (specialist_call, specialist_session), and when one ends unknown, interrupted or cancelled. Not for whom to call or what a brief carries: your pipeline's."
---

# Specialist conversations

`specialist_call` opens or continues a conversation with a specialist you are
allowed to call. `specialist_session` inspects, waits for, cancels, reconciles
and closes the conversations of your own originating session. This skill is how
the two tools behave. Whom to call for what, what a brief carries and what you
may release are your pipeline's and are not repeated here.

## Open and continue

- **Open** with `specialist_call(target, message, kind)`; the first call
  requires `kind`:
  - `inquiry`: a free, bounded question answered in one reply. It selects the
    target's configured A2A peer when one exists, else a resident session.
  - `work`: metered, multi-turn or long work. Always a resident session, a
    persistent conversation in the target's own profile. Metered work is never
    an inquiry.
- **Keep the returned `conversation_id`** and continue with that id, the same
  `target` and the next `message`. The route stays pinned: a continuation keeps
  its backend, a different target is refused, and an A2A conversation never
  takes `work` (release that as a new conversation).
- **What the specialist receives.** The plugin retains the initial request
  without truncation, records each request separately and shows the initial
  one again on later turns as history, never as an instruction to repeat work
  or as a renewed grant. Its runtime handoff header distinguishes your message
  from direct human input; it does not authenticate a human approval, so a
  message says whose decision each instruction is.
- **A turn has at most 90 minutes and the handoff says when it ends.** Every
  resident turn carries a "Turn budget" line, and the specialist is expected
  to checkpoint before it. Your side of that contract is turn sizing: release
  one verifiable increment per turn and continue in the same conversation,
  rather than one turn that must reach the finish line.

## Where the result arrives

Let the plugin choose the execution lifetime; it follows where you run. A
context it cannot verify is refused and launches nothing.

- **A verified live Telegram, Discord or Hermes app chat** (Mobile, Webapp,
  Desktop): the call returns an accepted job at once, and the result arrives
  later as a completion turn in the same conversation. If the chat is closed
  or reset first, the result is never delivered into another conversation.
- **A terminal (the CLI or TUI, even as a gateway client), or a turn that is
  itself a specialist conversation:** the call
  waits synchronously, up to the turn's deadline. Do not promise notifications
  there. It can return early with the turn still running: `detached` when a
  new message arrived (collect it with `wait`), or `cancel_requested` when you
  were interrupted (check `status`; never resend before it settles).
  `wait=false` returns the `conversation_id` at once so that several
  conversations run in parallel; collect them with
  `specialist_session(action="wait")` before your turn ends, because a one-shot
  caller that exits takes its runners down with it.
- **An inbound A2A request:** only a synchronous inquiry to a target that has
  an A2A peer. `work`, and a target reached only through a resident session,
  are rejected before launch; ask the client to reissue that unit through a
  resident conversation.

## Records and statuses

A call that is refused returns only `error` and dispatched nothing; when the
error does not say so plainly, read `status` or `list` before sending again.
Otherwise the reply is the conversation's record, which
`specialist_session(action="status", conversation_id=...)` reads again.
`action="list"` returns the records of every conversation of your session,
each with its target, `status` and, while it runs, `elapsed_seconds`.

| Status | Meaning | Next |
| --- | --- | --- |
| `accepted`, `running` | The turn is in flight. | Wait for it; one conversation never takes a second turn while busy. |
| `completed` | The turn finished; `result` is the reply. | Continue or close. |
| `input_required` | An A2A peer asks for input. | Answer in the same conversation. |
| `failed` | Nothing was dispatched, or the turn failed on its own. | Read `error`, `exit_code` and the `log` before sending again. |
| `cancelled` | Your cancel was confirmed. | It may be continued (see "Cancel"). |
| `unknown` | The launch or the outcome of the turn is not confirmed. | "Uncertain results"; never resend. |
| `interrupted`, `reconciled` | The conversation's local client is recorded as stopped; whether the turn ended, and its effects, stay unknown. | No work is released here again ("Uncertain results"). |
| `closed` | Bookkeeping is done. | Further work is a new conversation. |

Transport success is not acceptance: a `completed` turn still gets the check
your pipeline requires.

## Parallel conversations and waiting

- **Parallel means separate conversations.** Each independent unit gets its
  own `specialist_call`; a shared `group` label (`[A-Za-z0-9._-]`, at most 40
  characters) ties a batch together. At most `specialist_call.max_active` of
  them (four unless configured) are accepted or running per originating
  session; a call over the limit dispatches nothing.
- **`specialist_session(action="wait", ...)`** takes exactly one of
  `conversation_id`, `conversation_ids` (up to 16) or `group`, and `mode`
  `all` (default) or `any`. It blocks without spending turns until the work
  settles, its limit passes (`limit_seconds` in the reply; `timeout` can only
  shorten it) or a new user message or interrupt arrives. It never stops a
  specialist: `timed_out` and `released_by` say why it returned, `pending`
  which conversations still run, `conversations` holds their records. An
  `unknown` conversation counts as settled for waiting, not as finished.
- **A completion notification of a grouped conversation** carries
  `group_progress` (settled, total, pending). A result that `wait` or `cancel`
  already returned in a live chat (messaging or app) is marked consumed on a
  best effort, so it may still arrive once more as a notification.

## Cancel

`specialist_session(action="cancel", conversation_id=...)` stops that
conversation's running resident turn and waits up to 40 s for the stop; other
conversations keep running. An A2A inquiry cannot be cancelled: wait for its
reply.

- **`cancelled`**: the stop is confirmed. It is the one stopped state a
  conversation continues from: `specialist_call(target, conversation_id=...,
  message=<the correction>)`. The specialist resumes its own session and is
  told the step in flight may or may not have taken effect. Two cases differ:
  a turn cancelled before it was dispatched ran nothing, and one cancelled
  before its first turn established a session restarts in a fresh session
  that cannot see the stopped turn, so that correction is self-contained. The
  correction is a new released turn: same scope and grants, never a widened
  one.
- **Still `running`** (the stop is not confirmed): do not resend; check
  `status` before acting.
- **`completed` with `cancel_too_late`**: the turn had already finished and
  its result stands.
- **`unknown`**: the stop could not be confirmed; follow "Uncertain results".

`cancelled` confirms only that specialist's own turn (the gateway's receipt
says it ended). Conversations the specialist had opened itself are not
covered: each keeps its own record and may still be running. The resumed turn
therefore first inspects them and waits for, cancels or reconciles each by
its actual status, before it repeats any work or spend. Do the same when you
are the one resumed. Spend already incurred is not refunded.

`/stop` hard-stops the specialists launched in that turn. Check `list`
afterwards: a `cancelled` one can be resumed as above; one left `running` or
`unknown` (the reaper killed it before the stop was recorded) needs inspection
and `reconcile`, never a resend.

## Uncertain results

An unknown result is not proof that execution stopped: never retry it, close
it, dispatch a replacement automatically or switch its backend.

1. **Read the record first**: `status` and `error` together with `exit_code`
   and the resident `log`. The status decides; the exit code only says how
   the turn's client ended:

   | `exit_code` | With status | Reading |
   | --- | --- | --- |
   | 75 | `failed` | The resident session was busy with another turn and nothing ran; wait for that turn. |
   | 124 | `unknown` | The deadline. Either the client stopped the turn there and the gateway confirmed it (the log holds what it had), or the runner gave up waiting (`error` names the caller's exit or the expired deadline), which confirms no stop. |
   | 143 | `cancelled` | Your cancel, confirmed by the gateway. |
   | 143 | `unknown` | An interruption nobody here requested; partial logs and the session identity are retained, completion is not confirmed. |
   | 125, 137, a signal | `unknown` | The outcome is unconfirmed: the stop was not confirmed, the client was killed or the gateway went away. |
   | anything else | `failed` | The turn's own failure. |

2. **Inspect outputs, child jobs and external effects** before anything else.
3. **Record what you found** with `specialist_session(action="reconcile",
   conversation_id=..., evidence=...)` (evidence of at most 8,000
   characters), for a resident conversation that is `running` or `unknown`.
   It requires a recorded dead process group and no live, foreign or
   unverifiable shell lock. A lock naming that same dead group stays as
   evidence, never removed. It records `interrupted`, keeps effects `unknown`,
   and never permits continuation of WORK in that conversation. Closing it is
   bookkeeping, not acceptance. A conversation with no recorded process group
   needs separate investigation; A2A has no local liveness proof and remains
   blocked. The evidence text is your report, not proof of external
   completion. Do not signal stored PIDs or steal locks.
4. **`interrupted` is not proof that the work stopped.** The dead group is the
   turn's local client; the turn itself runs inside the gateway and is not
   known to have ended, so the original work may still be changing its
   outputs.
5. **An `interrupted` or `reconciled` conversation accepts one kind of turn**:
   `specialist_call(target, conversation_id=..., kind="reconcile",
   message=...)`, and only when its first turn established a session. In it
   the specialist that owns the session inspects and reconciles the child runs
   only it holds, and does no work. It ends `reconciled` when it completes and
   returns to `interrupted` when cancelled. Whatever its record says
   afterwards, `failed` included, never send work into a conversation that
   was once `interrupted`.
6. **Remaining work is a new conversation**, seeded with what survived and
   released only once your inspection shows that the original turn no longer
   produces effects.

## Close

`specialist_session(action="close", conversation_id=...)` is bookkeeping: it
is neither cancellation nor acceptance, and it refuses a conversation that is
`accepted`, `running` or `unknown`. When a conversation is closed is your
pipeline's rule.

Conversations belong to the session that opened them. Another session, or the
same chat after it was reset, can neither see nor continue them.
