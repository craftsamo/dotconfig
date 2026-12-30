"""The signer end to end in the web3 venv, against a fake JSON-RPC server (no network, no Keychain).

The wallet secrets are public test vectors (Hardhat's mnemonic, the BIP39 'abandon … about' vector and
throwaway keys), passed as ``_sources`` under ``WEB3_ENGINE_TEST`` in the shape ``keychain.discover``
returns. Signed transactions are decoded back with the chain engine's own ``decode``.
"""

from __future__ import annotations

import hashlib
import hmac
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

HERMES = Path(__file__).resolve().parents[4]
RUNTIME_ROOT = Path(os.environ.get("HERMES_LOCAL") or Path.home() / ".hermes" / "local")
PYTHON = RUNTIME_ROOT / "web3" / "venv" / "bin" / "python"
SIGNER = HERMES / "plugins" / "web3" / "_shared" / "signer.py"
READER = HERMES / "plugins" / "web3" / "_shared" / "reader.py"

pytestmark = pytest.mark.skipif(not PYTHON.exists(), reason="web3 engine venv not installed (scripts/web3.sh install)")

MAIN_WORDS = "test test test test test test test test test test test junk"
WORK_WORDS = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
EVM_KEY = "0x" + "4c" * 32  # a throwaway key, nobody's funds
TEAM_WORDS = "legal winner thank year wave sausage worth useful legal winner thank yellow"
MAIN, WORK, KEY = "hermes/HERMES_MAIN", "projectx/PROJECTX-HERMES", "hermes/HERMES_DEPLOYER"
TEAM = "team/PROD_MNEMONIC"  # no HERMES in the name: watch-only


_spec = importlib.util.spec_from_file_location("web3_japanese_cards", Path(__file__).with_name("japanese.py"))
japanese = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(japanese)


def item(source, role, value, memo=None, exposure="explicit"):
    """A source as keychain.discover returns it; whether it signs follows from its name."""
    project, name = source.split("/")
    return {"id": source, "project": project, "name": name,
            "label": "mnemonic-phrase" if role == "seed" else "private-key", "role": role, "exposure": exposure,
            "value": value, "memo": memo}


SOURCES = [
    item(MAIN, "seed", MAIN_WORDS, memo="main ops wallet"),
    item(WORK, "seed", WORK_WORDS),
    item(KEY, "key", EVM_KEY),
    item(TEAM, "seed", TEAM_WORDS),
    item("hermes/HERMES_BROKEN", "seed", "not a real phrase at all"),
    item("other/COPY", "seed", "  " + MAIN_WORDS + " "),
]
OPS = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"        # MAIN #0
SPARE = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"      # MAIN #1
WORK0 = "0x9858EfFD232B4033E47d90003D41EC34EcaEda94"      # WORK #0
STRANGER = "0x5e5E5e5e5E5e5E5E5e5E5E5e5e5E5E5E5e5E5E5e"
USDC = "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238"
SOL_OPS = "oeYf6KAJkLYhBuR8CiGc6L4D4Xtfepr85fuDgA9kq96"     # MAIN #0
SOL_SPARE = "AqynRZwvVqUPRwRJXvm6odUb3t93fDjnWe3p6BeuUFxD"  # MAIN #1
SOL_STRANGER = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"
SOL_FRIEND = "J1toso1uCk3RLmjorhTtrVwY9HJ7X8V9yYac6Y7kGCPn"  # someone else's wallet, always a system account here
DEV_USDC = "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU"
TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"

NFT = "0x7777777777777777777777777777777777777777"  # an NFT collection
HL_BRIDGE = "0x08cfc1B6b2dCF36A1480b99353A354AA8AC56f89"  # Hyperliquid's testnet deposit bridge (Arbitrum Sepolia)
HL_USDC2 = "0x1baAbB04529D43a73232B713C0FE471f7c7334d5"   # the USDC it credits there
HL_BRIDGE_MAINNET = "0x2df1c51e09aecf9cacb7bc98cb1742757f163df7"
SOL_NFT = "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"  # stands in for a plain Solana NFT's mint on devnet

FAKE = {"broadcast": "ok", "sent": [], "token_ata_exists": False, "symbol": "USDC", "landed": "success",
        "operator_fee": None, "receipt": {}, "allowance": 0, "operator": False, "delegate": False, "decimals": 6,
        "nft": None, "nft_owner": "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "nft_held": 3, "nft_refused": False,
        "nft_supply": "1", "frozen": False, "iris": {"bps": 1, "forward": 255976}, "iris_asked": [],
        "hl_missing": set(), "opening": 0}


def word(value: int) -> str:
    return format(value, "064x")


def abi_string(text: str) -> str:
    raw = text.encode()
    return "0x" + word(32) + word(len(raw)) + raw.hex().ljust(64, "0")


def handle(method: str, params: list):
    if method == "eth_getBalance":
        return hex(10 ** 18), None
    if method == "eth_getCode":
        return ("0x6080604052" if params[0].lower() in (USDC.lower(), NFT, HL_USDC2.lower()) else "0x"), None
    if method == "eth_call":
        data = params[0].get("data", "")
        to = params[0].get("to", "").lower()
        if data.startswith("0xdd62ed3e"):  # allowance(owner, spender): an ERC-20 only
            if FAKE["allowance"] == "busy":
                return None, {"code": -32005, "message": "rate limit exceeded"}
            return ("0x" + word(FAKE["allowance"]), None) if to == USDC.lower() else \
                (None, {"code": 3, "message": "execution reverted"})
        if data.startswith("0xe985e9c5"):  # isApprovedForAll(owner, operator): a collection only
            return ("0x" + word(1 if FAKE["operator"] else 0), None) if to == NFT else \
                (None, {"code": 3, "message": "execution reverted"})
        if data.startswith("0x01ffc9a7"):  # supportsInterface: ERC-721 80ac58cd, ERC-1155 d9b67a26
            wanted = {"721": "80ac58cd", "1155": "d9b67a26"}.get(FAKE["nft"])
            return "0x" + word(1 if to == NFT and wanted and data[10:18] == wanted else 0), None
        if data.startswith("0x6352211e"):  # ownerOf(id)
            return "0x" + FAKE["nft_owner"][2:].lower().rjust(64, "0"), None
        if data.startswith("0x00fdd58e"):  # balanceOf(owner, id)
            return "0x" + word(FAKE["nft_held"]), None
        if data.startswith(("0x42842e0e", "0xf242432a")):  # safeTransferFrom
            return "0x", None
        if data.startswith("0x095ea7b3"):  # approve
            return "0x" + word(1), None
        if data == "0x820b3e1e":  # Circle's CoreDepositWallet.newCoreAccountFee(), 8 decimals
            return "0x" + word(FAKE["opening"]), None
        if data.startswith("0xa22cb465"):  # setApprovalForAll
            return "0x", None
        if params[0].get("to", "").lower() == "0x420000000000000000000000000000000000000f":
            if data.startswith("0x275aedd2"):  # getOperatorFee(gas): absent before Isthmus
                if FAKE["operator_fee"] is None:
                    return None, {"code": 3, "message": "execution reverted"}
                if FAKE["operator_fee"] == "busy":
                    return None, {"code": -32005, "message": "rate limit exceeded"}
                return "0x" + word(int(data[10:], 16) * FAKE["operator_fee"]), None  # per unit of gas
            if data == "0x06f837d3":  # tokenRatio (Mantle)
                return "0x" + word(4000), None
            return "0x" + word(10 ** 12), None  # GasPriceOracle.getL1Fee
        if params[0].get("to", "").lower() == "0x5300000000000000000000000000000000000002":
            return "0x" + word(2 * 10 ** 12), None  # Scroll's L1GasPriceOracle.getL1Fee
        if data.startswith("0x70a08231"):
            return "0x" + word(500 * 10 ** 6), None
        if data == "0x95d89b41":
            return abi_string(FAKE["symbol"]), None
        if data == "0x313ce567":
            return ("0x" + word(FAKE["decimals"]), None) if FAKE["decimals"] is not None else \
                (None, {"code": 3, "message": "execution reverted"})
        if data.startswith("0xa9059cbb"):
            return "0x" + word(1), None
        return "0x", None
    if method == "eth_estimateGas":
        if FAKE["nft_refused"] and params[0].get("data", "").startswith(("0x42842e0e", "0xf242432a")):
            return None, {"code": 3, "message": "execution reverted: ERC721: transfer to non ERC721Receiver implementer"}
        return ("0x5208" if params[0].get("data") in (None, "0x") else hex(50_000)), None
    if method == "eth_getBlockByNumber":
        return {"number": "0x10", "baseFeePerGas": hex(10 ** 9)}, None
    if method == "eth_maxPriorityFeePerGas":
        return hex(10 ** 9), None
    if method == "eth_getTransactionCount":
        return "0x4", None
    if method in ("eth_sendRawTransaction", "sendTransaction"):
        if FAKE["broadcast"] == "reject":
            return None, {"code": -32000, "message": "nonce too low"}
        FAKE["sent"].append(params[0])
        return ("0x" + "ab" * 32 if method == "eth_sendRawTransaction" else "5" * 88), None
    if method == "eth_getTransactionReceipt":
        if FAKE["landed"] == "pending":
            return None, None
        if FAKE["landed"] == "garbage":
            return "not a receipt", None
        if FAKE["landed"] == "error":
            return None, {"code": -32603, "message": "internal error"}
        return {"status": "0x1" if FAKE["landed"] == "success" else "0x0", "blockNumber": "0x11",
                "gasUsed": hex(21000), "effectiveGasPrice": hex(10 ** 9), **FAKE["receipt"]}, None
    if method == "getSignatureStatuses":
        if FAKE["landed"] == "pending":
            return {"value": [{"slot": 7, "confirmationStatus": "processed", "err": None}]}, None
        err = None if FAKE["landed"] == "success" else {"InstructionError": [0, "Custom"]}
        return {"value": [{"slot": 7, "confirmationStatus": "confirmed", "err": err}]}, None
    # Solana
    if method == "getAccountInfo":
        address = params[0]
        if address == DEV_USDC:
            return {"value": {"owner": TOKEN, "executable": False, "lamports": 10 ** 7,
                              "data": {"parsed": {"type": "mint", "info": {"decimals": 6}}}}}, None
        if address == SOL_NFT:
            return {"value": {"owner": TOKEN, "executable": False, "lamports": 10 ** 7, "data": {"parsed": {
                "type": "mint", "info": {"decimals": 0, "supply": FAKE["nft_supply"]}}}}}, None
        if address in (SOL_OPS, SOL_SPARE, SOL_FRIEND):
            return {"value": {"owner": "11111111111111111111111111111111", "executable": False,
                              "lamports": 5 * 10 ** 9, "data": ["", "base64"]}}, None
        if FAKE["token_ata_exists"]:
            info = {"delegate": SOL_STRANGER, "delegatedAmount": {"uiAmountString": "5"}} if FAKE["delegate"] else {}
            if FAKE["frozen"]:
                info["state"] = "frozen"
            return {"value": {"owner": TOKEN, "executable": False, "lamports": 2039280,
                              "data": {"parsed": {"type": "account", "info": info}}}}, None
        return {"value": None}, None
    if method == "getMultipleAccounts":
        return {"value": [{"lamports": 5 * 10 ** 9} if a == SOL_OPS else None for a in params[0]]}, None
    if method == "getMinimumBalanceForRentExemption":
        return (890880 if params[0] == 0 else 2039280), None
    if method == "getBalance":
        return {"value": 5 * 10 ** 9}, None
    if method == "getTokenAccountBalance":
        return {"value": {"amount": str(100 * 10 ** 6), "decimals": 6, "uiAmountString": "100"}}, None
    if method == "simulateTransaction":
        return {"value": {"err": None, "logs": []}}, None
    if method == "getLatestBlockhash":
        return {"value": {"blockhash": "EkSnNWid2cvwEVnVx9aBqawnmiCNiDgp3gUdkDPTKN1N", "lastValidBlockHeight": 1}}, None
    return None, {"code": -32601, "message": f"no fake for {method}"}


