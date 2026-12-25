#!/bin/sh
# staging-root.sh — install the agent team into a staging Hermes root and run a second gateway on it.
#
#   staging-root.sh install [--dry-run]   build the staging root from this tree (and the overlay's)
#   staging-root.sh start                 load the staging LaunchAgent; succeeds once its gateway runs
#   staging-root.sh stop                  unload it; returns once launchd has let it go
#   staging-root.sh status                the job, the gateway's own state files and the Webapp port
#   staging-root.sh uninstall             unload it and remove its plist; the homes stay
#
# Design: hermes/agents/build.md "The staging root". The root is a Hermes root of its own, so the
# live one is never read as a template and never written: no path below names ~/.hermes except to
# refuse or report it. What `install` makes, all under STAGING_HOME:
#
#   config.yaml        the root's, written only when absent (Hermes rewrites it on load). It holds
#                      the root example's model chain, the Webapp on loopback at STAGING_PORT with
#                      STAGING_PUBLIC_URL, `gateway.multiplex_profiles` so the named homes are
#                      served, webhook and A2A off, the Kanban dispatcher off (`kanban.
#                      dispatch_in_gateway`), the built-in cron provider named, and a neutral
#                      conversation toolset. The gateway runs sessions-only, which starts no
#                      platform and no ticker anyway; these keys keep a later full gateway on this
#                      home from starting them.
#   plugins/           a real directory of links to this tree's plugins and the overlay's, in the
#                      layout ../install.sh gives ~/.hermes/plugins (groups are real directories,
#                      `_shared` code and flat plugins are linked whole; a group holds a link per
#                      plugin and per `_` code directory, and a data directory of the overlay at a
#                      plugin's slot, such as the registry's peer checks, is never linked). Beside the
#                      links stand the pinned third-party packages (scripts/external-plugins.json and the overlay's
#                      own manifest) that any agent's seeded configuration enables or names as a model
#                      provider: real directories,
#                      installed before the non-default profiles are seeded (the root's own config.yaml
#                      is already written, and enables none of them) by the live checkout's
#                      external-plugins.py with this root as its home (it refuses to run from any
#                      other checkout), never linked from the live root. The installer runs only when
#                      plugins/, plugin-data/ and plugin-data/external-plugins/ are real directories
#                      (never links) and local.json is as below, and only for a package whose tracked
#                      pin equals the live checkout's (the installer installs the live pins; a
#                      differing one is reported, to merge first). Afterwards each package is checked in
#                      place at its pin; an agent whose configuration needs one that is not gets no
#                      new home in this run (an existing home is left as it is), so that a retry can
#                      install it. Every such failure is reported by name, the rest of the install goes
#                      on, and the exit status is 1. Each step of that is checked and the result read
#                      back before the installer runs. Where plugins/ is not a real directory (each
#                      home links it) no agent home is seeded at all.
#   plugin-data/external-plugins/local.json
#                      a link to the overlay's manifest of private pins, where the overlay links it in
#                      the live root; made only when the overlay has one, repointed when a run from
#                      another tree left it pointing elsewhere, removed when the overlay has none, and
#                      refused (nothing installed) when it is a real file.
#   profiles/<agent>/  one home per agent of the merged ownership table except `default` (the root
#                      is `default`): config.yaml (the overlay's real one, else the tree's example,
#                      else a bare one), SOUL.md, scripts/ (copies), skills/ (links), a link to
#                      plugins/, and a profile.yaml from the table (team-profile-meta.py). Every file
#                      Hermes writes is a real file here; nothing it writes lands in a source tree.
#                      cron.d/, webhook.d/ and cron/ are never made.
#   logs/, gateway-locks/   the LaunchAgent's log and the gateway's lock directory.
#
# Besides the root, `install` writes one file: ~/Library/LaunchAgents/ai.hermes.staging.plist, from
# launchd/ai.hermes.staging.plist.tmpl, naming launchd/bin/hermes-gateway-staging in THIS tree. It
# then disables the job, so that it does not start by itself at login; `start` enables it, `stop`
# disables it again. Only the staging label is ever named to launchctl.
#
# Never run against the staging root: the public installer (../../install.sh), cron-sync,
# webhook-sync, the live launcher (launchd/gateway-launchctl.sh), specialist-call's roster, the
# workspace registry's peer checks, a login or pairing of an account, the install of an account sync
# service of a package, a third-party plugin at any commit but its pin.
#
# Environment:
#   STAGING_HOME        the root (default ~/.hermes-staging); refused when it is, contains or lies in
#                       ~/.hermes, ~/.config, the live checkout, this tree's checkout or the overlay
#   STAGING_PUBLIC_URL  the tailnet HTTPS address Tailscale Serve gives the Webapp, e.g.
#                       https://<tailnet name>:9443 (required by install; the registration with the
#                       Portal stays the person's step)
#   STAGING_PORT        the Webapp's loopback port (default 9220)
#   STAGING_PYTHON      the interpreter that runs team-profile-meta.py (default: this checkout's
#                       bin/hermes-python; any Python with Hermes' YAML reader or PyYAML does)
#   HERMES_PRIVATE_ROOT the overlay checkout, as for the validator (source_tree.py)
#   STAGING_PLUGIN_INSTALLER
#                       the installer of third-party packages (default ~/.config/hermes/scripts/
#                       external-plugins.py, the live checkout's; the manifest it installs from is the
#                       external-plugins.json beside it); only the tests set it, to a stand-in
#   STAGING_STOP_WAIT   seconds stop and uninstall wait for launchd to let the job go (default 75)
#   STAGING_START_WAIT  seconds start waits for the gateway's process (default 15)
set -eu
umask 077
# lsof lives in /usr/sbin, which a launchd or cron PATH lacks.
PATH="$PATH:/usr/sbin:/sbin"

