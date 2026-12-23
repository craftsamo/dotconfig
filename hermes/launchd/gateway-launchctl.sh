#!/bin/sh
# Install / restart / stop / start / uninstall the Hermes multiplex gateway LaunchAgent on THIS host.
#
# Run on the GATEWAY HOST ONLY — one gateway serves the Webapp, the webhook and
# A2A listeners, so don't load this where another machine already runs it.
#
# `install` renders the template (substituting __HOME__ -> $HOME, since launchd
# can't expand ~) into ~/Library/LaunchAgents/ and loads it. The rendered plist
# is host-local and never committed; only the template lives in git. When the
# job is already loaded and the rendered plist is unchanged, install restarts
# the gateway gracefully instead of reloading it.
#
# `restart` sends SIGUSR1, the gateway's own planned restart (what `/restart`
# and `hermes update` use): it waits for running turns to finish, with no cap
# (agent.restart_after_turn_timeout only logs a warning), drains what is left,
# marks it to resume, exits 75, and KeepAlive relaunches it. The launcher waits
# up to RESTART_WAIT, reporting what the gateway is waiting on, and never forces
# the stop: unloading the job or `launchctl kickstart -k` delivers SIGTERM, which
# Hermes treats as an unplanned kill — turns are not resumed and replies still
# being sent are left for the next boot.
#
# `stop` lets running turns finish as `restart` does, but the gateway then stays down,
# across a login too, until `start`. It first writes a hold file,
# ~/.local/state/hermes/<label>.hold (outside ~/.hermes, so that restoring a copy of the
# Hermes home does not lift it), which the job's program checks first: with the hold there
# the relaunch after exit 75 ends with 0 and KeepAlive leaves the job down. `stop` refuses
# a program without that check; `install` and `restart` refuse while the hold exists. A
# gateway still starting is signalled only once it serves: before it has installed its
# handler, SIGUSR1 ends it at once.
#
# GATEWAY_LABEL=ai.hermes.staging points `stop`, `start` and `status` at the staging
# root's job. It exists to rehearse the stop there and goes with that root (#917).
#
# Older agents (ai.hermes.keychain-multiplex, local.hermes.gateway.multiplex,
# local.hermes.gateway.assistant)
# are unloaded and removed on install so two gateways never compete for the
# same listeners.
set -e

LIVE_LABEL=ai.hermes.multiplex
STAGING_LABEL=ai.hermes.staging
LABEL="${GATEWAY_LABEL:-$LIVE_LABEL}"
case "$LABEL" in
  "$LIVE_LABEL") ;;
  "$STAGING_LABEL")
    case "${1:-install}" in
      stop | start | status) ;;
      *) echo "GATEWAY_LABEL=$LABEL is for stop, start and status only" >&2; exit 1 ;;
    esac
    ;;
  *) echo "GATEWAY_LABEL must be $LIVE_LABEL or $STAGING_LABEL: $LABEL" >&2; exit 1 ;;
esac
LEGACY_LABELS="ai.hermes.keychain-multiplex local.hermes.gateway.multiplex local.hermes.gateway.assistant"
TMPL="$HOME/.config/hermes/launchd/$LABEL.plist.tmpl"
DEST="$HOME/Library/LaunchAgents/$LABEL.plist"
HOLD_DIR="$HOME/.local/state/hermes"
HOLD="$HOLD_DIR/$LABEL.hold"
# How long the launcher waits for a planned restart. The gateway itself waits for
# in-flight turns with no cap, so this only bounds the launcher: 1800 s for turns
# plus agent.restart_drain_timeout (50 s: the per-user launchd domain clamps
# ExitTimeOut to 60 s and Hermes keeps a 10 s cleanup reserve under it), the 30 s
# ThrottleInterval and margin. Overridable for a quick check
# (RESTART_WAIT=60 … restart); a wait that ends first is the exit-2 report below,
# not a failure.
RESTART_WAIT="${RESTART_WAIT:-1950}"
# How long `stop` waits for launchd's relaunch after the old process has gone (the 30 s
# ThrottleInterval and margin), and how long `start`, or `stop` on a gateway that is still
# starting, waits for a serving gateway.
STOP_SETTLE="${STOP_SETTLE:-45}"
START_WAIT="${START_WAIT:-120}"
if [ "$LABEL" = "$STAGING_LABEL" ]; then
  ROOT="${STAGING_HOME:-$HOME/.hermes-staging}"
  GATEWAY_LOG="$ROOT/logs/gateway.log"
  LAUNCHER_LOG="$ROOT/logs/gateway-staging.log"
  START_COMMAND="GATEWAY_LABEL=$LABEL $0 start"
  INSTALL_COMMAND="scripts/staging-root.sh install"