class Handler(BaseHTTPRequestHandler):
    def _json(self, reply, code=200):
        out = json.dumps(reply).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):  # Circle's fee service: /v2/burn/USDC/fees/{source}/19?forward=true&hyperCoreDeposit=true
        FAKE["iris_asked"].append(self.path)
        if FAKE["iris"] == "down":
            return self._json({"error": "unavailable"}, 503)
        self._json([{"finalityThreshold": 1000, "minimumFee": FAKE["iris"]["bps"],
                     "forwardFee": {"low": 1, "med": 2, "high": FAKE["iris"]["forward"]}},
                    {"finalityThreshold": 2000, "minimumFee": 0, "forwardFee": {"low": 1, "med": 2, "high": 3}}])

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if isinstance(body, dict) and body.get("type") == "userRole":  # Hyperliquid mainnet's /info
            return self._json({"role": "missing" if body["user"] in FAKE["hl_missing"] else "user"})
        items = body if isinstance(body, list) else [body]
        if FAKE["broadcast"] == "drop" and any(i["method"] in ("eth_sendRawTransaction", "sendTransaction")
                                               for i in items):
            self.close_connection = True
            return
        replies = []
        for item in items:
            result, error = handle(item["method"], item.get("params") or [])
            replies.append({"jsonrpc": "2.0", "id": item["id"], **({"error": error} if error else {"result": result})})
        out = json.dumps(replies if isinstance(body, list) else replies[0]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def endpoint():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(autouse=True)
def fresh():
    FAKE.update(broadcast="ok", sent=[], token_ata_exists=False, symbol="USDC", landed="success", operator_fee=None,
                receipt={}, allowance=0, operator=False, delegate=False, decimals=6, nft=None,
                nft_owner="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", nft_held=3, nft_refused=False,
                nft_supply="1", frozen=False, iris={"bps": 1, "forward": 255976}, iris_asked=[], hl_missing=set(),
                opening=0)


def _env(tmp_path: Path) -> dict:
    """The engine's minimal environment. The first ``keystow`` on its PATH is a stand-in that holds no item, so
    no engine under test reaches a real one (the provider keys are looked up there)."""
    stand_in = tmp_path / "bin" / "keystow"
    if not stand_in.exists():
        stand_in.parent.mkdir(exist_ok=True)
        stand_in.write_text("#!/bin/sh\nexit 4\n")
        stand_in.chmod(0o755)
    return {"HOME": str(tmp_path), "PATH": f"{stand_in.parent}:/usr/bin:/bin", "LANG": "en_US.UTF-8",
            "WEB3_ENGINE_TEST": "1"}


def signer(tmp_path: Path, endpoint: str, op: str, **fields) -> dict:
    payload = {"op": op, "state": str(tmp_path / "state"), "_sources": fields.pop("_sources", SOURCES),
               "_rpc": endpoint, "_offline": True, "_confirm_wait": fields.pop("_confirm_wait", 0), **fields}
    proc = subprocess.run([str(PYTHON), str(SIGNER)], input=json.dumps(payload), capture_output=True, text=True,
                          timeout=120, env=_env(tmp_path))
    for leaked in ("test test test", "abandon abandon", "legal winner", "4c4c4c4c", "real phrase"):
        assert leaked not in proc.stdout, f"a secret leaked: {leaked}"
    return json.loads(proc.stdout)


def send(tmp_path: Path, endpoint: str, quote_id: str, approval: str, mac: str | None = None, **fields) -> dict:
    """What the plugin does: verify the quote (the hook), then send it with the approved MAC."""
    if mac is None:
        verified = signer(tmp_path, endpoint, "verify", quote=quote_id, **fields)
        if not verified["ok"]:
            return verified
        mac = verified["data"]["mac"]
    return signer(tmp_path, endpoint, "send", quote=quote_id, approval=approval, mac=mac, **fields)


def decode(tmp_path: Path, chain: str, data: str) -> dict:
    payload = {"action": "decode", "chain": chain, "data": data, "_offline": True}
    proc = subprocess.run([str(PYTHON), str(READER)], input=json.dumps(payload), capture_output=True, text=True,
                          timeout=60, env=_env(tmp_path))
    return json.loads(proc.stdout)["data"]


def ledger(tmp_path: Path) -> list[dict]:
    path = tmp_path / "state" / "ledger.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def quote_file(tmp_path: Path, quote_id: str) -> Path:
    return tmp_path / "state" / "quotes" / f"{quote_id}.json"


def remac(quote: dict, words: str) -> str:
    seed = hashlib.pbkdf2_hmac("sha512", words.encode(), b"mnemonic", 2048)
    key = hashlib.sha256(b"hermes-web3-quote\x00" + seed).digest()
    body = json.dumps({k: v for k, v in quote.items() if k not in ("mac", "consumed")}, sort_keys=True,
                      ensure_ascii=False)
    return hmac.new(key, body.encode(), hashlib.sha256).hexdigest()


def quote(tmp_path, endpoint, **fields) -> dict:
    reply = signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia", **fields})
    assert reply["ok"], reply
    return reply["data"]


# --- accounts -----------------------------------------------------------------------------------

def test_accounts_list_every_wallet_secret_with_its_metadata(tmp_path, endpoint):
    data = signer(tmp_path, endpoint, "accounts", count=2, chain="sepolia")["data"]
    rows = {row["account"]: row for row in data["accounts"]}
    assert list(rows) == [f"{MAIN}#0", f"{MAIN}#1", f"{WORK}#0", f"{WORK}#1", f"{TEAM}#0", f"{TEAM}#1", KEY]
    assert rows[f"{MAIN}#0"] == {"account": f"{MAIN}#0", "project": "hermes", "name": "HERMES_MAIN",
                                 "label": "mnemonic-phrase", "kind": "seed", "use": "sign", "memo": "main ops wallet",
                                 "exposure": "explicit", "index": 0, "evm": OPS, "solana": SOL_OPS,
                                 "balance": "1 ETH"}
    assert rows[f"{WORK}#0"]["project"] == "projectx" and "scope" not in rows[f"{WORK}#0"]
    assert rows[f"{WORK}#0"]["use"] == "sign"
    assert rows[f"{MAIN}#1"]["evm"] == SPARE and rows[f"{WORK}#0"]["evm"] == WORK0
    assert rows[f"{TEAM}#0"]["use"] == "watch" and rows[f"{TEAM}#0"]["label"] == "mnemonic-phrase"
    assert rows[KEY]["kind"] == "key" and "solana" not in rows[KEY]


def test_bad_and_duplicate_secrets_are_skipped_keeping_the_hermes_copy(tmp_path, endpoint):
    data = signer(tmp_path, endpoint, "accounts", count=1)["data"]
    skipped = {s["source"]: s["problem"] for s in data["skipped"]}
    assert "not a valid English BIP39 phrase" in skipped["hermes/HERMES_BROKEN"]
    assert skipped["other/COPY"] == f"the same secret as {MAIN}; ignored"
    # listed first, the watch-only copy still loses to the Hermes one
    reordered = [SOURCES[5]] + SOURCES[:5]
    rows = {r["account"]: r for r in signer(tmp_path, endpoint, "accounts", count=1, _sources=reordered)["data"]["accounts"]}
    assert rows[f"{MAIN}#0"]["use"] == "sign" and "other/COPY#0" not in rows


def test_each_tool_lists_its_own_familys_addresses(tmp_path, endpoint):
    rows = {r["account"]: r for r in signer(tmp_path, endpoint, "accounts", count=1, family="solana")["data"]["accounts"]}
    assert rows[f"{MAIN}#0"]["solana"] == SOL_OPS and "evm" not in rows[f"{MAIN}#0"]
    assert KEY not in rows  # an EVM key has no place in the solana tool's list
    reply = signer(tmp_path, endpoint, "accounts", family="solana", chain="sepolia")
    assert reply["ok"] is False and "is not a Solana chain" in reply["error"]


def test_solana_balances_come_in_one_batch(tmp_path, endpoint):
    data = signer(tmp_path, endpoint, "accounts", count=1, chain="solana-devnet")["data"]
    rows = {row["account"]: row for row in data["accounts"]}
    assert rows[f"{MAIN}#0"]["balance"] == "5 SOL" and rows[f"{WORK}#0"]["balance"] == "0 SOL"
    assert "balance" not in rows[KEY]  # an EVM key has no Solana address


def test_without_any_hermes_wallet_the_wallet_says_how_to_label_one(tmp_path, endpoint):
    data = signer(tmp_path, endpoint, "accounts", _sources=[])["data"]
    assert data["accounts"] == [] and "keystow set wallets/<project>/HERMES_MAIN type=mnemonic-phrase " \
        "--exposure explicit" in data["setup"]
    for sources in ([], [SOURCES[3]]):
        reply = signer(tmp_path, endpoint, "quote", _sources=sources, account=f"{TEAM}#0", chain="sepolia",
                       to=SPARE, amount="0.01")
        assert reply["ok"] is False and "no Hermes seed phrase or private key" in reply["error"]


def test_a_watch_only_wallet_never_signs_and_is_not_own(tmp_path, endpoint):
    reply = signer(tmp_path, endpoint, "quote", account=f"{TEAM}#0", chain="sepolia", to=SPARE, amount="0.01")
    assert reply["ok"] is False and "watch-only (no HERMES in its name)" in reply["error"]
    team0 = {r["account"]: r for r in signer(tmp_path, endpoint, "accounts", count=1)["data"]["accounts"]}[f"{TEAM}#0"]
    data = quote(tmp_path, endpoint, to=team0["evm"], amount="0.01")
    to_block = data["card"].split("\n\n")[2].splitlines()
    assert data["own"] is False and to_block == [
        "--- To ---", "Type: Watch-only (external)", "Project: team", "Name: PROD_MNEMONIC",
        f"Address #0: {team0['evm']}"]
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "needs the approval card" in reply["error"]


# --- who is own ---------------------------------------------------------------------------------

def test_spare_accounts_other_seeds_and_keys_are_own(tmp_path, endpoint):
    key_address = signer(tmp_path, endpoint, "accounts", count=1)["data"]["accounts"][-1]["evm"]
    for to in (SPARE, WORK0, key_address):
        data = quote(tmp_path, endpoint, to=to, amount="0.01")
        assert data["own"] is True and "--- To ---\nType: Your own\n" in data["card"], to
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    assert data["own"] is False and data["card"].endswith(f"--- To ---\nType: External\nAddress: {STRANGER}")


def test_a_secret_no_longer_labelled_is_not_own(tmp_path, endpoint):
    only_main = [SOURCES[0]]
    data = quote(tmp_path, endpoint, _sources=only_main, to=WORK0, amount="0.01")
    assert data["own"] is False


def test_account_names_are_checked(tmp_path, endpoint):
    cases = [(f"{MAIN}", "is a seed phrase; name an account in it"), (f"{MAIN}#x", "must be a number"),
             ("hermes/NOPE#0", "no seed phrase 'hermes/NOPE'"), ("hermes/NOPE", "no account 'hermes/NOPE'")]
    for account, message in cases:
        reply = signer(tmp_path, endpoint, "quote", account=account, chain="sepolia", to=SPARE, amount="0.01")
        assert reply["ok"] is False and message in reply["error"], (account, reply)
    reply = signer(tmp_path, endpoint, "quote", account=KEY, chain="solana-devnet", to=SOL_SPARE, amount="0.01")
    assert reply["ok"] is False and "is an EVM key; it cannot sign on Solana" in reply["error"]


# --- EVM ----------------------------------------------------------------------------------------

def test_mainnet_cards_say_so(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, chain="base", to=STRANGER, amount="0.01")
    assert data["card"].startswith("Chain: Base(MAINNET)\nSend: 0.01 ETH\n")
    assert quote(tmp_path, endpoint, to=STRANGER, amount="0.01")["card"].startswith("Chain: Sepolia(testnet)\n")


def card_units(text: str) -> int:
    import html
    return len(html.escape(text).encode("utf-16-le")) // 2


def test_the_card_has_a_block_per_side_with_the_keychain_metadata(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01", token=USDC)
    head, sender, recipient = data["card"].split("\n\n")
    assert head.splitlines()[:4] == ["Chain: Sepolia(testnet)", f"Token: {USDC}", 'Send: 0.01 "USDC" token',
                                     "Fee: up to 0.00018 ETH"]
    assert head.splitlines()[4].startswith(f"Quote: {data['quote']} · expires ") and "UTC+" in head
    assert sender.splitlines() == ["--- From ---", "Project: hermes", "Name: HERMES_MAIN",
                                   f"Address #0: {OPS}", "Memo: main ops wallet"]
    assert recipient.splitlines() == ["--- To ---", "Type: External", f"Address: {STRANGER}"]
    assert card_units(data["card"]) <= 480
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    assert stored["card_short"].splitlines() == [
        'Send 0.01 "USDC" token on Sepolia', f"Token: {USDC}", f"From {MAIN}#0: {OPS}",
        f"To (external): {STRANGER}", f"Fee ≤ 0.00018 ETH · {data['quote']}"]
    assert card_units(stored["card_short"]) <= 290


def test_an_untidy_symbol_shows_as_a_question_mark(tmp_path, endpoint):
    FAKE["symbol"] = "USDC\nTo · your own account"
    assert 'Send: 0.01 "?" token' in quote(tmp_path, endpoint, to=STRANGER, amount="0.01", token=USDC)["card"]


def test_a_long_card_sheds_memo_before_falling_back_to_the_compact_one(tmp_path, endpoint):
    long = "x" * 60
    sources = [item(f"{'p' * 40}/HERMES_{'N' * 40}", "seed", MAIN_WORDS, memo="m" * 80),
               item(f"{'q' * 40}/HERMES_{'W' * 40}", "seed", WORK_WORDS, memo="n" * 80)]
    account = f"{sources[0]['id']}#0"
    data = quote(tmp_path, endpoint, _sources=sources, account=account, to=WORK0, amount="0.01", token=USDC)
    card = data["card"]
    assert card_units(card) <= 480 and "Memo:" not in card
    assert f"Address #0: {OPS}" in card or card.startswith("Send ")  # detailed, or the compact fallback
    assert long not in card
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    assert card_units(stored["card_short"]) <= 300
    assert stored["from_party"]["memo"].endswith("…") and len(stored["from_party"]["memo"]) == 40


def test_an_external_quote_cannot_be_sent_as_own(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "needs the approval card" in reply["error"]
    assert FAKE["sent"] == [] and ledger(tmp_path) == []


def test_a_quote_sends_once_exactly_as_quoted(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="10", token=USDC)
    sent = send(tmp_path, endpoint, data["quote"], "card")
    assert sent["ok"], sent
    tx = decode(tmp_path, "sepolia", FAKE["sent"][0])
    assert tx["from"] == OPS and tx["chain"] == "sepolia" and tx["to"] == USDC and tx["nonce"] == 4
    assert tx["call"]["function"] == "transfer" and tx["call"]["args"] == {"to": STRANGER, "amount": 10_000_000}
    assert [row["outcome"] for row in ledger(tmp_path)] == ["unknown", "sent", "sent"]
    assert ledger(tmp_path)[-1]["confirmation"] == "confirmed"
    again = send(tmp_path, endpoint, data["quote"], "card")
    assert again["ok"] is False and "already used" in again["error"]
    assert len(FAKE["sent"]) == 1


def test_old_quote_files_are_deleted_when_a_new_quote_is_made(tmp_path, endpoint):
    import os
    import time
    sent = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    assert send(tmp_path, endpoint, sent["quote"], "own")["ok"]
    unused = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    recent = quote(tmp_path, endpoint, to=STRANGER, amount="0.02")
    folder = tmp_path / "state" / "quotes"
    long_ago = time.time() - 900 - 3600 - 60
    for quote_id in (sent["quote"], unused["quote"]):  # expired over an hour ago
        stored = json.loads(quote_file(tmp_path, quote_id).read_text())
        quote_file(tmp_path, quote_id).write_text(json.dumps({**stored, "expires": long_ago + 900}))
    forged = folder / "q0000000f.json"  # claims a far expiry, but is old
    forged.write_text(json.dumps({"id": "q0000000f", "expires": 9e12}))
    stray = folder / "q0000000e.tmp"
    stray.write_text("{}")
    broken = folder / "q0000000d.json"
    broken.write_text("not json")
    for path in (forged, stray, broken):
        os.utime(path, (long_ago, long_ago))
    other = folder / "notes.txt"
    other.write_text("kept")
    fresh = quote(tmp_path, endpoint, to=STRANGER, amount="0.03")
    left = sorted(path.name for path in folder.iterdir())
    assert left == sorted([f"{recent['quote']}.json", f"{fresh['quote']}.json", "notes.txt"])
    again = send(tmp_path, endpoint, sent["quote"], "own")
    assert again["ok"] is False and "no quote" in again["error"]
    assert len(FAKE["sent"]) == 1


@pytest.mark.parametrize("landed, confirmation", [("success", "confirmed"), ("reverted", "failed"),
                                                   ("pending", "pending")])
def test_a_send_reports_whether_its_transaction_landed(tmp_path, endpoint, landed, confirmation):
    FAKE["landed"] = landed
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    sent = send(tmp_path, endpoint, data["quote"], "own")
    assert sent["ok"] and sent["data"]["confirmation"] == confirmation, sent
    if confirmation == "pending":
        assert "status action" in sent["data"]["note"] and "block" not in sent["data"]
    else:
        assert sent["data"]["block"] == 17
    if confirmation == "failed":
        assert "fee was spent" in sent["data"]["note"] and sent["data"]["fee_paid"] == "0.000021 ETH"
    rows = ledger(tmp_path)
    assert [r["outcome"] for r in rows] == ["unknown", "sent", "sent"]
    assert rows[-1]["confirmation"] == confirmation and rows[-1]["hash"] == "0x" + "ab" * 32


@pytest.mark.parametrize("landed", ["garbage", "error"])
def test_nothing_after_the_broadcast_turns_a_send_into_an_error(tmp_path, endpoint, landed):
    FAKE["landed"] = landed
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    sent = send(tmp_path, endpoint, data["quote"], "own")
    assert sent["ok"] and sent["data"]["sent"] is True and sent["data"]["confirmation"] == "pending", sent
    assert sent["data"]["hash"] == "0x" + "ab" * 32 and len(FAKE["sent"]) == 1


def test_a_send_waits_for_its_transaction_until_the_deadline(tmp_path, endpoint):
    import time
    FAKE["landed"] = "pending"
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    started = time.time()
    sent = send(tmp_path, endpoint, data["quote"], "own", _confirm_wait=7)
    assert sent["data"]["confirmation"] == "pending" and 4 <= time.time() - started < 20


@pytest.mark.parametrize("landed, confirmation", [("success", "confirmed"), ("reverted", "failed"),
                                                   ("pending", "pending")])
def test_a_solana_send_reports_whether_it_landed(tmp_path, endpoint, landed, confirmation):
    FAKE["landed"] = landed
    data = quote(tmp_path, endpoint, chain="solana-devnet", account=f"{MAIN}#0", to=SOL_SPARE, amount="0.01")
    sent = send(tmp_path, endpoint, data["quote"], "own")
    assert sent["ok"] and sent["data"]["confirmation"] == confirmation, sent
    if confirmation != "pending":
        assert sent["data"]["slot"] == 7
    if confirmation == "failed":
        assert "InstructionError" in sent["data"]["error"]


def test_seed_accounts_and_keys_sign_with_their_own_secret(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, account=f"{WORK}#0", to=OPS, amount="0.01")
    assert data["own"] is True and data["summary"]["from"] == WORK0
    assert send(tmp_path, endpoint, data["quote"], "own")["ok"]
    assert decode(tmp_path, "sepolia", FAKE["sent"][0])["from"] == WORK0
    data = quote(tmp_path, endpoint, account=KEY, to=OPS, amount="0.01")
    assert f"Address (key): {data['summary']['from']}" in data["card"]
    assert data["card"].endswith(f"--- To ---\nType: Your own\nProject: hermes\nName: HERMES_MAIN\n"
                                 f"Address #0: {OPS}\nMemo: main ops wallet")
    assert send(tmp_path, endpoint, data["quote"], "own")["ok"]
    assert decode(tmp_path, "sepolia", FAKE["sent"][1])["from"] == data["summary"]["from"]


def test_an_edited_or_expired_quote_is_refused(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    path = quote_file(tmp_path, data["quote"])
    stored = json.loads(path.read_text())
    edited = {**stored, "to": STRANGER, "build": {**stored["build"], "to": STRANGER}}
    path.write_text(json.dumps(edited))
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "changed after it was made" in reply["error"]
    expired = {**stored, "expires": stored["created"] - 1}
    expired["mac"] = remac(expired, MAIN_WORDS)
    path.write_text(json.dumps(expired))
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "expired" in reply["error"]
    assert FAKE["sent"] == []


def test_a_quote_whose_secret_is_gone_is_refused(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, account=f"{WORK}#0", to=OPS, amount="0.01")
    reply = send(tmp_path, endpoint, data["quote"], "own", _sources=[SOURCES[0]])
    assert reply["ok"] is False and "no longer in the Keychain" in reply["error"]


def test_verify_returns_the_authentic_cards_and_mac(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    verified = signer(tmp_path, endpoint, "verify", quote=data["quote"])["data"]
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    assert verified == {"quote": data["quote"], "chain": "sepolia", "kind": "transfer", "own": False,
                        "card": stored["card"], "card_short": stored["card_short"], "mac": stored["mac"]}


def test_another_quotes_file_under_this_id_is_refused(tmp_path, endpoint):
    benign = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    evil = quote(tmp_path, endpoint, to=STRANGER, amount="0.05")
    quote_file(tmp_path, benign["quote"]).write_text(quote_file(tmp_path, evil["quote"]).read_text())
    reply = signer(tmp_path, endpoint, "verify", quote=benign["quote"])
    assert reply["ok"] is False and "holds another quote" in reply["error"]


def test_a_send_must_present_the_approved_quotes_mac(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    reply = send(tmp_path, endpoint, data["quote"], "card", mac="0" * 64)
    assert reply["ok"] is False and "not the quote that was approved" in reply["error"]
    assert FAKE["sent"] == []


def test_clearing_the_consumed_mark_does_not_send_twice(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, to=STRANGER, amount="0.01")
    verified = signer(tmp_path, endpoint, "verify", quote=data["quote"])["data"]
    assert send(tmp_path, endpoint, data["quote"], "card", mac=verified["mac"])["ok"]
    path = quote_file(tmp_path, data["quote"])
    stored = json.loads(path.read_text())
    stored.pop("consumed")
    path.write_text(json.dumps(stored))  # the MAC still checks out: consumed is outside it
    for reply in (signer(tmp_path, endpoint, "verify", quote=data["quote"]),
                  send(tmp_path, endpoint, data["quote"], "card", mac=verified["mac"])):
        assert reply["ok"] is False and "already used" in reply["error"]
    assert len(FAKE["sent"]) == 1


def test_every_send_attempt_counts_on_its_own(tmp_path, endpoint):
    for _ in range(3):
        data = quote(tmp_path, endpoint, to=SPARE, amount="0.001")
        assert send(tmp_path, endpoint, data["quote"], "own")["ok"]
    rows = ledger(tmp_path)
    assert len({row["attempt"] for row in rows}) == 3 and all(len(row["attempt"]) == 16 for row in rows)


def test_an_op_stack_fee_includes_the_l1_data_fee(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, chain="base-sepolia", to=STRANGER, amount="0.01")
    # 21000 gas at 3 gwei, plus twice the oracle's 1e12 wei L1 fee
    assert data["summary"]["max_fee"] == "0.000065"
    assert quote(tmp_path, endpoint, to=STRANGER, amount="0.01")["summary"]["max_fee"] == "0.000063"


def test_each_rollups_extra_fees_are_in_the_stated_maximum(tmp_path, endpoint):
    # 21000 gas at 3 gwei is 0.000063 of the native coin everywhere; the rest is each chain's own
    assert quote(tmp_path, endpoint, chain="scroll", to=STRANGER, amount="0.01")["summary"]["max_fee"] == "0.000067"
    FAKE["operator_fee"] = 10 ** 7  # per gas: 21000 gas → 2.1e11
    assert quote(tmp_path, endpoint, chain="unichain-sepolia", to=STRANGER,
                 amount="0.01")["summary"]["max_fee"] == "0.00006521"
    # Mantle: the L1 fee times the oracle's token ratio (4000), in MNT, plus the operator fee
    mantle = quote(tmp_path, endpoint, chain="mantle-sepolia", to=STRANGER, amount="0.01")["summary"]
    assert mantle["max_fee"] == "0.00806321" and mantle["symbol"] == "MNT"


def test_an_operator_fee_that_cannot_be_read_never_shrinks_the_maximum(tmp_path, endpoint):
    FAKE["operator_fee"] = "busy"
    for chain in ("unichain-sepolia", "mantle-sepolia"):
        reply = signer(tmp_path, endpoint, "quote", account=f"{MAIN}#0", chain=chain, to=STRANGER, amount="0.01")
        assert reply["ok"] is False and "operator fee could not be read" in reply["error"], chain
    FAKE["operator_fee"] = None  # an oracle without the function: none on the OP Stack, an error on Mantle
    assert quote(tmp_path, endpoint, chain="unichain-sepolia", to=STRANGER, amount="0.01")["summary"]["max_fee"] \
        == "0.000065"
    reply = signer(tmp_path, endpoint, "quote", account=f"{MAIN}#0", chain="mantle-sepolia", to=STRANGER, amount="0.01")
    assert reply["ok"] is False and "operator fee could not be read" in reply["error"]


def test_the_fee_paid_counts_a_rollups_l1_and_operator_fees(tmp_path, endpoint):
    FAKE["operator_fee"] = 10 ** 7
    FAKE["receipt"] = {"l1Fee": hex(3 * 10 ** 12), "operatorFeeScalar": hex(10 ** 8)}
    data = quote(tmp_path, endpoint, chain="mantle-sepolia", to=SPARE, amount="0.01")
    sent = send(tmp_path, endpoint, data["quote"], "own")["data"]
    # 21000 gas at 1 gwei + the receipt's L1 fee + the oracle's operator fee for 21000 gas
    assert sent["fee_paid"] == "0.00002421 MNT" and "fee_note" not in sent
    data = quote(tmp_path, endpoint, chain="mantle-sepolia", to=SPARE, amount="0.02")
    FAKE["operator_fee"] = "busy"
    sent = send(tmp_path, endpoint, data["quote"], "own")["data"]
    assert sent["fee_paid"] == "0.000024 MNT" and "at least" in sent["fee_note"]
    for chain in ("linea", "zksync-sepolia", "gnosis-chiado", "sonic-testnet"):
        assert quote(tmp_path, endpoint, chain=chain, to=STRANGER, amount="0.01")["summary"]["max_fee"] == "0.000063"


def test_a_hermes_wallet_that_a_launch_receives_gets_a_warning(tmp_path, endpoint):
    sources = [dict(SOURCES[0], exposure="explicit"), dict(SOURCES[1], exposure="inject"),
               dict(SOURCES[3], exposure="inject")]
    data = signer(tmp_path, endpoint, "accounts", count=1, _sources=sources)["data"]
    warned = {w["source"]: w["warning"] for w in data.get("warnings", [])}
    assert set(warned) == {WORK}  # the watch-only wallet is not Hermes's to warn about
    assert warned[WORK] == ("its exposure is inject: a launch whose configuration names wallets/projectx/ would "
                            "receive it in its environment; the user runs `keystow edit "
                            "wallets/projectx/PROJECTX-HERMES --exposure explicit`")
    rows = {r["account"]: r for r in data["accounts"]}
    assert rows[f"{MAIN}#0"]["exposure"] == "explicit" and rows[f"{WORK}#0"]["exposure"] == "inject"


def test_a_protected_wallet_is_a_problem_and_signs_nothing(tmp_path, endpoint):
    protected = {**item(MAIN, "seed", None), "problem": "protected by Touch ID; Hermes does not read it",
                 "exposure": "protected"}
    data = signer(tmp_path, endpoint, "accounts", count=1, _sources=[protected, SOURCES[1]])["data"]
    assert {s["source"]: s["problem"] for s in data["skipped"]} == {MAIN: "protected by Touch ID; Hermes does not "
                                                                         "read it"}
    assert [row["account"] for row in data["accounts"]] == [f"{WORK}#0"]


def test_the_hourly_cap_counts_every_send(tmp_path, endpoint):
    for _ in range(10):
        data = quote(tmp_path, endpoint, to=SPARE, amount="0.001")
        assert send(tmp_path, endpoint, data["quote"], "own")["ok"]
    capped = signer(tmp_path, endpoint, "quote", account=f"{MAIN}#0", chain="sepolia", to=SPARE, amount="0.001")
    assert capped["ok"] is False and "10 transfers in the last hour" in capped["error"]


def test_bad_transfers_are_refused(tmp_path, endpoint):
    cases = [
        ({"token": "0x" + "12" * 20}, "no contract at that token address"),
        ({"chain": "dogechain"}, "unknown chain"),
        ({"to": OPS}, "sending account itself"),
        ({"to": USDC, "token": USDC}, "token contract itself"),
        ({"to": "0x" + "00" * 20}, "zero address"),
        ({"token": USDC, "amount": "0.0000001"}, "decimal places"),
        ({"amount": "-1"}, "above zero"),
        ({"token": "USDC"}, "token must be a token contract"),
    ]
    for fields, message in cases:
        reply = signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia", "to": SPARE,
                                                       "amount": "1", **fields})
        assert reply["ok"] is False and message in reply["error"], (fields, reply)


def test_a_rejected_broadcast_is_not_counted_and_a_lost_one_is(tmp_path, endpoint):
    FAKE["broadcast"] = "reject"
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "nonce too low" in reply["error"]
    assert ledger(tmp_path)[-1]["outcome"] == "rejected"
    FAKE["broadcast"] = "drop"
    data = quote(tmp_path, endpoint, to=SPARE, amount="0.01")
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "outcome is unknown" in reply["error"]
    assert ledger(tmp_path)[-1]["outcome"] == "unknown"


# --- Solana -------------------------------------------------------------------------------------

def test_a_sol_transfer_signs_the_quoted_lamports(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, chain="solana-devnet", to=SOL_SPARE, amount="0.25")
    assert data["own"] is True and data["summary"]["max_fee"] == "0.000005"
    assert send(tmp_path, endpoint, data["quote"], "own")["ok"]
    tx = decode(tmp_path, "solana-devnet", FAKE["sent"][0])
    assert tx["signers"] == [SOL_OPS] and tx["signatures_present"] == 1
    ix = tx["instructions"][0]
    assert ix["type"] == "transfer" and ix["from"] == SOL_OPS and ix["to"] == SOL_SPARE and ix["sol"] == "0.25"


# --- revoking an approval -------------------------------------------------------------------------

def raw_sol_instruction(raw: str) -> dict:
    """The one instruction of a sent Solana transaction: program, data hex, accounts as [key, signer, writable]."""
    script = ("import base64, json, sys; from solders.transaction import Transaction\n"
              "t = Transaction.from_bytes(base64.b64decode(sys.argv[1])); m = t.message; ix = m.instructions[0]\n"
              "keys = [str(k) for k in m.account_keys]; h = m.header; n = h.num_required_signatures\n"
              "w = lambda i: i < n - h.num_readonly_signed_accounts if i < n else "
              "i < len(keys) - h.num_readonly_unsigned_accounts\n"
              "print(json.dumps({'program': keys[ix.program_id_index], 'data': bytes(ix.data).hex(),\n"
              "  'accounts': [[keys[i], i < n, w(i)] for i in ix.accounts]}))")
    out = subprocess.run([str(PYTHON), "-c", script, raw], capture_output=True, text=True, timeout=30)
    return json.loads(out.stdout)


def compact_units(text: str) -> int:
    import html
    return len(html.escape(text).encode("utf-16-le")) // 2


def revoke(tmp_path, endpoint, **fields) -> dict:
    return signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia", "kind": "revoke",
                                                   **fields})


def test_an_unlimited_erc20_approval_is_set_to_zero_on_a_card(tmp_path, endpoint):
    FAKE["allowance"] = 2 ** 256 - 1
    reply = revoke(tmp_path, endpoint, token=USDC, spender=STRANGER)
    assert reply["ok"], reply
    data = reply["data"]
    assert data["own"] is False and data["summary"]["kind"] == "revoke"
    assert data["summary"]["revoke"] == {"standard": "erc20", "current": "unlimited"}
    card = data["card"]
    assert 'Revoke: the approval to spend "USDC" token (unlimited)' in card and f"Token: {USDC}" in card
    assert "--- Owner ---" in card and f"--- Spender ---\nAddress: {STRANGER}" in card and "Send:" not in card
    refused = send(tmp_path, endpoint, data["quote"], "own")
    assert refused["ok"] is False and "needs the approval card" in refused["error"] and FAKE["sent"] == []
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    tx = decode(tmp_path, "sepolia", FAKE["sent"][0])
    assert tx["from"] == OPS and tx["to"] == USDC and tx["value"] in (0, "0", "0 ETH")
    raw = tx.get("data") or tx.get("input") or ""
    assert tx["call"]["function"] == "approve" or raw.startswith("0x095ea7b3")
    assert list(tx["call"]["args"].values()) == [STRANGER, 0]
    assert ledger(tmp_path)[-1]["kind"] == "revoke"


def test_a_limited_allowance_shows_what_is_left(tmp_path, endpoint):
    FAKE["allowance"] = 25 * 10 ** 6
    data = revoke(tmp_path, endpoint, token=USDC, spender=STRANGER)["data"]
    assert data["summary"]["revoke"]["current"] == "25"


def test_an_nft_operator_approval_is_turned_off(tmp_path, endpoint):
    FAKE["operator"] = True
    data = revoke(tmp_path, endpoint, token=NFT, spender=STRANGER)["data"]
    assert data["summary"]["revoke"]["standard"] == "operator"
    assert "Revoke: the operator approval for every NFT of the collection" in data["card"]
    assert f"collection: {NFT}" in data["card"].lower() and "--- Operator ---" in data["card"]
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    tx = decode(tmp_path, "sepolia", FAKE["sent"][0])
    assert tx["to"].lower() == NFT
    assert tx["call"]["function"] == "setApprovalForAll" and list(tx["call"]["args"].values()) == [STRANGER, False]


def test_an_approval_that_cannot_be_read_is_never_called_absent(tmp_path, endpoint):
    FAKE["allowance"] = "busy"
    reply = revoke(tmp_path, endpoint, token=USDC, spender=STRANGER)
    assert reply["ok"] is False and "could not be read" in reply["error"] and "no approval" not in reply["error"]


def test_a_token_without_decimals_is_never_revoked_as_an_erc20(tmp_path, endpoint):
    FAKE.update(allowance=10 ** 6, decimals=None)
    reply = revoke(tmp_path, endpoint, token=USDC, spender=STRANGER)
    assert reply["ok"] is False and "no approval for that spender" in reply["error"]


@pytest.mark.parametrize("allowance, token", [(79228162514264337593543950335, USDC), (None, NFT)])
def test_a_mainnet_revoke_card_fits_discord_and_keeps_the_addresses(tmp_path, endpoint, allowance, token):
    FAKE.update(allowance=allowance or 0, operator=allowance is None, symbol="UNI")
    data = revoke(tmp_path, endpoint, chain="ethereum", token=token, spender=STRANGER)["data"]
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    assert compact_units(stored["card_short"]) <= 290 and compact_units(data["card"]) <= 480
    assert f": {STRANGER}" in stored["card_short"] and f": {OPS}" in stored["card_short"]
    assert stored["card_short"].startswith("MAINNET Revoke an approval on Ethereum")


@pytest.mark.parametrize("token", [USDC, NFT])
def test_there_is_nothing_to_revoke_without_a_current_approval(tmp_path, endpoint, token):
    reply = revoke(tmp_path, endpoint, token=token, spender=STRANGER)
    assert reply["ok"] is False and "no approval for that spender" in reply["error"]


def test_a_revoke_needs_a_token_and_a_hermes_wallet(tmp_path, endpoint):
    reply = revoke(tmp_path, endpoint, spender=STRANGER)
    assert reply["ok"] is False and "a revoke needs token" in reply["error"]
    FAKE["allowance"] = 10 ** 6
    reply = revoke(tmp_path, endpoint, account=f"{TEAM}#0", token=USDC, spender=STRANGER)
    assert reply["ok"] is False and "watch-only" in reply["error"]
    reply = revoke(tmp_path, endpoint, kind="swap", token=USDC, spender=STRANGER)
    assert reply["ok"] is False and "kind must be" in reply["error"]


def test_a_revoke_to_an_own_spender_still_asks(tmp_path, endpoint):
    FAKE["allowance"] = 10 ** 6
    data = revoke(tmp_path, endpoint, token=USDC, spender=SPARE)["data"]
    assert data["own"] is False and "Type: Your own" in data["card"]


def test_a_solana_delegate_is_revoked_on_a_card(tmp_path, endpoint):
    FAKE.update(token_ata_exists=True, delegate=True)
    reply = revoke(tmp_path, endpoint, chain="solana-devnet", token=DEV_USDC)
    assert reply["ok"], reply
    data = reply["data"]
    assert data["own"] is False and data["summary"]["to"] == SOL_STRANGER
    assert 'Revoke: the delegate of the "USDC" token account (5 left to move)' in data["card"]
    assert f"--- Delegate ---\nAddress: {SOL_STRANGER}" in data["card"]
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    tx = decode(tmp_path, "solana-devnet", FAKE["sent"][0])
    assert tx["signers"] == [SOL_OPS] and len(tx["instructions"]) == 1
    ix = raw_sol_instruction(FAKE["sent"][0])
    source = json.loads(quote_file(tmp_path, data["quote"]).read_text())["build"]["source_ata"]
    # SPL Token Revoke: instruction 5, [the token account (writable), the owner (signer; writable in the
    # message only because it also pays the fee)]
    assert ix == {"program": TOKEN, "data": "05", "accounts": [[source, False, True], [SOL_OPS, True, True]]}
    FAKE["delegate"] = False
    reply = revoke(tmp_path, endpoint, chain="solana-devnet", token=DEV_USDC)
    assert reply["ok"] is False and "no delegate to revoke" in reply["error"]


# --- sending an NFT ------------------------------------------------------------------------------

def nft(tmp_path, endpoint, **fields) -> dict:
    return signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia", "kind": "nft",
                                                   "token": NFT, "to": STRANGER, **fields})


