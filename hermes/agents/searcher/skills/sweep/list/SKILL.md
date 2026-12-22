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

# Sweep: list

Searcher's workflow for one deliverable: a deduped list plus an explicit coverage
statement, or a measured observation of public web state. It holds the sweep rules
for every stage. The kernel's Plan and Build procedures apply; this workflow holds the
list's inputs and rules for each stage. Apply the section for the current stage only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not retrieval
craft.

In Build, before retrieving from one of these services, also require its technic: X
`x-retrieval`, YouTube `youtube-retrieval`, note `note-retrieval`, Substack
`substack-retrieval`; for on-chain facts where the chain reads are enabled, EVM
`evm-retrieval` or Solana `solana-retrieval`, and for Hyperliquid's venue facts
`hyperliquid-retrieval`. Load each with `skill_view(name="<name>")` unless its full
body is in the current context. If `skill_view` returns unchanged without the earlier
body, recover it with `read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`,
following `next_offset`. It holds how to retrieve from that service; this workflow
holds what the sweep adds. Plan uses supplied material only and reads no platform
technic.

## Inputs

What a list adds to the kernel's common inputs. The stage is the kernel's, so it is
not an input. Required inputs are marked.

- `population` (required): what is being collected, enumerated or surveyed:
  candidates, examples, instances; or, for a measurement, the observed population.
- `purpose / consumer`: what decision or piece of work the list serves and who takes it
  next (the person, Researcher); the consumer's needs fix the per-item fields.
- `coverage axes`: the dimensions to cover (platform, category, time window), or the
  candidate space's own dimensions.
- `floor count` (required): the minimum count the request's coverage claim carries. It
  is a floor, not a target to stop at exactly.
- `per-item fields`: the fixed evidence fields captured for each item, the evidence a
  downstream researcher needs to judge each candidate.
- `exclusions`, `freshness` (the date window that matters, and whether stale hits are
  excluded or only flagged), and the classes or already-known items to leave out.
- `cap` (required): the finite effort cap.
- `measurement`: for a quantified observation (counts, exposure, share of results),
  the engine, query, time and page-depth method and the fields to record.
- `delivery`: the deduped list plus the explicit coverage statement, in the job's
  folder or the folder the request names (the reply carries the list when it is
  small).

## Plan

Choose sweep for collect, enumerate or survey requests, candidates, examples,
instances or measured public-web state. Propose the population and coverage axes
(platform, category, time window), floor count, fixed per-item evidence fields,
exclusions, freshness, a finite effort cap and a deduped list plus an explicit
coverage statement. The floor is a minimum, not an exact stopping target: done is
floor plus saturation, or the agreed effort cap with shortfalls named. Separate populations into
ordered same-kind units if useful, with agreement, rather than guessing expanded
coverage.

For measurement, settle the observed population, the engine, query, time and
page-depth method and the fields to record. Counts are observations, never true
totals; retain truncation, personalization, estimates and engine-specific caveats. No
risk verdict.

A request to keep going is not a hunt by itself: a long sweep stays a sweep. Openers
are not required. Keep this workflow for the unit; another kind of retrieval is
another agreed unit with its own workflow, never a silent switch.

## Build

Sweep wants to "collect / enumerate / survey as many as possible": candidates,
examples, instances — or a measured observation of public web state. The deliverable
is a deduped list **plus an explicit coverage statement** (what was searched, what was
not). The agreed floor count is a floor, not a target to stop at exactly.

### Steps

