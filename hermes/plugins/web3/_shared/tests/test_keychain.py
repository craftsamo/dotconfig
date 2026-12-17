import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


keychain = _load("web3_keychain_test", ROOT / "keychain.py")


def _entry(name, type_=None, exposure="explicit", description=None, readable=True, **fields):
    """One item of `keystow ls --json` (format 1): its name, exposure and fields, never a value."""
    if not readable:
        return {"name": name, "readable": False}
    if type_:
        fields["type"] = type_
    if description is not None:
        fields["description"] = description
    return {"name": name, "exposure": exposure, "fields": fields, "created": "2026-10-07T10:00:00Z",
            "modified": "2026-10-07T10:00:00Z"}


def _listing(*entries):
    return json.dumps({"format": 1, "items": list(entries)})


ENTRIES = [
    _entry("wallets/work/EXCHANGE_API_KEY", "api-key"),
    _entry("wallets/work/HERMES_MAIN", "mnemonic-phrase", description="hermes only"),
    _entry("wallets/work/DEPLOYER", "private-key", exposure="inject"),
    _entry("wallets/work/OLD_SEED", "mnemonic-phrase"),
    _entry("wallets/work/SOME_TOKEN", "token"),
    _entry("wallets/work/UNTYPED"),
    _entry("wallets/work/deeper/HERMES_DEEP", "mnemonic-phrase"),
    _entry("wallets/TOP_SEED", "mnemonic-phrase"),
    _entry("wallets/other/TEAM_KEY", "private-key", description={"ref": "NOTE"}),
    _entry("hermes/web3-rpc/ALCHEMY_API_KEY", "api-key"),
]
LISTING = _listing(*ENTRIES)
LOCKED = [
    _entry("wallets/work/HERMES_LOCKED", "mnemonic-phrase", exposure="protected"),
    _entry("wallets/work/HERMES_BROKEN", readable=False),
    _entry("wallets/work/PROD_BROKEN", readable=False),
]


class Keystow:
    """A stand-in for subprocess.run that plays the keystow CLI and records every call it gets."""

    def __init__(self, monkeypatch, tmp_path, listing=LISTING, values=None, status=None):
        self.calls, self.inputs = [], []
        self.listing, self.values, self.status = listing, values or {}, status or {}
        cli = tmp_path / "keystow"
        cli.write_text("")
        cli.chmod(0o755)
        monkeypatch.setattr(keychain, "KEYSTOW", cli)
        monkeypatch.setattr(keychain.subprocess, "run", self)

    def __call__(self, cmd, **kwargs):
        args = cmd[1:]
        self.calls.append(args)
        self.inputs.append((kwargs.get("stdin"), kwargs.get("input")))
        code = self.status.get(args[0], 0)
        if args[0] == "ls":
            return subprocess.CompletedProcess(cmd, code, stdout=self.listing if code == 0 else "", stderr="")
        if args[0] == "get":
            code = self.status.get(args[1], code)
            return subprocess.CompletedProcess(cmd, code, stdout=self.values.get(args[1], "value\n"), stderr="")
        return subprocess.CompletedProcess(cmd, code, stdout="", stderr="")

    def gets(self):
        return [args[1] for args in self.calls if args[0] == "get"]


def test_only_items_directly_inside_a_project_folder_are_seen():
    rows = keychain.parse_rows(LISTING)
    assert [(row["project"], row["name"]) for row in rows] == [
        ("other", "TEAM_KEY"), ("work", "DEPLOYER"), ("work", "EXCHANGE_API_KEY"), ("work", "HERMES_MAIN"),
        ("work", "OLD_SEED"), ("work", "SOME_TOKEN"), ("work", "UNTYPED")]


