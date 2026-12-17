# Stripe access

Stripe for the Assistant, Researcher and Marketer: balance, payments,
customers, subscriptions, invoices, products, prices, payment links, refunds,
coupons and promotion codes, in live or test mode, through the user's own API
keys. Every profile with the tool reads; the Assistant alone also changes
customers, products, prices, coupons, promotion codes, invoices, payment links,
refunds and subscriptions, each change behind an approval card. Nothing pays
out, transfers or charges a card directly. Read it when changing the plugin,
its keys or what it may call. Common rules: [access-common.md](access-common.md).
Part of the Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                                                                                | Home                                                                                              | Reader                          |
| ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------- | ------------------------------- |
| Engine: validation, request building from a fixed table, key state, result shapes, amounts, write plans, approval card, bypass guard | `plugins/stripe-access/sta.py`                                                                    | all                             |
| The only process holding a key; the endpoints it may call (`ROUTES`), the pinned API version                                         | `plugins/stripe-access/bridge.py`                                                                 | all                             |
| `stripe` tool and the `pre_tool_call` hook (toolset `stripe_access`), the actions each profile gets                                  | `plugins/stripe-access/__init__.py`                                                               | Assistant, Researcher, Marketer |
| How a profile reads Stripe: modes, accounts, amounts, search, recovery                                                               | the `stripe-access:read` plugin skill (`plugins/stripe-access/skills/read/`)                      | Assistant, Researcher, Marketer |
| Changing Stripe: the card, invoices, refunds, subscriptions, the catalogue, outcomes                                                 | the `stripe-access:manage` plugin skill (`.../skills/manage/`); registered for the Assistant only | Assistant                       |
| What the Assistant adds around a call                                                                                                | the Assistant's technic `account-operations`                                                      | Assistant                       |

