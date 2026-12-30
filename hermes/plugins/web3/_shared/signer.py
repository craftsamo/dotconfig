"""The wallet's signer: one operation per process, run by the web3 venv's interpreter.

The only code that reads wallet secrets: every keystow item under ``wallets/<project>/`` whose type is a
seed phrase or a private key, found by ``keychain.discover`` (other secrets are never read). Only those with
HERMES in their name sign; the rest are watch-only. Seeds, keys and raw signed transactions stay in
this process: replies carry addresses, quotes, approval card text and transaction hashes, and every
string leaving is scrubbed of the values it read.

    {"op": "accounts" | "quote" | "verify" | "send" | "status" | "wallet_check" | "wallet_create",
     "state": "<the wallet's state directory>", …the op's arguments}
    → {"ok": true, "data": {…}} or {"ok": false, "error": "…"}

Accounts are ``<source>#<index>`` for a seed (``hermes/HERMES_MAIN#0``) and ``<source>`` for a key, where a
source is ``<project>/<name>``. A quote is the exact transfer, built and simulated, stored
as a single-use file that expires after ``QUOTE_TTL`` and carries an HMAC keyed from its sending
secret, so neither its transaction nor its card can be edited between approval and send. ``send``
re-checks the MAC, the expiry, the hourly cap and — for a send approved as own — that the recipient
really is one of the secrets' addresses; the quote is consumed and written to the ledger before it is
broadcast. After the broadcast, with the lock released, the send waits up to ``CONFIRM_WAIT`` seconds
for the transaction to land and reports ``confirmed``, ``failed`` (landed but reverted: only the fee
was spent) or ``pending``, which the ledger records beside the outcome. Quote files are deleted an hour after they expire, whenever a new quote is made: an
expired quote can never be sent, and the ledger, not the file, keeps a sent one from going again.

``wallet_check`` normalizes a new Hermes wallet's spec and returns its approval cards and digest;
``wallet_create`` re-checks the spec against that approved digest and the hourly cap, makes the seed
phrase here, stores it with ``keystow set`` (create-only, exposure ``explicit``, the phrase on stdin) and reads
the Keychain back to confirm the item is found as a Hermes wallet, ``explicit``, with the same account #0. The
phrase never leaves this process. ``_sources`` (a list of items with values), ``_rpc`` and ``_keystow`` (a
stand-in ``keystow`` CLI, with ``_keystow_timeout``) are honoured only under the engine's tests
(``WEB3_ENGINE_TEST=1``).
Contract: docs/web3.md "Transfers", "Approval" and "New wallets".
"""

from __future__ import annotations

import base64
from datetime import datetime
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
import html
import json
import os
from pathlib import Path
import re
import secrets as random
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cctp  # noqa: E402
import chains  # noqa: E402
import evm  # noqa: E402
import fees  # noqa: E402
import keychain  # noqa: E402
import ledger  # noqa: E402
import prices  # noqa: E402
import rpc  # noqa: E402
import seeds  # noqa: E402
from rpc import ChainError  # noqa: E402
from words import Words, mark  # noqa: E402

QUOTE_TTL = 900            # outlives the 600 s approval wait
PRUNE_AFTER = 3600         # a quote's file is deleted this long after it expired
CONFIRM_WAIT = 20          # seconds a send waits for its transaction to land, after the lock is released
CONFIRM_POLL = 2
POLL_TIMEOUT = 5           # per read while waiting
SEND_BUDGET = 140          # a send's whole run stays this far inside the plugin's 180 s deadline
OWN_INDEXES = 101          # each seed's accounts 0..100 count as own
LIST_DEFAULT = 5           # accounts lists this many per seed unless asked for more
GAS_MARGIN = Decimal("1.2")
SOL_SIG_FEE = 5000
ATA_SPACE = {"TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA": 165, "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb": 170}
SYSTEM = "11111111111111111111111111111111"
ATA_PROGRAM = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
QUOTE_ID = re.compile(r"^q[0-9a-f]{8}$")
KINDS = ("transfer", "revoke", "nft", "deposit")  # what a quote does; a revoke always asks on its card
SYMBOL = re.compile(r"^[A-Za-z0-9.$_-]{1,12}$")
MEMO_CLIP = 40
L1_ORACLES = fees.L1_ORACLES  # chains.py "fee": an L1 fee on top of gas
L1_MARGIN = 2              # the L1 base fee moves between quote and send
CARD_BUDGET = 480          # a chat cuts an approval card's reason at 500 escaped UTF-16 units
SHORT_BUDGET = 290         # a platform with a small budget cuts it at 300
SETUP = ("make a Hermes-only wallet with the create_wallet action (or `hermes/scripts/web3.sh new-wallet HERMES_MAIN -j "
         "<purpose> -p <project>`) in a project whose folder wallets/<project>/ already holds an item, or store one "
         "under a name with HERMES in it, like `keystow set "
         "wallets/<project>/HERMES_MAIN type=mnemonic-phrase --exposure explicit` (the phrase typed at its hidden "
         "prompt; a private key: `type=private-key`), which is also how the first wallet of a project is stored; "
         "seed phrases and keys under other names are watch-only")
INJECTED = ("its exposure is inject: a launch whose configuration names wallets/{project}/ would receive it in its "
            "environment; the user runs `keystow edit wallets/{project}/{name} --exposure explicit`")


# --- secrets ------------------------------------------------------------------------------------

class Secrets:
    """The wallet secrets of one call, held in memory only: seeds by source id, and keys by source
    id as (family, secret), each with its Keychain metadata. Only sources with HERMES in their name
    (``use`` "sign") sign or count as own; the others are watch-only. ``sign_only`` loads the Hermes
    wallets alone, for a call that signs or decides own and never names a watched wallet."""

    def __init__(self, payload: dict, items: list[dict] | None = None, sign_only: bool = False):
        from eth_account.hdaccount import seed_from_mnemonic
        from mnemonic import Mnemonic
        if items is None and rpc.testing() and payload.get("_sources") is not None:
            items = payload.get("_sources")
            if sign_only:
                items = [item for item in items
                         if keychain.use_of(item.get("name") or str(item.get("id", "")).rsplit("/", 1)[-1]) == "sign"]
        if items is None:
            try:
                items = keychain.discover(sign_only=sign_only)
            except keychain.KeychainError as exc:
                raise ChainError(str(exc)) from None
        self.seeds: dict[str, bytes] = {}
        self.keys: dict[str, tuple[str, object]] = {}
        self.meta: dict[str, dict] = {}
        self.problems: list[dict] = []
        self._found: dict[tuple[str, str], dict[str, str]] = {}  # addresses() by (family, use); secrets stay put
        fingerprints: dict[bytes, str] = {}
        # the name decides, here as in discovery: a secret stored under both kinds of name is kept as
        # the Hermes one, and anything without HERMES in its name is watch-only
        def name_of(item):
            return item.get("name") or str(item.get("id", "")).rsplit("/", 1)[-1]

        items = sorted(items, key=lambda item: keychain.use_of(name_of(item)) != "sign")
        for item in items:
            value, source = item.get("value"), item.get("id") or keychain.source_id(item)
            use = keychain.use_of(name_of(item))
            if item.get("problem"):
                self.problems.append({"source": source, "problem": item["problem"]})
                continue
            if value:
                rpc.SECRETS.append(value)
            if not value:
                self.problems.append({"source": source, "problem": "could not be read"})
                continue
            if item["role"] == "seed":
                words = " ".join(value.split())
                rpc.SECRETS.append(words)
                if not Mnemonic("english").check(words):
                    self.problems.append({"source": source, "problem": "of type mnemonic-phrase but not a valid "
                                                                       "English BIP39 phrase"})
                    continue
                secret = seed_from_mnemonic(words, "")
            else:
                parsed = self._parse_key(value.strip())
                if parsed is None:
                    self.problems.append({"source": source, "problem": "of type private-key but neither a 32-byte "
                                                                       "hex EVM key nor a Solana keypair"})
                    continue
                secret = parsed
            fingerprint = hashlib.sha256(self._material(secret)).digest()
            if fingerprint in fingerprints:
                self.problems.append({"source": source, "problem": f"the same secret as {fingerprints[fingerprint]}; "
                                                                   "ignored"})
                continue
            fingerprints[fingerprint] = source
            if item["role"] == "seed":
                self.seeds[source] = secret
            else:
                self.keys[source] = secret
            self.meta[source] = {"project": item.get("project"), "name": item.get("name"), "label": item.get("label"),
                                 "kind": item["role"], "use": use, "memo": one_line(item.get("memo"), MEMO_CLIP),
                                 "exposure": item.get("exposure") or ""}
        self._parents: dict[str, tuple[bytes, bytes]] = {}

    def signable(self, source: str) -> bool:
        return self.meta.get(source, {}).get("use") == "sign"

    @staticmethod
    def _material(secret) -> bytes:
        """The raw bytes of a seed (bytes) or a key ((family, secret))."""
        if isinstance(secret, bytes):
            return secret
        kind, value = secret
        return value if kind == "evm" else bytes(value)

    @staticmethod
    def _parse_key(value: str):
        text = value[2:] if value.startswith("0x") else value
        if len(text) == 64 and all(c in "0123456789abcdefABCDEF" for c in text):
            return "evm", bytes.fromhex(text)
        from solders.keypair import Keypair
        try:
            if value.startswith("["):
                return "solana", Keypair.from_bytes(bytes(json.loads(value)))
            return "solana", Keypair.from_base58_string(value)
        except Exception:
            return None

    def require_any(self) -> None:
        if not any(self.signable(source) for source in [*self.seeds, *self.keys]):
            raise ChainError("no Hermes seed phrase or private key is in the Keychain; " + SETUP)

    # derivation

    def _evm_parent(self, source: str) -> tuple[bytes, bytes]:
        """m/44'/60'/0'/0 of a seed, derived once per call."""
        from eth_account.hdaccount.deterministic import HDPath, derive_child_key, hmac_sha512
        if source not in self._parents:
            node = hmac_sha512(b"Bitcoin seed", self.seeds[source])
            key, code = node[:32], node[32:]
            for part in HDPath("m/44'/60'/0'/0")._path:
                key, code = derive_child_key(key, code, part)
            self._parents[source] = (key, code)
        return self._parents[source]

    def evm_key(self, source: str, index: int) -> bytes:
        from eth_account.hdaccount.deterministic import SoftNode, derive_child_key
        key, code = self._evm_parent(source)
        return derive_child_key(key, code, SoftNode(index))[0]

    def sol_keypair(self, source: str, index: int):
        from solders.keypair import Keypair
        return Keypair.from_seed_and_derivation_path(self.seeds[source], f"m/44'/501'/{index}'/0'")

    @staticmethod
    def evm_address(key: bytes) -> str:
        from eth_keys import keys
        return keys.PrivateKey(key).public_key.to_checksum_address()

    def account(self, account_id) -> tuple[str, int | None]:
        """(source, index) of an account id; index is None for a key."""
        if not isinstance(account_id, str) or not account_id:
            raise ChainError("account is required, like hermes/HERMES_MAIN#0; the accounts action lists them")
        source, _, index = account_id.partition("#")
        if index:
            if source not in self.seeds:
                raise ChainError(f"no seed phrase {source!r}; the accounts action lists them")
            if not index.isdigit() or int(index) > 2 ** 31 - 1:
                raise ChainError("the account index must be a number, like #0")
            return source, int(index)
        if source in self.keys:
            return source, None
        if source in self.seeds:
            raise ChainError(f"{source} is a seed phrase; name an account in it, like {source}#0")
        raise ChainError(f"no account {account_id!r}; the accounts action lists them")

    def address_of(self, account_id: str, family: str) -> str:
        """An account's address on a family, watch-only accounts included."""
        return self._derive(account_id, family)[0]

    def signer(self, account_id: str, family: str):
        """(address, signing secret) of an account Hermes may sign with on a chain family."""
        source, _ = self.account(account_id)
        if not self.signable(source):
            raise ChainError(f"{source} is watch-only (no HERMES in its name): Hermes reads its addresses but never "
                             "signs with it; a Hermes wallet is stored under a name like HERMES_MAIN")
        return self._derive(account_id, family)

    def _derive(self, account_id: str, family: str):
        source, index = self.account(account_id)
        if index is None:
            kind, secret = self.keys[source]
            if kind != family:
                raise ChainError(f"{source} is a{'n EVM' if kind == 'evm' else ' Solana'} key; it cannot sign on "
                                 f"{'EVM chains' if family == 'evm' else 'Solana'}")
            return (self.evm_address(secret), secret) if family == "evm" else (str(secret.pubkey()), secret)
        if family == "evm":
            key = self.evm_key(source, index)
            return self.evm_address(key), key
        pair = self.sol_keypair(source, index)
        return str(pair.pubkey()), pair

    def addresses(self, family: str, use: str) -> dict[str, str]:
        """Address → account id for every source of a use ('sign' or 'watch'): each seed's accounts
        0..100 and every key of the family. EVM addresses are lowercased. Derived once per call and kept, so
        a caller that asks twice (whose a destination is, then its Keychain name) pays for it once."""
        if (family, use) in self._found:
            return dict(self._found[(family, use)])
        found: dict[str, str] = {}
        for source in self.seeds:
            if self.meta[source]["use"] != use:
                continue
            for index in range(OWN_INDEXES):
                if family == "evm":
                    found.setdefault(self.evm_address(self.evm_key(source, index)).lower(), f"{source}#{index}")
                else:
                    found.setdefault(str(self.sol_keypair(source, index).pubkey()), f"{source}#{index}")
        for source, (kind, secret) in self.keys.items():
            if self.meta[source]["use"] != use or kind != family:
                continue
            found.setdefault(self.evm_address(secret).lower() if kind == "evm" else str(secret.pubkey()), source)
        self._found[(family, use)] = found
        return dict(found)

    def own(self, family: str) -> set[str]:
        """Every address the Hermes wallets control; watch-only wallets are not own."""
        return set(self.addresses(family, "sign"))

    def party(self, account_id: str) -> dict:
        """An account's Keychain metadata as the approval card shows it."""
        source, index = self.account(account_id)
        meta = self.meta[source]
        return {"account": account_id, "project": meta["project"], "name": meta["name"], "index": index,
                "memo": meta.get("memo"), "use": meta["use"]}

    def mac(self, quote: dict) -> str:
        """Keyed from the quote's sending secret; covers everything but the MAC and the consumed mark."""
        source = quote["source"]
        material = self._material(self.seeds[source] if source in self.seeds else self.keys[source])
        key = hashlib.sha256(b"hermes-web3-quote\x00" + material).digest()
        body = json.dumps({k: v for k, v in quote.items() if k not in ("mac", "consumed")}, sort_keys=True,
                          ensure_ascii=False)
        return hmac.new(key, body.encode(), hashlib.sha256).hexdigest()


