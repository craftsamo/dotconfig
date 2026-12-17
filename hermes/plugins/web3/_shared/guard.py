"""Ways around the web3 tools (docs/web3.md "Ways around the tools").

Pure Python, loaded by path in Hermes' own interpreter by the evm, solana and hyperliquid tools. A pattern match
on the text of a terminal, code or file-tool call, not a sandbox: it stops ordinary use, not a
determined script. A profile that can send (the Assistant) passes ``wallet=True`` for the stricter
set: the signer, the Hyperliquid trader and their state, the Keychain itself, signing CLIs, the
venue's signed endpoint and its SDK.
"""

from __future__ import annotations

import re

TERMINAL_TOOLS = {"terminal", "execute_code"}
FILE_TOOLS = {"read_file", "write_file", "patch", "search_files"}

_READ = re.compile(
    r"(?<![\w-])web3-rpc(?![\w-])|ALCHEMY_API_KEY|HELIUS_API_KEY|ETHERSCAN_API_KEY|(?:local|HERMES_LOCAL\}?)/web3(?![\w-])"
    r"|dump-keychain|secret\s+export|find-generic-password|\bkeystow\s+backup\b", re.IGNORECASE)
# The wallet's secrets have any name in any project folder under wallets/, so the Keychain itself is out
# of reach of the terminal on a wallet profile: reading, writing or deleting an item (a deleted seed is
# lost funds).
# keystow is held to its commands that print names (ls, show, check): the others read a value, change or
# remove an item, or let a launch receive one (allow).
_WALLET = re.compile(
    r"(?<![\w-])web3-wallet(?![\w-])|signer\.py|keychain\.py|ledger\.py|seeds\.py|web3\.sh"
    r"|\bsecret\s+(get|set|update|rm|import|export|env)\b|\bsecurity\s+\S*-generic-password\b"
    r"|\bkeystow\s+(get|run|export|backup|set|edit|mv|rm|import|restore|rekey|recover|allow)\b"
    r"|\bcast\s+(send|wallet|mktx|publish)\b|\bsolana\s+(transfer|keygen)\b|\bspl-token\s+transfer\b"
    r"|eth_sendRawTransaction|sendTransaction"
    # Hyperliquid: the trader, its signing and state, the venue's signed endpoint and the official SDK
    r"|hl_trader\.py|hl_sign\.py|(?<![\w-])hl-(quotes|nonce|mandates)(?![\w-])|hyperliquid(-testnet)?\.xyz/exchange"
    r"|hyperliquid-python-sdk|\bfrom\s+hyperliquid\b|\bimport\s+hyperliquid\b|\bhyperliquid\.(exchange|utils)\b"
    # the engine modules imported or run by name from another script: the same signer without its hook
    r"|\b(import|from)\s+(hl_trader|hl_sign|hl_mandate|hl_moves|signer|keychain|seeds|ledger)\b"
    r"|-m\s+(hl_trader|signer)\b|hl_mandate\.py|hl_moves\.py"
    r"|web3/_shared(?![\w-])",
    re.IGNORECASE)
_SOURCE_READ = re.compile(r"plugins/web3/[\w./-]+\.(py|yaml|md)$")

READ_MESSAGE = (
    "Chains and Hyperliquid are read only through the evm, solana and hyperliquid tools, never through the "
    "terminal, code or file tools; the RPC provider keys (Keychain) and the engine are never used directly.")
WALLET_MESSAGE = (
    "Funds move only through the web3 tools (evm, solana, hyperliquid), never through the terminal, code or "
    "file tools: the seed phrases and keys (Keychain), the signer, the trader and the wallet's state are never "
    "touched directly, and no other program signs or sends a transaction or a Hyperliquid action.")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def bypass(tool: str, args, wallet: bool = False, state_dir: str | None = None) -> str | None:
    """A block message when a call would go around the web3 tools, else None."""
    if tool not in TERMINAL_TOOLS and tool not in FILE_TOOLS:
        return None
    texts = list(_strings(args if isinstance(args, dict) else {}))
    patterns = [(_READ, READ_MESSAGE)] + ([(_WALLET, WALLET_MESSAGE)] if wallet else [])
    for text in texts:
        if tool in FILE_TOOLS and tool == "read_file" and _SOURCE_READ.search(text.strip()):
            continue  # reading the plugins' own source is harmless
        if wallet and state_dir and state_dir in text:
            return WALLET_MESSAGE
        for pattern, message in patterns:
            if pattern.search(text):
                return message
    return None
