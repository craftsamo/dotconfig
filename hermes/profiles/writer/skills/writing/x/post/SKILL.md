---
name: x-post
description: >-
  X post or thread: holds X's rules for writing, editing or analyzing one,
  read with the post leaf for the operation. Not X Articles or Instagram captions.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, x, post]
---

<ReadBeforeWork>

When executing a post leaf's X rules as Writer, require the full
`writer-pipeline` kernel, this workflow and the leaf for the operation in the
current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation, subject and selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.
A Client reading a form, reference or workflow for briefing does not execute
this procedure or inherit Writer's role.

</ReadBeforeWork>

# X post

Writer's workflow for one deliverable: an X post or an ordered thread. It
holds X's rules for every operation. The leaf owns the form, Procedure, QA
and Report: `write-post` to draft, `edit-post` to revise, `analyze-post` to
evaluate. This workflow adds X's rules and does not repeat the leaf.
Apply "X posts and threads" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not X
craft.

## X posts and threads

Documentary check: 2026-09-08.

Official references:
- https://help.x.com/en/using-x/how-to-post
- https://help.x.com/en/using-x/create-a-thread

[ONS social media](https://service-manual.ons.gov.uk/content/content-types/social-media) supports standalone posts and main/context thread roles, not current limits or mandatory CTAs/counts.
No conclusion-first template or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Write (`write-post`)

No logged-in composer test was performed.

| Expression | Draft representation |
| --- | --- |
| Body and line breaks | Plain text |
| Lists | Literal bullets or numbers, not semantic Markdown lists |
| Links | Actual URLs; do not emit `[label](URL)` as native formatting |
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
assume a plain character count models URL handling. The publishing owner
checks actual fit; an unverified limit is not an invitation to post a test.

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

## Edit (`edit-post`)

Preserve the thread's post IDs and the reply relationships represented by
its order. A request to shorten post 2 does not authorize changes to post 1
or a rewrite of the whole campaign. Report an authorized split or deletion
with its old/new ID mapping so the publishing owner can rebuild the thread.

Keep qualifications near the claims they constrain. Do not move a caveat
to a later post if the first post becomes misleading on its own. Retain
actual handles and URLs unless a replacement was requested.

Treat bodies as plain text, not Markdown rendered by a browser. Current
long-post permissions and weighted limits belong to the publishing surface;
measure with an available reliable method or leave fit unverified.
Editing a draft never updates a live post or carries over its Publish approval.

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
The new draft needs acceptance; no live post or publication approval is updated.

LOCAL adaptation; upstream has no specialized X-post-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.

## Analyze (`analyze-post`)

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
