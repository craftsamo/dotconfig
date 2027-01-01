import { spawn } from "node:child_process"
import { readFileSync, realpathSync } from "node:fs"
import { constants, homedir } from "node:os"
import {
  basename,
  dirname,
  isAbsolute,
  join,
  relative,
  resolve,
  sep,
} from "node:path"

/** The settings of the copies, at the top of the folder they lie in. */
const SETTINGS_FILE = "opencode.jsonc"
/** How far below that folder a copy lies: `<owner>/<repository>/<branch>`. */
const DEPTH = 3
const TIMEOUT_MS = 30_000
const OUTPUT_LIMIT = 1024 * 1024
const ERROR_LIMIT = 16 * 1024
const SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
const INHERITED = ["HOME", "USER", "LOGNAME", "TMPDIR"]
/** The `$0` of a script run through a copy's shell. */
const SCRIPT_NAME = "agent-copies"

/** Why nothing works in a copy, and what to do about it. */
export class Unready extends Error {}

export type RunOptions = {
  signal?: AbortSignal
  /** Bytes of standard output that are kept. */
  limit?: number
  timeout?: number
  /** What the script reads on its standard input. */
  input?: Buffer
}

export type Run = {
  code: number
  stdout: Buffer
  stderr: Buffer
  /** Standard output went past the limit. */
  cut: boolean
}

/** The home folder, as `HOME` says it now: Bun's `homedir` is fixed at start. */
export const home = (): string => process.env.HOME || homedir()

const expandHome = (path: string): string =>
  path === "~" || path.startsWith("~/") ? join(home(), path.slice(2)) : path

export const within = (path: string, folder: string): boolean =>
  path === folder ||
  path.startsWith(folder.endsWith(sep) ? folder : `${folder}${sep}`)

/**
 * A path by the names on disk: links resolved as far as it exists, the rest as
 * written.
 */
export function onDisk(path: string): string {
  try {
    return realpathSync.native(path)
  } catch {
    const parent = dirname(path)
    return parent === path ? path : join(onDisk(parent), basename(path))
  }
}

/** The first bytes of a stream, up to a limit. */
class Kept {
  readonly #chunks: Buffer[] = []
  #left: number
  cut = false

  constructor(limit: number) {
    this.#left = limit
  }

  add(chunk: Buffer): void {
    this.cut ||= chunk.length > this.#left
    if (this.#left > 0) this.#chunks.push(chunk.subarray(0, this.#left))
    this.#left -= chunk.length
  }

  bytes(): Buffer {
    return Buffer.concat(this.#chunks)
  }
}

/** One agent's copy of a repository, and the shell that reaches its sandbox. */
export class Copy {
  #ready?: Promise<{ scratch: string }>

  /** The copy a Location is, or undefined for a folder that is none. */
  static at(directory: string, folders: readonly string[]): Copy | undefined {
    const folder = onDisk(resolve(directory))
    for (const named of folders) {
      const copies = onDisk(resolve(expandHome(named)))
      if (folder !== copies && within(folder, copies))
        return new Copy(folder, copies, resolve(directory))
    }
    return undefined
  }

  private constructor(
    readonly folder: string,
    /** The folder the copies lie in, whose settings no command can write. */
    readonly copies: string,
    private readonly location: string,
  ) {}

  /** The file a path names, as OpenCode takes it, by the text alone. */
  path(given: string): string {
    return resolve(this.folder, expandHome(given))
  }

  /** What the rules of a session call a file: relative inside the copy. */
  resource(path: string): string {
    const base = [this.location, this.folder].find((at) => within(path, at))
    return base ? relative(base, path) || "." : path
  }

  /**
   * Holds everything that must be true before anything works here. Only success
   * is remembered: a copy may be made anew while its Location stays open.
   */
  ready(): Promise<{ scratch: string }> {
    this.#ready ??= this.#check().catch((error: unknown) => {
      this.#ready = undefined
      throw error
    })
    return this.#ready
  }

  /** The shell of the settings, or undefined where they name none. */
  shell(): string | undefined {
    try {
      const { shell } = this.#settings()
      return typeof shell === "string" && isAbsolute(shell) ? shell : undefined
    } catch {
      return undefined
    }
  }

