// The instructions in the folders of a copy, as the sandbox reads them: below
// the top, where OpenCode's `read` no longer finds them since it reads in the
// private folder, and at the top, in the place of what OpenCode read there.
import { lstatSync } from "node:fs"
import { dirname, join } from "node:path"
import { type Copy, within } from "./copy"

/** In the order OpenCode prefers them. */
export const NAMES = ["AGENTS.md", "CLAUDE.md"]
/** The size past which OpenCode takes a file for no instructions. */
export const MAX_BYTES = 512 * 1024
const OUTPUT_LIMIT = 8 * 1024 * 1024

// Of each folder, the first that can be read: its folder, its path and its text,
// each ended by a NUL.
const FIND = `for folder; do
  for name in ${NAMES.join(" ")}; do
    file=$folder/$name
    [ -f "$file" ] && /usr/bin/head -c 1 "$file" >/dev/null 2>&1 || continue
    [ "$(/usr/bin/head -c ${MAX_BYTES + 1} "$file" | /usr/bin/wc -c)" -le ${MAX_BYTES} ] || continue
    printf '%s\\0' "$folder" "$file"
    /usr/bin/head -c ${MAX_BYTES} "$file" | /usr/bin/base64
    printf '\\0'
    break
  done
done`

type Found = { folder: string; file: string; text: string }

/** How OpenCode begins the section of a file of instructions. */
export const header = (file: string): string => `Instructions from: ${file}\n`

// What changes with a file, or with the link in its place.
const state = (path: string) => {
  try {
    const { mode, ino, size, mtimeNs, ctimeNs } = lstatSync(path, {
      bigint: true,
    })
    return [mode, ino, size, mtimeNs, ctimeNs].join(":")
  } catch {
    return "-"
  }
}

export class Instructions {
  /** The folders each session was given the instructions of. */
  readonly #told = new Map<string, Set<string>>()
  #top?: { state: string; text: Promise<string> }

  constructor(private readonly copy: Copy) {}

  /**
   * The section of the instructions at the copy's top, or nothing where the
   * sandbox reads none. It is read again once `lstat` says something else of
   * one of the names: a start for every step would be too many, and a stale
   * text is still one the sandbox read.
   */
  top(): Promise<string> {
    const now = NAMES.map((name) => state(join(this.copy.folder, name))).join()
    if (this.#top?.state !== now) {
      const text = this.#readTop().catch(() => {
        this.#top = undefined
        return ""
      })
      this.#top = { state: now, text }
    }
    return this.#top.text
  }

  /** A compaction takes what a session was told out of its context. */
  forget(sessionID: string): void {
    this.#told.delete(sessionID)
  }

  /**
   * Looks for what a read of `path` brings with it. The answer is the text to
   * add, and is called once the read has succeeded. Nothing here fails.
   */
  async beside(
    sessionID: string,
    path: string,
    signal: AbortSignal,
  ): Promise<() => string> {
    const told = this.#told.get(sessionID)
    const folders: string[] = []
    // The copy's top is in the system prompt.
    for (
      let at = path;
      at !== this.copy.folder && within(at, this.copy.folder);
      at = dirname(at)
    )
      // A read of the first of the names stands for its folder's.
      if (!told?.has(at) && join(at, NAMES[0]) !== path) folders.push(at)
    const found = await this.#find(folders, signal).catch(() => [])
    return () => {
      const known = this.#told.get(sessionID) ?? new Set<string>()
      this.#told.set(sessionID, known)
      return found
        .filter(({ folder, file }) => file !== path && !known.has(folder))
        .map(({ folder, file, text }) => {
          known.add(folder)
          return `${header(file)}${text}`
        })
        .join("\n\n")
    }
  }

  async #readTop(): Promise<string> {
    await this.copy.ready()
    const [found] = await this.#find([this.copy.folder])
    return found ? `${header(found.file)}${found.text}` : ""
  }

  /** Rejects where the script did not run. */
  async #find(
    folders: readonly string[],
    signal?: AbortSignal,
  ): Promise<Found[]> {
    if (folders.length === 0) return []
    const { code, stdout, stderr } = await this.copy.run(FIND, folders, {
      signal,
      limit: OUTPUT_LIMIT,
    })
    if (code !== 0) throw new Error(stderr.toString())
    // What was cut off has no NUL after it, and is left.
    const fields = stdout.toString().split("\0").slice(0, -1)
    const found: Found[] = []
    for (let at = 0; at + 2 < fields.length; at += 3)
      found.push({
        folder: fields[at],
        file: fields[at + 1],
        text: Buffer.from(fields[at + 2], "base64").toString(),
      })
    return found
  }
}