LABEL=ai.hermes.staging
LIVE_PORT=9120
DEFAULT_PORT=9220
# The plist's ExitTimeOut (60 s), after which launchd kills the gateway, and margin.
DEFAULT_STOP_WAIT=75
DEFAULT_START_WAIT=15
LIVE_CHECKOUT_REL=ghq/github.com/craftsamo/dotconfig
OVERLAY_REL=ghq/github.com/craftsamo/private-dotconfig
# The pinned installer of the live checkout: it refuses to run from any other (its own check).
LIVE_INSTALLER_REL=.config/hermes/scripts/external-plugins.py
# What every home enables and may use for a conversation; `message_agent` is not a toolset (the
# runtime injects it into a Bot Chat when agent.bot_mode_protocol is on and the root is managed).
CLI_TOOLSETS="clarify memory skills todo"
NL='
'
DRY=0
WARNED=0
# 1 once install_plugins has a real, non-linked $STAGING/plugins: the installer of third-party packages
# is never run without it.
PLUGINS_OK=0
# What install_third_party leaves for the agent loop: lines "<agent> <package>" of each package an
# agent's configuration needs that is not installed at its pin, and 1 when that could not be told.
TP_BLOCKED=
TP_HOLD_ALL=0

die() { printf 'staging-root: %s\n' "$*" >&2; exit 1; }
warn() { printf 'WARN: %s\n' "$*" >&2; WARNED=1; }
say() { printf '%s\n' "$*"; }

usage() {
  sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//' >&2
  exit 2
}

# --- paths ------------------------------------------------------------------------------------

# $1: a value the generated files carry (a plist, a config line); refused when it holds a character
# that could end the quoting they put it in.
require_plain() {
  case "$2" in
    *'|'* | *'&'* | *'<'* | *'>'* | *'"'* | *"'"* | *'$'* | *'`'* | *'\'* | *"$NL"*)
      die "$1 holds a character the generated files cannot carry (| & < > quotes \$ backtick backslash or a newline): $2" ;;
  esac
}

# $1: a path as given; prints it absolute (~ expanded), with no ., .. or // component.
absolute_path() {
  case "$1" in
    '~') ap_path=$HOME ;;
    '~/'*) ap_path="$HOME/${1#'~/'}" ;;
    *) ap_path=$1 ;;
  esac
  case "$ap_path" in
    /*) ;;
    *) die "not an absolute path: $1" ;;
  esac
  case "$ap_path" in
    */./* | */../* | */. | */.. | *//*) die "a path with a ., .. or // component is refused: $1" ;;
  esac
  [ "$ap_path" = / ] || ap_path=${ap_path%/}
  printf '%s\n' "$ap_path"
}