  /** Runs a script through the copy's shell, in the copy. */
  async run(
    script: string,
    args: readonly string[] = [],
    {
      signal,
      limit = OUTPUT_LIMIT,
      timeout = TIMEOUT_MS,
      input,
    }: RunOptions = {},
  ): Promise<Run> {
    const shell = this.shell()
    if (!shell) throw new Unready(this.#unset("an absolute shell"))
    signal?.throwIfAborted()
    const child = spawn(shell, ["-c", script, SCRIPT_NAME, ...args], {
      cwd: this.folder,
      env: Object.fromEntries([
        ...INHERITED.flatMap((name) => {
          const value = process.env[name]
          return value === undefined ? [] : [[name, value]]
        }),
        ["PATH", SYSTEM_PATH],
      ]),
      detached: true,
      stdio: ["pipe", "pipe", "pipe"],
    })
    // A script that ends before it has read everything tells that by its status.
    child.stdin.on("error", () => {})
    child.stdin.end(input)
    const stdout = new Kept(limit)
    const stderr = new Kept(ERROR_LIMIT)
    child.stdout.on("data", (chunk: Buffer) => stdout.add(chunk))
    child.stderr.on("data", (chunk: Buffer) => stderr.add(chunk))
    const stop = () => {
      try {
        if (child.pid) process.kill(-child.pid, "SIGKILL")
      } catch {
        // The group has ended by itself.
      }
      // What left the group may still hold the pipes open.
      child.stdout.destroy()
      child.stderr.destroy()
    }
    const timer = setTimeout(stop, timeout)
    signal?.addEventListener("abort", stop, { once: true })
    try {
      const code = await new Promise<number>((done, failed) => {
        child.on("error", failed)
        child.on("close", (status, killedBy) =>
          done(status ?? 128 + (killedBy ? constants.signals[killedBy] : 0)),
        )
      })
      return {
        code,
        stdout: stdout.bytes(),
        stderr: stderr.bytes(),
        cut: stdout.cut,
      }
    } finally {
      clearTimeout(timer)
      signal?.removeEventListener("abort", stop)
    }
  }

  #unset(what: string): string {
    return `${join(this.copies, SETTINGS_FILE)} does not set ${what}: nothing runs here until it does. Run dotconfig's install.sh, which links that file.`
  }

  #settings(): Record<string, unknown> {
    const file = join(this.copies, SETTINGS_FILE)
    let read: unknown
    try {
      read = Bun.JSONC.parse(
        readFileSync(file, "utf8").replace(
          /\{env:([^}]+)\}/g,
          (_, name: string) => process.env[name] ?? "",
        ),
      )
    } catch (error) {
      throw new Unready(
        `${file} cannot be read (${error instanceof Error ? error.message : error}): nothing runs here until it can. Run dotconfig's install.sh, which links it.`,
      )
    }
    if (typeof read !== "object" || read === null)
      throw new Unready(this.#unset("anything"))
    return read as Record<string, unknown>
  }

  async #check(): Promise<{ scratch: string }> {
    if (relative(this.copies, this.folder).split(sep).length !== DEPTH)
      throw new Unready(
        `${this.folder} is not a copy of a repository: open the session in ${this.copies}/<owner>/<repository>/<branch>.`,
      )
    const settings = this.#settings()
    if (settings.snapshots !== false)
      throw new Unready(this.#unset(`"snapshots": false`))
    if (settings.formatter !== false)
      throw new Unready(this.#unset(`"formatter": false`))
    const asked = await this.run('printf %s "$TMPDIR"').catch(
      (error: Error) => {
        if (error instanceof Unready) throw error
        throw new Unready(
          `The shell of the copies cannot be started in ${this.folder} (${error.message}).`,
        )
      },
    )
    if (asked.code !== 0)
      throw new Unready(
        asked.stderr.toString().trim() ||
          `The shell of the copies ended with status ${asked.code} in ${this.folder}.`,
      )
    const scratch = asked.stdout.toString()
    if (!isAbsolute(scratch))
      throw new Unready(
        `The sandbox of ${this.folder} names no scratch folder in $TMPDIR.`,
      )
    return { scratch: onDisk(resolve(scratch)) }
  }
}
