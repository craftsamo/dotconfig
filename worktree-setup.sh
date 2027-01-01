#!/usr/bin/env bash
#
# Give a task worktree of this repo the untracked piece its tests need:
# opencode/node_modules, as a link to the copy of the checkout the worktree
# belongs to. The suites of OpenCode's custom tools skip without it.
#
#   ./worktree-setup.sh
#
# Tests that read the private overlay need nothing from here: they take the
# checkout that HERMES_PRIVATE_ROOT names (hermes/README.md "Commands").
#
# It writes only inside this worktree, refuses to run anywhere else, never
# overwrites a real folder, and is idempotent. HOME, ~/.hermes and the checkout
# itself are never touched.

set -euo pipefail

WT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
MODULES=opencode/node_modules

case "${1:-}" in
  "") ;;
  --help | -h)
    echo "Usage: ./worktree-setup.sh    link $MODULES to the copy of the checkout this worktree belongs to"
    exit 0
    ;;
  *)
    echo "unknown option: $1 (see --help)" >&2
    exit 2
    ;;
esac

CHECKOUT="$(cd "$(dirname "$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)")" && pwd -P)"
if [ "$WT" = "$CHECKOUT" ]; then
  echo "ERROR: $WT is a checkout of its own, not a worktree of one." >&2
  echo "       Install what it lacks: npm install --prefix \"$WT/opencode\"" >&2
  exit 1
fi

if [ -d "$WT/$MODULES" ] && [ ! -L "$WT/$MODULES" ]; then
  echo "ok: $MODULES is installed in this worktree"
  exit 0
fi
if [ ! -d "$CHECKOUT/$MODULES" ]; then
  echo "ERROR: no $MODULES in $CHECKOUT (run ./install.sh --deps there)" >&2
  exit 1
fi
ln -sfn "$CHECKOUT/$MODULES" "$WT/$MODULES"
echo "ok: $MODULES -> $CHECKOUT/$MODULES"
if ! cmp -s "$CHECKOUT/opencode/package.json" "$WT/opencode/package.json"; then
  echo "WARN: opencode/package.json differs from that checkout's. Replace the link:" >&2
  echo "      rm \"$WT/$MODULES\" && npm install --prefix \"$WT/opencode\"" >&2
fi
