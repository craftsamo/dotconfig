"""The provider keys the engine reads from keystow (``hermes/web3-rpc/<NAME>``), against a stand-in ``keystow``."""

import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "hermes/web3-rpc"


@pytest.fixture
def rpc(monkeypatch):
    """rpc.py loaded by path (it imports chains and keychain from its own directory), its key cache empty."""
    monkeypatch.syspath_prepend(str(ROOT))
    spec = importlib.util.spec_from_file_location("web3_rpc_test", ROOT / "rpc.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def entry(name, exposure="explicit", readable=True, folder=FOLDER):
    if not readable:
        return {"name": f"{folder}/{name}", "readable": False}
    return {"name": f"{folder}/{name}", "exposure": exposure, "fields": {"type": "api-key"}}


def listing(*entries):
    return json.dumps({"format": 1, "items": list(entries)})


ALL = listing(entry("ALCHEMY_API_KEY"), entry("HELIUS_API_KEY", "inject"), entry("ETHERSCAN_API_KEY"))


class Keystow:
    """A stand-in for subprocess.run that plays ``keystow ls`` and ``keystow get`` and records every call."""

    def __init__(self, monkeypatch, tmp_path, rpc, items=ALL, out="k3y\n", code=0, ls_code=0):
        self.calls, self.stdins = [], []
        self.items, self.out, self.code, self.ls_code = items, out, code, ls_code
        cli = tmp_path / "keystow"
        cli.write_text("")
        cli.chmod(0o755)
        monkeypatch.setattr(rpc, "KEYSTOW", cli)
        monkeypatch.setattr(rpc.subprocess, "run", self)

    def __call__(self, cmd, **kwargs):
        self.calls.append(cmd[1:])
        self.stdins.append(kwargs.get("stdin"))
        if cmd[1] == "ls":
            return subprocess.CompletedProcess(cmd, self.ls_code, stdout=self.items, stderr="")
        return subprocess.CompletedProcess(cmd, self.code, stdout=self.out, stderr="")

    def gets(self):
        return [call[1] for call in self.calls if call[0] == "get"]

    def listings(self):
        return [call for call in self.calls if call[0] == "ls"]


def test_a_provider_key_is_read_by_its_full_name_with_stdin_closed(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc)
    assert rpc.secret("ALCHEMY_API_KEY") == "k3y"
    assert keystow.calls == [["ls", "hermes/web3-rpc/", "--json"], ["get", "hermes/web3-rpc/ALCHEMY_API_KEY"]]
    assert keystow.stdins == [subprocess.DEVNULL, subprocess.DEVNULL]
    assert "k3y" in rpc.SECRETS and rpc.mask("https://x/v2/k3y failed") == "https://x/v2/… failed"


def test_one_listing_per_process_however_many_keys_are_asked(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc)
    for name in ("ALCHEMY_API_KEY", "HELIUS_API_KEY", "ETHERSCAN_API_KEY", "NOT_LISTED_KEY"):
        rpc.secret(name)
    assert keystow.listings() == [["ls", "hermes/web3-rpc/", "--json"]]
    assert keystow.gets() == [f"{FOLDER}/{name}" for name in ("ALCHEMY_API_KEY", "HELIUS_API_KEY",
                                                              "ETHERSCAN_API_KEY")]


def test_a_key_is_asked_for_once_per_process_found_or_not(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc)
    assert rpc.secret("HELIUS_API_KEY") == rpc.secret("HELIUS_API_KEY") == "k3y"
    keystow.code = 4
    assert rpc.secret("ETHERSCAN_API_KEY") is None and rpc.secret("ETHERSCAN_API_KEY") is None
    assert keystow.gets() == ["hermes/web3-rpc/HELIUS_API_KEY", "hermes/web3-rpc/ETHERSCAN_API_KEY"]


def test_a_protected_key_is_never_asked_for(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=listing(entry("ALCHEMY_API_KEY", "protected")))
    assert rpc.secret("ALCHEMY_API_KEY") is None
    assert keystow.gets() == [] and rpc.SECRETS == []


def test_an_unreadable_key_is_never_asked_for(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=listing(entry("ALCHEMY_API_KEY", readable=False)))
    assert rpc.secret("ALCHEMY_API_KEY") is None and keystow.gets() == []


@pytest.mark.parametrize("exposure", ["", "whatever"])
def test_a_key_of_an_unknown_exposure_is_never_asked_for(rpc, monkeypatch, tmp_path, exposure):
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=listing(entry("ALCHEMY_API_KEY", exposure)))
    assert rpc.secret("ALCHEMY_API_KEY") is None and keystow.gets() == []


