"""The Hyperliquid trader end to end in the web3 venv, against a fake /info and /exchange (no network,
no Keychain). The wallet is Hardhat's public test mnemonic, passed as ``_sources`` under
``WEB3_ENGINE_TEST``; nobody's funds."""

from __future__ import annotations

from datetime import datetime
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import threading
import time

import pytest

HERMES = Path(__file__).resolve().parents[4]
RUNTIME_ROOT = Path(os.environ.get("HERMES_LOCAL") or Path.home() / ".hermes" / "local")
PYTHON = RUNTIME_ROOT / "web3" / "venv" / "bin" / "python"
TRADER = HERMES / "plugins" / "web3" / "_shared" / "hl_trader.py"

pytestmark = pytest.mark.skipif(not PYTHON.exists(), reason="web3 engine venv not installed (scripts/web3.sh install)")

MAIN_WORDS = "test test test test test test test test test test test junk"
TEAM_WORDS = "legal winner thank year wave sausage worth useful legal winner thank yellow"
MAIN, TEAM = "hermes/HERMES_MAIN", "team/PROD_MNEMONIC"
OPS = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"  # MAIN #0
USER = OPS.lower()
SPARE = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"  # MAIN #1: own
STRANGER = "0x5e5E5e5e5E5e5E5E5e5E5E5e5e5E5E5E5e5E5E5e"
USDC_ID = "0x6d1e7cde53ba9467b783cb7c530ce054"
HYPE_ID = "0x0d01dc56dcaaca66ad901c959b4011ec"


def units(text: str) -> int:
    """A card's length as the approval surfaces count it: HTML-escaped, in UTF-16 units."""
    return len(html.escape(text).encode("utf-16-le")) // 2


