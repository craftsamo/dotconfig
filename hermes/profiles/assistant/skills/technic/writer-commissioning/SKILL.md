---
name: writer-commissioning
description: "Article, copy, document, message, post, script/storyboard. Use when commissioning Writer: brief, units, resident session, acceptance against Writer's contract and revision budget; holds the procedure for writing no workflow covers. The type's own decisions and handoff stay with the workflow that loads it."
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
that loaded this technic is the type leaf, which adds the type's decisions,
receipt and handoff; for writing no workflow covers, the type leaf is the
section "When no workflow covers the deliverable" below.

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
| **Piece unit** | the approved outline (or set decomposition) | one chapter/section of a long text, or one file of a set (doc set, site copy, mail sequence) |
| **Whole small job** | the decided brief | a short piece with no ceremony — copy, a release note, a single README |

Long-form and sets get the outline unit first; a "one article" that
is really a series or a book is a **granularity finding**, not a
bigger draft. The writer holds the document — contiguous text needs
no assembly unit.

## The decision core (every brief)

- **Type** — routes the type leaf (the workflow, or Writer's leaf form);
  mixed types are separate units.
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
  (`../../research/plan/SKILL.md`); the writer never invents facts, so a
  brief expecting claims must carry their sources.
- **Done criteria** — what acceptance looks like, observable.

Family-specific decisions live in the workflow, or in Writer's own leaf form
for writing no workflow covers; fill objective
defaults yourself and say so, one `clarify` round at most.

A bounded edit or analysis of existing text does not require every new-writing
decision, a new outline or new research. Preserve the original's settled choices;
ask only what affects the authorized change or requested finding. Writer still
owns form interpretation and craft; editorial scope and acceptance stay with you.

## Grounding — the writer informs, you decide

Structure, tone, and effort judgment comes from a writer
consultation turn (Writer's own pre-draft advisory skill, `consult-writer` — still delegated to Writer, not executed by Assistant): a
recommended shape, requested sizing, relevant constraints, inputs and risks.
Read the full reply as planning input, not an approved draft or a writing-QA
pass. The decisions stay with you. Reference text can inform advice without becoming
an edit target.
An explicit outline unit still uses the write leaf and its artifact gate;
requests to evaluate or edit an actual target use the analyze/edit leaf.
No installed leaf for the requested work means clarify the scope, not a
generic fallback or permission to create another skill.

## When no workflow covers the deliverable

A writing deliverable whose destination and format no workflow in the skill
index covers follows this procedure.

- **Settle** with the user the Writer type (article, copy, document, message,
  post or script), the destination and the format. When the type or the
  approach is unclear, consult Writer before deciding ("Grounding" above). A
  text class Writer has no leaf for is clarified with the user, never a
  generic brief or route.
- **Commission against Writer's own leaf**: select `write-`, `edit-` or
  `analyze-<type>`, read that leaf's form as the input contract, and accept
  against Writer's public contract through "Acceptance" below: QA `prose` for
  article, copy, document, message and post, QA `script` for script.
- **Reference examples** — compare style or structure examples only when asked
  or to settle an open direction; skip the search for a settled revision or a
  simple proofread. A substantial collection goes through the research route
  (`../../research/plan/SKILL.md`). Inspect the example's actual text, not a
  snippet, and carry where it is, what was observed, what to borrow or avoid
  and what could not be read: an unread example is marked uninspected. An
  example lends style or structure, never its wording or claims, and one
  accepted style choice does not become a standing template.
- **Replies and messages** — the `message-reply` technic
  (`skill_view(name="message-reply")`) may supply scoped context from its
  Prepare section, under its own People/Project permission rules, which
  commissioning Writer does not replace; it is not loaded merely because the
  output is a message. Writer receives only the sanitized context it needs,
  never raw registry records. The accepted text goes to the requester or the
  separately authorized sender or implementation owner, never treated as sent
  to the presumed recipient.
- **Marketing work** — the claims, evidence, voice and a sequence's boundaries
  and cadence come from Marketing's own records (the project's fact ledger,
  positioning record and campaign plan), and the accepted text goes back to
  Marketing's Execute unchanged; Marketing's entries own those steps.
- **Handoff** — after independent acceptance, carry the accepted part
  unchanged to the named consumer, with its companion files and open items:
  production notes, open asset or editor dependencies, source gaps and
  unperformed checks. The consumer never retrieves anything from Writer's
  session. A missing fact or a missing required asset goes back to the owner
  of that evidence or asset, named.
- **Recurrence** — when the same destination and format keeps coming back,
  propose a workflow for it.

## Boundaries

- Writing is **resident-only for now** — tone and
  structure feedback arrives mid-flight by nature. Revisit only if
  a truly templated text class (fixed format, fixed tone anchor,
  zero taste iteration) proves itself in resident use first.
- The writer drafts; it never publishes. Service-side drafts are marketing
  Execute's gated work; the user publishes. Committing docs into a repo is an
  engineering unit consuming the QA-passed text as a part.

## Resident session

The specialist is the **writer** resident session — it drafts; it
never publishes. Writing is **resident-only** (Boundaries above says
why and when that is revisited). You release the plan's units one at a
time and gate between them.

Start the session with the brief fixed by the type leaf (the workflow, or
Writer's leaf form): the decision core, the leaf's decisions, pasted sources,
and the unit being released.
One session per document or set — the draft, settled tone, and source
trail live in the session's context, so revisions are cheap. **One owner
per document**: give feedback, never patch the file yourself.

## The unit loop

Planning-only consultation uses Writer's own pre-draft advisory skill, `consult-writer` (still delegated to Writer, not executed by Assistant)
and returns advice, not an artifact or acceptance evidence. A released outline
still uses a write leaf; editing/evaluating an existing target selects its leaf.
No additional common review workflow is run after a leaf's own checks.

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
   units (structure against the leaf's standard — the cheap moment to
   restructure), full gate for drafts. Feedback turns are itemized and
   quote-anchored ("the lead reads stiff, e.g. …", "chapter 2: conclusion first");
   everything unnamed is preserved.
4. **Accept → hand off or release the next piece.** The approved
   outline governs the piece units that follow; tone settled at the
   outline is never re-litigated per piece.

## Acceptance

The acceptance contract is Writer's own public one, the same any caller of
`specialist_call` reads, so the rubric has one definition. Load it before
you release a unit, since its criteria and correction budget go into the
release, and have it in context again when you gate, unless its full body is
already in the current context:

```text
skill_view(name="writer-pipeline", file_path="references/acceptance/index.md")
```

and, through the same skill, the file for the released request's family:

```text
skill_view(name="writer-pipeline", file_path="references/acceptance/prose.md")
skill_view(name="writer-pipeline", file_path="references/acceptance/script.md")
```

`prose.md` gates reader-facing prose (post, article, document, message,
copy), `script.md` producer-facing scripts. In that file, read only the
family and operation section the released request selects. Do not copy any
of the contract's text into this repo. The procedure and floor in the
kernel's `<QualityAssurance>` apply around the contract.

If the skill is missing or unreadable, or a named file does not resolve, this
acceptance is BLOCKED. Do not fall back to a generic review, invent criteria
or accept on Writer's self-report alone: the kernel's "cannot verify is not a
pass" extends to the contract itself. Record the exact skill and file name
and the failure in the job's QA record, and return the unit unresolved rather
than deliver a guessed pass.

## Bounded QA revisions

For units enrolled in Writing QA scoring ("Evidence-anchored scoring" in the
Writer acceptance contract that "Acceptance" above loads),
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

- Publishing writer output anywhere: the user publishes; marketing Execute
  saves approved service-side drafts only. Repo commits go through an OpenCode build.
- Releasing a long draft with no outline unit, then paying for the
  restructure in a full rewrite.
- Briefing style mechanics already owned by the writing leaf and language core.
- Judging a draft by its reply summary, or forwarding unread text.
- Splitting one document between writer turns and your own inline
  edits.
- Re-opening outline-settled structure/tone in piece feedback —
  that is a plan change, not a revision.
