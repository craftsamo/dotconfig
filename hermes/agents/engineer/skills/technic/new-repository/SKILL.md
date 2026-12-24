---
name: new-repository
description: "Use when a job needs a repository that does not exist yet: what the person decides (owner, name, visibility, Group, starter or history), how a starter is chosen, and how the repository is created, cloned and recorded. The work inside it then follows the commissioning skill."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, repository, starter, bootstrap]
    category: technic
---

# A new repository

Creating a repository and recording it are separate from OpenCode's work
inside it. Creating one cannot be taken back quietly, so its facts are the
person's and the call asks on its own card
(`skill_view(name="github-tools:repos")`; this person's conventions
`skill_view(name="github", file_path="references/repository.md")`).

This skill is a procedure: the person's decisions come first, then the
starter, then the repository, in that order and from this text.

## What the person decides

Ask in one round whatever of these is not already known:

- the owner and the name;
- the visibility: private unless the person chooses public;
- the Group it belongs to in Workspaces. Find the Groups and the
  repositories already in them with `/repos`; never infer an organization
  from a GitHub owner;
- a starter, or an existing history to keep. Keeping history and
  instantiating a template are different outcomes: name which.

Talking about a deploy target decides no deployment and no paid service.

## Choosing a starter

A read-only `plan` session of its own does the search and the desk check; it
need not be the session that later builds. Candidates are discovered, never
recalled from memory, and an unsuitable starter is worse than none. From the
cheapest evidence to the dearest:

1. **Requirements.** Sort them into must, nice and unwanted; every later
   step is judged against the list.
2. **Candidates, in this order.** The person's own starters
   (`<name>-starter`, then `<root>-with-<platform>`, then a variant), the
   framework's official starter, the community's.
3. **Desk check to two or three**, from metadata alone: the last commit, the
   release rhythm, how old the open issues and pull requests are, the
   licence, CI and tests, deprecated dependencies. Each dropped candidate
   gets one line saying why; no scores, which would claim more than the
   evidence holds.
4. **Try the leader** where a run may write, never in your own terminal:
   clone the starter through `ghq` and start a build on that clone as a
   change is started (`skill_view(name="commissioning")`). It installs,
   builds and tests in its worktree, and its brief says that nothing is
   committed or published and that the worktree is left as it was found. A
   community starter is installed with its lifecycle scripts off
   (`--ignore-scripts`), and the trial stops there if the build needs them:
   say so instead of running unknown scripts. Leave the worktree once the
   trial is read.
5. **Decide.** Start from scratch when a must is unmet or most of the
   starter would be deleted. What the person named outranks what the run
   recommends.

Report the choice with its reasons and a line for each candidate dropped.

## Establishing it

1. `github_repo_create` on its card, with the owner, name and visibility the
   person chose: `template` for a starter, or an empty repository for a
   scratch start or a history that is pushed into it.
2. Clone it through `ghq`, never `git init`; keep `upstream` when the
   lineage matters.
3. Ask the Assistant with `message_agent` to record the repository and link
   it to its Group, giving the Group, the repository with its owner and the
   link you need back. The reply wakes you: check the result with `/repos` and
   report it.
4. The skeleton, the project's own instructions and the code are a change on
   the clone, as `skill_view(name="commissioning")` says. Start it before you
   ask the Assistant, or on the person's word after the reply: the turn a
   teammate's reply starts changes no run.

An empty default branch cannot take a pull request. That is a blocker to
settle with the person, never a reason to push the default branch. No
credential and no private record goes into the repository or its
description.

Done shows as the owner, visibility, remotes and the registry link being
what the person chose, read back from GitHub and `/repos`.
