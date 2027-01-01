# Researcher leads on Fable, Assistant carries Astra

Status: in force
Owner doc: docs/models-auth.md "Models and fallback chains"

## Decision

`researcher` leads on Fable 5.2 (Opus 5.6 as T2, Sonnet 5.6 as the last
Claude tier, then GPT-6.1 Sol and the OpenRouter tail). `assistant` carries
GPT-6 Astra as T3, between Fable 5.2 and Sonnet 5.6, and `engineer` has the
same chain.

## Why

- OpenCode's reviewers, debugger and middle explore tiers lead on ChatGPT's
  models, and on one login Hermes draws on the same allowance. So the Assistant
  takes only one tier of it, in the spot where a capable model matters more than
  staying on Claude: both Opus sub-caps spent, Sonnet still alive.
- `researcher` is on Fable as `writer` is: a profile
  whose judgment matters, on the model with its own 50%-of-week ceiling, so
  it stays alive when the Opus cap is the reason the rest of the pool fails.
  Its chain keeps every Claude tier and gains Sonnet as the last one, so a
  spent Fable ceiling degrades inside the pool before reaching Codex.
- The Codex route caps Astra at 272k; the runtime compresses at the profile's
  threshold once the chain is on it, and a turn already above it falls to
  Sonnet. No pin is set: `model.context_length` describes T1 only.

## Do not

- Put Astra or Sol ahead of the Claude tiers on a profile other than
  `assistant`, `engineer` or `searcher` without weighing what OpenCode needs of
  the same models: a film of `creator` reads tens of millions of tokens.
- Move `researcher` back to a Sonnet lead to save Fable's ceiling without
  weighing `creator` first: it draws on the same ceiling once its Opus lead is
  spent, and that is the case this chain is meant to survive, not cause.
