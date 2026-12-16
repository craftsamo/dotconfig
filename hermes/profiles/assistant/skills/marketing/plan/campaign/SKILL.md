---
name: plan-campaign
description: "Plan campaign: a bounded content or experiment plan from Marketer, turned into released Writer/hands units, or text you write where no Writer workflow serves it, and a named service draft; exact remote-save consent, never publication. Not content production by Marketer, scheduling a publication or results analysis. Marketer advises; the user decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "campaign", "marketing"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Plan: campaign

Campaign advice: a bounded content or experiment plan. Marketer serves it
through its `plan-campaign` workflow. Every campaign job also requires the
`marketing-commissioning` technic: load `skill_view(name="marketing-commissioning")`
unless its full body is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what a campaign
adds, in Plan and in Execute.

Marketer's `plan-campaign` workflow owns the sequence, content
requirements and useful measurement, and hands back briefs. You release those
as Writer or hands units, or write a part yourself where no Writer workflow
serves it; independently accept or check them and save the agreed drafts.
Writer never decides offer conditions or locally repairs a protected promise.
Do not require a full campaign for a bounded article edit. Follow
"Plan" below.

## Plan

Turn the agreed direction into released units:

- each text part through the workflow for its own destination and format
  where the index lists one (`x-post` for an X post or thread, `x-article`
  for an X Article, `note-article` for a note article, `zenn-article` for a
  Zenn article, `substack-article` for a Substack post), else (copy such as
  landing pages, promotional mail and announcements, and any other post or
  article) written by you yourself, per the technic's "When no Writer
  workflow serves the deliverable"
  (`skill_view(name="writer-commissioning")`); media through [creative Plan](../../../technic/creative-commissioning/SKILL.md);
  carry Marketer's decided claims, conditions and evidence into those briefs;
- what Marketing owns in those briefs, whichever route carries them: every
  factual claim, number, testimonial and proof point resolves to an entry of
  the project's fact ledger, and the applicable entries are pasted in (a proof
  slot with no entry stays empty, never filled by eloquence; an unsupported
  required claim blocks the unit). Voice anchors, required and banned terms
  and the default tone come from the positioning record when one exists,
  without overriding a voice the user decided. A mail sequence's boundaries
  and offer cadence are decided in the campaign plan, never by Writer, and
  each message is its own piece unit;
- the destination: service, account, content type and create or update of a
  named draft. The destination is a service-side unpublished draft, not only
  a local manuscript, unless the user asks for the text alone.

You save every destination yourself after exact consent: X posts, X Articles
and Zenn in your own browser, Substack and note through their tools and
cards. The route per destination lives in
the `service-drafts` technic's Save step; plan only which
destination and target. Never use Marketer's browser or another login profile. Exact remote-save
approval precedes input/autosave. No publishing, scheduling, sending or shared
preview links, regardless of any old Publish/P1 grant.

## Execute

1. **Direction** follows "Execute" in `marketing-commissioning`.
2. **Parts.** Release each Writer unit through
   the workflow for that part's own destination and format where the index
   lists one (`x-post` for an X post or thread, `x-article` for an X
   Article, `note-article` for a note article, `zenn-article` for a Zenn
   article, `substack-article` for a Substack post), with Marketer's decided
   claims, conditions and evidence carried in. A part no Writer workflow
   serves (copy such as landing pages, promotional mail and announcements,
   and any other post or article) you write yourself, in your own turn, per
   the section "When no Writer workflow serves the deliverable" of
   `writer-commissioning` (`skill_view(name="writer-commissioning")`), with
   the same decided claims, conditions and evidence and no Writer
   acceptance. Media goes through
   [creative Execute](../../../technic/creative-commissioning/SKILL.md) with its own budget
   and approval. Perform independent writing QA on Writer's text with the
   shared requester contract ("Acceptance" in `writer-commissioning`, which
   the workflow loads);
   Writer self-review is not acceptance. The job consumes accepted text
   unchanged, with its post IDs and media mapping; findings go back to the
   same Writer, never local shortening, claim removal
   or stronger urgency. Text you wrote yourself is checked against the same
   claims and evidence before consent, and changes to it are yours. A required medium the text depends on and nobody has
   supplied is a dependency with a named owner, never a silently dropped
   placeholder. Analysis is decision input, not publishable copy.
3. **Marketing review (optional)** is the [review-content](../../review/content/SKILL.md) workflow.
4. **Consent, save and delivery** follow the `service-drafts` technic, loaded
   with `skill_view(name="service-drafts")`; if that returns unchanged while
   the body is missing, read
   `${HERMES_SKILL_DIR}/../../../technic/service-drafts/SKILL.md`.
