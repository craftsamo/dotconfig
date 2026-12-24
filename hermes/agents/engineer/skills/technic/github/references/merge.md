# Merging pull requests

How to merge is the `github_pr_merge` mechanics in
`skill_view(name="github-tools:pull-requests")`. This adds what this user
expects of a merge: which method, which message, in which order, and how to
read what went wrong. It applies only after the user said to merge that pull
request; green CI never implies it.

## Before the card

1. `github_pr_read` `view`: `mergeable`, the merge state, the base, the commit
   count (`size.commits`), the checks, the review decision, and `stack`. Keep
   the head commit it shows: it is the `head_sha` of the merge.
2. Wait for CI as [ci](ci.md) says: no pending check is not green.
3. Count the commits of every pull request in a batch, the top one included,
   before presenting the plan: a miscount changes the method.

## Method and message (this user's convention)

For a pull request that lands alone. Two or more stacked layers landing in
one merge follow "Stacks and chains" below.

- **One commit: squash.** `subject` = the commit's own subject + ` (#n)`,
  `body` = the commit's own body (read it with `git log -1 --format=%B <sha>`
  in a clone). Always pass both: repository squash settings and other
  merge screens then cannot change what lands.
- **Several commits: a merge commit, not squash.** `subject` = the PR title +
  ` (#n)`, `body` = `""`. The history keeps its commits and the PR title is the
  one summary line. "Squash everything with the PR title" is the wrong
  reading.
- **A method the user names for this merge replaces the default.** Still
  pass `subject` and `body`, so nothing else decides what lands.
- **When the repository does not allow that method** (`github_repo_read`
  `view` shows the merge settings; `github_pr_merge` refuses it), stop and
  tell the user.
  Never fall back to another method on your own.
- **Every message that lands is scanned first** for repo-external words, as
  [text-hygiene](text-hygiene.md) says:
  - one commit: pass the cleaned body to `github_pr_merge` (main stays clean, the
    branch does not need a rewrite);
  - several commits: the branch's messages must be rewritten first, which
    is history surgery ([history-repair](history-repair.md)).

## Stacks and chains

- **Native stack or chain?** A chain is pull requests whose bases point at
  each other; a native stack is what `github_pr_read` `view` shows as `stack`
  (null otherwise; merged members stay listed). Say "native stack" only after
  that check; never call a chain stacked.
- **A stack whose layers serve one goal lands once, when it is done, as one
  merge commit.** Wait until every layer is green and name the layers to the
  user. Landing layer by layer would leave a half-built goal on main for as
  long as the rest takes. The number of layers does not change this.
- **GitHub's merge cannot make that commit, and you cannot push main.**
  `github_pr_merge` with `with_lower_layers: true`, the stack merge page and
  the mobile app all make one merge commit per layer, the lower ones under
  the repository's default message (`Merge pull request #n from …`). The one
  commit comes from a clone: a `--no-ff` merge of the top layer into main and
  a fast-forward push, and `git_push_send` refuses the default branch. So a
  stack of two or more layers is the user's to land: hand it over as below.
- **Its message names the goal and every layer:** the title = the goal in the
  style of a pull request title + ` (#<top>)`, the body = one line per layer,
  bottom-up, `- #<n> <title>`. Every layer's commits stay in the history
  under it, whatever their counts. Its commits land as they are, so the text
  scan covers each layer's messages as for several commits above.
- **Before handing it over, check that the push can land it.**
  `github_repo_read` `view` shows `merge.delete_branch_on_merge` true: the
  deleted branch of each lower layer is what moves the pull request above
  onto main and marks it merged; without it every upper layer stays open for
  good, and closing one would mark its landed work unmerged.
  `github_ruleset_read` (`list`, then `view` for each active branch ruleset,
  its conditions applied to main and the layer branches, and the classic
  rules `list` returns) shows
  nothing that refuses a direct push to main (a required pull request,
  required reviews or checks, linear history, a merge queue, restricted
  updates) or the deletion of the layer branches; `classic: null` means the
  classic rules could not be read, which fails the check. And the stack is
  whole: each layer's head is in the top layer's history
  (`git merge-base --is-ancestor <layer head> <top head>` in a fetched
  clone). When a check fails, tell the user which and hold the handoff back;
  fixing it, or a GitHub merge with one merge commit per layer, is their
  choice.
- **The handoff:** the title and the body to paste, each in its own block,
  the top layer's branch and the head commit whose checks you read, and the
  outcome the user makes in their own clone (or an OpenCode session of their
  own): on main as just fetched, a merge commit of that head, never a
  fast-forward, carrying the title and body, pushed to main as a plain
  fast-forward. Ask them first to confirm the branch still points at that
  head; if it moved, you read the stack again before a new handoff. A
  conflict means the stack is behind main, and its rebase comes first
  ([history-repair](history-repair.md)). A push refused because main moved
  is merged again on the new main, never forced; any other refusal (a hook, a
  rule, a permission) comes back to you as it is.
- **When the user chooses GitHub's merge anyway**, knowing it lands one merge
  commit per layer: `github_pr_merge` on the top pull request with
  `with_lower_layers: true` (without it the call stops and lists the layers
  below), `subject` and `body` the stack's title and body, which label the
  top layer's merge commit only.
- **Squash on a stack** makes one commit per layer, each with that layer's
  default message; a `subject` renames only the top layer's commit. Only when
  the user asks for it; a repository that allows no merge commit is stopped
  and told, as above.
