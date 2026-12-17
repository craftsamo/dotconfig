---
name: keychain-secrets
description: Use when handling secrets, API keys, tokens, credentials, environment variables, .env files, or "missing"/unset env vars on this machine — keystow passes secrets from the macOS Keychain to the commands it wraps. Covers which commands receive what (AI CLIs, and repository commands through keystow.toml), variants, why passed values are invisible to the parent shell, reading names with `keystow` and the older `secret` CLI, wrapping new tools, name collisions, and debugging a missing variable.
author: CraftSamo
license: MIT
---

<Goal>

Handle local development secrets safely. Secrets live in the macOS Keychain,
not in committed files, and keystow passes them as environment variables when a
wrapped command launches.

</Goal>

<Implementation>

Configuration: `~/.config/keystow/config.toml` (tracked as
`keystow/config.toml`). Launchers: `~/.config/bin/secret-shim`. The older
store's docs: `~/.config/zsh/functions/secret.md`.

Each `[commands.<name>]` entry wraps a command. `keystow link` (run by the
person) makes one link per entry in `~/.local/share/keystow/shims`;
`~/.config/zsh/env.zsh` puts that directory first on `PATH` (`config.zsh`
re-asserts it after mise's hooks). A wrapped command started by name starts
through its link. That is a launch: keystow passes the secrets as environment
variables and replaces itself with the next command of that name in `PATH`.

That next command is the launcher in `~/.config/bin`; the link target picks its
mode (read it with `ls -l ~/.config/bin`):

- `secret-shim-keystow` (the 18 wrapped commands): passes no secret itself; pins
  mise's directories, keeps the `opencode serve` guard (it needs
  `OPENCODE_PASSWORD` or `OPENCODE_SERVER_PASSWORD`, which keystow has passed by
  then), and execs the real command, skipping itself and keystow's links.
- `secret-shim-plain` (`pip`, `pip3`): no secrets, mise pin only; keystow does
  not wrap these.

Bridge: where `PATH` does not lead through keystow (a shell opened before the
switch, a job whose own `PATH` has `~/.config/bin` first), the
`secret-shim-keystow` launcher starts keystow's link itself, once, so the
command still receives its secrets.

Limitation: `~/.config/bin/<cmd>` called by absolute path, in an environment
where keystow's links are first on `PATH`, passes nothing. Call the command by
name, or through `~/.local/share/keystow/shims/<cmd>`.

Two stores exist side by side. keystow's store (in the macOS Keychain) is what
every launch reads. The older `secret` store is still read directly by Hermes'
web3 wallet and its RPC keys, and by the `secret` CLI; nothing that starts a
command reads it. A new or changed secret goes into keystow
(`keystow set <folder>/<NAME>`, stored by the person); only a wallet seed
phrase or key Hermes should see, and the `web3-rpc` keys, go into the `secret`
store until the wallet reads keystow.

</Implementation>

<WhoReceivesWhat>

| Commands | Receive |
| --- | --- |
| `opencode`, `claude`, `codex`, `copilot`, `grok`, `hermes` | their entry says `repository = false`: the items directly inside `global/`, plus `opencode/` for opencode and `hermes/` for hermes (a later folder wins over an earlier one); never a repository's declaration, never a variant |
| `node npm npx pnpm bun bunx yarn python python3 uv docker docker-compose` | empty entries: what the repository they run in declares in `keystow.toml` at its root, once the person has allowed that file with `keystow allow` (agents cannot run it; any change to the file needs it again) |

A `keystow.toml` that is not allowed is left out, and the launch says so on
stderr:

```text
keystow: <path>/keystow.toml is not allowed, so it is left out; run keystow allow to allow it
```

A repository with no `keystow.toml` receives nothing.

A declaration looks like `folders = ["acme/", "acme/web/"]`, optionally with
`[variants.prod]` holding `folders = ["acme/web/prod/"]`. Each item directly
inside a named folder becomes a variable named after the last part of its name
(`acme/web/API_KEY` becomes `API_KEY`); when two folders give one variable, the
later folder wins.

Only items whose exposure is `inject` reach a launch. An item whose exposure is
`explicit` (wallet keys and seed phrases, for example) never does, even when a
declaration names its folder; that is deliberate, not a bug to fix. The person
uses one with `keystow run VAR=item -- command`.

Precedence: a value already in the environment wins. Names that `.env` or
`.env.local` hold, in the repository's root or in the working directory, are
left out too (only the names are read, never values; other `.env.*` files and
sub-directories are not looked at). A launch inside a launch adds only what is
missing; a runtime that an AI CLI starts is the one exception
(NameCollisionRule).

