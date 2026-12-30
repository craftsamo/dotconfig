"""New Hermes wallets, and the wallets found, end to end in the web3 venv, against a stand-in ``keystow`` CLI (a
JSON file, no Keychain): the card shows every piece of metadata, the stored item matches the approved spec, only
the wallets' own values are asked for, and the seed phrase never leaves the signer."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess

import pytest

HERMES = Path(__file__).resolve().parents[4]
RUNTIME_ROOT = Path(os.environ.get("HERMES_LOCAL") or Path.home() / ".hermes" / "local")
PYTHON = RUNTIME_ROOT / "web3" / "venv" / "bin" / "python"
SIGNER = HERMES / "plugins" / "web3" / "_shared" / "signer.py"

pytestmark = pytest.mark.skipif(not PYTHON.exists(), reason="web3 engine venv not installed (scripts/web3.sh install)")

_spec = importlib.util.spec_from_file_location("web3_japanese_cards", Path(__file__).with_name("japanese.py"))
japanese = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(japanese)

FAKE_KEYSTOW = '''#!__PYTHON__
"""A stand-in for the keystow CLI: items in a JSON file; "mode" in the file next to it bends one behaviour.
Every call is logged to calls.jsonl, whatever it asks."""
import json, os, signal, sys, time
from pathlib import Path
here = Path(__file__).resolve().parent
store = here / "store.json"
mode = (here / "mode").read_text().strip() if (here / "mode").exists() else ""
modes = set(mode.split(","))
items = json.loads(store.read_text()) if store.exists() else []
args = sys.argv[1:]
earlier = [json.loads(line) for line in (here / "calls.jsonl").read_text().splitlines()] \\
    if (here / "calls.jsonl").exists() else []
with (here / "calls.jsonl").open("a") as log:
    log.write(json.dumps(args) + "\\n")

def opt(flag, default=None):
    return args[args.index(flag) + 1] if flag in args else default

def entry(i):
    if i.get("unreadable"):
        return {"name": i["name"], "readable": False}
    fields = {"type": i["type"]} if i.get("type") else {}
    if i.get("description"):
        fields["description"] = i["description"]
    return {"name": i["name"], "exposure": i["exposure"], "fields": fields,
            "created": "2026-10-08T10:00:00Z", "modified": "2026-10-08T10:00:00Z"}

if args[0] == "ls":
    if args[1:] != ["wallets/", "--json"]:  # the wallet lists the folder as JSON, never anything else
        sys.exit(2)
    if "ls-fail" in modes and any(i["name"].startswith("wallets/work/HERMES_T") for i in items):
        sys.exit(7)
    if "ls-fail-after-set" in modes and any(call[0] == "set" for call in earlier):
        sys.exit(7)
    after_set = any(call[0] == "set" for call in earlier)
    if "bad-ls" in modes or ("bad-ls-after-set" in modes and after_set):
        print("{")  # exit 0, and not a listing
        sys.exit(0)
    if "format2-after-set" in modes and after_set:
        print('{"format":2,"items":[]}')
        sys.exit(0)
    # keystow lists full names in byte order
    wallets = sorted((i for i in items if i["name"].startswith("wallets/")), key=lambda i: i["name"].encode())
    print(json.dumps({"format": 1, "items": [entry(i) for i in wallets]}))
elif args[0] == "get":
    for i in items:
        if i["name"] == args[1] and not i.get("unreadable"):
            print(i["value"])
            break
    else:
        sys.exit(4)
elif args[0] == "set":
    name = args[1]
    value = sys.stdin.readline().rstrip("\\n")
    assert value and value not in " ".join(args) and "--replace" not in args
    fields = dict(a.split("=", 1) for a in args[2:] if "=" in a and not a.startswith("--"))
    if "race" in modes:  # someone else stores the name between the check and this write
        items.append({"name": name, "type": "mnemonic-phrase", "exposure": "explicit", "description": "theirs",
                      "value": "legal winner thank year wave sausage worth useful legal winner thank yellow"})
        store.write_text(json.dumps(items))
    if "killed" in modes:  # ended by a signal before it wrote anything
        os.kill(os.getpid(), signal.SIGKILL)
    if "fail" in modes:  # ends with 7 and writes nothing
        sys.exit(7)
    for refusal in ("exit-2", "exit-6"):  # a usage error, invalid input: nothing is written
        if refusal in modes:
            sys.exit(int(refusal[-1]))
    if any(i["name"] == name for i in items):
        sys.exit(5)
    if "corrupt" in modes:
        value = "abandon " * 11 + "about"
    items.append({"name": name, "type": fields.get("type"), "description": fields.get("description"),
                  "exposure": "inject" if "inject" in modes else opt("--exposure"), "value": value})
    if "slow" in modes:
        time.sleep(5)  # cut off before the write lands (in the real CLI, it may still land later)
    store.write_text(json.dumps(items))
    if "exit-1-stored" in modes:  # keystow verifies after it has inserted, and ends non-zero
        sys.exit(1)
'''

MAIN_WORDS = "test test test test test test test test test test test junk"
TEAM_WORDS = "abandon " * 11 + "about"
LOCKED_WORDS = "legal winner thank year wave sausage worth useful legal winner thank yellow"
EXISTING = [
    {"name": "wallets/work/HERMES_MAIN", "type": "mnemonic-phrase", "exposure": "explicit", "description": "main",
     "value": MAIN_WORDS},
    {"name": "wallets/work/EXCHANGE_API_KEY", "type": "api-key", "exposure": "inject", "value": "k"},
    {"name": "wallets/work/HERMES_NOTE", "type": "token", "exposure": "explicit", "value": "k"},
    {"name": "wallets/other/TEAM_SEED", "type": "mnemonic-phrase", "exposure": "inject", "value": TEAM_WORDS},
]
# what the folder also holds: deeper and shallower than a project, a protected wallet, an unreadable item
ELSEWHERE = [
    {"name": "wallets/work/deeper/HERMES_DEEP", "type": "mnemonic-phrase", "exposure": "explicit",
     "value": LOCKED_WORDS},
    {"name": "wallets/HERMES_TOP", "type": "mnemonic-phrase", "exposure": "explicit", "value": LOCKED_WORDS},
    {"name": "wallets/lonely/sub/HERMES_X", "type": "mnemonic-phrase", "exposure": "explicit", "value": LOCKED_WORDS},
]
LOCKED = {"name": "wallets/work/HERMES_LOCKED", "type": "mnemonic-phrase", "exposure": "protected",
          "value": LOCKED_WORDS}
BROKEN = {"name": "wallets/work/HERMES_BROKEN", "unreadable": True}
INJECTED = {"name": "wallets/work/HERMES_INJECTED", "type": "mnemonic-phrase", "exposure": "inject",
            "value": LOCKED_WORDS}


@pytest.fixture
def keystow(tmp_path):
    folder = tmp_path / "keystow"
    folder.mkdir()
    cli = folder / "keystow"
    cli.write_text(FAKE_KEYSTOW.replace("__PYTHON__", str(PYTHON)))
    cli.chmod(0o755)
    (folder / "store.json").write_text(json.dumps(EXISTING))
    return folder


def stored(keystow) -> list[dict]:
    return json.loads((keystow / "store.json").read_text())


def fill(keystow, items) -> None:
    (keystow / "store.json").write_text(json.dumps(items))


def ledger_outcomes(tmp_path) -> list[str]:
    path = tmp_path / "state" / "wallets.jsonl"
    return [json.loads(line)["outcome"] for line in path.read_text().splitlines()] if path.exists() else []


def calls(keystow) -> list[list[str]]:
    log = keystow / "calls.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def signer(tmp_path, keystow, op, **fields) -> dict:
    payload = {"op": op, "state": str(tmp_path / "state"), "_keystow": str(keystow / "keystow"),
               "_keystow_timeout": 2, **fields}
    proc = subprocess.run([str(PYTHON), str(SIGNER)], input=json.dumps(payload), capture_output=True, text=True,
                          timeout=120, env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8",
                                            "WEB3_ENGINE_TEST": "1"})
    for item in stored(keystow):
        if item.get("value") not in (None, "k"):
            assert item["value"] not in proc.stdout, "a seed phrase leaked"
    return json.loads(proc.stdout)


SPEC = {"name": "HERMES_TESTNET", "purpose": "Testnet checks for the web3 wallet"}


def create(tmp_path, keystow, **spec) -> dict:
    """What the plugin does: the hook's check (the card), then the creation under its digest."""
    spec = {**SPEC, **spec}
    checked = signer(tmp_path, keystow, "wallet_check", **spec)
    if not checked["ok"]:
        return checked
    return signer(tmp_path, keystow, "wallet_create", digest=checked["data"]["digest"], **spec)