# $1: an absolute path; prints it with every symlink that exists in it resolved. The part that does
# not exist yet is kept as written.
resolve_path() {
  rp_rest=
  rp_dir=$1
  while [ ! -d "$rp_dir" ]; do
    rp_rest="/${rp_dir##*/}$rp_rest"
    rp_dir=${rp_dir%/*}
    [ -n "$rp_dir" ] || rp_dir=/
  done
  rp_dir=$(cd "$rp_dir" && pwd -P)
  [ "$rp_dir" = / ] && rp_dir=
  rp_out="$rp_dir$rp_rest"
  printf '%s\n' "${rp_out:-/}"
}

# $1 lies in $2 (or is it).
inside() {
  [ "$2" = / ] && return 0
  case "$1/" in
    "$2"/*) return 0 ;;
  esac
  return 1
}

setup_paths() {
  [ -n "${HOME:-}" ] || die "HOME is not set"
  SELF_DIR=$(cd "$(dirname "$0")" && pwd -P)
  HERMES_SRC=$(cd "$SELF_DIR/.." && pwd -P)
  REPO_SRC=$(cd "$HERMES_SRC/.." && pwd -P)
  SCRIPTS="$HERMES_SRC/scripts"
  PROGRAM="$HERMES_SRC/launchd/bin/hermes-gateway-staging"
  TEMPLATE="$HERMES_SRC/launchd/$LABEL.plist.tmpl"
  PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
  DOMAIN="gui/$(id -u)"
  PY="${STAGING_PYTHON:-$REPO_SRC/bin/hermes-python}"

  OVERLAY_ROOT=$(absolute_path "${HERMES_PRIVATE_ROOT:-$HOME/$OVERLAY_REL}")
  OVERLAY_HERMES=
  if [ -d "$OVERLAY_ROOT/hermes" ]; then
    OVERLAY_HERMES="$OVERLAY_ROOT/hermes"
  fi

  PORT="${STAGING_PORT:-$DEFAULT_PORT}"
  case "$PORT" in
    '' | *[!0-9]*) die "STAGING_PORT must be a number: $PORT" ;;
  esac
  [ "$PORT" -ge 1024 ] && [ "$PORT" -le 65535 ] || die "STAGING_PORT must be between 1024 and 65535: $PORT"
  [ "$PORT" -ne "$LIVE_PORT" ] || die "STAGING_PORT $PORT is the live Webapp's port"

  STOP_WAIT="${STAGING_STOP_WAIT:-$DEFAULT_STOP_WAIT}"
  START_WAIT="${STAGING_START_WAIT:-$DEFAULT_START_WAIT}"
  case "$STOP_WAIT$START_WAIT" in
    *[!0-9]*) die "STAGING_STOP_WAIT and STAGING_START_WAIT must be whole seconds" ;;
  esac

  STAGING=$(absolute_path "${STAGING_HOME:-$HOME/.hermes-staging}")
  STAGING=$(resolve_path "$STAGING")
  for protected in "$HOME/.hermes" "$HOME/.config" "$HOME/$LIVE_CHECKOUT_REL" "$REPO_SRC" "$OVERLAY_ROOT"; do
    protected=$(resolve_path "$protected")
    if inside "$STAGING" "$protected" || inside "$protected" "$STAGING"; then
      die "STAGING_HOME $STAGING overlaps $protected, which the staging root never uses"
    fi
  done
  require_plain STAGING_HOME "$STAGING"
  require_plain "this checkout's path" "$HERMES_SRC"
}

# --- doing things (every one has a dry-run line) ----------------------------------------------

# $1: a directory this run makes real. A link is not one: files written through it would land elsewhere.
make_dir() {
  if [ -L "$1" ]; then
    warn "$1 is a link, not a directory: not touching it"
    return 1
  fi
  [ -d "$1" ] && return 0
  if [ -e "$1" ]; then
    warn "$1 exists and is not a directory"
    return 1
  fi
  if [ "$DRY" = 1 ]; then
    say "  would create $1/"
  else
    # Checked here: a caller in an `if` or `||` runs without `set -e`, and `say` would hide the failure.
    mkdir -p "$1" || {
      warn "cannot create $1"
      return 1
    }
    say "  created $1/"
  fi
}

# $1 target, $2 dest: dest becomes a link to target; a real file there is never replaced.
link_entry() {
  # A target inside the staging root may be one this dry run only reports.
  if [ ! -e "$1" ] && ! { [ "$DRY" = 1 ] && inside "$1" "$STAGING"; }; then
    warn "missing link target: $1"
    return 0
  fi
  if [ -L "$2" ]; then
    [ "$(readlink "$2")" = "$1" ] && return 0
  elif [ -e "$2" ]; then
    warn "$2 exists and is not a link: not overwriting"
    return 0
  fi
  if [ "$DRY" = 1 ]; then
    say "  would link $2 -> $1"
  else
    ln -sfn "$1" "$2" || {
      warn "cannot link $2 -> $1"
      return 1
    }
    say "  linked $2 -> $1"
  fi
}

# $1 dest; the content on stdin. Written only when dest is absent, never through a link.
write_new() {
  if [ -L "$1" ]; then
    cat >/dev/null
    warn "$1 is a link: not writing through it"
  elif [ -e "$1" ]; then
    cat >/dev/null
    say "  kept $1"
  elif [ "$DRY" = 1 ]; then
    cat >/dev/null
    say "  would write $1"
  else
    wn_tmp=$(mktemp "$1.XXXXXX")
    cat >"$wn_tmp"
    mv "$wn_tmp" "$1"
    say "  wrote $1"
  fi
}

# $1 source file, $2 dest: a copy, kept when dest differs (the repo is the source of scripts/, so a
# differing copy is replaced).
copy_file() {
  if [ -L "$2" ]; then
    warn "$2 is a link: not writing through it"
    return 0
  fi
  if [ -f "$2" ] && cmp -s "$1" "$2"; then
    return 0
  fi
  if [ "$DRY" = 1 ]; then
    say "  would copy $2 (from $1)"
  else
    mkdir -p "$(dirname "$2")"
    cp -p "$1" "$2"
    say "  copied $2 (from $1)"
  fi
}

# $1 directory: a link in it that points into this tree or the overlay and no longer resolves goes.
prune_dangling() {
  [ -d "$1" ] && [ ! -L "$1" ] || return 0
  for pd_entry in "$1"/* "$1"/.[!.]*; do
    [ -L "$pd_entry" ] && [ ! -e "$pd_entry" ] || continue
    case "$(readlink "$pd_entry")" in
      "$REPO_SRC"/* | "$OVERLAY_ROOT"/*) ;;
      *) continue ;;
    esac
    if [ "$DRY" = 1 ]; then
      say "  would prune dangling $pd_entry"
    elif rm "$pd_entry"; then
      say "  pruned dangling $pd_entry"
    else
      warn "cannot remove the dangling link $pd_entry"
      return 1
    fi
  done
}

# $1 dest directory, then source directories: a link in dest to every entry of each source.
link_children() {
  lc_dest=$1
  shift
  for lc_src in "$@"; do
    [ -d "$lc_src" ] || continue
    for lc_child in "$lc_src"/*; do
      [ -e "$lc_child" ] || continue
      case "${lc_child##*/}" in __pycache__) continue ;; esac
      link_entry "$lc_child" "$lc_dest/${lc_child##*/}"
    done
  done
}

# --- the table, through team-profile-meta.py ----------------------------------------------------

# Without HERMES_HOME, as ../install.sh runs its helpers: hermes-python prepares the dependencies of
# whichever data root it finds in the environment and creates that directory, which a dry run of
# this script must not do for the staging root.
team_py() {
  env -u HERMES_HOME "$PY" "$SCRIPTS/team-profile-meta.py" "$@"
}

# --- generated configuration -------------------------------------------------------------------

# $@: top-level keys of the root example; prints each one's block, without comments or blank lines.
example_blocks() {
  awk -v keys="$*" '
    BEGIN { n = split(keys, k, " "); for (i = 1; i <= n; i++) want[k[i]] = 1 }
    /^#/ || /^[ \t]*$/ { next }
    /^[^ \t]/ { key = $0; sub(/:.*/, "", key); keep = (key in want) }
    keep { print }
  ' "$HERMES_SRC/config.example.yaml"
}

# The root example's model chain: the staging root reaches the providers its own login and the keys
# keystow passes allow; a tier it cannot reach is skipped by the runtime like anywhere else.
model_chain() {
  mc_chain=$(example_blocks model fallback_providers)
  case "$mc_chain" in
    model:*) printf '%s\n' "$mc_chain" ;;
    *) die "no model chain in $HERMES_SRC/config.example.yaml" ;;
  esac
}

config_version() {
  example_blocks _config_version
}

cli_list() {
  for cl_name in $CLI_TOOLSETS "$@"; do
    printf '    - %s\n' "$cl_name"
  done
}

# The plugins every home enables: the two support plugins any conversation keeps, and the Hermes
# Mobile connector with its device tools off (agent.disabled_toolsets), as every agent has it.
home_plugins() {
  cat <<EOF
plugins:
  auto_apply: false
  enabled:
    - skill-topology
    - keystow-interactive
    - hermes-mobile-app-connector
EOF
}