else
  ROOT="$HOME/.hermes"
  GATEWAY_LOG="${HERMES_HOME:-$HOME/.hermes}/logs/gateway.log"
  LAUNCHER_LOG="$ROOT/logs/gateway-multiplex.log"
  START_COMMAND="$0 start"
  INSTALL_COMMAND="install"
fi

remove_legacy() {
  for legacy in $LEGACY_LABELS; do
    legacy_dest="$HOME/Library/LaunchAgents/$legacy.plist"
    if [ -f "$legacy_dest" ]; then
      launchctl unload -w "$legacy_dest" 2>/dev/null || true
      rm -f "$legacy_dest"
      echo "unloaded + removed legacy $legacy"
    fi
  done
}

# The job's `launchctl list` entry, "<pid or -> <last exit status>", or nothing when it is
# not loaded. Fails when the probe fails, which says nothing about the job.
job_entry() {
  listing=$(launchctl list) || return 1
  printf '%s\n' "$listing" | awk -v label="$LABEL" '$3 == label { print $1, $2 }'
}

probe_failed() {
  echo "ERROR: \`launchctl list\` failed, so the state of $LABEL is unknown; run this again." >&2
  [ ! -f "$HOLD" ] || echo "       The hold is kept." >&2
  exit 1
}

# One probe of a wait, into $entry. A single failure returns 1, to be tried again on the
# next tick; a second in a row ends the command. The wait sets probe_failures=0.
probe_job() {
  if entry=$(job_entry); then
    probe_failures=0
    return 0
  fi
  probe_failures=$((probe_failures + 1))
  [ "$probe_failures" -lt 2 ] || probe_failed
  return 1
}

# The gateway's latest word on what this restart waits for (its "Restart requested"
# and "Restart still waiting" lines, or an older runtime's "Restart deferred" line,
# name the live work): only lines logged since the signal was sent, so an earlier
# restart's wait is never shown as this one's.
restart_progress() {
  [ -r "$GATEWAY_LOG" ] || return 0
  tail -n 2000 "$GATEWAY_LOG" \
    | awk -v since="$1" 'substr($1 " " $2, 1, 19) >= since && /Restart deferred: waiting on|Restart requested; waiting for idle|Restart still waiting after/' \
    | tail -n 1 | sed -E 's/^.*(Restart deferred: |Waiting on: |\(warn after [0-9]+s\): )//' | cut -c1-200
}

# Every 30 s of a wait ($1 seconds so far, $2 when the signal was sent): what it waits on.
report_progress() {
  [ $(($1 % 30)) -eq 0 ] || return 0
  progress=$(restart_progress "$2")
  echo "  ${1}s: ${progress:-waiting for the gateway to stop}"
}

