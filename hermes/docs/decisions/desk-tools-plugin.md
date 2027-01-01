# The Assistant keeps the desk through an upstream package, guarded here

Status: in force
Owner doc: docs/desk-tools.md

## Context

`~/Workspaces` is the person's desk: drafts, an inbox, a trash and the records
of projects and people. Both the Assistant and the person's OpenCode work on it,
so one layout and one set of records keep what is known of a project in one
place.

## Decision

The Assistant keeps the desk through craft-agent/desk-tools, pinned to a release
commit. OpenCode loads the same release from npm.

- **One desk, one layout, one record of each project and person.** Both harnesses
  and the scripts read the same files, and so do the guards here
  ([workspace-layout.md](../workspace-layout.md)).
- **Letting go can be undone.** A discarded file goes into the trash of its place
  and comes back; only the person empties it.
- **Every change asks.** A record says who may see a project and which clones get
  links, so a change of one waits for the person in the Assistant's own chat.
- **A repository is recorded by its owner.** Each clone of that owner gets its
  link by itself, so a new repository needs no entry, and no teammate has to ask
  for one.
- **The Assistant alone.** The other agents need a folder for their job and
  nothing else of the desk. Who people are is the Assistant's to know.
- **Opening a draft stays plain.** `desk_draft_ensure` is left out: agents open a
  job's folder by writing into it, as all of them do.
- **The view of the repositories stays here.** `workspace-repos` shows the local
  state and the open work of every repository at once, which the package does not,
  and it reads folders, not the records.

## Consequences

- A new release is one pin in three places (`scripts/external-plugins.json`,
  `opencode/opencode.jsonc`, `mise/config.toml`); tests hold them equal.

## Do not

- Write a record, move a draft or change the trash in another way than with the
  package's tools, or give another agent the `people` toolset.
- Turn on `grants` or `unattended` without a decision of its own.
- Enable the plugin without the guard, or give an agent an open terminal without the
  rule in `approvals.deny` that keeps it from emptying the trash.
- Mark a single project `restricted` in an open area while the guards know whole
  areas alone: the layout is refused then.
