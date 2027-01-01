# Engineer changes code itself, in a shell of its own

Status: in force
Owner doc: docs/ops/plugins.md "Shell of the agent that changes code"; Engineer's
operating contract (`agent.system_prompt` in
`agents/engineer/config.example.yaml`)

## Decision

- **Engineer reads, changes, checks and delivers code itself.** It starts no other
  coding agent. OpenCode is the person's own place: for a design worked out in
  conversation, and for work they want to follow step by step.
- **Its shell is held by macOS** (`terminal/repo-shell`), the same on every way in,
  so no command waits for an approval ([sandboxed-shell.md](sandboxed-shell.md)). It
  reads the person's checkouts and workspace, writes in its own copies of
  repositories and in job folders, and has no network. A command line that begins
  with `online` reaches the hosts packages come from, and then reads only the folder
  it works in.
- **A repository's instruction files are files like any other to it.** The runtime
  asks before the file tools write an `AGENTS.md` and its like, since a later run
  follows it. That is off here (`security.protected_instruction_files`): the shell
  writes the same places without asking, and a change to a repository lands by the
  person's merge.
- **It never changes a checkout of the person's.** It works in a copy that
  `repository_open` brings from GitHub. Git runs in a copy inside the sandbox alone,
  and a bare repository that no command can write stands between the copy and GitHub.
  So no hook and no setting that a command left in a copy runs with the person's
  rights.
- **A change to access, money, stored data or concurrency is read by a model of
  another maker before it leaves.** A `delegate_task` child on the `review` route gets
  the request, the diff and the copy, and Engineer judges what it finds.
  `repository_deliver` asks what a change touches, and sends none of these without
  what the review found, since a long turn forgets what stands in the contract alone.
- **What it made leaves through one tool.** `repository_deliver` sends a branch and
  opens or updates its pull request, and never sends the default branch.
  - On the person's own repositories (`settings.owners`) it needs no card, whoever
    asked: the person, a teammate, a group chat, a schedule, a webhook, a Kanban
    run or a card's report. A number a day holds it, as one holds a generated picture.
  - On any other repository a card shows the words that go out.
  - The tool itself refuses a secret in a commit or in the words, an update by which
    somebody else's commits would go, and what the person's own check for a repository
    (`settings.checks`) turns down. What may be more than a proposal goes out only in a
    turn the person started, or on a card they answered: a change to a workflow, which
    works with the repository's secrets, and a branch that was there before and has no
    open pull request, since something may be served from it. So do words that mention
    somebody: GitHub notifies them in the person's name, and elsewhere nobody read the
    words first.
- **What lands stays the person's.** A merge, a release, a deploy, a change in
  production, a deletion and a repository's settings keep their package's card, every
  time and only in the person's own turn.
- **`run_outside` is for what the shell cannot do**: Docker, the keychain, a deploy
  by its command line, a tool of the person's. The card shows the whole command.

## Why

- Commissioning the work from another coding tool was tried. An agent between the
  person and the one that writes the code decided nothing that the code did not
  show. It wrote a brief, waited for the run, answered what the run stopped at and
  read the result once more. Asked to run a script and tell its result, it took
  seven minutes that way, and two and a half by itself.
- Such an agent could do nothing where nobody answers. A run's cards and its notices
  needed a turn of the person's, so an alert, a teammate or a schedule got a report
  with a proposal, and the person had to start the work.
- Its limits were words. A rule sees a tool and its target, so a note told the run
  what to publish, for whom and after whose acceptance. The tool that sends a branch
  reads the commits it sends, and nothing in a request changes what it refuses.
- A card for a push asks what the person cannot judge there: a branch lands nothing,
  and nobody reads a diff on a card. What can do harm with a push is a secret, a
  private name, the CI and somebody else's branch, and a program tells each of them
  better.
- The number a day is for a turn that goes wrong. An issue, an alert or a page can
  talk an agent into sending one branch after another, in a turn nobody reads.
- Two models of one maker share a blind spot: what the lead overlooked writing a
  change, it is likely to overlook reading it. The reviewer sees the request and the
  diff, not the maker's reasoning, which would carry the same oversight over.
- A checkout of the person's is live: this configuration works from one, and an
  editor or another agent may be at work in it.
- An open shell with a card for each command holds nothing, and in a turn that
  nobody attends it stops the work ([sandboxed-shell.md](sandboxed-shell.md)).

## Limits

- Engineer's own chain reaches the reviewer's model when its Claude limits are spent
  (Opus and Fable; Sonnet stands after it), and then maker and reviewer are one.
- A workflow runs the repository's scripts and tests, and any branch may change those.
  A repository whose pull requests run with secrets of weight should give them to its
  default branch alone.
- An install step runs what it fetched. It sees one folder, and may send that folder's
  content to a host packages come from. What it leaves there runs again in later
  commands, and one without the network reads the person's checkouts. So a package made
  for this very setup could carry something out in several steps. A common one finds no
  login, no key and no other host to send to.
- The person's yes to `run_outside` covers what the command does with what lies in its
  folder, which the card cannot show.

## Do not

- Open the network for one command, or add a host to `settings.hosts` that keeps what
  it is sent for others to read. What installs a package runs that package.
- Name an organization, a client or another person in `settings.owners`: what goes to
  them is read by people the person has to answer to.
- Let it merge without the person's card, however small the change.
- Point `settings.source_roots` or `settings.tool_roots` at a home folder or at one
  that holds logins.
- Start a run of another agent for work that seems large. What needs the person
  along the way is theirs in OpenCode; the rest is a branch and a pull request.
