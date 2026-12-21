---
name: x-post
description: >-
  X post or thread: holds the inputs and rules for writing, editing or
  analyzing one, with the kernel's procedure for the operation, and the steps
  that save it as a draft in the person's browser composer after their exact
  consent; the person publishes. Not X Articles or Instagram captions.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, x, post]
---

<ReadBeforeWork>

When executing this workflow, require the full `writer-pipeline` kernel and this
workflow in the current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation and the selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.

</ReadBeforeWork>

# X post

Your workflow for one deliverable: an X post or an ordered thread, from the
brief to its saved draft. It holds X's rules for every operation. The kernel's
Write, Edit and Analyze procedures apply; this workflow holds the X post's
inputs and rules for each operation, the checks the piece must pass and the
steps of the save. X Articles, private messages and in-image text are different
subjects. The person publishes: what only the composer or X itself can show (an
account's limits, how the posts render) is theirs to look at, and your report
names it as unchecked.
Apply "X posts and threads", the section for the current operation, "Checks"
and, for a save, "Save". The `<ReadBeforeWork>` block above holds loading and
recovery rules, not X craft.

## Inputs

These add to the kernel's common inputs; "(required)" marks a required one.

**Write**
- `message` (required): the decided content this post must communicate.
- `audience` (required): who this post is for.
- `format` (required): X single post or thread; infer from the request.
- `context`: series, surrounding posts, reply context or occasion.
- `media`: media IDs, supplied paths and verified descriptions, mapped to
  post IDs.
- `action`: requested reader action and actual destination, if any.
- `mentions`: requested account handles; do not invent identities.
- `hashtags`: requested tags or permission to propose relevant tags; no fixed
  count.
- `length`: account-specific limits are not assumed.

**Edit**
- `changes`: name the posts by ID when the target is a thread.
- `format`: keep the original single post or thread format unless a change is
  requested.
- `post_ids`: post IDs to edit; preserve the other posts.
- `media`: existing attachment IDs, paths and descriptions; retain the
  mapping unless changed explicitly.
- `context`: surrounding posts and the approved message brief.
- `mentions`: authorized handle changes; preserve other handles.
- `hashtags`: authorized tag changes; no forced count.
- `length`: never infer current account limits.

**Analyze**
- `focus`: one or more of message, progression, tone, claims, media fit or
  action.
- `context`: surrounding posts, reply context, audience or intended outcome.
- `format`: single post or thread; infer from the supplied material.
- `media`: supplied media or descriptions and their source; unavailable
  visual evidence stays unknown.

**Save** (only when the person asks for the post or thread as a draft on X)
- `account` (required): the person's account the draft belongs to, which the
  composer must show; it comes from the person, never from a skill.
- `target` (required): a new draft, or the named draft it replaces.
- `media`: every file of the draft, mapped to its post ID.

## X posts and threads

Documentary check: 2026-09-08.

Official references:
- https://help.x.com/en/using-x/how-to-post
- https://help.x.com/en/using-x/create-a-thread

[ONS social media](https://service-manual.ons.gov.uk/content/content-types/social-media) supports standalone posts and main/context thread roles, not current limits or mandatory CTAs/counts.
No conclusion-first template or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Write

No logged-in composer test was performed.

| Expression | Draft representation |
| --- | --- |
| Body and line breaks | Plain text |
| Lists | Literal bullets or numbers, not semantic Markdown lists |
| Links | Actual URLs; do not emit `[label](https://…)` as native formatting |
| Emphasis, headings, code, tables | No portable Markdown rendering contract; account-specific editor features need confirmation |
| Media | Attachment IDs outside the body; not an inline Markdown image |
| Thread | Ordered, individually identifiable post bodies |
| X Article | A different rich-text editor; not a long post or thread |

Each post must make its place in the progression understandable. Do not
force a hook, sales pitch or CTA on a factual update. Preserve uncertainty
and qualifications when splitting a claim across posts; do not put the
qualification only in a later post if the earlier one becomes misleading.

Long-post eligibility, media limits and weighted character counting depend
on the publishing surface/account. Do not hard-code remembered limits or
assume a plain character count models URL handling. Measure a limit with a
reliable method or leave the fit unverified; an unverified limit is not an
invitation to post a test.

Source: https://help.x.com/en/using-x/articles

### Craft decisions

Make each unit understandable alone: include its essential subject and claim
qualifier even when the thread gives fuller context elsewhere. Give the unit
a role in the progression, such as main update or explanation, outside its body.
If compressing context, cut redundant setup before eligibility, uncertainty or
source scope. An unsupported hook is not a substitute for a concrete subject.
Use an action/destination only when requested; no mandatory hashtag or CTA.
Core information must remain textual, not depend on emoji or color alone.

### Worked example (fictional, MATERIAL-COMPLETE)

Supplied material: the fictional West shuttle runs on Saturdays during a trial;
there is no Sunday service in that trial. Audience: prospective passengers.
Requested structure: P10 main update, P20 service-context reply; no media,
handles, tags or reader action. Voice is plain and informative.
Creative-fiction allowance: wording this notice, not extra routes or promises.
Draft; IDs and roles below are metadata, not part of the exact bodies:
```text
P10 (main update): The West shuttle runs on Saturdays during the trial.
P20 (service context): The West shuttle trial does not include Sunday service.
```
Rationale: each body names the shuttle and trial; P20 adds context without
holding back a condition that would make P10 misleading when shared alone.
Retain: repeating "West shuttle" is useful identification, not verbal clutter.
Counterexample: "It is finally here!" with details only in a reply loses the
essential subject; "Your weekend travel is sorted" overstates Saturday service.
QA: quote the subject/qualifier in both bodies and map P10/P20 to their roles;
check against supplied service facts. No hashtag, CTA or personal story is needed.
Account fit and audience response remain unverified; textual standalone clarity
is inspectable, not a measured engagement result or permission to publish.

LOCAL adaptation; upstream has no specialized X-post guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[W3C sensory characteristics](https://www.w3.org/WAI/WCAG22/Understanding/sensory-characteristics.html) requires an alternative to graphical-symbol-only instructions; applying this to meaningful emoji is a local adaptation.

Post write rules:
- For a thread, assign stable post IDs and preserve the intended order. Keep
  each post's exact plain-text body separate from IDs and production notes. A
  thread consists of separate X posts.
- Use supplied handles; propose hashtags only if requested, without padding
  to a count. An action is included only when part of the brief. Do not
  select a campaign, schedule or offer.
- Map supplied media IDs to the posts that use them. Distinguish inspected
  media from a supplied description; never claim to have seen unavailable
  material. Unresolved insertion markers such as `[[image:hero]]` are
  internal draft instructions, not post text. A missing required asset
  remains needs-media; do not remove its marker to pretend completion.
- For a thread, use labelled plain-text body blocks; IDs, media assignments
  and notes stay outside them. The bodies reach the save exactly as written,
  never reworded on the way.
- Check: required caveats, claims, handles and action against the brief and
  supplied evidence.
- Check: post order and the ID-to-media mapping. A post describing an unseen
  image needs evidence or correction, not a confident guess.
- Check: plain-text bodies contain no unintended Markdown formatting or
  production markers. Keep body text distinct from metadata so it can be
  consumed verbatim.
- Check: missing required media, unsupported hard constraints or unverified
  required checks prevent a ready-to-publish claim. A text draft may be
  delivered with those gaps explicitly open; it is not a post ready to publish.
- Report: whether the draft is a single post or a thread; the post IDs and
  their media assignments; unresolved assets and decisions. Distinguish text
  complete from a publishable unit. Platform fit and the claims' evidence stay
  as unchecked as the sources leave them, and the exact consent of "Save" comes
  before any draft is entered on X.

## Edit

Preserve the thread's post IDs and the reply relationships represented by
its order. A request to shorten post 2 does not authorize changes to post 1
or a rewrite of the whole campaign. Report an authorized split or deletion
with its old/new ID mapping so the thread can be rebuilt.

Keep qualifications near the claims they constrain. Do not move a caveat
to a later post if the first post becomes misleading on its own. Retain
actual handles and URLs unless a replacement was requested.

Treat bodies as plain text, not Markdown rendered by a browser. Current
long-post permissions and weighted limits belong to the publishing surface;
measure with an available reliable method or leave fit unverified.
Editing a draft never updates a live post or carries over its Publish approval;
a revised draft reaches X only through "Save".

The documentary check is not a composer test.

### Craft decisions

When shortening a named post, preserve enough subject and qualification for it
to stand alone. Read its thread role and adjacent units without rewriting them.
If a hook inflates evidence, change it only within scope; do not invent a more
exciting claim or relocate the caveat to a later reply to save characters.
Preserve stable IDs, supplied voice and effective repetition. A no-op is valid
when the post already works; neither hashtag nor CTA is a mandatory improvement.
Keep core information in text, not exclusively in emoji or image color.

### Worked example (fictional, MATERIAL-COMPLETE)

Supplied material: fictional West shuttle trial, Saturday service only, no
Sunday service. P10 is the main update, P20 its service-context reply. Only
P20 may be shortened; P10, order, IDs and informative voice are protected.
No media, handles, tags or reader action is supplied or requested.
Creative-fiction allowance: notice wording, not additional service claims.
Original P10: "The West shuttle runs on Saturdays during the trial."
Original P20: "It is important to note that the West shuttle trial does not
include Sunday service."
Revised P20 body:
```text
The West shuttle trial does not include Sunday service.
```
Rationale: removing announcement padding saves words without deleting the
subject or moving the qualification. P20 remains a standalone context unit.
Retain: P10 stays unchanged; repeating the shuttle name in P20 helps isolated
readers. If P20 already has the revised wording, return a no-op, not a new hook.
Counterexample: "Not Sundays" loses subject and trial scope when shared alone.
QA: compare P20's subject/qualifier to the material; confirm P10, IDs/order unchanged.
Check supplied hard limits with a reliable method; account fit/engagement are unverified.
The new draft needs the person's approval; no live post or publication approval is updated.

LOCAL adaptation; upstream has no specialized X-post-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.

Post edit rules:
- Identify the changed post IDs and the protected text, claims, IDs, order
  and media. Unspecified content is preserved.
- Re-read the whole thread in context, not only the altered sentence. Keep
  IDs stable; if deleting or splitting a post was authorized, report the ID
  mapping rather than silently renumbering everything. Retain qualifications
  with claims.
- Check: show which request each change satisfies; identify any authorized
  order, format, handle, tag or media change. Unrequested posts remain
  unchanged.
- Check: body text is separate from post IDs, metadata and production
  instructions. Missing media or insertion markers remain explicit gaps, not
  publishable text.
- Check: preserve post-to-media identity. Do not describe unseen material as
  observed, or imply the media was edited by this text operation.
- Check: hard limits only with a reliable available method, recording the
  method. Otherwise unverified; no platform-fit claim from an estimated count.
- Report: the affected post IDs and the ID/media mapping of the complete
  revised file, bodies exactly as saved. State that no live post was changed.

## Analyze

For a thread, quote post IDs and inspect its actual order. Assess whether
the claims retain qualifications when individual posts are read alone.
Describe the opening and progression without requiring a sales hook or CTA.

A long post is not an X Article. Account features and limits are not
inferable from text alone. A screenshot or excerpt can establish only the
visible content; a missing reply or image remains outside the analysis.

If performance is asked about, supplied metrics need their time window and
definitions. Do not infer reach, conversion or audience reaction from tone,
and do not collect metrics or publish a test under this analysis request.

### Craft decisions

For each unit, inspect the essential subject and qualifier when read alone,
then its main/update/context role in the thread. Cite stable IDs and actual order.
If compressed context becomes a misleading hook, quote what was lost and the
evidence needed to recover it; do not rewrite the hook or invent a stronger claim.
Repetition can support standalone meaning. A missing hashtag or CTA is not a
defect unless required by the brief. Check core text without relying on emoji.
Give findings without replacement bodies; account fit and effects need other evidence.

### Worked example (fictional, MATERIAL-COMPLETE)

Supplied material: fictional West shuttle runs Saturdays only during a trial,
with no Sunday service. P10 main update precedes P20 service-context reply.
Voice is informative; no media, tags or CTA requested. Review standalone clarity.
Creative-fiction allowance: this notice, not a real transport-service assertion.
Supplied draft:
```text
P10: The West shuttle runs on Saturdays during the trial.
P20: Not Sundays.
```
Finding: P20's "Not Sundays" lacks its essential subject and trial qualifier.
Evidence: P10 names both, but P20 does not. Consequence: an isolated reader
cannot identify which service or period the restriction describes.
Rationale: thread coherence does not establish standalone meaning; report the gap.
Retain: P10 includes subject, Saturday service and trial scope without a hook;
its plain voice satisfies the brief. Do not fault the absence of tags or CTA.
Counterexample: repeating "West shuttle trial" in a context reply can be useful
rather than redundant. Judge by what detached readers can identify.
QA: compare P20's quote with P10/material; original bodies and stable IDs unchanged.
Do not generate a corrected thread or infer audience reaction. Platform limits and
engagement remain unverified, separate from textual clarity evidence.

LOCAL adaptation; upstream has no specialized X-post-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.

Post analyze rules:
- Anchor observations in exact wording, post IDs and the visible order.
  Review against supplied goals, not generic marketing templates. Tone does
  not prove how an audience reacted. Distinguish inspected media from a
  supplied description.
- Return the analysis, not revised post bodies. A small illustrative
  suggestion may explain a finding, but a corrected draft requires a
  separately requested edit. Never collect live metrics, run a test post or
  publish anything.
- Check: cite the post ID for each substantive finding. Text alone cannot
  establish visual quality, conversion effects, audience sentiment, live
  engagement or an account's platform capabilities.
- Report: no corrected post or publication is implied.

## Checks

The kernel's `<QualityAssurance>` holds the common floor: read the piece whole,
purpose and fidelity, the source trace, a named voice, defects named at their
place, and "cannot verify is not a pass". These are the X post's own must-pass
items. Report each with its evidence; none is scored.

- **Message.** The exact complete draft carries the message, the audience, the
  format (single post or thread), the protected wording and the factual
  qualifications of the brief. An information-only post needs no hook, call to
  action or hashtag, and brevity keeps the subject and its qualifications.
- **Each unit alone.** Every post carries enough subject and context to be
  understood on its own, and a thread's units have distinct roles and a stable
  order. The defect is a detached post that overstates the opening claim because
  its qualifier sits only in another unit. Calibration: for an online session on
  12 September with registration required, "Join us on 12 September" omits the
  access context a detached unit needs: name the online session and the
  registration condition, and never invent a registration URL. A clear
  standalone announcement may pass with no hook, emoji or engagement question.
- **Edit.** Compare the original, the requested changes and the untouched post
  IDs: order, IDs and media assignments stay as they were unless the scope says
  otherwise.
- **Separable bodies.** The text of each post is separable from IDs, markup fences
  and production notes, so it can be saved exactly as written. An unresolved
  insertion marker or a required attachment that is unavailable means the unit is
  not ready to publish. No current platform limit is invented, a rough count is
  not a measured fit, and an unresolved required check stays unverified.
- **Claims of a piece asked for by another agent.** For a campaign piece, the
  asker's claims and legal evidence are inputs: trace each claim to what the
  asker supplied, and report that platform and legal review stay with the asker
  and the person.
- **Analysis.** The report answers the question, anchors each substantive
  finding to a post ID or quote and keeps observation, interpretation and
  unknowns apart. A description need not invent defects, and a claim that
  brevity "will increase reach" has no textual proof: presented as fact it is a
  defect of the report.
- **After a save.** The reopened draft matches the approved bodies and media in
  order, and nothing went out (see "Save").

## Save

The save is its own step, after the person approved this version of the text
(the kernel's `<Delivery>`). A request for the text alone saves nothing, and
neither an approved outline nor a file on disk is consent to save. X has no tool
and no card: the draft is saved in your own browser's composer, only in a turn
the person started with you and only after their exact consent in that chat,
which `x-draft-post` and `service-drafts` describe.

A campaign piece Marketer (or another agent) asks for through `message_agent` is
written, checked and returned in that turn with the path of its file; the asker's
claims and legal evidence are inputs you carry, never something you verify, and
the save waits for the person's own turn with you.

Before the first question about a save, load `skill_view(name="service-drafts")`
and `skill_view(name="x-draft-post")`. An unreadable one stops the save: say so.

Settle with the person, and record in the job's `brief.md`:

- **The account.** The person's account the draft belongs to, which the composer
  must show. The handle comes from the person; no skill carries one.
- **Target.** A new draft, or the named draft it replaces; a replacement is read
  from the draft list first, and a change since the person approved is asked anew.
- **Text and media.** The exact bodies by post ID and every media file mapped to
  its post; a long post, a thread or a media combination is checked against what
  the composer offers, never assumed from an ordinary text draft.
- **Left alone.** Publishing, scheduling, replying, the audience and who can
  reply stay the person's whatever the page offers.

Then show the exact text and media (as a file in the question's `context` where it
runs past a phone screen), disclose the account risk once per job as
`x-draft-post` says, and ask with `clarify` for the save of this version. The
route's own steps follow: the composer, the save-as-draft action, the reload from
the draft list and the proof that nothing was published. Where Writer's browser
is not set up yet (no identity, or the composer is not signed in), stop and tell
the person that it is not; never use another agent's browser or sign in yourself.

Nothing is published: the person publishes, and a saved draft is not a post.