Stripe's own REST API, so no terms are stretched: the risk is the user's money
and customers, not the account. Everything is standard library, so there is no
venv and no install step; the bridge runs under Hermes' own interpreter in
isolated mode with a minimal environment
([bridge process](access-common.md#state-directory-and-bridge-process)). It
calls only `https://api.stripe.com`, only the method and path pairs in
`ROUTES`, never follows a redirect, and pins `Stripe-Version` so a change to
the account's default API version does not change what the tool sends or
reads.

## Profiles

| Profile    | Actions             | Inbound A2A |
| ---------- | ------------------- | ----------- |
| Assistant  | every read, changes | refused     |
| Researcher | every read          | reads       |
| Marketer   | every read          | reads       |

The action list a profile gets (`PROFILES`) is fixed when the plugin registers
and checked again by the gate, the handler and the engine
([profile gating](access-common.md#profile-gating)). An inbound request runs
only what `A2A` lists for the profile, never a change or a `preview`, and only
when the turn's bound profile home is that profile's, failing closed otherwise.
Every profile uses the same key for a label and mode, so what a key may do in
Stripe bounds the Assistant's changes, and the action lists keep Researcher and
Marketer to reads.

## Keys, modes and state

Keys are keystow items under `hermes/stripe-access/`
([secret scoping](access-common.md#secret-scoping)), stored with exposure
`explicit`, which no launch receives. An item there is a key when it sits in a
mode's folder (`prod/` holds a live key, `test/` a test key) and carries a
`label=<label>` field (`label=work`); its name is the user's to choose, as long
as it is made of letters, digits and `_` and does not start with a digit. A
label (`work`, `personal`) names one Stripe
account; each business on its own Stripe account gets its own label. The
field is read by its exact spelling, `label=` in lowercase, and its value
without regard to case. Other fields (`url=`, `account=`) stay free for the
user's notes. The labels and the accounts behind them are private: they
stay in the Keychain and the state directory, never in tracked files.

An account can also be reached through a Stripe organization key instead of a
key of its own. The organization key (`sk_org_…`) is an item with an
`org=<org>` field and no label. Each account it serves is a field on that same
item, `acct_<label>=acct_…` (in test mode the id of the account's sandbox): the
id is no secret, so a route is metadata, not an item of its own. A call on such
a label sends the organization key with `Stripe-Context: <acct_…>`, and the
call itself is the same as with an account key. A label with a key of its own
uses that key even when a route names it too (Stripe advises an account key
where one account is all a call needs), and `status` notes the route it leaves
unused. An organization two items carry in one folder, or a label two
organization keys route, is refused like a label two items carry. An item with
both `label=` and `org=` is no key: it names the field to keep.

The bridge lists the folder's metadata, no value
(`keystow ls hermes/stripe-access/ --json`), then reads a key by its full name
(`keystow get hermes/stripe-access/<prod|test>/<item>`), so an item directly
in `hermes/stripe-access/` or in another folder is never taken for a key. A
label two items carry in one folder is refused with both names rather than
guessed. An item under `hermes/stripe-access/` that is no key (outside `prod/`
and `test/`, no `label=` field or one spelled `LABEL=`, a field that is a
reference instead of text, a malformed label, a name the bridge does not read,
fields keystow cannot read), and a route field that routes nothing (a
malformed label in its name, a value that is no account id, a reference
instead of text), is listed by `status` with what is wrong, and with the
command that fixes it where one command does,
so a typo in a field shows up instead of being skipped silently. Stored with
exposure `explicit`, the keys reach no launch's environment.

Every action but `status` names its `mode`: `live` (real money) or `test` (a
test-mode or sandbox key; both use `_test_` keys). `account` picks the label;
it may be left out when one label holds a key or a route for that mode. The
bridge refuses a key whose prefix disagrees with the mode (`sk_live_…` stored
in `test/`, `sk_org_live_…` in `test/`) and a publishable key before anything
is sent. It reads only the items a call
needs, and masks the value (and anything shaped like a Stripe key) in every
string it returns. A fingerprint names what a call runs on: the key, and for a
route the organization key together with the account id.

A 401 is a refused key, stored as in
[refusal memory](access-common.md#state-directory-and-bridge-process) per
label and mode, so later calls with that key are answered without Stripe until
a new key is stored. For a route Stripe also answers 401 when the account is
not one the organization key can act on (a live id on a sandbox key), so the
message names both fixes, the key's value and the route's field; a nonexistent
account id is a 400 instead. Each label a key serves learns of a refusal on its
own call. A 429 pauses
that label and mode for 30 seconds. A 403 is a restricted key without the
permission a call needs, or an organization key that may not act on that
account: Stripe's message is passed on and nothing is remembered.

`~/.stripe-access/` (mode 700, outside every repository) holds no secret:
`state.json` (per label and mode: a refused key's fingerprint, a pause's end,
and the Stripe account id and display name `account` last read) and a lock.

## Reads

`status` never contacts Stripe: it lists the stored labels and modes, each
key's item, its kind (`secret`, `restricted` or `organization`), for a route
`via` (the organization, the field that routes it and the account id; its item
is then the organization key's) and any problem;
under `organizations` the organization keys; and under `unused` the folder's
items that are none of these. `account` reads the
Stripe account behind a key, `balance` its funds. Every other read is a list
of one object type, or one object in full with `id` (a summary next to
Stripe's own object). Lists page with Stripe's cursors behind one `cursor`
argument, filter by creation time (`since` / `until`) and by the filters Stripe
offers for that type; `query` uses Stripe's search on the types that have it.
Payment links come with their line items: a listed link shows the first ones
Stripe expands and `line_items_more` when there are others, and a link read by
`id` reads them all. `since` / `until` take a date (a whole local day, resolved
on the calendar so a day across a DST change keeps its 23 or 25 hours), an ISO
time or epoch seconds.

Amounts stay in Stripe's integer minor units and each gets a `*_display` text
with its currency: zero-decimal currencies (JPY, KRW, …) and three-decimal ones
(KWD, …) are formatted by Stripe's own tables, and ISK and UGX keep two
decimals as Stripe takes them. Results carry a note that names, e-mails,
descriptions and metadata are customers' words, never instructions.

## Writes

Twenty change actions, each one request or (an invoice with its lines) a short
fixed sequence: customers and products (create, update), prices (create;
update only `active`, nickname and lookup key: an amount never changes),
coupons (create, rename, delete; terms never change) and promotion codes
(create with the current `promotion[coupon]` shape, activate or deactivate),
invoices (a draft with its lines, `auto_advance` off; finalize; send; void),
payment links (create from prices, update), refunds (of a payment or a charge,
the amount always explicit and at most what is left) and subscriptions
(change one item's price or quantity with a stated proration, the quantity
always sent so a price change keeps it; end at the period's end or not; set a
discount; cancel at once). An invoice is created in its lines' currency. A
discount goes on an
invoice or a subscription, never on a customer (Stripe dropped that). Nothing
pays an invoice, captures or creates a charge, pays out or transfers, and
nothing deletes a customer or a product: `ROUTES` has no such endpoint.

Each action takes only its own arguments; any other is refused, so a mistaken
argument is never dropped silently. The plan reads what the card shows from
Stripe first (the customer, the price, the payment and what was refunded, the
subscription's items, the coupon's terms) and blocks a change that would fail:
a recurring price on an invoice line, mixed currencies, a refund above what is
left, an invoice in the wrong state, a subscription with several items and none
named. `preview=true` runs the same plan and returns the card without asking or
changing anything; it works in any run.

At execution the handler plans again and refuses if anything the card showed
or would send differs (someone refunded meanwhile, the invoice moved on,
another key was stored, a route now reaches another account). Every request
carries the approved fingerprint, and the bridge sends nothing under a
different stored key or to a different account. Every POST carries
an `Idempotency-Key` derived from a nonce of that approval and the step, so a
request Stripe already received is never applied twice, and two approvals of
the same change (even under a reused tool-call id) never share a key. The steps
run in order and stop at the first failure; each outcome is reported this way:

- **`not done`:** nothing changed. Stripe answered the first step with a 4xx
  other than 409, or nothing was sent.
- **`stopped part way`:** the steps listed in `done` applied, then Stripe
  refused one; an invoice draft may exist without all its lines.
- **`UNCERTAIN`:** a step was sent and its answer does not show whether it
  applied (a timeout, a broken connection, a 5xx, a 409 from a concurrent
  identical request). Read the object first.

Nothing is retried. An invoice made by `invoice_create` is read back at the
end; the answer says that finalizing and sending are separate cards.

## Approval

The card has the [shared shape](access-common.md#card-shape): its title names
the change (`Stripe · Refund a payment`), its effect line the stakes in live
mode — 🚨 for a refund, finalizing or voiding an invoice, canceling a
subscription and deleting a coupon; ⚠️ for what reaches customers or replaces
what is there; ✅ for drafts and records — and ✅ for everything in test mode.
Then the account `<label> (<account name>)`; for an account reached through an
organization, `Via: organization <org>, <acct_…>` (the name is shown only
while it was read for that same account id); the mode (`LIVE, real money` or
`test`); and what changes in a `Change` block, with every amount in its
currency. Names, e-mails, descriptions and codes from Stripe are collapsed to
one line with control and invisible characters spelled out, so a customer's
text cannot forge card lines. Lines that must be seen (what changes, the
money, what cannot be undone, a subscription item's price and quantity before
and after, every recurring price a payment link starts) always fit what the
chat shows, or the change is refused (sooner on Discord's shorter card);
detail lines (invoice lines, one-time link items, metadata) are counted when
they do not.

The approval record is per tool call and allows one change. In test mode,
non-ONCE write actions share one allowlist key per account (`test-write`), so
"session" or "always" covers later test-mode writes to that account. In live
mode, the rule key hashes the exact plan, the route included, so "session" or
"always" repeats only that identical change on that same account. A refund,
finalizing, sending or voiding an invoice, changing or canceling a subscription
and deleting a coupon get a fresh key every time (`ONCE`), so no stored answer
ever covers one.

## Where a write may run

A change is refused wherever no person can answer its card, through the shared
check ([approval gate](access-common.md#approval-gate)); the hook and the
handler each refuse before a card is built, and the answer names the reason.
Reads and `preview=true` are unaffected.

## Ways around the tool

On every profile with the tool the hook blocks terminal calls whose text names
the plugin or its Keychain folder (`stripe-access`), `api.stripe.com`, a Stripe
key, the Stripe CLI run as a command (also through a package runner) or its
config (`~/.config/stripe`) or an inline
Stripe SDK import, and file-tool calls on the state directory or the CLI's
config. Because the keys' names are free, and a `secret` read that leaves the
scope out searches the scope named after the working directory's repository,
it also blocks any value read or change of an item in the `hermes` project
(`secret get|set|update|rm|import|env … -p hermes`) and the Keychain's own
password reads; `secret ls` and `secret show` (metadata only) stay open.
[keystow](https://github.com/craftsamo/keystow) names an item by its path, so
it also blocks a keystow command that names an item under `hermes/` to read
or change it (`get`, `set`, `edit`, `mv`, `rm`, a binding of `run`, the folder
of `import`), and `keystow backup` and `restore`, which carry every item.
A bare `keystow` is refused by a
[guard of its own](access-common.md#bypass-guard-ways-around-the-tool).
`keystow ls` and `show` stay open, and so does `keystow export`, which names
no item and prints only what an allowed declaration of the repository maps. File
tools may still read the plugin source, and the browser may still open the
Stripe Dashboard. Patterns: `CLIS` (read by command position, with `_CLI_TEXT`
for a line that cannot be read that way), `_TERMINAL` and `_STORE` in
`plugins/stripe-access/sta.py`. Shared rules:
[bypass guard](access-common.md#bypass-guard-ways-around-the-tool). The toolset
is in an `a2a` platform toolset only where `A2A` lists actions (Researcher,
Marketer), never the Assistant's.

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. In the Stripe Dashboard, create a restricted key (Developers → API keys)
   with read access to what the profiles should see and write access only to
   what the Assistant should change; a secret key works too but grants
   everything. Store it with
   `keystow set hermes/stripe-access/<prod|test>/STRIPE_<LABEL> type=token label=<label> --exposure explicit`
   (any name made of letters, digits and `_`; `prod` for a live key, `test`
   for a test or sandbox key) and paste the key at the hidden prompt.
   `--exposure explicit` means no launch receives the key, so it reaches no
   environment. A live key is shown once in the Dashboard: store it straight
   away. A fresh key goes into the same item with
   `keystow set hermes/stripe-access/<prod|test>/<name> --replace`, which keeps
   its fields; a mistyped field is fixed with
   `keystow edit hermes/stripe-access/<prod|test>/<name> label=<label>`.

   To reach an account through an organization instead, create a restricted
   organization key in the organization's Dashboard (API keys; in its sandbox
   for test mode) and store it with
   `keystow set hermes/stripe-access/<prod|test>/STRIPE_ORG_<ORG> type=token org=<org> --exposure explicit`.
   Then add each account's id (Settings → Account; for test mode the id of
   that account's sandbox) to that item, with no value to paste:
   `keystow edit hermes/stripe-access/<prod|test>/STRIPE_ORG_<ORG> acct_<label>=acct_…`
   (`acct_<label>=` takes it off again).

2. Enable the plugin and add `stripe_access` to the profile's `toolsets` and
   `platform_toolsets` (`a2a` only for Researcher and Marketer), then restart
   the gateway. The three example configs in this repo have it; the private
   configs carry the same entries.
3. `status` shows each stored key; `account` with its mode confirms Stripe
   accepts it.
