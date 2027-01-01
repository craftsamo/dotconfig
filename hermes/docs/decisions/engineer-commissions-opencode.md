# Engineer has changes made by OpenCode, and answers for them

Status: in force
Owner doc: docs/ops/plugins.md "Shell of the agent that changes code" and
docs/opencode-tools.md; Engineer's operating contract (`agent.system_prompt` in
`agents/engineer/config.example.yaml`)

## Decision

- **A run of OpenCode makes every change to a repository**, one line too. A run is a
  session of the person's OpenCode that works on one brief. Engineer finds out what is
  true, says what is wanted and what makes it done, answers the run's questions, reads
  its diff, runs what the change can break and delivers. The way and the commits are the
  run's.
- **What changes no repository is Engineer's own work**: a question about code, the
  cause of a fault, a command run for its result, a check.
- **macOS holds a run as it holds Engineer's shell**
  ([sandboxed-shell.md](sandboxed-shell.md)). A run works in one of Engineer's copies
  alone. Its commands go through the launcher of `terminal/repo-shell`, its files
  through the plugin `opencode/lib/agent-copies`, and without these it changes nothing.
- **A run stops at a question, never at a permission.** In a copy a request is allowed
  or refused at once. One that reaches Engineer all the same says that the sandbox is
  missing. It can only turn it down (`never_approve`), stops the run and says so.
- **The person, a scheduled job and a card have a change made**
  ([opencode-tools-plugin.md](opencode-tools-plugin.md)). In the person's chat Engineer
  says that the work has begun and ends its turn, and the run's stop calls it back. Until
  it hands over, it says only what it needs the person for. In a job and a card's run it
  waits for the run and finishes in the same turn. A teammate and a group chat get what
  it found out, and a change of code they need goes on a card.
- **Engineer's shell is the same on every way in**, so no command waits for an approval.
  It reads the person's checkouts and workspace, writes in its own copies of
  repositories and in job folders, and has no network. A command line that begins with
  `online` reaches the hosts packages come from, and then reads only the folder it works
  in.
- **A repository's instruction files are files like any other to it.** The runtime asks
  before the file tools write an `AGENTS.md` and its like, since a later run follows it.
  That is off here (`security.protected_instruction_files`): the shell writes the same
  places without asking, and a change to a repository lands by the person's merge.
- **No checkout of the person's is ever changed.** Work is done in a copy that
  `repository_open` brings from GitHub. Git runs in a copy inside the sandbox alone, and
  a bare repository that no command can write stands between the copy and GitHub. So no
  hook and no setting that a command left in a copy runs with the person's rights.
- **A change to access, money, stored data or concurrency is read by a model of another
  maker before it leaves, and so is a fix whose cause had to be found.** A run in the role
  `review` gets the request and the diff, and Engineer judges what it finds. What is worse
  than before or left undone is mended, the rest stands in the pull request: each round of
  mending gives a review more to find, and a change of ten lines became one of three
  hundred. `repository_deliver` asks what a change touches, and sends none of these without
  what the review found, since a long turn forgets what stands in the contract alone.
- **What was made leaves through one tool.** `repository_deliver` sends a branch and
  opens or updates its pull request, and never sends the default branch. A run publishes
  nothing.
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

- The person can open a run in OpenCode while it works, write into it, and go on with it
  there. Of a change that grows inside Engineer's own turn they see nothing until its
  pull request.
- Changes that have nothing to do with each other run side by side, each in a copy of its
  own. In Engineer's turn they came one after another.
- Engineer's attention goes into what is asked for and whether it was met. The reading
  and trying that a change takes fill a context of their own, and who reads the diff is
  not who wrote it.
- Commissioning was tried before and given up, for three reasons that no longer hold:
  - It stopped where nobody answers: a run's permissions and its cards needed a turn of
    the person's. One job raised hundreds of requests. Now a run raises none, and an
    answer the person kept lets Engineer drive it in a scheduled job and on a card.
  - Its limits were words in a note, and a rule that matches a command's text. Now the
    kernel holds what a run does, and the tool that sends a branch reads what it sends.
  - It took long and decided nothing: the brief said how, and the run tried the whole
    suite. Now the brief holds the goal, the reason and the check. A run stops a test after
    two minutes, Engineer runs what the change can break, and the repository's CI does the
    rest.
- A card for a push asks what the person cannot judge there: a branch lands nothing,
  and nobody reads a diff on a card. What can do harm with a push is a secret, a
  private name, the CI and somebody else's branch, and a program tells each of them
  better.
- The number a day is for a turn that goes wrong. An issue, an alert or a page can
  talk an agent into starting one run or sending one branch after another, in a turn
  nobody reads.
- Two models of one maker share a blind spot: what wrote a change is likely to overlook
  in reading it what it overlooked before. The reviewer sees the request and the diff,
  not the maker's reasoning, which would carry the same oversight over. Where the cause of
  a fault had to be found, the tests beside the fix hold no more than its maker thought of.
- A checkout of the person's is live: this configuration works from one, and an
  editor or another agent may be at work in it.
- An open shell with a card for each command holds nothing, and in a turn that
  nobody attends it stops the work ([sandboxed-shell.md](sandboxed-shell.md)).

## Limits

- A teammate and a group chat have no change made in their own turn, not even a small
  one. A teammate stops waiting after 30 minutes and takes the first answer for the
  whole, and any text that reaches one of the two could start runs. A card has up to
  three hours.
- OpenCode's settings in a repository (`opencode.json`, its commands and plugins) are
  closed in a copy, since OpenCode would go by them outside the sandbox. The person
  changes these.
- OpenCode moves a run to another maker's model when the limits of the first are spent,
  and then the maker and the reviewer of a change can be one.
- A run reads the web, and the pages it opens can be sent what it read.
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

- Let Engineer write a change itself because a run failed or the change is small: mend
  the brief or the setup. Two ways of making a change are two places a rule can be
  missing in.
- Have Engineer allow a run's request for a permission. What a run may do is the
  sandbox's to say, and an answer of Engineer's would be words again.
- Open the network for one command, or add a host to `settings.hosts` that keeps what
  it is sent for others to read. What installs a package runs that package.
- Name an organization, a client or another person in `settings.owners`: what goes to
  them is read by people the person has to answer to.
- Let it merge without the person's card, however small the change.
- Point `settings.source_roots` or `settings.tool_roots` at a home folder or at one
  that holds logins.
