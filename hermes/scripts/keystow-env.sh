#!/bin/sh
# keystow-env.sh — which keystow items the gateway and each profile get, and
# the one place that starts keystow for them.
#
# Usage:
#   keystow-env.sh names  gateway|profile <name>   VAR=NAME lines, sorted by VAR
#   keystow-env.sh run    gateway -- <command> ... replace this process with the
#                                                  command, the items in its
#                                                  environment
#   keystow-env.sh dotenv profile <name>           VAR=value lines (quoted where
#                                                  that is safe), the shape both
#                                                  runtimes' `secrets.command`
#                                                  readers parse alike
# <name> matches ^[a-z0-9][a-z0-9_-]*$. Any other combination is a usage error.
#
# NAME is the item's full name; VAR is its last segment. An item qualifies when
# `keystow ls <folder> --exposure inject` lists it and it lies directly inside
# the folder (sub-folders are never read). A name that is not a shell variable
# name, or starts with KEYSTOW_, is left out with a line on stderr. The folders
# are listed once each, in the order below, and a later folder's item replaces
# an earlier one of the same VAR:
#   gateway            global/ and hermes/. From global/ every eligible item is
#                      passed, messaging names included, except the unlabeled
#                      CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID. From
#                      hermes/ the same two are dropped (labeled pairs pass like
#                      any other item) and so are the messaging names
#                      (TELEGRAM_*, DISCORD_*): no profile runs a bot, so none of
#                      them belongs in the gateway's process env. `run` also
#                      removes the unlabeled pair from the inherited environment:
#                      a project's own Wrangler signs in with its own login, and
#                      a token without its account id must not reach a
#                      subprocess.
#   profile <name>     global/ (passed whole), then hermes/ and hermes-<name>/
#                      without the messaging names: no profile runs a bot, so
#                      none receives TELEGRAM_* or DISCORD_*. A <name> in
#                      CLOUDFLARE_PROFILES gets those three, global/ included,
#                      without the unlabeled Cloudflare pair (a token without its
#                      account id fails every call that names no account), then
#                      hermes/cloudflare-tools/, from which only the token and
#                      account id pairs (CLOUDFLARE_API_TOKEN*,
#                      CLOUDFLARE_ACCOUNT_ID*) are kept.
#
# `run` and `dotenv` hand every value to keystow, which puts it in the
# command's environment: no value is on a command line or in a shell variable
# here, and only `dotenv` prints values, on stdout. With no item at all, `run`
# starts the command directly and `dotenv` prints nothing.
#
# The keystow CLI is $KEYSTOW_CLI when that is set and not empty (and then
# nothing else), else `keystow` on PATH, else Homebrew's.
#
# Exit status: 0 done; 2 usage; 75 the keystow CLI is missing, a folder cannot
# be listed, or the awk or sort that prepares the list fails (nothing is printed
# or started); otherwise keystow's own status for `dotenv`, or the command's or
# keystow's for `run`.
set -eu

NL='
'
IFS=$NL
set -f

DROP_MESSAGING='^(TELEGRAM_|DISCORD_)'
DROP_CLOUDFLARE_PAIR='^CLOUDFLARE_(API_TOKEN|ACCOUNT_ID)$'
KEEP_CLOUDFLARE_TOKENS='^CLOUDFLARE_(API_TOKEN|ACCOUNT_ID)(_[A-Z0-9_]+)?$'
# The profiles whose secrets hold the Cloudflare pairs: the owner and the users
# agents/ownership.yaml names for cloudflare-tools (a test holds them equal).
CLOUDFLARE_PROFILES='engineer marketer'