- **A lower part first** only when the user asks (another job needs that
  base now): one layer is `github_pr_merge` on it with the one-PR rules
  above; several are handed over as above, with the highest layer to land as
  the top. Then read the next one with `github_pr_read` `view` (its base is
  now the trunk, its commits are only its own, its additions match the
  original) and wait for its CI before its card.
- **After a merge-commit landing, check that it took and where it forked**,
  in a fetched clone, with main's commit from before the landing noted:
  every layer's pull request reads merged (`github_pr_read` `view`). For the
  landing commit C, C^1 is that earlier main and C^2 the top layer's head.
  After a GitHub merge, walk its merge commits in first-parent order
  (`git rev-list --first-parent --reverse <earlier main>..origin/main`): the
  bottom layer's has the earlier main as its first parent, each later one the
  merge before it, and each second parent is that layer's head, bottom-up.
  When the stack already held that
  main, `git rev-parse C^1` also equals `git merge-base C^1 C^2` and
  `git diff --stat <top head> origin/main` is empty; when main had moved on,
  that diff shows only main's newer work. Look at `git log --graph` too.
  Never report "all merged, matches" from equal trees alone: the tree is the
  same even when the history has the wrong shape.
- **A layer that still carries merged commits, or a `Merge branch 'main'
into …` commit, is broken, not normal.** Its fix is a rebase onto main with
  a lease (the user's go, a build run, or the stack's own rebase in GitHub's
  page); never explain it away, and never say who made the merge commit (the
  record cannot tell). For future updates recommend "Update with rebase" (the
  arrow beside Update branch). A clean diff after such an update does not mean
  a clean commit list: read the commit count too.
- **Blocked by rules:** when GitHub says `blocked`, read `github_ruleset_read`
  `list` to name what blocks it (a required check that cannot run, a
  review). Bypassing it is the user's own act in GitHub's page: say plainly
  that no CI would run on the merged commit.
- **Building layered work:** the build run commits the work on its own
  branch and cuts the lower layers of a stack below it, and on the user's own
  repositories opens and links them itself once you have accepted the work;
  on another owner's you open and link them (`github_stack_link`). An
  existing chain is linked without touching branches
  ([history-repair](history-repair.md) "Linking a chain"). Check `stack` on
  the newest PR once the layers are open.

## BEHIND is not a conflict

- GitHub never rewrites a chained (non-native) PR's commits: it only
  retargets the base when the lower PR merges. After lower PRs were
  squash-merged, the next one shows `behind` with `mergeable`: its branch
  still carries the originals while main has their squashed copies.
  Read `git_repo_read` `conflicts` and the PR's mergeability before reporting
  "behind, no conflict". If a local merge simulation is needed, tell the user to run
  `git merge-tree --write-tree origin/main origin/<branch>` in the clone
  (a bare tree hash, no conflict lines); do not run it yourself. The fix is a
  rebase of the chain, not conflict resolution.
- When handing over a chain for the user to merge by hand, say the rule in
  the same message: bottom-up with "Create a merge commit", or merge one and
  ask for a rebase of the rest before the next.
- When the user reports a conflict after merging by hand, read the real state
  first (`github_pr_read` `list` with state `all`, `git log origin/main`): it
  may already be resolved and merged.
- Two kinds of merge commit exist; do not conflate them. The one a PR merge
  makes follows the repository's merge-commit settings (the PR title for a
  plain merge). The one "Update branch" or a stack sync makes always reads
  `Merge branch 'main' into <branch>`; no setting touches it. A squash
  leaves neither. Show a real pair from `git log --graph --format='%h %p | %s'`
  rather than explaining in the abstract, and only when asked.
- If the user doubts a squash happened, show evidence: the merge commit has
  one parent (`git rev-list --parents -n1 <sha>`), the original is not an
  ancestor of main (`git merge-base --is-ancestor`), and their content diff
  is empty.

## A wrong squash message: find the surface first

Some merge screens (the mobile app's stack merge among them) build their own
title and body and ignore the repository's settings. Ask or look at which
surface made the message before changing any setting, and do not say a
setting fixed it until the user confirms on that surface. The fix that works
everywhere: merge with `github_pr_merge` and an explicit `subject` and `body`.

## After the merges

When the user asks to tidy up branches, load `skill_view(name="git-tools:repo")`
and `skill_view(name="git-tools:worktree")`. Fetch with
`git fetch --prune origin`, inspect `git_repo_read` `status`, and list branches
and stashes with `git branch -r`, `git branch` and `git stash list`. List
worktrees with `git_worktree_read` `list`; remove a person's own landed task
worktree with `git_worktree_remove`, on its card. It never forces removal and
deletes the branch only once landed; a remote holding only main is not proof
that an unlanded local branch is disposable.

Resetting the clone or deleting an unlanded branch is the user's to do. Tell
the user to run `git reset --hard origin/main` only after explaining what
local changes it discards. Tell the user to run `git branch -D <branch>` only
after naming the unlanded work it discards. Finish by showing the branches
and worktrees left. Worktrees `opencode_worktree_enter` made are not part of
that pass: `opencode_worktree_leave` removes each one with its sessions and
landed branches right after its merge (`opencode-tools:worktree`; a branch
merged by squash is kept as `not_landed`, which you report to the user), so
never remove one with `git_worktree_remove` or by hand.
