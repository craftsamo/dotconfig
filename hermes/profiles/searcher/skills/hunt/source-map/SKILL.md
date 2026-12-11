---
name: hunt-source-map
description: >-
  Hunt: a structured source map built hop by hop from secondary mentions to
  primary documents, with a running ledger, trail notes and gaps, against the
  brief's done criteria and exclusions. Done at saturation, the done criteria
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

When executing this workflow as Searcher, on every caller, resume or
completion turn and before a midturn workflow, operation or scope change,
require the full `searcher-pipeline` kernel and this workflow in the current
context, and in Build the technic of each platform the agreed sources include;
a past load or summary is not a body. Direct entry requires
`skill_view(name="searcher-pipeline")` before any operation. Load this
workflow with `skill_view(name="hunt-source-map")`.
If `skill_view` returns unchanged without the earlier body, or a body is
missing, use `read_file` on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for
the kernel, `${HERMES_SKILL_DIR}/SKILL.md` for this workflow's own
instructions, and `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a
technic. Follow `next_offset` through actual truncation; never evade dedup with
alternate paths or artificial ranges. If a required body remains unavailable,
stop the affected action and report the missing instructions through the
runtime protocol. Raw skill_dir is this workflow's directory. Loading does not
restart coverage or the frontier, reset a budget or replay work. Expansion
needs the caller's release; selection is not a new grant.
A Client reading this workflow for briefing does not execute this procedure or
inherit Searcher's role.

</ReadBeforeWork>

# Hunt: source map

Searcher's workflow for one deliverable: a structured source map built by
following the trail from secondary mentions to primary documents. It holds the
hunt rules for every operation. The kernel's Plan and Build procedures apply;
this workflow holds the source map's inputs and rules for each operation.
Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
retrieval craft.

In Build, before retrieving from one of these services, also require its
technic: X `x-retrieval`, YouTube `youtube-retrieval`, note `note-retrieval`,
Substack `substack-retrieval`; for on-chain facts the chain's, EVM
`evm-retrieval` or Solana `solana-retrieval`, and for Hyperliquid's venue
facts `hyperliquid-retrieval`. Load each with `skill_view(name="<name>")`
unless its full body is in the current context. If `skill_view` returns
unchanged without the earlier body, recover it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following `next_offset`.
It holds how to retrieve from that service; this workflow holds what the
hunt adds. Plan uses supplied material only and reads no platform technic.

## Inputs

What a source map adds to the kernel's common inputs. The operation is the
kernel's, so it is not an input. Required inputs are marked.

- `question` (required): the settled question.
- `sub-areas`: the parts of the question that each need primary-source
  coverage.
- `done criteria` (required): what ends the hunt. "Find everything" without
  criteria or exclusions is a spec gap, not an execution brief.
- `exclusions` (required): the scope exclusions.
- `freshness`.
- `cap` (required): the finite hop, time or call cap.
- `delivery`: the source map, and the durable path where one is supplied.

## Plan

Choose hunt for obscure topics, contested claims needing primary sources or
provenance trails, always against the brief's done criteria and scope
exclusions. Propose the settled question, sub-areas, done criteria, scope
exclusions, freshness, finite hop/time/call cap and source-map output. "Find
everything" without criteria or exclusions is a spec gap, not an execution
brief. Plan depth from secondary mentions toward primary documents, not truth
judgments.

Propose a hunt as one resident conversation: hops run until saturation, the
done criteria or the agreed cap, and a turn that ends first hands back its
ledger and gaps for the caller to continue. A long sweep is still sweep, and a
request to keep going is not a hunt by itself. Openers are not required.
Existing frontier and consumed budget survive a refined Plan; never grant
another full hunt merely on resume.

Keep this workflow for the unit; another kind of retrieval is another agreed
unit with its own workflow, never a silent switch.

## Build

Hunt is for exhaustive source hunts: obscure topics, contested claims needing
primary sources, provenance chases, always against the agreed done criteria and
scope exclusions. The deliverable is a structured **source map** built by
following the trail from secondary mentions to primary documents. Depth of
coverage — still retrieval, not analysis or conclusions.

Dispatch shape: a hunt is one resident conversation. Keep running hops in the
turn until coverage saturates, the done criteria are met or the agreed effort
cap is spent. If the turn must end first, hand off with the ledger and the
gaps stated; the caller continues in the same conversation, and consumed
budget carries over.

### Hop loop

Each hop:

1. **Frontier** — pick the most promising open leads from the ledger (unread
   citations, named authors/orgs, referenced documents, dissenting mentions).
2. **Retrieve** — `web_search` / `x_search` / direct URL reads on those leads,
   and the service tools for a lead that lives on X, YouTube, note or
   Substack; prefer primary documents (papers, filings, specs, first-party
   posts) over coverage of them.
3. **Extract leads** — every new hit yields citations, names, and documents;
   push them onto the frontier. Note claim-level agreements/conflicts between
   sources (flag only — don't adjudicate).
4. **Ledger update** (in your running output, so it survives into the next turn):
   sources found this hop, leads opened, leads exhausted, coverage gaps.

Stop when a hop yields mostly duplicates or dead ends (saturation), the
question's sub-areas each have primary-source coverage, or the budget is
nearly spent — then write the hand-off.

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

Primary/secondary marked on every entry; conflicts flagged, not resolved.

### Verification

- Every source-map entry has a retrieved URL, source/author, date and
  primary/secondary mark; conflicts are flagged, not resolved.
- The trail shows at least one hop beyond initial search results, or explicitly
  reports why that requirement is unmet. Trail notes show who cites whom.
- Each hop retains sources found, leads opened/exhausted and coverage gaps;
  frontier is followed rather than replaying the same phrasing or losing state.
- Gaps state what was NOT found, where it might live, and what Researcher must
  verify or synthesize. Silence is not coverage.
- Done criteria, exclusions, saturation and budget match the ledger. A turn
  that ended before saturation states why, hands back the ledger and gaps, and
  stays within the agreed cap.

### Handoff

Build ends, in the same turn, with the check against this Verification, and the
reply carries it. Keep this workflow for the unit; another kind of retrieval is
another agreed unit with its own workflow, never a silent switch.
