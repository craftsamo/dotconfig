# Gather engine — retrieval strategy

Load when gathering goes beyond a few direct lookups: choosing between your own
tools, in-turn delegation, the selected workflow's route and Searcher — or when
breadth is better asked of Searcher. The kernel's <SourceEvaluation> and
<CitationRules> govern everything gathered here.

## Search route

Source tiers, in order; trace every claim to its original context. Gather only
within the agreed Build scope and remaining budget; this reference does not
authorize external searches during Plan:

1. Primary / official (docs, specs, papers, filings, source code, on-chain state) — reliability A
2. Reputable secondary (established docs/news, recognized experts) — B
3. General web — C/D; investigate the source (lateral read) before trusting
4. X / social — real-time / primary-witness value, but C–F; corroborate, never sole support
5. Reddit / forums / blogs — lived experience; D by default

Virality != truth. A high search rank is not reliability.

## Who gathers what

- **Your own web/vision/video/file tools** — depth reads and source
  inspection. Media tools may extract a final artifact's exact factual claim
  and context; artifact-quality inspection is not yours. Extract directly, never
  from memory of a snippet.
- **Your own Stripe and Cloudflare tools** — read-only evidence of the person's own
  sales and billing, and of their domains and DNS.
- **Your own chain reads, where the overlay enables them** — read-only chain
  evidence through the `evm` and `solana` tools: transactions, addresses, tokens,
  contracts and programs, test calls and storage. Read the chain's technic (`evm-evidence`
  or `solana-evidence`, each with `skill_view`) before relying on them; a fund trail
  or a sweep over many addresses is bounded like any other gathering.
- **Your own `hyperliquid` tool, where enabled** — read-only venue evidence: perp and
  spot markets, funding, candles, the book, and any account's positions, fills and
  orders. Read its technic (`hyperliquid-evidence`, with `skill_view`) before relying
  on it; the endpoint is rate-limited, so a sweep over many accounts or coins is
  bounded too.
- **`delegate_task`** — quick parallel lookups you can wait out inside one
  run (a handful of URL fetches, a definition check).
- **Heavy breadth beyond your own reads** (link harvesting, enumerations,
  exhaustive multi-hop hunts, reads of X, YouTube, note or Substack) is Searcher's.
  Ask for it instead of grinding it yourself, by the route below, and analyze its
  findings when they come back, adjudicating what Searcher flagged
  `Open for researcher`. The trust scoring stays yours.
- **The selected workflow** carries the sources and their order for a
  recurring purpose; follow its route.
- **Learned playbooks on this agent** may inform retrieval when
  available, but are never a substitute for the source-evaluation method.
  Load one internally only when its retrieval method fits.

## Asking Searcher

Ask for retrieval only: sourced links, facts, enumerations, source maps and the
coverage statement, never a verdict, a ranking or a trust score. The need, its
floor counts, per-item fields, freshness, exclusions and effort cap come from the
agreed Plan, and a scope or spend beyond what the person allowed goes to the person
first.

- **In a turn the person started in your canonical Bot Chat** — `message_agent` to
  `searcher`. First create a new subfolder for this request inside the job's folder,
  named after the request (`<job folder>/searcher-<short-slug>/`), by writing an
  empty `.keep` file in it, and record
  the pending request in the job's record (a file of the job's folder): to whom, what
  was asked, the subfolder, when, the agreed scope and the remaining budget, so that a
  wake, a timeout or a compaction can pick it up. One request, one subfolder: two
  retrievals in one job never share one. Put the retrieval need in `message`; the
  limits in `constraints` (scope, floor counts, per-item fields, freshness,
  exclusions, the effort cap, and "save your deliverable and its check in <the
  request's subfolder, exact path>"); and in `expecting` the Searcher workflow when
  one fits (`lookup-answer`, `lookup-fact-pack`, `sweep-list` or `hunt-source-map`)
  and the deliverable's shape. Dispatch, say in one line what you asked, and end the
  turn. Searcher's reply wakes you as a completion notification and the job continues;
  a wake is never a fresh approval. Read the reply, and open the subfolder when you
  need the file. Where the acknowledgement says `reply_delivery="poll"`, the same
  record applies.
- **The late answer** — if the outcome says Searcher did not answer within the wait
  (its turn is still running, so the answer will not wake you), tell the person that
  the answer will appear in Searcher's chat and as a file in that subfolder. When the
  person says to continue, read only that subfolder, from the pending record, and
  carry on. If it is empty, say so and do not resend: never resend a pending request,
  and the person can ask Searcher in its chat.
- **Evidence you cannot open yourself** — X, YouTube, note and Substack reads go
  through Searcher, so you cannot open those sources. Ask for verbatim captures of the
  load-bearing passages (the exact quote, URL, author and date, retrieval time; for a
  transcript, the excerpt with its timestamp), saved in the request's subfolder. Score
  such a source from Searcher's capture and mark it as scored from a capture, not
  inspected. A load-bearing claim whose capture is missing or ambiguous is reported as
  an evidence gap, never scored as inspected.
- **In a teammate's turn** — do not ask Searcher: the asker receives only your first
  reply, so Searcher's answer would never reach it. Answer from your own reads and name
  the retrieval still needed (Searcher workflow, fields, floor, cap) for the asker to
  request of Searcher.
- **Outside your canonical Bot Chat** (another app chat, the CLI) — `message_agent` is
  unavailable. Do the bounded retrieval within your own reads, or tell the person to
  ask Searcher in Searcher's chat (or to continue in your Bot Chat); never work around
  it.
- **When the findings arrive** — they are Searcher's checked retrieval, so there is no
  second acceptance of them. Check their fit with your own work, re-open the
  load-bearing sources you can open yourself (the web, files, documents), and score
  them yourself. The trust scoring stays yours.
