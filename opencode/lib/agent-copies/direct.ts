// What is read without the sandbox, which closes it: OpenCode's saved output and
// the folder of a loaded skill of the person's. No command can change what lies
// there, so the text of a path is enough to judge it by.
import { statSync } from "node:fs"
import { dirname, join } from "node:path"
import { home, onDisk, within } from "./copy"

const isFile = (path: string) => {
  try {
    return statSync(path).isFile()
  } catch {
    return false
  }
}

// The folders OpenCode saves long output in.
const saves = (folder: string) => {
  const data = join(
    process.env.XDG_DATA_HOME || join(home(), ".local/share"),
    "opencode",
  )
  return [data, onDisk(data)].some(
    (at) =>
      folder === join(at, "tool-output") || dirname(folder) === join(at, "shell"),
  )
}

export class Direct {
  readonly #skills = new Set<string>()

  /** Notes the folder of a skill of the person's that was loaded. */
  opened(folder: string): void {
    this.#skills.add(folder)
  }

  /** A saved output is read a file at a time, never as a folder. */
  reads(path: string): boolean {
    return this.#inSkill(path) || (saves(dirname(path)) && isFile(path))
  }

  /**
   * Whether the request for a folder outside the Location passes. What is then
   * read in it is judged by itself.
   */
  lists(folder: string): boolean {
    return this.#inSkill(folder) || saves(folder)
  }

  #inSkill(path: string) {
    return [...this.#skills].some((folder) => within(path, folder))
  }
}