def test_the_type_alone_decides_the_kind():
    found = keychain.parse_listing(LISTING)
    assert found == [
        {"project": "other", "name": "TEAM_KEY", "label": "private-key", "memo": None, "exposure": "explicit",
         "readable": True, "role": "key", "use": "watch"},
        {"project": "work", "name": "DEPLOYER", "label": "private-key", "memo": None, "exposure": "inject",
         "readable": True, "role": "key", "use": "watch"},
        {"project": "work", "name": "HERMES_MAIN", "label": "mnemonic-phrase", "memo": "hermes only",
         "exposure": "explicit", "readable": True, "role": "seed", "use": "sign"},
        {"project": "work", "name": "OLD_SEED", "label": "mnemonic-phrase", "memo": None, "exposure": "explicit",
         "readable": True, "role": "seed", "use": "watch"},
    ]
    assert [keychain.source_id(item) for item in found] == ["other/TEAM_KEY", "work/DEPLOYER", "work/HERMES_MAIN",
                                                             "work/OLD_SEED"]


def test_the_order_is_by_project_then_name_whatever_order_keystow_lists_in():
    # keystow lists full names in byte order: "work-dev/…" ("-" is 0x2d) comes before "work/…" ("/" is 0x2f)
    entries = [_entry("wallets/work-dev/HERMES_COPY", "mnemonic-phrase"),
               _entry("wallets/work/HERMES_MAIN", "mnemonic-phrase"),
               _entry("wallets/work/ALPHA", "private-key")]
    assert min(entry["name"] for entry in entries) == "wallets/work-dev/HERMES_COPY"
    expected = ["work/ALPHA", "work/HERMES_MAIN", "work-dev/HERMES_COPY"]
    for order in (entries, entries[::-1]):
        listing = _listing(*order)
        assert [keychain.source_id(row) for row in keychain.parse_rows(listing)] == expected
        assert [keychain.source_id(item) for item in keychain.parse_listing(listing)] == expected


def test_a_listing_is_told_from_text_that_is_not_one():
    assert keychain.parse_items('{"format":1,"items":[]}') == []
    assert [item["name"] for item in keychain.parse_items(LISTING)][:2] == ["wallets/work/EXCHANGE_API_KEY",
                                                                           "wallets/work/HERMES_MAIN"]
    for text in ("", "not json", "[]", '{"format": 2, "items": []}', '{"format": 1, "items": 3}'):
        assert keychain.parse_items(text) is None


@pytest.mark.parametrize("type_, role", [("mnemonic-phrase", "seed"), ("private-key", "key"),
                                         ("MNEMONIC", None), ("Mnemonic-Phrase", None), ("seed phrase", None),
                                         ("PRIVATE_KEY", None), ("api-key", None), ("token", None), ("", None)])
def test_a_type_is_a_wallet_only_when_keystow_names_it_so(type_, role):
    assert keychain.kind_of(type_) == role


def test_the_exposure_is_read_from_the_listing():
    listing = _listing(_entry("wallets/w/A_SEED", "mnemonic-phrase", exposure="protected"),
                       _entry("wallets/w/B_SEED", "mnemonic-phrase", exposure="inject"),
                       _entry("wallets/w/C_SEED", "mnemonic-phrase", exposure="whatever"),
                       {"name": "wallets/w/D_SEED", "fields": {"type": "mnemonic-phrase"}})
    assert [(item["name"], item["exposure"]) for item in keychain.parse_listing(listing)] == [
        ("A_SEED", "protected"), ("B_SEED", "inject"), ("C_SEED", ""), ("D_SEED", "")]


def test_a_wallet_whose_exposure_is_not_known_is_never_read(monkeypatch, tmp_path):
    listing = _listing(_entry("wallets/w/A_SEED", "mnemonic-phrase", exposure="whatever"),
                       {"name": "wallets/w/B_SEED", "fields": {"type": "mnemonic-phrase"}},
                       _entry("wallets/w/C_SEED", "mnemonic-phrase", exposure="explicit"))
    keystow = Keystow(monkeypatch, tmp_path, listing=listing)
    items = {item["id"]: item for item in keychain.discover()}
    assert keystow.gets() == ["wallets/w/C_SEED"]
    for name in ("w/A_SEED", "w/B_SEED"):
        assert items[name]["value"] is None
        assert items[name]["problem"] == "its exposure is not known; Hermes does not read it"
    assert items["w/C_SEED"]["value"] == "value" and not items["w/C_SEED"].get("problem")


