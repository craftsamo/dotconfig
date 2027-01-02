import { afterEach, beforeEach } from "bun:test"
import { spawnSync } from "node:child_process"
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  realpathSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"

// What the plugin's tests share: a home of its own with copies in it, this
// worktree's git settings and plugin linked there as the installer links them,
// and a stand-in for the sandbox launcher.
export const REPOSITORY = join(import.meta.dir, "../../..")
export const PLUGIN = import.meta.dir
export const FOLDERS = ["~/Worktrees/engineer"]
const ENVIRONMENT = [
  "HOME",
  "TMPDIR",
  "XDG_CONFIG_HOME",
  "XDG_DATA_HOME",
  "XDG_STATE_HOME",
  "XDG_CACHE_HOME",
]

export function write(file: string, content: string, mode?: number) {
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, content, { mode })
}

export function link(target: string, path: string) {
  mkdirSync(dirname(path), { recursive: true })
  symlinkSync(target, path)
}

export type World = ReturnType<typeof makeWorld>

export function makeWorld() {
  // Not named as the plugin's private folder is, which a rule of a test names.
  const base = realpathSync(mkdtempSync(join(tmpdir(), "copies-world-")))
  const home = join(base, "home")
  const copies = join(home, "Worktrees/engineer")
  const copy = join(copies, "o/r/b")
  const scratch = join(base, "scratch")
  const inside = join(base, "sandbox-home")
  const launcher = join(
    home,
    ".hermes/profiles/engineer/plugin-data/repo-shell/bash",
  )
  const log = join(base, "launches")
  const claude = join(base, "claude")
  const asked = join(base, "claude-asked")
  const env = {
    HOME: home,
    TMPDIR: join(base, "tmp"),
    XDG_CONFIG_HOME: join(home, ".config"),
    XDG_DATA_HOME: join(home, ".local/share"),
    XDG_STATE_HOME: join(home, ".local/state"),
    XDG_CACHE_HOME: join(home, ".cache"),
    OPENCODE_CLAUDE_PATH: claude,
  }
  for (const folder of [env.TMPDIR, scratch, env.XDG_CONFIG_HOME, asked])
    mkdirSync(folder, { recursive: true })

  /** Git as a person who has none of the settings of this setup. */
  const git = (folder: string, ...args: string[]) => {
    const run = spawnSync("/usr/bin/git", ["-C", folder, ...args], {
      env: {
        PATH: "/usr/bin:/bin",
        HOME: inside,
        XDG_CONFIG_HOME: join(inside, ".config"),
        TMPDIR: env.TMPDIR,
      },
      encoding: "utf8",
    })
    if (run.status !== 0)
      throw new Error(`git ${args.join(" ")}: ${run.stderr}`)
    return run.stdout
  }

  write(
    join(inside, ".gitconfig"),
    "[user]\n\tname = Engineer\n\temail = engineer@example.com\n[init]\n\tdefaultBranch = main\n",
  )
  link(join(REPOSITORY, "git"), join(env.XDG_CONFIG_HOME, "git"))
  link(
    join(REPOSITORY, "opencode/lib"),
    join(env.XDG_CONFIG_HOME, "opencode/lib"),
  )
  link(join(PLUGIN, "opencode.jsonc"), join(copies, "opencode.jsonc"))

  /** A copy of a repository of one commit, cloned as the gate clones it. */
  const clone = (folder: string) => {
    const origin = join(base, "origin.git")
    if (!existsSync(origin)) {
      const seed = join(base, "seed")
      mkdirSync(seed)
      git(seed, "init", "-q", "-b", "main")
      write(join(seed, "README.md"), "readme\n")
      git(seed, "add", "-A")
      git(seed, "commit", "-qm", "first")
      git(base, "clone", "-q", "--bare", seed, origin)
    }
    mkdirSync(dirname(folder), { recursive: true })
    git(base, "clone", "-q", origin, folder)
    return folder
  }
  clone(copy)

  const profile = [
    "(version 1)",
    "(allow default)",
    "(deny network*)",
    "(deny file-write*)",
    `(allow file-write* (subpath (param "COPY")) (subpath "${scratch}") (literal "/dev/null"))`,
    `(deny file-write* (literal (param "CONFIG")))`,
    `(deny file-read* (subpath "${home}/.ssh"))`,
    // The real launcher closes the home folder itself, and what the person's
    // programs keep there, too.
    `(deny file-read-data (literal "${home}"))`,
    `(deny file-read* (subpath "${home}/.agents") (subpath "${env.XDG_DATA_HOME}") (subpath "${env.TMPDIR}"))`,
  ].join(" ")
  // OpenCode's provider for Claude asks the program one thing first, and tells it
  // the instructions with that.
  write(
    claude,
    `#!/bin/bash
IFS= read -r line
printf '%s' "$line" >'${asked}/'$$.part && mv '${asked}/'$$.part '${asked}/'$$.json
exit 1
`,
    0o755,
  )
  const install = () =>
    write(
      launcher,
      `#!/bin/bash
printf '%q: %q\\n' "$PWD" "$2" >>'${log}'
at=$(pwd -P)
case $at/ in
  '${copies}'/*/*/*/*) ;;
  *) echo "stand-in: $at is in no copy" >&2; exit 126 ;;
esac
IFS=/ read -r owner repository branch _ <<<"\${at#'${copies}'/}"
copy='${copies}'/$owner/$repository/$branch
export IN_SANDBOX=1 TMPDIR='${scratch}' HOME='${inside}' XDG_CONFIG_HOME='${inside}/.config'
exec /usr/bin/sandbox-exec -D COPY="$copy" -D CONFIG="$copy/.git/config" -p '${profile}' /bin/bash "$@"
`,
      0o755,
    )
  install()

  return {
    base,
    home,
    copies,
    copy,
    scratch,
    launcher,
    env,
    git,
    clone,
    install,
    uninstall: () => rmSync(launcher),
    /** One line for each start of the stand-in. */
    launches: () =>
      existsSync(log)
        ? readFileSync(log, "utf8").split("\n").filter(Boolean)
        : [],
    /** The instructions each start of Claude for a session was given. */
    toldClaude: () =>
      readdirSync(asked)
        .filter((name) => name.endsWith(".json"))
        .flatMap((name): string[] => {
          const { request } = JSON.parse(readFileSync(join(asked, name), "utf8"))
          return request.appendSystemPrompt ? [request.appendSystemPrompt] : []
        }),
    remove: () => rmSync(base, { recursive: true, force: true }),
  }
}

/** Gives each test a world of its own, and points this process's home at it. */
export function useWorld(): () => World {
  let world: World
  let kept: [string, string | undefined][] = []
  beforeEach(() => {
    world = makeWorld()
    kept = ENVIRONMENT.map((name) => [name, process.env[name]])
    Object.assign(process.env, world.env)
  })
  afterEach(() => {
    for (const [name, value] of kept)
      if (value === undefined) delete process.env[name]
      else process.env[name] = value
    world.remove()
  })
  return () => world
}
