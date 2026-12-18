# Hermes Mobile reaches the Webapp over the tailnet only

Status: in force
Owner doc: docs/ops/mobile.md

## Decision

- The gateway's Webapp listens on loopback, and Tailscale Serve gives it port
  443 of this machine's own tailnet name. OpenCode's web UI takes port 8443 of
  the same name. Neither is published beyond the tailnet.
- Ingress splits by who calls: services that POST events (webhooks) come in
  through the Cloudflare tunnel; surfaces a person signs in to (the Hermes
  Webapp, OpenCode) stay on the tailnet.
- Sign-in is Nous Portal OAuth, with no password provider beside it. No
  standalone `hermes dashboard` runs: the Webapp is the one web surface, and
  the terminal clients reach the gateway without it.
- Every profile disables the `catalog` and `project` toolsets. The Hermes
  Mobile connector is enabled in the root home and the Assistant, with its
  `mobile_device` tools disabled.
- Telegram stays the Assistant's bot beside the app: cron and webhook
  deliveries, its pinned topics, and a way in that needs no Tailscale. It
  retires too once its deliveries and daily use move to the app.
- The Assistant runs no Discord bot. Discord is reached only through the
  user-account tools and Screen Listen.

## Why

- A signed-in Webapp client acts as the owner of every served profile, with
  files, terminal and config. Hermes has no host-side filter of profiles for
  it, so the tailnet decides who can even reach the sign-in.
- A tunnel route would publish that sign-in to the internet, and Cloudflare
  Access cannot stand in front of it: the native app must reach the Nous OAuth
  gate directly. The sign-in would be the only control.
- One tailnet name per app (Tailscale Services) needs a tagged host, and
  tagging this Mac would replace its user identity (Taildrop, SSH to the
  user's devices and user-based grants stop). Ports on one name need nothing.
- Port 443 goes to the Webapp because the app is the client that cannot be
  changed: it takes the documented port-less URL, while OpenCode's browser
  pairing takes a URL with a port. The two do not share sign-in state: the
  Webapp's cookies are `hermes_*`, and OpenCode keeps its token in browser
  storage, which is scoped by port.
- A Webapp session adds the desktop surface toolsets to the profile's CLI list.
  `catalog` would install plugins and hub skills from a chat, around
  `scripts/external-plugins.py` and `skills.external_dirs`; `project` serves
  only the desktop app.
- Device tools put calendar, health, contacts and location in the model's
  context and its provider's request; they stay off until wanted.
- A password beside Nous would let anyone who learns it act as the owner, with
  no account behind the sign-in. A standalone dashboard on the tailnet address
  served the same chats over plain HTTP behind that password; the Webapp
  replaces it.
- Nothing was delivered to Discord and the app covers its chats. The runtime
  starts Discord from a token in the environment unless
  `platforms.discord.enabled` is false, so the config says false and the
  Assistant's secrets leave `DISCORD_*` out.

## Do not

- Bind `webapp.host` beyond loopback, put a `webapp:` block in a profile,
  route the Webapp through the tunnel, or use `tailscale funnel`.
- Treat the app's agent picker as a limit on what a signed-in phone reaches.
- Restart the gateway with `hermes webapp` or `hermes gateway restart`; use the
  LaunchAgent's launcher.
- Drop `catalog` or `project` from a profile's `disabled_toolsets`, or enable
  the connector without `mobile_device` there, without revisiting this decision.
- Set `dashboard.basic_auth.username` or store a `HERMES_DASHBOARD_BASIC_AUTH_*`
  item where the gateway receives it, or run `hermes dashboard` beyond
  loopback.
- Enable `platforms.discord` on a profile or pass a `DISCORD_*` bot name to
  one without revisiting this decision.
