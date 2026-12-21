#!/bin/sh
# x-ranking-watch — the weekly gate of Marketer's X ranking technic.
#
# A cron script for a job WITH an agent: prints {"wakeAgent": false} when the published defaults match the
# baseline or the diff equals the one last reported, otherwise a report Marketer turns into what changed,
# what it means for its X advice and a request for Engineer to update the technic and its baseline.
# The job lives in the private overlay, since its delivery names a chat; its run.sh execs this script where
# the installer copied it. Contract: docs/x-tools.md "Ranking watch".

set -u

engine="$HOME/.config/hermes/scripts/x-ranking-watch.py"

if [ ! -f "$engine" ]; then
  echo "x-ranking-watch: $engine is missing (run install.sh)" >&2
  exit 1
fi

exec "$HOME/.config/bin/hermes-python" "$engine" check "$@"