class Rejected(ChainError):
    """The node answered the broadcast with an error: the transaction did not enter the network."""


class Unknown(ChainError):
    """The broadcast's answer never arrived: the transaction may or may not be in the network."""


def broadcast(r, method: str, params: list):
    try:
        reply = r.request(method, params)
    except ChainError as exc:
        raise Unknown(str(exc)) from None
    if reply.get("error"):
        error = reply["error"]
        message = error.get("message") if isinstance(error, dict) else error
        raise Rejected(f"{r.label} refused the transaction: {rpc.mask(message)[:300]}")
    return reply.get("result")


class Ctx:
    """What evm.resolve_address and evm.token_meta need."""

    def __init__(self, chain: str, override: str | None):
        self.chain, self.override = chain, override
        self.rpc = rpc.Rpc(chain, override)

    def rpc_for(self, chain: str):
        return rpc.Rpc(chain, self.override)


# --- amounts and cards --------------------------------------------------------------------------

def to_base(text, decimals: int) -> tuple[Decimal, int]:
    try:
        amount = Decimal(str(text).strip())
    except (InvalidOperation, ValueError):
        raise ChainError(f"amount must be a number like 0.05, got {text!r}") from None
    if not amount.is_finite() or amount <= 0:
        raise ChainError("amount must be above zero")
    base = amount * (Decimal(10) ** decimals)
    if base != base.to_integral_value():
        raise ChainError(f"amount has more than {decimals} decimal places")
    return amount.normalize(), int(base)


def plain(amount: Decimal) -> str:
    return format(amount.normalize(), "f")


def native_units(base: int, decimals: int) -> Decimal:
    return (Decimal(base) / (Decimal(10) ** decimals)).normalize()


def one_line(text, clip: int) -> str | None:
    """User text on one line, without control characters, clipped."""
    if not isinstance(text, str):
        return None
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    if not text:
        return None
    return text if len(text) <= clip else text[:clip - 1] + "…"


def card_units(text: str) -> int:
    """Length as a chat's approval card counts it: HTML-escaped, in UTF-16 units."""
    return len(html.escape(text).encode("utf-16-le")) // 2


NFT_STANDARDS = {"erc721": "ERC-721", "erc1155": "ERC-1155", "spl": "SPL"}


def _ends(text: str, head: int = 10, tail: int = 24) -> str:
    """A long id with both ends kept: sibling NFTs (one creator's storefront tokens, ENS names) share
    their first digits and differ in the last ones."""
    return text if len(text) <= head + tail + 1 else f"{text[:head]}…{text[-tail:]}"


def _what(quote: dict, say: Words, compact: bool = False) -> str:
    """What is sent. An NFT's full token id goes on a line of its own on the detailed card; the compact
    one shows both ends of it."""
    if quote.get("kind") == "nft":
        nft = quote["nft"]
        count = "" if quote["amount"] == "1" else f"{quote['amount']} × "
        token = f" #{_ends(nft['token_id'])}" if compact and nft["standard"] != "spl" else ""
        return say("{count}NFT{token} of \"{symbol}\" ({standard})", count=count, token=token, symbol=quote["symbol"],
                   standard=NFT_STANDARDS[nft["standard"]])
    if quote["asset"] == "native":
        what = f"{quote['amount']} {quote['symbol']}"
    else:
        what = say("{amount} \"{symbol}\" token", amount=quote["amount"], symbol=quote["symbol"])
    if quote.get("usd") is not None:
        what += say(" (≈ ${usd:,.2f})", usd=quote["usd"])
    return what


def _asset_line(quote: dict, say: Words) -> str:
    address = quote["asset_address"]
    if quote.get("kind") != "nft":
        return say("Token: {address}", address=address)
    if quote["nft"]["standard"] == "spl":
        return say("Mint: {address}", address=address)
    return say("Collection: {address}", address=address)


# whose a destination is: its line in the detailed card's To block, and the compact card's one line for it
TYPE_LINES = {"own": mark("Type: Your own"), "watch-only": mark("Type: Watch-only (external)"),
              "external": mark("Type: External")}
TO_LINES = {"own": mark("To (own): {address}"), "watch-only": mark("To (watch-only): {address}"),
            "external": mark("To (external): {address}")}


def _whose(quote: dict) -> str:
    if quote["own"]:
        return "own"
    return "watch-only" if quote.get("to_party") else "external"


def _party_lines(party: dict | None, address: str, drop: tuple, say: Words) -> list[str]:
    if not party:
        return [say("Address: {address}", address=address)]
    index = party.get("index")
    lines = [say("Project: {project}", project=party["project"]), say("Name: {name}", name=party["name"]),
             say("Address #{index}: {address}", index=index, address=address) if index is not None
             else say("Address (key): {address}", address=address)]
    if party.get("memo") and "memo" not in drop:
        lines.append(say("Memo: {memo}", memo=party["memo"]))
    return lines


def card(quote: dict, say: Words, drop: tuple = ()) -> str:
    """The detailed approval card (a chat, the app, CLI): the transfer first, then a block per side with the
    Keychain's project, name, address and memo; every value from this quote, addresses in full.
    A token's symbol is whatever its contract says, so it is quoted and the token's address shown."""
    info = chains.info(quote["chain"])
    expires = datetime.fromtimestamp(quote["expires"]).astimezone().strftime("%H:%M UTC%z")
    lines = [_chain_line(info, say)]
    if quote["asset"] != "native":
        lines.append(_asset_line(quote, say))
    lines.append(say("Send: {what}", what=_what(quote, say)))
    if quote.get("kind") == "nft" and quote["nft"]["standard"] != "spl":
        lines.append(say("Token ID: {id}", id=quote["nft"]["token_id"]))
    lines += [say("Fee: up to {fee} {symbol}", fee=quote["max_fee"], symbol=info["symbol"]),
              say("Quote: {id} · expires {time}", id=quote["id"], time=expires),
              "", say("--- From ---"), *_party_lines(quote["from_party"], quote["from"], drop, say),
              "", say("--- To ---"), say(TYPE_LINES[_whose(quote)])]
    if quote.get("ens"):
        lines.append(f"ENS: {quote['ens']}")
    lines += _party_lines(quote.get("to_party"), quote["to"], drop, say)
    return "\n".join(lines)


def _chain_line(info: dict, say: Words) -> str:
    return say("Chain: {chain}({net})", chain=info["name"],
               net=say("testnet") if info["testnet"] else say("MAINNET"))


def _mainnet_tag(info: dict, say: Words) -> str:
    """What opens a compact card's first line off a testnet."""
    return "" if info["testnet"] else say("MAINNET ")