def hl_card(stored: dict, language: str = "en") -> str:
    """The detailed card of a stored quote, with every memo, even where its reply shows the compact one."""
    probe = ("import json, sys; sys.path.insert(0, sys.argv[1]); import hl_trader; "
             "print(hl_trader.card(json.load(sys.stdin), hl_trader.Words(sys.argv[2])))")
    proc = subprocess.run([str(PYTHON), "-c", probe, str(TRADER.parent), language], input=json.dumps(stored),
                          capture_output=True, text=True, timeout=60,
                          env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


_spec = importlib.util.spec_from_file_location("web3_japanese_cards", Path(__file__).with_name("japanese.py"))
japanese = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(japanese)


def item(source, value):
    project, name = source.split("/")
    return {"id": source, "project": project, "name": name, "label": "mnemonic-phrase", "role": "seed",
            "exposure": "explicit", "value": value, "memo": None}


SOURCES = [item(MAIN, MAIN_WORDS), item(TEAM, TEAM_WORDS)]
VENUE: dict = {}
SEEN: list[dict] = []


def reset():
    VENUE.clear()
    VENUE.update({"meanwhile": {}, "positions": {"ETH": "-1.5"},
                  "leverage": {"BTC": {"type": "cross", "value": 10}, "ETH": {"type": "isolated", "value": 5}},
                  "exchange": "ok", "busy": set(), "open_orders": [], "withdrawable": "100", "mode": "default", "after_margin": None,
                  "missing": set(), "cctp_fee": {0: 1_200_000},  # Circle's fee by domain, micro-USDC
                  "equity": "75", "unrealized": "0",  # the perp account's value, and a position's open result
                  "spot": [("USDC", 0, "30", "5"), ("HYPE", 1, "2.5", "0"), ("DUP", 3, "5", "0"),
                           ("LONG", 4, "1.0000000001", "0"),
                           ("A_DEPLOYER_CHOSE_THIS_VERY_LONG_TOKEN_NAME", 6, "9", "0")]})
    SEEN.clear()


def info(body):
    if body.get("jsonrpc"):  # HyperEVM: Circle's withdrawal fee to a CCTP domain (0.2 USDC unless set)
        call = body["params"][0]
        assert call["data"].startswith("0xe26f7d23") and int(call["data"][10:74], 16) == 1  # with forwarding
        if VENUE["cctp_fee"].get("fail"):
            return {"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32000, "message": "upstream down"}}
        fee = VENUE["cctp_fee"].get(int(call["data"][74:], 16), 200_000)
        return {"jsonrpc": "2.0", "id": body["id"], "result": f"0x{fee:064x}"}
    kind = body.get("type")
    if kind == "perpDexs":
        return [None]
    if kind == "metaAndAssetCtxs":
        return [{"universe": [{"name": "BTC", "szDecimals": 5, "maxLeverage": 40},
                              {"name": "ETH", "szDecimals": 4, "maxLeverage": 25}]},
                [{"markPx": "99000", "midPx": "100000"}, {"markPx": "2500", "midPx": "2500.05"}]]
    if kind == "spotMetaAndAssetCtxs":
        return [{"universe": [{"tokens": [1, 0], "name": "@107", "index": 107, "isCanonical": False}],
                 "tokens": [{"name": "USDC", "szDecimals": 8, "weiDecimals": 8, "index": 0, "tokenId": USDC_ID},
                            {"name": "HYPE", "szDecimals": 2, "weiDecimals": 8, "index": 1, "tokenId": HYPE_ID},
                            {"name": "DUP", "szDecimals": 0, "weiDecimals": 0, "index": 2, "tokenId": "0x" + "d1" * 16},
                            {"name": "DUP", "szDecimals": 0, "weiDecimals": 0, "index": 3, "tokenId": "0x" + "d2" * 16},
                            {"name": "LONG", "szDecimals": 2, "weiDecimals": 10, "index": 4, "tokenId": "0x" + "e4" * 16},
                            # a deployer's look-alike: the venue's USDC is token 0, never found by name
                            {"name": "USDC", "szDecimals": 2, "weiDecimals": 8, "index": 5,
                             "tokenId": "0x" + "f5" * 16},
                            {"name": "A_DEPLOYER_CHOSE_THIS_VERY_LONG_TOKEN_NAME", "szDecimals": 2, "weiDecimals": 8,
                             "index": 6, "tokenId": "0x" + "f6" * 16}]},
                [{"coin": "@107", "markPx": "40", "midPx": "40"}]]
    if kind == "clearinghouseState":
        marks = {"BTC": 99000, "ETH": 2500}
        return {"assetPositions": [{"position": {"coin": c, "szi": s, "positionValue": str(abs(float(s)) * marks[c]),
                                                 "unrealizedPnl": VENUE["unrealized"]}}
                                   for c, s in VENUE["positions"].items()], "withdrawable": VENUE["withdrawable"],
                "marginSummary": {"accountValue": VENUE["equity"]}}
    if kind == "spotClearinghouseState":
        found = {"balances": [{"coin": c, "token": i, "total": t, "hold": h} for c, i, t, h in VENUE["spot"]]}
        if VENUE["after_margin"] is not None:
            found["tokenToAvailableAfterMaintenance"] = [[0, VENUE["after_margin"]]]
        return found
    if kind == "userAbstraction":
        return VENUE["mode"]
    if kind == "userRole":
        return {"role": "missing" if body["user"] in VENUE["missing"] else "user"}
    if kind == "frontendOpenOrders":
        return VENUE["open_orders"]
    if kind == "activeAssetData":
        return {"leverage": VENUE["leverage"].get(body["coin"])}
    if kind == "orderStatus":
        if body["oid"] in (42, "0x" + "42" * 16):
            return {"status": "order", "order": {"status": "open", "order": {
                "coin": "ETH", "side": "B", "limitPx": "2400", "sz": "1", "oid": 42, "orderType": "Limit",
                "reduceOnly": False, "tif": "Gtc", "cloid": "0x" + "42" * 16}}}
        if body["oid"] == 43:
            return {"status": "order", "order": {"status": "filled", "order": {"coin": "ETH", "oid": 43}}}
        return {"status": "unknownOid"}
    return None


def exchange(body):
    mode = VENUE["exchange"]
    if mode == "429":
        return 429, None
    if mode == "err":
        return 200, {"status": "err", "response": "Insufficient margin to place order."}
    if mode == "502":
        return 502, None
    if mode == "odd":
        return 200, {"status": "maybe"}
    if mode == "corrupt":
        return 200, {"status": "ok", "response": {"type": "order", "data": {"statuses": "corrupt"}}}
    action = body["action"]
    if action["type"] == "order":
        legs = []
        for order in action["orders"]:
            if "limit" in order["t"] and order["t"]["limit"]["tif"] == "Ioc":
                legs.append({"filled": {"totalSz": order["s"], "avgPx": order["p"], "oid": 7}})
            elif "trigger" in order["t"]:
                legs.append(VENUE.get("waiting", "waitingForTrigger"))  # a TP/SL leg the venue accepted
            else:
                legs.append({"resting": {"oid": 8}})
        return 200, {"status": "ok", "response": {"type": "order", "data": {"statuses": legs}}}
    if action["type"] in ("cancel", "cancelByCloid"):
        return 200, {"status": "ok", "response": {"type": "cancel", "data": {"statuses": ["success"]}}}
    return 200, {"status": "ok", "response": {"type": "default"}}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append({"path": self.path, "body": body})
        VENUE["meanwhile"].get(body.get("type"), lambda: None)()  # what happens while this is read
        if body.get("type") in VENUE["busy"]:  # refused once for its rate
            VENUE["busy"].remove(body["type"])
            code, reply = 429, None
        else:
            code, reply = exchange(body) if self.path == "/exchange" else (200, info(body))
        out = json.dumps(reply).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def api():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def run(api, tmp_path):
    reset()
    state = tmp_path / "web3-wallet"

    def call(op, **fields):
        payload = {"op": op, "state": str(state), "_sources": SOURCES, "_api": api, "_hyperevm": api, **fields}
        env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8", "WEB3_ENGINE_TEST": "1"}
        proc = subprocess.run([str(PYTHON), str(TRADER)], input=json.dumps(payload), capture_output=True, text=True,
                              timeout=90, env=env)
        return json.loads(proc.stdout)

    call.state = state
    return call


def ok(reply):
    assert reply["ok"], reply
    return reply["data"]


def quote(run, **fields):
    return ok(run("quote", account=f"{MAIN}#0", network="testnet", **fields))


def exchanged():
    return [s["body"] for s in SEEN if s["path"] == "/exchange"]


def submit(run, quote_id, approval):
    mac = ok(run("verify", quote=quote_id))["mac"]
    return run("submit", quote=quote_id, approval=approval, mac=mac)


# --- quotes -------------------------------------------------------------------------------------

def test_a_market_buy_is_rounded_to_the_venue_and_needs_the_card(run):
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    assert q["effect"] == "increase" and q["address"] == OPS
    s = q["summary"]
    assert s["price"] == "101000" and s["tif"] == "Ioc" and s["size"] == "0.00099"  # 100 / 101000, 5 decimals
    assert s["held"] == "0" and s["leverage"] == {"type": "cross", "value": 10}
    assert q["card"].startswith("Hyperliquid testnet · Order\n⚠️ Can add exposure\n"
                                "Buy: 0.00099 BTC perp · market\nPrice: worst 101000\n") and OPS in q["card"]
    assert len(s["cloids"]) == 1 and s["cloids"][0].startswith("0x") and len(s["cloids"][0]) == 34


def test_a_limit_order_takes_the_tick_and_tp_sl_legs(run):
    q = quote(run, coin="ETH", side="long", size="0.123456", price="2412.345", tp="2600", sl="2300.004")
    s = q["summary"]
    assert s["price"] == "2412.3" and s["size"] == "0.1234" and s["tif"] == "Gtc"
    assert [(leg["leg"], leg["trigger"], leg["worst"]) for leg in s["legs"]] == [("tp", "2600", "2340"),
                                                                               ("sl", "2300", "2070")]
    assert len(s["cloids"]) == 3 and q["effect"] == "increase"
    # what is signed comes first, the account's context after it
    assert "Price: 2412.3 Gtc\nTP: trigger 2600 → worst 2340\nSL: trigger 2300 → worst 2070\nValue: ≈" \
        in q["card"]
    # a caller that must find the order again names it; its legs keep their own ids
    named = quote(run, coin="ETH", side="long", size="0.1", price="2412", sl="2300", cloid="0x" + "AB" * 16)
    assert named["summary"]["cloids"][0] == "0x" + "ab" * 16 and named["summary"]["cloids"][1] != "0x" + "ab" * 16
    bad = run("quote", account=f"{MAIN}#0", network="testnet", coin="ETH", side="long", size="0.1", price="2412",
              cloid="0x12")
    assert not bad["ok"] and "32 hex digits" in bad["error"]


@pytest.mark.parametrize("fields, size, notional", [
    # a lot of ETH is 0.0001: at 4925, rounding down takes 10.15 USDC to 9.85
    ({"coin": "ETH", "side": "sell", "usd": "10.15", "price": "4925"}, "0.0021", "10.34"),
    ({"coin": "ETH", "side": "sell", "usd": "10", "price": "4925"}, "0.0021", "10.34"),
    ({"coin": "ETH", "side": "sell", "usd": "10.15", "price": "5000"}, "0.002", "10"),  # needs no lot more
    ({"coin": "BTC", "side": "buy", "usd": "10", "type": "market"}, "0.0001", "10.1"),
    ({"coin": "HYPE/USDC", "side": "buy", "usd": "10.15", "price": "39.4"}, "0.26", "10.24"),
    ({"coin": "ETH", "side": "buy", "usd": "10.15", "price": "4925", "reduce_only": True}, "0.002", "9.85"),
], ids=["just over", "at the minimum", "exact", "market", "spot", "reduce-only"])
def test_an_order_in_usd_the_lot_rounding_took_under_the_minimum_takes_a_lot_more(run, fields, size, notional):
    q = quote(run, **fields)
    assert (q["summary"]["size"], q["summary"]["notional"]) == (size, notional)
    assert f" {size} " in q["card"] and f"Value: ≈ {notional} USDC" in q["card"]


@pytest.mark.parametrize("fields, needle", [
    ({"usd": "9.99", "price": "4925"}, "value is 9.85 USDC; the venue's minimum is 10"),
    ({"size": "0.002", "price": "4925"}, "value is 9.85 USDC; the venue's minimum is 10"),
    ({"usd": "10.15", "price": "200000"}, "rounds to zero"),  # one lot alone is 20 USDC: none is taken for it
    ({"usd": "10.15", "price": "90000"}, "value is 9 USDC; the venue's minimum is 10"),  # two are 18, not about 10
], ids=["under 10 asked", "a size", "under one lot", "a lot worth much"])
def test_the_extra_lot_is_only_for_an_order_of_at_least_the_minimum(run, fields, needle):
    reply = run("quote", account=f"{MAIN}#0", network="testnet", coin="ETH", side="sell", **fields)
    assert not reply["ok"] and needle in reply["error"], reply


def test_the_mandate_counts_the_extra_lot(run):
    VENUE["positions"] = {}
    fields = {"coin": "ETH", "side": "sell", "usd": "10.15", "price": "4925"}
    mandate(run, markets=["ETH"], max_order_usd="10.15")
    found = verdict(run, quote(run, **fields)["quote"])
    assert (found["fits"], found["reason"]) == (False, "this order is worth 10.34 USDC, above the mandate's 10.15")
    mandate(run, markets=["ETH"], max_order_usd="10.35")
    q = quote(run, **fields)
    assert verdict(run, q["quote"])["fits"] is True and ok(submit(run, q["quote"], "mandate"))["submitted"] is True
    assert exchanged()[0]["action"]["orders"][0]["s"] == "0.0021"


@pytest.mark.parametrize("fields, needle", [
    ({"coin": "ETH", "side": "buy", "size": "1", "price": "2400", "sl": "2500"}, "stop-loss of a long sits below"),
    ({"coin": "ETH", "side": "sell", "size": "1", "price": "2400", "tp": "2500"}, "take-profit of a short sits below"),
    ({"coin": "BTC", "side": "buy", "usd": "5", "type": "market"}, "minimum is 10"),
    ({"coin": "BTC", "side": "buy", "size": "0.000001", "type": "market"}, "rounds to zero"),
    ({"coin": "BTC", "side": "buy", "size": "1", "usd": "100"}, "one of them"),
    ({"coin": "BTC", "side": "buy", "size": "0.01", "type": "market", "slippage": "0.2"}, "at most 0.05"),
    ({"coin": "BTC", "side": "buy", "size": "0.01", "type": "market", "price": "1"}, "takes no price"),
    ({"coin": "BTC", "side": "up", "size": "0.01"}, "side is buy or sell"),
    ({"coin": "HYPE/USDC", "side": "sell", "size": "1", "price": "40", "reduce_only": True}, "no reduce-only"),
    ({"coin": "DOGE", "side": "buy", "size": "1", "price": "1"}, "no perp 'DOGE'"),
    ({"kind": "close", "coin": "BTC"}, "holds no BTC position"),
    ({"kind": "leverage", "coin": "BTC", "leverage": 41}, "from 1 to 40"),
    ({"kind": "margin", "coin": "BTC", "amount": "5"}, "holds no BTC position"),
    ({"kind": "cancel", "oid": 43}, "is filled, not open"),
    ({"kind": "swap"}, "kind is one of"),
])
def test_what_the_venue_would_refuse_is_refused_at_quote_time(run, fields, needle):
    reply = run("quote", account=f"{MAIN}#0", network="testnet", **fields)
    assert not reply["ok"] and needle in reply["error"], reply


def test_only_a_hermes_wallet_trades(run):
    reply = run("quote", account=f"{TEAM}#0", network="testnet", coin="BTC", side="buy", usd="100", type="market")
    assert not reply["ok"] and "watch-only" in reply["error"]
    reply = run("quote", account=f"{MAIN}#0", network="devnet", coin="BTC", side="buy", usd="100")
    assert not reply["ok"] and "mainnet or testnet" in reply["error"]


@pytest.mark.parametrize("fields, effect", [
    ({"kind": "close", "coin": "ETH"}, "reduce"),
    ({"kind": "tpsl", "coin": "ETH", "sl": "2700"}, "reduce"),
    ({"coin": "ETH", "side": "buy", "size": "0.5", "price": "2400", "reduce_only": True}, "reduce"),
    ({"kind": "cancel", "oid": "42"}, "reduce"),
    ({"kind": "leverage", "coin": "ETH", "leverage": 3}, "increase"),  # unconditional at the venue: always asks
    ({"kind": "leverage", "coin": "ETH", "leverage": 8}, "increase"),
    ({"kind": "leverage", "coin": "ETH", "leverage": 3, "margin_mode": "cross"}, "increase"),
    ({"kind": "margin", "coin": "ETH", "amount": "5"}, "reduce"),
    ({"kind": "margin", "coin": "ETH", "amount": "5", "remove": True}, "increase"),
    ({"kind": "modify", "oid": 42, "price": "2410"}, "increase"),
    ({"coin": "HYPE/USDC", "side": "sell", "size": "1", "price": "40"}, "increase"),
])
def test_the_effect_follows_what_the_action_can_do(run, fields, effect):
    assert quote(run, **fields)["effect"] == effect


def test_close_and_tpsl_work_on_the_position_held(run):
    close = quote(run, kind="close", coin="ETH")["summary"]
    assert close["is_buy"] is True and close["size"] == "1.5" and close["reduce_only"] is True
    assert close["price"] == "2525"  # 2500.05 × 1.01, rounded down inside the bound
    tpsl = quote(run, kind="tpsl", coin="ETH", tp="2300", sl="2700")
    assert [(leg["leg"], leg["size"]) for leg in tpsl["summary"]["legs"]] == [("tp", "1.5"), ("sl", "1.5")]
    assert "TP/SL\n✅ Can only lower exposure\nPosition: -1.5 ETH perp (the legs cover all of it)\n" \
           "TP: trigger 2300 → worst" in tpsl["card"]
    short = json.loads((run.state / "hl-quotes" / f"{tpsl['quote']}.json").read_text())["card_short"]
    assert "\nETH perp position -1.5 (all of it)\nTP 2300→" in short and " · SL 2700→" in short
    done = ok(submit(run, tpsl["quote"], "reduce"))
    assert done["submitted"] is True and done["statuses"] == [{"status": "waiting for trigger"}] * 2
    VENUE["waiting"] = "waitingForFill"
    again = quote(run, kind="tpsl", coin="ETH", tp="2300", sl="2700")
    assert ok(submit(run, again["quote"], "reduce"))["statuses"] == [{"status": "waiting for fill"}] * 2


def test_cancel_and_modify_read_the_order_first(run):
    cancel = quote(run, kind="cancel", oid=42)
    assert "Hyperliquid testnet · Cancel\n✅ Can only lower exposure\nOrder: 42\nWas: buy 1 ETH at 2400" \
        in cancel["card"]
    modify = quote(run, kind="modify", oid=42, price="2410.04", size="2")
    assert modify["summary"]["price"] == "2410" and modify["summary"]["size"] == "2"
    assert "Order: 42 · buy ETH\nPrice: 2400 → 2410\nSize: 1 → 2" in modify["card"]
    short = json.loads((run.state / "hl-quotes" / f"{modify['quote']}.json").read_text())["card_short"]
    assert "Order 42 · buy ETH\nPrice 2400 → 2410 · size 1 → 2" in short
    by_cloid = quote(run, kind="cancel", oid="0x" + "42" * 16)
    assert by_cloid["effect"] == "reduce"


# --- verify and submit --------------------------------------------------------------------------

def test_an_approved_order_is_signed_once_and_reports_its_fill(run):
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    done = ok(submit(run, q["quote"], "card"))
    assert done["submitted"] is True and done["statuses"] == [{"status": "filled", "size": "0.00099",
                                                               "average_price": "101000", "oid": 7}]
    (body,) = exchanged()
    assert body["action"]["type"] == "order" and body["action"]["orders"][0]["c"] == done["cloids"][0]
    assert body["vaultAddress"] is None and body["expiresAfter"] == body["nonce"] + 60_000
    assert set(body["signature"]) == {"r", "s", "v"}
    again = run("submit", quote=q["quote"], approval="card", mac="x")
    assert not again["ok"] and "already used" in again["error"] and len(exchanged()) == 1


def test_an_increase_never_goes_without_its_card(run):
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    verified = ok(run("verify", quote=q["quote"]))
    assert verified["effect"] == "increase" and verified["card"] == q["card"]
    reply = run("submit", quote=q["quote"], approval="reduce", mac=verified["mac"])
    assert not reply["ok"] and "needs the approval card" in reply["error"] and exchanged() == []


def test_a_reduce_runs_without_a_card_and_a_leverage_cut_never_does(run):
    lower = quote(run, kind="leverage", coin="ETH", leverage=3)
    assert ok(run("verify", quote=lower["quote"]))["effect"] == "increase"
    reply = submit(run, lower["quote"], "reduce")
    assert not reply["ok"] and "needs the approval card" in reply["error"] and exchanged() == []
    # even a cut asks: the card says so before naming the change
    assert "Leverage\n⚠️ Can add exposure\nMarket: ETH perp\nLeverage: 5x isolated → 3x isolated" in lower["card"]
    close = quote(run, kind="close", coin="ETH")
    assert ok(submit(run, close["quote"], "reduce"))["submitted"] is True


def test_a_stored_reduce_verdict_is_never_trusted_alone(run):
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    path = run.state / "hl-quotes" / f"{q['quote']}.json"
    stored = json.loads(path.read_text())
    stored["effect"] = "reduce"  # the MAC refuses the edit before the effect is even read
    path.write_text(json.dumps(stored))
    assert not run("verify", quote=q["quote"])["ok"]


def test_the_compact_card_keeps_every_signed_leg(run):
    q = quote(run, coin="ETH", side="buy", size="0.1", price="2400", tp="2600", sl="2300")
    path = run.state / "hl-quotes" / f"{q['quote']}.json"
    short = json.loads(path.read_text())["card_short"]
    assert "\nBuy 0.1 ETH perp · limit 2400 Gtc\nTP 2600→2340 · SL 2300→2070\n" in short
    assert "Value:" not in short and OPS in short


def test_a_spot_card_names_the_pair_the_venue_trades(run):
    q = quote(run, coin="HYPE/USDC", side="buy", size="1", price="40")
    assert "HYPE/USDC (@107) spot" in q["card"]


def test_a_market_orders_triggers_are_checked_against_the_mark(run):
    # mid 100000, mark 99000: a stop at 99500 sits below the mid but above the mark, so it would fire at once
    reply = run("quote", account=f"{MAIN}#0", network="testnet", coin="BTC", side="buy", usd="100", type="market",
                sl="99500")
    assert not reply["ok"] and "would fire at once" in reply["error"] and "99000" in reply["error"]
    VENUE["positions"]["BTC"] = "0.01"
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="tpsl", coin="BTC", sl="99500")
    assert not reply["ok"] and "would fire at once" in reply["error"]


@pytest.mark.parametrize("mode", ["odd", "corrupt"])
def test_an_answer_that_cannot_be_read_stays_unknown(run, mode):
    VENUE["exchange"] = mode
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    done = ok(submit(run, q["quote"], "card"))
    assert done["submitted"] == "unknown" and "never submit it again" in done["note"]
    rows = [json.loads(line) for line in (run.state / "hyperliquid.jsonl").read_text().splitlines()]
    assert [r["outcome"] for r in rows] == ["unknown"]


def test_leverage_and_margin_report_done_from_the_default_answer(run):
    q = quote(run, kind="margin", coin="ETH", amount="5")
    assert "Hyperliquid testnet · Margin\n✅ Can only lower exposure\nAdd: 5 USDC isolated margin on ETH perp" \
        in q["card"]
    done = ok(submit(run, q["quote"], "reduce"))
    assert done["submitted"] is True and done["statuses"] == [{"status": "done"}]


def test_the_compact_card_fits_discord(run):
    q = quote(run, coin="ETH", side="buy", size="0.1", price="2400", tp="2600", sl="2300")
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    escaped = short.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    assert len(escaped.encode("utf-16-le")) // 2 <= 290


def test_the_wrong_mac_or_an_edited_quote_sends_nothing(run):
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    reply = run("submit", quote=q["quote"], approval="card", mac="0" * 64)
    assert not reply["ok"] and "not the quote that was approved" in reply["error"]
    path = run.state / "hl-quotes" / f"{q['quote']}.json"
    stored = json.loads(path.read_text())
    stored["action"]["orders"][0]["s"] = "10"
    path.write_text(json.dumps(stored))
    reply = run("verify", quote=q["quote"])
    assert not reply["ok"] and "changed after it was made" in reply["error"] and exchanged() == []


def test_a_refusal_by_the_venue_is_rejected_and_never_retried(run):
    VENUE["exchange"] = "err"
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    reply = submit(run, q["quote"], "card")
    assert not reply["ok"] and "Insufficient margin" in reply["error"] and "make a new quote" in reply["error"]
    rows = [json.loads(line) for line in (run.state / "hyperliquid.jsonl").read_text().splitlines()]
    assert [r["outcome"] for r in rows] == ["unknown", "rejected"]
    assert not run("submit", quote=q["quote"], approval="card", mac="x")["ok"]


def test_no_answer_stays_unknown_and_is_looked_up_once(run):
    VENUE["exchange"] = "502"
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    done = ok(submit(run, q["quote"], "card"))
    assert done["submitted"] == "unknown" and "never submit it again" in done["note"]
    assert done["found"] == [{"cloid": q["summary"]["cloids"][0], "status": "not found (yet)"}]
    rows = [json.loads(line) for line in (run.state / "hyperliquid.jsonl").read_text().splitlines()]
    assert [r["outcome"] for r in rows] == ["unknown"] and len(exchanged()) == 1


def test_nonces_only_go_up(run):
    first = quote(run, kind="cancel", oid=42)
    second = quote(run, kind="cancel", oid=42)
    ok(submit(run, first["quote"], "reduce"))
    ok(submit(run, second["quote"], "reduce"))
    nonces = [body["nonce"] for body in exchanged()]
    assert nonces[1] > nonces[0]
    stored = json.loads((run.state / "hl-nonce.json").read_text())
    assert stored == {USER: nonces[1]}


def test_the_hourly_cap_stops_increases_but_never_a_reduce(run):
    run.state.mkdir(parents=True, exist_ok=True)
    now = time.time()
    with open(run.state / "hyperliquid.jsonl", "w") as handle:
        for n in range(30):
            handle.write(json.dumps({"time": now, "attempt": f"a{n}", "quote": f"h{n:08x}", "effect": "increase",
                                     "outcome": "sent"}) + "\n")
    q = quote(run, coin="BTC", side="buy", usd="100", type="market")
    reply = submit(run, q["quote"], "card")
    assert not reply["ok"] and "30 Hyperliquid actions that can add exposure" in reply["error"]
    close = quote(run, kind="close", coin="ETH")
    assert ok(submit(run, close["quote"], "reduce"))["submitted"] is True


# --- mandates -----------------------------------------------------------------------------------

TERMS = {"markets": ["BTC"], "max_order_usd": "200", "max_exposure_usd": "1000", "max_leverage": 10, "per_hour": 5,
         "days": 7, "purpose": "Testnet momentum checks"}


def mandate(run, **terms) -> str:
    q = quote(run, kind="mandate", **{**TERMS, **terms})
    return ok(submit(run, q["quote"], "card"))["mandate"]


def buy_btc(run, usd="100"):
    return quote(run, coin="BTC", side="buy", usd=usd, type="market")


def verdict(run, quote_id):
    return ok(run("verify", quote=quote_id)).get("mandate")


def test_a_mandate_is_made_only_on_its_own_card(run):
    q = quote(run, kind="mandate", **TERMS)
    assert q["effect"] == "increase" and exchanged() == []
    card = q["card"]
    assert card.startswith("Hyperliquid testnet · Mandate\n🚨 Orders inside it skip the card\n"
                           "Markets: BTC (perps)\n")
    assert "Per order: up to 200 USDC\nHeld in total: up to 1000 USDC" in card
    assert "Leverage: up to 10x · at most 5 orders an hour" in card and "(7 days)" in card
    assert "Purpose: Testnet momentum checks" in card
    assert "(1 day)" in quote(run, kind="mandate", **{**TERMS, "days": 1})["card"]
    assert verdict(run, q["quote"]) is None  # a mandate never approves another mandate
    for approval in ("reduce", "mandate"):
        mac = ok(run("verify", quote=q["quote"]))["mac"]
        reply = run("submit", quote=q["quote"], approval=approval, mac=mac)
        assert not reply["ok"] and "only on its own approval card" in reply["error"]
    made = ok(submit(run, q["quote"], "card"))
    assert made["made"] is True and made["markets"] == ["BTC"] and exchanged() == []
    listed = ok(run("mandates"))["mandates"]
    assert [(m["mandate"], m["standing"], m["used_this_hour"]) for m in listed] == [(made["mandate"], "active", 0)]


def asked(kind: str) -> int:
    return sum(s["body"].get("type") == kind for s in SEEN)


def test_a_quote_waits_out_the_rate_limit_and_the_hook_s_check_does_not(run):
    mandate(run)
    VENUE["busy"].add("metaAndAssetCtxs")
    before = asked("metaAndAssetCtxs")
    q = buy_btc(run)
    assert asked("metaAndAssetCtxs") == before + 2
    VENUE["busy"].add("clearinghouseState")
    before = asked("clearinghouseState")
    found = verdict(run, q["quote"])
    assert found["fits"] is False and "could not be read" in found["reason"], found
    assert asked("clearinghouseState") == before + 1


def test_a_signed_action_refused_for_its_rate_is_sent_once(run):
    q = buy_btc(run)
    VENUE["exchange"] = "429"
    reply = submit(run, q["quote"], "card")
    assert not reply["ok"] and "HTTP 429" in reply["error"] and len(exchanged()) == 1


@pytest.mark.parametrize("terms, needle", [
    ({"markets": ["HYPE/USDC"]}, "perps only"),
    ({"markets": ["DOGE"]}, "no perp 'DOGE'"),
    ({"markets": []}, "list of 1 to 20"),
    ({"max_order_usd": "5"}, "at least 10"),
    ({"max_exposure_usd": "100"}, "at least max_order_usd"),
    ({"days": 31}, "from 1 to 30"),
    ({"per_hour": 31}, "from 1 to 30"),
    ({"purpose": ""}, "purpose is required"),
])
def test_a_mandate_s_terms_are_checked(run, terms, needle):
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="mandate", **{**TERMS, **terms})
    assert not reply["ok"] and needle in reply["error"], reply