Variants: `KEYSTOW_VARIANT=<name>` alone asks for a variant
(`KEYSTOW_VARIANT=dev pnpm test`); the launch that applies it prints
`keystow: variant <name>` on stderr, and launches inside it keep to it. With no variant,
nothing from a `[variants.*]` table is passed, so a prod value never leaves the
store unless asked for by name. A variant that no declaration in play has is
refused with exit status 125 (unless nothing is declared there at all); inside
a launch, asking for another variant is refused with 125. An AI CLI's own
folders have no variants, so one started with `KEYSTOW_VARIANT` set is refused
the same way. Set the variant on the command that needs it, inside the AI CLI
too, and do not export it in a shell: every wrapped command started there
whose declaration lacks the variant would stop. `SECRET_STAGE` is not read any
more; the launcher says so, once for a launch and for what that launch starts:

```text
secret-shim: SECRET_STAGE is not read any more; ask for the variant with KEYSTOW_VARIANT=<name>
```

Never set `KEYSTOW_VARIANT=prod` on your own initiative.

Every launcher mode also exports `MISE_DATA_DIR`, `MISE_CONFIG_DIR`,
`MISE_STATE_DIR` and `MISE_CACHE_DIR`, pinned to the account's real home
(inherited values win), so a wrapped command launched under a swapped `HOME`
still uses the real mise installs. Seeing these in a child's environment is
expected.

</WhoReceivesWhat>

<ShellExpansionRule>

Passing delivers variables into the launched process's environment. It does
not populate the parent shell.

- Works: `node app.js` reading `process.env.DATABASE_URL`.
- Works: `python -c 'import os; print(os.environ["X"])'`.
- Fails: `some-cmd --token=$API_KEY` typed at the shell, because the parent
  shell expands `$API_KEY` before the command runs.
- Fails: a generated `deploy.sh` containing `curl -H "Authorization: Bearer
  $TOKEN"` run via `bash deploy.sh`, because `bash` is not wrapped and `$TOKEN`
  is expanded by a shell without that variable.

Rule: reference secrets by name and read them at runtime inside a wrapped
program. Write programs that read `process.env` or `os.environ`. If a shell
script is unavoidable, run its secret-dependent steps through a wrapped
launcher such as a `node` or `python` entry, or an `npm` script, not bare
`bash`/`sh`.

</ShellExpansionRule>

<AgentProcessEnvironment>

Every AI CLI here (opencode, claude, codex, copilot, grok, hermes) launches
through keystow, so your own process environment contains `global/` plus its
own folder only, for example `MCP_GITHUB_TOKEN` or `TAVILY_API_KEY`. It never
contains a repository's secrets; those appear only inside a wrapped child
process. Do not echo, log, or commit any `global/` value visible to you.

