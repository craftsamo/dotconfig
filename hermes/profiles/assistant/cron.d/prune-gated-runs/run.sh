#!/bin/sh
# prune-gated-runs — deletes the empty sessions that gated cron fires leave behind.
#
# A fire whose script answers {"wakeAgent": false}, or a monitor tick with nothing new, never
# wakes the model, yet Hermes keeps an ended session for it (end reason cron_suppressed, no
# messages), and the Hermes app lists each one among its routine runs. This no_agent job deletes
# those rows with Hermes' own `sessions prune`, which the live gateway carries out and which drops
# each fire's retry receipt with its row. Silent when it works; a failure exits nonzero, which
# Hermes turns into a failure notice. Contract: docs/ops/cron.md "Gated runs".

set -u

# The checkout's own launcher, as the gateway's launcher runs it: `hermes` on PATH is keystow's
# link, and a prune needs no key.
hermes="${HERMES_AGENT_DIR:-$HOME/ghq/github.com/NousResearch/hermes-agent}/.hermes/bin/hermes"

if [ ! -x "$hermes" ]; then
  echo "prune-gated-runs: no Hermes launcher at $hermes" >&2
  exit 1
fi

# The store is the one of the profile in $HERMES_HOME (the cron wrapper's). Only ended rows match;
# the two minutes leave a fire that is still settling to the next pass.
if ! out=$("$hermes" sessions prune --source cron --end-reason cron_suppressed --max-messages 0 \
  --older-than 2m --yes 2>&1); then
  echo "prune-gated-runs: hermes sessions prune failed" >&2
  printf '%s\n' "$out" | tail -n 5 >&2
  exit 1
fi