def test_an_erc721_nft_is_sent_with_safe_transfer_from_on_a_card(tmp_path, endpoint):
    FAKE.update(nft="721", symbol="PUNK")
    reply = nft(tmp_path, endpoint, token_id="1234")
    assert reply["ok"], reply
    data = reply["data"]
    assert data["own"] is False and data["summary"]["nft"] == {"standard": "erc721", "token_id": "1234"}
    assert 'Send: NFT of "PUNK" (ERC-721)\nToken ID: 1234' in data["card"]
    assert f"Collection: {NFT}".lower() in data["card"].lower()
    assert "Type: External" in data["card"] and data["summary"]["usd"] is None
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    tx = decode(tmp_path, "sepolia", FAKE["sent"][0])
    assert tx["from"] == OPS and tx["to"].lower() == NFT
    assert tx["call"]["function"] == "safeTransferFrom" and list(tx["call"]["args"].values()) == [OPS, STRANGER, 1234]
    row = ledger(tmp_path)[-1]
    assert row["kind"] == "nft" and row["nft"] == {"standard": "erc721", "token_id": "1234"}


def test_an_erc1155_nft_sends_the_copies_asked_for(tmp_path, endpoint):
    FAKE.update(nft="1155", symbol="ITEM")
    data = nft(tmp_path, endpoint, token_id="0x07", amount="2")["data"]
    assert 'Send: 2 × NFT of "ITEM" (ERC-1155)\nToken ID: 7' in data["card"]
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    tx = decode(tmp_path, "sepolia", FAKE["sent"][0])
    assert tx["call"]["function"] == "safeTransferFrom"
    assert list(tx["call"]["args"].values())[:4] == [OPS, STRANGER, 7, 2]
    reply = nft(tmp_path, endpoint, token_id="7", amount="4")
    assert reply["ok"] is False and "holds 3 of NFT #7" in reply["error"]