def test_the_card_shows_every_piece_of_metadata_and_the_project_comes_from_the_hermes_wallets(tmp_path, keystow):
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"], reply
    data = reply["data"]
    assert data["wallet"] == {"name": "HERMES_TESTNET", "project": "work", "words": 24,
                              "purpose": "Testnet checks for the web3 wallet"}
    card = data["card"]
    for line in ("Name: HERMES_TESTNET", "Project: work\n",
                 "Type: mnemonic-phrase · exposure explicit (no launch receives it)",
                 "Seed: 24 words, made after approval", "never shown", "Comment: Testnet checks for the web3 wallet",
                 "24 words · created", "by Hermes · EVM#0 and SOL#0 addresses"):
        assert line in card, line
    assert "(Shared)" not in card and "Scope" not in card and "ENV" not in card
    assert "HERMES_TESTNET in work\n" in data["card_short"] and "exposure explicit" in data["card_short"]
    assert stored(keystow) == EXISTING  # checking stores nothing
    assert calls(keystow) == [["ls", "wallets/", "--json"]]  # one listing, and no value asked for


def test_a_new_wallet_s_card_reads_in_japanese_and_stores_what_an_english_one_does(tmp_path, keystow):
    data = signer(tmp_path, keystow, "wallet_check", **SPEC, language="ja")["data"]
    japanese.check(data["card"], data["card_short"])
    for part in ("作成: 新しい Hermes の財布（復元フレーズ）\n名前: HERMES_TESTNET\nプロジェクト: work\n",
                 "種類: mnemonic-phrase · 公開範囲 explicit\n", "復元フレーズ: 24 語（承認のあとで作成）",
                 "コメント: Testnet checks for the web3 wallet\n", "に Hermes が作成 · EVM#0 と SOL#0 のアドレス"):
        assert part in data["card"], part
    assert data["card_short"].startswith("Hermes の財布を作成: HERMES_TESTNET（work）\n")
    assert data["digest"] == signer(tmp_path, keystow, "wallet_check", **SPEC)["data"]["digest"]
    reply = signer(tmp_path, keystow, "wallet_create", digest=data["digest"], **SPEC, language="ja")
    assert reply["ok"], reply
    assert " · 24 words · created " in reply["data"]["comment"]