def test_an_item_whose_document_cannot_be_read_is_listed_without_a_type():
    rows = keychain.parse_rows(_listing(*LOCKED))
    broken = [row for row in rows if not row["readable"]]
    assert [row["name"] for row in broken] == ["HERMES_BROKEN", "PROD_BROKEN"]
    assert all(row["label"] == "" and row["memo"] is None for row in broken)
    assert keychain.parse_listing(_listing(*LOCKED)) == [
        {"project": "work", "name": "HERMES_LOCKED", "label": "mnemonic-phrase", "memo": None,
         "exposure": "protected", "readable": True, "role": "seed", "use": "sign"}]


def test_a_field_that_is_not_text_is_ignored():
    listing = _listing(_entry("wallets/w/X_SEED", "mnemonic-phrase", description={"ref": "NOTE"}),
                       {"name": "wallets/w/Y_SEED", "exposure": "explicit", "fields": {"type": {"ref": "T"}}})
    assert [(row["name"], row["label"], row["memo"]) for row in keychain.parse_rows(listing)] == [
        ("X_SEED", "mnemonic-phrase", None), ("Y_SEED", "", None)]


@pytest.mark.parametrize("name, use", [
    ("HERMES", "sign"), ("HERMES_MAIN", "sign"), ("PROJECTX_HERMES", "sign"), ("hermes-deploy", "sign"),
    ("A_HERMES_B", "sign"), ("PROD_MNEMONIC", "watch"), ("THERMES_KEY", "watch"), ("HERMESX", "watch"),
    ("", "watch")])
def test_hermes_in_the_name_as_a_word_marks_a_wallet_it_may_sign_with(name, use):
    assert keychain.use_of(name) == use


@pytest.mark.parametrize("text", ["", "[]\n", "no items\n", "{}", '{"name": "wallets/w/HERMES_MAIN"}',
                                  '{"format": 2, "items": []}', '{"format": 1, "items": {}}',
                                  '[{"project": "w", "name": "HERMES_MAIN", "kind": "MNEMONIC"}]'])
def test_an_empty_or_foreign_listing_yields_nothing(text):
    assert keychain.parse_rows(text) == [] and keychain.parse_listing(text) == []


def test_an_empty_folder_lists_no_wallet():
    assert keychain.parse_listing('{"format":1,"items":[]}') == []


def test_without_the_keystow_cli_the_wallet_is_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(keychain, "KEYSTOW", tmp_path / "missing")
    message = ("the keystow CLI is not available on this machine, so the wallet cannot find seed phrases or "
               "keys")
    with pytest.raises(keychain.KeychainError) as caught:
        keychain.discover()
    assert str(caught.value) == message


def test_one_listing_finds_every_wallet_and_only_wallets_are_read(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path)
    items = keychain.discover()
    assert [c for c in keystow.calls if c[0] != "get"] == [["ls", "wallets/", "--json"]]  # one listing, every project
    assert keystow.gets() == ["wallets/other/TEAM_KEY", "wallets/work/DEPLOYER", "wallets/work/HERMES_MAIN",
                              "wallets/work/OLD_SEED"]
    assert all(stdin is subprocess.DEVNULL and given is None for stdin, given in keystow.inputs)
    assert [item["id"] for item in items] == ["other/TEAM_KEY", "work/DEPLOYER", "work/HERMES_MAIN",
                                              "work/OLD_SEED"]
    assert all(item["value"] == "value" and not item.get("problem") for item in items)


def test_sign_only_never_reads_a_watch_only_value(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path)
    items = keychain.discover(sign_only=True)
    assert keystow.gets() == ["wallets/work/HERMES_MAIN"]
    assert [item["id"] for item in items] == ["work/HERMES_MAIN"]


def test_a_protected_wallet_is_listed_but_never_read(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, listing=_listing(*ENTRIES, *LOCKED))
    items = {item["id"]: item for item in keychain.discover()}
    assert "wallets/work/HERMES_LOCKED" not in keystow.gets()
    locked = items["work/HERMES_LOCKED"]
    assert (locked["use"], locked["role"], locked["exposure"]) == ("sign", "seed", "protected")
    assert locked["value"] is None and locked["problem"] == "protected by Touch ID; Hermes does not read it"
    assert "work/HERMES_MAIN" in [item["id"] for item in keychain.discover(sign_only=True)]
    assert "wallets/work/HERMES_LOCKED" not in keystow.gets()


