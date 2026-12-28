#!/bin/sh
# Puts the libraries that a page of render-film may load (terminal/job-shell) where the sandboxed shell reads them.
#
# A maintainer's step, once a machine and again after a new version here: hermes/engines/page-libraries/install.sh
# npm checks each package against the lockfile and runs none of its scripts. HERMES_LOCAL moves the root, as it does for
# every engine.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
to="${HERMES_LOCAL:-$HOME/.hermes/local}/page-libraries"
mkdir -p "$to"
cp "$here/package.json" "$here/package-lock.json" "$to/"
npm ci --prefix "$to" --ignore-scripts --no-audit --no-fund