def test_the_approved_wallet_is_stored_as_shown_and_found_as_a_hermes_wallet(tmp_path, keystow):
    reply = create(tmp_path, keystow)
    assert reply["ok"], reply
    data = reply["data"]
    new = stored(keystow)[-1]
    assert (new["name"], new["type"], new["exposure"]) == ("wallets/work/HERMES_TESTNET", "mnemonic-phrase",
                                                            "explicit")
    assert len(new["value"].split()) == 24
    evm, sol = data["addresses"]["evm"], data["addresses"]["solana"]
    assert new["description"].startswith("Testnet checks for the web3 wallet · 24 words · created ")
    assert new["description"].endswith(f"by Hermes · EVM#0 {evm} · SOL#0 {sol}")
    assert data["account"] == "work/HERMES_TESTNET#0" and data["comment"] == new["description"]
    assert (data["type"], data["exposure"], data["project"]) == ("mnemonic-phrase", "explicit", "work")
    assert "scope" not in data and "kind" not in data and "env" not in data
    assert "keystow get wallets/work/HERMES_TESTNET" in data["note"]
    listed = signer(tmp_path, keystow, "accounts", count=1)["data"]["accounts"]
    row = next(r for r in listed if r["account"] == data["account"])
    assert (row["use"], row["exposure"], row["evm"], row["solana"]) == ("sign", "explicit", evm, sol)
    assert row["memo"].startswith("Testnet checks for the web3 wallet") and "scope" not in row
    rows = [json.loads(line) for line in (tmp_path / "state" / "wallets.jsonl").read_text().splitlines()]
    assert [r["outcome"] for r in rows] == ["unknown", "created"] and all("value" not in r for r in rows)


