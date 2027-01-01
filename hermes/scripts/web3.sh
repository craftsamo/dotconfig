#!/usr/bin/env bash
# Engine manager for the web3 plugins (evm-access, solana-access and hyperliquid-access; docs/web3.md,
# docs/hyperliquid.md).
#
# Both plugins run their engine with the interpreter of an isolated venv under the machine-local
# ~/.hermes/local/web3/, built from the hash-locked engines/web3/requirements.lock. The wallet uses
# every keystow item of type mnemonic-phrase or private-key lying directly inside a project's folder
# wallets/<project>/, under any name, and the optional RPC provider keys; none of them ever lives
# in a file:
#
#   keystow set wallets/<project>/HERMES_MAIN type=mnemonic-phrase --exposure explicit
#                          a seed phrase Hermes may sign with
#   keystow set wallets/<project>/HERMES_DEPLOY type=private-key --exposure explicit
#                          a private key Hermes may sign with
#   (HERMES as a word of the name marks a Hermes wallet; under any other name a seed phrase or
#    key is watch-only: its addresses are read, it never signs)
#   keystow set hermes/web3-rpc/ALCHEMY_API_KEY type=api-key --exposure explicit
#   keystow set hermes/web3-rpc/HELIUS_API_KEY type=api-key --exposure explicit
#   keystow set hermes/web3-rpc/ETHERSCAN_API_KEY type=api-key --exposure explicit   verified ABIs
#                          Sourcify lacks
#
#   install                build or refresh the venv from the lock (Python 3.12.11, uv)
#   status                 engine versions and which wallet items and API keys are stored, by name
#                          (values are never printed)
#   addresses [N] [CHAIN]  every wallet seed's first N accounts (default 5) and every key, on EVM
#                          and Solana, with native balances on CHAIN; addresses only, never a key
#   new-wallet NAME -j PURPOSE [-p PROJECT] [--words 12|24] [--yes]
#                          a new Hermes seed phrase (NAME with HERMES as a word), made and stored in
#                          the Keychain (exposure explicit) after the same card the owning agent shows;
#                          the phrase is never printed. PROJECT is a folder already holding an item
#                          and defaults to the one holding the Hermes wallets; the comment is
#                          PURPOSE plus word count, date and account #0's addresses
set -euo pipefail

HERMES_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOCK="$HERMES_DIR/engines/web3/requirements.lock"
# Engine runtime root: machine-local, outside the repository (HERMES_LOCAL overrides).
HERMES_LOCAL="${HERMES_LOCAL:-$HOME/.hermes/local}"
VENV="$HERMES_LOCAL/web3/venv"
PYTHON_VERSION="3.12.11"
PACKAGES="eth-account eth-abi mnemonic msgpack solders"

die() { echo "error: $*" >&2; exit 1; }

# keystow on PATH, else where Homebrew puts it
KEYSTOW="$(command -v keystow 2>/dev/null || true)"
if [ -z "$KEYSTOW" ]; then
  for candidate in /opt/homebrew/bin/keystow /usr/local/bin/keystow; do
    if [ -x "$candidate" ]; then
      KEYSTOW="$candidate"
      break
    fi
  done
fi

versions() {
  # shellcheck disable=SC2086
  "$VENV/bin/python" - $PACKAGES <<'PY'
import importlib.metadata as m, sys
print(", ".join(f"{name} {m.version(name)}" for name in sys.argv[1:]))
PY
}

stored() {  # NAME HINT
  if [ -n "$KEYSTOW" ] && "$KEYSTOW" show "hermes/web3-rpc/$1" >/dev/null 2>&1; then
    echo "stored (hermes/web3-rpc/$1)"
  else
    echo "missing ($2)"
  fi
}

case "${1:-}" in
  install)
    command -v uv >/dev/null 2>&1 || die "uv not found"
    [ -f "$LOCK" ] || die "missing $LOCK"
    if [ ! -x "$VENV/bin/python" ]; then
      UV_NO_CONFIG=1 uv venv "$VENV" --python "$PYTHON_VERSION" --managed-python
    fi
    [ "$("$VENV/bin/python" --version 2>&1)" = "Python $PYTHON_VERSION" ] \
      || die "unexpected Python in $VENV; remove it and run install again"
    UV_NO_CONFIG=1 uv pip sync --python "$VENV/bin/python" --require-hashes --strict "$LOCK"
    echo "installed $(versions) in $VENV"
    ;;
  status)
    if [ -x "$VENV/bin/python" ]; then
      echo "engine:   $(versions) ($VENV)"
    else
      echo "engine:   not installed (run: $0 install)"
    fi
    echo "wallet:"
    failed=0
    if [ -z "$KEYSTOW" ]; then
      echo "  the wallets could not be listed: the keystow CLI is not available on this machine"
      failed=1
    elif listing="$("$KEYSTOW" ls wallets/ --json 2>/dev/null)"; then
      # one listing of every item under wallets/, through the wallet's own parser (stdlib only)
      report="$(printf '%s' "$listing" | python3 -c '
import importlib.util, sys
spec = importlib.util.spec_from_file_location("keychain", sys.argv[1])
keychain = importlib.util.module_from_spec(spec)
spec.loader.exec_module(keychain)
text = sys.stdin.read()
if keychain.parse_items(text) is None:
    print("the wallets could not be listed: keystow ls wallets/ printed no listing")
    sys.exit(1)
wallets = keychain.parse_listing(text)
for item in wallets:
    note = ""
    if item["exposure"] == keychain.PROTECTED:
        note = "  <- " + keychain.PROTECTED_NOTE
    elif item["use"] == "sign" and item["exposure"] == keychain.INJECT:
        note = "  <- injected: keystow edit %s --exposure explicit" % keychain.item_name(item["project"], item["name"])
    print("%s  %s  %s  exposure %s%s" % (item["project"], item["name"],
                                         "sign" if item["use"] == "sign" else "watch-only",
                                         item["exposure"] or "unknown", note))
