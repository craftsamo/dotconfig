---
name: lookup-answer
description: >-
  Lookup: sourced answers to a specific question or an itemized batch (a fact,
  a doc or link, the latest on X, who-said-what, a version, a date), as a
  link-first list of claims with source URLs, dates and flags. Done when
  answered, not when the web is exhausted. Not enumeration, source trails or
  verdicts.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: search
    tags: [search, lookup, answer]
---

<ReadBeforeWork>

When executing this workflow as Searcher, on every caller, resume or
completion turn and before a midturn workflow, operation or scope change,
require the full `searcher-pipeline` kernel and this workflow in the current
context, and in Build the technic of each platform the agreed sources include;
a past load or summary is not a body. Direct entry requires
`skill_view(name="searcher-pipeline")` before any operation. Load this
workflow with `skill_view(name="lookup-answer")`.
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

# Lookup: answer

Searcher's workflow for one deliverable: sourced answers to a specific
question or an itemized batch, as claims with source URLs. It holds the lookup
rules for every operation. The kernel's Plan and Build procedures apply; this
workflow holds the answer's inputs and rules for each operation.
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
lookup adds. Plan uses supplied material only and reads no platform technic.

## Inputs

What an answer adds to the kernel's common inputs. The operation is the
kernel's, so it is not an input. Required inputs are marked.

- `question` (required): the one question, or an itemized batch with one line
  per item; every item is answered, none silently dropped.
- `entities`: the names, products, accounts or documents the question is
  about.
- `time window`: the window or the freshness the answers need.
- `source classes`: where to look, among official or primary sources, the
  general web, X, a service (a video or channel, a note article, a Substack
  post, a post or profile on X) and forums or community.
- `exclusions`: what is out of scope.
- `cap` (required): the finite query cap.
- `corroboration`: whether the stakes call for an independent second source.
- `delivery`: the report shape, and the durable path where one is supplied.

## Plan

Choose lookup for specific facts, documents/links, latest events,
who-said-what, versions or dates; it is the default when neither enumeration
nor a source trail is needed. A batch releases as one unit with an itemized
question list: answer item by item, none silently dropped. The deliverable is
claims plus source URLs.

Propose one question or an itemized batch with no silently dropped items. Set
entities, time window/freshness, source classes, exclusions, finite query cap
and link-first output. Done means each question has a sourced answer or named
miss with attempts, not exhausting the web. Where stakes warrant, include
independent corroboration, leaving conflicting answers unadjudicated.

Keep this workflow for the unit; another kind of retrieval is another agreed
unit with its own workflow, never a silent switch.

## Build

Lookup wants specific answers: a fact, a doc/link, "latest on X",
who-said-what, a version, a date. A batch is one unit with an itemized
question list: answer item by item, none silently dropped. The deliverable is
claims plus source URLs. Done when the question is answered with sources, not
when the web is exhausted.

### Steps

1. **Frame the query.** Restate it; pull out entities and keywords; generate a
   few variants (synonyms, narrower/broader, site- or time-scoped).
2. **Route by source class:**
   - Official / primary (docs, specs, repos, filings) first.
   - General web via `web_search`.
   - `x_search` for real-time events, expert takes, and sentiment.
   - What someone published on a service — a video or channel, a note
     article, a Substack post, a post or profile on X — through that service's
     tool and technic, not a web snippet of it.
   - Forums / community for lived experience.
3. **Capture each hit shallowly** — title, URL, source/author, date (when
   time-sensitive), and a one-line gist. Do **not** deep-read or summarize at
   length.
4. **Deduplicate** by URL / domain / claim; drop SEO mirrors and reposts.
5. **Flag** low-confidence, stale, or conflicting hits.
6. **Stop when answered.** The question has a sourced answer (corroborated by
   a second independent source when it matters); conflicting answers are
   reported side by side, not adjudicated.
7. **Hand off** a concise, link-first list, plus a short note of what still
   needs verification or synthesis by researcher.

### X search guidance

- Use for breaking events, primary accounts, and expert commentary.
- Virality / engagement is attention, not truth — mark it as such, never as
  corroboration.

### Pitfalls

- Search ranking ≠ relevance ≠ trust.
- Don't synthesize, conclude, or implement — that's the next profile's job.
- Don't over-collect: this workflow stops at "answered", not at "covered"
  (coverage is sweep's job).

### Output template

```text
- <title / claim> — <URL> (<source>, <date?>) [flag: stale | low-confidence | conflicting?]
…
Open for researcher: <what needs verification / deeper reading>
```

Keep it link-first. No essays.

### Verification

- Every hit has a URL retrieved this run and an identified source; time-sensitive
  claims have source dates. Dedup by URL/domain/claim is complete.
- Low-confidence, stale and conflicting hits are flagged. X engagement is
  attention, not truth or corroboration; search ranking is not relevance/trust.
- Each agreed question or batch item is answered with sources or explicitly
  unanswerable with attempts named. Required corroboration is present or a gap.
- Link-first findings include coverage and open gaps, with deeper reading or
  verification under Open for researcher, not synthesized conclusions.

### Handoff

Build ends, in the same turn, with the check against this Verification, and the
reply carries it. Keep this workflow for the unit; another kind of retrieval is
another agreed unit with its own workflow, never a silent switch.
