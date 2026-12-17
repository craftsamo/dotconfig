#!/usr/bin/env zsh
# Self-test for the bin/secret-shim launcher: it never starts keystow itself,
# and whoever starts it gets the mise pin, the `opencode serve` guard and the
# exec of the real command.
#
# Needs no keychain, no `secret` library, no real keystow and no network:
# keystow is a stand-in script, and everything lives in one temporary
# directory that a trap removes on EXIT. Every launch runs in a clean
# environment (env -i) with a PATH built from the temporary directories plus
# /usr/bin:/bin, under an alarm, so an endless exec loop fails its case
# instead of hanging. A failed setup stops the run before any launch.
#
#   zsh -f zsh/tests/secret-shim-keystow-selftest.zsh
#   SECRET_SHIM_UNDER_TEST=<worktree>/bin/secret-shim zsh -f ...   (a candidate launcher)
emulate -L zsh
setopt pipefail
SHIM=${SECRET_SHIM_UNDER_TEST:-$HOME/.config/bin/secret-shim}
SHIM=${SHIM:a}
[[ -f $SHIM && -x $SHIM ]] || { print -ru2 -- "launcher under test is not an executable file: $SHIM"; exit 2; }
unset SECRET_STAGE KEYSTOW_VARIANT XDG_DATA_HOME OPENCODE_PASSWORD OPENCODE_SERVER_PASSWORD

typeset -i fails=0 TO=0 RC=0 KN=0
ok()  { print -r -- "ok   - $1"; }
bad() { print -r -- "FAIL - $1"; (( fails++ )); }

TD=$(mktemp -d "${TMPDIR:-/tmp}/shim-test.XXXXXXXX") || exit 2
[[ -n $TD && -d $TD ]] || exit 2
trap 'rm -rf "$TD"' EXIT
TMPPREFIX=$TD/zsh
KLOG=$TD/keystow.log
LIMIT=10

# --- fixtures ---------------------------------------------------------------
# $TD/kbin/keystow   stand-in: logs the command name, exports FAKE_KEYSTOW_SETS,
#                    execs the first command of that name in PATH that is not
#                    a link of keystow's
# $TD/data/keystow/shims/<cmd>   keystow's links (XDG_DATA_HOME=$TD/data)
# $TD/bin/<cmd>      links to the launcher under test
# $TD/real/<cmd>     the real commands
# Any step below that fails stops the run: no launch may fall through to a
# command of the host.
setopt errexit
mkdir -p "$TD/kbin" "$TD/data/keystow/shims" "$TD/bin" "$TD/real" "$TD/lnk" \
  "$TD/fakehome" "$TD/kodd"
cat > "$TD/kbin/keystow" <<'EOF'
#!/bin/zsh -f
# Like keystow, it leaves the caller's variables as they came. zsh holds a
# variable it took from the environment as exported, so what the stand-in
# keeps for itself is named _fk_*: a plain `name` would reach the command.
_fk_name=${0:t}
print -r -- $_fk_name >> $KEYSTOW_LOG
for _fk_kv in ${=FAKE_KEYSTOW_SETS:-}; do
  export "${_fk_kv%%=*}=${_fk_kv#*=}"
done
for _fk_d in ${(s.:.)PATH}; do
  _fk_c=$_fk_d/$_fk_name
  [[ -x $_fk_c && -f $_fk_c && ${_fk_c:A} != ${0:A} ]] || continue
  exec $_fk_c "$@"
done
exit 127
EOF
chmod +x "$TD/kbin/keystow"

cat > "$TD/real.sh" <<'EOF'
#!/bin/sh
echo "REAL ${0##*/} $*"
echo "ARGC=$#"
for a in "$@"; do echo "ARG=<$a>"; done
for v in $SHOW; do
  if [ -n "$(eval "echo \${$v+set}")" ]; then eval "echo \"$v=\$$v\""; else echo "$v=<unset>"; fi
done
exit ${REAL_EXIT:-0}
EOF
cat > "$TD/outer.sh" <<'EOF'
#!/bin/sh
echo "REAL outer $*"
fakecmd inner
exit $?
EOF
chmod +x "$TD/real.sh" "$TD/outer.sh"

# keystow installed under another name (standard layout: data/keystow/shims)
mkdir -p "$TD/kbin2"
cp "$TD/kbin/keystow" "$TD/kbin2/keystow-1.2.3"
ln -s "$TD/kbin2/keystow-1.2.3" "$TD/data/keystow/shims/renamed"
for c in fakecmd opencode outer; do
  ln -s "$TD/kbin/keystow" "$TD/data/keystow/shims/$c"