# $1 agent: its secrets helper, this tree's own.
home_secrets() {
  cat <<EOF
secrets:
  command:
    enabled: true
    command: '"$HERMES_SRC/scripts/profile-secrets.sh" $1'
    helper_timeout_seconds: 60
EOF
}

home_agent() {
  cat <<EOF
agent:
  bot_mode_protocol: true
  disabled_toolsets:
    - catalog
    - project
    - mobile_device
EOF
}

root_config() {
  model_chain
  printf 'toolsets:\n'
  cli_list | sed 's/^  //'
  home_agent
  cat <<EOF
gateway:
  multiplex_profiles: true
webapp:
  enabled: true
  host: 127.0.0.1
  port: $PORT
  public_url: '$PUBLIC_URL'
platforms:
  webhook:
    enabled: false
  a2a:
    enabled: false
kanban:
  dispatch_in_gateway: false
cron:
  provider: ''
EOF
  home_plugins
  home_secrets default
  printf 'platform_toolsets:\n  cli:\n'
  cli_list no_mcp
  config_version
}

# $1 agent: the bare configuration of an agent the tree has no configuration for.
bare_config() {
  model_chain
  printf 'toolsets:\n'
  cli_list | sed 's/^  //'
  home_agent
  home_plugins
  home_secrets "$1"
  printf 'platform_toolsets:\n  cli:\n'
  cli_list no_mcp
  config_version
}

# $1 an existing configuration: the secrets helper it names, the one path install owns in it, is
# pointed at this tree's. A root installed from a worktree that is gone, or from another tree, then
# reads its secrets again after `install` from the tree in use; every other line stays as Hermes or
# the person left it.
repoint_secrets() {
  [ -f "$1" ] && [ ! -L "$1" ] || return 0
  rs_want="$HERMES_SRC/scripts/profile-secrets.sh"
  grep -q '/scripts/profile-secrets\.sh' "$1" || return 0
  grep '/scripts/profile-secrets\.sh' "$1" | grep -qvF "$rs_want" || return 0
  if [ "$DRY" = 1 ]; then
    say "  would point $1 at $rs_want"
    return 0
  fi
  rs_tmp=$(mktemp "$1.XXXXXX")
  sed -E 's#[^ "'"'"']*/scripts/profile-secrets\.sh#'"$rs_want"'#g' "$1" >"$rs_tmp"
  mv "$rs_tmp" "$1"
  say "  pointed $1 at $rs_want"
}

# $1 source configuration, $2 dest, $3 agent: a copy that names this tree's secrets helper instead of
# the live checkout's, written only when dest is absent. Paths that still reach the live home are said.
copy_config() {
  cc_text=$(sed 's|\$HOME/\.config/hermes/scripts/profile-secrets\.sh|'"$HERMES_SRC"'/scripts/profile-secrets.sh|g' "$1")
  printf '%s\n' "$cc_text" | write_new "$2"
  cc_lines=$(printf '%s\n' "$cc_text" | grep -nE '(~|\$HOME)/\.hermes/|\.config/hermes/' | grep -v '\.hermes/local' | cut -d: -f1 | tr '\n' ' ' || true)
  if [ -n "$cc_lines" ]; then
    warn "$1 (line $cc_lines) names paths of the live home or checkout: edit them in $2 to the staging root"
  fi
}

# --- install -------------------------------------------------------------------------------------

# $1 dest directory (a group), then the same group in each source tree: a link in dest to every plugin (a
# directory holding a plugin.yaml) and code directory (`_`-prefixed, like `_shared`) of each. Any other
# child is data, which the overlay keeps at a plugin's slot (the registry's peer checks, the roster of
# specialist-call): it is never linked, so it cannot replace the public plugin there.
link_group_plugins() {
  lg_dest=$1
  shift
  for lg_src in "$@"; do
    [ -d "$lg_src" ] || continue
    for lg_child in "$lg_src"/*; do
      [ -e "$lg_child" ] || continue
      lg_name=${lg_child##*/}
      case "$lg_name" in __pycache__) continue ;; esac
      if [ -f "$lg_child/plugin.yaml" ] || { [ -d "$lg_child" ] && [ "${lg_name#_}" != "$lg_name" ]; }; then
        link_entry "$lg_child" "$lg_dest/$lg_name"
      fi
    done
  done
}

# $1 a group directory: a link in it to a child of this tree's or the overlay's plugins that is neither
# a plugin nor a code directory (an earlier run linked it) goes; where a tree has a plugin at that slot,
# link_plugin_root has already repointed the link there. A dangling link is prune_dangling's.
prune_nonplugin_links() {
  [ -d "$1" ] && [ ! -L "$1" ] || return 0
  for pn_entry in "$1"/*; do
    [ -L "$pn_entry" ] || continue
    pn_target=$(readlink "$pn_entry")
    case "$pn_target" in
      "$REPO_SRC"/* | "$OVERLAY_ROOT"/*) ;;
      *) continue ;;
    esac
    [ -e "$pn_target" ] || continue
    pn_name=${pn_entry##*/}
    if [ -f "$pn_target/plugin.yaml" ] || [ "${pn_name#_}" != "$pn_name" ]; then
      continue
    fi
    if [ "$DRY" = 1 ]; then
      say "  would remove $pn_entry (a link to data, not a plugin: $pn_target)"
    elif rm "$pn_entry"; then
      say "  removed $pn_entry (a link to data, not a plugin: $pn_target)"
    else
      warn "cannot remove the link $pn_entry"
      return 1
    fi
  done
}

link_plugin_root() {
  [ -d "$1/plugins" ] || return 0
  for lp_entry in "$1/plugins"/*; do
    [ -e "$lp_entry" ] || continue
    lp_name=${lp_entry##*/}
    case "$lp_name" in __pycache__) continue ;; esac
    # A group is a directory of plugins: a real directory here, holding one link per plugin. A plugin
    # (plugin.yaml) and a code directory (`_shared`) are linked whole.
    if [ -d "$lp_entry" ] && [ ! -f "$lp_entry/plugin.yaml" ] && [ "${lp_name#_}" = "$lp_name" ]; then
      make_dir "$STAGING/plugins/$lp_name" || continue
      link_group_plugins "$STAGING/plugins/$lp_name" "$lp_entry"
    else
      link_entry "$lp_entry" "$STAGING/plugins/$lp_name"
    fi
  done
}

