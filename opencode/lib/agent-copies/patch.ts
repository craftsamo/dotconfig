// The lines of a patch that name a file, found exactly where OpenCode's parser
// sees one (packages/util/src/patch.ts of OpenCode): trimmed on both sides, and
// at the end alone inside an update, whose context lines begin with a space.
const UPDATE = "*** Update File: "
const FILE_HEADERS = ["*** Add File: ", "*** Delete File: ", UPDATE]
const MOVE = "*** Move to: "
const END_OF_FILE = "*** End of File"
const HEREDOC = /^(?:cat\s+)?<<(['"]?)(\w+)\1\s*\n([\s\S]*?)\n\2\s*$/

type Header = { line: number; start: string; path: string }

const headers = (lines: readonly string[]): Header[] => {
  if (
    lines[0].trim() !== "*** Begin Patch" ||
    lines.at(-1)?.trim() !== "*** End Patch"
  )
    return []
  const found: Header[] = []
  let updating = false
  // A move counts right after the header of an update alone.
  let movable = false
  for (let line = 1; line < lines.length - 1; line++) {
    if (movable) {
      const next = lines[line].trimEnd()
      if (next === END_OF_FILE) continue
      movable = false
      if (next.startsWith(MOVE)) {
        const path = next.slice(MOVE.length).trim()
        found.push({ line, start: MOVE, path })
        continue
      }
    }
    const text = updating ? lines[line].trimEnd() : lines[line].trim()
    const start = FILE_HEADERS.find((header) => text.startsWith(header))
    if (!start) continue
    found.push({ line, start, path: text.slice(start.length).trim() })
    updating = movable = start === UPDATE
  }
  return found
}

/** The paths a patch names, and the patch with other paths in their places. */
export function patchPaths(patchText: string) {
  const text = patchText.trim()
  const lines = (HEREDOC.exec(text)?.[3] ?? text).split("\n")
  const found = headers(lines)
  return {
    paths: found.map(({ path }) => path),
    /** A patch that names no file stays as it was written. */
    with(rename: (path: string) => string): string {
      if (found.length === 0) return patchText
      const written = [...lines]
      for (const { line, start, path } of found)
        written[line] =
          `${start}${rename(path)}${lines[line].endsWith("\r") ? "\r" : ""}`
      return written.join("\n")
    },
  }
}
