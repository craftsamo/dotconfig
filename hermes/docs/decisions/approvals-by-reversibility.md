# Approval follows what cannot be taken back

Status: in force
Owner doc: agents/README.md "Principles"; Engineer's operating contract
(`agent.system_prompt` in `agents/engineer/config.example.yaml`) and its
`commissioning` skill

## Decision

- **The request is the approval.** An agent asked for a job carries it out
  without putting a plan, a roadmap, a mock or a wording to the person for
  approval first. It asks before the work only where the answer changes what
  is made and a wrong guess is costly to redo (what a new product is for, what
  is stored, cost); otherwise it states its assumption in a line and goes on.
- **A card is for what cannot be taken back.** What a step can do decides
  whether it asks:

  | Step                                                                                                                                                                                                                                                                                           | Asks                                                                                |
  | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
  | A read                                                                                                                                                                                                                                                                                         | never                                                                               |
  | Work on the job's own ground: a task worktree and its commits, a run and its requests, the job's draft files                                                                                                                                                                                   | nothing of the agent's own; the tool package's card where no kept answer covers it  |
  | A proposal on the person's own repositories, which lands nowhere until it is merged: a task-branch push and its update after a rebase, a pull request and its updates, the job's issue and board item                                                                                          | nothing of the person; the push and the pull request wait for Engineer's acceptance |
  | What lands, reaches other people or costs money: a merge, a release, a deploy, a rewrite of history that has landed or that others hold, a repository's creation or visibility, a production change in Cloudflare or Cloud Run, a paid service, any write to a repository not the person's own | its card, every time                                                                |

- **Engineer is built on it first.** It is the person's delegate and on-call
  engineer: it carries a delegated job through OpenCode to open pull requests
  with the verification it ran, and watches dependency alerts, CI, releases
  and infrastructure. A design worked out in conversation happens in OpenCode
  itself, which the person reaches from the phone; Engineer does not relay it.
  Its operating contract is its prompt, and its skills are read when the work
  calls for one: no kernel is loaded into every session, and it has no
  workflow index and no modes. The media agents hold the same rule (a spend
  and sending the person's file out are their only gates); the other agents
  keep the gates their kernels set until each is rebuilt on it.
- **A check is not an approval.** A step that asks nothing of the person is
  still inspected and still follows its procedure, and a check comes before
  what it guards ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- **A run publishes its own work on the person's repositories.** A write run
  pushes its task branch, opens and updates its pull requests and links a
  stack once Engineer has accepted the work, and keeps the unit's issue and
  board item current. The run's rules ask Engineer for the push, allow the
  GitHub tools for one owner and deny the shell forms of the same writes
  ([opencode-tools.md](../opencode-tools.md) "Publication"). On any other
  repository, an organization's included, the run reports its pull request
  texts, and Engineer opens them behind its card with the wording agreed
  first; from a fork, which its tool cannot open from, the person opens them
  from the text Engineer hands over.
- **Tracking follows the size of the work.** Work that spans several pull
  requests or sessions is planned as issues, a parent with its units; a single
  change is its pull request, and no issue is made for it. This replaces the
  default of [issue-driven-engineering.md](issue-driven-engineering.md); its
  execution unit and its rule for someone else's repository stand.
- **A turn no person started still writes nothing.** The rule of
  [agent-team.md](agent-team.md) is unchanged: in a turn a cron job, a webhook
  route, a teammate's message, a group chat or Kanban started, Engineer reads
  and reports. For an OpenCode run it reaches further, since its cards are
  answered beforehand: only the person's input and a run's own notice change
  one ([opencode-tools.md](../opencode-tools.md) "Guard").

## Why

- A card stops its turn until it is answered and refuses when its window ends,
  so each card in the middle of a job is a point where the job waits for the
  phone. Asked at every step its skills named, one small tracked change needs
  at least fourteen confirmations: the plan's approval, six cards of the run
  tools, six of the GitHub tools and the merge.
- Most of them guard nothing the person has to decide. A plan can be changed,
  a branch deleted and a pull request closed, and none of them lands anything;
  a merge, a release and a deploy cannot be taken back, and a write to someone
  else's repository reaches people the person cannot name. Asking only there
  keeps the answer meaningful. What a push or a pull request shows is out once
  it is made, and that is guarded by a check, not by a card
  ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- OpenCode's sessions are prompted and answered from the phone, so a
  conversation about a design needs no agent between the person and OpenCode.
  What is left for Engineer is what can be handed over whole.
- The run writes its pull request's text and holds the repository's
  conventions (its `pullrequest` and `approach-github-delivery` skills).
  Having Engineer open the pull request kept a second copy of that knowledge
  in Engineer's skills and added a card for each one. Engineer still reads
  the text before it leaves, as someone with only the repository would; it
  does not write it.
- The owner is the line a rule can hold. A GitHub tool names the repository
  or board it writes, so the run's rules allow one owner and deny every
  other. A push names only its worktree, so on another owner's repository the
  operating note and Engineer's brief hold it back, not a rule. The same goes
  for what any call carries beyond its target: the branch and remote a push
  names, a file attached to a pull request, a label an edit creates. The note
  states those limits, and Engineer reads the push and each pull request's
  words before they leave, then the pull request on GitHub.
- The cards of Engineer's own calls are the tool packages' and stay: each
  package asks per call and remembers an answer for a tool and its target
  ([github-tools-plugin.md](github-tools-plugin.md),
  [opencode-tools-plugin.md](opencode-tools-plugin.md)). This decision removes
  the approvals the skills put on top of them and hands the run its own
  publication; it changes no package. What a job does in its own worktree can
  be taken back, so the person's answers for the OpenCode tools there are kept
  in the configuration, and a job on a repository Engineer has worked on
  before reaches its open pull request with no card.

## Do not

- Add an approval step to a skill because the step feels important: ask
  whether it can be taken back.
- Suggest a `session` or `always` answer for a merge, a release or a deploy:
  the package would remember it for every later call on that repository.
- Allow a run's GitHub write for a second owner, reopen the shell forms
  (`gh pr`, `gh issue`, `gh release`), or let a run merge, release or deploy.
- Turn on a package's `grants` or `unattended` to be rid of cards: that
  changes what runs where no person can answer.
- Put a job's plan into an issue of a repository that is not the person's
  own, unless the person asked for it there.
- Read an allow as a limit on what its call carries: before a run is allowed
  another tool, check what else a call of it can do.
