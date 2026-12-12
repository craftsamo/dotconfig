---
name: lookup-fact-pack
description: >-
  Lookup: first-party facts on a settled list of items (products, specs,
  prices, benchmarks, policies) as a table at a durable path: each item's
  defining wording, numbers with units and conditions, availability and dates
  from its own source; or a voices pack of who-said-what quotes in the
  speakers' own words. Run as one itemized batch; not item discovery, source
  trails or verdicts.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: search
    tags: [search, lookup, fact-pack, primary-source, facts, specs, quotes]
---

<ReadBeforeWork>

When executing this workflow as Searcher, on every caller, resume or
completion turn and before a midturn workflow, operation or scope change,
require the full `searcher-pipeline` kernel and this workflow in the current
context, and in Build the technic of each platform the agreed sources include;
a past load or summary is not a body. Direct entry requires
`skill_view(name="searcher-pipeline")` before any operation. Load this
workflow with `skill_view(name="lookup-fact-pack")`.
If `skill_view` returns unchanged without the earlier body, or a body is
missing, use `read_file` on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for
the kernel, `${HERMES_SKILL_DIR}/SKILL.md` for this workflow's own
instructions, and `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a
technic. Follow `next_offset` through actual truncation; never evade dedup with
alternate paths or artificial ranges. If a required body remains unavailable,
stop the affected action and report the missing instructions through the
runtime protocol. Raw skill_dir is this workflow's directory. Loading does not
restart coverage or the frontier, reset a budget or replay work. Expansion
needs the caller's release; selection is not a new grant and never widens the
agreed scope or cap.
A Client reading this workflow for briefing does not execute this procedure or
inherit Searcher's role.

</ReadBeforeWork>

# Lookup: fact pack

Searcher's workflow for one deliverable: a primary fact pack, run as one
itemized lookup batch. A writer, an analyst or the Assistant needs facts it can
cite without re-checking: what each item officially is, in its maker's words,
with the numbers and the conditions they hold under, and when the source said
so. It holds the lookup rules for every operation, then the fact pack's own.
The kernel's Plan and Build procedures apply; this workflow holds the pack's
inputs and rules for each operation.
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

What a fact pack adds to the kernel's common inputs. The operation is the
kernel's, so it is not an input. Required inputs are marked.

- `items` (required): the list, one line each. An item list that first has to
  be found ("every benchmark that …") is an earlier sweep unit; this pack
  starts once the list is settled.
- `fields`: the default per item is: official name; what it is, quoted from
  its own source; how it works or how it is measured, quoted; key numbers with
  unit and condition (plan, region, model or version, date); availability or
  status; source URL; the source's own date or last update; read date. The
  consumer may add fields and say which defaults it does not need. These fields
  are what "answered" means for each item in the lookup: reading the primary
  page far enough to fill them is not the deep read the lookup method rules
  out, and explaining beyond the quotes still is.
- `source policy`: what counts as primary for these items (official docs,
  spec, paper, repository, filing, pricing or help page, release notes, the
  maker's own post), and whether a secondary source may stand in when no
  primary is reachable.
- `freshness`, `language` of the deliverable, `consumer`, `durable path` for
  the table.
- `cap` (required): the finite cap.
- Voices variant: when the items are people's statements rather than things,
  the fields are: speaker; role as the speaker describes it; venue (X,
  YouTube, note, Substack, blog, talk); date; the quote verbatim in its
  original language with a language label; URL; timestamp for a video. The
  brief sets any count floors (in total, per language, per venue).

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

### Fact pack

Plan settles the Inputs above, or a settled brief carries them. Its fields are
proposed in Plan like any other, and a settled brief that names this workflow
still needs the authorization Build requires.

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

### Fact pack route

The route, floors, output and verification below apply with the lookup steps
above; hand off only after both verifications have run, with every unmet item
reported as a gap.

Per item, in this order:

1. The maker's own domain: `web_search` with `site:` on it, then its docs,
   spec, paper or repository, then its release notes or changelog for the
   date the fact took effect.
2. The maker's own channels when the fact was announced there: its X account
   (`x_search` `from:`), YouTube channel, note or Substack — through the
   service's tool and technic.
3. A secondary source only to find the primary. When no primary is reachable,
   and the policy allows it, the secondary stands in marked `secondary` with
   the reason.

For the voices variant, read the statement where it was made (the post, the
video's transcript at its timestamp, the article) rather than a quote of it
elsewhere.

### Fact pack floors

- The defining sentence is quoted, not paraphrased; a paraphrase is labelled
  as such.
- A number without its unit, condition or date is incomplete: record what is
  missing.
- A pricing or spec page that does not render its numbers (client-side
  rendering, a region wall) is a gap with its URL; try the help centre, API
  docs or pricing API docs before recording it.
- When the maker's marketing page and its docs disagree, both go side by side
  with their dates; neither is chosen.
- A quote is never assembled from two places or translated into the
  original-language field.

### Fact pack output

The deliverable is a table at the durable path, one row per item and one
column per field, and in the reply the items with their primary URL and any
gap. Add per item: `primary` or `secondary (<reason>)`, and the field names
left empty with why.

### Fact pack verification

Added to the Verification above:

- Every item has a primary source, an allowed secondary marked as such, or a
  gap with the attempts named; no item is dropped.
- Every number carries unit, condition and date, or names what is missing.
- Every quote is verbatim from the venue it was made in, with its URL and, for
  a video, its timestamp; voices floors are met or the shortfall is named.
