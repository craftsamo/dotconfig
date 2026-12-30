# Hyperliquid trades without a card only inside a mandate

Status: in force
Owner doc: docs/hyperliquid.md "Mandates"

## Decision

An order that can add exposure runs without its approval card only inside a
mandate the user approved on a card of its own: one Hermes account on one
network, named perp markets, a value per order, a total held in those
markets (positions and resting orders together), a highest leverage, orders
an hour, an end at most 30 days out, and optionally the balance it stops at.
The trader checks the fit against the account read at submit, under the wallet
lock. Reduce actions never need one; spot, margin taken out, withdrawals,
sends and new mandates are never covered.

A scheduled run is held to the strategy gate's list: the trader takes a quote
only when the gate's last run listed it (an increase may carry a lower `usd`),
once per run, after the intent it waits for. A mandate is ended only in a turn
the user typed.

## Why

- Unattended trading (cron) cannot wait for a card per order, while a
  profile-wide limit with no card would let a prompt injection trade freely up
  to that limit.
- One card for bounds keeps the user's consent explicit and bounded in
  markets, size, leverage, rate and time, and a revoke ends it at once.
- Bounds are checked against the venue as it stands, not a running total
  Hermes keeps, so fills, liquidations and trades from other clients are all
  counted.
- A scheduled run has no one watching it, and the model that runs it reads
  outside text. A mandate alone would let it place any order that fits, so what
  it may send is fixed by the gate, which no model runs.

## Do not

- Let a mandate approve another mandate, or widen one without its card.
- Cover spot or withdrawals with a mandate: their loss is not bounded by
  position value.
- Count exposure from Hermes' own ledger instead of the account read at
  submit, or value an order below the market's price now.
- Decide what is in force from the event log: only the MAC'd head does.
- Remove the 30-day ceiling: a forgotten mandate should lapse on its own.
- Let another scheduled job trade inside a mandate: the strategy gate's list
  is the only thing a scheduled run sends.