def test_an_order_inside_the_mandate_runs_on_it_and_is_checked_again(run):
    made = mandate(run)
    q = buy_btc(run)
    assert verdict(run, q["quote"]) == {"id": made, "fits": True, "reason": "inside the mandate"}
    done = ok(submit(run, q["quote"], "mandate"))
    assert done["submitted"] is True and done["under_mandate"] == made
    rows = [json.loads(line) for line in (run.state / "hyperliquid.jsonl").read_text().splitlines()]
    assert rows[-1]["mandate"] == made and rows[-1]["approval"] == "mandate"
    assert ok(run("mandates"))["mandates"][0]["used_this_hour"] == 1


@pytest.mark.parametrize("setup, fields, needle", [
    ({}, {"coin": "BTC", "side": "buy", "usd": "300", "type": "market"}, "above the mandate's 200"),
    ({}, {"coin": "ETH", "side": "buy", "usd": "100", "type": "market"}, "not among the mandate's markets"),
    ({}, {"coin": "HYPE/USDC", "side": "buy", "size": "1", "price": "40"}, "does not cover spot"),
    ({}, {"kind": "margin", "coin": "ETH", "amount": "5", "remove": True}, "does not cover margin"),
    ({"max_leverage": 5}, {"coin": "BTC", "side": "buy", "usd": "100", "type": "market"}, "leverage is above"),
    ({"markets": ["BTC", "ETH"]}, {"coin": "BTC", "side": "buy", "usd": "100", "type": "market"}, "would hold"),
    ({}, {"kind": "leverage", "coin": "BTC", "leverage": 12}, "12x is above"),
])
def test_what_lies_outside_the_mandate_asks_on_its_card(run, setup, fields, needle):
    mandate(run, **setup)
    q = quote(run, **fields)
    found = verdict(run, q["quote"])
    assert found["fits"] is False and needle in found["reason"], found
    reply = submit(run, q["quote"], "mandate")
    assert not reply["ok"] and "needs the approval card" in reply["error"] and exchanged() == []


