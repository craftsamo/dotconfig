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
#      (TELEGRAM_*) parked there are the ASSISTANT's, the only bot profile:
#      assistant gets them, minus DISCORD_* (no profile receives the Discord
#      bot names); every other profile drops all messaging names
#   3. `hermes-<profile>/`  — the assistant's own TELEGRAM_BOT_TOKEN etc. (the
#      folder may not exist for other profiles; that is fine). Only the
#      assistant runs a bot (Telegram): messaging names left in another
#      profile's folder are dropped, and DISCORD_* in the assistant's.
# Sub-folders are never read: the access plugins' account credentials live
# there and must not reach every profile.
#
# assistant only: TELEGRAM_CRON_THREAD_ID and TELEGRAM_HOME_CHANNEL_THREAD_ID
# are derived from the persisted Inbox topic id in the assistant config so bare
# `deliver: telegram` cron jobs and webhook routes land in the Inbox topic. A
# missing id yields the literal `disabled` for cron, which fails fast instead
# of misrouting, and no home thread at all.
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
#     A bot adapter that found no token when the gateway started is not started
#     later, so that case still takes a gateway restart.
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
# the root profile, so a profile kept in the private overlay needs no name
# here; it matters only where the profile's config enables the a2a platform.
case "$PROFILE" in
  assistant|default) ;;
  *) echo "A2A_ALLOWED_USERS=ip:127.0.0.1" ;;
esac

if [ "$PROFILE" = "assistant" ]; then
  ASSISTANT_CONFIG="$HOME/.hermes/profiles/assistant/config.yaml"
  INBOX_THREAD_ID=""
  if [ -f "$ASSISTANT_CONFIG" ]; then
    INBOX_THREAD_ID="$({
      awk '
        /^[[:space:]]*- name: Inbox[[:space:]]*$/ { inbox = 1; next }
        inbox && /^[[:space:]]+thread_id:/ { print $2; exit }
        inbox && /^[[:space:]]*- name:/ { exit }
      ' "$ASSISTANT_CONFIG"
    } || true)"
  fi
  case "${INBOX_THREAD_ID:-}" in
    ''|*[!0-9]*) echo "TELEGRAM_CRON_THREAD_ID=disabled" ;;
    *)
      echo "TELEGRAM_CRON_THREAD_ID=$INBOX_THREAD_ID"
      # The home channel itself is the Inbox topic, so every bare `telegram`
      # delivery that resolves through it — a webhook route's, a restart
      # notice — lands there too, not in the chat's root (the lobby in topic
      # mode, where the person cannot reply).
      echo "TELEGRAM_HOME_CHANNEL_THREAD_ID=$INBOX_THREAD_ID"
      ;;
  esac
fi

exit 0