def test_the_phrase_goes_to_keystow_on_stdin_and_never_in_the_arguments(tmp_path, keystow):
    reply = create(tmp_path, keystow)
    assert reply["ok"], reply
    (made,) = [call for call in calls(keystow) if call[0] == "set"]
    new = stored(keystow)[-1]
    assert made == ["set", "wallets/work/HERMES_TESTNET", "type=mnemonic-phrase", f"description={new['description']}",
                    "--exposure", "explicit"]
    assert new["value"] not in " ".join(made)


def test_twelve_words_on_request(tmp_path, keystow):
    assert create(tmp_path, keystow, words=12)["ok"]
    assert len(stored(keystow)[-1]["value"].split()) == 12


def test_a_wallet_other_than_the_approved_one_is_never_made(tmp_path, keystow):
    checked = signer(tmp_path, keystow, "wallet_check", **SPEC)["data"]
    reply = signer(tmp_path, keystow, "wallet_create", digest=checked["digest"], **{**SPEC, "project": "other"})
    assert reply["ok"] is False and "not the wallet that was approved" in reply["error"]
    reply = signer(tmp_path, keystow, "wallet_create", **SPEC)
    assert reply["ok"] is False and stored(keystow) == EXISTING
    assert not [call for call in calls(keystow) if call[0] in ("set", "get")]


@pytest.mark.parametrize("spec, message", [
    ({"name": "TESTNET_WALLET"}, "HERMES as one of its words"),
    ({"name": "HERMES MAIN"}, "name must be"),
    ({"name": "HERMES-TESTNET"}, "name must be"),
    ({"name": "1_HERMES"}, "name must be"),
    ({"name": "EXCHANGE_HERMES", "project": "nowhere"}, "no project 'nowhere'"),
    ({"name": "EXCHANGE_HERMES", "project": "../work"}, "project must be"),
    ({"name": "HERMES_MAIN"}, "already has an item named HERMES_MAIN"),
    ({"words": 18}, "words must be 12 or 24"),
    ({"purpose": " \n "}, "purpose is required"),
    ({"purpose": "x" * 121}, "keep it to 120"),
    ({"purpose": "=main wallet"}, "purpose must not start with '='"),
    ({"purpose": "  = main wallet"}, "purpose must not start with '='"),
    ({"scope": "testnet"}, "there is no scope"),
    ({"scope": "../x"}, "there is no scope"),
])
def test_what_is_refused_before_any_card(tmp_path, keystow, spec, message):
    reply = signer(tmp_path, keystow, "wallet_check", **{**SPEC, **spec})
    assert reply["ok"] is False and message in reply["error"], reply
    assert not [call for call in calls(keystow) if call[0] in ("set", "get")]


def test_the_scope_refusal_names_where_a_wallet_lies(tmp_path, keystow):
    reply = signer(tmp_path, keystow, "wallet_check", scope="testnet", **SPEC)
    assert reply["error"] == ("a wallet lies directly inside its project's folder (wallets/<project>/<NAME>); "
                              "there is no scope")


