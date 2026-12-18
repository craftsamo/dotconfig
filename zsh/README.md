# Zsh

`env.zsh` (every shell) and `config.zsh` (interactive) are the entry points.
[`install.sh`](../install.sh) wires them up as symlinks:
`~/.zshenv -> ~/.config/zsh/env.zsh` and
`~/.zshrc -> ~/.config/zsh/config.zsh`.

```sh
~/.config/install.sh   # creates the symlink (idempotent)
exec zsh
```

## Load order

`env.zsh` runs for _every_ zsh — including non-interactive `zsh -c`
(OpenCode's shell tool, tmux launchers, scripts). It builds `PATH`:
keystow's links (`~/.local/share/keystow/shims`, through which the wrapped
commands receive their secrets), `~/.config/bin` (the launchers behind them,
[`bin/command-shim`](../bin/command-shim)), `~/.local/bin`, `~/bin`, Docker,
mise shims (node / pnpm / ...), then the Homebrew prefix. It also exports
mise's directories (`MISE_DATA_DIR`, `MISE_CONFIG_DIR`, `MISE_STATE_DIR`,
`MISE_CACHE_DIR`) as absolute paths, keeping an inherited value. A child
that swaps `HOME` for a temp dir but keeps `PATH` would otherwise run the
shims against an empty data dir, while still finding
`~/.config/mise/config.toml` through its cwd: mise then sees no installed
tool and resolves, and installs, every `latest` tool from the network on
each shim call (before mise 2026.10.5, `npm view` re-entering the shims
made that a process explosion). The pins equal mise's defaults with the
`XDG_*` base dirs unset; a child that wants a clean mise sets (or unsets)
`MISE_*` along with `HOME`.

`config.zsh` adds the interactive layer on top:

1. Aliases (`ls` / `la` / `ll` / `lla`, `g` = git, `vim` -> nvim) and
   `EDITOR=nvim`
2. Homebrew `shellenv` — prefix-agnostic: prefers `~/.homebrew`, falls back
   to `/opt/homebrew`
3. `mise activate` — language runtimes declared in `mise/config.toml`; its
   per-directory tool paths take precedence over the shims from `env.zsh`
4. Sources `conf.d/*.zsh`, then `functions/*.zsh`, then `*.zsh` in this
   directory (everything except `config.zsh` itself; re-sourcing `env.zsh`
   here is idempotent)

After mise's hooks run (on every prompt and directory change), `config.zsh`
puts keystow's links and `~/.config/bin` back at the front of `PATH`, so
mise and Homebrew do not shadow them.

## Launchers

The commands [keystow](https://github.com/craftsamo/keystow) wraps, as
[`keystow/config.toml`](../keystow/config.toml) and each repository's
`keystow.toml` declare, start through its links, which come first in `PATH`
([`env.zsh`](./env.zsh)). keystow injects the secrets, then execs the next
command of that name: the launcher in `~/.config/bin`
([`bin/command-shim`](../bin/command-shim)). The launcher passes no secret
itself: it pins mise's directories, guards `opencode serve`, and execs the
real binary, found in `PATH` by skipping keystow's links and any link back
to the launcher itself. `pip` and `pip3` use the launcher only for the mise pin: keystow
does not wrap them.

- Calling `~/.config/bin/<cmd>` directly skips keystow. For a job with a
  custom `PATH`, put keystow's links first or call its link explicitly. Open
  a fresh shell if an old one predates the links. Values already in the
  environment pass through untouched.
- The mise pin sets the same directories `env.zsh` exports (see
  [Load order](#load-order)), from the account's home in the user database
  rather than `$HOME`, keeping inherited values. A caller that swaps `HOME`
  and forwards little more than `PATH` still lands on these launchers first.
- keystow takes the variant from `KEYSTOW_VARIANT` alone.
- OpenCode's shared background service is spawned by the first client and
  inherits its environment, so it sees the secrets that client was started
  with; restart it (`opencode service restart`) after changing one.
- `opencode serve` is the one launch a launcher refuses: it exits unless
  `OPENCODE_PASSWORD` or `OPENCODE_SERVER_PASSWORD` is set by then, inherited
  or passed by keystow, so the server never starts unauthenticated.

Wrapping another command takes an entry in
[`keystow/config.toml`](../keystow/config.toml), keystow's link for it, and a
link to the launcher for the pin:

```sh
# after adding [commands.deno] to keystow/config.toml
keystow link
ln -s command-shim ~/.config/bin/deno
```

`docker compose` starts through the `docker` link. In a service's
`environment`, require the variable so Compose stops if it is missing or
empty. Compose looks in its process environment (including what keystow
passed), then in the project's `.env` or a file chosen with `--env-file`.
A service's `env_file` is not a fallback for `environment`.

```yaml
environment:
  STRIPE_SECRET_KEY: "${STRIPE_SECRET_KEY:?Set STRIPE_SECRET_KEY}"
```

[`tests/command-shim-selftest.zsh`](./tests/command-shim-selftest.zsh) checks
the launcher with a stand-in for keystow and no keychain, in a clean
environment inside one temporary directory:
`zsh -f zsh/tests/command-shim-selftest.zsh`. It tests the launcher at
`~/.config/bin`, or the one `COMMAND_SHIM_UNDER_TEST` names.

## Files

| File                                                         | Purpose                                                                                                                        |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| `conf.d/cursor.zsh`                                          | keeps the bar cursor after TUIs (nvim, less, ...) reset it                                                                     |
| `conf.d/tide.zsh`                                            | colours for the fish-era tide prompt — inert under zsh, kept for reference                                                     |
| `conf.d/opencode-pair.zsh`                                   | `opencode pair` adds `--url` with this Mac's Tailscale Serve URL when a route exists; plain local links otherwise              |
| `functions/zsh_user_key_bindings.zsh`                        | emacs keymap, `Ctrl-F` fzf directory jump, `Ctrl-D` delete-char, `Ctrl-X Ctrl-X` menu (below)                                  |
| `functions/fzf_change_directory.zsh`                         | fzf picker over `~/.config`, the Workspaces root (every area's groups + grouped repos, from `ws-layout`), ghq repos, and `./*` |
| `functions/wslink.zsh`                                       | workspace repo links CLI + fzf wizard — see [wslink.md](./functions/wslink.md)                                                 |
| `tests/command-shim-selftest.zsh`                            | self-test for the `bin/command-shim` launcher; `zsh -f zsh/tests/command-shim-selftest.zsh`                                    |
| `tests/opencode-pair-selftest.zsh`                           | self-test for `opencode pair` (not auto-sourced); `zsh -f zsh/tests/opencode-pair-selftest.zsh`                                |
| `config-osx.zsh` / `config-linux.zsh` / `config-windows.zsh` | fish-era OS snippets; sourced on every OS, mostly commented out / inert                                                        |

`Ctrl-X Ctrl-X` opens a menu: Manage Secret runs `keystow` interactively,
Manage SymbolicLink runs `wslink`.

## Customisation

Add aliases to `config.zsh`, or drop a new `*.zsh` file into `conf.d/` — it is
picked up automatically on the next shell start.
