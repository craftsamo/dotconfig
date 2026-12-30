# tmux

XDG native: tmux (>= 3.1) reads `~/.config/tmux/tmux.conf` directly — no
symlink or setup step needed.

## Files

| File              | Purpose                                                          |
| ----------------- | ---------------------------------------------------------------- |
| `tmux.conf`       | core options and key bindings; sources the files below           |
| `statusline.conf` | status bar and pane colours — Neon Dark palette, matches Ghostty |
| `utility.conf`    | popup helpers: lazygit, keystow, opencode, and hermes            |
| `macos.conf`      | Darwin only: clipboard (reattach-to-user-namespace), undercurl   |

## Behaviour

- Prefix is `C-t` (`C-b` is unbound)
- vi copy-mode, bar cursor, 24-bit colour + undercurl, focus events,
  64k scrollback, 10ms escape time
- Mouse is on: wheel scroll (enters copy-mode), pane select, and resize by drag
- Inactive panes are slightly dimmed; the active pane border is neon green

## Key bindings

| Binding                  | Action                                                                                                        |
| ------------------------ | ------------------------------------------------------------------------------------------------------------- |
| `prefix r`               | reload `tmux.conf`                                                                                            |
| `prefix h/j/k/l`         | switch pane (repeatable)                                                                                      |
| `prefix C-h/C-j/C-k/C-l` | resize pane by 5 cells (repeatable)                                                                           |
| `Ctrl-Shift-Left/Right`  | move the current window left / right (no prefix)                                                              |
| `prefix e`               | kill every pane except the current one                                                                        |
| `prefix f`               | open the pane's directory in Finder                                                                           |
| `prefix g`               | lazygit popup (80% x 80%)                                                                                     |
| `prefix K` (Shift+k)     | keystow popup — its interactive UI for managing secrets, in one detached session shared by every directory    |
| `prefix o`               | opencode popup — one detached TUI session per directory, connected to OpenCode's shared background service    |
| `prefix O` (Shift+o)     | reload OpenCode configuration for every loaded project after confirmation                                     |
| `prefix H` (Shift+h)     | hermes popup (modern TUI) — one detached session per directory, launched with `hermes --tui`, through keystow |

## OpenCode

OpenCode 2 runs one shared background service per user (`127.0.0.1:49374`).
The first `opencode` client starts it, it survives closing every TUI, and
every directory's TUI talks to it. `prefix o` only keeps one detached tmux
session per directory running `opencode <path>` through keystow's link;
there is no server of its own to start. Existing directory sessions are not
replaced while they are running. `prefix o`, `prefix O` and `prefix H` start
`opencode` and `hermes` by the path of keystow's links
(`~/.local/share/keystow/shims`, keystow's default data directory), so they
need `keystow link` to have run.

The service inherits the environment of the client that started it, so its
secrets are the ones keystow passed at that moment. After changing a secret,
restart it with `opencode service restart`, which also starts through keystow.

`prefix O` runs `opencode reload`: the service rebuilds configuration for
every project it has loaded, not just the pane's. Pending permission prompts
and questions are cancelled; running sessions pick up the new configuration at
their next step. Configuration and plugin files are also watched and reloaded
on change, so `prefix O` is mostly for changes outside those files.

Web and mobile access, the service's password and Tailscale Serve:
[`opencode/README.md`](../opencode/README.md#web-access). Hermes is reached
from a phone through the gateway's Webapp, not from tmux:
[`hermes/docs/ops/mobile.md`](../hermes/docs/ops/mobile.md).
