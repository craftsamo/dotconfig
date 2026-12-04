# No Antigravity client

Status: in force
Owner doc: docs/models-auth.md "Models and fallback chains"

## Decision

Neither Hermes nor OpenCode ships a client that reaches Google Antigravity
with its OAuth login: no model provider, no fallback-chain tier, no quota
reader. Every model chain and route here runs on Claude, Grok, ChatGPT and
OpenRouter.

## Why

- Google's terms forbid reaching Antigravity through a third-party client, and
  Google suspends the account's Antigravity access for it; a second violation
  is permanent. A chain would send those requests unattended.

## What would be acceptable instead

Google's own app, or its `agy` CLI wrapping the unmodified harness (over ACP
or headless). This repo does not adopt either yet.

## Do not

- Re-add a direct OAuth provider, or a plugin, chain tier or quota reader that
  uses the Antigravity login.
- Name `antigravity` in any config, tracked or private.
