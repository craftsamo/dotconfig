# Engineering - outcome evidence

These are the acceptance counterparts of the planning guides, not a second
implementation or UI grading workflow. Evidence must refer to the actual changed
build/commit, not an earlier screenshot or a different worktree's server.

| Archetype       | Inspect                                                                                                                                                                                                  |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| new-product     | Each Phase's PR delivers what its plan said people can do, observed the way the user will try it; screens match the approved mock or the difference is explained by a later decision in the log          |
| web-content     | Agreed pages, copy, links and target-device rendering are evidenced; pending assets are named                                                                                                            |
| webapp          | Named journeys and relevant auth/data boundaries have execution evidence; external gaps remain explicit                                                                                                  |
| tool            | Representative permitted input/output and failure exit behavior were observed; scheduling claims separately proven                                                                                       |
| bootstrap       | Approved owner/visibility, clone/remotes, workspace link and registry match; skeleton evidence is separate                                                                                               |
| existing-change | Requested outcome, regression/performance evidence and unchanged scope are demonstrated                                                                                                                  |
| web-ui          | `webui_page_read` ran on the changed build and its remaining failures are named; baseline changes are explained by the scope or approved by the user ([rendered-web-ui](../../rendered-web-ui/SKILL.md)) |

Read the run's screenshots and findings when needed to understand an outcome;
do not invent an aesthetic score. Unclear observations go back to the build
session as a bounded request for evidence. Observe only
safe development/test behavior, never duplicate sends/payments in production.

Text and media that another owner wrote keep their own acceptance evidence.
Engineering checks their integration, not authorship. Refer to the workflow
that owns the text where one does: the issue and pull request text you wrote
yourself is accepted by its `github-issue` or `github-pull-request` workflow
(or by Writer, when you asked it for the wording); media is accepted by the
media agent that made the piece, asked with `message_agent` or by the user in
its own chat, when its content, rather than its integration, actually needs a
new acceptance decision.
