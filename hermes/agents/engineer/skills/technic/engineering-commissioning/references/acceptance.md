# Engineering - delivery and optional close-out

Implementation normally completes with a real task-branch PR, accurate
description, verification evidence and remaining risks. Read the current CI
state with `github_pr_read` `view` (and `github_run_read` for a failure);
pending/unavailable checks are not green, and a required failed check prevents
unqualified acceptance. PR creation never means it was merged or deployed.

Only when the user separately asks to merge: read `github_pr_read` `view` and report
the actual base/head, draft state, required CI checks, review state, GitHub's
merge state and what the closing references will close. For a stack, verify the
target layer and dependent layers: merging a layer also lands the open layers
below it. A first layer must not close an Issue whose remaining scope belongs to
later layers. The merge itself is `github_pr_merge`
(`skill_view(name="github-tools:pull-requests")`), with the method and message
`skill_view(name="github", file_path="references/merge.md")` sets: its card, pinned to the head
commit it shows, is the user's explicit go; follow [GitHub
operations](github-ops.md). A stack of two or more layers serving one goal is
not merged through it unless the user chose GitHub's merge for it: the user
lands it from a clone, with the handoff that reference gives, and no card is
raised.

After an authorized merge, check the actual resulting PR/Issue state. Do not
claim an Issue closed merely because a closing keyword exists. Acceptance
ties each criterion of the unit's issue to evidence, and the close-out
follows [GitHub boundaries](github-ops.md): the
unit's issue closed and its Status Done, read back from GitHub; when it was
the last unit, the parent's acceptance checked, the parent closed and Done.
A job the user excluded from GitHub gets no Issue or board close-out.
