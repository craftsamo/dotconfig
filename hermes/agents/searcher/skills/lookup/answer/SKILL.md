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

# Lookup: answer

Searcher's workflow for one deliverable: sourced answers to a specific question or
an itemized batch, as claims with source URLs. It holds the lookup rules for every
stage. The kernel's Plan and Build procedures apply; this workflow holds the answer's
inputs and rules for each stage. Apply the section for the current stage only. The
`<ReadBeforeWork>` block above holds loading and recovery rules, not retrieval craft.

In Build, before retrieving from one of these services, also require its technic: X
`x-retrieval`, YouTube `youtube-retrieval`, note `note-retrieval`, Substack
`substack-retrieval`; for on-chain facts where the chain reads are enabled, EVM
`evm-retrieval` or Solana `solana-retrieval`, and for Hyperliquid's venue facts
`hyperliquid-retrieval`. Load each with `skill_view(name="<name>")` unless its full
body is in the current context. If `skill_view` returns unchanged without the earlier
body, recover it with `read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`,
following `next_offset`. It holds how to retrieve from that service; this workflow
holds what the lookup adds. Plan uses supplied material only and reads no platform
technic.

## Inputs

What an answer adds to the kernel's common inputs. The stage is the kernel's, so it
is not an input. Required inputs are marked.

- `question` (required): the one question, or an itemized batch with one line per
  item; every item is answered, none silently dropped. "Look into X" is not a
  question: state what is to be found.
- `purpose / consumer`: what decision or piece of work the answer serves and who takes
  it next; it sizes the effort and settles what "answered" means.
- `done criteria`: what counts as answered for each item (the fact with its source,
  the document located, the date confirmed).
- `entities`: the names, products, accounts or documents the question is about.
- `time window`: the window or the freshness the answers need, and whether stale hits
  are excluded or only flagged.
- `source classes`: where to look, among official or primary sources, the general
  web, X, a service (a video or channel, a note article, a Substack post, a post or
  profile on X) and forums or community.
- `exclusions`: what is out of scope, and what not to chase.
- `cap` (required): the finite query cap.
- `corroboration`: whether the stakes call for an independent second source.
- `delivery`: the report shape; the job's folder, or the folder the request names.

## Plan

Choose lookup for specific facts, documents or links, latest events, who-said-what,
versions or dates; it is the default when neither enumeration nor a source trail is
needed. A batch runs as one unit with an itemized question list: answer item by item,
none silently dropped. The deliverable is claims plus source URLs.

Propose one question or an itemized batch with no silently dropped items. Set
entities, time window and freshness, source classes, exclusions, a finite query cap
and link-first output. Done means each question has a sourced answer or a named miss
with attempts, not exhausting the web. Where stakes warrant, include independent
corroboration, leaving conflicting answers unadjudicated.

Keep this workflow for the unit; another kind of retrieval is another agreed unit
with its own workflow, never a silent switch.

## Build

Lookup wants specific answers: a fact, a doc or link, "latest on X", who-said-what,
a version, a date. A batch is one unit with an itemized question list: answer item by
item, none silently dropped. The deliverable is claims plus source URLs. Done when the
question is answered with sources, not when the web is exhausted.

### Steps

1. **Frame the query.** Restate it; pull out entities and keywords; generate a few
   variants (synonyms, narrower or broader, site- or time-scoped).
2. **Route by source class:**
   - Official / primary (docs, specs, repos, filings) first.
   - General web via `web_search`.
   - `x_search` for real-time events, expert takes, and sentiment.
   - What someone published on a service — a video or channel, a note article, a
     Substack post, a post or profile on X — through that service's tool and
     technic, not a web snippet of it.
   - Forums / community for lived experience.
3. **Capture each hit shallowly** — title, URL, source or author, date (when
   time-sensitive), and a one-line gist. Do **not** deep-read or summarize at length.
4. **Deduplicate** by URL, domain and claim; drop SEO mirrors and reposts.
5. **Flag** low-confidence, stale, or conflicting hits.
6. **Stop when every item is answered or marked a gap, or the agreed cap is
   reached.** An answer is sourced (corroborated by a second independent source when
   it matters); conflicting answers are reported side by side, not adjudicated. An
   early checkpoint is only for a real runtime limit (kernel, Build).
7. **Hand off** a concise, link-first list, plus a short note of what still needs
   verification or synthesis by Researcher.

### X search guidance

- Use for breaking events, primary accounts, and expert commentary.
- Virality and engagement are attention, not truth — mark it as such, never as
  corroboration.

### Pitfalls

- Search ranking is not relevance and not trust.
- Don't synthesize, conclude, or implement — that is another agent's work.
- Don't over-collect: this workflow stops at "answered", not at "covered" (coverage is
  sweep's job).

### Output template

```text
- <title / claim> — <URL> (<source>, <date?>) [flag: stale | low-confidence | conflicting?]
…
Open for researcher: <what needs verification / deeper reading>
```

Keep it link-first. No essays.

### Verification

Your own check of the result before you deliver it, from the retrieved-source
records:

- Every hit has a URL retrieved this run and an identified source; time-sensitive
  claims have source dates. Dedup by URL, domain and claim is complete.
- Every agreed question has an answer or a named miss: none silently dropped, and a
  batch reports item by item. An unanswerable item names its attempts.
- Open the cited source of every answer, one check per item of a batch: the URL
  resolves and the page actually states the claim — quotes verbatim, numbers and
  versions matching, the statement attributed to who said it. A source you cannot
  open leaves that answer Unverified.
- Dates: time-sensitive answers carry the source's date and fall inside the freshness
  window; "latest" answers name their as-of moment; stale hits are flagged, not mixed
  in.
- Source preference honored: official or primary where the request demanded it;
  required corroboration is present or named as a gap; conflicting sources sit side by
  side, dated, not adjudicated. X engagement is attention, not truth or corroboration.
- Boundary: the answer is retrieval. A verdict, ranking or recommendation is a defect
  to remove, as is an unlabeled interpretation of an ambiguous question
  (`Interpreted as: ...` comes first).
- Link-first findings include coverage and open gaps, with deeper reading or
  verification under `Open for researcher`, not synthesized conclusions.

An answer whose source does not resolve, an unstated date on a time-sensitive claim,
or a missing interpretation line on an assumed request is Unmet or Unverified in your
check: fix it within the agreed cap or report it. Do not answer from memory, extend
the search past the cap, or decide between conflicting sources.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. A request that named a folder that qualifies gets the answer and
its check saved there too. Keep this workflow for the unit; another kind of retrieval is another agreed
unit with its own workflow, never a silent switch.
