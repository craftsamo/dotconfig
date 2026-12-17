#!/usr/bin/env zsh
# Self-test for the bin/secret-shim launchers: keystow mode, plain mode, and
# what every launch does whatever its mode (the mise pin, the `opencode serve`
# guard, the mode from the link chain, the exec of the real command).
#
# Needs no keychain, no `secret` library, no real keystow and no network:
# keystow is a stand-in script, and everything lives in one temporary
# directory that a trap removes on EXIT. Every launch runs in a clean
# environment (env -i) with a PATH built from the temporary directories plus
# /usr/bin:/bin, under an alarm, so an endless exec loop fails its case
# instead of hanging.
#
#   zsh -f zsh/tests/secret-shim-keystow-selftest.zsh
#   SECRET_SHIM_UNDER_TEST=<worktree>/bin/secret-shim zsh -f ...   (a candidate launcher)
emulate -L zsh
setopt pipefail
SHIM=${SECRET_SHIM_UNDER_TEST:-$HOME/.config/bin/secret-shim}
unset SECRET_STAGE KEYSTOW_VARIANT _SECRET_SHIM_KEYSTOW _SECRET_SHIM_STAGE_SAID XDG_DATA_HOME
unset OPENCODE_PASSWORD OPENCODE_SERVER_PASSWORD

typeset -i fails=0 TO=0 RC=0 KN=0
ok()  { print -r -- "ok   - $1"; }
bad() { print -r -- "FAIL - $1"; (( fails++ )); }

TD=$(mktemp -d)
trap 'rm -rf "$TD"' EXIT
KLOG=$TD/keystow.log
LIMIT=10

# --- fixtures ---------------------------------------------------------------
# $TD/kbin/keystow   stand-in: logs the command name, exports FAKE_KEYSTOW_SETS,
#                    execs the first command of that name in PATH that is not
#                    a link of keystow's
# $TD/data/keystow/shims/<cmd>   keystow's links (XDG_DATA_HOME=$TD/data)
# $TD/bin/<cmd>      the launcher under test, in keystow (or plain) mode
# $TD/real/<cmd>     the real commands
mkdir -p "$TD/kbin" "$TD/data/keystow/shims" "$TD/bin" "$TD/real" "$TD/fakehome" "$TD/emptydata"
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

for c in fakecmd opencode outer plaincmd directcmd; do
  ln -s "$TD/kbin/keystow" "$TD/data/keystow/shims/$c"
done
# keystow installed under another name (standard layout: data/keystow/shims)
mkdir -p "$TD/kbin2"
cp "$TD/kbin/keystow" "$TD/kbin2/keystow-1.2.3"
ln -s "$TD/kbin2/keystow-1.2.3" "$TD/data/keystow/shims/renamed"
for c in fakecmd opencode renamed; do
  cp "$TD/real.sh" "$TD/real/$c"
done
ln -s "${SHIM:h}/secret-shim-keystow" "$TD/bin/renamed"
cp "$TD/outer.sh" "$TD/real/outer"
cp "$TD/real.sh" "$TD/real/plaincmd"
for c in fakecmd opencode outer; do
  ln -s "${SHIM:h}/secret-shim-keystow" "$TD/bin/$c"
done
ln -s "${SHIM:h}/secret-shim-plain" "$TD/bin/plaincmd"
# a command linked to secret-shim itself, not to a mode's launcher
cp "$TD/real.sh" "$TD/real/directcmd"
ln -s "$SHIM" "$TD/bin/directcmd"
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
# a launcher with no real command behind it, and no link of keystow's
ln -s "${SHIM:h}/secret-shim-keystow" "$TD/bin/missing"
# a link to a launcher's link (a bin elsewhere pointing at ~/.config/bin/node)
mkdir -p "$TD/bin2" "$TD/broken"
ln -s "$TD/bin/fakecmd" "$TD/bin2/fakecmd"
printf '#!/bin/sh\nexit 1\n' > "$TD/broken/readlink"
chmod +x "$TD/broken/readlink"