@pytest.mark.parametrize("scope", ["Shared", "shared", ""])
def test_the_old_default_scope_is_no_scope(tmp_path, keystow, scope):
    assert signer(tmp_path, keystow, "wallet_check", scope=scope, **SPEC)["ok"]


def test_a_name_is_taken_by_any_item_directly_inside_the_project_whatever_its_type(tmp_path, keystow):
    fill(keystow, EXISTING)
    reply = signer(tmp_path, keystow, "wallet_check", **{**SPEC, "name": "HERMES_NOTE"})  # a token, not a wallet
    assert reply["ok"] is False and "project work already has an item named HERMES_NOTE" in reply["error"]
    assert create(tmp_path, keystow)["ok"]
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False and "already has an item named HERMES_TESTNET" in reply["error"]


def test_a_name_taken_deeper_or_in_another_project_is_not_taken(tmp_path, keystow):
    fill(keystow, EXISTING + ELSEWHERE)
    for name in ("HERMES_DEEP", "HERMES_TOP"):
        assert signer(tmp_path, keystow, "wallet_check", **{**SPEC, "name": name})["ok"]
    assert signer(tmp_path, keystow, "wallet_check", project="other", **{**SPEC, "name": "HERMES_MAIN"})["ok"]


def test_a_project_is_a_folder_that_holds_an_item_directly(tmp_path, keystow):
    fill(keystow, EXISTING + ELSEWHERE)
    reply = signer(tmp_path, keystow, "wallet_check", project="lonely", **SPEC)
    assert reply["ok"] is False and "no project 'lonely'" in reply["error"]
    assert signer(tmp_path, keystow, "wallet_check", project="other", **SPEC)["ok"]


def test_the_project_is_asked_for_when_the_hermes_wallets_do_not_name_one(tmp_path, keystow):
    fill(keystow, EXISTING[1:])
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False and "no project holds a Hermes wallet yet" in reply["error"]
    assert signer(tmp_path, keystow, "wallet_check", project="other", **SPEC)["ok"]
    fill(keystow, EXISTING + [{**EXISTING[0], "name": "wallets/other/HERMES_MAIN"}])
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False and "several projects (other, work)" in reply["error"]


def test_a_purpose_that_only_contains_an_equals_sign_is_fine(tmp_path, keystow):
    assert create(tmp_path, keystow, purpose="Testnet = checks")["ok"]


BY_HAND = ("the first wallet of a project is stored by the user, by hand: `keystow set wallets/{project}/HERMES_MAIN "
           "type=mnemonic-phrase --exposure explicit`, the phrase typed at its hidden prompt; after that a new "
           "wallet can be made in that project")


def test_with_no_project_folder_the_first_wallet_is_said_to_be_stored_by_hand(tmp_path, keystow):
    fill(keystow, [])
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False
    assert "no project folder under wallets/ holds an item yet" in reply["error"]
    assert BY_HAND.format(project="<project>") in reply["error"]
    reply = signer(tmp_path, keystow, "wallet_check", project="fresh", **SPEC)
    assert reply["ok"] is False and "no project 'fresh'" in reply["error"]
    assert BY_HAND.format(project="fresh") in reply["error"] and "or name an existing project" in reply["error"]
    fill(keystow, [{"name": "wallets/fresh/HERMES_MAIN", "type": "mnemonic-phrase", "exposure": "explicit",
                    "value": MAIN_WORDS}])
    assert signer(tmp_path, keystow, "wallet_check", project="fresh", **SPEC)["ok"]  # after which it works


def test_a_hermes_wallet_deeper_than_a_project_does_not_name_the_project(tmp_path, keystow):
    fill(keystow, EXISTING[1:] + ELSEWHERE)
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False and "no project holds a Hermes wallet yet" in reply["error"]


def test_a_refused_store_creates_nothing(tmp_path, keystow):
    (keystow / "mode").write_text("fail")
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "nothing was created" in reply["error"] and stored(keystow) == EXISTING
    assert "keystow set ended with status 7" in reply["error"] and "already exists" not in reply["error"]
    assert ledger_outcomes(tmp_path)[-1] == "failed"