done
# a link that resolves to keystow in a directory that is not keystow/shims
ln -s "$TD/kbin/keystow" "$TD/kodd/odd"

for c in fakecmd opencode renamed odd; do
  cp "$TD/real.sh" "$TD/real/$c"
done
cp "$TD/outer.sh" "$TD/real/outer"

# fakecmd and opencode go through a link named secret-shim-keystow, as the
# commands do today; the others link to the launcher itself
ln -s "$SHIM" "$TD/lnk/secret-shim-keystow"
for c in fakecmd opencode; do
  ln -s "$TD/lnk/secret-shim-keystow" "$TD/bin/$c"
done
for c in outer renamed odd missing; do
  ln -s "$SHIM" "$TD/bin/$c"
done
# The older store's library, where a launcher that read secrets itself would
# source it (every launch below runs with HOME=$TD/fakehome). It is a trap:
# sourcing it leaves a line in $TD/legacy.log, and its `secret env` would
# hand LEGACY_INJECTED to the command.
mkdir -p "$TD/fakehome/.config/zsh/functions"
cat > "$TD/fakehome/.config/zsh/functions/secret.zsh" <<EOF
print -r -- sourced >> "$TD/legacy.log"
secret() { print -r -- 'export LEGACY_INJECTED=1' }
_secret_resolve_project() { print -r -- legacy }
EOF
# a link to a launcher's link (a bin elsewhere pointing at ~/.config/bin/node)
mkdir -p "$TD/bin2"
ln -s "$TD/bin/fakecmd" "$TD/bin2/fakecmd"
unsetopt errexit

KP="$TD/data/keystow/shims:$TD/bin:$TD/real:/usr/bin:/bin"   # keystow's links first
DP="$TD/bin:$TD/real:/usr/bin:/bin"                          # the launcher first
AP="$TD/real:/usr/bin:/bin"                                  # the launcher not in PATH
BP="$TD/real:$TD/bin:/usr/bin:/bin"                          # the launcher behind the real command
RH=$(setopt no_nomatch; print -r -- ${~:-"~$USERNAME"})      # the user database's home
[[ $OSTYPE == darwin* ]] && RCACHE=$RH/Library/Caches/mise || RCACHE=$RH/.cache/mise

# launch [NAME=value ...] -- command args...
# Runs in a clean environment under an alarm; sets OUT, ERR, RC (the exit
# status), TO (1 when the alarm killed it) and KN (lines in a fresh keystow log).
launch() {
  local -a envs
  while [[ $1 != -- ]]; do envs+=("$1"); shift; done
  shift
  : > "$KLOG"
  /usr/bin/env -i HOME="$TD/fakehome" KEYSTOW_LOG="$KLOG" "${envs[@]}" \
    /usr/bin/perl -e 'alarm shift; exec @ARGV' $LIMIT "$@" >"$TD/out" 2>"$TD/err"
  RC=$?
  TO=0; (( RC == 142 )) && TO=1
  OUT=$(<"$TD/out"); ERR=$(<"$TD/err")
  KN=$(wc -l < "$KLOG")
}
nreal() { print -r -- ${#${(M)${(f)OUT}:#REAL *}}; }
# ck <name> <status of the case's condition>: a timeout always fails
ck() {
  if (( $2 == 0 && TO == 0 )); then
    ok "$1"
  else
    bad "$1"
    (( TO )) && print -r -- "       killed by the alarm (endless loop?)"
    print -r -- "       rc=$RC keystow-runs=$KN"
    print -r -- "       stdout: ${OUT//$'\n'/ | }"
    print -r -- "       stderr: ${ERR//$'\n'/ | }"
  fi
}

# --- 1. keystow first in PATH: it passes the variables, once per command -----
launch PATH=$KP XDG_DATA_HOME=$TD/data SHOW=FROM_K FAKE_KEYSTOW_SETS=FROM_K=1 -- fakecmd a "b c" ""
[[ $(nreal) == 1 && $KN == 1 && $OUT == *'REAL fakecmd a b c '* && $OUT == *'ARGC=3'* \
   && $OUT == *$'ARG=<a>\nARG=<b c>\nARG=<>'* && $OUT == *'FROM_K=1'* ]]
ck "keystow first: keystow runs once, its variables and the arguments reach the real command once" $?
launch PATH=$KP -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 && -z $ERR ]]
ck "keystow first: temporary HOME, no XDG_DATA_HOME: one keystow run" $?
launch PATH=$KP XDG_DATA_HOME=$TD/data -- outer
[[ $(nreal) == 2 && $KN == 2 && $OUT == *'REAL outer'* && $OUT == *'REAL fakecmd inner'* ]]
ck "keystow first: nested launches run keystow once per command" $?
launch PATH=$KP REAL_EXIT=7 -- fakecmd x
[[ $RC == 7 && $(nreal) == 1 && $KN == 1 ]]
ck "keystow first: the real command's exit status comes back" $?
launch PATH=$KP XDG_DATA_HOME=$TD/data SHOW=PATH -- "$TD/bin/fakecmd" x
[[ $RC == 0 && $(nreal) == 1 && $KN == 0 && ${${(f)OUT}[(Ie)PATH=$KP]} != 0 ]]
ck "keystow first: calling the launcher by absolute path never starts keystow, PATH unchanged" $?
launch PATH=$KP XDG_DATA_HOME=$TD/data -- opencode serve
[[ $RC == 1 && $KN == 1 && $(nreal) == 0 && $ERR == *OPENCODE_SERVER_PASSWORD* ]]
ck "keystow first: opencode serve without a password runs keystow once, exits 1, and does not run" $?