def test_resting_orders_count_toward_the_mandate_s_exposure(run):
    mandate(run)
    VENUE["open_orders"] = [{"coin": "BTC", "reduceOnly": False, "isTrigger": False, "sz": "0.01", "limitPx": "95000"},
                            {"coin": "BTC", "reduceOnly": True, "isTrigger": False, "sz": "1", "limitPx": "95000"}]
    assert verdict(run, buy_btc(run)["quote"])["fits"] is False  # 950 + 99.99 > 1000; reduce-only is not counted
    VENUE["open_orders"] = VENUE["open_orders"][1:]
    assert verdict(run, buy_btc(run)["quote"])["fits"] is True


def test_a_leverage_change_inside_the_mandate_fits(run):
    made = mandate(run)
    assert verdict(run, quote(run, kind="leverage", coin="BTC", leverage=8)["quote"])["id"] == made


def test_the_mandate_s_hourly_orders_run_out(run):
    mandate(run, per_hour=1)
    ok(submit(run, buy_btc(run)["quote"], "mandate"))
    found = verdict(run, buy_btc(run)["quote"])
    assert found["fits"] is False and "1 orders this hour are used" in found["reason"]


def test_a_revoked_mandate_approves_nothing_at_once(run):
    made = mandate(run)
    q = buy_btc(run)
    assert verdict(run, q["quote"])["fits"] is True
    revoked = ok(run("revoke", mandate=made))
    assert revoked["standing"] == "revoked"
    reply = submit(run, q["quote"], "mandate")  # approved on the mandate before it was revoked
    assert not reply["ok"] and "no mandate is in force" in reply["error"] and exchanged() == []
    assert verdict(run, buy_btc(run)["quote"]) is None
    assert ok(run("mandates"))["mandates"][0]["standing"] == "revoked"
    assert ok(run("revoke", mandate=made))["standing"] == "not in force"
    assert not run("revoke", mandate="m00000000")["ok"]
    (run.state / "hl-mandates.jsonl").unlink()  # the history is not what keeps it revoked
    assert verdict(run, buy_btc(run)["quote"]) is None


def test_a_sell_is_valued_at_the_market_not_its_lower_limit(run):
    mandate(run, max_order_usd="200", max_exposure_usd="200")
    q = quote(run, coin="BTC", side="sell", usd="200", type="market")  # limit 99000, mid 100000
    found = verdict(run, q["quote"])
    assert found["fits"] is False and "worth 202" in found["reason"]


def test_a_modify_frees_only_what_the_order_still_counts_for(run):
    VENUE["positions"] = {}
    mandate(run, markets=["ETH"], max_order_usd="3000", max_exposure_usd="3000")
    VENUE["open_orders"] = [{"coin": "ETH", "oid": 42, "reduceOnly": False, "sz": "1", "limitPx": "2400"}]
    q = quote(run, kind="modify", oid=42, price="2410")
    assert verdict(run, q["quote"])["fits"] is True
    VENUE["open_orders"] = [{"coin": "ETH", "oid": 42, "reduceOnly": False, "sz": "0.5", "limitPx": "2400"}]
    VENUE["positions"] = {"ETH": "0.5"}  # half filled meanwhile: 1250 held, 1200 still resting
    found = verdict(run, q["quote"])
    assert found["fits"] is False and "would hold 3750.05" in found["reason"]
    VENUE["open_orders"] = []
    assert "no longer open" in verdict(run, q["quote"])["reason"]


def test_an_entry_trigger_counts_toward_exposure(run):
    mandate(run)
    VENUE["open_orders"] = [{"coin": "BTC", "oid": 9, "reduceOnly": False, "isTrigger": True, "sz": "0.01",
                             "limitPx": "95000", "triggerPx": "96000"}]
    assert verdict(run, buy_btc(run)["quote"])["fits"] is False  # 960 + 99.99 > 1000


def test_a_leverage_change_needs_the_markets_within_bounds(run):
    mandate(run, markets=["BTC", "ETH"])  # ETH already holds 3750
    found = verdict(run, quote(run, kind="leverage", coin="BTC", leverage=8)["quote"])
    assert found["fits"] is False and "hold 3750" in found["reason"]


def test_the_mandate_ends_when_its_card_said(run):
    q = quote(run, kind="mandate", **TERMS)
    made = ok(submit(run, q["quote"], "card"))["mandate"]
    stored = json.loads((run.state / "hl-mandates" / f"{made}.json").read_text())
    created = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["created"]
    assert stored["expires"] == created + 7 * 86400


def test_a_mandate_quoted_before_another_was_made_is_refused(run):
    first = quote(run, kind="mandate", **TERMS)
    mandate(run)  # made meanwhile: the first card no longer says what it would replace
    reply = submit(run, first["quote"], "card")
    assert not reply["ok"] and "changed since this card was shown" in reply["error"]


def test_an_edited_head_or_a_broken_file_puts_nothing_in_force(run):
    made = mandate(run)
    (head,) = (run.state / "hl-mandates").glob("head-*.json")
    body = json.loads(head.read_text())
    body["mandate"] = "m00000001"
    head.write_text(json.dumps(body))
    assert verdict(run, buy_btc(run)["quote"]) is None
    second = mandate(run)  # the head is rewritten by the next card; the broken one never decided anything
    (run.state / "hl-mandates" / f"{second}.json").write_text("{not json")
    assert verdict(run, buy_btc(run)["quote"]) is None
    standing = {m["mandate"]: m["standing"] for m in ok(run("mandates"))["mandates"]}
    assert standing[second] == "unreadable" and made in standing


def test_a_mandate_in_force_is_listed_and_revocable_without_its_history(run):
    made = mandate(run)
    (run.state / "hl-mandates.jsonl").unlink()
    listed = ok(run("mandates"))["mandates"]
    assert [(m["mandate"], m["standing"]) for m in listed] == [(made, "active")]
    assert ok(run("revoke", mandate=made))["standing"] == "revoked"
    assert verdict(run, buy_btc(run)["quote"]) is None


def test_a_malformed_mandate_file_is_listed_as_unreadable_beside_the_others(run):
    broken = mandate(run)
    path = run.state / "hl-mandates" / f"{broken}.json"
    body = json.loads(path.read_text())
    body["source"] = []
    path.write_text(json.dumps(body))
    good = mandate(run, purpose="Second")
    standing = {m["mandate"]: m["standing"] for m in ok(run("mandates"))["mandates"]}
    assert standing == {broken: "unreadable", good: "active"}


def test_both_mandate_cards_carry_every_bound_within_their_budgets(run):
    mandate(run)
    q = quote(run, kind="mandate", **{**TERMS, "markets": ["BTC", "ETH"]})
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    for needle in ("Hyperliquid testnet · Mandate · 🚨 orders without a card\n",
                   "Perps: BTC,ETH", "Order ≤200 · total ≤1000 USDC · ≤10x · 5/h", "Until ",
                   OPS, "Replaces m"):
        assert needle in short, needle
    units = len(short.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").encode("utf-16-le")) // 2
    assert units <= 290


def test_a_new_mandate_replaces_the_old_one(run):
    first = mandate(run)
    q = quote(run, kind="mandate", **{**TERMS, "max_order_usd": "50"})
    assert f"Replaces: {first}" in q["card"]
    second = ok(submit(run, q["quote"], "card"))["mandate"]
    standing = {m["mandate"]: m["standing"] for m in ok(run("mandates"))["mandates"]}
    assert standing == {first: "replaced", second: "active"}
    found = verdict(run, buy_btc(run)["quote"])
    assert found["id"] == second and found["fits"] is False  # 99.99 is above the new 50


def test_an_edited_mandate_is_not_in_force(run):
    made = mandate(run)
    path = run.state / "hl-mandates" / f"{made}.json"
    stored = json.loads(path.read_text())
    stored["max_order_usd"] = "1000000"
    path.write_text(json.dumps(stored))
    assert verdict(run, buy_btc(run)["quote"]) is None
    assert ok(run("mandates"))["mandates"][0]["standing"] == "unreadable"


# --- the balance a mandate stops at -------------------------------------------------------------

def venv(code: str, *args, stdin: str = "") -> str:
    """A probe of the engine's modules in the web3 venv."""
    proc = subprocess.run([str(PYTHON), "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); " + code,
                           str(TRADER.parent), *args], input=stdin, capture_output=True, text=True, timeout=60,
                          env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def on_disk(state, account=f"{MAIN}#0", network="testnet"):
    code = ("import hl_mandate; from pathlib import Path; "
            "print(json.dumps(hl_mandate.on_disk(Path(sys.argv[2]), sys.argv[3], sys.argv[4])))")
    return json.loads(venv(code, str(state), account, network))


def stored_quote(run, quote_id) -> dict:
    return json.loads((run.state / "hl-quotes" / f"{quote_id}.json").read_text())


def test_a_mandate_may_name_the_balance_it_stops_at(run):
    q = quote(run, kind="mandate", **TERMS, min_equity_usd="60.0")
    assert q["summary"]["min_equity_usd"] == "60" and q["summary"]["equity_usd"] == "75.00"
    assert ("Held in total: up to 1000 USDC\nStops opening below: 60 USDC (the account holds 75.00 now)\n"
            "Leverage: up to 10x") in q["card"]
    assert "\nOrder ≤200 · total ≤1000 USDC · ≤10x · 5/h · stops <60\n" in stored_quote(run, q["quote"])["card_short"]
    made = ok(submit(run, q["quote"], "card"))["mandate"]
    stored = json.loads((run.state / "hl-mandates" / f"{made}.json").read_text())
    assert stored["min_equity_usd"] == "60" and "equity_usd" not in stored
    assert ok(run("mandates"))["mandates"][0]["min_equity_usd"] == "60"


@pytest.mark.parametrize("without", [{}, {"min_equity_usd": ""}, {"min_equity_usd": None}],
                         ids=["missing", "empty", "null"])
def test_a_mandate_without_the_figure_is_as_it_was(run, without):
    VENUE["mode"] = 5  # the account's value is not read for it
    q = quote(run, kind="mandate", **TERMS, **without)
    assert q["summary"]["min_equity_usd"] is None and "equity_usd" not in q["summary"]
    assert q["card"].split("\nUntil: ")[0] == (
        "Hyperliquid testnet · Mandate\n🚨 Orders inside it skip the card\nMarkets: BTC (perps)\n"
        "Per order: up to 200 USDC\nHeld in total: up to 1000 USDC\nLeverage: up to 10x · at most 5 orders an hour")
    short = stored_quote(run, q["quote"])["card_short"].split("\n")
    assert short[:3] == ["Hyperliquid testnet · Mandate · 🚨 orders without a card", "Perps: BTC",
                         "Order ≤200 · total ≤1000 USDC · ≤10x · 5/h"]
    assert short[4:] == [f"Account {MAIN}#0: {OPS}", f"Quote {q['quote']}"]
    made = ok(submit(run, q["quote"], "card"))["mandate"]
    stored = json.loads((run.state / "hl-mandates" / f"{made}.json").read_text())
    assert set(stored) == {"id", "created", "expires", "account", "source", "from", "network", "quote", "markets",
                           "max_order_usd", "max_exposure_usd", "max_leverage", "per_hour", "purpose", "mac"}
    assert ok(run("mandates"))["mandates"][0]["min_equity_usd"] is None
    VENUE.update({"mode": "default", "equity": "0"})  # and nothing is held back by a balance, an older one too
    assert verdict(run, buy_btc(run)["quote"])["fits"] is True


@pytest.mark.parametrize("figure, needle", [
    ("0", "min_equity_usd must be above zero"),
    ("-1", "min_equity_usd must be above zero"),
    ("nan", "min_equity_usd must be above zero"),
    ("lots", "min_equity_usd is required: a USDC amount"),
    ("75.2", "the account holds 75.00 USDC, below min_equity_usd 75.2: this mandate would open nothing"),
])
def test_a_figure_no_mandate_could_open_from_is_refused(run, figure, needle):
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="mandate", **TERMS, min_equity_usd=figure)
    assert not reply["ok"] and needle in reply["error"], reply


def test_the_figure_is_checked_against_the_account_as_it_can_be_read(run):
    assert quote(run, kind="mandate", **TERMS, min_equity_usd="75")["summary"]["equity_usd"] == "75.00"
    VENUE.update({"mode": "unifiedAccount", "equity": "0"})  # its one balance is the spot USDC
    for unrealized, worth in (("0", "30.00"), ("4.5", "34.50"), ("-4.5", "25.50")):
        VENUE["unrealized"] = unrealized
        q = quote(run, kind="mandate", **TERMS, min_equity_usd="25")
        assert q["summary"]["equity_usd"] == worth
    VENUE["mode"] = 5
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="mandate", **TERMS, min_equity_usd="1")
    assert not reply["ok"] and "could not be read to check min_equity_usd" in reply["error"]