NEWP="$TD/data/keystow/shims:$TD/bin:$TD/real:/usr/bin:/bin"   # new environment
OLDP="$TD/bin:$TD/real:/usr/bin:/bin"                          # old environment
RH=$(setopt no_nomatch; print -r -- ${~:-"~$USERNAME"})        # the user database's home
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
nerrlines() { local -a l; l=("${(@f)ERR}"); [[ -z $ERR ]] && l=(); print -r -- $#l; }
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

# --- 1. new environment ------------------------------------------------------
launch PATH=$NEWP XDG_DATA_HOME=$TD/data SHOW=_SECRET_SHIM_KEYSTOW -- fakecmd a "b c"
[[ $(nreal) == 1 && $KN == 1 && $OUT == *'REAL fakecmd a b c'* && $OUT == *'ARGC=2'* \
   && $OUT == *$'ARG=<a>\nARG=<b c>'* && $OUT == *'_SECRET_SHIM_KEYSTOW=<unset>'* ]]
ck "keystow: new environment runs keystow once and the real command once, arguments intact" $?

# --- 2. old environment ------------------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SHOW="_SECRET_SHIM_KEYSTOW FROM_K" FAKE_KEYSTOW_SETS=FROM_K=1 -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *'_SECRET_SHIM_KEYSTOW=<unset>'* && $OUT == *'FROM_K=1'* ]]
ck "keystow: old environment hands over to keystow once; its variables reach the command" $?

# --- 3. exit status ----------------------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data REAL_EXIT=7 -- fakecmd x
[[ $RC == 7 && $(nreal) == 1 ]]
ck "keystow: the real command's exit status comes back through the handover" $?

# --- 4. stale mark from a parent ---------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data _SECRET_SHIM_KEYSTOW=fakecmd:1 -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: a stale mark from a parent does not skip keystow" $?

# --- 5. launcher called by absolute path, its directory not in PATH ----------
P5="$TD/real:/usr/bin:/bin"
launch PATH=$P5 XDG_DATA_HOME=$TD/data SHOW="_SECRET_SHIM_KEYSTOW PATH" -- "$TD/bin/fakecmd" x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *'_SECRET_SHIM_KEYSTOW=<unset>'* \
   && ${${(f)OUT}[(Ie)PATH=$P5]} != 0 && $OUT != *"$TD/bin"* ]]
ck "keystow: absolute-path call with the launcher's directory out of PATH ends; mark and PATH restored" $?

# --- 6. no link of keystow's -------------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/emptydata -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 ]]
ck "keystow: no link of keystow's: the command starts, keystow never runs" $?

# --- 7. temporary HOME, no XDG_DATA_HOME, old PATH ---------------------------
launch PATH=$OLDP -- fakecmd x
[[ $(nreal) == 1 && $KN == 0 && -z $ERR ]]
ck "keystow: temporary HOME without a link: the command starts silently" $?

# --- 8. temporary HOME, new PATH ---------------------------------------------
launch PATH=$NEWP -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: temporary HOME with keystow first in PATH: one keystow run, no second handover" $?

# --- 9. nested launches, old environment -------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data -- outer
[[ $(nreal) == 2 && $KN == 2 && $OUT == *'REAL outer'* && $OUT == *'REAL fakecmd inner'* ]]
ck "keystow: nested launches run keystow once per command" $?

# --- 10. mise pin ------------------------------------------------------------
launch PATH=$NEWP SHOW="MISE_DATA_DIR MISE_CONFIG_DIR MISE_STATE_DIR MISE_CACHE_DIR" -- fakecmd x
[[ $OUT == *"MISE_DATA_DIR=$RH/.local/share/mise"$'\n'"MISE_CONFIG_DIR=$RH/.config/mise"$'\n'"MISE_STATE_DIR=$RH/.local/state/mise"$'\n'"MISE_CACHE_DIR=$RCACHE" ]]
ck "keystow: mise dirs pinned to the real home under a swapped HOME" $?

# --- 11. serve guard after keystow -------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data -- opencode serve
[[ $RC == 1 && $ERR == *"keystow set opencode/OPENCODE_SERVER_PASSWORD"* && $(nreal) == 0 ]]
ck "keystow: opencode serve without a password exits 1, names the item to store, and does not run" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data FAKE_KEYSTOW_SETS=OPENCODE_SERVER_PASSWORD=x -- opencode serve
[[ $RC == 0 && $(nreal) == 1 && $KN == 1 ]]
ck "keystow: opencode serve runs when keystow supplied the password" $?

