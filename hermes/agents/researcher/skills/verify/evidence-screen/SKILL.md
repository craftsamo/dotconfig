---
name: verify-evidence-screen
description: >-
  Verify: screening a list of items (businesses, listings, candidates) against
  the requester's rubric from evidence already saved: one status per item from
  the requester's closed list, backed by attributed observations and
  per-criterion evidence in an item-results file, plus a claim ledger in the
  job's folder that holds the same criterion verdicts. Plan fixes the item list,
  rubric, statuses and outputs for agreement; Build runs on that agreement or a
  request the entry rules send straight to Build. The requester keeps the
  go/no-go. Not an open investigation, option comparison or consumer directives.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, verify, screening, rubric, evidence, classification]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on each turn and before a workflow,
stage or scope-changing action, require the full `researcher-pipeline` kernel and
this workflow in the current context, and in Build the technic of each chain or
venue whose evidence the work relies on; reuse full-body instructions only while
present in the current context, never a past load, preload or summary. Before work,
including direct entry, load the kernel if its full body is missing:

```text
skill_view(name="researcher-pipeline")
```

The kernel's `<Plan>` or `<Build>` section is the stage this workflow specializes.
Loading instructions does not restart the job, reset budget, or widen the scope.

Plan uses supplied material only, so no gathering reference is needed there.
Gathering in Build beyond a few direct lookups requires
`skill_view(name="researcher-pipeline", file_path="references/gather.md")`:
[Gather](../../pipeline/references/gather.md). Reading strategy does not authorize
searches.