@pytest.mark.parametrize("fields", [
    {"coin": "BTC", "side": "buy", "usd": "100", "type": "market"},
    {"kind": "modify", "oid": 42, "price": "2410"},
    {"kind": "leverage", "coin": "BTC", "leverage": 8},
], ids=["order", "modify", "leverage"])
def test_nothing_fits_a_mandate_below_the_balance_it_stops_at(run, fields):
    VENUE["positions"] = {}
    VENUE["open_orders"] = [{"coin": "ETH", "oid": 42, "reduceOnly": False, "sz": "1", "limitPx": "2400"}]
    mandate(run, markets=["BTC", "ETH"], max_order_usd="3000", max_exposure_usd="5000", min_equity_usd="60")
    q = quote(run, **fields)
    for equity in ("75", "60"):
        VENUE["equity"] = equity
        assert verdict(run, q["quote"])["fits"] is True, equity
    VENUE["equity"] = "59.209"
    found = verdict(run, q["quote"])
    assert (found["fits"], found["reason"]) == (False, "the account holds 59.20 USDC, below the mandate's 60")
    reply = submit(run, q["quote"], "mandate")
    assert not reply["ok"] and "needs the approval card" in reply["error"] and exchanged() == []
    VENUE.update({"equity": "75", "mode": 5})
    found = verdict(run, q["quote"])
    assert (found["fits"], found["reason"]) == (False, "the account could not be read to check the mandate")


def test_the_compact_card_still_fits_three_markets_with_the_figure(run):
    q = quote(run, kind="mandate", **TERMS, min_equity_usd="60")
    stored = stored_quote(run, q["quote"])
    stored["account"] = "hermes/HERMES_TRADING_WALLET_WITH_A_LONG_NAME#0"
    stored["built"].update({"markets": ["BTC", "ETH", "SOL"], "max_order_usd": "10000", "max_exposure_usd": "30000",
                            "max_leverage": 50, "per_hour": 30, "min_equity_usd": "20000", "replaces": "m00000001"})
    short = venv("import hl_mandate; print(hl_mandate.cards(json.load(sys.stdin), hl_mandate.Words())[1], end='')",
                 stdin=json.dumps(stored))
    assert units(short) <= 290
    for part in ("Perps: BTC,ETH,SOL", "Order ≤10000 · total ≤30000 USDC · ≤50x · 30/h · stops <20000",
                 "Account hermes/HERMES_TRADI…: " + OPS, "Replaces m00000001"):
        assert part in short, part


def test_the_gate_reads_the_mandate_in_force_without_a_key(run):
    assert on_disk(run.state) is None and not run.state.exists()
    run.state.mkdir()
    assert on_disk(run.state) is None and list(run.state.iterdir()) == []
    first = mandate(run, min_equity_usd="60")
    path = run.state / "hl-mandates" / f"{first}.json"
    stored = json.loads(path.read_text())
    assert on_disk(run.state) == stored
    assert on_disk(run.state, network="mainnet") is None and on_disk(run.state, account=f"{MAIN}#1") is None
    path.write_text(json.dumps({**stored, "max_order_usd": "900"}))  # no MAC is checked: the submit's to do
    assert on_disk(run.state)["max_order_usd"] == "900"
    for bad in ("{not json", "[]", *(json.dumps({**stored, **change}) for change in (
            {"id": "m00000000"}, {"account": f"{MAIN}#1"}, {"network": "mainnet"}, {"markets": "BTC"},
            {"markets": [1]}, {"max_order_usd": "lots"}, {"max_exposure_usd": "0"}, {"max_exposure_usd": 1000},
            {"max_leverage": "10"}, {"max_leverage": 0}, {"expires": "2030"}, {"expires": float("inf")},
            {"min_equity_usd": None}, {"min_equity_usd": "NaN"}))):
        path.write_text(bad)
        assert on_disk(run.state) is None, bad
    path.unlink()
    assert on_disk(run.state) is None
    second = mandate(run)
    (head,) = (run.state / "hl-mandates").glob("head-*.json")
    assert on_disk(run.state)["id"] == second
    other = venv("import hl_mandate; print(hl_mandate._head_name(sys.argv[2], 'testnet'), end='')", f"{MAIN}#1")
    (head.parent / other).write_text(head.read_text())  # another account's head in this one's place
    assert on_disk(run.state, account=f"{MAIN}#1") is None
    ok(run("revoke", mandate=second))
    assert on_disk(run.state) is None
    head.write_text("{not json")
    assert on_disk(run.state) is None


# --- moving funds -------------------------------------------------------------------------------

def sends(run) -> list[dict]:
    path = run.state / "ledger.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def test_a_withdrawal_to_the_account_itself_runs_as_own_and_counts_as_a_transfer(run):
    q = quote(run, kind="withdraw", amount="50")
    assert q["effect"] == "own" and q["summary"]["destination"] == USER and q["summary"]["arrives"] == "49.8"
    assert q["summary"]["fee"] == "0.2" and q["summary"]["fee_from"] == "amount"
    # own on both sides, with both Keychain blocks, the detailed card still fits Telegram's budget
    assert q["card"].startswith("Hyperliquid testnet · Withdraw\n✅ Stays in your Hermes wallets\n"
                                "Amount: 50 USDC perp → Arbitrum Sepolia (Circle CCTP)\n")
    # with the venue's own fee for the burn, beside the amount and outside the signed action
    assert "Arrives: about 49.8 USDC" in q["card"] and "Fee: 0.2 Circle (from amount) · ≈0.01 venue (beside)" in q["card"]
    assert q["summary"]["venue_fee_about"] == "0.01"
    assert f"--- To ---\nType: Your own\nProject: hermes\nName: HERMES_MAIN\nAddress #0: {OPS}" in q["card"]  # in checksum case
    done = ok(submit(run, q["quote"], "own"))
    assert done["submitted"] is True and "mints it on Arbitrum Sepolia" in done["note"]
    (body,) = exchanged()
    assert body["action"] == {"type": "sendToEvmWithData", "token": "USDC", "amount": "50", "sourceDex": "",
                              "destinationRecipient": USER, "addressEncoding": "hex", "destinationChainId": 3,
                              "gasLimit": 200000, "data": "0x", "nonce": body["nonce"],
                              "signatureChainId": "0x66eee", "hyperliquidChain": "Testnet"}
    assert body["expiresAfter"] is None and body["vaultAddress"] is None
    rows = sends(run)
    assert [r["outcome"] for r in rows] == ["unknown", "sent"] and rows[-1]["kind"] == "hyperliquid-withdraw"
    assert rows[-1]["own"] is True and rows[-1]["chain"] == "hyperliquid-testnet"
    # the quote is pruned later: the ledgers keep where it went and what was to arrive
    trail = {"to_chain": "arbitrum-sepolia", "fee": "0.2", "fee_from": "amount", "arrives": "49.8"}
    assert {k: rows[-1][k] for k in trail} == trail
    venue_row = [json.loads(line) for line in (run.state / "hyperliquid.jsonl").read_text().splitlines()][-1]
    assert {k: venue_row[k] for k in trail} == trail


def test_a_withdrawal_whose_fee_changed_since_its_quote_is_never_signed(run):
    q = quote(run, kind="withdraw", amount="50")
    VENUE["cctp_fee"][3] = 400_000  # Circle raised its fee to Arbitrum while the card waited
    reply = submit(run, q["quote"], "own")
    assert not reply["ok"] and "is 0.4 USDC now, not the 0.2 USDC this quote showed" in reply["error"]
    assert exchanged() == [] and sends(run) == []
    again = quote(run, kind="withdraw", amount="50")
    VENUE["cctp_fee"]["fail"] = True  # an unreadable fee refuses too, before anything is signed
    reply = submit(run, again["quote"], "own")
    assert not reply["ok"] and "HyperEVM testnet" in reply["error"] and exchanged() == []


def test_a_withdrawal_goes_to_a_named_cctp_chain_of_its_network_for_circle_s_fee(run):
    q = quote(run, kind="withdraw", amount="10", chain="sepolia")  # Ethereum's domain 0 costs 1.2 here
    assert q["summary"]["arrives"] == "8.8" and "→ Sepolia" in q["card"]
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    assert "10 USDC perp → Sepolia\nArrives ≈8.8 · fees 1.2 + ≈0.01" in short
    ok(submit(run, q["quote"], "own"))
    (body,) = exchanged()
    assert body["action"]["destinationChainId"] == 0
    for chain, needle in (("arbitrum", "testnet withdrawal goes to one of sepolia"), ("celo-sepolia", "one of"),
                          ("solana-devnet", "one of")):
        reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="withdraw", amount="10", chain=chain)
        assert not reply["ok"] and needle in reply["error"], chain
    mainnet = ok(run("quote", account=f"{MAIN}#0", network="mainnet", kind="withdraw", amount="10", chain="base"))
    assert "→ Base" in mainnet["card"] and mainnet["summary"]["arrives"] == "9.8"
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="withdraw", amount="1.2", chain="sepolia")
    assert not reply["ok"] and "pays Circle 1.2 USDC; withdraw more than that" in reply["error"]


def test_funds_to_anyone_else_need_the_card(run):
    q = quote(run, kind="withdraw", amount="50", destination=STRANGER)
    assert q["effect"] == "external"
    # the detailed card, shaped like a wallet transfer's: the effect first, one fact a line, a block per side
    for part in ("Hyperliquid testnet · Withdraw\n🚨 Funds LEAVE your Hermes wallets\n",
                 "Amount: 50 USDC perp → Arbitrum Sepolia (Circle CCTP)\nArrives: about 49.8 USDC within a minute\n",
                 "Fee: 0.2 Circle (from amount) · ≈0.01 venue (beside)\n", "--- From ---\nProject: hermes",
                 f"--- To ---\nType: External\nAddress: {STRANGER}"):
        assert part in q["card"], part
    assert units(q["card"]) <= 480
    assert ok(run("verify", quote=q["quote"]))["effect"] == "external"
    for approval in ("own", "mandate", "reduce"):
        mac = ok(run("verify", quote=q["quote"]))["mac"]
        reply = run("submit", quote=q["quote"], approval=approval, mac=mac)
        assert not reply["ok"] and exchanged() == []
    assert ok(submit(run, q["quote"], "card"))["submitted"] is True


