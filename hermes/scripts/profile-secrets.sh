#!/bin/sh
# profile-secrets.sh <profile> — Hermes `secrets.command` helper.
#
# Emits KEY=VALUE lines (dotenv shape) for one profile's secret scope. Under
# `gateway.multiplex_profiles: true` a profile's scope is its `.env` plus its
# external secret sources ONLY — scoped reads never fall back to the process
# environment — so this helper is how every served profile gets its keys from
# the macOS Keychain (repo policy: no `.env` files, Keychain via keystow).
#
# The items come from keystow-env.sh, which names the folders and starts
# keystow (later lines win in Hermes' dotenv map):
#   1. `global/`            — shared web-search / tool keys. Passed whole to
#      every profile, so a messaging name kept there would reach all of them.
#   2. `hermes/`            — shared model/provider keys. The messaging names
#      (TELEGRAM_*, DISCORD_*) are dropped: no profile runs a bot.
#   3. `hermes-<profile>/`  — the profile's own keys (the folder may not exist;
#      that is fine). Messaging names left there are dropped too.
# Sub-folders are never read: the access plugins' account credentials live
# there and must not reach every profile. The one exception: the profiles that
# have the Cloudflare tools also get the token and account id pairs of
# `hermes/cloudflare-tools/` (and not the unlabeled pair of the folders above).
#
# Notes:
#   - Each value is one line that both Hermes dotenv readers return unchanged:
#     the older strips one pair of quotes and decodes nothing, the newer
#     (python-dotenv) decodes backslash escapes inside quotes. So KEY='value'
#     where the value holds no single quote and no backslash, KEY="value"
#     where it holds a single quote but no double quote or backslash, and
#     unquoted KEY=value for the rest when it reads back the same. A value
#     that holds a newline, or that no form carries (keystow-env.sh lists the
#     rules), is skipped with a line on stderr that never holds it.
#   - A failed read fails the helper (non-zero exit, nothing printed): Hermes
#     rejects a failed result. A served profile is read again at its next
#     hydration, where an empty success would have been kept for the process.
#     A platform adapter that found no token when the gateway started is not
#     started later, so that case still takes a gateway restart.
#   - Must be fast and non-interactive (Hermes kills the helper after
#     `secrets.command.helper_timeout_seconds`): one `keystow ls` per folder and
#     one `keystow run` for all values, so configs set the timeout to 60.
#   - stderr is discarded by Hermes on purpose; keep diagnostics off stdout.
set -u

PROFILE="${1:-}"

[ -n "$PROFILE" ] || exit 1

"$(dirname "$0")/keystow-env.sh" dotenv profile "$PROFILE" || exit "$?"

# A2A-serving profiles: the gateway authz gate reads A2A_ALLOWED_USERS from
# the profile scope, and a localhost peer (no bearer token configured)
# authenticates as the identity `ip:127.0.0.1`. Without this line every
# inbound peer call is dropped as "Unauthorized user: ip:127.0.0.1 on a2a".
# Every worker gets it, by not being the Assistant (which serves no A2A) or
# the root profile, so a profile that an overlay adds needs no name
# here; it matters only where the profile's config enables the a2a platform.
case "$PROFILE" in
  assistant|default) ;;
  *) echo "A2A_ALLOWED_USERS=ip:127.0.0.1" ;;
esac

exit 0
