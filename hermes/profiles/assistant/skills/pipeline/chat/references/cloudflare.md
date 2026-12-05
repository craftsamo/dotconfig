# Cloudflare

The user's Cloudflare accounts through the `cloudflare_*` tools only — never
`wrangler`, `cloudflared`, `flarectl` or the API by hand in the terminal, and
never the tokens or the environment they sit in. Load the skill for the work
before the first call; each owns its tools' mechanics, and this file holds
only what is particular to Chat. The skills are named by toolset,
`skill_view(name="cloudflare-tools:<toolset>")`: `account` (which accounts
are set up, a token's health, the audit log), `zones`, `dns`, `rules`,
`analytics`, `workers`, `pages`, `storage` (R2, KV, D1), `tunnels`, `email`,
`queues`, `hyperdrive`, `vectorize`, `turnstile`, `access` and `registrar`.

## What stays in Chat

The user's own direct requests: "このドメインの DNS 見せて", "この TXT レコードを
足して", "先週のトラフィックは？", "キャッシュを消して", "この Worker を前の版に
戻して". Do them inline with the tools.

- Building or deploying a Worker or a Pages site is not done with these
  tools. Running a project's existing deploy script is the Chat skill's "A
  project's own tooling"; changing the code or the script is engineering.
- A traffic or security review across zones or weeks is research: promote it
  through Plan → Execute, or hand a waiting user's medium lookup to
  `delegate_task` (`lookups.md`), and keep only the summary.

## In conversation

- When the request does not make clear which account or zone, list and ask
  before any change.
- A problem `cloudflare_account_read` reports is the user's to fix: relay
  the next step it gives in one line (a changed token takes effect only after
  a gateway restart).
- For a delete, a weakened setting, a purge of a whole zone, turning DNSSEC
  off, a rollback or a tunnel route, suggest answering the card "once": a
  standing answer would cover the next one too.
- Do not schedule a job that is meant to change Cloudflare (nobody could
  answer its card); schedule a read or a reminder for the user instead.