1. **Build a coverage matrix first.** Derive the axes from the request (e.g. platform
   × category × time window; or the candidate space's own dimensions). Write the query
   families per cell BEFORE searching — this is what makes the coverage claim honest
   later.
2. **Enumerate cell by cell.** Official / primary sources first, then general
   `web_search`, `x_search` for current or community signal, forums for lived
   experience. A cell on a service (YouTube, note, Substack, X) is read through that
   service's tool and technic, not only through web snippets. Rotate phrasings inside
   a cell before declaring it thin.
3. **Capture per item** — name or title, URL, source, date, one-line gist, plus
   whatever per-item fields the request requires (the evidence a downstream researcher
   needs to judge each candidate).
4. **Deduplicate by canonical identity** (the product, event, account or document
   itself), not just by URL — the same candidate reached via two articles is one item
   with two sources.
5. **Keep a coverage ledger-lite in your running output**: cells covered, query
   families used, cells that came back thin or empty. It survives long runs and
   becomes the coverage statement; a long list and its ledger are saved in the job's
   folder as they grow.
6. **Stop at the completion condition, the floor plus saturation**: the floor count is
   met AND marginal queries return mostly duplicates — or the agreed effort cap is
   reached (or nearly reached; then say which cells are uncovered). An early
   checkpoint is only for a real runtime limit (kernel, Build).

### Measurement variant

When the request asks for a quantified observation (counts, exposure, share of
results):

- Record the **method** inline: engine, exact queries, date and time, page depth
  observed.
- Report **observed counts as observations**, never as true totals — search engines
  truncate, personalize, and estimate; say so.
- Note engine-specific caveats (result-count display, dedup behavior) next to the
  numbers they affect.
- Still retrieval: report what was measured and how. Judgment calls, recommendations,
  and risk verdicts are Researcher's material — flag them under "Open for researcher",
  don't write them.

### Pitfalls

- Stopping at page one of one engine and calling it a sweep.
- Deep-reading individual items — per-item capture stays shallow; depth is hunt's or
  Researcher's job.
- Presenting an observed count as the true total.
- Sliding into ranking, scoring, or recommending — that is synthesis.
- A list without a coverage statement is not a sweep result.

### Output template

```text
## Findings (<n> items, deduped)
- <name / title> — <URL> (<source>, <date?>) <per-item fields the request asked for> [flag?]
…
## Coverage
- Searched: <cells / query families actually run>
- Thin or empty: <cells with little or nothing — and the queries that proved it>
- Not searched: <cells skipped and why (budget / out of scope)>
Open for researcher: <what needs verification, comparison, or a verdict>
```

### Verification

Your own check of the result before you deliver it, from the retrieved-source
records and the complete table, read in full:

- Every item carries all agreed per-item fields, each with source URL and the required
  date; a fieldless or undated item is Unmet, not a footnote. Dedup uses canonical
  identity, not merely URL, and no item is a duplicate under a different identity.
- Membership spot-check: sampled items actually belong to the defined population;
  excluded classes and already-known items are absent.
- Link spot-check the load-bearing rows: the URLs resolve and state what the fields
  claim; pricing, version and date fields match the page as of the stated date. A row
  you cannot reopen is unverified.
- Coverage measures the CLAIM: "all providers with …" needs the matrix to show where
  you looked, not just what you found. Coverage names searched AND unsearched cells and
  query families, and thin or empty cells with their attempted queries; a page-one
  list alone is not a sweep.
- The floor count is met with saturation, or the shortfall against it is stated with
  the queries that failed to fill it, separately from whether the stop reason (agreed
  cap reached, or a real runtime limit) was true. No padding to hit a number.
- Measurement records engine, exact queries, date and time, page depth and observed
  counts with truncation, personalization, estimation and engine-specific caveats.
  Observed counts are not true totals.
- Boundary: items are enumerated, not ranked, scored or recommended, and no risk
  verdict is given; selection judgments appear only under `Open for researcher`.

A missing coverage statement, an unmet floor with no named gap, or a table that is not
in its folder is Unmet in your check: obtain the missing piece within the agreed cap
or report it plainly. Do not add items past the cap, re-order by preference, or decide
which items matter.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. A request that named a folder that qualifies gets the list, the
coverage statement and the check saved there too. Keep this workflow for the unit; another kind of retrieval
is another agreed unit with its own workflow, never a silent switch.
