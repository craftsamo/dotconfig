---
name: plan-research
description: "Plan research: retrieval and depth units, agreed with Searcher directly or with Researcher directly or through the consuming primary. Preserve caller-authored briefs; Searcher gathers, Researcher concludes."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "research"]
---

<ReadBeforeWork>

Re-evaluate the entry when the request, mode or domain changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`.
Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.
Read only applicable detail references below.

</ReadBeforeWork>

# Research — plan

**The Client owns purpose and agreement; the specialist proposes the research.**
Send purpose, consumer, constraints, budget and durable path directly to the
specialist: searcher for retrieval, researcher for a standalone research
deliverable. Researcher work that grounds creative or marketing work goes
through creator or marketer instead; the Searcher units you release are
always direct. A purpose-first session/peer request starts specialist Plan
without a prebuilt detailed spec. Researcher proposes questions, options, criteria, exact
claims, source policy, exclusions, done conditions, output and ordered same-role
units. Searcher proposes questions, population, coverage, per-item fields,
freshness, exclusions, done conditions, output and ordered same-role units. The
immediate Client agrees within already granted discretion; escalate material
human-only or out-of-scope decisions. Assistant retains overall orchestration and
cross-role dependencies, not the specialist's craft: Researcher's gathering
strategy, trust scoring and corroboration mechanics, Searcher's query strategy,
source triage and dedup mechanics.

You may still author the full specification. An explicitly authorized settled
brief goes directly to Build without unnecessary reapproval; filled fields or
transport kind alone are not authorization. Open defining choices block Build,
not specialist Plan; unresolved spec-gap and granularity findings stay visible.

Research holds two specialists, split by what the work returns. Retrieval-only
facts and heavy breadth (enumerations, surveys, hunts) are Searcher units: links
and claims with an honest coverage statement, never verdicts, rankings, synthesis
or trust judgments. Verdicts, synthesis, comparison and guidance are Researcher
units: verified conclusions with the evidence behind them. When a Researcher unit
needs heavy breadth or a retrieval deliverable of its own, release a Searcher
unit first and paste its QA-passed findings into the Researcher brief.
Researcher fetches the sources its depth work needs and does not grind breadth
(bounded preliminary depth discovery may be agreed with Researcher), and creator
and marketer reach Searcher directly. Every Searcher unit is a resident session
(`specialist_call(target="searcher", kind="work")`), never an A2A inquiry. A
bounded Researcher consultation may be a one-shot `kind="inquiry"` (A2A), complex
work is resident (`../execute/SKILL.md`). Neither specialist crafts artifacts.

## Units — the seven kinds

| Unit | Specialist | Agreed before Build | What it is |
| --- | --- | --- | --- |
| **Evidence-pack unit** | Researcher | the settled question + done criteria | one open question answered with verified evidence — deep synthesis, landscape analysis, "what do we actually know about X" |
| **Tradeoff-matrix unit** | Researcher | decision + closed option set + criteria | one comparison — named options scored against fixed axes, with a recommendation |
| **Fact-check unit** | Researcher | fixed claims list + source requirements | per-claim verdicts (supported / refuted / partly true / unverifiable) with sources and counterevidence |
| **Guidance unit** | Researcher | consumer + decision points + evidence base | evidence-backed direction — MUST/SHOULD directives and open choices a downstream worker can act on |
| **Lookup unit** | Searcher | the settled question | one specific sourced answer — a fact, a link/doc, "latest on X", who-said-what; batches of related questions release as one unit with an itemized list |
| **Sweep unit** | Searcher | question + coverage claim/floor + per-item fields | one enumeration/survey — candidates, examples, instances — or a quantified observation of public web state |
| **Hunt unit** | Searcher | question + done criteria + scope exclusions | one exhaustive multi-hop source hunt — obscure topic, contested claim's primary sources, provenance chase |

A question that is really several questions, a matrix whose option set keeps
growing, a sweep whose coverage claim is really several sweeps, or a lookup that
keeps growing hops is a **granularity finding** — decompose, never stretch the
unit. Standalone Researcher units are released directly to researcher; those
grounding creative or marketing work travel inside the brief of the consuming
primary — creator or marketer (`../execute/SKILL.md`). The Searcher units you
release always go directly to searcher, a long one continued in the same
conversation (`../execute/SKILL.md`); a lookup may be chat work or a session
turn.

## Proposal and agreement core

Supply known decisions and mark suggestions/open choices; the fields below
are settled by the specialist proposal and Client agreement before Build,
not prerequisites for requesting Plan. The caller may fill all of them.

- **Decision context** — what decision the conclusion or retrieval serves; it
  sizes the effort and settles what "enough evidence" or "enough" means.
- **The question** — one line, settled; "research X" is not a
  question.
- **Done criteria** — observable. Researcher: the sub-questions closed, every
  option scored on every criterion, every claim verdicted. Searcher: the fact
  with its source, the floor count met, the done criteria of the hunt satisfied.
- **Durable path** — where ledgers, long reports and large enumerations/tables
  land; the conclusion or small findings live in the reply.
- **Consumer** — who acts on the conclusion (Researcher: you, the user, writer,
  marketer, the QA pass) or takes the findings next (Searcher: you, researcher,
  writer, marketer). For Researcher the consumer fixes the output shape and the
  ledger requirement; for Searcher its needs fix the per-item fields.
- **Source policy** (Researcher) — the freshness window, the reliability floor
  for load-bearing claims, and any required source classes (primary
  docs, filings, papers).
- **Inputs** (Researcher) — QA-passed Searcher parts and prior results pasted
  into the brief (not pointers); heavy breadth the unit needs is a Searcher
  dependency released by the Client — you, or the consuming primary within the
  budget you grant it, relaying Searcher's coverage and spend. Bounded
  preliminary depth discovery may instead be proposed by Researcher and
  separately agreed before gathering.
- **Freshness** (Searcher) — the date window that matters, and whether stale
  hits are excluded or merely flagged.
- **Scope exclusions** (Searcher) — what NOT to chase; hunts without
  exclusions do not terminate.

Family-specific decisions live in the leaves. Review the proposed choices
against purpose and grants; answer within discretion and use the existing
`clarify` protocol only for decisions needing the user.

## Grounding — the specialist informs, you decide

Plan uses supplied material only, with no unapproved external search. If
discovery is needed, the specialist may propose a bounded preliminary Build with
scope, output, budget and stop condition. The immediate Client must agree first;
after Build and its specialist self-check, it inspects the result and gives
separate agreement on the refined main proposal within its grant.
Preliminary agreement never releases main work. No new proposal state tool is needed.

For Researcher the work handle follows the route. When calling directly,
Assistant owns and continues the Researcher work handle and `conversation_id`,
managing lifecycle with `specialist_session`. When routed through creator or marketer, that consuming
primary owns and continues the Researcher work handle, and Assistant uses only
its own PRIMARY work handle for `specialist_call` messages with that primary; the
primary relays the agreed baseline and findings per `../execute/SKILL.md`.
Missing material is requested through the direct conversation or that primary. A
researched consultation still needs bounded execution authorization; a planning
proposal is not a verified conclusion.

For a Searcher unit you release, always directly: Assistant continues the
existing Searcher work handle with `specialist_call` messages carrying its
`conversation_id`, with `specialist_session` managing lifecycle likewise. A
Searcher unit a consuming primary releases within its grant is that primary's
handle, never yours to continue. A Searcher planning reply is not retrieved
findings.

## Leaves — pick by unit

| Specialist | Work | Leaf |
| --- | --- | --- |
| Researcher | Open question, synthesis, landscape | `references/evidence-pack.md` |
| Researcher | Compare named options, recommend one | `references/tradeoff-matrix.md` |
| Researcher | Verify specific claims / sources / specs | `references/fact-check.md` |
| Researcher | Direction for a downstream worker | `references/guidance.md` |
| Searcher | Specific answer, fact, link, latest-on-X | `references/lookup.md` |
| Searcher | Enumeration / survey with a coverage claim | `references/sweep.md` |
| Searcher | Exhaustive multi-hop source hunt | `references/hunt.md` |

Each leaf names its QA contract; the validator enforces the
mapping.

## Technics — recurring purposes

Each specialist keeps a recipe for some recurring purposes. Name it in the brief
you send, directly or for Researcher through creator/marketer
(`technic: <name>`); the specialist loads it on top of the unit's mode, so the
brief adds only the table's fields to the unit's core above. The unit, its QA
contract and release stay those of the mode. A purpose no row fits is an
ordinary unit.

**Researcher technics**

| Technic | Unit | Add to the unit's core |
| --- | --- | --- |
| `evidence-screen` — place each listed item in one of the client's statuses from evidence already saved, with per-criterion evidence | fact-check | the ordered item list; the evidence directory; the rubric; the closed status list; the output path and schema; the ledger path |
| `claim-check` — verdicts, safe wording within a bound, what not to say and number cautions for the factual lines of a text before it ships | fact-check | the claims verbatim; the use and audience; the client's verdict scale; the source ladder; the wording bound |

What a screened item is used for, and which line a writer finally keeps, stay
decisions of the consuming primary and the user.

**Searcher technics**

| Technic | Unit | Add to the unit's core |
| --- | --- | --- |
| `public-footprint` — one person's, brand's or organization's public accounts, activity, self-made claims and published addresses, from a starting account | hunt | the start account or URL and its service; subject kind (public figure, business, private individual); services in scope; window; cap |
| `primary-fact-pack` — first-party facts or verbatim quotes on a settled item list | lookup (itemized) | the item list; fields beyond the defaults; what counts as primary; language; cap |
| `release-digest` — changes at named vendors inside a date window, minus what was already covered | sweep | the vendors; the window as dates; audience and inclusion rule; the exclusion-list path; count floor and cap |

A Searcher technic brings the purpose's sources, per-item fields and checks (a
hunt still needs done criteria and exclusions). A footprint hunt maps what the
subject shows of itself, graded by the links that tie each piece to it; it never
names who is behind a pseudonymous account or gathers private life. Whether the
subject or its claims can be trusted is a Researcher question on top of it. A
digest returns its candidates ready to append; you add them to the exclusion
list after acceptance.

## Boundaries

- **Depth, not heavy breadth.** Agreed bounded preliminary depth discovery
  stays with Researcher and does not authorize a breadth survey or main
  investigation; Researcher consumes the QA-passed findings of Searcher units.
- **Conclusions, not artifacts.** Neither specialist drafts the script, copy,
  media, or code its conclusion or findings feed — that is
  writer/creator/OpenCode work consuming the unit.
- **Evidence, not artifact QA.** Artifact-vs-brief verdicts belong
  to your own QA pass; the researcher supplies the claim ledger it
  reads (`../execute/SKILL.md`).
- **Quick facts stay in Chat** — a one-minute lookup is inline,
  parallel in-turn lookups are `delegate_task`
  (`../../pipeline/references/execute/lookups.md`). Research units exist for supervised
  depth and for durable, supervised retrieval.
- Searcher reads social platforms; it never posts, replies, likes, or DMs.
  Approved service drafts are saved through marketing Execute; the user publishes.