def test_sends_go_from_perp_usdc_or_a_named_spot_token(run):
    perp = quote(run, kind="send", amount="20", destination=SPARE)
    assert perp["effect"] == "own" and perp["summary"]["token"] == "USDC (perp)"
    ok(submit(run, perp["quote"], "own"))
    spot = quote(run, kind="send", amount="1.5", destination=STRANGER, token="hype")
    assert spot["effect"] == "external" and f"(spot, {HYPE_ID})" in spot["card"]
    ok(submit(run, spot["quote"], "card"))
    first, second = (body["action"] for body in exchanged())
    assert first["type"] == "usdSend" and first["destination"] == SPARE.lower() and first["amount"] == "20"
    assert second["type"] == "spotSend" and second["token"] == f"HYPE:{HYPE_ID}" and second["amount"] == "1.5"


def test_a_send_to_an_address_with_no_account_pays_the_venue_s_opening_fee(run):
    VENUE["missing"] = {STRANGER.lower()}
    perp = quote(run, kind="send", amount="20", destination=STRANGER)  # usdSend: the fee comes off the amount
    assert "Amount: 20 USDC (perp)\nArrives: about 19 USDC\nFee: 1 USDC from the amount opens their account" \
        in perp["card"]
    short = json.loads((run.state / "hl-quotes" / f"{perp['quote']}.json").read_text())["card_short"]
    assert perp["summary"]["arrives"] == "19" and "\n20 USDC (perp) (19 arrives)\n" in short
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="1", destination=STRANGER)
    assert not reply["ok"] and "send more than that" in reply["error"]
    usdc = f"USDC:{USDC_ID}"  # spotSend: the fee is taken beside the amount, from the spot USDC (25 free)
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="25", destination=STRANGER,
                token=usdc)
    assert not reply["ok"] and "can send 24 USDC now (and 1 USDC more to open" in reply["error"]
    spot = quote(run, kind="send", amount="24", destination=STRANGER, token=usdc)
    assert "Fee: 1 USDC more, from the spot balance, opens their account" in spot["card"]
    short = json.loads((run.state / "hl-quotes" / f"{spot['quote']}.json").read_text())["card_short"]
    assert f"\n24 USDC (spot, {USDC_ID}) +1 USDC fee\n" in short
    VENUE["spot"][0] = ("USDC", 0, "0.5", "0")  # another token's send still pays the fee in USDC
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="1", destination=STRANGER,
                token="HYPE")
    assert not reply["ok"] and "does not hold that much USDC" in reply["error"]
    assert "Fee:" not in quote(run, kind="send", amount="1", destination=SPARE, token="HYPE")["card"]


def test_a_unified_send_to_an_address_with_no_account_pays_the_fee_beside_it(run):
    VENUE["mode"] = "unifiedAccount"
    VENUE["missing"] = {SPARE.lower()}
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="25", destination=SPARE)
    assert not reply["ok"] and "unified balance can send 24 USDC now" in reply["error"]
    q = quote(run, kind="send", amount="24", destination=SPARE)
    stored = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())
    detailed = hl_card(stored)  # own on both sides it is past Telegram's budget, so the reply shows the compact one
    assert "Fee: 1 USDC more, from the unified balance, opens their account" in detailed
    assert f"\n24 USDC ({USDC_ID}) +1 USDC fee\nUnified → their perp\n" in q["card"]
    ok(submit(run, q["quote"], "own"))
    (body,) = exchanged()
    assert body["action"]["type"] == "sendAsset" and body["action"]["amount"] == "24"


def test_a_unified_account_sends_from_its_one_balance(run):
    VENUE["mode"] = "unifiedAccount"
    VENUE["withdrawable"] = "0"  # the perp state of a unified account counts nothing
    perp = quote(run, kind="send", amount="20", destination=SPARE)
    assert perp["effect"] == "own" and perp["summary"]["available"] == "25"
    stored = json.loads((run.state / "hl-quotes" / f"{perp['quote']}.json").read_text())
    detailed = hl_card(stored)
    assert f"Amount: 20 USDC ({USDC_ID}) from the unified balance\nCredited to: their perp balance" in detailed
    assert "--- To ---\nType: Your own\nProject: hermes\nName: HERMES_MAIN\nAddress #1: " + SPARE in detailed
    assert "Unified → their perp" in stored["card_short"] and units(stored["card_short"]) <= 290
    ok(submit(run, perp["quote"], "own"))
    spot = quote(run, kind="send", amount="1.5", destination=STRANGER, token="hype")
    assert "from the unified balance\nCredited to: their spot balance" in spot["card"]
    ok(submit(run, spot["quote"], "card"))
    first, second = (body["action"] for body in exchanged())
    assert first == {"type": "sendAsset", "destination": SPARE.lower(), "sourceDex": "spot", "destinationDex": "",
                     "token": f"USDC:{USDC_ID}", "amount": "20", "fromSubAccount": "", "nonce": first["nonce"],
                     "signatureChainId": "0x66eee", "hyperliquidChain": "Testnet"}
    assert second["type"] == "sendAsset" and second["destinationDex"] == "spot" and second["token"] == f"HYPE:{HYPE_ID}"
    rows = sends(run)
    assert rows[-1]["kind"] == "hyperliquid-send" and rows[-1]["outcome"] == "sent"
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="1", destination=STRANGER,
                token="USDC")  # named, it is ambiguous: only the implicit USDC is token 0
    assert not reply["ok"] and "give it as NAME:tokenId" in reply["error"]


def test_a_move_to_a_watch_only_wallet_names_it_on_both_cards_and_still_asks(run):
    watched = "0x58A57ed9d8d624cBD12e2C467D34787555bB1b25"  # TEAM #0: in the Keychain, but no HERMES in its name
    q = quote(run, kind="send", amount="5", destination=watched)
    assert q["effect"] == "external"
    assert "--- To ---\nType: Watch-only (external)\nProject: team\nName: PROD_MNEMONIC\nAddress #0: " \
        + watched in q["card"]
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    assert f"To (watch-only): {watched}" in short and "🚨 funds leave" in short


def test_an_external_unified_send_s_compact_card_fits_discord_whole(run):
    VENUE["mode"] = "unifiedAccount"
    long_name = "hermes/HERMES_TRADING_WALLET_WITH_A_LONG_NAME"  # past the 40 the compact card shows
    sources = [SOURCES[0], item(long_name, TEAM_WORDS)]
    q = ok(run("quote", account=f"{long_name}#0", network="mainnet", kind="send", amount="0.123456",
               destination=STRANGER, _sources=sources))
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    assert q["effect"] == "external" and len(short.replace("&", "&amp;").encode("utf-16-le")) // 2 <= 290
    for part in ("0.123456 USDC", USDC_ID, "Unified → their perp", f"To (external): {STRANGER}", "MAINNET"):
        assert part in short, part
    reply = run("quote", account=f"{long_name}#0", network="mainnet", kind="send", amount="1.12345678",
                destination=STRANGER, token="A_DEPLOYER_CHOSE_THIS_VERY_LONG_TOKEN_NAME", _sources=sources)
    assert not reply["ok"] and "would not fit Discord's limit" in reply["error"]  # refused, never shown cut


def test_an_external_withdrawal_s_compact_card_fits_discord_at_its_longest(run):
    VENUE["mode"] = "unifiedAccount"  # the longer balance name, the longest chain name, a long name and amount
    long_name = "hermes/HERMES_TRADING_WALLET_WITH_A_LONG_NAME"
    sources = [SOURCES[0], item(long_name, TEAM_WORDS)]
    q = ok(run("quote", account=f"{long_name}#0", network="testnet", kind="withdraw", amount="24.123456",
               destination=STRANGER, chain="world-chain-sepolia", _sources=sources))
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    assert q["effect"] == "external" and len(short.replace("&", "&amp;").encode("utf-16-le")) // 2 <= 290
    # the account's long name is clipped first; the effect, the amounts and both addresses stay whole
    for part in ("Hyperliquid testnet · Withdraw · 🚨 funds leave\n",
                 "24.123456 USDC unified → World Chain Sepolia\nArrives ≈23.923456 · fees 0.2 + ≈0.01\n",
                 f"To (external): {STRANGER}"):
        assert part in short, part


def test_a_unified_account_withdraws_from_its_one_balance_and_has_nothing_to_transfer(run):
    VENUE["mode"] = "portfolioMargin"
    VENUE["withdrawable"] = "0"
    q = quote(run, kind="withdraw", amount="20")
    assert "20 USDC unified → Arbitrum Sepolia" in q["card"]
    assert q["summary"]["available"] == "25" and q["summary"]["move"]["sourceDex"] == "spot"
    VENUE["after_margin"] = "12"  # positions hold the rest
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="withdraw", amount="20")
    assert not reply["ok"] and "can withdraw 11.95 USDC now (unified balance after margin; 0.05 stays free" \
        in reply["error"]
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="transfer", amount="5", to_perp=True)
    assert not reply["ok"] and "unified account" in reply["error"] and "nothing to move" in reply["error"]


def test_a_spot_perp_transfer_stays_in_the_account(run):
    q = quote(run, kind="transfer", amount="25", to_perp=True)
    assert q["effect"] == "own" and "Move: 25 USDC spot → perp (same account)" in q["card"]
    ok(submit(run, q["quote"], "own"))
    (body,) = exchanged()
    assert body["action"]["type"] == "usdClassTransfer" and body["action"]["toPerp"] is True
    assert body["action"]["nonce"] == body["nonce"]


@pytest.mark.parametrize("fields, needle", [
    ({"kind": "withdraw", "amount": "500"}, "can withdraw 99.95 USDC"),
    ({"kind": "withdraw", "amount": "100"}, "can withdraw 99.95 USDC"),  # all of it leaves nothing for the venue
    ({"kind": "withdraw", "amount": "0.2"}, "pays Circle 0.2 USDC"),
    ({"kind": "withdraw", "amount": "5", "destination": "0x08cfc1B6b2dCF36A1480b99353A354AA8AC56f89"}, "deposit bridge"),
    ({"kind": "withdraw", "amount": "5", "destination": "0x" + "00" * 20}, "zero address"),
    ({"kind": "withdraw", "amount": "5", "destination": "alice.eth"}, "40 hex digits"),
    ({"kind": "withdraw", "amount": "5.0000001"}, "6 decimal places"),
    ({"kind": "send", "amount": "5", "destination": OPS}, "sending account itself"),
    ({"kind": "send", "amount": "5", "destination": STRANGER, "token": "HYPE"}, "can send 2.5 HYPE"),
    ({"kind": "send", "amount": "1", "destination": STRANGER, "token": "DUP"}, "give it as NAME:tokenId"),
    ({"kind": "send", "amount": "1", "destination": STRANGER, "token": "NOPE"}, "no spot token"),
    ({"kind": "send", "amount": "0.5", "destination": STRANGER, "token": f"DUP:0x{'d1' * 16}"}, "0 decimal places"),
    ({"kind": "transfer", "amount": "26", "to_perp": True}, "spot balance can move 25"),
    ({"kind": "transfer", "amount": "5"}, "to_perp is true"),
])
def test_moves_the_venue_would_refuse_or_that_would_lose_funds_are_refused(run, fields, needle):
    reply = run("quote", account=f"{MAIN}#0", network="testnet", **fields)
    assert not reply["ok"] and needle in reply["error"], reply


def test_moves_count_in_the_wallet_s_hourly_transfer_cap(run):
    run.state.mkdir(parents=True, exist_ok=True)
    now = time.time()
    with open(run.state / "ledger.jsonl", "w") as handle:
        for n in range(10):
            handle.write(json.dumps({"time": now, "attempt": f"t{n}", "quote": f"q{n:08x}", "outcome": "sent"}) + "\n")
    q = quote(run, kind="transfer", amount="5", to_perp=False)
    reply = submit(run, q["quote"], "own")
    assert not reply["ok"] and "10 transfers in the last hour" in reply["error"] and exchanged() == []