@pytest.mark.parametrize("mode", ["exit-2", "exit-6"])
def test_a_usage_or_input_refusal_is_definite_even_when_the_listing_then_fails(tmp_path, keystow, mode):
    (keystow / "mode").write_text(f"{mode},ls-fail-after-set")
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "nothing was created" in reply["error"], reply
    assert f"keystow set refused it (exit {mode[-1]})" in reply["error"] and "Do not fund it" not in reply["error"]
    assert stored(keystow) == EXISTING and ledger_outcomes(tmp_path)[-1] == "failed"


def test_an_end_of_keystow_that_wrote_nothing_is_nothing_created_when_the_listing_shows_it(tmp_path, keystow):
    (keystow / "mode").write_text("fail")  # exit 7, nothing stored, and the listing that follows works
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "the Keychain did not store the wallet" in reply["error"]
    assert "nothing was created" in reply["error"] and "may have been written" not in reply["error"]
    assert "an item named" not in reply["error"] and ledger_outcomes(tmp_path) == ["unknown", "failed"]


def test_an_end_that_is_not_zero_but_stored_the_item_is_confirmed_by_the_read_back(tmp_path, keystow):
    (keystow / "mode").write_text("exit-1-stored")
    reply = create(tmp_path, keystow)
    assert reply["ok"], reply
    assert stored(keystow)[-1]["name"] == "wallets/work/HERMES_TESTNET"
    assert ledger_outcomes(tmp_path) == ["unknown", "created"]


@pytest.mark.parametrize("mode", ["exit-1-stored,ls-fail-after-set", "fail,ls-fail-after-set"])
def test_an_unknown_end_whose_read_back_fails_is_unverified_and_counts_against_the_cap(tmp_path, keystow, mode):
    (keystow / "mode").write_text(mode)  # stored and exit 1, or exit 7 and not stored: the listing fails either way
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "may have been written but could not be confirmed" in reply["error"], reply
    assert "could not be listed back" in reply["error"] and "Do not fund it" in reply["error"]
    assert "`keystow show wallets/work/HERMES_TESTNET`" in reply["error"]
    assert "`keystow rm wallets/work/HERMES_TESTNET`" in reply["error"]
    # the attempt stays in the wallet ledger as unverified, which the hourly cap counts
    assert "nothing was created" not in reply["error"] and ledger_outcomes(tmp_path) == ["unknown", "unverified"]


def test_a_name_taken_during_the_write_is_left_alone(tmp_path, keystow):
    (keystow / "mode").write_text("race")  # keystow's own refusal (exit 5) is the create-only guarantee
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "nothing was created" in reply["error"]
    assert "wallets/work/HERMES_TESTNET already exists" in reply["error"]
    assert "not this wallet, and it was left untouched" in reply["error"] and "keystow rm" not in reply["error"]
    assert stored(keystow)[-1]["description"] == "theirs"
    assert len([item for item in stored(keystow) if item["name"] == "wallets/work/HERMES_TESTNET"]) == 1


@pytest.mark.parametrize("mode, problem", [("inject", "its exposure is inject, not explicit"),
                                           ("corrupt", "not the one made here"),
                                           ("slow", "did not answer in time, and it is not listed yet"),
                                           ("ls-fail", "could not be listed back")])
def test_a_wallet_that_may_exist_is_never_called_absent(tmp_path, keystow, mode, problem):
    (keystow / "mode").write_text(mode)
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and problem in reply["error"], reply
    assert "nothing was created" not in reply["error"] and "Do not fund it" in reply["error"]
    assert "`keystow show wallets/work/HERMES_TESTNET`" in reply["error"]
    assert "`keystow rm wallets/work/HERMES_TESTNET`" in reply["error"]
    assert "only if its description ends in EVM#0 0x" in reply["error"]
    rows = [json.loads(line) for line in (tmp_path / "state" / "wallets.jsonl").read_text().splitlines()]
    assert rows[-1]["outcome"] == "unverified"  # counted against the hourly cap


