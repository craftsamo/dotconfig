---
name: verify-claim-check
description: >-
  Verify: a pre-publication fact-check of the factual claims of a script,
  article or post: a verdict per claim mapped to the requester's scale, the
  strongest safe wording within a length bound, what not to say, number
  cautions and the sources actually opened, in a claim ledger in the job's
  folder; fact errors and era or context errors are told apart. Plan fixes the
  claims, scale, source ladder and wording bound for agreement; Build runs on
  that agreement or a request the entry rules send straight to Build. Not
  rewriting beyond the bounded wording, an open investigation, option comparison
  or consumer directives.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, verify, fact-check, script, claims, wording]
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

# Verify: claim check

Researcher's workflow for one deliverable: a fact-check of the claims of a script,
article or post before it ships, with the safe wording for each. It holds the
fact-check rules for every stage, then the claim check's own. The kernel's Plan and
Build procedures apply; this workflow holds the claim check's inputs and rules for
each stage. Apply the section for the current stage only. The `<ReadBeforeWork>`
block above holds loading and recovery rules, not research craft.

Use for specific external claims, cited sources or current specifications. The output
is claim-level verdicts, never a survey or an artifact-quality gate. Corroboration
and counterevidence matter more than breadth.

A narration script, an article or a post is about to ship, and its factual lines must
hold up. The fact-check steps own the method (exact originals, origins,
corroboration, counterevidence, the four verdicts); this workflow adds what the writer
and the reviewer need to act on each claim.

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
- `purpose / consumer`: what the verdicts are for and who reads them: the person, or
  the asking agent.
- `source requirements`: the sources the claims are checked against, and the
  reliability floor for a `supported` verdict.
- `recency/context`, `source coverage`, `exclusions`.
- `supplied material and retrieval`: the supplied sources, and any breadth retrieval
  to ask of Searcher (the workflow, fields, floor and cap, per the kernel's route).
- `budget` (required): the finite budget (time, calls or the agreed cap).
- `output`: the filename (default `claim-ledger.md`) of the complete verdict ledger in
  the job's folder (or the folder the request names if it qualifies). The job's folder
  is always a destination: a missing destination is not a blocker.

The claim check adds these inputs; Plan settles them, or a settled request carries
them:

- **Claims** — the lines to check, verbatim, numbered, with the surrounding sentence
  when the claim leans on it. A full text with "check the facts" is turned into this
  list in Plan and agreed.
- **Use** — script, article or post; the audience; and how strongly the text may
  assert (a children's narration and an analyst note differ).
- **Scale** — the requester's verdict labels, if any (for example established /
  mainstream with dissent / disputed / wrong). Each is mapped to the verify verdicts in
  Plan; with no scale, the verify verdicts are used as they are.
- **Source ladder** — the source classes that count first (government and agency
  pages, national institutes and museums, signed reference works, primary papers), and
  those that never stand alone.
- **Wording bound** — the length limit for a safe rewording (characters or words), and
  whether a claim may be swapped for a supplied backup.
- **Ledger** — the filename, default `claim-ledger.md`, and a time cap; partial
  results with their status beat a timed-out reply.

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

### Claim check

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
5. The completion condition is a stable verdict on every claim, within the agreed
   budget; an early checkpoint is only for a real runtime limit (kernel, Build).

### Artifact-supplied claims

Inspect final text, image, video or audio only to transcribe exact factual claims and
their context, then verify against external sources. Do not paraphrase so loosely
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
check in the file. A request that named a folder that qualifies gets the verdicts, the
ledger and the check saved there too. Keep this workflow for the unit; another kind of
question is another agreed unit with its own workflow, never a silent switch.

### Claim check route

The route, floors, output and verification below apply with the fact-check steps
above; deliver only after both verifications have run, with every unmet item in the
reply's gaps.

Per claim, as the fact-check steps order it: origin first, then the ladder's sources,
then counterevidence. Read the source itself; a source recalled rather than opened
this run is labelled `recalled` and never carries a verdict alone. Check the claim's
own words and what the sentence around it implies (order, "first", "only", "never",
an era label, a superlative): a claim can be true while its framing is wrong.

### Claim check per-claim record

- The original, verbatim; the verify verdict and confidence; the requester's label it
  maps to.
- The kind of problem, if any: a **fact error** (the claim is wrong), a **framing
  error** (true fact, wrong era, order, scope or emphasis), an **overclaim** (true in
  part, stated too strongly) or a **number caution** (a figure that varies by source,
  date or definition).
- The strongest safe wording that the sources support, within the bound, and the
  phrasing not to use.
- Keep, reword or swap, as a suggestion tied to the verdict; choosing and rewriting
  the line stays with the writer and the requester.
- Sources opened, with reliability and credibility; counterevidence or "none found"
  with where it was sought.

### Claim check floors

- A safe wording never asserts more than the cited sources do, and never adds a new
  claim. It is a statement of what the evidence supports, not production prose: it
  stays inside the bound and leaves voice and rhythm to the writer.
- A popular etymology, anecdote or "fun fact" is checked against its origin, not its
  repetitions.
- Numbers keep their unit, date and definition; a rounded figure says so.
- Nothing outside the claims list is judged: tone, pacing, length and fit to the brief
  are the requester's.

### Claim check output

The full ledger in the job's folder, each claim extended with the per-claim record
above; the reply lists the claims marked reword or swap first, then the rest, and
names the ledger file.

### Claim check verification

Added to the Verification above:

- Every listed claim has a verdict, its mapped label, the problem kind (or none), a
  safe wording within the bound and sources opened this run.
- No safe wording asserts beyond its sources; no verdict rests on a `recalled` source
  alone.
- Framing errors are kept apart from fact errors.
- The ledger file exists in the job's folder and holds every claim.