@pytest.mark.parametrize("standard, amount", [("721", None), ("1155", "12")])
def test_a_long_token_id_stays_whole_on_the_card_and_its_ends_on_discord(tmp_path, endpoint, standard, amount):
    work0 = "0x9858EfFD232B4033E47d90003D41EC34EcaEda94"
    FAKE.update(nft=standard, symbol="STOREFRONT12", nft_owner=work0, nft_held=20)
    token_id = str(2 ** 256 - 1)  # 78 digits, like a storefront or ENS id
    fields = {"token_id": token_id, **({"amount": amount} if amount else {})}
    data = nft(tmp_path, endpoint, chain="ethereum", account=f"{WORK}#0", **fields)["data"]
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    short = stored["card_short"]
    assert compact_units(short) <= 290 and compact_units(data["card"]) <= 480
    assert f": {work0}" in short and f": {STRANGER}" in short and token_id[-18:] in short and token_id[:6] in short
    assert f"Token ID: {token_id}" in data["card"]  # the detailed card keeps the whole id


def test_nothing_is_ever_sent_to_hyperliquid_s_legacy_bridge(tmp_path, endpoint):
    cases = [{"chain": "arbitrum-sepolia", "to": HL_BRIDGE, "token": HL_USDC2},
             {"chain": "arbitrum-sepolia", "to": HL_BRIDGE}, {"chain": "sepolia", "to": HL_BRIDGE, "token": USDC},
             {"chain": "sepolia", "to": HL_BRIDGE_MAINNET}]
    for fields in cases:
        reply = signer(tmp_path, endpoint, "quote", account=f"{MAIN}#0", amount="10", **fields)
        assert reply["ok"] is False and "legacy deposit bridge" in reply["error"] and "kind deposit" in reply["error"]
    FAKE["nft"] = "721"
    reply = nft(tmp_path, endpoint, token_id="1", to=HL_BRIDGE)
    assert reply["ok"] is False and "NFT sent to it is lost" in reply["error"]


