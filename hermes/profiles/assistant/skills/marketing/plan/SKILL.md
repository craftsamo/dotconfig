---
name: plan-marketing
description: "Plan marketing: consult Marketer on strategy, then plan the execution yourself. Turn agreed direction into Writer/hands units, or text you write where no Writer workflow serves it, and a named service draft; exact remote-save consent, never publication."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "marketing"]
---

<ReadBeforeWork>

Re-evaluate the entry when the request, mode or domain changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`.
Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.
Read only applicable detail references below.

</ReadBeforeWork>

# Marketing: plan

Marketer is the strategy advisor: reader/offer discovery, positioning, channels,
campaigns, review findings and outcome interpretation, with its private
strategy record. You own the execution plan: which Writer and hands units to
release, the text you write yourself where no Writer workflow serves it,
their acceptance and the service-side draft. The user owns
commitments, approvals and publication. Do not build a parallel strategy;
do not hand Marketer execution either.

Ask Marketer when direction, audience, offer, channel, timing or the reading
of results matters: `specialist_call(target="marketer", kind="inquiry")` for a
bounded question, `kind="work"` for a multi-turn strategy conversation or
anything that needs its browser. Give it the goal, current context and
evidence, priorities, constraints and the existing private record location
when known. A product or settled positioning need not exist. Relay its
questions and the user's actual answers; its proposals are hypotheses until
the user decides. Marketer returns briefs, not started work.

Turn the agreed direction into released units:

- each text part through the workflow for its own destination and format
  where the index lists one (`x-post` for an X post or thread, `x-article`
  for an X Article, `note-article` for a note article, `zenn-article` for a
  Zenn article, `substack-article` for a Substack post), else (copy such as
  landing pages, promotional mail and announcements, and any other post or
  article) written by you yourself, per the technic's "When no Writer
  workflow serves the deliverable"
  (`skill_view(name="writer-commissioning")`); media through [creative Plan](../../technic/creative-commissioning/SKILL.md);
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

Legacy local reference names below remain pointers to Marketer's advice, not
competing plans: [positioning](references/positioning.md),
[offer/channels](references/offer-channels.md), [funnel](references/funnel.md),
[campaign](references/campaign.md), [state](references/marketing-state.md).
Marketer writes its strategy record; relay user answers without turning
hypotheses into decisions.

Marketing remains resident-only. Follow
[Execute](../execute/SKILL.md), which also holds the job's acceptance.