install_plugins() {
  say "[plugins]"
  make_dir "$STAGING/plugins" || return 0
  PLUGINS_OK=1
  link_plugin_root "$HERMES_SRC"
  if [ -n "$OVERLAY_HERMES" ]; then
    link_plugin_root "$OVERLAY_HERMES"
  fi
  prune_dangling "$STAGING/plugins"
  # A real directory holding a plugin.yaml is an installed package (a third-party one), not a group
  # of links: it is left alone.
  for ip_group in "$STAGING/plugins"/*; do
    if [ -d "$ip_group" ] && [ ! -L "$ip_group" ] && [ ! -e "$ip_group/plugin.yaml" ]; then
      prune_nonplugin_links "$ip_group"
      prune_dangling "$ip_group"
    fi
  done
}

# $1 a path install_third_party reads or makes: absent, or a real directory (never a link: a prune or a
# link made through one would land elsewhere).
real_dir_or_absent() {
  [ ! -L "$1" ] && { [ ! -e "$1" ] || [ -d "$1" ]; }
}

# Whether the installer of third-party packages may run: $STAGING/plugins is a real directory, the
# parents of the private manifest's link are real or absent, and the link is the overlay's manifest
# ($tp_local, when the overlay has one) or absent (when it has none). The link is made or repointed
# here once the rest holds, and removed when the overlay has no manifest; a real file in its place is
# never touched. On a refusal it warns and returns 1.
# It runs in an `if`, where `set -e` is off: every step's status is checked, and outside a dry run the
# result is read back (third_party_verified) before the installer is trusted with it.
third_party_ready() {
  if [ "$PLUGINS_OK" != 1 ]; then
    warn "$STAGING/plugins is not a real directory (see above): no third-party package is installed"
    return 1
  fi
  if ! real_dir_or_absent "$tp_data" || ! real_dir_or_absent "$tp_dir"; then
    warn "$tp_data or $tp_dir is a link or not a directory: the private manifest is left alone and no third-party package is installed"
    return 1
  fi
  if [ "$tp_have_local" = 1 ]; then
    if [ -L "$tp_link" ] || [ ! -e "$tp_link" ]; then
      # A link here is this root's own, made by a run from another tree: it is repointed like every
      # other link.
      make_dir "$tp_data" || return 1
      make_dir "$tp_dir" || return 1
      link_entry "$tp_local" "$tp_link" || return 1
    else
      warn "$tp_link is not a link to the overlay's manifest $tp_local: no third-party package is installed"
      return 1
    fi
  else
    prune_dangling "$tp_dir" || return 1
    if [ -L "$tp_link" ]; then
      if [ "$DRY" = 1 ]; then
        say "  would remove $tp_link (the overlay has no private manifest)"
      elif rm "$tp_link"; then
        say "  removed $tp_link (the overlay has no private manifest)"
      else
        warn "cannot remove $tp_link"
        return 1
      fi
    elif [ -e "$tp_link" ]; then
      warn "$tp_link is there, but the overlay has no private manifest: no third-party package is installed"
      return 1
    fi
  fi
  [ "$DRY" = 1 ] || third_party_verified
}

# What third_party_ready promises, read back from the disk: the plugins directory and the private
# manifest's directories are real, and local.json is a link to the overlay's manifest (when it has one)
# or absent. On a failure it warns and returns 1.
third_party_verified() {
  if [ -L "$STAGING/plugins" ] || [ ! -d "$STAGING/plugins" ]; then
    warn "$STAGING/plugins is not a real directory: no third-party package is installed"
    return 1
  fi
  if [ "$tp_have_local" = 1 ]; then
    if [ -L "$tp_data" ] || [ ! -d "$tp_data" ] || [ -L "$tp_dir" ] || [ ! -d "$tp_dir" ] ||
      [ ! -L "$tp_link" ] || [ "$(readlink "$tp_link")" != "$tp_local" ]; then
      warn "$tp_link is not a link to the overlay's manifest $tp_local (it could not be made): no third-party package is installed"
      return 1
    fi
  elif [ -L "$tp_link" ] || [ -e "$tp_link" ]; then
    warn "$tp_link is still there, but the overlay has no private manifest: no third-party package is installed"
    return 1
  fi
}

# $1 agent: succeeds, with a warning, when the agent's configuration needs a package (it enables the
# package or names it as a model provider) that is not
# installed at its pin (or that could not be told): it is given no new home in this run, and an
# existing home is left as it is.
agent_blocked() {
  if [ "$TP_HOLD_ALL" = 1 ]; then
    warn "agent $1 is given no home in this run: which third-party packages are installed could not be told (see above)"
    return 0
  fi
  ab_names=
  while read -r ab_agent ab_name; do
    [ "$ab_agent" != "$1" ] || ab_names="$ab_names $ab_name"
  done <<EOF
$TP_BLOCKED
EOF
  [ -n "$ab_names" ] || return 1
  warn "agent $1 is given no new home in this run (an existing home is left as it is): it needs${ab_names}, not installed at its pin"
}

# The pinned third-party packages (scripts/external-plugins.json, and the overlay's own manifest) that
# any agent's seeded configuration enables or names as a model provider, installed as real directories in $STAGING/plugins by the
# live checkout's installer with this root as its home: it refuses to run from anywhere else, and a
# link to the live root's copies would tie this root to the live pins. It installs the live checkout's
# pins (its own manifest) and the overlay's private ones (the link below), checks each package's
# metadata and HEAD itself, so a root already at the pins installs nothing; a package whose tracked pin
# differs from the live one is not installed. The overlay's manifest is linked into this root as the
# overlay links it into the live one, never copied from the live home.
# This runs before install_agent seeds a non-default home, and afterwards each package is checked in
# place: an agent needing one that is not is left without a new home (agent_blocked), so that no home
# enables a package the root lacks.
install_third_party() {
  say "[third-party plugins]"
  TP_BLOCKED=
  TP_HOLD_ALL=0
  tp_data="$STAGING/plugin-data"
  tp_dir="$tp_data/external-plugins"
  tp_link="$tp_dir/local.json"
  tp_local="$OVERLAY_HERMES/external-plugins.json"
  tp_have_local=0
  if [ -n "$OVERLAY_HERMES" ] && [ -f "$tp_local" ]; then
    tp_have_local=1
  fi
  tp_installer="${STAGING_PLUGIN_INSTALLER:-$HOME/$LIVE_INSTALLER_REL}"
  tp_assume=

  if third_party_ready; then
    set -- --plugin-plan "$SCRIPTS/external-plugins.json"
    [ "$tp_have_local" = 0 ] || set -- "$@" --plugin-plan "$tp_local"
    # The live installer reads the manifest beside it.
    if tp_plan=$(team_py "$@" --live-manifest "$(dirname "$tp_installer")/external-plugins.json"); then
      tp_install=
      tp_differs=
      case "$tp_plan" in
        *[!a-z0-9_" $NL"-]*) warn "the enabled third-party packages are not plain plugin names: $tp_plan" ;;
        *)
          while read -r tp_kind tp_name; do
            case "$tp_kind" in
              install) tp_install="$tp_install $tp_name" ;;
              differs) tp_differs="$tp_differs $tp_name" ;;
            esac
          done <<EOF
$tp_plan
EOF
          ;;
      esac
      if [ -n "$tp_differs" ]; then
        warn "staging installs the live checkout's pins, and this tree pins another for:$tp_differs (merge the pin first; not installed)"
      fi
      if [ -z "$tp_install" ]; then
        [ -n "$tp_differs" ] || say "  no agent's configuration needs a pinned package: nothing to install"
      elif [ "$DRY" = 1 ]; then
        say "  would run: $tp_installer --hermes-home $STAGING install${tp_install}"
        tp_assume=$tp_install
      elif [ ! -x "$tp_installer" ]; then
        warn "the pinned installer is not there or not executable: $tp_installer (not installed:${tp_install})"
      else
        say "  $tp_installer --hermes-home $STAGING install${tp_install}"
        tp_rc=0
        # shellcheck disable=SC2086
        "$tp_installer" --hermes-home "$STAGING" install $tp_install || tp_rc=$?
        [ "$tp_rc" = 0 ] || warn "the pinned installer exited $tp_rc for:${tp_install} (its output above says which)"
      fi
    else
      warn "cannot tell which third-party packages to install (see above; the live installer's external-plugins.json must lie beside $tp_installer): none installed"
    fi
  fi

  set -- --plugin-blocked "$SCRIPTS/external-plugins.json"
  [ "$tp_have_local" = 0 ] || set -- "$@" --plugin-blocked "$tp_local"
  set -- "$@" --plugins-home "$STAGING"
  for tp_name in $tp_assume; do
    set -- "$@" --assume "$tp_name"
  done
  TP_BLOCKED=$(team_py "$@") || TP_HOLD_ALL=1
}

# $1 agent
install_agent() {
  ia_agent=$1
  ia_home="$STAGING/profiles/$ia_agent"
  ia_pub="$HERMES_SRC/$TEAM/$ia_agent"
  ia_ov=
  [ -z "$OVERLAY_HERMES" ] || ia_ov="$OVERLAY_HERMES/$TEAM/$ia_agent"
  say "[agent $ia_agent]"
  # Two homes that sign in with the same cookies sign each other out, and the staging agent's relaunch
  # of its browser would stop the live one. An existing home keeps the configuration it was seeded with.
  if [ ! -e "$ia_home/config.yaml" ] && [ -n "$ia_ov" ] && [ -f "$ia_ov/config.yaml" ] &&
    grep -qE '^[[:space:]]+use_real_profile:[[:space:]]*true' "$ia_ov/config.yaml"; then
    warn "$ia_ov/config.yaml names a live browser identity (browser.use_real_profile): $ia_agent gets no staging home"
    return 0
  fi
  make_dir "$ia_home" || return 0

  if [ -n "$ia_ov" ] && [ -f "$ia_ov/config.yaml" ]; then
    copy_config "$ia_ov/config.yaml" "$ia_home/config.yaml" "$ia_agent"
  elif [ -f "$ia_pub/config.example.yaml" ]; then
    copy_config "$ia_pub/config.example.yaml" "$ia_home/config.yaml" "$ia_agent"
  else
    ia_bare=$(bare_config "$ia_agent")
    printf '%s\n' "$ia_bare" | write_new "$ia_home/config.yaml"
  fi
  repoint_secrets "$ia_home/config.yaml"

  if [ -n "$ia_ov" ] && [ -f "$ia_ov/SOUL.md" ]; then
    write_new "$ia_home/SOUL.md" <"$ia_ov/SOUL.md"
  elif [ -f "$ia_pub/SOUL.example.md" ]; then
    write_new "$ia_home/SOUL.md" <"$ia_pub/SOUL.example.md"
  fi

  for ia_src in "$ia_pub" "$ia_ov"; do
    [ -n "$ia_src" ] && [ -d "$ia_src/scripts" ] || continue
    ia_files=$(cd "$ia_src/scripts" && find . -type f ! -path '*/__pycache__/*' | sed 's|^\./||' | sort)
    while IFS= read -r ia_rel; do
      [ -n "$ia_rel" ] || continue
      copy_file "$ia_src/scripts/$ia_rel" "$ia_home/scripts/$ia_rel"
    done <<EOF
$ia_files
EOF
  done

  if [ -d "$ia_pub/skills" ] || { [ -n "$ia_ov" ] && [ -d "$ia_ov/skills" ]; } || [ -d "$ia_home/skills" ]; then
    if make_dir "$ia_home/skills"; then
      link_children "$ia_home/skills" "$ia_pub/skills" "${ia_ov:+$ia_ov/skills}"
      prune_dangling "$ia_home/skills"
    fi
  fi

  link_entry "$STAGING/plugins" "$ia_home/plugins"
  if [ -f "$HERMES_SRC/.no-bundled-skills" ]; then
    link_entry "$HERMES_SRC/.no-bundled-skills" "$ia_home/.no-bundled-skills"
  fi
}

render_plist() {
  sed -e "s|__PROGRAM__|$PROGRAM|g" -e "s|__STAGING_HOME__|$STAGING|g" "$TEMPLATE"
}

install_plist() {
  say "[launchagent]"
  ip_rendered=$(render_plist)
  if [ -L "$PLIST" ]; then
    warn "$PLIST is a link: not writing through it"
    return 0
  fi
  if [ "$DRY" = 1 ]; then
    say "  would write $PLIST (label $LABEL, program $PROGRAM, logs in $STAGING/logs/)"
    say "  would disable $DOMAIN/$LABEL (start enables it)"
    return 0
  fi
  mkdir -p "$(dirname "$PLIST")"
  if [ -f "$PLIST" ] && [ "$(cat "$PLIST")" = "$ip_rendered" ]; then
    say "  kept $PLIST"
  else
    ip_tmp=$(mktemp "$PLIST.XXXXXX")
    printf '%s\n' "$ip_rendered" >"$ip_tmp"
    chmod 644 "$ip_tmp"
    mv "$ip_tmp" "$PLIST"
    say "  wrote $PLIST"
    if is_loaded; then
      say "  the loaded job keeps its old definition until: staging-root.sh stop && staging-root.sh start"
    fi
  fi
  if command -v launchctl >/dev/null 2>&1; then
    launchctl disable "$DOMAIN/$LABEL" || warn "could not disable $DOMAIN/$LABEL"
    say "  disabled $DOMAIN/$LABEL until start"
  fi
}

cmd_install() {
  for arg in "$@"; do
    case "$arg" in
      --dry-run) DRY=1 ;;
      *) usage ;;
    esac
  done
  PUBLIC_URL="${STAGING_PUBLIC_URL:-}"
  [ -n "$PUBLIC_URL" ] || die "STAGING_PUBLIC_URL is required: the tailnet HTTPS address of the Webapp (https://<tailnet name>:9443)"
  case "$PUBLIC_URL" in
    https://*) ;;
    *) die "STAGING_PUBLIC_URL must be an https:// address: $PUBLIC_URL" ;;
  esac
  case "$PUBLIC_URL" in
    *@* | *'?'* | *'#'* | */ | *[[:space:]]*) die "STAGING_PUBLIC_URL must have no credentials, query, fragment, space or trailing slash: $PUBLIC_URL" ;;
  esac
  require_plain STAGING_PUBLIC_URL "$PUBLIC_URL"
  [ -x "$PY" ] || die "no interpreter for team-profile-meta.py: $PY (set STAGING_PYTHON)"
  [ -x "$PROGRAM" ] || die "launcher not found or not executable: $PROGRAM"
  [ -f "$TEMPLATE" ] || die "template not found: $TEMPLATE"
  [ -f "$HERMES_SRC/config.example.yaml" ] || die "root example not found: $HERMES_SRC/config.example.yaml"

  TEAM=$(team_py --tree) || die "cannot read the team tree's name"
  AGENTS=$(team_py --list) || die "cannot read the ownership table (see above)"
  case "$AGENTS" in
    '' | *[!a-z0-9_"$NL"-]*) die "the ownership table's agents are not plain profile names: $AGENTS" ;;
  esac

  if [ "$DRY" = 1 ]; then
    say "staging root $STAGING (dry run: nothing is written)"
  else
    say "staging root $STAGING"
  fi
  say "  from $HERMES_SRC${OVERLAY_HERMES:+ and $OVERLAY_HERMES}"

  say "[root]"
  make_dir "$STAGING" || die "cannot use $STAGING"
  for ir_dir in logs gateway-locks profiles; do
    make_dir "$STAGING/$ir_dir" || die "cannot use $STAGING/$ir_dir"
  done
  ir_root=$(root_config)
  printf '%s\n' "$ir_root" | write_new "$STAGING/config.yaml"
  repoint_secrets "$STAGING/config.yaml"
  if [ -f "$HERMES_SRC/.no-bundled-skills" ]; then
    link_entry "$HERMES_SRC/.no-bundled-skills" "$STAGING/.no-bundled-skills"
  fi

  install_plugins
  install_third_party

  # Every home links $STAGING/plugins: where that is not a real directory (a link would lead into
  # whatever it points at), no home is seeded at all, bare or not.
  ir_agents=
  ir_seed=1
  if [ "$PLUGINS_OK" != 1 ]; then
    ir_seed=0
    warn "$STAGING/plugins is not a real directory: no agent home is seeded in this run (an existing home is left as it is)"
  fi
  for ir_agent in $AGENTS; do
    [ "$ir_seed" = 1 ] || break
    [ "$ir_agent" != default ] || continue
    if agent_blocked "$ir_agent"; then
      continue
    fi
    install_agent "$ir_agent"
    ir_agents="$ir_agents $ir_agent"
  done

  say "[profile.yaml]"
  if [ -z "$ir_agents" ]; then
    say "  no agent home seeded: nothing to write"
  elif [ "$DRY" = 1 ]; then
    team_py --root "$STAGING" --dry-run $ir_agents || warn "profile.yaml was not written for every agent"
  else
    team_py --root "$STAGING" $ir_agents || warn "profile.yaml was not written for every agent"
  fi

  install_plist

  ir_hostport=${PUBLIC_URL#https://}
  case "$ir_hostport" in
    *:*) ir_https_port=${ir_hostport##*:} ;;
    *) ir_https_port=443 ;;
  esac
  say "next (hermes/agents/build.md \"The staging root\"):"
  say "  tailscale serve --bg --https=$ir_https_port http://127.0.0.1:$PORT"
  say "  HERMES_HOME=$STAGING hermes auth add nous"
  say "  HERMES_HOME=$STAGING hermes webapp register --public-url $PUBLIC_URL"
  say "  $REPO_SRC/bin/hermes-python $SCRIPTS/claude-code-suppression.py --root $STAGING --fix"
  say "  $0 start"
  [ "$WARNED" = 0 ] || exit 1
}