# Returns 1 without touching anything when no gateway is running. Exits 2 when
# the gateway was asked to restart but has not relaunched within RESTART_WAIT:
# it is still the old process, finishing its turns, and nothing here may force
# it (install must not fall through to a reload, which would SIGTERM it).
graceful_restart() {
  entry=$(job_entry) || probe_failed
  old=${entry%% *}
  case "$old" in '' | -) return 1 ;; esac
  echo "restarting $LABEL (pid $old): letting active turns finish, then draining (up to ${RESTART_WAIT}s)..."
  since=$(date '+%Y-%m-%d %H:%M:%S')
  kill -USR1 "$old" || return 1
  waited=0 probe_failures=0
  while [ "$waited" -lt "$RESTART_WAIT" ]; do
    sleep 2
    waited=$((waited + 2))
    if probe_job; then
      new=${entry%% *}
      case "$new" in '' | - | "$old") ;; *)
        echo "restarted $LABEL (pid $new) after ${waited}s"
        return 0 ;;
      esac
    fi
    report_progress "$waited" "$since"
  done
  echo "WARN: $LABEL (pid $old) has not relaunched after ${RESTART_WAIT}s. This is not a failure:" >&2
  echo "      the gateway is still running, the restart is still pending inside it, and it will stop" >&2
  echo "      and relaunch on its own once its turns finish. Leave it, or watch" >&2
  echo "      $GATEWAY_LOG. Do not kill it and do not run install: that drops the turns it is finishing." >&2
  exit 2
}

refuse_while_held() {
  [ -f "$HOLD" ] || return 0
  echo "$LABEL is held down since $(cat "$HOLD"); use: $START_COMMAND" >&2
  exit 1
}

# Without the hold check in the program launchd runs, a stop would end as a restart.
require_guard() {
  [ -f "$DEST" ] || { echo "$LABEL is not installed ($DEST is missing); nothing was stopped" >&2; exit 1; }
  program=$(plutil -extract ProgramArguments.0 raw -o - "$DEST") || program=
  grep -qF ".local/state/hermes/$LABEL.hold" "$program" 2>/dev/null && return 0
  echo "the program $LABEL runs (${program:-unreadable}) does not check the hold file: update the" >&2
  echo "checkout the job runs from first. Nothing was stopped." >&2
  exit 1
}

# An existing hold is kept, so that "held down since" stays the first stop's.
set_hold() {
  [ ! -f "$HOLD" ] || return 0
  mkdir -p "$HOLD_DIR"
  hold_tmp=$(mktemp "$HOLD_DIR/.hold.XXXXXX")
  echo "$(date '+%Y-%m-%d %H:%M:%S') by $(id -un) (gateway-launchctl.sh stop)" > "$hold_tmp"
  mv "$hold_tmp" "$HOLD"
}

# Asks pid $1 to stop as `restart` does and returns once that process is gone. Exits 2
# when it is still there after RESTART_WAIT.
drain_and_wait() {
  echo "stopping $LABEL (pid $1): letting active turns finish, then draining (up to ${RESTART_WAIT}s)..."
  since=$(date '+%Y-%m-%d %H:%M:%S')
  kill -USR1 "$1" 2>/dev/null || true
  waited=0
  while kill -0 "$1" 2>/dev/null; do
    if [ "$waited" -ge "$RESTART_WAIT" ]; then
      echo "WARN: $LABEL (pid $1) has not stopped after ${RESTART_WAIT}s. This is not a failure:" >&2
      echo "      the gateway is still finishing its turns, and the hold is set, so it stays down" >&2
      echo "      when it ends. \`$START_COMMAND\` turns the pending stop into a plain restart. Watch" >&2
      echo "      $GATEWAY_LOG. Do not kill it: that drops the turns it is finishing." >&2
      exit 2
    fi
    sleep 2
    waited=$((waited + 2))
    report_progress "$waited" "$since"
  done
}

# The live process gateway.pid names (a JSON record or a bare number), or nothing.
recorded_pid() {
  [ -f "$ROOT/gateway.pid" ] || return 0
  recorded=$(sed -n -e 's/^[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' \
    -e 's/.*"pid"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p' "$ROOT/gateway.pid" | head -n 1)
  if [ -n "$recorded" ] && kill -0 "$recorded" 2>/dev/null; then echo "$recorded"; fi
}

not_stopped() {
  echo "ERROR: $1." >&2
  echo "       The hold is kept and nothing was killed; see $LAUNCHER_LOG and $GATEWAY_LOG." >&2
  exit 1
}

