// The private folder: where OpenCode's own file tools work on what the sandbox
// handed out, outside what a command can reach.
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  realpathSync,
  rmSync,
  statSync,
  utimesSync,
  writeFileSync,
} from "node:fs"
import { tmpdir } from "node:os"
import { dirname, join } from "node:path"
import { type Copy, within } from "./copy"
import { renaming, type Stand } from "./names"
import { fetchPath, type Found, removeFile, storeFile } from "./transfer"

/** How the private folder's name begins, by which a session's rules name it. */
const PREFIX = "agent-copies-"

type Held = Stand & { found: Found }

const message = (error: unknown): string => {
  // A refusal by the rules lies inside the tool's own error.
  const inner = (error as { error?: { _tag?: string; message?: string } })?.error
  if (inner?._tag?.startsWith("Permission.") && inner.message)
    return inner.message
  return error instanceof Error ? error.message : String(error)
}

// A file of the private folder: missing where the call removed it or made none,
// and `written` where the call wrote it, with whatever bytes.
const fileAt = (path: string) => {
  try {
    const stat = statSync(path)
    return stat.isFile() ? { written: stat.mtimeMs !== 0 } : undefined
  } catch {
    return undefined
  }
}

// A folder becomes one of empty entries of the same names.
const lay = (at: string, found: Found) => {
  mkdirSync(dirname(at), { recursive: true })
  if (found.type === "file") {
    writeFileSync(at, found.bytes)
    // A time no write leaves.
    utimesSync(at, 0, 0)
  }
  if (found.type !== "folder") return
  mkdirSync(at)
  for (const line of found.entries) {
    const folder = line.endsWith("/")
    const name = folder ? line.slice(0, -1) : line
    if (["", ".", ".."].includes(name) || name.includes("/")) continue
    if (folder) mkdirSync(join(at, name), { recursive: true })
    else writeFileSync(join(at, name), "")
  }
}

// Names that a volume without case, as macOS has by default, holds as one file.
const folded = (path: string) => path.normalize("NFC").toLowerCase()

export class Mirror {
  readonly #folders = new Set<string>()
  #turn: Promise<unknown> = Promise.resolve()

  constructor(private readonly copy: Copy) {}

  /** Whether a path lies in the private folder of a running call. */
  holds(path: string): boolean {
    return [...this.#folders].some(
      (folder) => path !== folder && within(path, folder),
    )
  }

  /** Lets `call` read what a path names, through a file of the private folder. */
  read<Result>(
    given: string,
    signal: AbortSignal,
    call: (at: string) => Promise<Result>,
  ): Promise<Result> {
    return this.#through([given], signal, (at) => call(at(given)), false)
  }

  /**
   * Lets `call` change files in the private folder, and writes what changed back
   * through the sandbox. Such calls run one after another, so that none works on
   * what another is about to replace.
   */
  change<Result>(
    given: readonly string[],
    signal: AbortSignal,
    call: (at: (given: string) => string) => Promise<Result>,
  ): Promise<Result> {
    const run = this.#turn.then(() => this.#through(given, signal, call, true))
    this.#turn = run.catch(() => {})
    return run
  }

  async #through<Result>(
    given: readonly string[],
    signal: AbortSignal,
    call: (at: (given: string) => string) => Promise<Result>,
    store: boolean,
  ): Promise<Result> {
    signal.throwIfAborted()
    const folder = realpathSync(
      mkdtempSync(join(process.env.TMPDIR || tmpdir(), PREFIX)),
    )
    this.#folders.add(folder)
    try {
      const held = await this.#fetch(folder, given, signal)
      const renamed = renaming(held)
      const at = (name: string) => {
        const path = this.copy.path(name)
        return held.find((file) => file.path === path)!.at
      }
      const result = await call(at).catch((error: unknown) => {
        throw new Error(renamed(message(error)))
      })
      if (store) await this.#putBack(held, signal)
      return renamed(result)
    } finally {
      this.#folders.delete(folder)
      rmSync(folder, { recursive: true, force: true })
    }
  }

  // One file of the private folder for each file that is named, however often.
  async #fetch(
    folder: string,
    given: readonly string[],
    signal: AbortSignal,
  ): Promise<Held[]> {
    const named = new Map<string, string>()
    for (const name of given) {
      const path = this.copy.path(name)
      if (!named.has(path)) named.set(path, name)
    }
    // Every fetch ends before the folder may be removed.
    const fetched = await Promise.allSettled(
      [...named].map(async ([path, name], index): Promise<Held> => {
        const found = await fetchPath(this.copy, path, name, signal)
        const at = join(folder, String(index), found.name)
        lay(at, found)
        return { at, given: name, path, found }
      }),
    )
    return fetched.map((one) => {
      if (one.status === "rejected") throw one.reason
      return one.value
    })
  }

  // Writes come before removals, so that a refused move leaves its source.
  async #putBack(held: readonly Held[], signal: AbortSignal): Promise<void> {
    const files = held.filter(({ found }) => found.type !== "folder")
    const writes = files.filter(({ at }) => fileAt(at)?.written)
    const removals = files.filter(
      ({ at, found }) => found.type === "file" && !fileAt(at),
    )
    // A write is not stopped once begun: it would leave half a file.
    signal.throwIfAborted()
    const done: string[] = []
    const step = (name: string, verb: string, refused: string | undefined) => {
      if (refused !== undefined)
        throw new Error(
          `${name} cannot be ${verb} here: ${refused}${done.length ? `. Written before it: ${done.join(", ")}` : ""}`,
        )
      done.push(name)
    }
    for (const file of writes) {
      // A move that changes the case alone names one file twice: removing the
      // old name afterwards would remove what was written.
      const twin = removals.findIndex(
        (other) => folded(other.path) === folded(file.path),
      )
      const [old] = twin < 0 ? [] : removals.splice(twin, 1)
      const bytes = readFileSync(file.at)
      step(
        file.given,
        "written",
        await storeFile(this.copy, file, bytes, old),
      )
    }
    for (const file of removals)
      step(file.given, "removed", await removeFile(this.copy, file))
  }
}