# --- the job ---------------------------------------------------------------------------------

is_loaded() {
  launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1
}

need_launchctl() {
  command -v launchctl >/dev/null 2>&1 || die "launchctl not found: the staging gateway runs as a macOS LaunchAgent"
}

# launchd's entry for the job, "<pid or -> <last exit status>"; nothing when it is not loaded.
job_entry() {
  launchctl list | awk -v label="$LABEL" '$3 == label { print $1, $2 }'
}

# Unload the job and return once launchd has let it go. bootout returns while the gateway may still
# be stopping (launchd gives it the plist's ExitTimeOut), and a start in that window would find the
# job loaded and start nothing.
unload_job() {
  launchctl bootout "$DOMAIN/$LABEL"
  uj_waited=0
  while is_loaded; do
    [ "$uj_waited" -lt "$STOP_WAIT" ] ||
      die "$LABEL is still loaded after ${STOP_WAIT}s; staging-root.sh status shows when launchd lets it go"
    sleep 1
    uj_waited=$((uj_waited + 1))
  done
  say "unloaded $LABEL"
}

cmd_start() {
  need_launchctl
  [ -f "$PLIST" ] || die "$PLIST not found: run install first"
  [ -f "$STAGING/config.yaml" ] || die "$STAGING has no config.yaml: run install first"
  cs_was_loaded=1
  if ! is_loaded; then
    cs_was_loaded=
    launchctl enable "$DOMAIN/$LABEL"
    launchctl bootstrap "$DOMAIN" "$PLIST"
  fi
  cs_waited=0
  while :; do
    cs_entry=$(job_entry)
    cs_pid=${cs_entry%% *}
    case "$cs_pid" in
      '' | *[!0-9]*) ;;
      *) break ;;
    esac
    if [ "$cs_waited" -ge "$START_WAIT" ]; then
      [ -n "$cs_entry" ] || die "$LABEL is not loaded after bootstrap; see $STAGING/logs/"
      die "$LABEL is loaded but its gateway is not running (last exit ${cs_entry#* }); see $STAGING/logs/"
    fi
    sleep 1
    cs_waited=$((cs_waited + 1))
  done
  if [ -n "$cs_was_loaded" ]; then
    say "$LABEL is already running (pid $cs_pid)"
  else
    say "started $LABEL (pid $cs_pid, $PLIST); staging-root.sh status shows when the Webapp answers"
  fi
}