# --- 12. stage notice --------------------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SECRET_STAGE=production SHOW=SECRET_STAGE -- fakecmd x
[[ $(nerrlines) == 1 && $ERR == *KEYSTOW_VARIANT=prod* ]]
ck "keystow: SECRET_STAGE without KEYSTOW_VARIANT says so once" $?
[[ $OUT == *'SECRET_STAGE=production' ]]
ck "keystow: SECRET_STAGE itself still reaches the command" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SECRET_STAGE=production KEYSTOW_VARIANT=prod -- fakecmd x
[[ $ERR != *KEYSTOW_VARIANT=* && $(nreal) == 1 ]]
ck "keystow: no notice when KEYSTOW_VARIANT is set" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SECRET_STAGE=dev -- outer
[[ $(nerrlines) == 1 && $ERR == *KEYSTOW_VARIANT=dev* && $(nreal) == 2 ]]
ck "keystow: the stage notice appears once across nested launches" $?

# --- 13. a command in another mode, keystow's link in PATH -------------------
launch PATH=$NEWP -- plaincmd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: plain-mode command behind keystow's link ends" $?
launch PATH=$NEWP -- "$TD/bin/plaincmd" x
[[ $(nreal) == 1 && $KN == 0 ]]
ck "keystow: plain-mode launcher skips keystow's link when it looks for the real command" $?

# --- 15. serve guard on the absolute-path route ------------------------------
launch PATH=$P5 XDG_DATA_HOME=$TD/data -- "$TD/bin/opencode" serve
[[ $RC == 1 && $ERR == *OPENCODE_SERVER_PASSWORD* && $(nreal) == 0 ]]
ck "keystow: absolute-path opencode serve without a password exits 1 and does not run" $?
launch PATH=$P5 XDG_DATA_HOME=$TD/data FAKE_KEYSTOW_SETS=OPENCODE_SERVER_PASSWORD=x -- "$TD/bin/opencode" serve
[[ $RC == 0 && $(nreal) == 1 && $KN == 1 ]]
ck "keystow: absolute-path opencode serve runs when keystow supplied the password" $?

# --- 16. launcher behind the real command in PATH ----------------------------
P6="$TD/real:$TD/bin:/usr/bin:/bin"
launch PATH=$P6 XDG_DATA_HOME=$TD/data SHOW="_SECRET_SHIM_KEYSTOW PATH" -- "$TD/bin/fakecmd" z
[[ $(nreal) == 1 && $KN == 1 && $OUT == *'_SECRET_SHIM_KEYSTOW=<unset>'* && ${${(f)OUT}[(Ie)PATH=$P6]} != 0 ]]
ck "keystow: launcher behind the real command in PATH: one run each, mark unset, PATH restored" $?

# --- 17. mise pin on the absolute-path route ---------------------------------
launch PATH=$P5 XDG_DATA_HOME=$TD/data SHOW=MISE_DATA_DIR -- "$TD/bin/fakecmd" x
[[ $OUT == *"MISE_DATA_DIR=$RH/.local/share/mise" && $KN == 1 && $(nreal) == 1 ]]
ck "keystow: mise dirs pinned on the absolute-path route, keystow ran once" $?

# --- 18. keystow installed under another name --------------------------------
launch PATH=$NEWP XDG_DATA_HOME=$TD/data -- renamed x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: renamed keystow, new environment: one run each" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data -- renamed x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: renamed keystow, old environment: one run each" $?
launch PATH=$NEWP -- renamed x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "keystow: renamed keystow, temporary HOME, no XDG_DATA_HOME: link recognised by its directory" $?

# --- 19. mise pin: an inherited directory wins --------------------------------
launch PATH=$NEWP MISE_DATA_DIR=/inherited SHOW="MISE_DATA_DIR MISE_CONFIG_DIR" -- fakecmd x
[[ $OUT == *$'MISE_DATA_DIR=/inherited\n'"MISE_CONFIG_DIR=$RH/.config/mise" ]]
ck "mise: an inherited directory wins, the others are still pinned" $?