def test_an_unreadable_item_is_a_problem_and_never_read(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, listing=_listing(*ENTRIES, *LOCKED))
    items = {item["id"]: item for item in keychain.discover()}
    for name in ("work/HERMES_BROKEN", "work/PROD_BROKEN"):
        assert items[name]["value"] is None and items[name]["problem"] == "its document cannot be read"
    assert not [name for name in keystow.gets() if name.endswith("_BROKEN")]
    assert [item["id"] for item in keychain.discover(sign_only=True)] == [
        "work/HERMES_BROKEN", "work/HERMES_LOCKED", "work/HERMES_MAIN"]  # PROD_BROKEN is not Hermes's to report


def test_a_value_that_cannot_be_read_is_none_and_the_others_are_still_read(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, status={"wallets/work/HERMES_MAIN": 7, "wallets/work/OLD_SEED": 3})
    items = {item["id"]: item["value"] for item in keychain.discover()}
    assert items == {"work/HERMES_MAIN": None, "work/DEPLOYER": "value", "work/OLD_SEED": None,
                     "other/TEAM_KEY": "value"}
    assert len(keystow.gets()) == 4


def test_a_listing_that_cannot_be_read_is_an_error(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, status={"ls": 7})
    with pytest.raises(keychain.KeychainError, match="keystow ls failed"):
        keychain.discover()


@pytest.mark.parametrize("text", ["", "not json", "{", "[]", "{}", '{"format":2,"items":[]}', '{"format":1,"items":3}'])
def test_output_that_is_not_a_listing_is_an_error_never_an_empty_folder(monkeypatch, tmp_path, text):
    Keystow(monkeypatch, tmp_path, listing=text)
    for call in (keychain.rows, keychain.inventory, keychain.discover):
        with pytest.raises(keychain.KeychainError, match="printed no listing, so the wallets could not be listed"):
            call()
    assert keychain.parse_rows(text) == [] and keychain.parse_listing(text) == []  # callers that parse their own


def test_an_empty_listing_is_an_empty_folder_not_an_error(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, listing='{"format":1,"items":[]}')
    assert keychain.rows() == [] and keychain.inventory() == {} and keychain.discover() == []


def test_the_inventory_holds_every_item_directly_inside_a_project_of_any_type(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, listing=_listing(*ENTRIES, *LOCKED))
    found = keychain.inventory()
    assert list(found) == ["other", "work"]
    assert [row["name"] for row in found["work"]] == [
        "DEPLOYER", "EXCHANGE_API_KEY", "HERMES_BROKEN", "HERMES_LOCKED", "HERMES_MAIN", "OLD_SEED", "PROD_BROKEN",
        "SOME_TOKEN", "UNTYPED"]


def test_a_folder_with_nothing_directly_inside_is_not_a_project(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, listing=_listing(_entry("wallets/lonely/deeper/HERMES_X", "mnemonic-phrase"),
                                                    _entry("wallets/TOP", "token")))
    assert keychain.inventory() == {}


def test_a_new_wallet_is_stored_create_only_with_the_value_on_stdin(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path)
    keychain.store("work", "HERMES_NEW", "Testnet · 24 words · EVM#0 0xabc", "secret words here")
    assert keystow.calls == [["set", "wallets/work/HERMES_NEW", "type=mnemonic-phrase",
                              "description=Testnet · 24 words · EVM#0 0xabc", "--exposure", "explicit"]]
    assert keystow.inputs == [(None, "secret words here\n")]
    assert "secret words here" not in " ".join(keystow.calls[0]) and "--replace" not in keystow.calls[0]


def test_keystows_refusal_of_a_taken_name_is_reported_as_existing(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path, status={"set": 5})
    with pytest.raises(keychain.KeychainExists, match="wallets/work/HERMES_NEW already exists"):
        keychain.store("work", "HERMES_NEW", "memo", "words")


