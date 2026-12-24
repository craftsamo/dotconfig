# A check and a procedure are not an approval

Status: in force
Owner doc: Engineer's operating contract (`agent.system_prompt` in
`agents/engineer/config.example.yaml`) and its `commissioning` skill;
[opencode-tools.md](../opencode-tools.md) "Publication"

## Decision

[approvals-by-reversibility.md](approvals-by-reversibility.md) asks the person
only before what cannot be taken back. Their approval is the one thing the
other steps go without. Four things can stand in front of a step, and only
the first needs the person:

| In front of a step   | Needs                        | Where it is kept                        |
| -------------------- | ---------------------------- | --------------------------------------- |
| The person's consent | the person                   | a card, for what cannot be taken back   |
| An inspection        | someone other than the maker | Engineer's acceptance of a run's work   |
| A mechanical limit   | nobody                       | a run's rules and the guards            |
| A procedure          | nobody                       | the steps of a skill, followed in order |

- **Acceptance comes before publication.** A build run pushes nothing and
  writes no pull request or stack until Engineer says it accepted the work,
  and what Engineer accepted is what then leaves. A unit's issue and board
  item are the plan's record, not the work, and do not wait. What a run
  reports and how it publishes is [opencode-tools.md](../opencode-tools.md)
  "Publication".
- **The note and the skill hold that order.** A rule sees a tool and its
  target, never whether Engineer accepted, so the build role's operating note
  and the `commissioning` skill are what hold it. It adds no card and changes
  no package.
- **A procedure is followed.** Engineer has no kernel, and its skills are of
  two kinds, which its contract tells apart. A procedure (`commissioning`,
  `product-build`, `new-repository`) is followed in its order and from its
  text: Engineer reads the skill again when that text is no longer in front of
  it. A reference (`github`, `github-tracking`, `rendered-web-ui`) is looked up
  when the work touches it.
- **A command runs in a run.** A repository's script, a one-off script and any
  command that builds, tests, generates or changes something run inside an
  OpenCode run: there a command asks unless a rule allows it, a run that
  writes has a worktree of its own, and a repository's secrets reach only the
  commands its declaration names. Engineer's own terminal holds reads and
  local checks, a clone, a fetch and the files of a job directory.

## Why

- A check that comes after what it guards can only report. Read after the
  push, a stray file, a private name in a pull request's body or a branch sent
  to the wrong place is already out.
- A push and a pull request are not taken back unseen. On a public repository
  both are public once made, a pull request notifies whoever follows the
  repository, and a push runs the repository's workflows with their secrets.
  They ask nothing of the person because they land nowhere until a merge, not
  because nothing has happened.
- The checks that need no person are the ones that still hold when the person
  is not reading along: in a long job, in a request a teammate sent, on a route
  nobody attends. A report the person corrects afterwards is no check there.
- Not a gate does not mean not a procedure. The media agents hold the same
  principle with a kernel that has its leaf's procedure and its checks run in
  full; dropping the approvals of a pipeline drops neither the order of the
  work nor its checks.
- A rule matches a command's text, not what the command does: a script is one
  string whatever it reaches. What bounds a command is where it runs and what
  it can reach. A run asks for each command its rules do not list, and one
  that writes is started only in a worktree; an agent's own terminal runs
  what it is given with the gateway's environment, and asks only for what the
  runtime calls dangerous. Neither is a sandbox.

## Do not

- Move a check behind what it guards because the approval that stood beside it
  is gone.
- Read the order as enforced: no rule holds a push back until Engineer has
  accepted. A push that asks Engineer would cost the person a card for every
  job for as long as each of Engineer's replies raises one.
- Call a skill a reference because nobody approves its steps, or bring back a
  kernel, a workflow index or modes to make a procedure binding.
- Run a repository's script in an agent's own terminal because the request was
  small.
- Hold a unit's issue back with the push: it is the record a later session
  starts from.