def test_a_name_that_is_not_listed_directly_in_the_folder_is_never_asked_for(rpc, monkeypatch, tmp_path):
    items = listing(entry("ALCHEMY_API_KEY", folder="hermes/web3-rpc/deeper"), entry("HELIUS_API_KEY", folder="hermes"),
                    entry("ETHERSCAN_API_KEY", folder="wallets/work"))
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=items)
    assert [rpc.secret(name) for name in ("ALCHEMY_API_KEY", "HELIUS_API_KEY", "ETHERSCAN_API_KEY",
                                          "NOT_LISTED_KEY")] == [None] * 4
    assert keystow.gets() == []


@pytest.mark.parametrize("items, ls_code", [("", 7), ("not json", 0), ('{"format": 2, "items": []}', 0),
                                            (listing(), 0)])
def test_a_listing_that_fails_or_is_empty_leaves_every_key_unread(rpc, monkeypatch, tmp_path, items, ls_code):
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=items, ls_code=ls_code)
    assert rpc.secret("ALCHEMY_API_KEY") is None and rpc.secret("HELIUS_API_KEY") is None
    assert keystow.gets() == [] and len(keystow.listings()) == 1


@pytest.mark.parametrize("code", [3, 4, 7, 8])
def test_a_key_keystow_will_not_give_is_not_stored(rpc, monkeypatch, tmp_path, code):
    Keystow(monkeypatch, tmp_path, rpc, out="leaked-looking-value\n", code=code)
    assert rpc.secret("ALCHEMY_API_KEY") is None
    assert "leaked-looking-value" not in rpc.SECRETS


@pytest.mark.parametrize("out", ["", "\n", "  \n"])
def test_a_blank_key_is_not_stored(rpc, monkeypatch, tmp_path, out):
    Keystow(monkeypatch, tmp_path, rpc, out=out)
    assert rpc.secret("ALCHEMY_API_KEY") is None


@pytest.mark.parametrize("hang", ["ls", "get"])
def test_a_keystow_that_hangs_means_no_key(rpc, monkeypatch, tmp_path, hang):
    keystow = Keystow(monkeypatch, tmp_path, rpc)

    def hung(cmd, **kwargs):
        if cmd[1] == hang:
            raise subprocess.TimeoutExpired(cmd, 1)
        return keystow(cmd, **kwargs)

    monkeypatch.setattr(rpc.subprocess, "run", hung)
    assert rpc.secret("ALCHEMY_API_KEY") is None


def test_without_the_cli_there_is_no_key_and_nothing_is_run(rpc, monkeypatch, tmp_path):
    def never(cmd, **kwargs):
        raise AssertionError("keystow must not be started")

    monkeypatch.setattr(rpc, "KEYSTOW", tmp_path / "missing")
    monkeypatch.setattr(rpc.subprocess, "run", never)
    assert rpc.secret("ALCHEMY_API_KEY") is None


def test_a_stored_key_makes_the_provider_the_endpoint(rpc, monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, rpc)
    node = rpc.Rpc("sepolia")
    assert (node.provider, node.url) == ("Alchemy", "https://eth-sepolia.g.alchemy.com/v2/k3y")
    assert rpc.Rpc("solana-devnet").provider == "Helius"


def test_without_a_stored_key_the_public_endpoint_is_used(rpc, monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, rpc, items=listing(entry("ALCHEMY_API_KEY", "protected")))
    node = rpc.Rpc("sepolia")
    assert (node.provider, node.url) == ("public RPC", "https://ethereum-sepolia-rpc.publicnode.com")
    assert keystow.gets() == []