TESTNET_MESSENGER = "0x8FE6B999Dc680CcFDD5Bf7EB0974218be2542DAA"
TESTNET_FORWARDER = "02e39ecb8368b41bf68ff99ff351ac9864e5e2a2"


def ok_data(reply: dict) -> dict:
    assert reply["ok"], reply
    return reply["data"]


def deposit(tmp_path, endpoint, **fields) -> dict:
    return signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia", "kind": "deposit",
                                                  "amount": "10", "_iris": endpoint, "_api": endpoint,
                                                  "_hyperevm": endpoint, **fields})


def test_a_deposit_into_an_account_hypercore_lacks_shows_circle_s_opening_fee(tmp_path, endpoint):
    FAKE["hl_missing"], FAKE["opening"] = {STRANGER.lower()}, 100_000_000  # 1 USDC, set on the wallet
    data = ok_data(deposit(tmp_path, endpoint, chain="arbitrum", to=STRANGER))
    assert data["summary"]["deposit"]["opening_fee"] == "1" and data["summary"]["deposit"]["arrives"] == "8.743024"
    assert "Circle fee ≤ 0.256976 USDC + 1 new account (≥ 8.743024 arrives)" in data["card"]
    short = json.loads(quote_file(tmp_path, data["quote"]).read_text())["card_short"]
    assert "MAINNET Deposit 10 USDC Arbitrum One → Hyperliquid perp" in short and "+1 new acct" in short
    assert compact_units(short) <= 290
    FAKE["opening"] = 0  # the wallet charges nothing: no line, nothing kept
    data = ok_data(deposit(tmp_path, endpoint, chain="arbitrum", to=STRANGER))
    assert "opening_fee" not in data["summary"]["deposit"] and "new account" not in data["card"]
    FAKE["opening"] = 1_000_000_000  # 10 USDC: nothing would arrive
    reply = deposit(tmp_path, endpoint, chain="arbitrum", to=STRANGER)
    assert reply["ok"] is False and "deposit more" in reply["error"]