# $1 says what the stop comes to now that `start` has removed the hold.
hold_lifted() {
  echo "$LABEL: the hold was lifted while stopping, so $1" >&2
  exit 1
}

# One field of gateway_state.json, or nothing while it cannot be read. Parsed rather than
# matched: nested records carry their own "pid".
state_field() {
  field=$(plutil -extract "$1" raw -o - "$ROOT/gateway_state.json" 2>/dev/null) || return 0
  echo "$field"
}

# The gateway_state of pid $1, or nothing while gateway_state.json names another process.
state_of() {
  [ "$(state_field pid)" = "$1" ] || return 0
  state_field gateway_state
}

# Returns once pid $1 can be signalled: gateway_state.json names it with a state other than
# "starting". Returns 1 when the process goes first. Exits 1, signalling nothing, when it is
# still starting after START_WAIT.
wait_until_signallable() {
  waited=0
  while kill -0 "$1" 2>/dev/null; do
    [ -f "$HOLD" ] || hold_lifted "nothing was signalled"
    case "$(state_of "$1")" in '' | starting) ;; *) return 0 ;; esac
    if [ "$waited" -ge "$START_WAIT" ]; then
      echo "ERROR: $LABEL (pid $1) is still starting after ${START_WAIT}s; nothing was signalled." >&2
      echo "       The hold is kept: run stop again, and see $LAUNCHER_LOG and $GATEWAY_LOG." >&2
      exit 1
    fi
    [ "$waited" -ne 0 ] \
      || echo "$LABEL (pid $1) is still starting: signalling once it serves (waiting up to ${START_WAIT}s)..."
    sleep 2
    waited=$((waited + 2))
  done
  return 1
}

# Returns once the job is down for good: no process under launchd or in gateway.pid, and
# the job is unloaded, or parked (last exit 0), or was not relaunched within STOP_SETTLE.
# A short-lived new process is the program ending on the hold; one that outlasts
# STOP_SETTLE got past it.
confirm_down() {
  gone=0 new= new_at=0 probe_failures=0
  while :; do
    [ -f "$HOLD" ] || hold_lifted "this ends as a restart"
    if probe_job; then
      pid=${entry%% *}
      case "$pid" in
        '' | -)
          stray=$(recorded_pid)
          if [ -z "$stray" ]; then
            [ -n "$entry" ] || return 0
            [ "${entry#* }" != 0 ] || return 0
            [ "$gone" -lt "$STOP_SETTLE" ] || return 0
          elif [ "$gone" -ge "$STOP_SETTLE" ]; then
            not_stopped "$ROOT/gateway.pid names pid $stray, which is alive and not run by $LABEL"
          fi
          ;;
        "$new")
          [ $((gone - new_at)) -lt "$STOP_SETTLE" ] \
            || not_stopped "$LABEL is running again (pid $pid): that gateway got past the hold"
          ;;
        *) new=$pid new_at=$gone ;;
      esac
    fi
    sleep 2
    gone=$((gone + 2))
  done
}

# Never more than SIGUSR1: anything harsher would drop running turns.
stop_gateway() {
  require_guard
  set_hold
  entry=$(job_entry) || probe_failed
  old=${entry%% *}
  case "$old" in
    '' | -) was="it was not running" ;;
    *)
      was="pid $old"
      if wait_until_signallable "$old"; then drain_and_wait "$old"; fi
      ;;
  esac
  confirm_down
  echo "stopped $LABEL ($was); it stays down until: $START_COMMAND"
}

kickstart_job() {
  launchctl kickstart "gui/$(id -u)/$LABEL"
}