def card_short(quote: dict, say: Words) -> str:
    """The compact approval card for surfaces with a small reason budget (the compact platforms): the facts that
    decide, addresses still in full."""
    info = chains.info(quote["chain"])
    net = _mainnet_tag(info, say)
    lines = [say("{net}Send {what} on {chain}", net=net, what=_what(quote, say, compact=True), chain=info["name"])]
    if quote["asset"] != "native":
        lines.append(_asset_line(quote, say))
    lines.append(say("From {account}: {address}", account=one_line(quote["account"], 40), address=quote["from"]))
    lines.append(say(TO_LINES[_whose(quote)], address=quote["to"]))
    lines.append(say("Fee ≤ {fee} {symbol} · {id}", fee=quote["max_fee"], symbol=info["symbol"], id=quote["id"]))
    text = "\n".join(lines)
    if card_units(text) > SHORT_BUDGET and quote.get("kind") == "nft":
        # the self-declared name and the standard go before any address, the id keeps both ends
        nft = quote["nft"]
        count = "" if quote["amount"] == "1" else f"{quote['amount']} × "
        token = "" if nft["standard"] == "spl" else f" #{_ends(nft['token_id'], 6, 18)}"
        head = say("{net}Send {count}NFT{token} on {chain}", net=net, count=count, token=token, chain=info["name"])
        text = "\n".join([head, *lines[1:]])
    elif card_units(text) > SHORT_BUDGET:
        # context goes first — the USD estimate, then the account's long name — never an address
        lines[0] = say("{net}Send {what} on {chain}", net=net, what=_what({**quote, "usd": None}, say, compact=True),
                       chain=info["name"])
        text = "\n".join(lines)
        if card_units(text) > SHORT_BUDGET:
            at = 2 if quote["asset"] != "native" else 1
            lines[at] = say("From {account}: {address}", account=one_line(quote["account"], 20), address=quote["from"])
            text = "\n".join(lines)
    return text


# by approval standard: what is revoked, its token's line, and the spender side's block header and compact line
REVOKE_WHAT = {
    "erc20": (mark("Revoke: the approval to spend \"{symbol}\" token ({current})"), mark("Token: {address}"),
              mark("--- Spender ---"), mark("Spender: {address}")),
    "operator": (mark("Revoke: the operator approval for {current}"), mark("Collection: {address}"),
                 mark("--- Operator ---"), mark("Operator: {address}")),
    "spl-delegate": (mark("Revoke: the delegate of the \"{symbol}\" token account ({current})"),
                     mark("Mint: {address}"), mark("--- Delegate ---"), mark("Delegate: {address}")),
}
UNLIMITED_ALLOWANCE = mark("unlimited")
EVERY_NFT = mark("every NFT of the collection")


def _allowed(quote: dict, say: Words) -> str:
    """What the approval still allows, as the card says it; the quote keeps the English for the reply."""
    if quote["revoke"]["standard"] == "spl-delegate":
        return say("{left} left to move", left=quote["build"]["left"])
    return say(quote["revoke"]["current"])


def revoke_card(quote: dict, say: Words, drop: tuple = ()) -> str:
    """The detailed card of a revoke: what is taken back and from whom, the owner's Keychain block and
    the spender's full address; nothing is sent to anyone."""
    info = chains.info(quote["chain"])
    expires = datetime.fromtimestamp(quote["expires"]).astimezone().strftime("%H:%M UTC%z")
    what, asset_line, side, _ = REVOKE_WHAT[quote["revoke"]["standard"]]
    lines = [_chain_line(info, say),
             say(what, symbol=quote["symbol"], current=_allowed(quote, say)),
             say(asset_line, address=quote["asset_address"]),
             say("Fee: up to {fee} {symbol}", fee=quote["max_fee"], symbol=info["symbol"]),
             say("Quote: {id} · expires {time}", id=quote["id"], time=expires),
             "", say("--- Owner ---"), *_party_lines(quote["from_party"], quote["from"], drop, say),
             "", say(side)]
    if quote.get("to_party"):
        lines.append(say("Type: Your own" if quote["to_party"]["use"] == "sign" else "Type: Watch-only"))
    if quote.get("ens"):
        lines.append(f"ENS: {quote['ens']}")
    lines += _party_lines(quote.get("to_party"), quote["to"], drop, say)
    return "\n".join(lines)


def revoke_card_short(quote: dict, say: Words) -> str:
    """The compact card of a revoke, inside the compact budget: the amount goes before any address does."""
    info = chains.info(quote["chain"])
    _, asset_line, _, side_line = REVOKE_WHAT[quote["revoke"]["standard"]]
    head = say("{net}Revoke an approval on {chain}", net=_mainnet_tag(info, say), chain=info["name"])
    rest = [say(asset_line, address=quote["asset_address"]),
            say("Owner {account}: {address}", account=one_line(quote["account"], 40), address=quote["from"]),
            say(side_line, address=quote["to"]),
            say("Fee ≤ {fee} {symbol} · {id}", fee=quote["max_fee"], symbol=info["symbol"], id=quote["id"])]
    detail = f" (\"{quote['symbol']}\", {one_line(_allowed(quote, say), 24)})"
    text = "\n".join([head + detail, *rest])
    return text if card_units(text) <= SHORT_BUDGET else "\n".join([head, *rest])


def _opening(d: dict, say: Words) -> str:
    """Circle's own fee for an account HyperCore does not have yet, when its wallet charges one."""
    return say(" + {fee} new account", fee=d["opening_fee"]) if d.get("opening_fee") else ""


def _dex(d: dict, say: Words) -> str:
    return say("spot") if d["dex"] == "spot" else say("perp")


def deposit_card(quote: dict, say: Words, drop: tuple = ()) -> str:
    """The detailed card of a Hyperliquid deposit: which step this transaction is, the Hyperliquid account
    and balance credited, Circle's fee cap with what arrives at least, and the Keychain blocks. The token
    and the spender are Circle's, fixed in the chain table and never from the caller, so they are named
    rather than shown."""
    info = chains.info(quote["chain"])
    d = quote["deposit"]
    expires = datetime.fromtimestamp(quote["expires"]).astimezone().strftime("%H:%M UTC%z")
    step = say("Step 1/2: let Circle CCTP take exactly {amount} USDC; nothing moves yet", amount=quote["amount"]) \
        if d["step"] == "approve" else say("Step 2/2: burn; Circle CCTP mints on HyperEVM, credits the account")
    lines = [say("Deposit: {amount} USDC from {chain}({net}) to Hyperliquid {network} {dex}", amount=quote["amount"],
                 chain=info["name"], net=say("testnet") if info["testnet"] else say("MAINNET"),
                 network=say("testnet") if d["network"] == "testnet" else say("mainnet"), dex=_dex(d, say)), step,
             say("Circle fee ≤ {fee} USDC{opening} (≥ {arrives} arrives) · gas ≤ {gas} {symbol}", fee=d["circle_fee"],
                 opening=_opening(d, say), arrives=d["arrives"], gas=quote["max_fee"], symbol=info["symbol"]),
             say("Quote: {id} · expires {time}", id=quote["id"], time=expires),
             "", say("--- From ---"), *_party_lines(quote["from_party"], quote["from"], drop, say),
             "", say("--- To (Hyperliquid account) ---"), say(TYPE_LINES[_whose(quote)]),
             *_party_lines(quote.get("to_party"), quote["to"], drop, say)]
    return "\n".join(lines)


def deposit_card_short(quote: dict, say: Words) -> str:
    """The compact card of a deposit: the step, both full addresses and Circle's fee cap."""
    info = chains.info(quote["chain"])
    d = quote["deposit"]
    step = say("1/2 approve exactly") if d["step"] == "approve" else say("2/2 burn")
    opening = say(" +{fee} new acct", fee=d["opening_fee"]) if d.get("opening_fee") else ""
    lines = [say("{net}Deposit {amount} USDC {chain} → Hyperliquid {dex}", net=_mainnet_tag(info, say),
                 amount=quote["amount"], chain=info["name"], dex=_dex(d, say)),
             say("Step {step} · fee ≤ {fee}{opening} · ≥ {arrives} arrives", step=step, fee=d["circle_fee"],
                 opening=opening, arrives=d["arrives"]),
             say("From {account}: {address}", account=one_line(quote["account"], 40), address=quote["from"]),
             say(TO_LINES[_whose(quote)], address=quote["to"]),
             say("Gas ≤ {fee} {symbol} · {id}", fee=quote["max_fee"], symbol=info["symbol"], id=quote["id"])]
    text = "\n".join(lines)
    if card_units(text) > SHORT_BUDGET:
        lines[2] = say("From {account}: {address}", account=one_line(quote["account"], 20), address=quote["from"])
        text = "\n".join(lines)
    return text


def cards(quote: dict, say: Words) -> tuple[str, str]:
    """(detailed, compact): the detailed card sheds the memos to fit a chat message's budget, and falls back to
    the compact one."""
    kind = quote.get("kind")
    detailed = {"revoke": revoke_card, "deposit": deposit_card}.get(kind, card)
    short = {"revoke": revoke_card_short, "deposit": deposit_card_short}.get(kind, card_short)(quote, say)
    if kind == "deposit" and not quote["own"] and card_units(short) > SHORT_BUDGET:
        raise ChainError("this deposit's compact approval card would not fit Discord's limit, so it is refused; "
                         "a shorter account name fits")
    for drop in ((), ("memo",)):
        text = detailed(quote, say, drop)
        if card_units(text) <= CARD_BUDGET:
            return text, short
    return short, short


def safe_symbol(text) -> str:
    return text if isinstance(text, str) and SYMBOL.match(text) else "?"


# --- EVM ----------------------------------------------------------------------------------------

def _evm_fees(r) -> tuple[int, int]:
    head = r.call("eth_getBlockByNumber", ["latest", False]) or {}
    base = evm.h2i(head.get("baseFeePerGas"))
    tip, _ = r.try_call("eth_maxPriorityFeePerGas")
    return base, evm.h2i(tip) if tip else 10 ** 9


def _l1_fee(r, call: dict, gas: int, max_fee_per_gas: int, tip: int, chain_id: int, key: bytes, model: str) -> int:
    """A rollup's L1 data fee for this transfer, in the native coin, from the chain's L1 fee oracle given
    the signed transaction's bytes (signed only to size it; never broadcast). On Mantle ("op-token")
    the oracle's ETH figure is converted by its tokenRatio into MNT."""
    nonce = evm.h2i(r.call("eth_getTransactionCount", [call["from"], "pending"]))
    raw = fees.signed({"chainId": chain_id, "nonce": nonce, "to": call["to"], "value": evm.h2i(call["value"]),
                       "data": call["data"], "gas": gas, "maxFeePerGas": max_fee_per_gas,
                       "maxPriorityFeePerGas": min(tip, max_fee_per_gas)}, key)
    return fees.l1_fee(r, raw, model)


_operator_fee = fees.operator_fee


