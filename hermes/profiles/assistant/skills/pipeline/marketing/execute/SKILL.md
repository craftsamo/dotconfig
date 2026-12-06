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
Check the kernel and common mode procedure independently. Load each whose full body is missing:

```text
skill_view(name="assistant-pipeline")
skill_view(name="assistant-pipeline", file_path="references/execute/index.md")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../SKILL.md` and `${HERMES_SKILL_DIR}/../../references/execute/index.md`.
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
no Writer, Creator or service work; its briefs are inputs you release.

1. **Direction.** Unknown strategy goes to Marketer's Plan, not a spec-gap
   loop. Relay its material questions and the user's actual answers; do not
   choose commercial commitments for the user.
2. **Parts.** Release Writer units through
   [writing Execute](../../writing/execute/SKILL.md): write-post /
   edit-post / analyze-post, write-copy / edit-copy / analyze-copy, or the
   article leaves, with Marketer's decided claims, conditions and evidence
   carried in. Media goes through [creative Execute](../../creative/execute/SKILL.md)
   with its own budget and approval. Perform independent writing QA with the
   shared requester contract ([writing QA](../../writing/qa/SKILL.md));
   Writer self-review is not acceptance. The job consumes accepted text
   unchanged; findings go back to the same Writer, never local shortening, claim removal
   or stronger urgency. Analysis is decision input, not publishable copy.
3. **Marketing review (optional).** For a consequential piece, ask Marketer's
   review on the accepted package: fit, claims, platform and legal triage.
   Its findings are advice; a defect goes back to its producer through you,
   and a clean review is not acceptance.
4. **Consent.** Load the destination's route skill from step 5 before you
   ask: it owns what consent on that route must name, what its card or
   editor does, and what comes before the user sees the text (note's format
   check, X's account-risk disclosure). Then, before any editor entry or
   tool write, present the exact content/assets, account/service and
   create/update target with acceptance evidence, and get the user's
   explicit approval; approval of an outline or a local file is not
   remote-save consent. The last gate depends on the route:
   - **A tool route (note, Substack):** the tool's card, or a standing
     answer where its skill allows one for that action.
   - **Zenn:** confirm once more with `clarify` right before opening the
     editor, quoting the account, the target and the content's first line.
   - **X:** no second confirmation when, in this conversation, the user
     already agreed in chat to the exact text and media, the account, and
     whether it is a new draft or replaces a named one, and nothing of that
     changed since. Otherwise (anything not agreed, changed or ambiguous),
     confirm with `clarify`. This spares a repeated question only, never
     the risk decision the X skills ask for.
5. **Save** through the destination's route and the rules in
   [service drafts](references/publish-ops.md):
   - X post or thread: `skill_view(name="x-draft-post")`;
   - X Article: `skill_view(name="x-draft-article")`, into a draft the user
     created, named as that skill says;
   - Substack: the `substack` tool's `create_draft` / `update_draft`, per
     `skill_view(name="substack-access:manage")` (Write);
   - note: the `note` tool, per `skill_view(name="note-access:draft")` (Save);
   - Zenn: `skill_view(name="zenn-dev")`.
   Then prove the save as the route's skill and "Verification" in service
   drafts say. Use your own authenticated profile. Never use Marketer's
   browser or another login profile.
6. **Deliver.** Check [marketing QA](../qa/SKILL.md) and
   report the actual private draft identity, evidence and remaining
   limitations. A local file alone does not fulfill a service-draft request.
   When the job follows a Marketer plan, pass the saved identity back to the
   same Marketer conversation for its record.

No Publish/P1 grant, publishing, scheduling, sending/test-send or sharing-link
generation belongs to a marketing job, even where a tool could do it;
"Boundaries" in service drafts has the whole list. The user publishes; what
Chat's "A Substack release" does on a separate request is never a step
here. An outcome you do not know is handled as "Uncertainty and incidents"
there says. Results questions go to Marketer's
Analyze ([analysis handoff](references/improvement.md)).
