import { expect, test } from "bun:test"
import { join } from "node:path"
import { Copy } from "./copy"
import { FOLDERS, link, useWorld, write } from "./fixture"
import { Instructions } from "./instructions"

const world = useWorld()
const signal = new AbortController().signal

const here = () => new Instructions(Copy.at(world().copy, FOLDERS)!)
const at = (path: string) => join(world().copy, path)
const told = async (
  instructions: Instructions,
  path: string,
  session = "s",
) => (await instructions.beside(session, at(path), signal))()
const from = (path: string, text: string) =>
  `Instructions from: ${at(path)}\n${text}`

test("gives each folder's, the nearest first, once to a session", async () => {
  write(at("AGENTS.md"), "TOP")
  write(at("a/CLAUDE.md"), "A")
  write(at("a/b/AGENTS.md"), "B")
  write(at("a/b/CLAUDE.md"), "NOT")
  const instructions = here()
  expect(await told(instructions, "a/b/file")).toBe(
    `${from("a/b/AGENTS.md", "B")}\n\n${from("a/CLAUDE.md", "A")}`,
  )
  expect(await told(instructions, "a/b/other")).toBe("")
  expect(await told(instructions, "a/b", "another")).toContain("\nB")
  instructions.forget("s")
  expect(await told(instructions, "a")).toBe(from("a/CLAUDE.md", "A"))
})

test("starts nothing for folders a session has been told about", async () => {
  write(at("a/AGENTS.md"), "A")
  const instructions = here()
  await told(instructions, "a/file")
  const launched = world().launches().length
  await told(instructions, "a")
  expect(world().launches()).toHaveLength(launched)
})

test("does not repeat the file that is read, and marks only what is given", async () => {
  write(at("a/AGENTS.md"), "A")
  write(at("a/CLAUDE.md"), "C")
  const instructions = here()
  expect(await told(instructions, "a/AGENTS.md")).toBe("")
  // A read that fails never calls for the text.
  await instructions.beside("s", at("a/file"), signal)
  expect(await told(instructions, "a/CLAUDE.md")).toBe(from("a/AGENTS.md", "A"))
})

test("leaves what is closed or too large, and never fails", async () => {
  write(join(world().home, ".ssh/id_rsa"), "KEY")
  link(join(world().home, ".ssh/id_rsa"), at("closed/AGENTS.md"))
  write(at("closed/CLAUDE.md"), "NEXT")
  write(at("large/AGENTS.md"), "x".repeat(512 * 1024 + 1))
  write(at("full/AGENTS.md"), "x".repeat(512 * 1024))
  expect(await told(here(), "closed/file")).toBe(
    from("closed/CLAUDE.md", "NEXT"),
  )
  expect(await told(here(), "large/file")).toBe("")
  expect((await told(here(), "full/file")).length).toBeGreaterThan(512 * 1024)
  world().uninstall()
  expect(await told(here(), "full/file")).toBe("")
})