def test_a_hyperliquid_deposit_first_approves_exactly_the_amount_to_circle(tmp_path, endpoint):
    data = ok_data(deposit(tmp_path, endpoint))
    assert data["own"] is True and data["summary"]["deposit"]["step"] == "approve"
    assert data["summary"]["to"] == OPS and data["summary"]["asset_address"] == USDC
    assert data["summary"]["deposit"]["messenger"] == TESTNET_MESSENGER
    build = json.loads(quote_file(tmp_path, data["quote"]).read_text())["build"]
    assert build["to"].lower() == USDC.lower()  # approve(messenger, exactly 10 USDC) on the token
    assert build["data"] == "0x095ea7b3" + word(int(TESTNET_MESSENGER, 16)) + word(10_000_000)
    assert FAKE["iris_asked"] == ["/v2/burn/USDC/fees/0/19?forward=true&hyperCoreDeposit=true"]
    sent = send(tmp_path, endpoint, data["quote"], "own")
    assert sent["ok"] and "quote the same deposit again" in sent["data"]["next"]


def test_once_approved_a_deposit_burns_to_circle_s_forwarder_for_the_account(tmp_path, endpoint):
    FAKE["allowance"] = 10 ** 9
    data = ok_data(deposit(tmp_path, endpoint, dex="spot"))
    assert data["summary"]["deposit"] == {
        "step": "burn", "network": "testnet", "dex": "spot", "messenger": TESTNET_MESSENGER,
        "circle_fee": "0.256976", "arrives": "9.743024"}  # 1 bp of 10 USDC, rounded up, plus forwarding's high
    short = json.loads(quote_file(tmp_path, data["quote"]).read_text())["card_short"]
    assert "Deposit 10 USDC Sepolia → Hyperliquid spot" in short and compact_units(short) <= 290
    assert "Step 2/2 burn · fee ≤ 0.256976 · ≥ 9.743024 arrives" in short
    build = json.loads(quote_file(tmp_path, data["quote"]).read_text())["build"]
    assert build["to"].lower() == TESTNET_MESSENGER.lower() and build["data"].startswith("0x779b432d")
    hook = b"cctp-forward".ljust(24, b"\0").hex() + "00000000" + "00000018" + OPS[2:].lower() + "ffffffff"
    words = build["data"][10:]
    assert words[:64] == word(10_000_000) and words[64:128] == word(19)
    assert words[128:192] == TESTNET_FORWARDER.rjust(64, "0") and words[256:320] == TESTNET_FORWARDER.rjust(64, "0")
    assert words[192:256] == USDC[2:].lower().rjust(64, "0") and words[320:384] == word(256976)
    assert words[384:448] == word(1000) and word(56) + hook in words
    sent = send(tmp_path, endpoint, data["quote"], "own")
    assert sent["ok"] and "credits the Hyperliquid account" in sent["data"]["next"]
    rows = [json.loads(line) for line in (tmp_path / "state" / "ledger.jsonl").read_text().splitlines()]
    assert rows[-1]["kind"] == "deposit" and rows[-1]["deposit"]["step"] == "burn"  # kept after the quote goes
    FAKE["landed"] = "failed"  # a burn that reverted moved nothing: no promise of a credit
    again = ok_data(deposit(tmp_path, endpoint, dex="spot"))
    sent = send(tmp_path, endpoint, again["quote"], "own")
    assert sent["ok"] and sent["data"]["confirmation"] == "failed" and "next" not in sent["data"]