@pytest.mark.parametrize("code", [2, 6])
def test_usage_and_invalid_input_are_refusals_with_nothing_written(monkeypatch, tmp_path, code):
    Keystow(monkeypatch, tmp_path, status={"set": code})
    with pytest.raises(keychain.KeychainError, match=f"keystow set refused it \\(exit {code}\\)") as caught:
        keychain.store("work", "HERMES_NEW", "memo", "words")
    assert not isinstance(caught.value, (keychain.KeychainExists, keychain.KeychainUnknown))


@pytest.mark.parametrize("code", [1, 3, 4, 7, 8, 125])
def test_any_other_end_of_a_store_is_an_outcome_not_known(monkeypatch, tmp_path, code):
    Keystow(monkeypatch, tmp_path, status={"set": code})  # keystow verifies after it has inserted
    with pytest.raises(keychain.KeychainUnknown, match=f"keystow set ended with status {code}") as caught:
        keychain.store("work", "HERMES_NEW", "memo", "words")
    assert not isinstance(caught.value, (keychain.KeychainExists, keychain.KeychainTimeout))


def test_a_store_that_is_cut_off_says_it_may_still_have_happened(monkeypatch, tmp_path):
    Keystow(monkeypatch, tmp_path)

    def slow(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 1)

    monkeypatch.setattr(keychain.subprocess, "run", slow)
    with pytest.raises(keychain.KeychainTimeout) as caught:
        keychain.store("work", "HERMES_NEW", "memo", "words")
    assert isinstance(caught.value, keychain.KeychainUnknown)


@pytest.mark.parametrize("code", [-9, -15, -6])
def test_a_store_ended_by_a_signal_is_like_a_timeout(monkeypatch, tmp_path, code):
    Keystow(monkeypatch, tmp_path, status={"set": code})
    with pytest.raises(keychain.KeychainTimeout, match=f"ended by signal {-code}") as caught:
        keychain.store("work", "HERMES_NEW", "memo", "words")
    assert isinstance(caught.value, keychain.KeychainUnknown)


def test_a_wallet_is_read_back_by_its_full_name(monkeypatch, tmp_path):
    keystow = Keystow(monkeypatch, tmp_path, values={"wallets/work/HERMES_NEW": "  the words \n"})
    assert keychain.read("work", "HERMES_NEW") == "the words"
    assert keystow.calls == [["get", "wallets/work/HERMES_NEW"]]


@pytest.mark.parametrize("scope", [None, "", "Shared", "shared"])
def test_no_scope_is_not_a_refusal(scope):
    assert keychain.scope_refusal(scope) is None


@pytest.mark.parametrize("scope", ["testnet", "ops", "work", " ", 3, ["x"]])
def test_any_other_scope_is_refused(scope):
    assert keychain.scope_refusal(scope) == ("a wallet lies directly inside its project's folder "
                                             "(wallets/<project>/<NAME>); there is no scope")


def test_the_cli_is_found_on_the_path_first(monkeypatch):
    monkeypatch.setattr(keychain.shutil, "which", lambda name: "/somewhere/keystow")
    assert keychain._keystow_cli() == Path("/somewhere/keystow")
    monkeypatch.setattr(keychain.shutil, "which", lambda name: None)
    assert keychain._keystow_cli().name == "keystow"


SYSTEM_PYTHON = Path("/usr/bin/python3")


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3")
def test_the_parser_loads_and_runs_under_the_system_python(tmp_path):
    """scripts/web3.sh loads keychain.py by path with the system python3, which has the standard library only."""
    code = ("import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('keychain', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "print(','.join(i['project'] + '/' + i['name'] for i in module.parse_listing(sys.stdin.read())))\n")
    proc = subprocess.run([str(SYSTEM_PYTHON), "-I", "-c", code, str(ROOT / "keychain.py")], input=LISTING,
                          capture_output=True, text=True, timeout=30, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "other/TEAM_KEY,work/DEPLOYER,work/HERMES_MAIN,work/OLD_SEED"
