// What OpenCode reads by itself at a copy's top, it reads outside the sandbox,
// following any link, and no hook changes that. So it is taken out of each
// request: out of the system prompt, and out of the updates stored since.
import { statSync } from "node:fs"
import { dirname, join } from "node:path"
import { type Copy, home, onDisk, within } from "./copy"
import { header, MAX_BYTES, NAMES } from "./instructions"
import type { SystemPart } from "./note"

/** OpenCode's entry of the system prompt for the files of instructions. */
const KEY = "core/instructions"

const CHANGED =
  "The instructions of this copy changed: they stand in the system prompt as they are now."

export type InstructionFiles = {
  /** Those a command may have a hand in: at the top, up to the copies' folder. */
  theirs: string[]
  /** Those OpenCode also reads above it, which stay. */
  above: string[]
}

/** A message of a request, as OpenCode's session hooks give it. */
export type RequestMessage = {
  role: string
  content: string | readonly { type: string; text?: string }[]
}

// The first of the names that OpenCode takes in a folder of the person's.
const taken = (folder: string) =>
  NAMES.map((name) => join(folder, name)).find((file) => {
    try {
      const stat = statSync(file)
      return stat.isFile() && stat.size <= MAX_BYTES
    } catch {
      return false
    }
  })

export function instructionFiles(copy: Copy): InstructionFiles {
  const theirs: string[] = []
  for (let at = copy.folder; within(at, copy.copies); at = dirname(at))
    theirs.push(...NAMES.map((name) => join(at, name)))
  const above: string[] = []
  // OpenCode looks as far up as the home folder.
  const top = onDisk(home())
  for (
    let at = dirname(copy.copies);
    within(at, top) && at !== dirname(at);
    at = dirname(at)
  ) {
    const file = taken(at)
    if (file) above.push(file)
  }
  return { theirs, above }
}

// Where a text is named, whatever its case: OpenCode keeps the case a folder was
// opened with.
const places = (text: string, named: string) =>
  [
    ...text.matchAll(
      new RegExp(named.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"),
    ),
  ].map((match) => match.index)

// An entry with `ours` where the sections of `theirs` stood. Where one ends
// cannot be told, so all goes up to the first of those above, which is found by
// the last time each is named: what was read at the top may name one too.
const exchanged = (
  text: string,
  { theirs, above }: InstructionFiles,
  ours: string,
) => {
  const start = Math.min(
    ...theirs.flatMap((file) => places(text, header(file))),
  )
  const end = Math.min(
    text.length,
    ...above.flatMap((file) =>
      places(text, header(file))
        .filter((at) => start === Infinity || at > start)
        .slice(-1),
    ),
  )
  const before = text.slice(0, Math.min(start, end)).replace(/\n\n$/, "")
  return [before, ours, text.slice(end)].filter(Boolean).join("\n\n")
}

/**
 * Puts the sandbox's section, or nothing, where OpenCode's of the copy's top
 * stand in the system prompt, and keeps the entry and the part in step.
 */
export function replaceSections(
  system: SystemPart[],
  files: InstructionFiles,
  ours: string,
): void {
  for (const part of system) {
    const entry = part.metadata?.experimental?.instructions?.find(
      (item) => item.key === KEY,
    )
    if (!entry) continue
    const next = exchanged(entry.text, files, ours)
    part.text = next
      ? part.text.replace(entry.text, () => next)
      : part.text.replace(`\n\n${entry.text}`, "").replace(entry.text, "")
    entry.text = next
    return
  }
  if (!ours) return
  system.push({
    type: "text",
    text: ours,
    metadata: { experimental: { instructions: [{ key: KEY, text: ours }] } },
  })
}

// How an update names a file (OpenCode's instruction-discovery.ts,
// `renderUpdate`), and the section of one that no update has named before.
const mentions = (file: string) => [
  `The instructions from ${file} changed.`,
  `The instructions from ${file} no longer apply.`,
  `The instructions changed:\n${header(file)}`,
  `New instructions apply from:\n${header(file)}`,
  header(file),
]

/**
 * Cuts each stored update from where it names a file of `theirs`: what follows
 * may be that file's text.
 */
export function cutUpdates(
  messages: readonly RequestMessage[],
  theirs: readonly string[],
): void {
  const named = theirs.flatMap(mentions)
  for (const { role, content } of messages) {
    if (role !== "system" || typeof content === "string") continue
    for (const part of content) {
      const text = part.text
      if (text === undefined) continue
      const at = Math.min(...named.flatMap((name) => places(text, name)))
      if (at < Infinity) part.text = `${text.slice(0, at)}${CHANGED}`
    }
  }
}
