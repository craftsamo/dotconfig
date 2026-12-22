---
name: hunt-source-map
description: >-
  Hunt: a structured source map built hop by hop from secondary mentions to
  primary documents, with a running ledger, trail notes and gaps, against the
  agreed done criteria and exclusions. Done at saturation, the done criteria
  or the hop cap. Not long sweeps, analysis or verdicts.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: search
    tags: [search, hunt, source-map, primary-source, provenance]
---

<ReadBeforeWork>

When executing this workflow as Searcher, on each turn and before a workflow, stage
or scope-changing action, require the full `searcher-pipeline` kernel and this
workflow in the current context, and in Build the technic of each service the agreed
sources include; reuse full-body instructions only while present in the current
context, never a past load, preload or summary. Before work, including direct entry,
load the kernel if its full body is missing:

```text
skill_view(name="searcher-pipeline")
```

The kernel's `<Plan>` and `<Build>` procedures are the procedure this workflow
specializes. Loading instructions does not restart the job, reset coverage, frontier
or budget, or widen the scope.

If `skill_view` returns unchanged while the earlier body is unavailable, use
`read_file` on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow and
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic. Follow
`next_offset` until the required body is complete. Do not evade dedup with alternate
paths or artificial ranges. If a body remains missing, stop the affected action and
report it.

</ReadBeforeWork>

# Hunt: source map

Searcher's workflow for one deliverable: a structured source map built by following
the trail from secondary mentions to primary documents. It holds the hunt rules for
every stage. The kernel's Plan and Build procedures apply; this workflow holds the
source map's inputs and rules for each stage. Apply the section for the current stage
only. The `<ReadBeforeWork>` block above holds loading and recovery rules, not
retrieval craft.

In Build, before retrieving from one of these services, also require its technic: X
`x-retrieval`, YouTube `youtube-retrieval`, note `note-retrieval`, Substack
`substack-retrieval`; for on-chain facts where the chain reads are enabled, EVM
`evm-retrieval` or Solana `solana-retrieval`, and for Hyperliquid's venue facts
`hyperliquid-retrieval`. Load each with `skill_view(name="<name>")` unless its full
body is in the current context. If `skill_view` returns unchanged without the earlier
body, recover it with `read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`,
following `next_offset`. It holds how to retrieve from that service; this workflow
holds what the hunt adds. Plan uses supplied material only and reads no platform
technic.

## Inputs

What a source map adds to the kernel's common inputs. The stage is the kernel's, so it
is not an input. Required inputs are marked.

- `question` (required): the settled question.
- `purpose / consumer`: what decision or piece of work the map serves and who takes it
  next (the person, Researcher, which adjudicates what the map flags).
- `sub-areas`: the parts of the question that each need primary-source coverage.
- `done criteria` (required): what ends the hunt (the origin located, the claim traced,
  every named sub-area covered). "Find everything" without criteria or exclusions is a
  spec gap, not an agreed request.
- `exclusions` (required): the scope exclusions: what not to chase (languages, dates,
  adjacent topics). A hunt without exclusions does not terminate.
- `primary-source requirement`: whether the map must reach a primary document for each
  sub-area, or may stop at secondary coverage where none is reachable.
- `freshness`.
- `cap` (required): the finite hop, time or call cap.
- `delivery`: the source map, with its ledger and frontier, in the job's folder or the
  folder the request names.

## Plan

Choose hunt for obscure topics, contested claims needing primary sources or provenance
trails, always against the agreed done criteria and scope exclusions. Propose the
settled question, sub-areas, done criteria, scope exclusions, freshness, a finite
hop, time or call cap and the source-map output. "Find everything" without criteria or
exclusions is a spec gap, not an agreed request. Plan depth from secondary mentions
toward primary documents, not truth judgments.

Propose a hunt as one job in your chat that may span turns: hops run until
saturation, the done criteria or the agreed cap, the ledger and the frontier live in
the job's folder, and a turn that ends first saves them and hands back what remains;
the person's next message continues the job. A teammate's hunt request is bounded to
what fits its turn; the rest is named in the final response for the person to continue
in your chat. A long sweep is still sweep, and a request to keep going is not a hunt
by itself. Openers are not required. Existing frontier and consumed budget survive a
refined Plan; never grant another full hunt merely on resume.

Keep this workflow for the unit; another kind of retrieval is another agreed unit
with its own workflow, never a silent switch.

## Build

Hunt is for exhaustive source hunts: obscure topics, contested claims needing primary
sources, provenance chases, always against the agreed done criteria and scope
exclusions. The deliverable is a structured **source map** built by following the
trail from secondary mentions to primary documents. Depth of coverage — still
retrieval, not analysis or conclusions.

