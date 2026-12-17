"""Find the user's wallet secrets in keystow by their type (docs/web3.md "Accounts").

Its reads run inside the signer only; ``rpc.py`` shares the CLI's place and the listing's parser for the
provider keys' folder, and the gateway's own Python never loads it. One ``keystow ls wallets/ --json`` lists
every item under ``wallets/``: names, types and exposure, never a value. A wallet lies directly inside a
project's folder (``wallets/<project>/<NAME>``) and has the type ``mnemonic-phrase`` (a seed phrase) or ``private-key``;
nothing deeper, nothing directly inside ``wallets/`` and no other type is one. Only a wallet's value is then
read with ``keystow get``, stdin closed, and only one whose exposure is ``explicit`` or ``inject``: a
``protected`` read raises a Touch ID dialog, which an unattended process must not, and an exposure that is
not known is not read either. No other secret's value is ever read. Without the keystow CLI the wallet is
unavailable. Wallets come in project order, then name order, whatever order keystow lists them in: when one
secret is stored under two signing names, the signer keeps the first.

The listing is read as JSON, never as the people's table, which changes with them. An item whose document
cannot be read is listed without fields and is never read.

The type says what an item is; its name says whether Hermes may sign with it: a name with HERMES as one of
its ``_`` / ``-`` separated words (``HERMES_MAIN``, ``PROJECTX_HERMES``) is a Hermes wallet ("sign"), any
other name is watch-only ("watch"), so a project's own wallets never sign by accident. The listing's
``exposure`` says who may read the item: ``explicit`` by name only, ``protected`` by name after Touch ID,
``inject`` also by every launch whose configuration names the project's folder; a Hermes wallet should be
``explicit``.

``store`` writes one new item through ``keystow set`` (create-only; the value on stdin, never in argv), and
``read`` reads one back; both are for a new Hermes wallet only (``seeds.py``).

Standard library only, and importable by the system ``python3`` (3.9): ``scripts/web3.sh`` loads it by path.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def _keystow_cli() -> Path:
    """keystow by PATH, else where Homebrew puts it."""
    places = ("/opt/homebrew/bin/keystow", "/usr/local/bin/keystow")
    return Path(shutil.which("keystow") or next((p for p in places if Path(p).exists()), places[0]))


KEYSTOW = _keystow_cli()
TIMEOUT = 20
ROOT = "wallets"
SEED_TYPE = "mnemonic-phrase"
KEY_TYPE = "private-key"
ROLES = {SEED_TYPE: "seed", KEY_TYPE: "key"}
EXPLICIT, INJECT, PROTECTED = "explicit", "inject", "protected"
EXPOSURES = (EXPLICIT, INJECT, PROTECTED)
READ_EXPOSURES = (EXPLICIT, INJECT)  # the exposures a value is read at: no dialog is raised for them
MARK = "hermes"
EXIT_EXISTS = 5  # keystow set: the name is taken
REFUSED_EXITS = (2, 6)  # keystow set: usage, invalid input; with exit 5, the only ends that wrote nothing
UNAVAILABLE = ("the keystow CLI is not available on this machine, so the wallet cannot find seed phrases or "
               "keys")
PROTECTED_NOTE = "protected by Touch ID; Hermes does not read it"
UNREADABLE_NOTE = "its document cannot be read"
UNKNOWN_EXPOSURE_NOTE = "its exposure is not known; Hermes does not read it"
NO_SCOPE = "a wallet lies directly inside its project's folder (wallets/<project>/<NAME>); there is no scope"


class KeychainError(Exception):
    pass


class KeychainUnknown(KeychainError):
    """A write whose outcome is not known: keystow may have stored the item before it ended as it did."""


class KeychainTimeout(KeychainUnknown):
    """The ``keystow`` call was cut off (a timeout, or a signal): what it was doing may still happen."""


class KeychainExists(KeychainError):
    """``keystow set`` refused the write because an item of that name is already stored."""


def kind_of(item_type: str) -> str | None:
    """'seed', 'key' or None for an item's type: the two wallet types, exactly as keystow names them."""
    return ROLES.get(item_type)


def use_of(name: str) -> str:
    """'sign' for a name with HERMES as one of its words, else 'watch'."""
    return "sign" if MARK in re.split(r"[_\-\s.]+", (name or "").lower()) else "watch"


def scope_refusal(scope) -> str | None:
    """Why a ``scope`` argument is refused, or None when it is left out or is "Shared"."""
    return None if scope in (None, "", "Shared", "shared") else NO_SCOPE


def item_name(project: str, name: str) -> str:
    """The full keystow name of a wallet: ``wallets/<project>/<name>``."""
    return f"{ROOT}/{project}/{name}"


def source_id(item: dict) -> str:
    """The source of a wallet: ``<project>/<name>``; an account is ``<source>#<index>`` for a seed."""
    return f"{item['project']}/{item['name']}"


def _run(args: list[str], value: str | None = None) -> subprocess.CompletedProcess:
    if not os.access(KEYSTOW, os.X_OK):
        raise KeychainError(UNAVAILABLE)
    feed = {"stdin": subprocess.DEVNULL} if value is None else {"input": value + "\n"}
    try:
        # errors="replace": a stray non-UTF-8 byte in a listed description must not hide the wallets
        return subprocess.run([str(KEYSTOW), *args], capture_output=True, text=True, errors="replace",
                              timeout=TIMEOUT, **feed)
    except subprocess.TimeoutExpired:
        raise KeychainTimeout("the Keychain did not answer in time") from None


