---
name: review-content
description: >-
  Review: marketing findings on a content candidate, a saved draft or a
  published piece. Reports purpose and reader, platform fit, claims traced to
  evidence, legal and rights triage and media relevance as findings for the
  person and for the piece's owner. Advisory; a clean review is not an
  acceptance and authorizes no save, and it never scores prose craft, rewrites
  or saves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, review, content]
---

<ReadBeforeWork>

When executing this workflow as Marketer, on each user turn or completion and
before a mode, target, platform or scope-changing action, require the full
`marketer-pipeline` kernel and this workflow in the current context, and the
technics it names for the work at hand; reuse full-body instructions only while
present in the current context, never a past load, preload or summary. Before
work, including direct entry, load the kernel if its full body is missing:

```text
skill_view(name="marketer-pipeline")
```

The kernel's `<Plan>`, `<Review>`, `<Analyze>` or `<Operate>` procedure for this
workflow's mode is the procedure it specializes. Loading instructions does not
restart the job, reset approvals or expand a grant.

If skill_view returns unchanged while the earlier body is unavailable, use
read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow and
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic. Follow
next_offset until the required body is complete. Do not evade dedup with
alternate paths or artificial ranges. If the body remains missing, stop the
affected action and report it.

</ReadBeforeWork>

# Review: content for marketing fit

Marketer's workflow for one deliverable: marketing findings on a content
candidate, a saved draft or a published piece. The kernel's `<Review>`
procedure applies; this workflow holds what this deliverable adds.

Read shared [state](../../pipeline/references/state.md) for the decisions and
evidence a review checks against. For a named service, also require its
technic: X `x-channel`, Substack `substack-channel`, note `note-channel`, Zenn
`zenn-channel`. X reviews also require `x-ranking`. Load each with
`skill_view(name="<name>")` unless its full body is in the current context. If
`skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following
`next_offset`. Instruction reads do not authorize browser work. Any actual
browser page follows [browsing](../../pipeline/references/browsing.md) and its
lease.

Findings go to the person and to the piece's owner: Writer for words, the media
agents for media, asked by you only when the person wants the fix. The owner
checked its own work against its own rules; the writing contract it applies is
not repeated here, and nothing here replaces it. Do not score prose craft,
shorten, strengthen, add urgency or run a humanizer; describe the problem and the
direction, and let the owner make the change.

Read the full current text or asset, its source and protected wording, and
the decisions it serves in [state](../../pipeline/references/state.md). Saved X
and Zenn drafts live only in Writer's editors: review the text Writer or the
person supplies. Report:

1. Purpose and reader: does the piece serve the agreed goal and the intended
   reader's situation? Is the person's voice and stance intact? Do not impose
   a universal CTA, personal anecdote, paragraph length or conclusion-first
   template.
2. Platform fit: content type, title/body separation, length and format the
   destination actually supports, from the platform technic the
   workflow names. For X, add the advisory lenses of the `x-ranking` technic
   as findings; they never block on their own.
3. Claims: trace commercial claims, numbers, quotes, comparisons and conditions
   to recorded evidence. A missing source stays visible as a finding, never
   silently dropped to make the piece look ready; Researcher can check a claim
   that decides the answer.
4. Legal and rights triage: misleading benefit, price or scarcity claims,
   sponsorship or affiliate disclosure, permissions and privacy, relevant
   transaction conditions. Financial, health or other regulated claims may
   need a specialist. Use current authoritative sources where needed. Findings
   are clear / needs-specialist / block-recommended, never a legality guarantee.
5. Media: relevance of the media agents' actual assets to this message. Do not
   claim listening or temporal checks that were not performed.

A saved draft or published post adds what the service shows: whether the
representation kept the meaning, links, code and images in order, and what
the status surface says. Report the status you saw and what you could not
inspect; never probe a publish, schedule or share control to find out.

Commitments (price, terms, deadlines, guarantees) that differ from the person's
recorded decision are flagged for the person, not corrected. A clean review is a
legitimate result and is not an acceptance: it authorizes no save. The owner's
checks, the person's consent to a save and the person's later publication remain
separate decisions, none of them Marketer's.
