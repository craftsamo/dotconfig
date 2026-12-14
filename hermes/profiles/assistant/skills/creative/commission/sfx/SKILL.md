---
name: commission-sfx
description: "Commission sfx: a sound communicating an event, action, environment or interface cue, including changes or findings, by audio-creator's sfx leaves."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "sfx", "creative"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Commission — audio-creator: sfx

SFX - a sound with a job. Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a sound effect adds: its Client
guide for the technic's Plan (Use, Client decisions, References, Acceptance) and
its commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals).

## Use

A sound communicating an event, action, environment or interface cue,
including changes/findings on an existing sound. A melodic background piece
is [commission-music](../music/SKILL.md), and arranging finished sources is [commission-mix](../mix/SKILL.md).

## Client decisions

Identify the triggering event, intended meaning and listening context. Note
whether the sound should attract attention or remain unobtrusive and any
sensitivities or protected source content. Preserve explicit repetition or
timing needs, but ask Creator whether they are feasible rather than choosing
an engine or assuming a seamless loop. For revisions, specify what changes
and what must remain recognizable in the original.

## References

Use supplied examples/descriptions when they help communicate the event.
No compulsory visual search and no invented listening verdict. A found
recording is neither licensed reuse nor upload permission merely because
it resembles the wanted sound; keep source and permission details explicit.

## Acceptance

Does the returned evidence address the agreed cue and intended use? Technical
measurements do not prove perceived pleasantness, realism or seamless looping.
Preserve those limitations and seek the user's listening judgment when it is
needed instead of authorizing repeated takes on unsupported inference.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a deterministic short UI/game sound from a closed set of eight local kernels (click, beep, chime, whoosh, riser, pop, ui-tick, noise-burst) | `create-sfx` | free, zero model, no network call; a described real-world sound routes to generate-sfx instead |
| a described real-world or complex sound effect, default engine | `generate-sfx` (local Stable Audio 3 Medium, engine omitted) | free ($0), no paid approval needed; takes a seed (default 0), rejects loop/prompt_influence outright; still bounded by an attempt cap (default 3 variants + 1 corrective, hard cap 8) |
| the same, via the explicitly chosen paid engine (loop or prompt-adherence control needed) | `generate-sfx` (`engine: fal:elevenlabs-sfx-v2`) | metered; explicit current-work paid approval of engine/prompt/seconds/loop/attempt cap (default 3 variants + 1 corrective) and a USD estimate before any spend; no seed, no local fallback |
| trim / pitch shift / reverse / pad / fade / true-peak normalize / format-convert of an existing SFX file | `edit-sfx` | free; preserves the original, never re-synthesizes |
| findings on an existing SFX file's format, loudness, clipping and silence | `analyze-sfx` | free; measured findings only, never a listening verdict; deliver may be omitted |

## Choosing and filling

### Budget

`generate-sfx` defaults to the local Stable Audio 3 Medium engine: $0
spend, no paid approval needed. The explicit `fal:elevenlabs-sfx-v2`
alternative proposes 3 variants + 1 corrective by default (a proposal,
not a spend grant) and needs its own explicit current-work paid approval
and USD estimate before any call, never a default budget.
`create-sfx`/`edit-sfx`/`analyze-sfx` spend no takes at all. For another
subject, read that subject's workflow and hands leaf for its
allowance.

### Short SFX, not a described score

A closed set of eight local kernels (click, beep, chime, whoosh, riser,
pop, ui-tick, noise-burst) is `create-sfx`: free, zero model, no network
call — fill `kind`/`seconds`/`pitch` from what the user actually asked,
never approximate a real-world sound with the nearest kernel. Anything
else described (a door creak, a crowd cheer, an engine start) is
`generate-sfx`. It defaults to the installed local Stable Audio 3 Medium
engine (`engine` omitted): $0 spend, no paid approval needed, and it
takes a `seed` (default 0, audio-creator reports the actual seed used per
attempt) — but it rejects `loop`/`prompt_influence` outright, so a
user asking for either gets a question offering the fal alternative, not a
silently dropped control. Choosing the paid `fal:elevenlabs-sfx-v2`
engine instead is always explicit, never picked because local seemed
slow or the user merely prefers it: before any call it needs the exact
`sound` text, `seconds`, `loop`, the attempt cap and a USD estimate at the
published per-second rate settled with the user, the same way a metered
image/video leaf is gated — and it takes no `seed` at all, so a request
for a reproducible fal take is also a question to the user, never silently
dropped or rerouted to local without asking. Neither engine ever substitutes
for the other silently.
`edit-sfx` changes an existing file (trim/pitch/reverse/pad/fade/
normalize/convert) and is never a substitute for a fresh generate-sfx
take; a defect in an existing SFX is a `revise` on the leaf that made it,
not a re-roll disguised as an edit.

## Transport

| Leaf | Transport |
| --- | --- |
| audio-creator's `generate-sfx` | `kind="work"`; keep job state, variants and packaging/QA in one resident session even though local Medium spends $0. `create-sfx`/`edit-sfx`/`analyze-sfx` are free, bounded one-reply leaves and use the generic `inquiry` row in [commissioning](../../../technic/creative-commissioning/SKILL.md) |

## Round-trip and approvals

Like [analyze-speech](../speech/SKILL.md), `analyze-sfx` returns findings only, so
`deliver` may be omitted.

For generate-sfx, relay exactly what was settled: if no engine is named,
audio-creator uses the local Medium default (no paid approval to relay,
still worth stating the requested `seconds`/`seed` if the user cares
about a specific take). If the user explicitly wants
`fal:elevenlabs-sfx-v2`, relay the approved engine/prompt/seconds/loop/attempt-cap/USD
estimate exactly as approved — never let audio-creator's own engine-
availability finding stand in for that approval. Never approve a seed on
fal or a loop/prompt_influence control on local; the leaf rejects both
outright. A finished sfx WAV may later feed `create-ad` as one distinct
placed audio cue or `create-mix` as one of its `sources` — never folded
into a create-tour generation job; a finished Mix may later feed that tour.
