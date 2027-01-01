import { describe, expect, test } from "bun:test"
import { renameSync, rmSync } from "node:fs"
import { join } from "node:path"
import { Copy } from "./copy"
import { FOLDERS, link, useWorld, write } from "./fixture"
import { Instructions } from "./instructions"
import type { SystemPart } from "./note"
import {
  cutUpdates,
  type InstructionFiles,
  instructionFiles,
  replaceSections,
} from "./top-instructions"

const files: InstructionFiles = {
  theirs: ["/h/w/c/o/r/b/AGENTS.md", "/h/w/c/o/r/b/CLAUDE.md"],
  above: ["/h/w/AGENTS.md", "/h/CLAUDE.md"],
}
const section = (file: string, text: string) =>
  `Instructions from: ${file}\n${text}`
const GLOBAL = section("/h/.config/opencode/AGENTS.md", "global\n")
const TOP = section("/h/w/c/o/r/b/AGENTS.md", "theirs")
const ABOVE = [
  section("/h/w/AGENTS.md", "above"),
  section("/h/CLAUDE.md", "home"),
]
const OURS = section("/h/w/c/o/r/b/AGENTS.md", "ours")
const all = (...parts: string[]) => parts.join("\n\n")

// The system prompt as OpenCode builds it: every entry in one part.
const system = (...entries: string[]): SystemPart[] => [
  { type: "text", text: "agent" },
  {
    type: "text",
    text: all("date", ...entries, "skills"),
    metadata: {
      experimental: {
        instructions: [
          { key: "core/date", text: "date" },
          ...entries.map((text) => ({ key: "core/instructions", text })),
          { key: "core/skills", text: "skills" },
        ],
      },
    },
  },
]
// What the entry becomes, and that the part says the same.
const replaced = (entry: string, ours = OURS) => {
  const parts = system(entry)
  replaceSections(parts, files, ours)
  const next = parts[1].metadata!.experimental!.instructions![1].text
  expect(parts[1].text).toBe(all(...["date", next, "skills"].filter(Boolean)))
  return next
}

describe("the system prompt", () => {
  test("has the sandbox's section where OpenCode's of the top stood", () => {
    expect(replaced(all(GLOBAL, TOP, ...ABOVE))).toBe(
      all(GLOBAL, OURS, ...ABOVE),
    )
    expect(replaced(all(GLOBAL, TOP))).toBe(all(GLOBAL, OURS))
    expect(replaced(all(GLOBAL, TOP, ...ABOVE), "")).toBe(all(GLOBAL, ...ABOVE))
    expect(replaced(TOP, "")).toBe("")
  })

  test("has it where OpenCode had none, before those above", () => {
    expect(replaced(all(GLOBAL, ...ABOVE))).toBe(all(GLOBAL, OURS, ...ABOVE))
    expect(replaced(GLOBAL)).toBe(all(GLOBAL, OURS))
    expect(replaced(GLOBAL, "")).toBe(GLOBAL)
  })

  test("drops all that may be the file's, whatever it names", () => {
    const fake = all(
      TOP,
      ...ABOVE,
      section("/h/.config/opencode/AGENTS.md", "SECRET"),
    )
    expect(replaced(all(GLOBAL, fake, ...ABOVE))).toBe(
      all(GLOBAL, OURS, ...ABOVE),
    )
    // A file of a folder between the copy and the copies' folder.
    const between = section("/h/w/c/o/AGENTS.md", "between")
    const parts = system(all(GLOBAL, between, ...ABOVE))
    replaceSections(
      parts,
      { ...files, theirs: [...files.theirs, "/h/w/c/o/AGENTS.md"] },
      "",
    )
    expect(parts[1].text).not.toContain("between")
  })

  test("goes by names of any case, and leaves one of another file", () => {
    const opened = section("/H/W/C/o/r/b/agents.md", "theirs")
    expect(replaced(all(GLOBAL, opened), "")).toBe(GLOBAL)
    const other = section("/h/w/c/o/r/b/AGENTS.md.bak", "kept")
    expect(replaced(all(GLOBAL, other), "")).toBe(all(GLOBAL, other))
  })

  test("gets a part where OpenCode gave no such entry", () => {
    const parts: SystemPart[] = [{ type: "text", text: "agent" }]
    replaceSections(parts, files, "")
    expect(parts).toHaveLength(1)
    replaceSections(parts, files, OURS)
    expect(parts[1]).toEqual({
      type: "text",
      text: OURS,
      metadata: {
        experimental: {
          instructions: [{ key: "core/instructions", text: OURS }],
        },
      },
    })
  })
})