cmd_stop() {
  need_launchctl
  if is_loaded; then
    unload_job
  else
    say "$LABEL is not loaded"
  fi
  launchctl disable "$DOMAIN/$LABEL"
}

# $1 a file holding the gateway's pid record (JSON, or a bare number): prints the pid, or nothing.
pid_of() {
  [ -f "$1" ] || return 0
  sed -n -e 's/^[[:space:]]*\([0-9][0-9]*\)[[:space:]]*$/\1/p' \
    -e 's/.*"pid"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p' "$1" | head -n 1
}

cmd_status() {
  say "staging root $STAGING"
  need_launchctl
  st_job=$(job_entry | awk '{ print "pid " $1 ", last exit " $2 }')
  if [ -n "$st_job" ]; then
    say "launchd:   $LABEL loaded ($st_job)"
  elif [ -f "$PLIST" ]; then
    say "launchd:   $LABEL not loaded (plist installed)"
  else
    say "launchd:   $LABEL not installed"
  fi
  st_pid=$(pid_of "$STAGING/gateway.pid")
  st_alive=
  if [ -n "$st_pid" ] && kill -0 "$st_pid" 2>/dev/null; then
    st_alive=1
    say "gateway:   pid $st_pid alive (gateway.pid)"
  elif [ -n "$st_pid" ]; then
    say "gateway:   gateway.pid names $st_pid, which is not running"
  else
    say "gateway:   no gateway.pid"
  fi
  if [ -f "$STAGING/gateway_state.json" ]; then
    st_state=$(sed -n 's/.*"gateway_state"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$STAGING/gateway_state.json" | tail -n 1)
    say "state:     ${st_state:-unreadable} (gateway_state.json)"
  else
    say "state:     no gateway_state.json"
  fi
  if command -v lsof >/dev/null 2>&1; then
    st_owner=$(lsof -nP -iTCP:"$PORT" -sTCP:LISTEN -Fp 2>/dev/null | sed -n 's/^p//p' | head -n 1)
    if [ -z "$st_owner" ]; then
      say "webapp:    nothing listens on port $PORT"
    elif [ "$st_owner" = "$st_pid" ]; then
      say "webapp:    port $PORT is served by the gateway (pid $st_owner)"
    else
      say "webapp:    port $PORT is held by pid $st_owner, not the staging gateway"
    fi
  else
    say "webapp:    lsof not found; port $PORT not checked"
  fi
  [ -n "$st_job" ] && [ -n "$st_alive" ] || exit 3
}

cmd_uninstall() {
  need_launchctl
  if is_loaded; then
    unload_job
  fi
  launchctl enable "$DOMAIN/$LABEL"
  if [ -L "$PLIST" ] || [ -e "$PLIST" ]; then
    rm "$PLIST"
    say "removed $PLIST"
  else
    say "$PLIST is not there"
  fi
  say "the homes stay; to delete the staging root once the switch holds: rm -rf $STAGING"
}

case "${1:-}" in
  install | start | stop | status | uninstall)
    command=$1
    shift
    setup_paths
    "cmd_$command" "$@"
    ;;
  *) usage ;;
esac