def test_a_refused_move_moved_nothing_in_either_ledger(run):
    VENUE["exchange"] = "err"
    q = quote(run, kind="withdraw", amount="50")
    reply = submit(run, q["quote"], "own")
    assert not reply["ok"] and "Insufficient margin" in reply["error"]
    assert [r["outcome"] for r in sends(run)] == ["unknown", "rejected"]


def test_an_unanswered_move_stays_unknown(run):
    VENUE["exchange"] = "502"
    q = quote(run, kind="send", amount="20", destination=SPARE)
    done = ok(submit(run, q["quote"], "own"))
    assert done["submitted"] == "unknown" and "never submit it again" in done["note"]
    assert [r["outcome"] for r in sends(run)] == ["unknown"]


def test_a_spot_token_s_balance_is_the_one_its_id_names(run):
    second = quote(run, kind="send", amount="1", destination=STRANGER, token=f"DUP:0x{'d2' * 16}")
    assert second["summary"]["available"] == "5"
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="1", destination=STRANGER,
                token=f"DUP:0x{'d1' * 16}")
    assert not reply["ok"] and "can send 0 DUP" in reply["error"]


def test_a_balance_finer_than_a_signed_amount_is_still_shown(run):
    q = quote(run, kind="send", amount="1", destination=STRANGER, token="LONG")
    assert q["summary"]["available"] == "1.0000000001"
    reply = run("quote", account=f"{MAIN}#0", network="testnet", kind="send", amount="0.000000001",
                destination=STRANGER, token="LONG")
    assert not reply["ok"] and "8 decimal places" in reply["error"]


KEY_SOURCE = {"id": "hermes/HERMES_KEY", "project": "hermes", "name": "HERMES_KEY", "label": "private-key",
              "role": "key", "exposure": "explicit", "value": "0x" + "4c" * 32, "memo": None}


def test_a_move_whose_destination_changed_ownership_is_never_shown_or_sent(run):
    with_key = SOURCES + [KEY_SOURCE]
    key_address = ok(run("quote", account="hermes/HERMES_KEY", network="testnet", kind="withdraw", amount="5",
                         _sources=with_key))["summary"]["destination"]
    q = quote(run, kind="send", amount="20", destination=key_address)  # without that key: external
    assert q["effect"] == "external"
    reply = run("verify", quote=q["quote"], _sources=with_key)  # the key became a Hermes wallet: own now
    assert not reply["ok"] and "changed since this quote" in reply["error"]
    mac = ok(run("verify", quote=q["quote"]))["mac"]
    reply = run("submit", quote=q["quote"], approval="card", mac=mac, _sources=with_key)
    assert not reply["ok"] and "changed since this quote" in reply["error"] and exchanged() == []


def test_the_compact_card_of_a_move_fits_discord(run):
    q = quote(run, kind="withdraw", amount="50", destination=STRANGER)
    short = json.loads((run.state / "hl-quotes" / f"{q['quote']}.json").read_text())["card_short"]
    assert f"To (external): {STRANGER}" in short and "\n50 USDC perp → " in short and "Fee:" not in short
    assert len(short.replace("&", "&amp;").encode("utf-16-le")) // 2 <= 290


# --- scheduled runs -----------------------------------------------------------------------------