def evm_quote(ctx: Ctx, sender: str, args: dict, asset: str, key: bytes | None = None) -> dict:
    from eth_abi import encode as abi_encode
    from eth_utils import to_checksum_address
    info = chains.EVM[ctx.chain]
    to, ens = evm.resolve_address(ctx, args.get("to"))
    if int(to, 16) == 0:
        raise ChainError("the zero address burns funds; refused")
    if to.lower() == sender.lower():
        raise ChainError("the recipient is the sending account itself")
    _hyperliquid_bridge(ctx.chain, to, asset)
    r = ctx.rpc
    if asset == "native":
        decimals, symbol = info["decimals"], info["symbol"]
        amount, base = to_base(args.get("amount"), decimals)
        call = {"from": sender, "to": to, "value": hex(base), "data": "0x"}
    else:
        token = to_checksum_address(asset)
        if to.lower() == asset:
            raise ChainError("the recipient is the token contract itself; tokens sent there are lost")
        if r.call("eth_getCode", [token, "latest"]) in (None, "0x", ""):
            raise ChainError("there is no contract at that token address on this chain")
        meta = evm.token_meta(ctx, [token]).get(asset, {})
        decimals = meta.get("decimals")
        if decimals is None:
            raise ChainError("the token's decimals could not be read; is it an ERC-20 token?")
        symbol = safe_symbol((meta.get("symbol") or {}).get("untrusted"))
        amount, base = to_base(args.get("amount"), decimals)
        held = evm.h2i(r.call("eth_call", [{"to": token, "data": "0x" + evm.SEL["balanceOf"]
                                            + sender[2:].lower().rjust(64, "0")}, "latest"]) or "0x0")
        if held < base:
            raise ChainError(f"the account holds {evm.units(held, decimals)} of this token, less than {plain(amount)}")
        data = "0xa9059cbb" + abi_encode(["address", "uint256"], [to, base]).hex()
        call = {"from": sender, "to": token, "value": "0x0", "data": data}
        raw = bytes.fromhex((r.call("eth_call", [call, "latest"]) or "0x")[2:])
        if len(raw) >= 32 and int.from_bytes(raw[:32], "big") == 0:
            raise ChainError("the token's transfer returned false in simulation")
    max_fee, build = _evm_cost(ctx, sender, call, key)
    return {"to": to, "ens": ens, "symbol": symbol, "decimals": decimals, "amount": plain(amount),
            "asset_address": None if asset == "native" else to_checksum_address(asset),
            "max_fee": plain(native_units(max_fee, info["decimals"])), "build": build}


def _hyperliquid_bridge(chain: str, to: str, asset: str) -> None:
    """Refuses anything sent to Hyperliquid's legacy deposit bridge: the venue deprecates it, a send to it
    on another chain or of another token is lost, and deposits go through CCTP (kind deposit) instead."""
    if chains.hyperliquid_bridge(to):
        raise ChainError("this is Hyperliquid's legacy deposit bridge, which the venue deprecates: nothing is sent "
                         "to it. Deposit to Hyperliquid with kind deposit (USDC through Circle's CCTP)")


def evm_deposit(ctx: Ctx, sender: str, args: dict, key: bytes | None) -> dict:
    """USDC into a Hyperliquid account through Circle's CCTP, as one of two transactions: an approval of
    exactly the amount to Circle's TokenMessenger while it holds less, then the burn, whose mint Circle's
    forwarder on HyperEVM credits to the account (docs/hyperliquid.md "Deposits"). The account defaults
    to the sender's own; Circle's fee is capped in the burn."""
    from eth_abi import encode as abi_encode
    from eth_utils import to_checksum_address
    import hl
    info = chains.EVM[ctx.chain]
    if ctx.chain not in chains.CCTP_USDC:
        raise ChainError("a Hyperliquid deposit goes from a chain Circle's CCTP carries USDC on: "
                         + ", ".join(chains.CCTP_USDC))
    network = "testnet" if info["testnet"] else "mainnet"
    target = args.get("to") or sender
    if not isinstance(target, str) or not re.match(r"^0x[0-9a-fA-F]{40}$", target) or int(target, 16) == 0:
        raise ChainError("to must be the Hyperliquid account's 0x address (default this account's own)")
    recipient = to_checksum_address(target)
    dex = args.get("dex") or "perp"
    if dex not in cctp.DEX:
        raise ChainError("dex is perp (default) or spot: the Hyperliquid balance credited")
    usdc = to_checksum_address(chains.CCTP_USDC[ctx.chain])
    amount, base = to_base(args.get("amount"), 6)

    def exists(where: str) -> bool:
        role = hl.Ctx(where, args).api.info({"type": "userRole", "user": recipient.lower()})
        if not isinstance(role, dict) or not isinstance(role.get("role"), str):
            raise ChainError(f"Hyperliquid {where} did not say whether the account exists; nothing was quoted")
        return role["role"] != "missing"

    if network == "testnet":
        if amount > Decimal(chains.HYPERLIQUID_TESTNET_DEPOSIT_CAP):
            raise ChainError(f"Circle credits at most {chains.HYPERLIQUID_TESTNET_DEPOSIT_CAP} testnet USDC to a "
                             "Hyperliquid account; more is not credited. Refused")
        # Circle's testnet forwards only to addresses with a mainnet account; others fail without an error
        if not exists("mainnet"):
            raise ChainError("Circle's testnet credits only Hyperliquid accounts that exist on mainnet, and this one "
                             "does not: the USDC would not arrive. Refused")
    # into an account HyperCore does not have yet, Circle's wallet may keep a fee of its own (owner-set)
    opening = 0 if exists(network) else cctp.opening_fee(network, args.get("_hyperevm"))
    r = ctx.rpc
    held = evm.h2i(r.call("eth_call", [{"to": usdc, "data": "0x" + evm.SEL["balanceOf"]
                                        + sender[2:].lower().rjust(64, "0")}, "latest"]) or "0x0")
    if held < base:
        raise ChainError(f"the account holds {evm.units(held, 6)} USDC here, less than {plain(amount)}")
    messenger = to_checksum_address(chains.CCTP_TOKEN_MESSENGER[network])
    circle = cctp.max_fee(network, chains.CCTP_DOMAINS[ctx.chain], base, args.get("_iris"))
    if circle + opening >= base:
        raise ChainError(f"Circle's fees may be up to {plain(native_units(circle + opening, 6))} USDC, all of this "
                         "deposit; deposit more")
    allowance = _view_word(r, usdc, evm.SEL["allowance"] + abi_encode(["address", "address"],
                                                                         [sender, messenger]).hex(), "the allowance")
    if allowance < base:
        step, data = "approve", cctp.approve_data(messenger, base)
    else:
        step, data = "burn", cctp.burn_data(base, usdc, network, circle, recipient, dex)
    call = {"from": sender, "to": usdc if step == "approve" else messenger, "value": "0x0", "data": data}
    raw = bytes.fromhex((r.call("eth_call", [call, "latest"]) or "0x")[2:])
    if step == "approve" and len(raw) >= 32 and int.from_bytes(raw[:32], "big") == 0:
        raise ChainError("USDC's approve returned false in simulation")
    max_fee, build = _evm_cost(ctx, sender, call, key)  # estimating gas runs it: a refusal stops here
    return {"to": recipient, "ens": None, "symbol": "USDC", "decimals": 6, "amount": plain(amount),
            "asset_address": to_checksum_address(usdc), "max_fee": plain(native_units(max_fee, info["decimals"])),
            "build": build,
            "deposit": {"step": step, "network": network, "dex": dex, "messenger": messenger,
                        "circle_fee": plain(native_units(circle, 6)),
                        **({"opening_fee": plain(native_units(opening, 6))} if opening else {}),
                        "arrives": plain(native_units(base - circle - opening, 6))}}


def _evm_cost(ctx: Ctx, sender: str, call: dict, key: bytes | None) -> tuple[int, dict]:
    """The stated maximum fee of a call and the transaction to sign, refused when the account cannot
    pay the call's value and that fee."""
    info = chains.EVM[ctx.chain]
    r = ctx.rpc
    estimate = evm.h2i(r.call("eth_estimateGas", [call]))
    gas = estimate if estimate == 21000 else int(Decimal(estimate) * GAS_MARGIN)
    fee_base, tip = _evm_fees(r)
    max_fee_per_gas = 2 * fee_base + tip
    max_fee = gas * max_fee_per_gas
    model = info.get("fee")
    if model in L1_ORACLES:
        if key is None:
            raise ChainError("this chain's L1 fee needs the signing key to size the transaction")
        max_fee += L1_MARGIN * _l1_fee(r, call, gas, max_fee_per_gas, tip, info["id"], key, model)
        if model != "scroll":
            max_fee += _operator_fee(r, gas, required=model == "op-token")
    balance = evm.h2i(r.call("eth_getBalance", [sender, "latest"]))
    value = evm.h2i(call["value"])
    if balance < value + max_fee:
        raise ChainError(f"the account holds {evm.units(balance, info['decimals'])} {info['symbol']}, less than "
                         f"the amount plus the maximum fee ({evm.units(value + max_fee, info['decimals'])})")
    return max_fee, {"to": call["to"], "value": call["value"], "data": call["data"], "gas": gas,
                     "max_fee_per_gas": max_fee_per_gas, "chain_id": info["id"]}


def _view_word(r, contract: str, data: str, what: str = "the approval") -> int:
    """A contract's one-word answer to a view call; 0 only when the contract has no such function or
    refuses the input (a revert, or no answer data). Any other failure raises: "nothing to revoke" or
    "not yours" must never stand for "unread"."""
    reply = r.request("eth_call", [{"to": contract, "data": "0x" + data}, "latest"])
    error = reply.get("error")
    if error:
        text = str(error.get("message") if isinstance(error, dict) else error).lower()
        if (isinstance(error, dict) and error.get("code") == 3) or "revert" in text:
            return 0
        raise ChainError(f"{what} could not be read; try again")
    got = reply.get("result")
    return evm.h2i(got[:66]) if isinstance(got, str) and len(got) >= 66 else 0


APPROVE = "095ea7b3"             # approve(address,uint256)
SET_APPROVAL_FOR_ALL = "a22cb465"  # setApprovalForAll(address,bool)


