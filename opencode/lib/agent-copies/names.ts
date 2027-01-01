// What OpenCode's tool says of a file in the private folder, said of the file the
// model named.
import { dirname } from "node:path"
import { pathToFileURL } from "node:url"

export type Stand = {
  /** The path in the private folder. */
  at: string
  /** The path as the model wrote it. */
  given: string
  /** The file it names. */
  path: string
}

const pairs = ({ at, given, path }: Stand): [string, string][] => {
  const folder = dirname(at)
  const above = dirname(given)
  const prefix =
    above === "." && !given.startsWith("./")
      ? ""
      : `${above.replace(/\/$/, "")}/`
  return [
    [pathToFileURL(at).href, pathToFileURL(path).href],
    [at, given],
    // What else the folder is said to hold.
    [`${folder}/`, prefix],
    [folder, above],
  ]
}

/** Renames every string of a value, whatever holds it. */
export function renaming(stands: readonly Stand[]) {
  // Longest first: `…/1` begins `…/10` too.
  const known = stands
    .flatMap(pairs)
    .toSorted(([a], [b]) => b.length - a.length)
  const text = (value: string) =>
    known.reduce((said, [from, to]) => said.replaceAll(from, () => to), value)
  const renamed = <Value>(value: Value): Value => {
    if (typeof value === "string") return text(value) as Value
    if (Array.isArray(value)) return value.map(renamed) as Value
    if (typeof value !== "object" || value === null || ArrayBuffer.isView(value))
      return value
    return Object.assign(
      Object.create(Object.getPrototypeOf(value)),
      Object.fromEntries(
        Object.entries(value).map(([key, item]) => [key, renamed(item)]),
      ),
    )
  }
  return renamed
}