def test_a_deposit_into_someone_else_s_account_asks_and_what_cannot_arrive_is_refused(tmp_path, endpoint):
    data = ok_data(deposit(tmp_path, endpoint, to=STRANGER))
    card = data["card"]  # the card the user answers: whole, inside Telegram's budget
    assert data["own"] is False and "--- To (Hyperliquid account) ---\nType: External" in card
    assert "Deposit: 10 USDC from Sepolia(testnet) to Hyperliquid testnet perp" in card
    assert "Step 1/2: let Circle CCTP take exactly 10 USDC; nothing moves yet" in card
    assert "Circle fee ≤ 0.256976 USDC (≥ 9.743024 arrives)" in card and compact_units(card) <= 480
    reply = send(tmp_path, endpoint, data["quote"], "own")
    assert reply["ok"] is False and "needs the approval card" in reply["error"]
    FAKE["hl_missing"] = {STRANGER.lower()}
    cases = [({"to": STRANGER}, "exist on mainnet"), ({"amount": "1000.01"}, "at most 1000 testnet USDC"),
             ({"chain": "celo-sepolia"}, "chain Circle's CCTP carries USDC on"),
             ({"token": NFT}, "leave token out"), ({"dex": "vault"}, "perp (default) or spot"),
             ({"to": "0x" + "00" * 20}, "Hyperliquid account's 0x address"), ({"amount": "0.25"}, "deposit more")]
    for fields, message in cases:
        reply = deposit(tmp_path, endpoint, **fields)
        assert reply["ok"] is False and message in reply["error"], (fields, reply)
    FAKE["iris"] = "down"
    reply = deposit(tmp_path, endpoint)
    assert reply["ok"] is False and "fee service could not be read" in reply["error"]


