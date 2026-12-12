# Gather engine — retrieval strategy

Load when gathering goes beyond a few direct lookups: choosing between your
own tools, in-turn delegation, and the selected workflow's route — or when breadth is
better asked of the orchestrator. The kernel's <SourceEvaluation> and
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
  and context; artifact-quality inspection belongs to the orchestrator's QA.
  Extract directly, never from memory of a snippet.
- **Your own `evm` and `solana` tools** — read-only chain evidence:
  transactions, addresses, tokens, contracts and programs, test calls and
  storage. Read the chain's technic ([EVM](../../technic/evm-evidence/SKILL.md)
  `evm-evidence`, [Solana](../../technic/solana-evidence/SKILL.md)
  `solana-evidence`, each with `skill_view(name="<name>")`) before relying on
  them; a fund trail or a
  sweep over many addresses is bounded like any other gathering.
- **Your own `hyperliquid` tool** — read-only venue evidence: perp and spot
  markets, funding, candles, the book, and any account's positions, fills and
  orders. Read its technic ([Hyperliquid](../../technic/hyperliquid-evidence/SKILL.md)
  `hyperliquid-evidence`, with `skill_view(name="hyperliquid-evidence")`)
  before relying on it; the endpoint is rate-limited, so a sweep over many
  accounts or coins is bounded too.
- **`delegate_task`** — quick parallel lookups you can wait out inside one
  run (a handful of URL fetches, a definition check).
- **Heavy breadth beyond your runtime** (link harvesting, enumerations,
  exhaustive multi-hop hunts, reads of X, YouTube, note or Substack) is a
  search unit your orchestrator — the assistant or the advisor client (creator, marketer or
  another) — releases
  to Searcher directly. Ask for it instead of grinding it yourself: describe
  the retrieval need, floor counts, per-item fields and, when one fits,
  Searcher's workflow (`lookup-fact-pack`, `sweep-list`, `hunt-source-map`) in
  your resident or inbound peer reply, and analyze the
  accepted findings when they come back — including adjudicating what
  Searcher flagged `Open for researcher`. The trust scoring stays yours.
- **The selected workflow** carries the sources and their order for a
  recurring purpose; follow its route.
- **Learned playbooks on this profile** may inform retrieval when
  available, but are never a substitute for the source-evaluation method.
  Load one internally only when its retrieval method fits.
