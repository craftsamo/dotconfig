# Hermes Mobile and the Webapp

Hermes design docs — index: [`../../PROFILES.md`](../../PROFILES.md).

The official Hermes Mobile app and a browser both connect to the gateway's
**Webapp**: an HTTP/WebSocket listener inside the multiplex gateway, separate
from the messaging adapters. It reaches this machine over the tailnet only;
why: [decision](../decisions/mobile-access.md).

## The listener

The root home's `webapp:` block turns it on: `enabled: true`, loopback
`127.0.0.1:9120`. The multiplex gateway reads that block only, so a `webapp:`
block in a profile's config does nothing (`test_example_configs.py` refuses
one, and a non-loopback host). `webapp.public_url` is the address the phone
uses, this machine's tailnet name (`https://<machine>.<tailnet>.ts.net`); it is
machine-local, so the example leaves it empty. Setting it puts the listener behind sign-in and adds that
host to the allowed `Host`/`Origin` list.

Tailscale Serve gives the tailnet name's port 443 to the Webapp and port 8443
to OpenCode's web UI
([`opencode/README.md`](../../../opencode/README.md#web-access)). On a machine
where OpenCode still holds 443, give it 8443 first and pair its browsers there,
then take 443 for the Webapp:

```sh
tailscale serve --bg --https=443 http://127.0.0.1:9120
```

Check `tailscale serve status` before changing either route; never use
`tailscale funnel`, and never route the Webapp through the
[webhook tunnel](services.md#webhook-tunnel).

## Sign-in

Sign-in is Nous Portal OAuth. Register the URL once, from the default home
(no `-p`), with the Nous login already in the root `auth.json`:

```sh
hermes webapp register --public-url https://<machine>.<tailnet>.ts.net
```

It writes `~/.hermes/webapp/sign-in-registration.json`, which stays on the
machine, and sets `webapp.enabled` and `webapp.public_url` in the root
`config.yaml` where they differ. Only the Nous account that registered can sign in.

Nous is the only sign-in. Hermes' bundled password provider turns on when
`dashboard.basic_auth.username` meets a password (`HERMES_DASHBOARD_BASIC_AUTH_*`
in the gateway's environment, or `password` / `password_hash`), so every
config leaves those keys empty (a test pins it) and no keystow folder the
gateway receives holds such an item.

Whoever signs in acts as the owner: every served profile, its chats,
files, terminal and config. Nothing on the host narrows that; the app's agent
picker is a view, not a boundary.

## Commands

- `hermes webapp --status` reads what the running gateway serves and changes
  nothing (`Serving at http://127.0.0.1:9120` when up).
- `hermes webapp --build-only` builds a stale browser bundle; the gateway
  serves a rebuilt bundle without a restart.
- Never run plain `hermes webapp` or `hermes gateway restart`: both can restart
  the gateway outside the LaunchAgent. A change to the `webapp:` block takes
  effect at `launchd/gateway-launchctl.sh restart`
  ([services.md](services.md)).

## Tools and approvals

A Webapp or Hermes Mobile chat runs the chosen profile's `platform_toolsets.cli`
list. The runtime adds the desktop surface toolsets to such a session, and
only `agent.disabled_toolsets` removes them; every profile lists `catalog` (it
would install plugins and skills from chat, around the pinned installers) and
`project` (desktop Projects) there. An app chat gets the agent's contract and
its CLI tool list, and its replies use the app's default platform hint
(Markdown renders, files go as `MEDIA:`). It runs in the gateway as `local`
with the launch policy's source `gui`, so `local` alone does not say that a
chat is the app's.

Such a chat is an interactive gateway session, so
`plugins/_shared/human_gate.py` treats it as one a person can answer: approval
cards are answered in the app, and a refusal there stops the write.

Hermes closes an app conversation once its last viewer has been gone for
`sessions.orphan_end_grace_s` seconds; reopening it in the app resumes it. A
plugin's notice is refused after that, so every agent keeps the conversation open
for two hours (`7200`; Hermes' default is 300). A test pins the value.

What the chat waits for starts a turn in it however long it has been left: a
card's report, the end of a command in the background, a delegated child's
result. The reply pushes like any other. A chat the person archived gets a note
instead.

Each message reaches an agent with the time it was sent
(`gateway.message_timestamps.enabled`, per agent; the stored chat stays without it). An
agent without a terminal has no other clock: its prompt gives the day alone.

## Push notifications

The official `hermes-mobile-app-connector` plugin (installed from the default
catalog) sends the pushes. Pairing is per profile, so it is enabled in the
root home and in every agent, each listing `mobile_device` in
`agent.disabled_toolsets`: the plugin also registers 16 phone-access tools
(calendar, health, location), kept off until wanted (a test pins it).

Pair from the app: Settings → Notifications → Instances → this server → Set
up notifications, then **Send Test**. One setup pairs every profile that
enables the connector, each in `<profile>/plugin-data/hermes-mobile-push/pairing.json`;
the gateway starts their push platform without a restart. The preview key
shared by the profiles is `~/.hermes/plugin-data/hermes-mobile-push/preview_key`.
Previews are end-to-end encrypted: the relay sees the notification kind, the
kind of source, a few flags and keyed ids, never the text.

Cron and webhook runs that are not silent notify the phone whatever they
deliver to; the app's switches per kind (Automations & Deliveries, Agent
Replies) decide what arrives. Where a report is delivered decides what the
person can do with it: an agent job delivering to `inbox` files each run as an
unread item in the app's Inbox (the iOS app lists them under the chat list's
Routine runs filter), and a reply continues the run as a chat; `push` is a
phone alert with nothing to continue, and the only way a script-only job
reaches the phone. Gateway lifecycle notices (startup, shutdown, restart) reach
the phone through the connector's `push`.

## Turning it off

Set `webapp.enabled: false` in the root config and restart the gateway with the
launcher, then `tailscale serve --https=443 off`. Unpairing in the app removes
a profile's push pairing; the plugin stays loaded and sends nothing.