@pytest.mark.parametrize("mode", ["exit-1-stored,bad-ls-after-set", "exit-1-stored,format2-after-set",
                                  "fail,bad-ls-after-set", "fail,format2-after-set"])
def test_a_listing_that_is_not_a_listing_is_never_read_as_absent(tmp_path, keystow, mode):
    (keystow / "mode").write_text(mode)  # the read-back's `ls` exits 0 with malformed or unsupported output
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "may have been written but could not be confirmed" in reply["error"], reply
    assert "could not be listed back" in reply["error"] and "Do not fund it" in reply["error"]
    assert "`keystow show wallets/work/HERMES_TESTNET`" in reply["error"]
    assert "`keystow rm wallets/work/HERMES_TESTNET`" in reply["error"]
    assert "nothing was created" not in reply["error"] and ledger_outcomes(tmp_path) == ["unknown", "unverified"]


def test_a_store_ended_by_a_signal_is_unverified_even_when_the_listing_lacks_the_item(tmp_path, keystow):
    (keystow / "mode").write_text("killed")  # wrote nothing, and the listing that follows works
    reply = create(tmp_path, keystow)
    assert reply["ok"] is False and "may have been written but could not be confirmed" in reply["error"], reply
    assert "keystow set was ended by signal 9, and it is not listed yet" in reply["error"]
    assert "Do not fund it" in reply["error"] and "nothing was created" not in reply["error"]
    assert stored(keystow) == EXISTING and ledger_outcomes(tmp_path) == ["unknown", "unverified"]


def test_output_that_is_not_a_listing_is_not_an_empty_wallet_list(tmp_path, keystow):
    (keystow / "mode").write_text("bad-ls")
    reply = signer(tmp_path, keystow, "accounts", count=1)
    assert reply["ok"] is False and "could not be listed" in reply["error"], reply
    reply = signer(tmp_path, keystow, "wallet_check", **SPEC)
    assert reply["ok"] is False and "could not be listed" in reply["error"], reply
    assert "no project" not in reply["error"] and not [c for c in calls(keystow) if c[0] in ("get", "set")]


def test_three_new_wallets_an_hour(tmp_path, keystow):
    for n in range(3):
        assert create(tmp_path, keystow, name=f"HERMES_T{n}")["ok"]
    reply = signer(tmp_path, keystow, "wallet_check", **{**SPEC, "name": "HERMES_T3"})
    assert reply["ok"] is False and "3 new wallets in the last hour" in reply["error"]
    assert not (tmp_path / "state" / "ledger.jsonl").exists()  # the transfer cap is untouched


# --- the wallets found --------------------------------------------------------------------------

def test_one_listing_finds_the_wallets_and_only_theirs_are_read(tmp_path, keystow):
    fill(keystow, EXISTING + ELSEWHERE + [LOCKED, BROKEN, INJECTED])
    data = signer(tmp_path, keystow, "accounts", count=1)["data"]
    assert [row["account"] for row in data["accounts"]] == [
        "work/HERMES_INJECTED#0", "work/HERMES_MAIN#0", "other/TEAM_SEED#0"]  # Hermes wallets first, then by name
    assert [call for call in calls(keystow) if call[0] == "ls"] == [["ls", "wallets/", "--json"]]
    assert sorted(call[1] for call in calls(keystow) if call[0] == "get") == [
        "wallets/other/TEAM_SEED", "wallets/work/HERMES_INJECTED", "wallets/work/HERMES_MAIN"]


def test_the_same_secret_under_two_signing_names_keeps_the_first_project_then_name(tmp_path, keystow):
    # keystow lists "wallets/work-dev/…" before "wallets/work/…"; the project order is what decides
    copy = {"name": "wallets/work-dev/HERMES_COPY", "type": "mnemonic-phrase", "exposure": "explicit",
            "value": MAIN_WORDS}
    fill(keystow, EXISTING + [copy])
    listed = signer(tmp_path, keystow, "accounts", count=1)
    data = listed["data"]
    assert "work/HERMES_MAIN#0" in [row["account"] for row in data["accounts"]]
    assert "work-dev/HERMES_COPY#0" not in [row["account"] for row in data["accounts"]]
    assert {s["source"]: s["problem"] for s in data["skipped"]} == {
        "work-dev/HERMES_COPY": "the same secret as work/HERMES_MAIN; ignored"}


