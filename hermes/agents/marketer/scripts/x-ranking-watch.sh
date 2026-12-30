#!/bin/sh
# x-ranking-watch — the weekly gate of Marketer's X ranking watch.
#
# A cron script for a job WITH an agent: prints {"wakeAgent": false} while the published defaults are as it saw
# them last, otherwise a report of what changed since, which Marketer turns into what it means for a post.
# A job's run.sh execs this script where the installer copied it. Contract: docs/x-tools.md "Ranking watch".

set -u

engine="$HOME/.config/hermes/scripts/x-ranking-watch.py"

if [ ! -f "$engine" ]; then
  echo "x-ranking-watch: $engine is missing (run install.sh)" >&2
  exit 1
fi

exec "$HOME/.config/bin/hermes-python" "$engine" check "$@"