# Returns once a gateway under the job serves. With $1 set a hold was just lifted, so a job
# then seen parked may have ended on it: it is kickstarted, once.
wait_until_running() {
  waited=0 probe_failures=0 may_kick=$1
  while :; do
    if probe_job; then
      pid=${entry%% *}
      case "$pid" in
        '') ;;
        -)
          # Not on the first look: a process just asked for may not be listed yet.
          if [ -n "$may_kick" ] && [ "$waited" -gt 0 ] && [ ! -f "$HOLD" ]; then
            may_kick=
            kickstart_job
          fi
          ;;
        *)
          # degraded: the gateway serves; only a platform is parked.
          case "$(state_of "$pid")" in
            running) echo "started $LABEL (pid $pid) after ${waited}s"; return 0 ;;
            degraded) echo "started $LABEL (pid $pid) after ${waited}s, degraded: see $GATEWAY_LOG"; return 0 ;;
          esac
          ;;
      esac
    fi
    [ "$waited" -lt "$START_WAIT" ] || break
    sleep 2
    waited=$((waited + 2))
  done
  state=$(state_field gateway_state)
  echo "WARN: $LABEL is still starting after ${START_WAIT}s (gateway_state.json: ${state:-unreadable}). Watch" >&2
  echo "      $GATEWAY_LOG and $LAUNCHER_LOG" >&2
  exit 2
}

start_gateway() {
  # Probed before the hold goes, so that a failed probe leaves it.
  entry=$(job_entry) || probe_failed
  held=
  [ ! -f "$HOLD" ] || held=1
  rm -f "$HOLD"
  pid=${entry%% *}
  case "$pid" in
    '')
      [ -f "$DEST" ] || { echo "$LABEL is not installed; use $INSTALL_COMMAND" >&2; exit 1; }
      launchctl load -w "$DEST"
      ;;
    -) kickstart_job ;;
    *)
      state=$(state_of "$pid")
      if [ -n "$held" ]; then
        case "$state" in
          running | degraded | draining)
            # Still alive after the hold went, so its relaunch will not find one.
            if kill -0 "$pid" 2>/dev/null; then
              echo "$LABEL is running (pid $pid); the pending stop now ends as a restart"
              return 0
            fi
            ;;
        esac
      else
        case "$state" in
          running) echo "$LABEL is running (pid $pid)"; return 0 ;;
          degraded) echo "$LABEL is running (pid $pid), degraded: see $GATEWAY_LOG"; return 0 ;;
        esac
      fi
      ;;
  esac
  wait_until_running "$held"
}

case "${1:-install}" in
  install)
    refuse_while_held
    [ -f "$TMPL" ] || { echo "template not found: $TMPL" >&2; exit 1; }
    mkdir -p "$HOME/Library/LaunchAgents"
    remove_legacy
    rendered=$(mktemp)
    trap 'rm -f "$rendered"' EXIT
    sed "s|__HOME__|$HOME|g" "$TMPL" > "$rendered"
    chmod 644 "$rendered"
    if cmp -s "$rendered" "$DEST" && graceful_restart; then
      exit 0
    fi
    mv "$rendered" "$DEST"
    launchctl unload "$DEST" 2>/dev/null || true
    launchctl load -w "$DEST"
    echo "loaded $LABEL ($DEST)"
    ;;
  restart)
    refuse_while_held
    graceful_restart || { echo "$LABEL is not running; use install" >&2; exit 1; }
    ;;
  stop)
    stop_gateway
    ;;
  start)
    start_gateway
    ;;
  uninstall)
    launchctl unload -w "$DEST" 2>/dev/null || true
    rm -f "$DEST"
    remove_legacy
    echo "unloaded + removed $LABEL"
    [ ! -f "$HOLD" ] || echo "the hold stays ($HOLD); \`$START_COMMAND\` lifts it"
    ;;
  status)
    launchctl list | grep -e "$LABEL" -e ai.hermes.keychain-multiplex -e local.hermes.gateway || echo "$LABEL not loaded"
    [ ! -f "$HOLD" ] || echo "held down since $(cat "$HOLD"); lift it with: $START_COMMAND"
    ;;
  *)
    echo "usage: $0 [install|restart|stop|start|uninstall|status]" >&2
    exit 1
    ;;
esac
