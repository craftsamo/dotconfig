#!/bin/sh
# pending-writes — reports the skill writes and memory changes that wait for the person's
# answer, and the memory files that are nearly full.
#
# A no_agent job, so what the script prints is the alert and silence means nothing waits. It
# covers every profile of the Hermes root its $HERMES_HOME belongs to.
# Contract: docs/ops/skills.md "Skills" and docs/ops/memory.md "The alert".

set -u

# The job directory is a link into the checkout, so the real path is taken before going up.
here=$(cd "$(dirname "$0")" && pwd -P) || exit 1
repo="$here/../../../../.."
exec "$repo/bin/hermes-python" "$repo/hermes/scripts/pending-writes.py"
