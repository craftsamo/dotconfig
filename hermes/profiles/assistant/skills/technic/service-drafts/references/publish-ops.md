# Service drafts

Every marketing save ends at an unpublished draft on the service, saved by
you and reopened. Each route's skill owns its mechanics, what consent there
must name and what its card covers; [Service drafts](../SKILL.md) Consent step owns the
order of consent and each route's last gate. These rules hold across routes.

## Record and updates

- Record in the task record, before editor entry: the input version or hashes,
  the target, the approving user message (not your own summary of it) and the
  route. Record the draft's identity as soon as the service assigns one.
- For an update, approval also binds the current remote content you read: if
  that changed since the user approved, read it again and ask anew. Never
  overwrite a human edit.

## Boundaries

- No publication, scheduling, send/test-send, audience or visibility change,
  Publication association or sharing/preview link, even where a tool offers
  it. Published or scheduled targets are out of scope.
- Authentication challenges go to the user.
- Wording changes go back to Writer; a markup-only representation fix may
  change markup, never meaning, wording, URLs or qualifications, and the
  user sees the changed text before approving it.

## Verification

Reopen the same object, by the private identity the service gave the draft
(its editor URL, key or id), through the service's draft management or the
tool's read. Compare title, body, links, code, images and every other
attachment, and their order, with the approved version, and confirm
unpublished status from an actual status surface. On a tool route the
evidence is the tool's own result and a read made after it: for note the
result's key, `edit_url` and `verified` and a fresh `draft` read showing
`status: draft`; for Substack the result and a fresh `substack_draft_read`
`view`.

Report `draft-created`, `draft-updated`, `save-uncertain` or `blocked`. A
saved badge, typed-text screenshot, local file, guessed URL, sharing or
preview link, or HTTP success alone is not a verified save.

## Uncertainty and incidents

A denial or a timeout on a tool's card means nothing was saved. When the
save itself was interrupted or timed out, look for the known draft before
anything else; never create a second draft to recover and never delete one
as cleanup. If that read cannot tell whether the draft was saved, report
`save-uncertain` with what you know and do not repeat the write. If it shows
the write did not land, say what you found and repeat it only on the user's
say-so, within the route's rules.

An unexpected publication, send or other public effect is an incident: stop,
report the known URL and effects, keep the evidence and let the user decide.

Old P0/P1 jobs/grants and old Marketer draft records are not silently adopted;
reconcile and release new draft-only work. Historical posts/records stay
unchanged.