@pytest.fixture
def listing(run, monkeypatch):
    """Writes the gate's list as a run of it does (hl_intents.py, loaded here), ``ago`` seconds ago."""
    monkeypatch.syspath_prepend(str(TRADER.parent))
    spec = importlib.util.spec_from_file_location("web3_hl_intents_for_trader_test", TRADER.parent / "hl_intents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def write(*intents, ago=0):
        module.write(run.state, int((time.time() - ago) * 1000), [{"name": "trend", "intents": list(intents)}])

    return write


def intent(name, after=None, effect="reduce", **fields):
    quoted = {"action": "quote", "account": f"{MAIN}#0", "network": "testnet", **fields}
    return {"id": f"trend:{name}", "market": fields.get("coin", "ETH"), "effect": effect, "quote": quoted,
            **({"after": after} if after else {})}


def scheduled(run, quote_id, approval):
    """A submit as a cron run makes it: the hook's verify, then the submit."""
    verified = run("verify", quote=quote_id, scheduled=True)
    if not verified["ok"]:
        return verified
    return run("submit", quote=quote_id, approval=approval, mac=verified["data"]["mac"], scheduled=True)


def venue_rows(run) -> list[dict]:
    path = run.state / "hyperliquid.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


CLOSE = intent("close", kind="close", coin="ETH")


@pytest.mark.parametrize("name, effect, approval, fields, respelled", [
    ("close", "reduce", "reduce", {"kind": "close", "coin": "ETH"}, {}),
    ("protect", "reduce", "reduce", {"kind": "tpsl", "coin": "ETH", "sl": "2700"}, {"sl": "2700.0"}),
    ("untrail", "reduce", "reduce", {"kind": "cancel", "oid": 42}, {"oid": "42"}),
    ("leverage", "increase", "mandate", {"kind": "leverage", "coin": "BTC", "leverage": 8, "margin_mode": "cross"},
     {"leverage": "8"}),
    ("open", "increase", "mandate", {"kind": "order", "coin": "BTC", "side": "buy", "usd": "100.00", "type": "market",
                                     "slippage": "0.01", "sl": "98000"}, {"side": "long", "usd": 100}),
], ids=["close", "tpsl", "cancel", "leverage", "entry"])
def test_a_scheduled_run_sends_what_the_gate_listed(run, listing, name, effect, approval, fields, respelled):
    mandate(run)
    listing(intent(name, effect=effect, **fields))
    q = quote(run, **{**fields, **respelled})
    assert ok(run("verify", quote=q["quote"], scheduled=True))["intent"] == f"trend:{name}"
    assert ok(scheduled(run, q["quote"], approval))["submitted"] is True and len(exchanged()) == 1
    row = venue_rows(run)[-1]
    assert (row["intent"], row["approval"], row["outcome"]) == (f"trend:{name}", approval, "sent")
    assert row["gate"] == json.loads((run.state / "hl-intents.json").read_text())["run"]


@pytest.mark.parametrize("fields, approval", [
    ({"coin": "BTC", "side": "buy", "usd": "100", "type": "market"}, "mandate"),
    ({"kind": "close", "coin": "ETH", "size": "1"}, "reduce"),
    ({"kind": "tpsl", "coin": "ETH", "sl": "2800"}, "reduce"),
    ({"kind": "cancel", "oid": 42}, "reduce"),
    ({"kind": "mandate", **TERMS}, "card"),
    ({"kind": "withdraw", "amount": "50"}, "own"),
    ({"kind": "withdraw", "amount": "50", "destination": STRANGER}, "card"),
    ({"kind": "send", "amount": "20", "destination": SPARE}, "own"),
    ({"kind": "transfer", "amount": "5", "to_perp": True}, "own"),
])
def test_a_scheduled_run_sends_nothing_the_gate_did_not_list(run, listing, fields, approval):
    listing(CLOSE, intent("protect", kind="tpsl", coin="ETH", sl="2700"))
    q = quote(run, **fields)
    reply = run("verify", quote=q["quote"], scheduled=True)
    assert not reply["ok"] and "did not list this quote" in reply["error"] and "nothing was sent" in reply["error"]
    mac = ok(run("verify", quote=q["quote"]))["mac"]
    reply = run("submit", quote=q["quote"], approval=approval, mac=mac, scheduled=True)
    assert not reply["ok"] and "did not list this quote" in reply["error"]
    assert exchanged() == [] and venue_rows(run) == [] and sends(run) == []
    assert ok(run("mandates"))["mandates"] == []


def test_a_scheduled_run_without_a_current_list_sends_nothing(run, listing):
    q = quote(run, kind="close", coin="ETH")
    assert "no readable list" in scheduled(run, q["quote"], "reduce")["error"]
    listing(CLOSE, ago=901)
    assert "not from the last 15 minutes" in scheduled(run, q["quote"], "reduce")["error"]
    listing()  # a silent run of the gate
    assert "did not list this quote" in scheduled(run, q["quote"], "reduce")["error"]
    assert exchanged() == []


@pytest.mark.parametrize("late, needle", [
    (lambda listing, entry: listing(), "did not list this quote"),  # the gate ran again and wants it no more
    (lambda listing, entry: listing(entry, ago=901), "not from the last 15 minutes"),
], ids=["withdrawn", "too old"])
def test_a_scheduled_order_is_held_to_the_list_as_it_is_when_it_is_signed(run, listing, late, needle):
    mandate(run)
    fields = {"coin": "BTC", "side": "buy", "usd": "100", "type": "market"}
    entry = intent("open", effect="increase", **fields)
    listing(entry)
    q = quote(run, **fields)
    mac, before = ok(run("verify", quote=q["quote"], scheduled=True))["mac"], venue_rows(run)
    sent = len(exchanged())
    VENUE["meanwhile"]["activeAssetData"] = lambda: late(listing, entry)
    reply = run("submit", quote=q["quote"], approval="mandate", mac=mac, scheduled=True)
    assert not reply["ok"] and needle in reply["error"]
    assert len(exchanged()) == sent and venue_rows(run) == before


def test_the_form_the_list_is_matched_by_is_under_the_quotes_mac(run, listing):
    listing(CLOSE)
    q = quote(run, kind="close", coin="ETH", size="1")
    path = run.state / "hl-quotes" / f"{q['quote']}.json"
    stored = json.loads(path.read_text())
    del stored["request"]["size"]
    path.write_text(json.dumps(stored))
    assert "changed after it was made" in scheduled(run, q["quote"], "reduce")["error"]


@pytest.mark.parametrize("venue, outcome", [("ok", "sent"), ("err", "rejected"), ("502", "unknown")])
def test_an_intent_goes_once_a_run_whatever_came_of_it(run, listing, venue, outcome):
    listing(CLOSE)
    first, second = (quote(run, kind="close", coin="ETH") for _ in range(2))
    mac = ok(run("verify", quote=second["quote"], scheduled=True))["mac"]
    VENUE["exchange"] = venue
    scheduled(run, first["quote"], "reduce")
    assert venue_rows(run)[-1]["outcome"] == outcome
    VENUE["exchange"] = "ok"
    reply = scheduled(run, second["quote"], "reduce")
    assert not reply["ok"] and "trend:close already went once" in reply["error"]
    reply = run("submit", quote=second["quote"], approval="reduce", mac=mac, scheduled=True)  # verified before it went
    assert not reply["ok"] and "trend:close already went once" in reply["error"] and len(exchanged()) == 1
    listing(CLOSE)  # the gate's next run lists it again
    assert ok(scheduled(run, second["quote"], "reduce"))["submitted"] is True


def test_an_intent_goes_only_after_the_one_it_waits_for_was_sent(run, listing):
    pair = (intent("trail", kind="tpsl", coin="ETH", sl="2700"),
            intent("untrail", "trend:trail", kind="cancel", oid=42))
    listing(*pair)
    cancel = quote(run, kind="cancel", oid=42)
    trail = lambda: quote(run, kind="tpsl", coin="ETH", sl="2700")["quote"]
    reply = scheduled(run, cancel["quote"], "reduce")
    assert not reply["ok"] and "trend:untrail goes only once trend:trail was sent" in reply["error"]
    VENUE["exchange"] = "err"
    assert not scheduled(run, trail(), "reduce")["ok"]
    VENUE["exchange"] = "ok"
    assert "goes only once" in scheduled(run, cancel["quote"], "reduce")["error"]
    listing(*pair)
    ok(scheduled(run, trail(), "reduce"))
    assert ok(scheduled(run, cancel["quote"], "reduce"))["submitted"] is True
    assert [body["action"]["type"] for body in exchanged()] == ["order", "order", "cancel"]


def test_a_scheduled_entry_may_be_sent_smaller_once_and_still_fits_its_mandate(run, listing):
    mandate(run)
    fields = {"coin": "BTC", "side": "buy", "type": "market"}
    listing(intent("open", effect="increase", usd="300", **fields))
    larger = quote(run, usd="301", **fields)
    assert "did not list" in scheduled(run, larger["quote"], "mandate")["error"]
    as_listed = quote(run, usd="300", **fields)
    assert ok(run("verify", quote=as_listed["quote"], scheduled=True))["mandate"]["fits"] is False
    assert "needs the approval card" in scheduled(run, as_listed["quote"], "mandate")["error"] and exchanged() == []
    assert ok(scheduled(run, quote(run, usd="60", **fields)["quote"], "mandate"))["submitted"] is True
    assert "already went once" in scheduled(run, quote(run, usd="50", **fields)["quote"], "mandate")["error"]


def test_a_submit_in_a_persons_turn_is_not_held_to_the_list(run, listing):
    listing(CLOSE)
    ok(scheduled(run, quote(run, kind="close", coin="ETH")["quote"], "reduce"))
    ok(submit(run, quote(run, kind="close", coin="ETH")["quote"], "reduce"))
    ok(submit(run, quote(run, kind="cancel", oid=42)["quote"], "reduce"))
    assert [("intent" in row, "gate" in row) for row in venue_rows(run)] == [(True, True)] * 2 + [(False, False)] * 4


# --- the cards in Japanese ----------------------------------------------------------------------

def in_japanese(run, **fields) -> tuple[dict, str, str]:
    """(the quote, its detailed card, its compact card), both held to what a Japanese card is."""
    q = quote(run, language="ja", **fields)
    short = stored_quote(run, q["quote"])["card_short"]
    japanese.check(q["card"], short)
    return q, q["card"], short


def expires(run, quote_id) -> str:
    moment = stored_quote(run, quote_id)["expires"]
    return datetime.fromtimestamp(moment).astimezone().strftime("%H:%M UTC%z")


def test_an_order_with_a_stop_reads_in_japanese(run):
    q, card, short = in_japanese(run, coin="ETH", side="buy", size="0.1", price="2400", sl="2300")
    assert card == (
        "Hyperliquid テストネット · 注文\n"
        "⚠️ 値動きで減ることのあるお金が増えます\n"
        "買い: 0.1 ETH（先物 · 値段を指定）\n"
        "値段: 2400（出したまま待つ）\n"
        "損切り: 2300 になったら閉じる注文を出す（2070 より悪いと不成立）\n"
        "金額: 約 240 USDC\n"
        "いま持っている量: -1.5 · レバレッジ 5 倍（この取引だけ）\n"
        f"見積もり: {q['quote']} · {expires(run, q['quote'])} まで有効\n"
        "\n"
        "--- 口座 ---\n"
        "プロジェクト: hermes\n"
        "名前: HERMES_MAIN\n"
        f"アドレス #0: {OPS}")
    assert short == (
        "Hyperliquid テストネット · 注文 · ⚠️ 新しい売買\n"
        "買い 0.1 ETH（先物 · 値段 2400 · 出したまま待つ）\n"
        "損切り 2300→2070\n"
        f"口座 {MAIN}#0: {OPS}\n"
        f"見積もり {q['quote']}")


@pytest.mark.parametrize("fields, parts", [
    ({"coin": "ETH", "side": "sell", "size": "0.1", "price": "2600", "tif": "Alo"},
     ("売り: 0.1 ETH（先物 · 値段を指定）", "値段: 2600（待つ注文だけ）")),
    ({"coin": "BTC", "side": "buy", "usd": "100", "type": "market", "tp": "120000"},
     ("買い: 0.00099 BTC（先物 · いまの値段で）", "値段: 最悪でも 101000", "利益の確定: 120000 になったら閉じる注文を出す",
      "レバレッジ 10 倍（全体で共有）")),
    ({"coin": "HYPE/USDC", "side": "sell", "size": "1", "price": "40", "tif": "Ioc"},
     ("HYPE/USDC (@107)（現物 · 値段を指定）", "（すぐ約定しない分は取り消し）")),
    ({"coin": "ETH", "side": "buy", "size": "0.5", "price": "2400", "reduce_only": True},
     ("✅ 値動きの影響を減らすだけです", "買い（減らすだけ）: 0.5 ETH")),
    ({"kind": "close", "coin": "ETH"}, ("· 決済", "閉じる: 1.5 ETH")),
    ({"kind": "tpsl", "coin": "ETH", "tp": "2300", "sl": "2700"},
     ("· 自動で閉じる値段", "持っている量: -1.5 ETH（先物・全部が対象）")),
    ({"kind": "cancel", "oid": 42}, ("· 注文の取り消し", "注文番号: 42", "内容: 買い 1 ETH（値段 2400）")),
    ({"kind": "modify", "oid": 42, "price": "2410", "size": "2"},
     ("· 注文の変更", "注文番号: 42 · 買い ETH", "値段: 2400 → 2410", "量: 1 → 2")),
    ({"kind": "leverage", "coin": "ETH", "leverage": 3},
     ("· レバレッジ", "レバレッジ: 5 倍（この取引だけ） → 3 倍（この取引だけ）")),
    ({"kind": "margin", "coin": "ETH", "amount": "5"}, ("· 証拠金", "追加: 5 USDC を ETH（先物）の証拠金へ")),
    ({"kind": "margin", "coin": "ETH", "amount": "5", "remove": True}, ("引き出し: 5 USDC",)),
], ids=["limit", "market", "spot", "reduce-only", "close", "tpsl", "cancel", "modify", "leverage", "add margin",
        "remove margin"])
def test_every_trade_card_reads_in_japanese(run, fields, parts):
    _, card, _ = in_japanese(run, **fields)
    for part in parts:
        assert part in card, part


def test_an_external_send_reads_in_japanese(run):
    q, card, short = in_japanese(run, kind="send", amount="20", destination=STRANGER)
    assert card == (
        "Hyperliquid テストネット · 送金\n"
        "🚨 自分の財布から外へ出ます\n"
        "金額: 20 USDC（先物の残高）\n"
        f"見積もり: {q['quote']} · {expires(run, q['quote'])} まで有効\n"
        "\n"
        "--- 送り元 ---\n"
        "プロジェクト: hermes\n"
        "名前: HERMES_MAIN\n"
        f"アドレス #0: {OPS}\n"
        "\n"
        "--- 送り先 ---\n"
        "種類: 外部\n"
        f"アドレス: {STRANGER}")
    assert short == (
        "Hyperliquid テストネット · 送金 · 🚨 外へ出ます\n"
        "20 USDC（先物の残高）\n"
        f"送り元 {MAIN}#0: {OPS}\n"
        f"送り先（外部）: {STRANGER}\n"
        f"見積もり {q['quote']}")


@pytest.mark.parametrize("mode, missing, fields, parts", [
    ("default", False, {"kind": "withdraw", "amount": "50"},
     ("· 出金", "✅ 自分の財布の中で動かします", "金額: 50 USDC（先物の残高）\n行き先: Arbitrum Sepolia",
      "届く額: 約 49.8 USDC", "手数料: 0.2（金額から）+ 約 0.01（別に）")),
    ("default", True, {"kind": "send", "amount": "20", "destination": STRANGER},
     ("届く額: 約 19 USDC", "手数料: 1 USDC（金額から）")),
    ("default", True, {"kind": "send", "amount": "1", "destination": STRANGER, "token": "HYPE"},
     (f"HYPE（現物 · {HYPE_ID}）", "手数料: 別に 1 USDC（現物の残高から）")),
    ("unifiedAccount", True, {"kind": "send", "amount": "20", "destination": STRANGER}, ()),
    ("unifiedAccount", False, {"kind": "send", "amount": "1.5", "destination": STRANGER, "token": "HYPE"},
     ("共通の残高から送ります", "入る先: 相手の現物の残高")),
    ("default", False, {"kind": "transfer", "amount": "5", "to_perp": True}, ("移動: 5 USDC 現物 → 先物",)),
    ("default", False, {"kind": "transfer", "amount": "5", "to_perp": False}, ("移動: 5 USDC 先物 → 現物",)),
], ids=["withdraw", "new account", "new account spot", "new account unified", "unified", "to perp", "to spot"])
def test_every_move_card_reads_in_japanese(run, mode, missing, fields, parts):
    VENUE["mode"] = mode
    VENUE["missing"] = {STRANGER.lower()} if missing else set()
    q, _, _ = in_japanese(run, **fields)
    # a card past its budget shows the compact one, so the detailed text is rendered whole
    detailed = hl_card(stored_quote(run, q["quote"]), "ja")
    assert japanese.english_left(detailed) == [], detailed
    for part in parts:
        assert part in detailed, part


def test_a_mandate_reads_in_japanese_with_and_without_the_balance_and_the_one_it_replaces(run):
    q, card, short = in_japanese(run, kind="mandate", **TERMS)
    until = datetime.fromtimestamp(stored_quote(run, q["quote"])["created"] + 7 * 86400).astimezone() \
        .strftime("%Y-%m-%d %H:%M UTC%z")
    assert card == (
        "Hyperliquid テストネット · 自動売買の許可\n"
        "🚨 この範囲の注文は、カードなしで出ます\n"
        "対象: BTC（先物）\n"
        "1 回の注文: 200 USDC まで\n"
        "合計で持てる額: 1000 USDC まで\n"
        "レバレッジ: 10 倍まで · 注文は 1 時間に 5 回まで\n"
        f"期限: {until}（7 日間）\n"
        "目的: Testnet momentum checks\n"
        f"見積もり: {q['quote']} · {expires(run, q['quote'])} まで有効\n"
        "\n"
        "--- 口座 ---\n"
        "プロジェクト: hermes\n"
        "名前: HERMES_MAIN\n"
        f"アドレス #0: {OPS}")
    assert short == (
        "Hyperliquid テストネット · 自動売買の許可 · 🚨 カードなしの注文\n"
        "先物: BTC\n"
        "1 回 ≤200 · 合計 ≤1000 USDC · 10 倍まで · 毎時 5 回\n"
        f"期限 {until}\n"
        f"口座 {MAIN}#0: {OPS}\n"
        f"見積もり {q['quote']}")
    first = mandate(run)
    _, card, short = in_japanese(run, kind="mandate", **{**TERMS, "days": 1}, min_equity_usd="60")
    assert "止まる残高: 60 USDC を割ったとき（いま 75.00）" in card and "（1 日間）" in card
    assert f"前の許可 {first} と入れ替えます" in card
    assert " · 残高 60 未満で停止\n" in short and f"前の許可 {first} と入れ替え\n" in short


def test_a_japanese_card_is_under_the_mac_like_an_english_one(run):
    q, card, _ = in_japanese(run, coin="BTC", side="buy", usd="100", type="market")
    assert ok(run("verify", quote=q["quote"]))["card"] == card
    path = run.state / "hl-quotes" / f"{q['quote']}.json"
    stored = json.loads(path.read_text())
    stored["card"] = stored["card"].replace("買い", "売り")
    path.write_text(json.dumps(stored, ensure_ascii=False))
    reply = run("verify", quote=q["quote"])
    assert not reply["ok"] and "changed after it was made" in reply["error"]