if not wallets and keychain.parse_rows(text):
    print("none (%s new-wallet HERMES_<NAME> -j <purpose> -p <project>)" % sys.argv[2])
elif not wallets:
    print("none; no project folder wallets/<project>/ holds an item yet, and new-wallet needs one:")
    print("store the first wallet of a project by hand, the phrase typed at the hidden prompt:")
    print("  keystow set wallets/<project>/HERMES_MAIN type=mnemonic-phrase --exposure explicit")
    print("after which %s new-wallet HERMES_<NAME> -j <purpose> -p <project> works for that project" % sys.argv[2])
' "$HERMES_DIR/plugins/web3/_shared/keychain.py" "$0")" || failed=1
      printf '%s\n' "$report" | sed 's/^/  /'
    else
      echo "  the wallets could not be listed: keystow ls wallets/ failed"
      failed=1
    fi
    echo "alchemy:  $(stored ALCHEMY_API_KEY "optional; public RPC is used")"
    echo "helius:   $(stored HELIUS_API_KEY "optional; public RPC is used")"
    echo "etherscan: $(stored ETHERSCAN_API_KEY "optional; verified ABIs come from Sourcify only")"
    exit "$failed"
    ;;
  addresses)
    [ -x "$VENV/bin/python" ] || die "engine not installed (run: $0 install)"
    COUNT="${2:-5}"
    CHAIN="${3:-}"
    case "$COUNT" in ''|*[!0-9]*) die "usage: $0 addresses [N] [CHAIN]" ;; esac
    case "$CHAIN" in *[!a-z0-9-]*) die "CHAIN is a name like sepolia or solana-devnet" ;; esac
    printf '{"op": "accounts", "count": %s%s}' "$COUNT" "${CHAIN:+, \"chain\": \"$CHAIN\"}" \
      | env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=en_US.UTF-8 \
          "$VENV/bin/python" "$HERMES_DIR/plugins/web3/_shared/signer.py" \
      | "$VENV/bin/python" -c '
import json, sys
reply = json.load(sys.stdin)
if not reply.get("ok"):
    sys.exit("error: " + reply.get("error", "unknown"))
data = reply["data"]
for row in data["accounts"]:
    print("%-36s  EVM %-42s  Solana %-44s  %s" % (row["account"], row.get("evm", "-"), row.get("solana", "-"),
                                                row.get("balance", "")))
for item in data.get("skipped", []):
    print("skipped %s: %s" % (item["source"], item["problem"]))
if data.get("setup"):
    print(data["setup"])
'
    ;;
  new-wallet)
    [ -x "$VENV/bin/python" ] || die "engine not installed (run: $0 install)"
    shift
    USAGE="usage: $0 new-wallet NAME -j PURPOSE [-p PROJECT] [--words 12|24] [--yes]"
    NAME="${1:-}"
    case "$NAME" in ''|-*) die "$USAGE" ;; esac
    shift
    PURPOSE="" PROJECT="" WORDS="" YES=0
    while [ $# -gt 0 ]; do
      case "$1" in
        -j) [ $# -ge 2 ] || die "$USAGE"; PURPOSE="$2"; shift 2 ;;
        -p) [ $# -ge 2 ] || die "$USAGE"; PROJECT="$2"; shift 2 ;;
        --words) [ $# -ge 2 ] || die "$USAGE"; WORDS="$2"; shift 2 ;;
        --yes) YES=1; shift ;;
        *) die "$USAGE" ;;
      esac
    done
    # the signer runs with a minimal environment, as from the plugins; this script's own state
    # directory keeps the new-wallet cap apart from the owning agent's
    "$VENV/bin/python" - "$HERMES_DIR/plugins/web3/_shared/signer.py" "$HERMES_LOCAL/web3/state" "$YES" \
        "$NAME" "$PURPOSE" "$PROJECT" "$WORDS" <<'PY'
import json, os, subprocess, sys
signer, state, yes, name, purpose, project, words = sys.argv[1:]
spec = {"name": name, "purpose": purpose}
if project:
    spec["project"] = project
if words:
    if not words.isdigit():
        sys.exit("error: --words is 12 or 24")
    spec["words"] = int(words)
env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}

def run(op, **extra):
    proc = subprocess.run([sys.executable, signer], input=json.dumps({"op": op, "state": state, **spec, **extra}),
                          capture_output=True, text=True, env=env, timeout=180)
    reply = json.loads(proc.stdout or '{"ok": false, "error": "the signer failed without a result"}')
    if not reply.get("ok"):
        sys.exit("error: " + reply.get("error", "unknown"))
    return reply["data"]

checked = run("wallet_check")
print(checked["card"])
if yes != "1":
    try:
        with open("/dev/tty") as tty:
            sys.stdout.write("Create this wallet? [y/N] ")
            sys.stdout.flush()
            answer = tty.readline().strip().lower()
    except OSError:
        sys.exit("error: no terminal to confirm on; pass --yes to confirm the card above")
    if answer not in ("y", "yes"):
        sys.exit("not created")
made = run("wallet_create", digest=checked["digest"])
print()
print("created %s (%s, exposure %s)" % (made["account"], made["type"], made["exposure"]))
print("EVM     %s" % made["addresses"]["evm"])
print("Solana  %s" % made["addresses"]["solana"])
print("comment %s" % made["comment"])
print()
print(made["note"])
PY
    ;;
  *)
    sed -n '2,32p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