If `skill_view` returns unchanged without the earlier body, or a body is missing or
cannot be supplied, use `read_file` on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`
for the kernel, `${HERMES_SKILL_DIR}/SKILL.md` for this workflow's own instructions,
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic and, in Build,
`${HERMES_SKILL_DIR}/../../pipeline/references/gather.md` for Gather. Follow
`next_offset` through actual truncation; if recovery fails, stop the affected
action. Never evade dedup with alternate paths or artificial ranges.

</ReadBeforeWork>

# Verify: evidence screen

Researcher's workflow for one deliverable: a screen of a list of items against the
requester's rubric from saved evidence. It holds the fact-check rules for every
stage, then the evidence screen's own. The kernel's Plan and Build procedures apply;
this workflow holds the screen's inputs and rules for each stage. Apply the section
for the current stage only. The `<ReadBeforeWork>` block above holds loading and
recovery rules, not research craft.

Use for specific external claims, cited sources or current specifications. The output
is claim-level verdicts, never a survey or an artifact-quality gate. Corroboration
and counterevidence matter more than breadth.

The requester has already captured the evidence (page text, saved JSON, screenshots
of listings, photos, sites) and needs each item placed in one of its own statuses with
the evidence that puts it there.

The fact-check blocks below apply to a screen as "How the fact check applies to a
screen" sets out: the claims are the items × the rubric's criteria, and the sources
are the supplied files. Allowed actions bound every gathering step, the kernel's
Gather included; the screen scores supplied evidence only.

In Build, before relying on evidence from one of these chains or venues (where the
chain reads are enabled for you), also require its technic: EVM `evm-evidence`,
Solana `solana-evidence`, and for Hyperliquid's venue `hyperliquid-evidence`. Load
each with `skill_view(name="<name>")` unless its full body is in the current context.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following
`next_offset`. It holds how to read that chain's or venue's evidence; this workflow
holds what its deliverable adds. Plan uses supplied material only and reads no
technic.

## Inputs

What a fact check adds to the kernel's common inputs. Required inputs are marked.

- `claims` (required): the exact claims, from supplied text or an artifact inspected
  only for its factual claims and context, each preserved byte-for-byte; compound
  sentences get individually checkable subclaims with a mapping. An unavailable or
  moving list is a spec gap.
- `purpose / consumer`: what the screen is for and who reads the statuses: the person,
  or the asking agent.
- `source requirements`: the sources the claims are checked against.
- `recency/context`, `source coverage`, `exclusions`.
- `budget` (required): the finite budget (time, calls or the agreed cap).
- `output`: the filename (default `claim-ledger.md`) of the complete verdict ledger in
  the job's folder (or the folder the request names if it qualifies). The job's folder
  is always a destination: a missing destination is not a blocker.

The evidence screen adds these inputs; Plan settles them, or a settled request
carries them:

- **Items** — the ordered list of item ids (and names) to screen, and the count; the
  whole list is one job in your chat that may span turns, its ledger in the job's
  folder, not one call per few items.
- **Evidence** — the directory of saved evidence, read only, and how files map to
  items (one folder per id, a file per capture kind).
- **Rubric** — the document that defines the criteria, and how the criteria decide a
  status.
- **Statuses** — the requester's closed list of statuses, each with its meaning.
  Every item gets exactly one of them.
- **Output** — the file path and its schema (or the previous delivery to match), and
  the ledger path (default `claim-ledger.md` beside it), both in the job's folder.
- **Allowed actions** — none beyond reading the supplied files: no web, no database or
  sheet, no sends. A web read the person expressly asks for is a separate unit: agreed
  on its own, with its findings recorded apart from the screen, which itself scores
  supplied evidence only.

A status that does not fit any item is not invented: an item that the evidence cannot
place takes the requester's "not completed" (or nearest named) status with the
reason, and a missing status the list needs is a spec gap returned in Plan or the
report.

## Plan

1. Identify the claims from supplied text or an artifact inspected only for its
   factual claims and context. Preserve each source claim byte-for-byte in a
   verbatim code span/block, including punctuation and Unicode. Do not normalize
   apostrophes, quotes, dashes, spacing, numbers or capitalization.
2. Propose individually checkable subclaims for compound sentences, retaining the
   exact original plus a separate neutral investigation restatement and mapping.
   Agree the fixed claims list and source requirements before Build; an unavailable
   or moving list is a spec gap, not license to check a vibe.
3. Define recency/context, source coverage, exclusions, budget and closure: every
   input claim receives a confidence-rated `supported`, `refuted`, `partly true` or
   `unverifiable` verdict, evidence, counterevidence and gaps. Research stops at a
   stable verdict, not an exhaustive topic survey.
4. Name the consumer and output, and settle the filename (default `claim-ledger.md`)
   of the complete verdict ledger in the job's folder, not just a one-line
   conclusion.

Bring the proposal into the kernel's Plan template and agreement reply. State
explicitly that extracting claims from text/image/video/audio does not authorize
judging craft, rendering, mechanical specifications, completeness or fit to the
brief. If the claims list sprouts a topic survey, report the granularity issue and
propose a separate investigate unit for agreement. No external verification occurs in
Plan without an agreed preliminary Build.

Keep this workflow for the unit; another kind of question is another agreed unit
with its own workflow, never a silent switch.

### Evidence screen

Plan settles the added inputs above, or a settled request carries them. Its fields
are proposed in Plan like any other, and a settled request that names this workflow
still needs the agreement the entry rules require.

## Build

Apply the kernel's Build Method to the agreed fixed claims and source requirements. A
moving list or topic-survey expansion returns to Plan; it never silently changes the
agreed scope.

1. Decompose compound sentences into individually checkable claims using the agreed
   mapping. Preserve each source claim byte-for-byte as a verbatim code span/block,
   including punctuation and Unicode; add a separate neutral investigation
   restatement. Never normalize apostrophes, quotes, dashes, spacing, numbers or
   capitalization. Preserve the original even when split.
2. Per claim, hunt the origin (who first said it and in what context), then
   independent corroboration, then counterevidence. Prefer primary sources over
   coverage. Repetition across outlets sharing one origin counts once.
3. Assign `supported` / `refuted` / `partly true` / `unverifiable` with confidence and
   both trust axes. Let credibility do the work: a single B-source yes is "probably
   true", not "supported". Check literal content and intended reading when the
   literal reading would be a strawman; say which was evaluated.
4. Stop when stable: two independent A/B sources agreeing, or a primary source
   directly settling it, ends the hunt. Do not imply two-source credibility 1 when
   only one primary source directly settles the matter. Within the budget, seek
   counterevidence per claim, not only once for the whole topic.
5. The completion condition is every item placed in exactly one status, within the
   agreed budget; an early checkpoint is only for a real runtime limit (kernel,
   Build), with every finished item already on disk.

### Artifact-supplied claims

Inspect final text, image, video or audio only to transcribe exact factual claims and
their context, then verify against the supplied evidence. Do not paraphrase so loosely
that the checked proposition differs from the artifact. If exact extraction cannot be
established, report the transcription uncertainty; never pretend an inferred
transcript is byte-for-byte evidence. Return claim-level verdicts for the requester,
not judgments of craft, rendering, mechanical specification, completeness or fit to
the brief.

### Claim ledger

Write the complete Output template to the requested file (default `claim-ledger.md`)
in the job's folder before finishing. Include every original claim, verdict,
confidence, URL/id, reliability/credibility score, counterevidence and open gap. Name
the file in the reply; a one-line summary never replaces this full record.

### Output template

```markdown
## Verdicts
1. Original (verbatim): `<exact source claim>`
   - Restatement: <neutral investigation restatement; subclaim mapping if compound>
   - Verdict: **<verdict>** (confidence high/med/low)
   - Evidence: <key sources, what each shows> [Reliability; Credibility]
   - Counterevidence: <what contradicts, or "none found" and search scope>
   - Context: <origin, caveats, omissions that change the reading>