def evm_revoke(ctx: Ctx, sender: str, args: dict, asset: str, key: bytes) -> dict:
    """An approval this account gave, taken back: an ERC-20 allowance set to 0, or an NFT operator
    approval for a whole collection turned off. Only an approval that exists now is revoked."""
    from eth_abi import encode as abi_encode
    from eth_utils import to_checksum_address
    info = chains.EVM[ctx.chain]
    r = ctx.rpc
    spender, ens = evm.resolve_address(ctx, args.get("spender"))
    token = to_checksum_address(asset)
    if r.call("eth_getCode", [token, "latest"]) in (None, "0x", ""):
        raise ChainError("there is no contract at that token address on this chain")
    pair = abi_encode(["address", "address"], [sender, spender]).hex()
    allowance = _view_word(r, token, evm.SEL["allowance"] + pair)
    symbol, decimals = "?", None
    if allowance:
        meta = evm.token_meta(ctx, [token]).get(asset, {})
        decimals = meta.get("decimals")
        symbol = safe_symbol((meta.get("symbol") or {}).get("untrusted"))
    # an ERC-20 answers decimals; without them approve(x, 0) might be ERC-721 approve(x, tokenId 0)
    if allowance and decimals is not None:
        standard = "erc20"
        current = UNLIMITED_ALLOWANCE if allowance >= evm.UNLIMITED else plain(native_units(allowance, decimals))
        data = "0x" + APPROVE + abi_encode(["address", "uint256"], [spender, 0]).hex()
    elif _view_word(r, token, evm.SEL["isApprovedForAll"] + pair) == 1:
        standard, current, symbol = "operator", EVERY_NFT, "?"
        data = "0x" + SET_APPROVAL_FOR_ALL + abi_encode(["address", "bool"], [spender, False]).hex()
    else:
        raise ChainError("this account has no approval for that spender on this token to revoke")
    call = {"from": sender, "to": token, "value": "0x0", "data": data}
    raw = bytes.fromhex((r.call("eth_call", [call, "latest"]) or "0x")[2:])
    if standard == "erc20" and len(raw) >= 32 and int.from_bytes(raw[:32], "big") == 0:
        raise ChainError("the token's approve returned false in simulation")
    max_fee, build = _evm_cost(ctx, sender, call, key)
    return {"to": spender, "ens": ens, "symbol": symbol, "decimals": decimals, "amount": "0",
            "asset_address": token, "max_fee": plain(native_units(max_fee, info["decimals"])), "build": build,
            "revoke": {"standard": standard, "current": current}}


SUPPORTS_INTERFACE = "01ffc9a7"
ERC721_ID, ERC1155_ID = "80ac58cd", "d9b67a26"
OWNER_OF, BALANCE_OF_ID = "6352211e", "00fdd58e"
SAFE_TRANSFER_721 = "42842e0e"    # safeTransferFrom(address,address,uint256)
SAFE_TRANSFER_1155 = "f242432a"   # safeTransferFrom(address,address,uint256,uint256,bytes)


def _token_id(value) -> int:
    text = str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    try:
        number = int(text, 16) if text.lower().startswith("0x") else int(text)
    except ValueError:
        raise ChainError("token_id must be the NFT's id, a whole number like 1234") from None
    if not 0 <= number < 2 ** 256:
        raise ChainError("token_id is out of range")
    return number


def _nft_count(value) -> int:
    if value in (None, ""):
        return 1
    text = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,30}", text) or int(text) < 1:
        raise ChainError("amount for an NFT is a whole number of copies, at least 1")
    return int(text)


def evm_nft(ctx: Ctx, sender: str, args: dict, asset: str, key: bytes) -> dict:
    """An NFT this account owns, sent with the collection's safeTransferFrom: ERC-721 (one token, owned
    by the account) or ERC-1155 (as many copies as it holds), told apart by supportsInterface. The
    send is simulated, so a recipient contract that cannot take NFTs refuses it here."""
    from eth_abi import encode as abi_encode
    from eth_utils import to_checksum_address
    info = chains.EVM[ctx.chain]
    r = ctx.rpc
    to, ens = evm.resolve_address(ctx, args.get("to"))
    if int(to, 16) == 0:
        raise ChainError("the zero address burns the NFT; refused")
    if to.lower() == sender.lower():
        raise ChainError("the recipient is the sending account itself")
    if chains.hyperliquid_bridge(to):
        raise ChainError("this is Hyperliquid's deposit bridge: it credits only USDC, and an NFT sent to it is lost. "
                         "Refused")
    collection = to_checksum_address(asset)
    if to.lower() == asset:
        raise ChainError("the recipient is the collection's contract itself; an NFT sent there is lost")
    if r.call("eth_getCode", [collection, "latest"]) in (None, "0x", ""):
        raise ChainError("there is no contract at that collection address on this chain")
    token_id = _token_id(args.get("token_id"))
    count = _nft_count(args.get("amount"))
    what = "the collection's NFT standard"
    if _view_word(r, collection, SUPPORTS_INTERFACE + ERC721_ID.ljust(64, "0"), what) == 1:
        if count != 1:
            raise ChainError("an ERC-721 NFT is one token: leave amount out")
        owner = _view_word(r, collection, OWNER_OF + abi_encode(["uint256"], [token_id]).hex(), "the NFT's owner")
        if owner != int(sender, 16):
            raise ChainError(f"this account does not own NFT #{token_id} of that collection")
        standard = "erc721"
        data = "0x" + SAFE_TRANSFER_721 + abi_encode(["address", "address", "uint256"],
                                                     [sender, to, token_id]).hex()
    elif _view_word(r, collection, SUPPORTS_INTERFACE + ERC1155_ID.ljust(64, "0"), what) == 1:
        held = _view_word(r, collection, BALANCE_OF_ID + abi_encode(["address", "uint256"], [sender, token_id]).hex(),
                          "the NFT balance")
        if held < count:
            raise ChainError(f"this account holds {held} of NFT #{token_id} of that collection, less than {count}")
        standard = "erc1155"
        data = "0x" + SAFE_TRANSFER_1155 + abi_encode(["address", "address", "uint256", "uint256", "bytes"],
                                                      [sender, to, token_id, count, b""]).hex()
    else:
        raise ChainError("that contract is neither an ERC-721 nor an ERC-1155 NFT collection")
    call = {"from": sender, "to": collection, "value": "0x0", "data": data}
    max_fee, build = _evm_cost(ctx, sender, call, key)  # estimating gas runs the transfer: a refusal stops here
    symbol = safe_symbol(((evm.token_meta(ctx, [collection]).get(asset) or {}).get("symbol") or {}).get("untrusted"))
    return {"to": to, "ens": ens, "symbol": symbol, "decimals": 0, "amount": str(count),
            "asset_address": collection, "max_fee": plain(native_units(max_fee, info["decimals"])), "build": build,
            "nft": {"standard": standard, "token_id": str(token_id)}}


def evm_send(ctx: Ctx, quote: dict, key: bytes) -> str:
    from eth_account import Account
    build = quote["build"]
    r = ctx.rpc
    nonce = evm.h2i(r.call("eth_getTransactionCount", [quote["from"], "pending"]))
    fee_base, tip = _evm_fees(r)
    cap = build["max_fee_per_gas"]
    if fee_base + tip > cap:
        raise ChainError("network fees rose above this quote's maximum; quote again")
    tx = {"type": 2, "chainId": build["chain_id"], "nonce": nonce, "to": build["to"],
          "value": evm.h2i(build["value"]), "data": build["data"], "gas": build["gas"],
          "maxFeePerGas": cap, "maxPriorityFeePerGas": min(tip, cap - fee_base)}
    signed = Account.sign_transaction(tx, key)
    return broadcast(r, "eth_sendRawTransaction", ["0x" + signed.raw_transaction.hex()])


# --- Solana -------------------------------------------------------------------------------------

def _sol_account(r, address: str) -> dict | None:
    got = r.call("getAccountInfo", [address, {"encoding": "jsonParsed", "commitment": "confirmed"}])
    return (got or {}).get("value")


def _sol_instructions(build: dict, sender: str):
    from solders.instruction import AccountMeta, Instruction
    from solders.pubkey import Pubkey
    from solders.system_program import TransferParams, transfer
    payer = Pubkey.from_string(sender)
    if build["kind"] == "revoke":  # SPL Token Revoke (instruction 5): clears the account's delegate
        return [Instruction(Pubkey.from_string(build["program"]), bytes([5]),
                            [AccountMeta(Pubkey.from_string(build["source_ata"]), False, True),
                             AccountMeta(payer, True, False)])]
    if build["kind"] == "native":
        return [transfer(TransferParams(from_pubkey=payer, to_pubkey=Pubkey.from_string(build["to"]),
                                        lamports=build["lamports"]))]
    program, mint = Pubkey.from_string(build["program"]), Pubkey.from_string(build["mint"])
    source, dest = Pubkey.from_string(build["source_ata"]), Pubkey.from_string(build["dest_ata"])
    ixs = []
    if build["create_ata"]:
        ixs.append(Instruction(Pubkey.from_string(ATA_PROGRAM), b"\x01", [
            AccountMeta(payer, True, True), AccountMeta(dest, False, True),
            AccountMeta(Pubkey.from_string(build["to"]), False, False), AccountMeta(mint, False, False),
            AccountMeta(Pubkey.from_string(SYSTEM), False, False), AccountMeta(program, False, False)]))
    data = bytes([12]) + build["amount_base"].to_bytes(8, "little") + bytes([build["decimals"]])
    ixs.append(Instruction(program, data, [AccountMeta(source, False, True), AccountMeta(mint, False, False),
                                           AccountMeta(dest, False, True), AccountMeta(payer, True, False)]))
    return ixs


def _sol_simulate(r, build: dict, sender: str) -> None:
    from solders.hash import Hash
    from solders.message import Message
    from solders.pubkey import Pubkey
    from solders.transaction import Transaction
    message = Message.new_with_blockhash(_sol_instructions(build, sender), Pubkey.from_string(sender), Hash.default())
    raw = base64.b64encode(bytes(Transaction.new_unsigned(message))).decode()
    got = r.call("simulateTransaction", [raw, {"encoding": "base64", "sigVerify": False,
                                               "replaceRecentBlockhash": True, "commitment": "confirmed"}])
    value = (got or {}).get("value") or {}
    if value.get("err") is not None:
        logs = "\n".join((value.get("logs") or [])[-6:])
        raise ChainError(f"the transaction fails in simulation: {json.dumps(value['err'])[:200]}; logs: "
                         f"{json.dumps({'untrusted': logs[:600]})}")