def test_a_watch_only_copy_of_a_signing_wallet_loses_whatever_the_order(tmp_path, keystow):
    for project in ("aaa", "zzz"):  # listed before and after the signing wallet's project
        copy = {"name": f"wallets/{project}/PROD_COPY", "type": "mnemonic-phrase", "exposure": "explicit",
                "value": MAIN_WORDS}
        fill(keystow, EXISTING + [copy])
        data = signer(tmp_path, keystow, "accounts", count=1)["data"]
        rows = {row["account"]: row for row in data["accounts"]}
        assert rows["work/HERMES_MAIN#0"]["use"] == "sign" and f"{project}/PROD_COPY#0" not in rows
        assert {s["source"]: s["problem"] for s in data["skipped"]} == {
            f"{project}/PROD_COPY": "the same secret as work/HERMES_MAIN; ignored"}


def test_a_protected_wallet_is_listed_as_a_problem_and_never_read(tmp_path, keystow):
    fill(keystow, EXISTING + [LOCKED, BROKEN])
    data = signer(tmp_path, keystow, "accounts", count=1)["data"]
    assert {s["source"]: s["problem"] for s in data["skipped"]} == {
        "work/HERMES_LOCKED": "protected by Touch ID; Hermes does not read it",
        "work/HERMES_BROKEN": "its document cannot be read"}
    assert not [call for call in calls(keystow) if call[0] != "ls" and call[1] in (LOCKED["name"], BROKEN["name"])]
    assert "work/HERMES_LOCKED#0" not in [row["account"] for row in data["accounts"]]
    quote = signer(tmp_path, keystow, "quote", account="work/HERMES_LOCKED#0", chain="sepolia", to="0x" + "5e" * 20,
                   amount="0.01")
    assert quote["ok"] is False and "no seed phrase 'work/HERMES_LOCKED'" in quote["error"]


def test_a_wallet_with_an_exposure_nobody_knows_is_a_problem_and_never_read(tmp_path, keystow):
    odd = {"name": "wallets/work/HERMES_ODD", "type": "mnemonic-phrase", "exposure": "someday", "value": LOCKED_WORDS}
    fill(keystow, EXISTING + [odd])
    data = signer(tmp_path, keystow, "accounts", count=1)["data"]
    assert {s["source"]: s["problem"] for s in data["skipped"]} == {
        "work/HERMES_ODD": "its exposure is not known; Hermes does not read it"}
    assert "wallets/work/HERMES_ODD" not in [call[1] for call in calls(keystow) if call[0] == "get"]
    assert "work/HERMES_ODD#0" not in [row["account"] for row in data["accounts"]]


def test_a_hermes_wallet_a_launch_receives_gets_the_warning(tmp_path, keystow):
    fill(keystow, EXISTING + [INJECTED])
    data = signer(tmp_path, keystow, "accounts", count=1)["data"]
    assert {w["source"]: w["warning"] for w in data["warnings"]} == {
        "work/HERMES_INJECTED": "its exposure is inject: a launch whose configuration names wallets/work/ would "
                                "receive it in its environment; the user runs `keystow edit "
                                "wallets/work/HERMES_INJECTED --exposure explicit`"}  # TEAM_SEED is injected too, but watch-only


def test_without_the_cli_the_wallet_says_so(tmp_path, keystow):
    (keystow / "keystow").unlink()
    reply = signer(tmp_path, keystow, "accounts", count=1)
    assert reply["ok"] is False and reply["error"] == (
        "the keystow CLI is not available on this machine, so the wallet cannot find seed phrases or keys")
