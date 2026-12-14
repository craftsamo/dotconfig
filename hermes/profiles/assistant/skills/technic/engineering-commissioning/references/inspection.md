# Engineering - outcome evidence

These are the Client-facing counterparts of the planning guides, not a second
implementation or UI grading workflow. Evidence must refer to the actual changed
build/commit, not an earlier screenshot or a different worktree's server.

| Archetype | Inspect |
| --- | --- |
| new-product | Each Phase's PR delivers what its plan said people can do, observed the way the user will try it; screens match the approved mock or the difference is explained by a later decision in the log |
| web-content | Agreed pages, copy, links and target-device rendering are evidenced; pending assets are named |
| webapp | Named journeys and relevant auth/data boundaries have execution evidence; external gaps remain explicit |
| tool | Representative permitted input/output and failure exit behavior were observed; scheduling claims separately proven |
| bootstrap | Approved owner/visibility, clone/remotes, workspace link and registry match; skeleton evidence is separate |
| existing-change | Requested outcome, regression/performance evidence and unchanged scope are demonstrated |
| web-ui | `webui_page_read` ran on the changed build and its remaining failures are named; baseline changes are explained by the scope or approved by the user ([rendered-web-ui](../../rendered-web-ui/SKILL.md)) |

Read the run's screenshots and findings when needed to understand an outcome;
do not invent an aesthetic score. Unclear observations go back to the build
session as a bounded request for evidence. Observe only
safe development/test behavior, never duplicate sends/payments in production.

Accepted Writer text and Creator media keep their own acceptance evidence.
Engineering checks their integration, not authorship. Refer to the workflow
that owns the text where one does (`x-post`, `x-article`, `note-article`,
`zenn-article`, `substack-article`, `mail-message`, `chat-message`,
`github-issue`, `github-pull-request`), else the "When no Writer workflow
serves the deliverable" section of `writer-commissioning`
(`skill_view(name="writer-commissioning")`), or to
[creative](../../creative-commissioning/SKILL.md) when their content, rather
than its integration, actually needs a new acceptance decision.