def _out(args: list[str]) -> str:
    proc = _run(args)
    if proc.returncode != 0:
        raise KeychainError(f"keystow {args[0]} failed")
    return proc.stdout


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def parse_items(text: str) -> list[dict] | None:
    """The items of one ``keystow ls <folder>/ --json`` listing, each with its own ``name`` text; None when
    the text is not such a listing (format 1)."""
    try:
        listing = json.loads(text)
    except ValueError:
        return None
    items = listing.get("items") if isinstance(listing, dict) and listing.get("format") == 1 else None
    if not isinstance(items, list):
        return None
    return [item for item in items if isinstance(item, dict) and isinstance(item.get("name"), str)]


def exposure_of(item: dict) -> str:
    """An item's exposure as keystow lists it, or "" when it is missing or not one keystow names."""
    exposure = item.get("exposure")
    return exposure if exposure in EXPOSURES else ""


def parse_rows(text: str) -> list[dict]:
    """Every item lying directly inside a project folder of one ``keystow ls wallets/ --json`` listing,
    of any type, values never included, sorted by project and then name (the order does not depend on the
    listing's). Anything that is not such a listing yields nothing."""
    found = []
    for item in parse_items(text) or []:
        parts = item["name"].split("/")
        if len(parts) != 3 or parts[0] != ROOT or not parts[1] or not parts[2]:
            continue
        fields = item.get("fields") if isinstance(item.get("fields"), dict) else {}
        found.append({"project": parts[1], "name": parts[2], "label": _text(fields.get("type")),
                      "memo": _text(fields.get("description")) or None, "exposure": exposure_of(item),
                      "readable": item.get("readable") is not False})
    return sorted(found, key=lambda row: (row["project"], row["name"]))


def _wallet(row: dict) -> dict:
    return {**row, "role": kind_of(row["label"]), "use": use_of(row["name"])}


def parse_listing(text: str) -> list[dict]:
    """Wallet items of one ``keystow ls wallets/ --json`` listing."""
    return [item for item in map(_wallet, parse_rows(text)) if item["role"]]


def rows() -> list[dict]:
    """Every item directly inside a project folder, names and metadata only. Output that is not a format-1
    listing is an error, never an empty folder: a caller must not read it as "nothing is there"."""
    text = _out(["ls", f"{ROOT}/", "--json"])
    if parse_items(text) is None:
        raise KeychainError("keystow ls printed no listing, so the wallets could not be listed")
    return parse_rows(text)


def inventory() -> dict[str, list[dict]]:
    """Each project folder that holds an item directly inside it, with those items."""
    found: dict[str, list[dict]] = {}
    for row in rows():
        found.setdefault(row["project"], []).append(row)
    return found


def store(project: str, name: str, comment: str, value: str) -> None:
    """A new ``mnemonic-phrase`` item that no launch receives (exposure ``explicit``); the value goes on
    stdin. keystow's ``set`` is create-only: it refuses a name that is taken (``KeychainExists``). Only its
    exits 5, 2 and 6 are refusals with nothing written (``KeychainExists``, ``KeychainError``); keystow
    verifies after it has inserted, so any other non-zero exit is ``KeychainUnknown``, like a timeout; a
    process ended by a signal is a ``KeychainTimeout``."""
    full = item_name(project, name)
    proc = _run(["set", full, f"type={SEED_TYPE}", f"description={comment}", "--exposure", EXPLICIT], value=value)
    if proc.returncode == 0:
        return
    if proc.returncode < 0:  # killed by a signal: like a timeout, it may or may not have written
        raise KeychainTimeout(f"keystow set was ended by signal {-proc.returncode}")
    if proc.returncode == EXIT_EXISTS:
        raise KeychainExists(f"{full} already exists")
    if proc.returncode in REFUSED_EXITS:
        raise KeychainError(f"keystow set refused it (exit {proc.returncode})")
    raise KeychainUnknown(f"keystow set ended with status {proc.returncode}")


def read(project: str, name: str) -> str:
    return _out(["get", item_name(project, name)]).strip()


def discover(sign_only: bool = False) -> list[dict]:
    """Every wallet seed phrase and private key in keystow, with its value; with sign_only, the Hermes
    wallets alone (watch-only values are then never read). Items come in project, then name order. A value
    is asked for only when the exposure is ``explicit`` or ``inject``: an item whose document cannot be
    read, a ``protected`` wallet and one whose exposure is not known carry a ``problem`` and no value."""
    items = [item for item in map(_wallet, rows()) if item["role"] or not item["readable"]]
    if sign_only:
        items = [item for item in items if item["use"] == "sign"]
    for item in items:
        item["id"] = source_id(item)
        item["value"] = None
        if not item["readable"]:
            item["problem"] = UNREADABLE_NOTE
        elif item["exposure"] == PROTECTED:
            item["problem"] = PROTECTED_NOTE
        elif item["exposure"] not in READ_EXPOSURES:
            item["problem"] = UNKNOWN_EXPOSURE_NOTE
        else:
            try:
                item["value"] = read(item["project"], item["name"])
            except KeychainError:
                pass
    return items