# --- 2. the launcher first, or called by path: keystow is never started -------
launch PATH=$DP XDG_DATA_HOME=$TD/data SHOW="FROM_K PATH" FAKE_KEYSTOW_SETS=FROM_K=1 -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 && -z $ERR && $OUT == *'FROM_K=<unset>'* && ${${(f)OUT}[(Ie)PATH=$DP]} != 0 ]]
ck "launcher first: a keystow link under XDG_DATA_HOME is left alone, PATH unchanged, nothing added" $?
launch PATH=$DP -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 && -z $ERR ]]
ck "launcher first: temporary HOME: the command starts silently" $?
launch PATH=$AP XDG_DATA_HOME=$TD/data SHOW="FROM_K PATH" FAKE_KEYSTOW_SETS=FROM_K=1 -- "$TD/bin/fakecmd" x
[[ $(nreal) == 1 && $KN == 0 && $OUT == *'FROM_K=<unset>'* && ${${(f)OUT}[(Ie)PATH=$AP]} != 0 && $OUT != *"$TD/bin"* ]]
ck "absolute path, launcher not in PATH: keystow never runs, PATH unchanged" $?
launch PATH=$BP XDG_DATA_HOME=$TD/data SHOW="FROM_K PATH" FAKE_KEYSTOW_SETS=FROM_K=1 -- "$TD/bin/fakecmd" z
[[ $(nreal) == 1 && $KN == 0 && $OUT == *'FROM_K=<unset>'* && ${${(f)OUT}[(Ie)PATH=$BP]} != 0 ]]
ck "absolute path, launcher behind the real command: keystow never runs, PATH unchanged" $?
launch PATH=$DP XDG_DATA_HOME=$TD/data -- outer
[[ $(nreal) == 2 && $KN == 0 ]]
ck "launcher first: nested launches never start keystow" $?
launch PATH=$DP XDG_DATA_HOME=$TD/data REAL_EXIT=7 -- fakecmd x
[[ $RC == 7 && $(nreal) == 1 ]]
ck "launcher first: the real command's exit status comes back" $?

# --- 3. SECRET_STAGE alone is not a signal ------------------------------------
launch PATH=$DP XDG_DATA_HOME=$TD/data SECRET_STAGE=dev SHOW=SECRET_STAGE -- fakecmd x
[[ -z $ERR && $KN == 0 && $(nreal) == 1 && $OUT == *'SECRET_STAGE=dev' ]]
ck "SECRET_STAGE=dev alone: silent, passed through, no keystow" $?
launch PATH=$KP XDG_DATA_HOME=$TD/data SECRET_STAGE=production -- fakecmd x
[[ -z $ERR && $KN == 1 && $(nreal) == 1 ]]
ck "SECRET_STAGE alone with keystow first: silent" $?