def sol_quote(ctx: Ctx, sender: str, args: dict, asset: str) -> dict:
    from solders.pubkey import Pubkey
    from solders.token.associated import get_associated_token_address
    import sol
    r = ctx.rpc
    to = sol.require_address(args.get("to"))
    if to == sender:
        raise ChainError("the recipient is the sending account itself")
    recipient = _sol_account(r, to)
    if recipient and recipient.get("executable"):
        raise ChainError("the recipient is a program; refused")
    if recipient and recipient.get("owner") in ATA_SPACE:
        raise ChainError("the recipient is a token account; give the owner's wallet address instead")
    rent_floor = evm.h2i(r.call("getMinimumBalanceForRentExemption", [0]))
    balance = (r.call("getBalance", [sender, {"commitment": "confirmed"}]) or {}).get("value", 0)
    fee = SOL_SIG_FEE
    if asset == "native":
        amount, lamports = to_base(args.get("amount"), 9)
        if recipient is None and lamports < rent_floor:
            raise ChainError(f"a new account needs at least {sol.sol(rent_floor)} SOL to exist")
        left = balance - lamports - fee
        if left < 0 or 0 < left < rent_floor:
            raise ChainError(f"the account holds {sol.sol(balance)} SOL; after this transfer and its fee it would "
                             f"keep less than the {sol.sol(rent_floor)} SOL an account needs")
        build = {"kind": "native", "to": to, "lamports": lamports}
        symbol, decimals, address = "SOL", 9, None
    else:
        mint_info = _sol_account(r, asset)
        program = (mint_info or {}).get("owner")
        data = (mint_info or {}).get("data")
        parsed = (data.get("parsed") or {}) if isinstance(data, dict) else {}
        if program not in ATA_SPACE or parsed.get("type") != "mint":
            raise ChainError("that asset is not a token mint")
        decimals = parsed["info"]["decimals"]
        amount, base = to_base(args.get("amount"), decimals)
        source = str(get_associated_token_address(Pubkey.from_string(sender), Pubkey.from_string(asset),
                                                  Pubkey.from_string(program)))
        dest = str(get_associated_token_address(Pubkey.from_string(to), Pubkey.from_string(asset),
                                                Pubkey.from_string(program)))
        held = (r.try_call("getTokenAccountBalance", [source, {"commitment": "confirmed"}])[0] or {}).get("value") or {}
        if int(held.get("amount") or 0) < base:
            raise ChainError(f"the account holds {held.get('uiAmountString') or 0} of this token, less than "
                             f"{plain(amount)}")
        create = _sol_account(r, dest) is None
        if create:
            fee += evm.h2i(r.call("getMinimumBalanceForRentExemption", [ATA_SPACE[program]]))
        if balance < fee:
            raise ChainError(f"the account holds {sol.sol(balance)} SOL, less than the fee of {sol.sol(fee)}")
        build = {"kind": "token", "to": to, "mint": asset, "program": program, "decimals": decimals,
                 "amount_base": base, "source_ata": source, "dest_ata": dest, "create_ata": create}
        symbol = chains.KNOWN_MINTS.get(ctx.chain, {}).get(asset) or "?"
        address = asset
    _sol_simulate(r, build, sender)
    return {"to": to, "ens": None, "symbol": symbol, "decimals": decimals, "amount": plain(amount),
            "asset_address": address, "max_fee": sol.sol(fee), "build": build}


def sol_revoke(ctx: Ctx, sender: str, asset: str) -> dict:
    """The delegate this account set on its token account for a mint, cleared with SPL Revoke. Only a
    delegate that exists now is revoked."""
    from solders.pubkey import Pubkey
    from solders.token.associated import get_associated_token_address
    import sol
    r = ctx.rpc
    mint_info = _sol_account(r, asset)
    program = (mint_info or {}).get("owner")
    data = (mint_info or {}).get("data")
    parsed = (data.get("parsed") or {}) if isinstance(data, dict) else {}
    if program not in ATA_SPACE or parsed.get("type") != "mint":
        raise ChainError("that asset is not a token mint")
    decimals = parsed["info"]["decimals"]
    source = str(get_associated_token_address(Pubkey.from_string(sender), Pubkey.from_string(asset),
                                              Pubkey.from_string(program)))
    account = _sol_account(r, source)
    held = (account or {}).get("data")
    info = ((held.get("parsed") or {}).get("info") or {}) if isinstance(held, dict) else {}
    delegate = info.get("delegate")
    if not delegate:
        raise ChainError("this account's token account for that mint has no delegate to revoke")
    balance = (r.call("getBalance", [sender, {"commitment": "confirmed"}]) or {}).get("value", 0)
    if balance < SOL_SIG_FEE:
        raise ChainError(f"the account holds {sol.sol(balance)} SOL, less than the fee of {sol.sol(SOL_SIG_FEE)}")
    left = (info.get("delegatedAmount") or {}).get("uiAmountString") or "0"
    build = {"kind": "revoke", "to": delegate, "mint": asset, "program": program, "source_ata": source, "left": left}
    _sol_simulate(r, build, sender)
    return {"to": delegate, "ens": None, "symbol": chains.KNOWN_MINTS.get(ctx.chain, {}).get(asset) or "?",
            "decimals": decimals, "amount": "0", "asset_address": asset, "max_fee": sol.sol(SOL_SIG_FEE),
            "build": build, "revoke": {"standard": "spl-delegate", "current": f"{left} left to move"}}


def sol_nft(ctx: Ctx, sender: str, args: dict, asset: str) -> dict:
    """A plain Solana NFT (a mint with 0 decimals and a supply of 1) sent as the one token it is. A
    frozen token account (a programmable NFT, whose transfers go through Metaplex) and anything that is
    not such a mint (a compressed NFT has none) are refused."""
    from solders.pubkey import Pubkey
    from solders.token.associated import get_associated_token_address
    if args.get("token_id") not in (None, "") or args.get("amount") not in (None, "", "1", 1):
        raise ChainError("a Solana NFT is its mint: give token = the mint, without token_id or amount")
    r = ctx.rpc
    mint_info = _sol_account(r, asset)
    program = (mint_info or {}).get("owner")
    data = (mint_info or {}).get("data")
    parsed = (data.get("parsed") or {}) if isinstance(data, dict) else {}
    details = parsed.get("info") or {}
    if program not in ATA_SPACE or parsed.get("type") != "mint":
        raise ChainError("that is not a token mint (a compressed NFT has none and is not supported)")
    if details.get("decimals") != 0 or str(details.get("supply")) != "1":
        raise ChainError("that mint is not a single NFT (it has decimals or a supply above 1); send it as a token")
    source = str(get_associated_token_address(Pubkey.from_string(sender), Pubkey.from_string(asset),
                                              Pubkey.from_string(program)))
    held = (_sol_account(r, source) or {}).get("data")
    state = (((held.get("parsed") or {}).get("info") or {}).get("state")) if isinstance(held, dict) else None
    if state == "frozen":
        raise ChainError("this NFT's token account is frozen: a programmable NFT, which these tools do not send")
    built = sol_quote(ctx, sender, {**args, "amount": "1"}, asset)
    return {**built, "nft": {"standard": "spl", "token_id": asset}}


def sol_send(ctx: Ctx, quote: dict, pair) -> str:
    from solders.hash import Hash
    from solders.message import Message
    from solders.transaction import Transaction
    r = ctx.rpc
    latest = r.call("getLatestBlockhash", [{"commitment": "confirmed"}])
    blockhash = Hash.from_string(((latest or {}).get("value") or {})["blockhash"])
    message = Message.new_with_blockhash(_sol_instructions(quote["build"], quote["from"]), pair.pubkey(), blockhash)
    signed = Transaction([pair], message, blockhash)
    raw = base64.b64encode(bytes(signed)).decode()
    return broadcast(r, "sendTransaction", [raw, {"encoding": "base64", "preflightCommitment": "confirmed"}])


# --- operations ---------------------------------------------------------------------------------

def _state(payload: dict) -> Path:
    state = payload.get("state")
    if not isinstance(state, str) or not os.path.isabs(state):
        raise ChainError("the wallet's state directory is missing")
    path = Path(state)
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    (path / "quotes").mkdir(mode=0o700, exist_ok=True)
    return path


def _override(payload: dict) -> str | None:
    return payload.get("_rpc") if rpc.testing() else None


def _family(chain) -> str:
    family = chains.family(chain) if isinstance(chain, str) else None
    if family is None:
        raise ChainError(f"unknown chain {chain!r}; use one of: {', '.join(chains.CHAINS)}")
    return family


def _balances(ctx: Ctx, family: str, addresses: list[str]) -> list[str | None]:
    info = chains.info(ctx.chain)
    if family == "evm":
        got = ctx.rpc.batch([("eth_getBalance", [a, "latest"]) for a in addresses])
        return [f"{evm.units(evm.h2i(g), info['decimals'])} {info['symbol']}" if g else None for g in got]
    import sol
    out: list[str | None] = []
    for start in range(0, len(addresses), 100):
        part = addresses[start:start + 100]
        got = ctx.rpc.call("getMultipleAccounts", [part, {"commitment": "confirmed"}]) or {}
        out += [f"{sol.sol((v or {}).get('lamports', 0))} SOL" for v in got.get("value") or [None] * len(part)]
    return out


def op_accounts(payload: dict) -> dict:
    """Every wallet secret and its accounts' addresses — of one chain family when ``family`` names it
    (the evm and solana tools each list their own); with chain, their native balances there."""
    secrets_ = Secrets(payload)
    count = payload.get("count", LIST_DEFAULT)
    if not isinstance(count, int) or not 1 <= count <= OWN_INDEXES:
        raise ChainError(f"count must be from 1 to {OWN_INDEXES}")
    only = payload.get("family")
    if only not in (None, "evm", "solana"):
        raise ChainError("family must be evm or solana")
    families = [only] if only else ["evm", "solana"]
    chain = payload.get("chain")
    if chain and only and _family(chain) != only:
        raise ChainError(f"{chain} is not {'an EVM' if only == 'evm' else 'a Solana'} chain")
    rows = []
    for source in secrets_.seeds:
        for index in range(count):
            account = f"{source}#{index}"
            rows.append({"account": account, **secrets_.meta[source], "index": index,
                         **{family: secrets_.address_of(account, family) for family in families}})
    for source, (kind, _) in secrets_.keys.items():
        if kind in families:
            rows.append({"account": source, **secrets_.meta[source], kind: secrets_.address_of(source, kind)})
    if chain:
        family = _family(chain)
        with_address = [row for row in rows if row.get(family)]
        try:
            for row, balance in zip(with_address, _balances(Ctx(chain, _override(payload)), family,
                                                            [row[family] for row in with_address])):
                row["balance"] = balance
        except ChainError as exc:
            for row in with_address:
                row["balance_error"] = str(exc)
    result = {"accounts": rows, "seeds_list": count,
              "note": f"use sign: a Hermes wallet (HERMES in its name) that can send, and whose seeds' accounts "
                      f"0-{OWN_INDEXES - 1} count as own; use watch: a wallet Hermes only reads, never signs with, "
                      "and treats as external. Token balances: the portfolio action on an address"}
    if secrets_.problems:
        result["skipped"] = secrets_.problems
    warnings = []
    for source, meta in secrets_.meta.items():
        if meta["use"] == "sign" and meta["exposure"] == keychain.INJECT:
            warnings.append({"source": source, "warning": INJECTED.format(name=meta["name"],
                                                                          project=meta["project"])})
    if warnings:
        result["warnings"] = warnings
    if not rows:
        result["setup"] = SETUP
    return result