An AI CLI (and OpenCode's background service) keeps the environment it was
started with: after a secret changes, it must be restarted to see the new
value.

</AgentProcessEnvironment>

<UnwrappedLaunchers>

`cargo`, `go`, `make`, `pytest`, `ruby`, `rails`, `php`, `deno`, `dotnet`,
`bundle`, `psql`, bare scripts, and compiled binaries receive nothing.

Options:

1. Run the work through a wrapped command: `npm run <script>`,
   `python -m pytest`, `uv run ...`.
2. Ask the person to load the repository's variables for one command:

   ```sh
   ( eval "$(keystow export)" && pytest )
   ```

   `keystow export` prints values, so it is blocked for agents and is the
   person's to run. The subshell keeps the values out of later commands.
3. Ask the person to wrap the tool for good (see WrappingTools).

</UnwrappedLaunchers>

<KeystowCli>

Safe for agents, auto-approved in OpenCode:

```sh
keystow ls                # names, one per line
keystow ls acme/web/      # a folder and its sub-folders
keystow ls --json         # names with type, exposure and fields, no values
keystow show NAME         # one item's fields, never its value
keystow check             # missing references, expired or unreadable items;
                          # names the store and whether it is unlocked
keystow help [command]
keystow --version
```

Blocked for agents: `get`, `export`, `run`, `backup`, `rekey`, `rm`, `import`,
`restore`, `allow`. Other writes (`set`, `edit`, `mv`, `link`) ask the person
each time.

Names are paths: the tool folders `global/`, `opencode/`, `hermes/`; a
repository's folder is named as GitHub names the repository,
`<owner>/<repository>/`, with `<owner>/` for what several repositories of one
owner share and `<owner>/<repository>/<variant>/` for a variant.

</KeystowCli>

<SecretCli>

`secret` reads the older store. Hermes' web3 wallet still reads that store
directly; a launch does not. It is available via the `~/.config/bin/secret` launcher, which
loads the function for non-interactive shells; it is not a `secret-shim`
symlink and passes nothing.

```sh
secret ls                 # one "[scope/]NAME[@stage]" token per item, no values
secret ls --long          # grouped by layer, with kind, env, meta and comment
secret ls --long --wide   # nothing cut to the terminal width (piped output never is)
secret ls --all           # every project, tokens prefixed with the project
secret ls --json          # for scripts: a JSON array of fields, no values (never parse --long)
secret show NAME          # one item's metadata, no value
secret show api/DB@prod   # a token from `ls` names that exact layer
secret projects           # project names
```

`ls` prints every layer of a project as a token, `[scope/]NAME[@stage]`, and
`show`, `get`, `update` and `rm` accept that token in place of a NAME: pass it
through as printed instead of translating it into `--scope` / `--stage` flags.
A bare NAME reads DWIM (the most specific layer that holds it). Running
`secret` with no arguments opens an fzf wizard that needs a terminal: never
start it from an agent; use the subcommands.

The safety model has three tiers: `ls`, `show`, `projects`, `help`, `keychain
ls`, and `keychain master status` are read-only and safe to run; `get`, `env`,
and `set` touch values and should be confirmed with the user first; `rm`,
`del`, `export`, `import`, and `keychain rm` / `master set|rotate|forget|
reveal` are destructive or exfiltrating — never run them unprompted. opencode
enforces these tiers as permission rules; other CLIs rely on you to honor
them.

Adding a secret writes to the Keychain. A launch secret goes into keystow: ask
the user to run `keystow set <folder>/<NAME>` interactively (`--replace` for a
new value of an existing item); that keeps the value out of argv and the
transcript. Only a wallet seed phrase or key Hermes should see, and the
`web3-rpc` keys, go into the older store with `secret set NAME -p <project>`
(add `-S` for this repository's scope, or `--scope NAME` for a named one).
`.env` files are gitignored.

An item stored with `--no-env` (`no` in the ENV column of `secret ls --long`,
type code `envn` in Keychain Access) is never emitted by `secret env`; only
`get` reads it. That is deliberate — a wallet seed phrase, say — so a "missing"
variable that shows `ENV no` is not a bug to fix: never lift it with `update
--env` unless the user asks. `secret migrate` only moves a pre-type `env=no`
marker into the type code; it is a one-off the user runs, not something to run
unprompted.

Items may carry structured fields (`--meta KEY=VALUE`: `url=`, `account=`,
`purpose=`, `from=` and `index=` for a key derived from a mnemonic, `path=` for
a derivation path). `secret show NAME` lists them and `secret ls --meta
KEY[=VALUE]` filters by them — both read-only — so check there before asking
the user what a key is for or where it was issued. `update --meta KEY=VALUE`
sets one field and `--meta KEY=` removes one, leaving the others; it rewrites
the item, so confirm with the user like any `set`.

</SecretCli>

<WrappingTools>

Wrapping a tool is the person's change: it edits tracked configuration and runs
`keystow link`.

- Add `[commands.<name>]` to `keystow/config.toml`: empty to take the
  repository's declaration, or `repository = false` with `folders = [...]` for
  a tool that stands outside repositories.
- Run `keystow link`.
- When the command should also get the mise pin, add
  `ln -s secret-shim-keystow ~/.config/bin/<command>`.

</WrappingTools>

<NameCollisionRule>

An AI CLI stands outside repositories: keystow records the names it passed to
it in `KEYSTOW_PASSED`. A runtime the AI CLI starts inside a repository is
treated as an outermost launch there: where the repository's declaration maps
a name the AI CLI was passed, the repository's value takes its place; a name
the repository does not map keeps the AI CLI's value; and `KEYSTOW_VARIANT` is
honoured. So a child `node`/`npm` sees what a person would see in a fresh shell
of that repository. A name exported by hand (not in `KEYSTOW_PASSED`) still
wins over both.

</NameCollisionRule>

<Debugging>

1. `which -a <cmd>`: is `~/.local/share/keystow/shims/<cmd>` first, then
   `~/.config/bin/<cmd>`? A missing link means the person runs `keystow link`.
2. Is the command wrapped at all (`[commands.<name>]` in
   `~/.config/keystow/config.toml`)?
3. In a repository: is there a `keystow.toml` at the root, and did the launch
   print that it is not allowed? Does it name the folder that holds the item
   (`keystow ls <folder>/`)?
4. Is the item's exposure `inject` (`keystow ls --json`)? An `explicit` item is
   not passed on purpose.
5. Is the name already in the environment, or named in `.env` / `.env.local` at
   the repository's root or the working directory? Then it is left out.
6. Is the item under a variant's folder while `KEYSTOW_VARIANT` is unset or
   names another variant? Is the caller still setting `SECRET_STAGE`?
7. Does the item exist in keystow, in a folder the command receives
   (`keystow ls <folder>/`, `keystow show <name>`)? If not, ask the person to
   store it with `keystow set`.
8. Was the AI CLI (or OpenCode's service) started before the secret changed? It
   keeps its old environment until restarted.
9. `keystow check` for a store that cannot be read.

</Debugging>

<References>

- `~/.config/keystow/config.toml`: the wrapped commands and what each receives
- `keystow help`: the tool's own reference
- `~/.config/bin/secret-shim`: the launchers
- `~/.config/zsh/tests/secret-shim-keystow-selftest.zsh`: the launchers'
  behavior spec
- `~/.config/zsh/functions/secret.md`: the older store's CLI and mechanism

</References>