# Prints each value as one VAR=... line that both Hermes dotenv readers return
# unchanged. The older one strips whitespace, then one matching pair of quotes,
# and decodes nothing; the newer one is python-dotenv's: a quoted value decodes
# backslash escapes and nothing may follow its closing quote, an unquoted one
# ends at whitespace plus "#" and loses its trailing whitespace, and a leading
# quote makes it a quoted one. So, in this order:
#   no quote of the kind and no backslash   VAR='value'  /  VAR="value"
#   otherwise, unquoted, VAR=value, when it is read back the same: it does not
#     start with a quote, starts and ends with a printable non-space character,
#     holds no carriage return and no "#" after a space (a byte outside ! to ~
#     counts as one: Unicode spaces count to the newer reader)
# A value that holds a newline cannot be one line, and one that fits no form is
# skipped, each with a line on stderr that never holds the value.
DOTENV_AWK='
function carry(name, v,    first, last) {
  if (index(v, "\\") == 0) {
    if (index(v, sq) == 0) return name "=" sq v sq
    if (index(v, dq) == 0) return name "=" dq v dq
  }
  first = substr(v, 1, 1)
  last = substr(v, length(v), 1)
  if (first == sq || first == dq) return ""
  if (first !~ /[!-~]/ || last !~ /[!-~]/) return ""
  if (index(v, "\r") > 0 || v ~ /[^!-~]#/) return ""
  return name "=" v
}
BEGIN {
  sq = "\047"
  dq = "\042"
  for (i = 1; i < ARGC; i++) {
    name = ARGV[i]
    value = ENVIRON[name]
    if (index(value, "\n") > 0) {
      print "keystow-env.sh: skipping " name ": its value holds a newline" > "/dev/stderr"
      continue
    }
    line = carry(name, value)
    if (line == "") {
      print "keystow-env.sh: skipping " name ": its value cannot be written so that both readers return it unchanged" > "/dev/stderr"
      continue
    }
    print line
  }
}'

# Reads the names of one folder on stdin and prints VAR=NAME for the ones that
# lie directly inside it, are usable variable names and pass the filters.
FOLDER_AWK='
index($0, folder) == 1 {
  var = substr($0, length(folder) + 1)
  if (var == "" || index(var, "/") > 0) next
  if (var !~ /^[A-Za-z_][A-Za-z0-9_]*$/ || var ~ /^KEYSTOW_/) {
    print "keystow-env.sh: leaving out " $0 ": not a usable variable name" > "/dev/stderr"
    next
  }
  if (drop != "" && var ~ drop) next
  if (keep != "" && var !~ keep) next
  print var "=" $0
}'

die() { # $1 = status, rest = message
  status=$1
  shift
  echo "keystow-env.sh: $*" >&2
  exit "$status"
}

usage() {
  echo "usage: keystow-env.sh names gateway|profile <name>" >&2
  echo "       keystow-env.sh run gateway -- <command> ..." >&2
  echo "       keystow-env.sh dotenv profile <name>" >&2
  exit 2
}

resolve_cli() {
  if [ -n "${KEYSTOW_CLI:-}" ]; then
    KEYSTOW=$KEYSTOW_CLI
  elif KEYSTOW=$(command -v keystow 2>/dev/null) && [ -n "$KEYSTOW" ]; then
    :
  else
    KEYSTOW=
    for candidate in /opt/homebrew/bin/keystow /usr/local/bin/keystow; do
      if [ -f "$candidate" ] && [ -x "$candidate" ]; then
        KEYSTOW=$candidate
        break
      fi
    done
  fi
  if [ -z "$KEYSTOW" ] || [ ! -f "$KEYSTOW" ] || [ ! -x "$KEYSTOW" ]; then
    die 75 "the keystow CLI is missing (${KEYSTOW:-not found on PATH or in the Homebrew directories})"
  fi
}

# add_folder <folder/> [<drop ERE> [<keep ERE>]]: appends the folder's qualifying
# items to ITEMS; a step that fails ends the script before anything is printed.
add_folder() {
  listing=$("$KEYSTOW" ls "$1" --exposure inject) || die 75 "cannot list $1 (keystow status $?)"
  found=$(printf '%s\n' "$listing" | LC_ALL=C awk -v folder="$1" -v drop="${2:-}" -v keep="${3:-}" "$FOLDER_AWK") \
    || die 75 "cannot read the items of $1"
  if [ -n "$found" ]; then
    HAVE_ITEMS=1
    ITEMS="$ITEMS$found$NL"
  fi
}

[ $# -ge 2 ] || usage
VERB=$1
WHO=$2
shift 2
case "$VERB:$WHO" in
  names:gateway|run:gateway) ;;
  names:profile|dotenv:profile)
    [ $# -ge 1 ] || usage
    PROFILE=$1
    shift
    # grep under the C locale: in another one a shell range such as [a-z] also takes capitals.
    # grep reads lines, so a name of several lines is refused first.
    case "$PROFILE" in *"$NL"*) usage ;; esac
    printf '%s\n' "$PROFILE" | LC_ALL=C grep -Eqx '[a-z0-9][a-z0-9_-]*' || usage
    ;;
  *) usage ;;
esac
if [ "$VERB" = run ]; then
  [ $# -ge 2 ] && [ "$1" = -- ] || usage
  shift
else
  [ $# -eq 0 ] || usage
fi

resolve_cli

ITEMS=
HAVE_ITEMS=
case "$WHO" in
  gateway)
    add_folder global/ "$DROP_CLOUDFLARE_PAIR"
    add_folder hermes/ "$DROP_MESSAGING|$DROP_CLOUDFLARE_PAIR"
    ;;
  profile)
    DROP_PAIR=
    case " $CLOUDFLARE_PROFILES " in *" $PROFILE "*) DROP_PAIR=$DROP_CLOUDFLARE_PAIR ;; esac
    add_folder global/ "$DROP_PAIR"
    add_folder hermes/ "$DROP_MESSAGING${DROP_PAIR:+|$DROP_PAIR}"
    add_folder "hermes-$PROFILE/" "$DROP_MESSAGING${DROP_PAIR:+|$DROP_PAIR}"
    [ -z "$DROP_PAIR" ] || add_folder hermes/cloudflare-tools/ '' "$KEEP_CLOUDFLARE_TOKENS"
    ;;
esac

# One line per VAR, the last folder's winning, then sorted by VAR. Each step is checked on its
# own: a failed awk or sort, or an empty result from a list that held items, must not pass for
# the real list.
SORTED=
if [ -n "$HAVE_ITEMS" ]; then
  MERGED=$(printf '%s' "$ITEMS" | LC_ALL=C awk -F= 'NF { last[$1] = $0 } END { for (v in last) print last[v] }') \
    || die 75 "cannot merge the items"
  SORTED=$(printf '%s\n' "$MERGED" | LC_ALL=C sort -t= -k1,1) || die 75 "cannot sort the items"
  [ -n "$MERGED" ] && [ -n "$SORTED" ] || die 75 "the items were lost while preparing the list"
fi

if [ "$VERB" = names ]; then
  [ -z "$SORTED" ] || printf '%s\n' "$SORTED"
  exit 0
fi

REVERSED=
for assignment in $SORTED; do
  REVERSED="$assignment$NL$REVERSED"
done

if [ "$VERB" = dotenv ]; then
  [ -n "$SORTED" ] || exit 0
  set --
  for assignment in $REVERSED; do
    set -- "${assignment%%=*}" "$@"
  done
  set -- /usr/bin/awk "$DOTENV_AWK" "$@"
else
  unset CLOUDFLARE_API_TOKEN CLOUDFLARE_ACCOUNT_ID
  if [ -z "$SORTED" ]; then
    exec "$@"
  fi
fi

set -- -- "$@"
for assignment in $REVERSED; do
  set -- "$assignment" "$@"
done
exec "$KEYSTOW" run "$@"
