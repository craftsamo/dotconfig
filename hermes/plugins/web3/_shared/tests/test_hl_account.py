"""What a Hyperliquid account is worth (hl.account_value): the figure a mandate's floor and the gate go by."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

USDC = ("USDC", 0, "80")            # the venue's own is token 0
LOOK_ALIKE = ("USDC", 5, "9000")    # a deployer chooses its token's name


@pytest.fixture
def hl(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    return importlib.import_module("hl")


class Venue:
    """A read context answering each request with the next of its type's replies; the last one repeats."""

    label = "Hyperliquid testnet"

    def __init__(self, states: list, spot, mode: str):
        self.replies = {"clearinghouseState": list(states), "spotClearinghouseState": [spot], "userAbstraction": [mode]}
        self.api = self

    def info(self, body):
        replies = self.replies[body["type"]]
        return replies.pop(0) if len(replies) > 1 else replies[0]


def perps(**results) -> dict:
    return {"assetPositions": [{"position": {"coin": coin, "unrealizedPnl": r}} for coin, r in results.items()],
            "marginSummary": {"accountValue": "7"}}


def spot(*tokens) -> dict:
    return {"balances": [{"coin": name, "token": index, "total": total} for name, index, total in tokens]}


def worth(hl, states, balances, mode="unifiedAccount") -> float:
    return hl.account_value(Venue(states, balances, mode), "0x" + "ab" * 20)


@pytest.mark.parametrize("state, balances, value", [
    (perps(), spot(USDC), 80),
    (perps(BTC="15", ETH="-5"), spot(USDC), 90),
    (perps(BTC="-15"), spot(USDC), 65),
    (perps(BTC="15"), spot(LOOK_ALIKE, USDC), 95),
    (perps(), spot(LOOK_ALIKE), 0),
], ids=["flat", "a gain", "a loss", "a look-alike first", "a look-alike alone"])
def test_a_unified_account_is_worth_the_venues_usdc_and_its_open_results(hl, state, balances, value):
    assert worth(hl, [state], balances) == value


def test_another_account_is_worth_what_its_main_dex_says(hl):
    assert worth(hl, [perps(BTC="15")], spot(USDC), mode="default") == 7


@pytest.mark.parametrize("before, balance, after, value", [
    (perps(BTC="15"), "95", perps(), 95),
    (perps(BTC="15", ETH="-20"), "95", perps(ETH="-20"), 75),
    (perps(BTC="15"), "87.5", perps(BTC="7.5"), 95),
    (perps(BTC="-15"), "65", perps(), 50),  # 65 is right, and too low only holds entries back
], ids=["a gain", "a gain beside a loss", "half a gain", "a loss"])
def test_a_result_taken_while_the_account_is_read_never_makes_it_worth_more(hl, before, balance, after, value):
    assert worth(hl, [before, after], spot(("USDC", 0, balance))) == value


@pytest.mark.parametrize("state, balances", [
    (perps(BTC=None), spot(USDC)),
    (perps(BTC="nan"), spot(USDC)),
    ({"assetPositions": perps(BTC="-15")["assetPositions"] + perps(BTC="-5")["assetPositions"]}, spot(USDC)),
    (perps(), spot(("USDC", 0, None))),
    (perps(), {}),
    (perps(), None),
], ids=["no result", "not a number", "two of a coin", "no balance", "no balances", "no answer"])
def test_a_figure_that_cannot_be_read_is_an_error_not_a_zero(hl, state, balances):
    with pytest.raises(hl.ChainError, match="unexpected"):
        worth(hl, [state], balances)