CARD_PROBE = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import signer
quote = json.loads(sys.stdin.read())
short = signer.card_short(quote, signer.Words())
print(json.dumps({"short": short, "units": signer.card_units(short), "budget": signer.SHORT_BUDGET}))
"""


def test_a_compact_card_over_budget_sheds_context_never_an_address(tmp_path):
    quote = {"chain": "arbitrum", "asset": "0xaf88d065e77c8cc2239327c5edb3a432268e5831", "kind": "transfer",
             "amount": "10000", "symbol": "USDC", "usd": 10000.0, "own": False, "to_party": None,
             "asset_address": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
             "account": "projectx/operations-desk/HERMES_TREASURY#0", "from": OPS, "to": STRANGER,
             "max_fee": "0.00018", "id": "q0000000a"}
    proc = subprocess.run([str(PYTHON), "-c", CARD_PROBE, str(SIGNER.parent)], input=json.dumps(quote),
                          capture_output=True, text=True, timeout=60,
                          env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    found = json.loads(proc.stdout)
    short = found["short"]
    assert found["units"] <= found["budget"], short
    assert OPS in short and STRANGER in short and "0xaf88d065" in short


def test_an_nft_to_an_own_wallet_runs_without_a_card(tmp_path, endpoint):
    FAKE["nft"] = "721"
    data = nft(tmp_path, endpoint, token_id="1", to=SPARE)["data"]
    assert data["own"] is True and "Type: Your own" in data["card"]
    assert send(tmp_path, endpoint, data["quote"], "own")["ok"]


@pytest.mark.parametrize("fake, fields, message", [
    ({"nft": "721", "nft_owner": STRANGER}, {"token_id": "1"}, "does not own NFT #1"),
    ({"nft": "721"}, {"token_id": "1", "amount": "2"}, "an ERC-721 NFT is one token"),
    ({"nft": "721"}, {"token_id": "one"}, "token_id must be"),
    ({"nft": "721"}, {}, "token_id must be"),
    ({"nft": None}, {"token_id": "1"}, "neither an ERC-721 nor an ERC-1155"),
    ({"nft": "721", "nft_refused": True}, {"token_id": "1"}, "non ERC721Receiver"),
    ({"nft": "721"}, {"token_id": "1", "to": NFT}, "collection's contract itself"),
])
def test_what_is_refused_before_an_nft_card(tmp_path, endpoint, fake, fields, message):
    FAKE.update(fake)
    reply = nft(tmp_path, endpoint, **fields)
    assert reply["ok"] is False and message in reply["error"], reply
    assert FAKE["sent"] == []


def test_an_nft_needs_its_collection_and_a_hermes_wallet(tmp_path, endpoint):
    FAKE["nft"] = "721"
    reply = nft(tmp_path, endpoint, token=None, token_id="1")
    assert reply["ok"] is False and "an NFT needs token" in reply["error"]
    reply = nft(tmp_path, endpoint, account=f"{TEAM}#0", token_id="1")
    assert reply["ok"] is False and "watch-only" in reply["error"]


def test_a_plain_solana_nft_is_sent_as_its_one_token(tmp_path, endpoint):
    FAKE["token_ata_exists"] = True
    reply = nft(tmp_path, endpoint, chain="solana-devnet", token=SOL_NFT, to=SOL_FRIEND)
    assert reply["ok"], reply
    data = reply["data"]
    assert data["summary"]["nft"] == {"standard": "spl", "token_id": SOL_NFT} and data["summary"]["amount"] == "1"
    assert 'Send: NFT of "?" (SPL)' in data["card"] and f"Mint: {SOL_NFT}" in data["card"]
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    ix = raw_sol_instruction(FAKE["sent"][0])
    # SPL transferChecked (12) of 1 base unit with 0 decimals
    assert ix["program"] == TOKEN and ix["data"] == "0c" + (1).to_bytes(8, "little").hex() + "00"


@pytest.mark.parametrize("fake, fields, message", [
    ({"frozen": True}, {}, "programmable NFT"),
    ({"nft_supply": "1000"}, {}, "not a single NFT"),
    ({}, {"token": DEV_USDC}, "not a single NFT"),
    ({}, {"token_id": "1"}, "a Solana NFT is its mint"),
])
def test_what_is_refused_before_a_solana_nft_card(tmp_path, endpoint, fake, fields, message):
    FAKE.update(token_ata_exists=True, **fake)
    reply = nft(tmp_path, endpoint, **{"chain": "solana-devnet", "token": SOL_NFT, "to": SOL_FRIEND, **fields})
    assert reply["ok"] is False and message in reply["error"], reply


def test_a_solana_keypair_signs_as_its_own_account(tmp_path, endpoint):
    made = subprocess.run([str(PYTHON), "-c", "from solders.keypair import Keypair; k = Keypair.from_seed(bytes([7]) * 32);"
                           "print(str(k)); print(k.pubkey())"], capture_output=True, text=True, timeout=30).stdout.split()
    sources = SOURCES + [item("hermes/SOL_HERMES", "key", made[0])]
    rows = {r["account"]: r for r in signer(tmp_path, endpoint, "accounts", count=1, _sources=sources)["data"]["accounts"]}
    assert rows["hermes/SOL_HERMES"]["solana"] == made[1]
    data = quote(tmp_path, endpoint, _sources=sources, account="hermes/SOL_HERMES", chain="solana-devnet", to=SOL_OPS,
                 amount="0.25")
    assert data["own"] is True and data["summary"]["from"] == made[1]


def test_an_spl_transfer_creates_the_recipients_token_account(tmp_path, endpoint):
    data = quote(tmp_path, endpoint, chain="solana-devnet", to=SOL_STRANGER, amount="2.5", token=DEV_USDC)
    assert data["own"] is False and f"Token: {DEV_USDC}" in data["card"]
    assert data["summary"]["max_fee"] == "0.00204428"  # signature fee + the new token account's rent
    assert send(tmp_path, endpoint, data["quote"], "card")["ok"]
    create, move = decode(tmp_path, "solana-devnet", FAKE["sent"][0])["instructions"]
    assert create["name"] == "Associated Token Account" and create["accounts"][2] == SOL_STRANGER
    assert move["type"] == "transferChecked" and move["amount"] == 2_500_000 and move["decimals"] == 6
    assert move["mint"] == DEV_USDC and move["authority"] == SOL_OPS


def test_a_token_account_is_not_a_recipient(tmp_path, endpoint):
    FAKE["token_ata_exists"] = True
    reply = signer(tmp_path, endpoint, "quote", account=f"{MAIN}#0", chain="solana-devnet", to=SOL_STRANGER,
                   amount="0.5")
    assert reply["ok"] is False and "token account" in reply["error"]


# --- the cards in Japanese -----------------------------------------------------------------------

DETAILED_PROBE = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import signer
quote = json.loads(sys.stdin.read())
detailed = {"revoke": signer.revoke_card, "deposit": signer.deposit_card}.get(quote["kind"], signer.card)
print(detailed(quote, signer.Words("ja")), end="")
"""


def in_japanese(tmp_path, endpoint, **fields) -> tuple[str, str]:
    """(the detailed card whole, even where the reply shows the compact one, the compact card) of a quote."""
    data = ok_data(signer(tmp_path, endpoint, "quote", **{"account": f"{MAIN}#0", "chain": "sepolia",
                                                          "language": "ja", **fields}))
    stored = json.loads(quote_file(tmp_path, data["quote"]).read_text())
    japanese.check(data["card"], stored["card_short"])
    proc = subprocess.run([str(PYTHON), "-c", DETAILED_PROBE, str(SIGNER.parent)], input=json.dumps(stored),
                          capture_output=True, text=True, timeout=60, env=_env(tmp_path))
    assert proc.returncode == 0, proc.stderr
    assert japanese.english_left(proc.stdout) == [], proc.stdout
    return proc.stdout, stored["card_short"]


@pytest.mark.parametrize("fields, parts, short_parts", [
    ({"chain": "base", "to": STRANGER, "amount": "0.01"},
     ("チェーン: Base（本番）\n送る: 0.01 ETH\n手数料: 最大 ", "--- 送り元 ---\nプロジェクト: hermes\n名前: HERMES_MAIN",
      f"--- 送り先 ---\n種類: 外部\nアドレス: {STRANGER}", "まで有効"),
     ("本番 送る 0.01 ETH（Base）", f"送り元 {MAIN}#0: {OPS}", f"送り先（外部）: {STRANGER}", "手数料 最大 ")),
    ({"to": SPARE, "amount": "0.01", "token": USDC},
     ("チェーン: Sepolia（テストネット）", f"トークン: {USDC}\n送る: 0.01 \"USDC\" トークン", "種類: 自分の財布",
      "メモ: main ops wallet"),
     (f"送り先（自分）: {SPARE}",)),
], ids=["native", "token"])
def test_a_transfer_reads_in_japanese(tmp_path, endpoint, fields, parts, short_parts):
    detailed, short = in_japanese(tmp_path, endpoint, **fields)
    for part in parts:
        assert part in detailed, part
    for part in short_parts:
        assert part in short, part


@pytest.mark.parametrize("standard, fields, parts", [
    ("721", {"token_id": "1234"}, (f"コレクション: {NFT}", "送る: \"USDC\" の NFT（ERC-721）", "トークン番号: 1234")),
    ("1155", {"token_id": "7", "amount": "2"}, ("送る: 2 × \"USDC\" の NFT（ERC-1155）",)),
    (None, {"chain": "solana-devnet", "token": SOL_NFT, "to": SOL_FRIEND},
     (f"ミント: {SOL_NFT}", "送る: \"?\" の NFT（SPL）")),
], ids=["erc721", "erc1155", "spl"])
def test_an_nft_transfer_reads_in_japanese(tmp_path, endpoint, standard, fields, parts):
    FAKE.update(nft=standard, token_ata_exists=standard is None)
    detailed, short = in_japanese(tmp_path, endpoint, **{"kind": "nft", "token": NFT, "to": STRANGER, **fields})
    for part in parts:
        assert part.lower() in detailed.lower(), part
    assert "送る " in short and "NFT" in short


@pytest.mark.parametrize("fake, fields, step, parts", [
    ({}, {}, "1/2 許可だけ",
     ("入金: 10 USDC · Sepolia（テストネット）から\nHyperliquid テストネット（先物）へ",
      "手順 1/2: Circle に 10 USDC だけ許可", "Circle の手数料: 最大 0.256976 USDC\n届く額: 9.743024 以上",
      "--- 送り先（Hyperliquid の口座） ---\n種類: 外部")),
    ({"hl_missing": {STRANGER.lower()}, "opening": 100_000_000}, {"chain": "arbitrum", "dex": "spot"}, "1/2 許可だけ",
     ("Arbitrum One（本番）", "Hyperliquid 本番（現物）へ", "USDC + 新しい口座 1\n")),
    ({"allowance": 10 ** 9}, {}, "2/2 送る", ("手順 2/2: 送ります（Circle CCTP）\nHyperliquid の口座に入ります",)),
], ids=["approve", "with an opening fee", "burn"])
def test_a_deposit_step_reads_in_japanese(tmp_path, endpoint, fake, fields, step, parts):
    FAKE.update(fake)
    detailed, short = in_japanese(tmp_path, endpoint, kind="deposit", to=STRANGER, amount="10", _iris=endpoint,
                                  _api=endpoint, _hyperevm=endpoint, **fields)
    for part in parts:
        assert part in detailed, part
    assert step in short and f"送り先（外部）: {STRANGER}" in short


@pytest.mark.parametrize("fake, fields, parts, side", [
    ({"allowance": 2 ** 256 - 1}, {"token": USDC, "spender": STRANGER},
     ("取り消し: \"USDC\" を使う許可\n許可している量: 無制限", "--- 使える相手 ---"), "使える相手"),
    ({"operator": True}, {"token": NFT, "spender": STRANGER},
     ("対象: コレクションの NFT すべて", "--- 動かせる相手 ---"), "動かせる相手"),
    ({"token_ata_exists": True, "delegate": True}, {"chain": "solana-devnet", "token": DEV_USDC},
     ("取り消し: \"USDC\" の代理人の指定\n残り 5 まで動かせます", f"ミント: {DEV_USDC}", "--- 代理の相手 ---"),
     "代理の相手"),
], ids=["allowance", "operator", "delegate"])
def test_a_revoke_reads_in_japanese(tmp_path, endpoint, fake, fields, parts, side):
    FAKE.update(fake)
    detailed, short = in_japanese(tmp_path, endpoint, kind="revoke", **fields)
    for part in (*parts, "--- 持ち主 ---"):
        assert part in detailed, part
    assert short.startswith("許可の取り消し（") and f"{side}: " in short and "持ち主 " in short