## Sources
- <URL/id> - <author/publisher>, <date>; Reliability <A-F>; Credibility <1-6>
## Notes
- <compound claims and how split; unverifiable claims, why, what was searched and where evidence might live>
```

"Unverifiable" must state what was searched and where evidence might live. Propose a
follow-up investigate unit to the person (or name it for the asking agent) instead of
expanding into a survey. Check the ledger and report against Verification below.

### Verification

Your own check of the fixed input claims, their exact source text and the actual
report and ledger. This is a claim-evidence self-check, not artifact-quality
acceptance, and there is no second acceptance.

- Count the claims. Every claim in the agreed list has an original, neutral
  restatement, verdict, confidence, cited evidence, counterevidence and relevant
  context; none was silently dropped, merged or added, and no inconvenient or
  unverifiable claim was dropped. Compound splits are noted and cover the original in
  full.
- Verbatim integrity: originals match source claims byte-for-byte, including
  punctuation, Unicode, apostrophes, quotes, dashes, spacing, numbers and
  capitalization (spot-check against the source text or artifact when supplied); the
  neutral restatement did not shift what was checked. Compound claims retain their
  whole original and an explicit subclaim mapping. A paraphrase or uncertain artifact
  transcription is not claimed as an exact copy.
- Verdict grounding: each verdict's strength matches its corroboration per the source
  requirements. `supported` carries the required primary or at least two independent
  A/B sources; spot-check that the cited sources say what the verdict claims. A single
  B-source affirmation is not promoted to supported, and one primary does not
  masquerade as two independent confirmations.
- Load-bearing origins are traced; shared-origin echoes are not counted twice. Literal
  and contextual readings are distinguished when a literal reading is a strawman.
- Counterevidence was searched per claim, not merely per topic. "None found" is
  bounded by the search performed; every `unverifiable` states what was searched, why
  evidence is missing and where it might live. All sources carry URL/id,
  publisher/date and reliability/credibility scores.
- Ledger: the complete Output ledger exists in the job's folder under the requested
  filename (default `claim-ledger.md`), is named in the report and matches the
  reply's verdicts. Inspect that file, not a one-line summary: all claims, verdicts,
  confidence, sources, scores, counterevidence and open gaps must be there. A
  summary-only delivery is Unmet.
- Artifact inspection stayed limited to exact claims and context; no craft,
  rendering, mechanical, completeness or artifact-vs-brief verdict was produced.

A claim without a verdict, a verdict without its evidence, or a missing ledger is
Unmet in your check: obtain the missing piece within the agreed budget or report it
plainly. Do not re-grade an artifact, soften a verdict or upgrade one without
evidence. Report missing ledger or evidence as unmet or unknown, not as a self-score.
An exact-copy repair or in-scope evidence correction stays in Build within remaining
budget. Changed claims, a topic survey or an expanded source hunt needs this
workflow's Plan and agreement; preserve originals and prior budget.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. A request that named a folder that qualifies gets the item results,
the ledger and the check saved there too. Keep this workflow for the unit; another
kind of question is another agreed unit with its own workflow, never a silent switch.

### How the fact check applies to a screen

Every fact-check obligation holds; this is what each one means for a screen:

- **Fixed claim list** — items × rubric criteria, agreed in Plan by agreeing the item
  list and the rubric. A claim reads "`<item id>` meets `<criterion>`".
- **Original** — the criterion's text verbatim from the rubric, with the item id; the
  restatement says what evidence would show it.
- **Source requirement** — the supplied evidence only, agreed in Plan; each file is a
  source, cited by its path, with reliability and credibility. The screen scores
  supplied evidence only: a web read the person expressly asks for is a separate unit
  (agreed on its own, its findings recorded apart from the screen), never part of a
  criterion's verdict.
- **Strength** — the item's own statement, or a single capture, makes a criterion
  `partly true` or low confidence at most, never `supported` alone; `supported` needs
  two independent captures that agree (the item's own site and an independent
  listing, say) or a record that settles it directly.
- **Counterevidence** — sought in all of the item's files; "none found in the supplied
  files" when there is none.
- **Status** — derived from the criterion verdicts by the rubric's own rule,
  mechanically. It is not a verdict on fit, quality or what the requester should do
  next.

### Evidence screen route

The route, floors, output and verification below apply with the fact-check steps
above; deliver only after both verifications have run, with every unmet item in the
reply's gaps.

Per item, in order:

1. Read the text captures first (page text, saved JSON, notes), then only the images
   the text cannot settle. One image at a time; write what it shows to the output
   before the next.
2. For each criterion, quote the evidence that bears on it, with the file and who
   says it: the business itself, its own site, a sign, an ad, a third-party listing, a
   review.
3. Record identity conflicts (a similar name, another address, a second listing) side
   by side; never merge or drop one.
4. Take the status the rubric gives; write the item to the output file before moving
   on, so a turn that ends early leaves every finished item on disk.

### Evidence screen floors

- A review, photo, sign or ad is evidence of what it shows, not of current capability,
  material, installer, stock, hours or quality.
- A date on a page is not proof of an update or of current operation.
- A login wall or blocked page is "viewing blocked" (or the requester's equivalent),
  recorded once; "no link listed" is not "no site", and "no photo shown" is not "no
  photos exist".
- An image you did not see yourself is the capturing agent's observation and labelled
  so.
- Owner intent, authority and permission to contact stay unconfirmed unless the
  evidence states them.
- Contact values (phone, email, personal names) never enter the output unless the
  request asks for them.
- Whether an item should go to a writer, a campaign or a call is the requester's
  decision. Report the rubric evidence only; no field recommends a next step, even
  when the request's schema has one (leave it to the requester and say so).

### Evidence screen output

Per item, in the request's schema or else:

```json
{"id": "...", "status": "<one of the requester's list>", "reason": "...",
 "observed": [{"file": "...", "quote": "...", "by": "self|site|sign|ad|listing|review|capturer"}],
 "criteria": {"<criterion>": {"verdict": "supported|refuted|partly true|unverifiable",
   "confidence": "high|med|low", "evidence": [{"file": "...", "reliability": "A-F", "credibility": "1-6"}],
   "counterevidence": "... | none found in the supplied files"}},
 "identity_conflicts": ["..."], "unverified": ["..."]}
```

Beside it, the ledger in the job's folder holds the same criterion verdicts in the
Output template above, so the requester reads them as the ledger, as it reads any
ledger. The reply names both files, the count per status, and the items left not
completed with why.

### Evidence screen verification

Added to the Verification above:

- The output holds exactly the listed items, in the listed order. That it parses is a
  check reported as manual, or `Unknown` when no parser is available to you (you have
  no terminal).
- Every status is one of the requester's list; no new status appeared.
- Every quote is found in the file it names, and every named file exists.
- Every criterion verdict rests on quoted evidence or is `unverifiable` with what was
  missing; none is `supported` on the item's own word or one capture, except that a
  single record that settles the criterion directly is a decisive record and is not
  rejected.
- The screen scored supplied evidence only: a web read the person expressly asked for
  was a separate unit, and its findings are recorded apart from the screen.
- The ledger exists in the job's folder and matches the item file.
- No contact value or merged identity is in the output; the floors above hold for
  every item.
