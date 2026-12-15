---
name: writer-commissioning
description: "Article, document, message, post, script. Use when commissioning a Writer workflow for an operation (write, edit, analyze): brief, units, resident session, acceptance against the contract this technic holds and revision budget; also the procedure for a deliverable no Writer workflow serves, which you write yourself. The type's own decisions and handoff stay with the workflow that loads it."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [writing, writer, commissioning, acceptance]
    category: technic
---

# Commissioning Writer

What every writing job shares, whatever its type: how you brief Writer,
release units, supervise its session and accept what it returns. The workflow
that loaded this technic is the type's workflow, which adds the type's
decisions, receipt and handoff; for a deliverable no Writer workflow serves,
the procedure is the section "When no Writer workflow serves the deliverable"
below.

One mental model governs writing: **you are the editor-in-chief and
the writer is your hands on the text.** What a text must achieve —
its type, reader, claim, medium, length, and sources — is fixed
HERE, with the user, before anything is released; the writer turns a
decided brief into structure and prose under its own craft (skeleta,
Japanese expression/notation knowledge, tone mechanics are its business — brief the
WHAT, never the style rules). A brief whose deliverable-defining
decisions are still open is not releasable — the writer returns it
as a **spec-gap finding**.

## Units — the three kinds

| Unit | Releases with | What it is |
| --- | --- | --- |
| **Outline unit** | the decided brief | structure + 2-3 tone samples for a long deliverable — gated BEFORE drafting, because restructuring a full draft costs a rewrite |
| **Piece unit** | the approved outline (or set decomposition) | one chapter/section of a long text, or one file of a set |
| **Whole small job** | the decided brief | a short piece with no ceremony — a post, a mail or chat message, an issue |

Long-form and sets get the outline unit first; a "one article" that
is really a series or a book is a **granularity finding**, not a
bigger draft. The writer holds the document — contiguous text needs
no assembly unit.

## The decision core (every brief)

The brief names the Writer workflow and the operation (write, edit or
analyze) and carries the decisions you settled; Writer asks for anything
missing.

- **Type** — routes the workflow and its operation; mixed types are
  separate units. For a script, name the workflow of the kind the
  deliverable decides (`script-narration` for words read aloud,
  `script-screenplay`, `script-storyboard`, `script-comic`,
  `script-slides`); when it does not decide the kind, settle the kind
  with the user before release.
- **Audience & purpose** — who reads it, what they should
  understand or do; for scripts, also the downstream producer.
- **Medium & destination** — where it appears, and the constraints
  that destination imposes.
- **Tone** — register (in Japanese, polite or plain style), voice
  anchors, pasteable samples when they exist; unsettled long-form tone
  is settled by the outline unit's samples, not mid-draft. For text in
  a person's or character's own name (including text in the user's own
  name), name the `characters` slug as the voice source in any medium;
  Writer reads the guide itself, so do not paste or restate its rules.
- **Length / language.**
- **Sources** — pasted research conclusions, product facts, links
  (`../../technic/research-commissioning/SKILL.md`); the writer never invents facts, so a
  brief expecting claims must carry their sources.
- **Done criteria** — what acceptance looks like, observable.

Workflow-specific decisions live in the workflow; fill objective
defaults yourself and say so, one `clarify` round at most.

A bounded edit or analysis of existing text does not require every new-writing
decision, a new outline or new research. Preserve the original's settled choices;
ask only what affects the authorized change or requested finding. Writer still
owns form interpretation and craft; editorial scope and acceptance stay with you.

## Grounding — the writer informs, you decide

Writer informs only through a released unit: an outline unit (a write) for a
recommended structure, sizing, constraints and risks, or an analysis of an
existing text for findings. There is no advice-only turn. Read the full
output as planning input, not an approved draft or a writing-QA pass. The
decisions stay with you. Reference text can inform an analysis without
becoming an edit target. Requests to evaluate or edit an actual target use
the analyze or edit operation. Work no Writer workflow serves is not
commissioned: it follows the section below, never a generic brief and never
permission to create another skill.

## When no Writer workflow serves the deliverable

A deliverable whose destination and format no Writer workflow serves (for
example copy, an Instagram caption, a blog article, a notification, interface
or error text, or a document other than a GitHub issue or pull request) is
written by you, in your own turn, as copy-ready text or as the file the flow
asks for. No Writer commission and no Writer acceptance apply, and this
technic's acceptance contract does not gate it. A Japanese text follows
`writing-tools:japanese-writing`.

- **Settle** with the user the destination, the format and the decision
  core above, one `clarify` round at most.
- **Named voice** — for text in a person's or character's own name, the
  `characters` guide is Writer's, not yours: use the voice samples the user
  supplies, and report the voice as unverified against its guide rather than
  recalling a guide from memory.
- **Reference examples** — compare style or structure examples only when asked
  or to settle an open direction; skip the search for a settled revision or a
  simple proofread. A substantial collection goes through the research route
  (`../../technic/research-commissioning/SKILL.md`). Inspect the example's actual text, not a
  snippet, and carry where it is, what was observed, what to borrow or avoid
  and what could not be read: an unread example is marked uninspected. An
  example lends style or structure, never its wording or claims, and one
  accepted style choice does not become a standing template.
- **Replies and messages** — the `message-reply` technic
  (`skill_view(name="message-reply")`) may supply scoped context from its
  Prepare section, under its own People/Project permission rules; it is not
  loaded merely because the output is a message. The text carries only the
  sanitized context it needs, never raw registry records. The finished text
  goes to the requester or the separately authorized sender or implementation
  owner, never treated as sent to the presumed recipient.
