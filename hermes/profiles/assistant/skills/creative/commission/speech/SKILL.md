---
name: commission-speech
description: "Commission speech: spoken words delivered as an asset, including editing or findings on an existing recording, by audio-creator's speech leaves."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "speech", "creative"]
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

# Commission — audio-creator: speech

Speech - words for a listener. Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what speech adds: its Client
guide for the technic's Plan (Use, Client decisions, References, Acceptance) and
its commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals).

## Use

Spoken words delivered as an asset, including editing or findings on an
existing recording. An ordinary conversational spoken reply is not this
durable-media workflow. Writing the words remains Writer's responsibility,
through its `script-narration` workflow, when it is a released writing task;
singing is not assumed to be speech.

## Client decisions

Identify listener, purpose, approved words and pronunciation concerns. Keep
exact text separate from production notes. Preserve an explicitly chosen
voice/character identity and stated delivery intent; do not substitute another
voice to work around a failure. If the script is unsettled, note the
dependency for Execute rather than synthesizing provisional words as a finished input.
Relay known permission for any external processing separately from the voice
choice and ask the hands what remains necessary.

## References

Do not make visual design research mandatory for speech. Relay the user's
own voice examples or descriptions with provenance and allowed use; no
unverified claim that you listened or that a person consented to imitation.

## Acceptance

Compare approved words with the hands' readback and measurement evidence.
Keep pronunciation and performance uncertainty distinct from an ASR spelling
variant. Request the user's listening judgment when needed; neither a file
nor a transcript alone proves the requested delivery or identity.
Ask about the specific unmet performance criterion on the exact delivered
candidate. Record the file/version, criterion and user's actual observation
as user-reported evidence, not your own listening verdict. General acceptance
alone does not prove that criterion or replace technical/source checks.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a house-voice or registered-character spoken line from an approved script (up to 600 characters), as narration or a voice message | `generate-speech` | free of provider cost, NOT free of an attempt allowance: 1 take + 1 corrective per script by default, counting every synthesis call including failures; house uses the language fallback chain, a qualified `<engine>:<voice>` id never falls back |
| concatenation, boundary trim, speed, loudness normalization or format conversion of existing speech | `edit-speech` | free of generation; no resynthesis, no word changes, no voice conversion |
| findings on an existing speech file against a destination format, with optional script readback and optional `prosody: yes` (per-segment pitch/level with jump candidates; with `language: ja` and timed `captions`, also per-speaker pace, pauses, pitch range and a pushed start, each line naming its item, and pitch accent against the dictionary when the note asks for it) | `analyze-speech` | free; measured and readback evidence only, never a listening verdict; prosody candidates are places for the user to listen, not a judgement of delivery; deliver may be omitted, and when given receives only `prosody.md` |

## Choosing and filling

### Budget

The grant is 1 take + 1 corrective per script even though the leaf costs no
provider fee — free is not unlimited, and every synthesis call counts,
successful or failed.

### An approved script, not a draft

`generate-speech` takes an approved script file, not text to compose:
never rewrite, translate or extend what the user wrote, and keep each
section to 600 characters or less — a longer script is a finding
(split it into sections), never one paid-by-time take stretched to fit.
For Writer-produced scripts, the user first accepts the exact text from
a write or an edit through Writer's `script-narration` workflow (or the
script workflow for the kind); an analysis report is not a speech part.
Pass the approved raw spoken-text file, not a structured master, speaker labels
or `.production.md` instructions. Missing raw input or required word/section
changes go back to Writer, not local rewriting. Changing the
words requires renewed acceptance/approval; the old take's timing is not proof
for the revision. A request for sectioning is not an automatic take grant.

`voice:` is filled from a name the user actually gave (`house`, or the
exact `<engine>:<voice>` id); do not guess an id from a description. For a
library character, `characters show <slug> voice` names its `engine:id`
pairs and whether each engine is in sync. A
qualified voice's optional `style` or `seed` may only be offered from
what that engine's catalogue advertises — look it up first with a
no-synthesis `character_voices` A2A query to audio-creator, never invent
a control the user did not ask about.

`house` may reach the online Edge engine as its fallback for an
unsupported or English-dominant script; for a private or explicitly
local-only brief, ask in the SAME question round whether the user wants
a qualified local voice instead of the house default, rather than
defaulting to a fallback that leaves the machine. House and a qualified
voice never cross-fall-back into each other. The hands' readback is ASR
text-match evidence, not a listening certification: never tell the
user the line was heard, and never ask for another take merely because
the transcript came back with an alternate spelling or homophone of a
correctly spoken word.

Instrumental music routes to `create-music`/`generate-music` in
[music](../music/SKILL.md). Vocal-song generation and standalone audio
visualization remain withdrawn without a hands replacement — a request
for either is `no skill fits` to the user, noted for the maintainer;
never picked up through another route or external skill as a
stand-in.

## Transport

| Leaf | Transport |
| --- | --- |
| audio-creator's synthesis/ASR-heavy leaves (`generate-speech`; an `edit-speech`/`analyze-speech` that needs fresh ASR rather than reused sidecars) | `kind="work"` as in the generic `generate` row in [commissioning](../../../technic/creative-commissioning/SKILL.md), even though the leaf is `cost: free` — synthesis and ASR routinely outlive the reply window. Use `kind="inquiry"` only when bounded and known to finish in one reply (reused, already-validated sidecars; no fresh ASR) |

## Round-trip and approvals

For analyze-speech, `deliver` may likewise be omitted: its report is
findings only, no new audio file, and expect no files back beyond the
reply text itself — except the Japanese accent and delivery check, whose
candidate lines land as `prosody.md` under a `deliver` when one is named
(an inspection imports that file). Pass `captions` as `[m:ss] text` lines
(a fetched transcript keeps that shape); the plain `script` stays for the
readback. `analyze-sfx` is the same — see [sfx](../sfx/SKILL.md).