# --- 4. mise pin --------------------------------------------------------------
launch PATH=$KP SHOW="MISE_DATA_DIR MISE_CONFIG_DIR MISE_STATE_DIR MISE_CACHE_DIR" -- fakecmd x
[[ $OUT == *"MISE_DATA_DIR=$RH/.local/share/mise"$'\n'"MISE_CONFIG_DIR=$RH/.config/mise"$'\n'"MISE_STATE_DIR=$RH/.local/state/mise"$'\n'"MISE_CACHE_DIR=$RCACHE" ]]
ck "mise: dirs pinned to the real home under a swapped HOME" $?
launch PATH=$AP SHOW=MISE_DATA_DIR -- "$TD/bin/fakecmd" x
[[ $OUT == *"MISE_DATA_DIR=$RH/.local/share/mise" && $KN == 0 && $(nreal) == 1 ]]
ck "mise: dirs pinned on the absolute-path route" $?
launch PATH=$KP MISE_DATA_DIR=/inherited SHOW="MISE_DATA_DIR MISE_CONFIG_DIR" -- fakecmd x
[[ $OUT == *$'MISE_DATA_DIR=/inherited\n'"MISE_CONFIG_DIR=$RH/.config/mise" ]]
ck "mise: an inherited directory wins, the others are still pinned" $?

# --- 5. serve guard -----------------------------------------------------------
launch PATH=$DP XDG_DATA_HOME=$TD/data -- opencode serve
[[ $RC == 1 && $ERR == *"keystow set opencode/OPENCODE_SERVER_PASSWORD"* && $(nreal) == 0 && $KN == 0 ]]
ck "guard: opencode serve without a password exits 1, names the item to store, and does not run" $?
launch PATH=$AP -- "$TD/bin/opencode" serve
[[ $RC == 1 && $ERR == *OPENCODE_SERVER_PASSWORD* && $(nreal) == 0 ]]
ck "guard: absolute-path opencode serve without a password exits 1 and does not run" $?
launch PATH=$KP FAKE_KEYSTOW_SETS=OPENCODE_SERVER_PASSWORD=x -- opencode serve
[[ $RC == 0 && $(nreal) == 1 && $KN == 1 ]]
ck "guard: opencode serve runs when keystow supplied the password" $?
launch PATH=$DP OPENCODE_SERVER_PASSWORD=x -- opencode serve
[[ $RC == 0 && $(nreal) == 1 ]]
ck "guard: opencode serve accepts OPENCODE_SERVER_PASSWORD" $?
launch PATH=$DP OPENCODE_PASSWORD=x -- opencode serve
[[ $RC == 0 && $(nreal) == 1 ]]
ck "guard: opencode serve accepts OPENCODE_PASSWORD" $?
launch PATH=$DP -- opencode tui
[[ $RC == 0 && $(nreal) == 1 && $OUT == *'REAL opencode tui'* ]]
ck "guard: opencode without serve needs no password" $?

# --- 6. finding the real command -----------------------------------------------
launch PATH=$KP XDG_DATA_HOME=$TD/data -- renamed x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "lookup: keystow renamed under keystow/shims: skipped, one run each" $?
launch PATH=$KP -- renamed x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "lookup: renamed keystow, temporary HOME: link recognised by its directory" $?
launch PATH="$TD/kodd:$DP" -- odd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "lookup: a link resolving to keystow outside keystow/shims is skipped" $?
launch PATH="$TD/bin2:$TD/real:/usr/bin:/bin" -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 ]]
ck "lookup: the launcher's own alias link is skipped" $?
launch PATH=$DP -- missing x
[[ $RC == 127 && $ERR == *"real 'missing' not found"* && $KN == 0 ]]
ck "exec: 127 when no real command of that name exists" $?

# --- 7. the caller's variables ---------------------------------------------------
# zsh holds a variable it took from the environment as exported. A launcher
# that kept its own state under one of these names would hand that to the
# command in place of the caller's value, or drop the variable where it
# unsets its own.
typeset -a cvars cenvs cwant
cvars=(name mode self real c h lib base _p _t _i _mark _first _data _stage)
for cv in $cvars; do cenvs+=("$cv=caller-$cv"); cwant+=("$cv=caller-$cv"); done
launch PATH=$KP XDG_DATA_HOME=$TD/data "${cenvs[@]}" SHOW="$cvars" -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, with keystow first in PATH" $?
launch PATH=$DP XDG_DATA_HOME=$TD/data "${cenvs[@]}" SHOW="$cvars" -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, with the launcher first" $?
launch PATH=$AP "${cenvs[@]}" SHOW="$cvars" -- "$TD/bin/fakecmd" x
[[ $(nreal) == 1 && $KN == 0 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, on the absolute-path route" $?

# --- 8. the older store -----------------------------------------------------------
if [[ ! -e $TD/legacy.log ]]; then
  ok "no launch above read the older store's library"
else
  bad "no launch above read the older store's library"
fi

print ''
if (( fails == 0 )); then
  print -r -- "ALL TESTS PASSED"
else
  print -r -- "$fails TEST(S) FAILED"
fi
exit $fails