# --- 20. plain mode, a link of keystow's within reach -------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SHOW=MISE_CACHE_DIR -- plaincmd x
[[ $(nreal) == 1 && $KN == 0 ]]
ck "plain: the launcher does not start keystow's link itself" $?
[[ $OUT == *"MISE_CACHE_DIR=$RCACHE" ]]
ck "plain: mise dirs are pinned" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SHOW="LEGACY_INJECTED MISE_CACHE_DIR" -- directcmd x
[[ $(nreal) == 1 && $KN == 0 && $OUT == *$'LEGACY_INJECTED=<unset>\n'"MISE_CACHE_DIR=$RCACHE" ]]
ck "plain: a link to secret-shim itself is plain mode" $?

# --- 21. serve guard: what it lets through ------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data -- opencode tui
[[ $RC == 0 && $(nreal) == 1 && $OUT == *'REAL opencode tui'* ]]
ck "guard: opencode without serve needs no password" $?
launch PATH=$OLDP XDG_DATA_HOME=$TD/data OPENCODE_PASSWORD=x -- opencode serve
[[ $RC == 0 && $(nreal) == 1 ]]
ck "guard: opencode serve accepts OPENCODE_PASSWORD" $?

# --- 22. the mode comes from the link chain -----------------------------------
launch PATH="$TD/bin2:$TD/real:/usr/bin:/bin" XDG_DATA_HOME=$TD/data -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "mode: a link to a link still lands on its mode" $?
launch PATH="$TD/broken:$OLDP" XDG_DATA_HOME=$TD/data -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 ]]
ck "mode: chosen without a readlink found through PATH" $?

# --- 23. no real command -------------------------------------------------------
launch PATH=$OLDP XDG_DATA_HOME=$TD/data -- missing x
[[ $RC == 127 && $ERR == *"real 'missing' not found"* && $KN == 0 ]]
ck "exec: 127 when no real command of that name exists" $?

# --- 25. the caller's variables -----------------------------------------------
# zsh holds a variable it took from the environment as exported. A launcher
# that kept its own state under one of these names would hand that to the
# command in place of the caller's value, or drop the variable where it
# unsets its own.
typeset -a cvars cenvs cwant
cvars=(name mode self real c h lib base _p _t _i _mark _first _data _stage)
for cv in $cvars; do cenvs+=("$cv=caller-$cv"); cwant+=("$cv=caller-$cv"); done
launch PATH=$OLDP XDG_DATA_HOME=$TD/data SECRET_STAGE=dev "${cenvs[@]}" SHOW="$cvars" -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, through the handover" $?
launch PATH=$P5 XDG_DATA_HOME=$TD/data "${cenvs[@]}" SHOW="$cvars" -- "$TD/bin/fakecmd" x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, on the absolute-path route" $?
launch PATH=$NEWP XDG_DATA_HOME=$TD/data "${cenvs[@]}" SHOW="$cvars" -- fakecmd x
[[ $(nreal) == 1 && $KN == 1 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, with keystow first in PATH" $?
launch PATH=$NEWP XDG_DATA_HOME=$TD/data "${cenvs[@]}" SHOW="$cvars" -- plaincmd x
[[ $(nreal) == 1 && $OUT == *"${(F)cwant}" ]]
ck "env: the caller's variables reach the command as they came, in plain mode" $?

# --- 24. the older store ------------------------------------------------------
if [[ ! -e $TD/legacy.log ]]; then
  ok "no launch above read the older store's library"
else
  bad "no launch above read the older store's library"
fi

# --- 14. the mode links ------------------------------------------------------
if [[ -L ${SHIM:h}/secret-shim-keystow && ${SHIM:h}/secret-shim-keystow -ef $SHIM ]]; then
  ok "keystow: secret-shim-keystow is a link to secret-shim"
else
  bad "keystow: secret-shim-keystow is a link to secret-shim"
fi
if [[ -L ${SHIM:h}/secret-shim-plain && ${SHIM:h}/secret-shim-plain -ef $SHIM ]]; then
  ok "plain: secret-shim-plain is a link to secret-shim"
else
  bad "plain: secret-shim-plain is a link to secret-shim"
fi

print ''
if (( fails == 0 )); then
  print -r -- "ALL TESTS PASSED"
else
  print -r -- "$fails TEST(S) FAILED"
fi
exit $fails
