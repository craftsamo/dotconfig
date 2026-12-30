"""The strategy gate's list a scheduled run is held to (hl_intents.py): the canonical form of a quote's
arguments, and what the list on disk lets through."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUN = 1_790_000_000_000
NOW = RUN / 1000 + 60
ORDER = {"account": "hermes/HERMES_MAIN#0", "network": "testnet", "kind": "order", "coin": "BTC", "side": "buy",
         "usd": "100.00", "type": "market", "slippage": "0.01", "sl": "98000"}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def intents(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))  # it imports rpc from its own directory
    return _load("web3_hl_intents_test", ROOT / "hl_intents.py")


def listing(intents, state, *quotes, effect="increase", run=RUN):
    intents.write(state, run, [{"name": "trend", "intents": [
        {"id": f"trend:{n}", "market": "BTC", "effect": effect, "quote": {"action": "quote", **q}}
        for n, q in enumerate(quotes)]}])


def test_it_covers_every_argument_the_tool_passes_to_a_quote(intents):
    hl_access = _load("web3_hl_access_for_intents_test", ROOT / "hl_access.py")
    passed = set(hl_access.TRADE_PROPERTIES) - {"quote", "mandate"} | {"network", "coin", "oid"}
    assert set(intents.ARGUMENTS) == passed and len(intents.ARGUMENTS) == len(passed)
    assert intents.STATE == hl_access.access.STATE


@pytest.mark.parametrize("one, other", [
    ({"usd": "10.150"}, {"usd": 10.15}),
    ({"usd": "10.15"}, {"usd": " 10.150 "}),
    ({"size": "0.10"}, {"size": ".1"}),
    ({"usd": "100.00"}, {"usd": 100}),
    ({"price": "1e3"}, {"price": "1000"}),
    ({"side": "long"}, {"side": "buy"}),
    ({"side": "short"}, {"side": "sell"}),
    ({}, {"kind": "order", "type": "market"}),
    ({"kind": "", "type": None}, {}),
    ({"price": "5"}, {"price": "5", "type": "limit"}),
    ({"price": "5"}, {"price": "5", "type": "limit", "tif": "Gtc"}),
    ({"usd": "20"}, {"usd": "20", "type": "market", "slippage": 0.01}),
    ({"kind": "close", "coin": "BTC"}, {"kind": "close", "coin": "BTC", "slippage": "0.010"}),
    ({"reduce_only": False}, {}),
    ({"reduce_only": "yes"}, {"reduce_only": True}),
    ({"tp": "", "sl": None}, {}),
    ({"cloid": "0x" + "AB" * 16}, {"cloid": "0x" + "ab" * 16}),
    ({"kind": "cancel", "oid": "42"}, {"kind": "cancel", "oid": 42}),
    ({"kind": "leverage", "leverage": "2"}, {"kind": "leverage", "leverage": 2}),
    ({"action": "quote", "quote": "h0000000a", "mandate": "m0000000a", "op": "quote", "state": "/x"}, {}),
])
def test_calls_that_build_one_action_compare_equal(intents, one, other):
    assert intents.request(one) == intents.request(other)


@pytest.mark.parametrize("change", [
    {"usd": "100.01"}, {"side": "sell"}, {"sl": "97000"}, {"sl": None}, {"tp": "101000"}, {"coin": "ETH"},
    {"network": "mainnet"}, {"account": "hermes/HERMES_MAIN#1"}, {"kind": "close"}, {"type": "limit"},
    {"price": "1"}, {"slippage": "0.02"}, {"reduce_only": True}, {"cloid": "0x" + "ab" * 16},
    {"size": "0.001"}, {"tif": "Ioc"},
    {"kind": "leverage", "leverage": 2}, {"kind": "leverage", "leverage": 2, "margin_mode": "cross"},
])
def test_calls_that_could_build_another_action_do_not(intents, change):
    assert intents.request({**ORDER, **change}) != intents.request(ORDER)


def test_the_list_is_written_private_and_found_until_it_is_too_old(intents, tmp_path):
    state = tmp_path / "web3-wallet"
    listing(intents, state, ORDER)
    assert (state.stat().st_mode & 0o777, (state / intents.FILE).stat().st_mode & 0o777) == (0o700, 0o600)
    stored = json.loads((state / intents.FILE).read_text())
    assert stored == {"schema": "hermes-hyperliquid-intents/1", "run": RUN, "intents": [
        {"strategy": "trend", "market": "BTC", "id": "trend:0", "after": None, "effect": "increase",
         "request": intents.request(ORDER)}]}
    found = intents.find(state, intents.request(ORDER), RUN / 1000 + intents.TTL)
    assert (found["id"], found["run"], found["after"]) == ("trend:0", RUN, None)
    for now in (RUN / 1000 + intents.TTL + 0.001, RUN / 1000 - 0.001):
        with pytest.raises(intents.ChainError, match="not from the last 15 minutes.*nothing was sent"):
            intents.find(state, intents.request(ORDER), now)
    listing(intents, state, run=RUN + 1000)  # the next run lists nothing: the old list is gone
    with pytest.raises(intents.ChainError, match="did not list this quote"):
        intents.find(state, intents.request(ORDER), NOW)


def test_no_list_and_a_list_of_another_shape_let_nothing_through(intents, tmp_path):
    request = intents.request(ORDER)
    entry = {"strategy": "trend", "market": "BTC", "id": "trend:0", "after": None, "effect": "increase",
             "request": request}
    good = {"schema": intents.SCHEMA, "run": RUN, "intents": [entry]}
    with pytest.raises(intents.ChainError, match="no readable list.*nothing was sent"):
        intents.find(tmp_path, request, NOW)
    for bad in ("{not json", [], {**good, "schema": "other"}, {**good, "run": str(RUN)}, {**good, "run": True},
                {**good, "intents": {}}, {**good, "intents": [None]},
                {**good, "intents": [{k: v for k, v in entry.items() if k != "after"}]},
                {**good, "intents": [entry, {**entry, "request": "x"}]},
                {**good, "intents": [{**entry, "id": 1}]}):
        (tmp_path / intents.FILE).write_text(bad if isinstance(bad, str) else json.dumps(bad))
        with pytest.raises(intents.ChainError, match="no readable list"):
            intents.find(tmp_path, request, NOW)
    (tmp_path / intents.FILE).write_text(json.dumps(good))
    assert intents.find(tmp_path, request, NOW)["id"] == "trend:0"


def test_an_increase_may_be_quoted_with_a_lower_usd_and_nothing_else_changed(intents, tmp_path):
    listing(intents, tmp_path, ORDER)
    for usd in ("99.99", "10", 0.5, "100"):
        assert intents.find(tmp_path, intents.request({**ORDER, "usd": usd}), NOW)["id"] == "trend:0"
    for change in ({"usd": "100.01"}, {"usd": "0"}, {"usd": "-1"}, {"usd": "nan"}, {"usd": "abc"}, {"usd": None},
                   {"usd": True}, {"usd": "50", "sl": "97000"}, {"usd": "50", "side": "sell"},
                   {"usd": None, "size": "0.0001"}):
        with pytest.raises(intents.ChainError, match="did not list"):
            intents.find(tmp_path, intents.request({**ORDER, **change}), NOW)
    listing(intents, tmp_path, ORDER, effect="reduce")
    with pytest.raises(intents.ChainError, match="did not list"):
        intents.find(tmp_path, intents.request({**ORDER, "usd": "50"}), NOW)


def test_the_intent_quoted_as_listed_wins_over_a_larger_one(intents, tmp_path):
    listing(intents, tmp_path, ORDER, {**ORDER, "usd": "50"})
    assert intents.find(tmp_path, intents.request({**ORDER, "usd": "50"}), NOW)["id"] == "trend:1"
    assert intents.find(tmp_path, intents.request({**ORDER, "usd": "60"}), NOW)["id"] == "trend:0"
