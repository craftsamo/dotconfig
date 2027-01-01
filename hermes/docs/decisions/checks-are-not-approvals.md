# A check and a procedure are not an approval

Status: in force
Owner doc: agents/README.md "Principles"; docs/ops/plugins.md "Shell of the agent that
changes code"

## Decision

[approvals-by-reversibility.md](approvals-by-reversibility.md) asks the person
only before what cannot be taken back. Their approval is the one thing the
other steps go without. Four things can stand in front of a step, and only
the first needs the person:

| In front of a step   | Needs                     | Where it is kept, for a change to code                                                                                                                                   |
| -------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The person's consent | the person                | a card, for what cannot be taken back                                                                                                                                    |
| An inspection        | eyes that did not make it | a run on another maker's model given the request and the diff alone, for a change to access, money, stored data or concurrency and for a fix whose cause had to be found |
| A mechanical limit   | nobody                    | the tool that sends the work: a secret, a private name, the default branch, somebody else's branch, the CI                                                               |
| A procedure          | nobody                    | the order of the work in the agent's contract                                                                                                                            |

- **A check comes before what it guards.** `repository_deliver` reads every commit and
  the pull request's words before it sends the first of them.
- **What must hold in a turn nobody reads is held by a program.** A tool refuses the
  same thing whatever the request, the issue or the page it was talked into says. The
  contract says what makes the work good, and no limit rests on it.
- **What bounds a command is where it runs.** An agent whose work needs a shell has it in
  macOS's sandbox ([sandboxed-shell.md](sandboxed-shell.md)); one line of a card shows
  a command's text, not what it does.
- **A procedure is followed.** That nobody approves a step is no reason to leave it out:
  a fault is seen before it is mended, and the finished work is looked at before it is
  handed over.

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
- Not a gate does not mean not a procedure. Creator holds the same principle: it
  looks at the subject before it makes anything and at the finished piece before
  it hands it over. Work without approvals keeps the order of the work and its
  checks.
- A rule matches a command's text, not what the command does: a script is one
  string whatever it reaches.

## Do not

- Move a check behind what it guards because no approval stands beside it.
- Put a limit into a contract, a skill or a job's prompt where a tool could hold it.
- Add a layer of instructions over the contract to make a procedure binding.
- Run a repository's script in an open terminal because the request was small.