def prune_quotes(state: Path, now: float) -> int:
    """Delete quote files (and stray ``.tmp`` files from a send) that expired more than PRUNE_AFTER
    ago. A file's expiry is the earlier of the one it states and its own age past QUOTE_TTL, so an
    edited or unreadable file goes too. Run under the wallet lock, never during a send."""
    removed = 0
    for path in (state / "quotes").iterdir():
        if path.suffix not in (".json", ".tmp"):
            continue
        try:
            expired = path.stat().st_mtime + QUOTE_TTL
        except OSError:
            continue
        if path.suffix == ".json":
            try:
                stated = json.loads(path.read_text(encoding="utf-8")).get("expires")
                if isinstance(stated, (int, float)) and not isinstance(stated, bool):
                    expired = min(expired, float(stated))
            except (OSError, ValueError, AttributeError):
                pass
        if now - expired > PRUNE_AFTER:
            try:
                path.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def op_quote(payload: dict) -> dict:
    state = _state(payload)
    chain = payload.get("chain")
    family = _family(chain)
    kind = payload.get("kind") or "transfer"
    if kind not in KINDS:
        raise ChainError("kind must be " + " or ".join(KINDS))
    token = payload.get("token")
    if kind == "revoke" and token in (None, "", "native"):
        raise ChainError("a revoke needs token: the token contract or collection (EVM) or the mint (Solana)")
    if kind == "nft" and token in (None, "", "native"):
        raise ChainError("an NFT needs token: the collection (EVM, with token_id) or the NFT's mint (Solana)")
    if kind == "deposit":
        if family != "evm" or chain not in chains.CCTP_USDC:
            raise ChainError("a Hyperliquid deposit goes from an EVM chain Circle's CCTP carries USDC on: "
                             + ", ".join(chains.CCTP_USDC))
        if token not in (None, "") and str(token).lower() != chains.CCTP_USDC[chain].lower():
            raise ChainError("a Hyperliquid deposit is the chain's native USDC; leave token out")
        token = chains.CCTP_USDC[chain]
    if token in (None, "", "native"):
        asset = "native"
    elif family == "evm" and isinstance(token, str) and re.match(r"^0x[0-9a-fA-F]{40}$", token):
        asset = token.lower()
    elif family == "solana" and isinstance(token, str) and re.match(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$", token):
        asset = token
    else:
        raise ChainError("token must be a token contract (EVM) or mint (Solana) address; omit it for the native coin")
    secrets_ = Secrets(payload)
    secrets_.require_any()
    account = payload.get("account")
    source, index = secrets_.account(account)
    sender, secret = secrets_.signer(account, family)
    ctx = Ctx(chain, _override(payload))
    if kind == "revoke":
        built = evm_revoke(ctx, sender, payload, asset, secret) if family == "evm" else sol_revoke(ctx, sender, asset)
    elif kind == "nft":
        built = evm_nft(ctx, sender, payload, asset, secret) if family == "evm" \
            else sol_nft(ctx, sender, payload, asset)
    elif kind == "deposit":
        built = evm_deposit(ctx, sender, payload, secret)
    else:
        built = evm_quote(ctx, sender, payload, asset, secret) if family == "evm" \
            else sol_quote(ctx, sender, payload, asset)
    try:
        ledger.check_rate(state)
    except ledger.CapReached as exc:
        raise ChainError(str(exc)) from None
    recipient = built["to"].lower() if family == "evm" else built["to"]
    own_account = secrets_.addresses(family, "sign").get(recipient)
    watched = None if own_account else secrets_.addresses(family, "watch").get(recipient)
    # a revoke moves nothing to anyone, but it stops whatever used the approval: it always asks
    own = own_account is not None and kind in ("transfer", "nft", "deposit")
    now = time.time()
    quote = {"id": "q" + random.token_hex(4), "created": now, "expires": now + QUOTE_TTL, "account": account,
             "source": source, "index": index, "chain": chain, "family": family, "kind": kind, "from": sender,
             "asset": asset, "own": own, "watched": watched, "from_party": secrets_.party(account),
             "to_party": secrets_.party(own_account or watched) if (own_account or watched) else None, **built}
    price = None
    if kind == "transfer" and not chains.info(chain)["testnet"]:
        book = prices.Prices(online=not (rpc.testing() and payload.get("_offline")))
        price = book.native(chain) if asset == "native" else book.tokens_usd(chain, [built["asset_address"]]).get(asset)
    quote["usd"] = round(float(Decimal(built["amount"]) * Decimal(str(price))), 2) if price else None
    quote["card"], quote["card_short"] = cards(quote, Words(payload.get("language")))
    quote["mac"] = secrets_.mac(quote)
    with ledger.locked(state):
        prune_quotes(state, now)
        fd = os.open(state / "quotes" / f"{quote['id']}.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(quote, handle, ensure_ascii=False)
    summary = {k: quote[k] for k in ("account", "chain", "kind", "from", "to", "ens", "amount", "symbol",
                                     "asset_address", "max_fee", "usd")}
    if kind in ("revoke", "nft", "deposit"):
        summary[kind] = quote[kind]
    return {"quote": quote["id"], "own": own, "card": quote["card"], "expires_in_seconds": QUOTE_TTL,
            "summary": summary}


def load_quote(state: Path, quote_id) -> dict:
    if not isinstance(quote_id, str) or not QUOTE_ID.match(quote_id):
        raise ChainError("quote must be an id like q1a2b3c4d from the quote action")
    path = state / "quotes" / f"{quote_id}.json"
    if not path.exists():
        raise ChainError(f"no quote {quote_id}; make one with the quote action")
    return json.loads(path.read_text(encoding="utf-8"))


def _verified(state: Path, quote_id, secrets_: "Secrets", now: float) -> dict:
    """A stored quote that is authentic (its MAC, under its own id), unused and unexpired."""
    quote = load_quote(state, quote_id)
    if quote.get("id") != quote_id:
        raise ChainError("this quote file holds another quote; it is refused")
    if quote.get("source") not in secrets_.seeds and quote.get("source") not in secrets_.keys:
        raise ChainError("this quote's seed phrase or key is no longer in the Keychain")
    if not hmac.compare_digest(str(quote.get("mac")), secrets_.mac(quote)):
        raise ChainError("this quote was changed after it was made; it is refused")
    if quote.get("consumed") or ledger.attempted(state, quote_id):
        raise ChainError("this quote was already used; make a new one")
    if now > quote["expires"]:
        raise ChainError("this quote expired; make a new one")
    return quote


def op_verify(payload: dict) -> dict:
    """What the approval hook may show and decide on: the authentic quote's verdict and cards, and
    its MAC, which the send must present again."""
    state = _state(payload)
    # the approval hook runs this inside Hermes' 30 s hook timeout: read the Hermes wallets alone
    quote = _verified(state, payload.get("quote"), Secrets(payload, sign_only=True), time.time())
    return {"quote": quote["id"], "chain": quote["chain"], "kind": quote.get("kind", "transfer"),
            "own": quote["own"], "card": quote["card"], "card_short": quote["card_short"], "mac": quote["mac"]}


def op_send(payload: dict) -> dict:
    started = time.time()
    state = _state(payload)
    approval = payload.get("approval")
    if approval not in ("own", "card"):
        raise ChainError("a send needs the plugin's approval decision")
    with ledger.locked(state):
        secrets_ = Secrets(payload, sign_only=True)
        now = time.time()
        quote = _verified(state, payload.get("quote"), secrets_, now)
        if not hmac.compare_digest(str(payload.get("mac") or ""), quote["mac"]):
            raise ChainError("this is not the quote that was approved; nothing was sent")
        family = _family(quote["chain"])
        own = (quote["to"].lower() if family == "evm" else quote["to"]) in secrets_.own(family)
        if approval == "own" and not (own and quote["own"]):
            raise ChainError("this transfer is not to an own account, so it needs the approval card")
        try:
            ledger.check_rate(state, now)
        except ledger.CapReached as exc:
            raise ChainError(str(exc)) from None
        address, secret = secrets_.signer(quote["account"], family)
        if address != quote["from"]:
            raise ChainError("this quote's sending account does not match its secret")
        quote["consumed"] = now
        path = state / "quotes" / f"{quote['id']}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(quote, ensure_ascii=False), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(path)
        row = {"time": now, "attempt": random.token_hex(8), "quote": quote["id"], "account": quote["account"],
               "chain": quote["chain"],
               "from": quote["from"], "to": quote["to"], "asset": quote["asset"], "symbol": quote["symbol"],
               "amount": quote["amount"], "max_fee": quote["max_fee"], "kind": quote.get("kind", "transfer"),
               **({"nft": quote["nft"]} if quote.get("nft") else {}),
               **({"deposit": quote["deposit"]} if quote.get("deposit") else {}), "own": own, "approval": approval,
               "outcome": "unknown"}
        ledger.append(state, row)
        ctx = Ctx(quote["chain"], _override(payload))
        try:
            sent = evm_send(ctx, quote, secret) if family == "evm" else sol_send(ctx, quote, secret)
        except Unknown:
            # the ledger keeps "unknown", which counts against the hourly cap
            raise ChainError("the send's outcome is unknown (no answer after broadcasting); check the account "
                             "before making a new quote") from None
        except ChainError as exc:
            # refused before or at broadcast: nothing moved
            ledger.append(state, {**row, "outcome": "rejected", "error": str(exc)[:300]})
            raise ChainError(f"not sent: {exc}; make a new quote to try again") from None
        except Exception as exc:
            ledger.append(state, {**row, "outcome": "rejected", "error": type(exc).__name__})
            raise ChainError(f"not sent: the signer failed before broadcasting ({type(exc).__name__})") from None
        ledger.append(state, {**row, "outcome": "sent", "hash": sent})
    # from here the transfer is sent: nothing may turn the reply into an error
    try:
        wait = payload.get("_confirm_wait", CONFIRM_WAIT) if rpc.testing() else CONFIRM_WAIT
        landed = confirmation(ctx, family, sent, max(0.0, min(wait, SEND_BUDGET - (time.time() - started))))
    except Exception:
        landed = {"confirmation": "pending"}
    try:
        # appended without the lock: one short O_APPEND write, and a reader skips a line it cannot parse
        ledger.append(state, {**row, "outcome": "sent", "hash": sent, **landed})
    except Exception:
        pass
    return {"sent": True, "kind": quote.get("kind", "transfer"), "hash": sent, "chain": quote["chain"],
            **({"nft": quote["nft"]} if quote.get("nft") else {}), "amount": quote["amount"], "symbol": quote["symbol"],
            "to": quote["to"], **landed, "explorer": chains.explorer(quote["chain"], "tx", sent),
            "note": CONFIRM_NOTES[landed["confirmation"]],
            **({"next": DEPOSIT_NEXT[quote["deposit"]["step"]]}
               if quote.get("deposit") and landed["confirmation"] != "failed" else {})}


def _landed(ctx: Ctx, family: str, sent: str) -> dict | None:
    """Where a broadcast transaction stands, or None while it is not in a block (or not confirmed)."""
    if family == "evm":
        receipt = ctx.rpc.call("eth_getTransactionReceipt", [sent])
        if not isinstance(receipt, dict) or receipt.get("status") not in ("0x0", "0x1"):
            return None  # not in a block yet, or a receipt that says nothing
        info = chains.EVM[ctx.chain]
        landed = {"confirmation": "confirmed" if receipt["status"] == "0x1" else "failed",
                  "block": evm.h2i(receipt.get("blockNumber"))}
        if receipt.get("gasUsed") and receipt.get("effectiveGasPrice"):
            spent = evm.h2i(receipt["gasUsed"]) * evm.h2i(receipt["effectiveGasPrice"])
            spent += evm.h2i(receipt.get("l1Fee") or "0x0")  # a rollup's L1 data fee, in the native coin
            if evm.h2i(receipt.get("operatorFeeScalar") or "0x0") or evm.h2i(receipt.get("operatorFeeConstant") or "0x0"):
                try:
                    spent += _operator_fee(ctx.rpc, evm.h2i(receipt["gasUsed"]), receipt.get("blockNumber") or "latest",
                                           required=True)
                except ChainError:
                    landed["fee_note"] = "the operator fee could not be read: the fee paid is at least this"
            landed["fee_paid"] = f"{plain(native_units(spent, info['decimals']))} {info['symbol']}"
        return landed
    got = ctx.rpc.call("getSignatureStatuses", [[sent], {"searchTransactionHistory": True}])
    value = ((got or {}).get("value") or [None])[0] if isinstance(got, dict) else None
    if not isinstance(value, dict):
        return None
    if value.get("err") is not None:
        return {"confirmation": "failed", "slot": value.get("slot"), "error": json.dumps(value["err"])[:200]}
    if value.get("confirmationStatus") in ("confirmed", "finalized"):
        return {"confirmation": "confirmed", "slot": value.get("slot")}
    return None


def confirmation(ctx: Ctx, family: str, sent: str, wait: float) -> dict:
    """Wait up to ``wait`` seconds for a sent transaction to land. A read that fails, however it fails,
    counts as not yet: the transaction was sent either way."""
    deadline = time.time() + wait
    ctx.rpc.timeout = POLL_TIMEOUT
    while True:
        try:
            found = _landed(ctx, family, sent)
        except Exception:
            found = None
        if found:
            return found
        left = deadline - time.time()
        if left <= 0:
            return {"confirmation": "pending"}
        time.sleep(min(CONFIRM_POLL, left))
        if deadline - time.time() < POLL_TIMEOUT / 2:
            return {"confirmation": "pending"}  # no room for another read


CONFIRM_NOTES = {
    "confirmed": "in a block; the status action reports later confirmations",
    "failed": "the transaction landed but failed: it changed nothing (no amount moved, no approval was revoked) "
              "and the fee was spent; never send it again on your own, tell the user",
    "pending": "broadcast but not in a block yet; check with the status action and never send again meanwhile",
}
DEPOSIT_NEXT = {
    "approve": "step 1 of 2: once this approval is confirmed, quote the same deposit again: it becomes step 2, the "
               "burn (until then a new quote is still the approval)",
    "burn": "step 2 of 2: Circle attests the burn within about a minute and its forwarder credits the Hyperliquid "
            "account; check it with the hyperliquid tool's balances or state, not on this chain",
}


def op_status(payload: dict) -> dict:
    chain = payload.get("chain")
    family = _family(chain)
    ctx = Ctx(chain, _override(payload))
    tx_hash = payload.get("hash")
    if family == "evm":
        evm.require_hash(tx_hash)
        receipt = ctx.rpc.call("eth_getTransactionReceipt", [tx_hash])
        if not receipt:
            return {"hash": tx_hash, "status": "pending or unknown"}
        head = evm.h2i(ctx.rpc.call("eth_blockNumber"))
        block = evm.h2i(receipt.get("blockNumber"))
        return {"hash": tx_hash, "status": "success" if evm.h2i(receipt.get("status")) == 1 else "failed",
                "block": block, "confirmations": head - block + 1}
    got = ctx.rpc.call("getSignatureStatuses", [[tx_hash], {"searchTransactionHistory": True}])
    value = ((got or {}).get("value") or [None])[0]
    if not value:
        return {"signature": tx_hash, "status": "pending or unknown"}
    return {"signature": tx_hash, "status": "failed" if value.get("err") else value.get("confirmationStatus"),
            "slot": value.get("slot")}


# --- new wallets --------------------------------------------------------------------------------

def _keychain(payload: dict) -> None:
    if rpc.testing() and payload.get("_keystow"):
        keychain.KEYSTOW = rpc.KEYSTOW = Path(payload["_keystow"])
        keychain.TIMEOUT = payload.get("_keystow_timeout") or keychain.TIMEOUT


def _inventory() -> dict[str, list[dict]]:
    """Every project folder that holds an item, with its items' names and metadata only."""
    try:
        return keychain.inventory()
    except keychain.KeychainError as exc:
        raise ChainError(str(exc)) from None


def _wallet_rate(state: Path, now: float | None = None) -> None:
    try:
        ledger.check_wallet_rate(state, now)
    except ledger.CapReached as exc:
        raise ChainError(str(exc)) from None


def _today() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d")


def op_wallet_check(payload: dict) -> dict:
    """What the approval hook shows for a new Hermes wallet: the spec, its cards and its digest."""
    state = _state(payload)
    _wallet_rate(state)
    spec = seeds.normalize(payload, _inventory())
    detailed, short = seeds.cards(spec, _today(), Words(payload.get("language")))
    return {"wallet": spec, "digest": seeds.digest(spec), "card": detailed, "card_short": short}


def _stored(payload: dict, spec: dict, source: str, evm_address: str) -> tuple[str, str]:
    """(state, detail) of the stored item, read back as the wallet reads it. The state is 'ok'; 'absent'
    (a listing that succeeded does not hold it); 'found' (an item of that name is there and is not this
    wallet, detail says how); or 'unknown' (the listing or the read failed: never an absence)."""
    try:
        listed = keychain.rows()
    except keychain.KeychainError as exc:
        return "unknown", f"the wallets could not be listed back ({exc})"
    if not any(row["project"] == spec["project"] and row["name"] == spec["name"] for row in listed):
        return "absent", ""
    try:
        found = Secrets({k: v for k, v in payload.items() if k != "_sources"}, items=keychain.discover())
    except (keychain.KeychainError, ChainError) as exc:
        return "unknown", f"the Keychain could not be read back ({exc})"
    meta = found.meta.get(source)
    if meta is None:
        return "found", "it is listed but cannot be read as a seed phrase"
    if meta["use"] != "sign" or meta["kind"] != "seed":
        return "found", "it is not found as a Hermes seed phrase"
    if meta["exposure"] != keychain.EXPLICIT:
        return "found", f"its exposure is {meta['exposure'] or 'unknown'}, not {keychain.EXPLICIT}"
    if found.address_of(f"{source}#0", "evm") != evm_address:
        return "found", "its account #0 is not the one made here"
    return "ok", ""


def op_wallet_create(payload: dict) -> dict:
    """A new Hermes wallet exactly as approved: the seed phrase made here and stored, never returned."""
    state = _state(payload)
    with ledger.locked(state):
        now = time.time()
        _wallet_rate(state, now)
        spec = seeds.normalize(payload, _inventory())
        if not hmac.compare_digest(str(payload.get("digest") or ""), seeds.digest(spec)):
            raise ChainError("this is not the wallet that was approved; nothing was created")
        words = seeds.generate(spec["words"])
        rpc.SECRETS.append(words)
        source = seeds.source(spec)
        fresh = Secrets(payload, items=[{**spec, "id": source, "label": keychain.SEED_TYPE, "role": "seed",
                                         "value": words, "exposure": keychain.EXPLICIT}])
        evm_address = fresh.address_of(f"{source}#0", "evm")
        sol_address = fresh.address_of(f"{source}#0", "solana")
        note = seeds.comment(spec, _today(), evm_address, sol_address)
        row = {"time": now, "attempt": random.token_hex(8), "op": "create_wallet", "source": source,
               "evm": evm_address, "solana": sol_address, "outcome": "unknown"}
        ledger.append(state, row, ledger.WALLETS)
        refused = cut_off = None
        timed_out = False
        try:
            keychain.store(spec["project"], spec["name"], note, words)
        except keychain.KeychainUnknown as exc:
            cut_off = str(exc)  # keystow may have written it, or may still finish the write (a timeout)
            timed_out = isinstance(exc, keychain.KeychainTimeout)
        except keychain.KeychainError as exc:
            refused = str(exc)  # keystow said the item was not written
        stored, detail = _stored(payload, spec, source, evm_address)
        item = keychain.item_name(spec["project"], spec["name"])
        # a refusal wrote nothing; an end of keystow that is not a timeout, with a listing that succeeded and
        # lacks the item, wrote nothing either
        if stored != "ok" and (refused or (cut_off and not timed_out and stored == "absent")):
            # whatever is under that name now (if anything) is not this wallet
            there = f"; an item named {spec['name']} is there now, but it is not this wallet, and it was left " \
                    "untouched" if stored == "found" else ""
            ledger.append(state, {**row, "outcome": "failed", "error": (refused or cut_off)[:300]}, ledger.WALLETS)
            raise ChainError(f"the Keychain did not store the wallet ({refused or cut_off}){there}; "
                             "nothing was created")
        if stored != "ok":
            if cut_off:
                why = f"{cut_off}, and it is not listed yet" if stored == "absent" else f"{cut_off}; {detail}"
            else:
                why = detail if stored != "absent" else "keystow reported it stored, but it is not listed"
            ledger.append(state, {**row, "outcome": "unverified", "error": why[:300]}, ledger.WALLETS)
            raise ChainError(f"{source} may have been written but could not be confirmed: {why}. Do not fund it, "
                             f"and do not make another until the user checks with `keystow show {item}`. "
                             f"It is this wallet only if its description ends in EVM#0 "
                             f"{evm_address} · SOL#0 {sol_address}; then the user removes it with `keystow rm "
                             f"{item}` or keeps it after checking accounts. "
                             "Any other item under that name is not this wallet: leave it alone")
        ledger.append(state, {**row, "outcome": "created"}, ledger.WALLETS)
    return {"created": True, "account": f"{source}#0", "name": spec["name"], "project": spec["project"],
            "type": keychain.SEED_TYPE, "exposure": keychain.EXPLICIT, "words": spec["words"],
            "comment": note, "addresses": {"evm": evm_address, "solana": sol_address},
            "note": "the seed phrase is only in the Keychain and was never shown, so the Keychain holds its only "
                    "copy: before it holds anything the user would mind losing, the user keeps a written copy, read "
                    f"with `keystow get {item}` in their own terminal. "
                    "The accounts action lists it as use sign; its addresses receive funds at once"}


OPS = {"accounts": op_accounts, "quote": op_quote, "verify": op_verify, "send": op_send, "status": op_status,
       "wallet_check": op_wallet_check, "wallet_create": op_wallet_create}


def run(payload: dict) -> dict:
    op = payload.get("op")
    if op not in OPS:
        raise ChainError(f"unknown op {op!r}")
    _keychain(payload)
    return OPS[op](payload)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict):
            raise ChainError("the request must be a JSON object")
        reply = {"ok": True, "data": run(payload)}
    except ChainError as exc:
        reply = {"ok": False, "error": rpc.mask(exc)}
    except Exception as exc:  # never the exception's text: it may hold key material
        reply = {"ok": False, "error": f"the signer failed ({type(exc).__name__})"}
    sys.stdout.write(rpc.mask(json.dumps(reply, ensure_ascii=False, default=str)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