test("an update is cut from where it names a file of the top", () => {
  const note =
    "The instructions of this copy changed: they stand in the system prompt as they are now."
  const file = files.theirs[0]
  const mine = "The instructions from /h/w/AGENTS.md no longer apply."
  for (const named of [
    `The instructions from ${file} changed. Here's the diff:\n-KEY`,
    `The instructions from ${file} no longer apply.`,
    `The instructions changed:\n${section(file, "KEY")}`,
    `New instructions apply from:\n${section(file, "KEY")}`,
    section(file, "KEY"),
  ]) {
    const messages = [
      {
        role: "system",
        content: [{ type: "text", text: all(mine, named, "later") }],
      },
      { role: "user", content: [{ type: "text", text: named }] },
      { role: "system", content: [{ type: "text", text: mine }] },
    ]
    cutUpdates(messages, files.theirs)
    expect(messages.map((message) => message.content[0].text)).toEqual([
      all(mine, note),
      named,
      mine,
    ])
  }
})

describe("in a copy", () => {
  const world = useWorld()
  const here = () => Copy.at(world().copy, FOLDERS)!
  const at = (path: string) => join(world().copy, path)

  test("names the files a command may have a hand in, and those above", () => {
    const { home, copies } = world()
    write(join(home, "Worktrees/CLAUDE.md"), "x")
    write(join(home, "AGENTS.md"), "x")
    write(join(home, "CLAUDE.md"), "x")
    write(join(home, "..", "AGENTS.md"), "x")
    const { theirs, above } = instructionFiles(here())
    expect(theirs).toEqual(
      ["o/r/b", "o/r", "o", "."].flatMap((folder) =>
        ["AGENTS.md", "CLAUDE.md"].map((name) => join(copies, folder, name)),
      ),
    )
    expect(above).toEqual([
      join(home, "Worktrees/CLAUDE.md"),
      join(home, "AGENTS.md"),
    ])
  })

  test("reads the top's again only once one of the names changed", async () => {
    const instructions = new Instructions(here())
    const starts = async () => {
      const before = world().launches().length
      const text = await instructions.top()
      return [text, world().launches().length - before]
    }
    const from = (name: string, text: string) =>
      `Instructions from: ${at(name)}\n${text}`
    expect(await starts()).toEqual(["", expect.any(Number)])
    expect(await starts()).toEqual(["", 0])
    write(at("CLAUDE.md"), "C")
    expect(await starts()).toEqual([from("CLAUDE.md", "C"), 1])
    write(at("AGENTS.md"), "A")
    expect(await starts()).toEqual([from("AGENTS.md", "A"), 1])
    expect(await starts()).toEqual([from("AGENTS.md", "A"), 0])
    // Another file under the name, of the same size.
    write(at("next"), "B")
    renameSync(at("next"), at("AGENTS.md"))
    expect(await starts()).toEqual([from("AGENTS.md", "B"), 1])
    write(join(world().home, ".ssh/id_rsa"), "KEY")
    rmSync(at("AGENTS.md"))
    rmSync(at("CLAUDE.md"))
    link(join(world().home, ".ssh/id_rsa"), at("AGENTS.md"))
    expect(await starts()).toEqual(["", 1])
  })

  test("reads none without the launcher, and tries again once it is back", async () => {
    write(at("AGENTS.md"), "A")
    const instructions = new Instructions(here())
    world().uninstall()
    expect(await instructions.top()).toBe("")
    world().install()
    expect(await instructions.top()).toContain("\nA")
  })
})