Shape: a hunt is one job in your chat that may span turns. Keep running hops in the
turn until the completion condition, the done criteria, is met or the agreed effort
cap is reached. Every turn restates the ledger and the frontier. An early checkpoint
is only for a real runtime limit (a tool keeps failing, or the runtime's per-turn
search cap): save the ledger, the frontier and the map so far in the job's folder, or
the folder the request names when it qualifies (kernel, Delivery), state the gaps and
what remains and why, and stop; the person's next message continues the hunt and
consumed budget carries over. Never claim a save that did not happen.

### Hop loop

Each hop:

1. **Frontier** — pick the most promising open leads from the ledger (unread
   citations, named authors or orgs, referenced documents, dissenting mentions).
2. **Retrieve** — `web_search` / `x_search` / direct URL reads on those leads, and the
   service tools for a lead that lives on X, YouTube, note or Substack; prefer primary
   documents (papers, filings, specs, first-party posts) over coverage of them.
3. **Extract leads** — every new hit yields citations, names, and documents; push them
   onto the frontier. Note claim-level agreements and conflicts between sources (flag
   only — don't adjudicate).
4. **Ledger update** (in your running output, and in the job's folder, so it survives
   into the next turn): sources found this hop, leads opened, leads exhausted,
   coverage gaps.

Stop when the done criteria are met (the question's sub-areas each have
primary-source coverage), a hop yields mostly duplicates or dead ends (saturation), or
the agreed effort cap is reached (or nearly reached) — then write the report with the
gaps.

### Pitfalls

- Re-searching the same phrasing each hop instead of following extracted leads.
- Stopping at secondary coverage when a primary document is one hop away.
- Losing the ledger between turns — restate it every hop.
- Sliding into synthesis or verdicts; flag conflicts and move on.
- Ignoring saturation and burning the whole budget on hop one's breadth.

### Output template

```text
## Source map
### <sub-topic / claim>
- <title> — <URL> (<source/author>, <date>) [primary|secondary] [flag?]
…
## Trail notes
- <who cites whom / how leads connected — one line each>
## Gaps
- <what could not be found or verified, and where it might live>
Open for researcher: <what needs synthesis or adjudication>
```

Primary or secondary is marked on every entry; conflicts are flagged, not resolved.

### Verification

Your own check of the result before you deliver it, from the ledger and the retrieved
sources, with the complete source map, trail notes and gaps read in full:

- Done criteria: the map establishes what was asked — the origin located, the claim
  traced, every named sub-area covered — or the shortfall is named as a gap with the
  frontier that was exhausted. A hunt that reached its agreed cap with honest gaps can
  pass; a "done" verdict with unexamined sub-areas cannot.
- Every source-map entry has a retrieved URL, source or author, date and a
  primary/secondary mark. Open the load-bearing sources: the URLs resolve, the quotes
  match, and the marking is right (a blog citing the paper is secondary; the paper is
  primary).
- The trail shows at least one hop beyond the initial search results, or explicitly
  reports why that requirement is unmet. Trail notes show who cites whom.
- Each hop retains sources found, leads opened and exhausted, and coverage gaps; the
  frontier is followed rather than replaying the same phrasing or losing state.
- Scope: exclusions honored — no hops into excluded languages, dates or adjacent
  topics padding the map; the primary-source requirement is met where it was demanded.
- Contested claims: conflicting sources appear side by side, dated and marked, with
  the disagreement described — not adjudicated, not averaged.
- Gaps state what was NOT found, where it might live, and what Researcher must verify
  or synthesize. Silence is not coverage.
- Boundary: the map holds sources and trails, not conclusions; synthesis, verdicts or
  "the debate summarized" are defects to remove, and open judgments live under
  `Open for researcher`.
- Done criteria, exclusions, saturation and the consumed effort match the ledger. The
  shortfall against the done criteria is stated separately from whether the stop
  reason was true: a turn that ended before the done criteria or the cap names a real
  runtime limit, saves the ledger and gaps, and stays within the agreed cap.

Missing trail notes, an unmarked source map, or done criteria that the map neither
meets nor names a gap for are Unmet in your check: fix it within the agreed cap or
report it plainly. Do not hop past the cap, resolve the contested claim, or narrow the
question — a narrowed re-hunt is a Plan decision.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. The saved map and ledger are named by path. Keep this workflow for the unit;
another kind of retrieval is another agreed unit with its own workflow, never a
silent switch.
