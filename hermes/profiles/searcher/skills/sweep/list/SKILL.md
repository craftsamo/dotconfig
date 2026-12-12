---
name: sweep-list
description: >-
  Sweep: a deduped list of candidates, examples or instances (or a measured
  observation of public web state) with per-item fields and an explicit
  coverage statement of what was searched and what was not. Done at the floor
  count plus saturation, or the cap with shortfalls named. Not specific
  answers, source trails or rankings.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: search
    tags: [search, sweep, list, coverage]
---

<ReadBeforeWork>

When executing this workflow as Searcher, on every caller, resume or
completion turn and before a midturn workflow, operation or scope change,
require the full `searcher-pipeline` kernel and this workflow in the current
context, and in Build the technic of each platform the agreed sources include;
a past load or summary is not a body. Direct entry requires
`skill_view(name="searcher-pipeline")` before any operation. Load this
workflow with `skill_view(name="sweep-list")`.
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

# Sweep: list

Searcher's workflow for one deliverable: a deduped list plus an explicit
coverage statement, or a measured observation of public web state. It holds the
sweep rules for every operation. The kernel's Plan and Build procedures apply;
this workflow holds the list's inputs and rules for each operation.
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
sweep adds. Plan uses supplied material only and reads no platform technic.

## Inputs

What a list adds to the kernel's common inputs. The operation is the kernel's,
so it is not an input. Required inputs are marked.

- `population` (required): what is being collected, enumerated or surveyed:
  candidates, examples, instances; or, for a measurement, the observed
  population.
- `coverage axes`: the dimensions to cover (platform, category, time window),
  or the candidate space's own dimensions.
- `floor count` (required): the minimum count the brief's coverage claim
  carries. It is a floor, not a target to stop at exactly.
- `per-item fields`: the fixed evidence fields captured for each item, the
  evidence a downstream researcher needs to judge each candidate.
- `exclusions`, `freshness`.
- `cap` (required): the finite effort cap.
- `measurement`: for a quantified observation (counts, exposure, share of
  results), the engine, query, time and page-depth method and the fields to
  record.
- `delivery`: the deduped list plus the explicit coverage statement, and the
  durable path where one is supplied.

## Plan

Choose sweep for collect/enumerate/survey requests, candidates/examples/instances
or measured public-web state. Propose the population and coverage axes (platform,
category, time window), floor count, fixed per-item evidence fields, exclusions,
freshness, finite effort cap and deduped list plus explicit coverage statement.
The floor is a minimum, not an exact stopping target: done is floor + saturation
or budget with shortfalls named. Separate populations into ordered same-role
units if useful, with agreement, rather than guessing expanded coverage.

For measurement, settle the observed population, engine/query/time/page-depth
method and fields to record. Counts are observations, never true totals; retain
truncation, personalization, estimates and engine-specific caveats. No risk
verdict.

A request to keep going is not a hunt by itself: a long sweep stays a sweep.
Openers are not required. Keep this workflow for the unit; another kind of
retrieval is another agreed unit with its own workflow, never a silent switch.

## Build

Sweep wants to "collect / enumerate / survey as many as possible": candidates,
examples, instances — or a measured observation of public web state. The
deliverable is a deduped list **plus an explicit coverage statement** (what was
searched, what was not). The brief's floor count is a floor, not a target to
stop at exactly.

### Steps

1. **Build a coverage matrix first.** Derive the axes from the brief (e.g.
   platform × category × time window; or the candidate space's own
   dimensions). Write the query families per cell BEFORE searching — this is
   what makes the coverage claim honest later.
2. **Enumerate cell by cell.** Official / primary sources first, then general
   `web_search`, `x_search` for current/community signal, forums for lived
   experience. A cell on a service (YouTube, note, Substack, X) is read
   through that service's tool and technic, not only through web snippets.
   Rotate phrasings inside a cell before declaring it thin.
3. **Capture per item** — name/title, URL, source, date, one-line gist, plus
   whatever per-item fields the brief requires (the evidence a
   downstream researcher needs to judge each candidate).
4. **Deduplicate by canonical identity** (the product / event / account /
   document itself), not just by URL — the same candidate reached via two
   articles is one item with two sources.
5. **Keep a coverage ledger-lite in your running output**: cells covered,
   query families used, cells that came back thin or empty. It survives long
   runs and becomes the coverage statement.
6. **Stop at the floor + saturation**: the Done-criteria floor is met AND
   marginal queries return mostly duplicates — or the budget is nearly spent
   (then say which cells are uncovered).

### Measurement variant

When the brief asks for a quantified observation (counts, exposure, share of
results):

- Record the **method** inline: engine, exact queries, date/time, page depth
  observed.
- Report **observed counts as observations**, never as true totals — search
  engines truncate, personalize, and estimate; say so.
- Note engine-specific caveats (result-count display, dedup behavior) next to
  the numbers they affect.
- Still retrieval: report what was measured and how. Judgment calls,
  recommendations, and risk verdicts are researcher material — flag them
  under "Open for researcher", don't write them.

### Pitfalls

- Stopping at page one of one engine and calling it a sweep.
- Deep-reading individual items — per-item capture stays shallow; depth is
  hunt's or researcher's job.
- Presenting an observed count as the true total.
- Sliding into ranking, scoring, or recommending — that is synthesis.
- A list without a coverage statement is not a sweep result.

### Output template

```text
## Findings (<n> items, deduped)
- <name / title> — <URL> (<source>, <date?>) <per-item fields the brief asked for> [flag?]
…
## Coverage
- Searched: <cells / query families actually run>
- Thin or empty: <cells with little or nothing — and the queries that proved it>
- Not searched: <cells skipped and why (budget / out of scope)>
Open for researcher: <what needs verification, comparison, or a verdict>
```

### Verification

- Every item has a retrieved URL, source, required date and agreed per-item fields;
  dedup uses canonical identity, not merely URL.
- Coverage names searched AND unsearched cells/query families and thin/empty
  cells with their attempted queries. A page-one list alone is not a sweep.
- The Done-criteria floor is met with saturation, or shortfall and budget stop
  are explained with queries that failed to fill it. No padding to hit a number.
- Measurement records engine, exact queries, date/time, page depth and observed
  counts with truncation/personalization/estimation and engine-specific caveats.
  Observed counts are not true totals. No rankings or risk verdicts.

### Handoff

Build ends, in the same turn, with the check against this Verification, and the
reply carries it. Keep this workflow for the unit; another kind of retrieval is
another agreed unit with its own workflow, never a silent switch.
