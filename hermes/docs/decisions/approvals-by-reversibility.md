# Approval follows what cannot be taken back

Status: in force
Owner doc: agents/README.md "Principles"; each agent's operating contract
(`agent.system_prompt` in `agents/<agent>/config.example.yaml`)

## Decision

- **The request is the approval.** An agent asked for a job carries it out
  without putting a plan, a roadmap, a mock or a wording to the person for
  approval first. It asks before the work only where the answer changes what
  is made and a wrong guess is costly to redo (what a new product is for, what
  is stored, cost); otherwise it states its assumption in a line and goes on.
- **A card is for what cannot be taken back.** What a step can do decides
  whether it asks:

  | Step                                                                                                                                                                                                                                                                                           | Asks                                                                            |
  | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
  | A read                                                                                                                                                                                                                                                                                         | never                                                                           |
  | Work on the job's own ground: a copy of a repository and its commits, a command in a sandboxed shell, the job's draft files                                                                                                                                                                    | never                                                                           |
  | A proposal on the person's own repositories, which lands nowhere until it is merged: a branch and its update after a rebase, a pull request and its updates                                                                                                                                    | nothing: the tool that sends it checks what leaves, and a number a day holds it |
  | A note in the person's own tracker or account: an issue, a comment, a board item, a draft                                                                                                                                                                                                      | its package's card in the person's turn, a kept answer in a Kanban run          |
  | What lands, reaches other people or costs money: a merge, a release, a deploy, a rewrite of history that has landed or that others hold, a repository's creation or visibility, a production change in Cloudflare or Cloud Run, a paid service, any write to a repository not the person's own | its card, every time                                                            |

- **Engineer goes up to the pull request without asking**, in the person's chat, a
  scheduled job and a card's run
  ([engineer-commissions-opencode.md](engineer-commissions-opencode.md)). Creator holds
  the same rule whoever asked: nothing it makes costs money by itself or leaves for
  other people, and a number a day holds it.
- **A check is not an approval.** A step that asks nothing of the person is
  still inspected and still follows its procedure, and a check comes before
  what it guards ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- **Tracking follows the size of the work.** Work that spans several pull
  requests or sessions is planned as issues, a parent with its units; a single
  change is its pull request, and no issue is made for it. The unit of planning
  is one goal told by what people can do once it lands, in one pull request or
  one stack that lands in one merge; a layer of a stack is a line of the unit's
  checklist, never an issue of its own. Someone else's repository takes only
  what its own conventions ask for, and the person's plan is never written there.
- **A turn no person started makes no other write.** The rule of
  [agent-team.md](agent-team.md) holds for all but such a proposal: in a turn a
  cron job, a webhook route, a teammate's message, a group chat or Kanban started,
  an agent does all up to the card and says what waits for it. A Kanban run alone
  also makes [a few saves](../access-common.md#approval-gate) of something new, a
  private draft or a note in the person's own tracker, where the person kept an
  answer for one beforehand. On such an answer too, an agent with the OpenCode
  tools drives its runs in a Kanban or cron run, with a number of new ones a day.

## Why

- A card stops its turn until it is answered and refuses when its window ends,
  so each card in the middle of a job is a point where the job waits for the
  phone. With an approval asked at every step, one small tracked change needed
  at least fourteen confirmations: the plan's approval, six cards of the tools that
  ran it, six of the GitHub tools and the merge.
- Most of them guarded nothing the person has to decide. A plan can be changed,
  a branch deleted and a pull request closed, and none of them lands anything;
  a merge, a release and a deploy cannot be taken back, and a write to someone
  else's repository reaches people the person cannot name. Asking only there
  keeps the answer meaningful. What a push or a pull request shows is out once
  it is made, and that is guarded by a check, not by a card
  ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- The owner is the line a tool can hold: it knows whose repository a branch goes to,
  and nothing in the request changes that.

## Do not

- Add an approval step to a contract or a skill because the step feels important:
  ask whether it can be taken back.
- Suggest a `session` or `always` answer for a merge, a release or a deploy:
  the package would remember it for every later call on that repository.
- Turn on a package's `grants` or `unattended` to be rid of cards: that
  changes what runs where no person can answer.
- Put a job's plan into an issue of a repository that is not the person's
  own, unless the person asked for it there.
