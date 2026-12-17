#!/bin/sh
# Run the Cloudflare Tunnel connector in the foreground (the LaunchAgent
# local.hermes.cloudflared.tunnel keeps it alive). The tunnel is managed in the
# Cloudflare dashboard: which public hostname reaches which local port is set
# there (or through the Assistant's cloudflare_tunnel_route_* tools), never here,
# so this script and the plist name no hostname.
#
# The connector's token is the keystow item
# hermes/cloudflare-access/CLOUDFLARE_TUNNEL_TOKEN. keystow reads it at start and
# puts it in cloudflared's environment as TUNNEL_TOKEN, the variable cloudflared
# documents; it never enters this shell or a command line.
# The keystow CLI is $KEYSTOW_CLI when that is set and not empty (and then
# nothing else), else `keystow` on PATH, else Homebrew's.
# Updates are left to Homebrew (--no-autoupdate): a self-restarting binary
# under launchd would race its supervisor.
# Exit status 78 (configuration): the keystow CLI or cloudflared is missing, or
# the item is missing or its fields cannot be read (`keystow show` prints
# fields, never the value). Otherwise the status of keystow, which is 125 when
# it then cannot read the value and starts nothing, or of cloudflared.
set -eu

ITEM=hermes/cloudflare-access/CLOUDFLARE_TUNNEL_TOKEN

if [ -n "${KEYSTOW_CLI:-}" ]; then
  KEYSTOW=$KEYSTOW_CLI
else
  KEYSTOW=$(command -v keystow 2>/dev/null || true)
  if [ -z "$KEYSTOW" ]; then
    for candidate in /opt/homebrew/bin/keystow /usr/local/bin/keystow; do
      if [ -x "$candidate" ]; then
        KEYSTOW=$candidate
        break
      fi
    done
  fi
fi
[ -f "$KEYSTOW" ] && [ -x "$KEYSTOW" ] || { echo "cloudflared-run: the keystow CLI is missing (${KEYSTOW:-not found})" >&2; exit 78; }
command -v cloudflared >/dev/null 2>&1 || { echo "cloudflared-run: cloudflared not on PATH (brew install cloudflared)" >&2; exit 78; }

STATUS=0
"$KEYSTOW" show "$ITEM" >/dev/null 2>&1 || STATUS=$?
case "$STATUS" in
  0) ;;
  4)
    echo "cloudflared-run: no CLOUDFLARE_TUNNEL_TOKEN in keystow; store the dashboard tunnel's token with:" >&2
    echo "  keystow set $ITEM type=token --exposure explicit" >&2
    exit 78
    ;;
  *)
    echo "cloudflared-run: $ITEM could not be read (keystow status $STATUS)" >&2
    exit 78
    ;;
esac

exec "$KEYSTOW" run "TUNNEL_TOKEN=$ITEM" -- cloudflared tunnel --no-autoupdate run
