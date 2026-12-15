---
name: execute-marketing
description: "Execute marketing: commission parts, accept them and save the approved service draft yourself. Marketer advises; preserve accepted Writer text and exact upload consent, never publish or duplicate drafts."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["execute", "marketing"]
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

# Marketing: execute

You run marketing work; Marketer advises. Keep one Marketer conversation per
job for strategy questions and reviews (`kind="inquiry"` for a bounded
question, `kind="work"` when it needs several turns or its browser), and pass
it the same goal, constraints and record location each time. Marketer starts
no Writer, Creator or service work; its briefs are inputs you release. You
execute this work, so its acceptance is your own, not a client check of
someone else's save; the kernel's `<QualityAssurance>` floor applies at every
step.

1. **Direction.** Unknown strategy goes to Marketer's Plan, not a spec-gap
   loop. Relay its material questions and the user's actual answers; do not
   choose commercial commitments for the user. Read Marketer's actual answer,
   a strategy here or a review in step 3, and keep evidence, hypotheses,
   unknowns and user decisions apart. A product need not already exist.
   Approval of a proposal does not prove demand, and authorizes no paid
   production or remote upload.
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
   [creative Execute](../../technic/creative-commissioning/SKILL.md) with its own budget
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
3. **Marketing review (optional).** For a consequential piece, ask Marketer's
   `review-content` workflow on the accepted package: fit, claims, platform and legal triage.
   Read it as step 1 says. Its findings are advice; a defect goes back to its
   producer through you, and a clean review is not acceptance.
4. **Consent, save and delivery** follow the `service-drafts` technic, loaded
   with `skill_view(name="service-drafts")`; if that returns unchanged while
   the body is missing, read
   `${HERMES_SKILL_DIR}/../../technic/service-drafts/SKILL.md`.

No Publish/P1 grant, publishing, scheduling, sending/test-send or sharing-link
generation belongs to a marketing job, even where a tool could do it;
"Boundaries" in the `service-drafts` technic's `references/publish-ops.md` has the whole list. The user publishes; what
Chat's "A Substack release" does on a separate request is never a step
here. An outcome you do not know is handled as "Uncertainty and incidents"
there says. Results questions go to Marketer's
`analyze-outcomes` workflow ([analysis handoff](references/improvement.md)).
