"""What the strategy gate and the trader share on disk about one run of the gate: the intents it listed,
each with its quote's arguments in one canonical form (docs/hyperliquid.md "Strategies"). A scheduled
run's quote goes only when that list holds it. Standard library only; it reads no key.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path

from rpc import ChainError

FILE = "hl-intents.json"
STATE = "web3-wallet"           # the wallet's state directory in a profile home (access.STATE)
SCHEMA = "hermes-hyperliquid-intents/1"
TTL = 900
# every argument of a quote that shapes its action: hl_access.TRADE_PROPERTIES of a quote, network, coin, oid
ARGUMENTS = ("network", "account", "kind", "coin", "side", "size", "usd", "price", "type", "tif", "slippage",
             "reduce_only", "tp", "sl", "cloid", "oid", "leverage", "margin_mode", "amount", "remove", "markets",
             "max_order_usd", "max_exposure_usd", "min_equity_usd", "max_leverage", "per_hour", "days", "purpose",
             "destination", "chain", "token", "to_perp")
SIDES = {"long": "buy", "short": "sell"}
SLIPPAGE = "0.01"               # how far a market order may fill beyond the mid, unless its quote says
EXPONENT_MAX = 100              # a number beyond this is kept as written rather than spelled out


def _plain(value):
    """One spelling of a value: a number or numeric string as a plain decimal, a 0x value in lower case."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return value
    if isinstance(value, str) and value[:2].lower() == "0x":
        return value.lower()
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        return value
    if not number.is_finite() or abs(number.adjusted()) > EXPONENT_MAX:
        return str(value)
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def request(payload: dict) -> dict:
    """The canonical form of a quote's arguments: two calls that build the same action compare equal."""
    found = {}
    for key in ARGUMENTS:
        value = payload.get(key)
        if key == "reduce_only":
            if value:  # the trader reads any truthy value as reduce-only
                found[key] = True
        elif value is not None and value != "":
            found[key] = _plain(value)
    if isinstance(found.get("side"), str):
        found["side"] = SIDES.get(found["side"], found["side"])
    found.setdefault("kind", "order")
    if found["kind"] == "order":
        found.setdefault("type", "limit" if "price" in found else "market")
    if found["kind"] == "close" or found.get("type") == "market":
        found.setdefault("slippage", SLIPPAGE)
    elif found.get("type") == "limit":
        found.setdefault("tif", "Gtc")
    return found


def write(state: Path, now_ms: int, strategies: list[dict]) -> None:
    """Replace the list with what this run of the gate listed, which may be nothing."""
    intents = [{"strategy": s["name"], "market": i["market"], "id": i["id"], "after": i.get("after"),
                "effect": i["effect"], "request": request(i["quote"])} for s in strategies for i in s["intents"]]
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = state / FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"schema": SCHEMA, "run": now_ms, "intents": intents}, ensure_ascii=False),
                   encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def _wellformed(listed) -> bool:
    return (isinstance(listed, dict) and listed.get("schema") == SCHEMA and type(listed.get("run")) is int
            and isinstance(listed.get("intents"), list) and all(
                isinstance(i, dict) and all(isinstance(i.get(k), str) for k in ("strategy", "market", "id", "effect"))
                and "after" in i and isinstance(i["after"], (str, type(None))) and isinstance(i.get("request"), dict)
                for i in listed["intents"]))


def _lowered(intent: dict, request: dict) -> bool:
    """Whether ``request`` is an increase's quote with a lower ``usd``."""
    listed = intent["request"]
    if intent["effect"] != "increase" or "usd" not in listed or not isinstance(request.get("usd"), str):
        return False
    if {**request, "usd": listed["usd"]} != listed:
        return False
    try:
        return 0 < Decimal(request["usd"]) <= Decimal(listed["usd"])
    except (InvalidOperation, TypeError, ValueError):
        return False


def find(state: Path, request: dict, now_seconds: float) -> dict:
    """The intent of the gate's last run that ``request`` is, with that run's time as ``run``; ChainError
    when there is none, or no list of a run young enough to hold it."""
    try:
        listed = json.loads((state / FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        listed = None
    if not _wellformed(listed):
        raise ChainError("there is no readable list from the strategy gate, so this scheduled quote was refused "
                         "and nothing was sent")
    if not listed["run"] <= now_seconds * 1000 <= listed["run"] + TTL * 1000:
        raise ChainError(f"the strategy gate's list is not from the last {TTL // 60} minutes, so this scheduled "
                         "quote was refused and nothing was sent")
    intents = listed["intents"]
    found = next((i for i in intents if i["request"] == request), None) or \
        next((i for i in intents if _lowered(i, request)), None)
    if found is None:
        raise ChainError("the strategy gate did not list this quote for this scheduled run, so it was refused and "
                         "nothing was sent")
    return {**found, "run": listed["run"]}