- **Marketing work** — the claims, evidence, voice and a sequence's boundaries
  and cadence come from Marketing's own records (the project's fact ledger,
  positioning record and campaign plan), and the finished text goes back to
  the marketing job's workflow (`plan-campaign`) unchanged; Marketing's
  workflows own those steps.
- **Handoff** — carry the finished text unchanged to the named consumer, with
  its companion files and open items: production notes, open asset or editor
  dependencies, source gaps and unperformed checks. A missing fact or a
  missing required asset goes back to the owner of that evidence or asset,
  named.
- **Recurrence** — when the same destination and format keeps coming back,
  propose a workflow for it.

## Boundaries

- A Writer commission is **resident-only for now** — tone and
  structure feedback arrives mid-flight by nature. Revisit only if
  a truly templated text class (fixed format, fixed tone anchor,
  zero taste iteration) proves itself in resident use first.
- The writer drafts; it never publishes. Service-side drafts are the
  `service-drafts` technic's gated work; the user publishes. Committing docs into a repo is an
  engineering unit consuming the QA-passed text as a part.

## Resident session

The specialist is the **writer** resident session — it drafts; it
never publishes. A Writer commission is **resident-only** (Boundaries
above says why and when that is revisited); writing no Writer workflow
serves is yours, in your own turn (the section above). You release the plan's units one at a
time and gate between them.

Start the session with the brief fixed by the type's workflow and the
operation: the decision core, the workflow's decisions, pasted sources, and
the unit being released.
One session per document or set — the draft, settled tone, and source
trail live in the session's context, so revisions are cheap. **One owner
per document**: give feedback, never patch the file yourself.

## The unit loop

A released outline is a write of the workflow; editing or evaluating an
existing target is its edit or analyze operation. No additional common review
workflow is run after a workflow's own checks.

1. **Release one unit** — the outline unit for long-form/sets
   ("outline + 2-3 opening samples first"), a piece unit against
   the approved outline, or the whole small job. Undecided
   deliverable-defining choices come back as **spec-gap findings**;
   work bigger than its unit (a series inside "one article") as
   **granularity findings** — both go back to Plan, not into a
   bigger draft.
2. **Receive the report** — the file at its durable path, structure
   summary, tone values, sources consulted, the selected contract's review
   evidence, assumptions labeled. Do not require a fixed pass count or score.
3. **Gate** — as "Acceptance" below says: outline gate for outline
   units (structure against the workflow's standard — the cheap moment to
   restructure), full gate for drafts. Feedback turns are itemized and
   quote-anchored ("the lead reads stiff, e.g. …", "chapter 2: conclusion first");
   everything unnamed is preserved.
4. **Accept → hand off or release the next piece.** The approved
   outline governs the piece units that follow; tone settled at the
   outline is never re-litigated per piece.

## Acceptance

The acceptance contract is this technic's own, in its `references/acceptance/`,
so the rubric has one definition. Load it before you release a unit, since its
criteria and correction budget go into the release, and have it in context
again when you gate, unless its full body is already in the current context:

```text
skill_view(name="writer-commissioning", file_path="references/acceptance/index.md")
```

and the file for the released request's family:

```text
skill_view(name="writer-commissioning", file_path="references/acceptance/prose.md")
skill_view(name="writer-commissioning", file_path="references/acceptance/script.md")
```

`prose.md` gates reader-facing prose (QA `prose`: post, article, document,
message), `script.md` producer-facing scripts (QA `script`: the script
workflows). In that file, read
only the family and operation section the released request selects. Do not
copy any of the contract's text elsewhere. The procedure and floor in the
kernel's `<QualityAssurance>` apply around the contract.

If the skill is missing or unreadable, or a named file does not resolve, this
acceptance is BLOCKED. Do not fall back to a generic review, invent criteria
or accept on Writer's self-report alone: the kernel's "cannot verify is not a
pass" extends to the contract itself. Record the exact skill and file name
and the failure in the job's QA record, and return the unit unresolved rather
than deliver a guessed pass.

## Bounded QA revisions

For units enrolled in Writing QA scoring ("Evidence-anchored scoring" in the
acceptance contract that "Acceptance" above loads),
Assistant owns the scorecard; Writer's self-review, including its full-depth
final review score, is evidence to read, never a substitute for it.
Attach each review to the released unit, candidate path or exact permitted
reply, and review round. Before releasing the unit, communicate the applicable
acceptance criteria, authorized scope and correction budget; do not introduce
new taste requirements after seeing the result.

Return only concrete defects: a stable finding label, quoted passage or missing
requirement, evidence, reader impact and required outcome. Preserve everything
unnamed. Writer returns the changed locations and unresolved points in the
existing report. Re-read the complete latest candidate and required exports,
compare the cited corrections and check surrounding continuity; a prior score
or unchanged pathname is not evidence that the new contents passed. Changed
approved text requires renewed acceptance and applicable downstream approval.

Enforce the QA correction ceiling ("Correction ceiling" in the same contract)
for this release, including early stops and post-acceptance consumer defects.
Carry the review-round count and unresolved findings across resumes, never
resetting them because the file or finding was renamed. Release a consumer's
new post-acceptance correction explicitly to the same Writer with its scope;
do not edit the part yourself or waive its renewed acceptance/approval.
Optional improvements on a passing score of 90-94 do not consume a correction
round or require another draft.

## Pitfalls

- Publishing writer output anywhere: the user publishes; the `service-drafts` technic
  saves approved service-side drafts only. Repo commits go through an OpenCode build.
- Releasing a long draft with no outline unit, then paying for the
  restructure in a full rewrite.
- Briefing style mechanics already owned by Writer's workflow and language core.
- Judging a draft by its reply summary, or forwarding unread text.
- Splitting one document between writer turns and your own inline
  edits.
- Re-opening outline-settled structure/tone in piece feedback —
  that is a plan change, not a revision.
