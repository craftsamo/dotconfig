# In-turn parallel lookups — `delegate_task`

When the user is actively waiting on a **medium** lookup over your own
accounts and records — heavier than a single fact, lighter than a job — fire
parallel lookups with `delegate_task`.

- Children are **anonymous and stateless**: they run on your own
  model/session, see no chat history, and cannot be re-addressed. Pass
  the complete question and context in the goal; expect one final answer.
  Their summaries are self-reports: check what a decision rests on.
- Caps: max 3 concurrent, depth 1. Children have no
  delegation of their own. Results return in the call or as a later message,
  as the tool's own description says; never poll for them.
- **Reading tasks only.** `delegate_task` takes no toolsets argument: a child
  inherits your tools, the account tools included (only `send_message`,
  `clarify`, `memory`, `cronjob_manage` and `delegate_task` are withheld). So the
  limit is in the task you write: it asks to look, read, compare or
  summarize, never to write, send, save or change anything, and it never
  names an account tool call. Delegation never reaches an account
  tool; every external write stays in your own turn, behind its card
  (`<Accounts>` in the kernel).
- Right for: comparing a handful of messages or files, checking several
  URLs, gathering per-item facts across a short list of your own records,
  per-artifact QA checks fanned out from Quality Assurance mode.
- Wrong for: anything needing follow-up questions to the same child;
  durable retrieval with a coverage claim, depth or synthesis, and any other
  domain's work whatever tools a child has — those go to their owner
  (`<Coordination>` in the kernel).
