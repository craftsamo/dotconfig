import { expect, test } from "bun:test"
import { existsSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { write as put } from "./fixture"
import {
  each,
  edit,
  patch,
  read,
  suite,
  TEST_MS,
  useServer,
  write,
} from "./served"

const rules = (action: string, effect: string, ...resources: string[]) =>
  resources.map((resource) => ({ action, resource, effect }))

// The rules of a session that writes, as @craftsamo/opencode-tools sets them on
// the session it creates (src/core/run/ruleset.ts and patterns.ts), with the
// file rules of what every run is denied.
const EVERY_RUN = [
  ...rules("read", "deny", "*.env", "*.env.*", "*.pem", "*id_rsa"),
  ...rules("edit", "deny", "*.env", "*.env.*", "*.pem", "*id_rsa"),
  ...rules("read", "allow", "*.env.example"),
  ...rules("edit", "deny", ".git", ".git/*", "*/.git", "*/.git/*"),
]
const PRIVATE = rules("edit", "ask", "*/agent-copies-*/*")
const writing = (...own: object[]) => [
  ...rules("external_directory", "ask", "*"),
  ...rules("edit", "deny", "/*", "../*"),
  ...rules("shell", "ask", "*"),
  ...own,
  ...EVERY_RUN,
]

suite("the rules of a session in a copy", () => {
  const on = useServer((world) => {
    put(
      join(world.env.XDG_CONFIG_HOME, "opencode/agents/reader.md"),
      '---\ndescription: reads\nmode: subagent\npermissions:\n  - { action: edit, resource: "*", effect: deny }\n---\nreads\n',
    )
  })

  const filled = () => {
    const copy = on().fresh()
    put(join(copy, "a"), "one\n")
    put(join(copy, ".env"), "TOKEN=hunter2\n")
    return copy
  }
  const text = (copy: string, path: string) =>
    readFileSync(join(copy, path), "utf8")

  test(
    "hold for the names the model gave, in a write run",
    async () => {
      const { server, world, holding, open } = on()
      const copy = filled()
      const outside = join(world.scratch, "outside")
      const { results } = await server.run(
        copy,
        "writes",
        each([
          write("b"),
          edit("a", "one", "two"),
          read("a"),
          write(join(copy, "c")),
          write(outside),
          write("../escape"),
          read(".env"),
          write(".env"),
          edit(".env", "hunter2", "x"),
        ]),
        { permissions: writing(...PRIVATE) },
      )
      const outputs = results.map((result) => result.output)
      expect(outputs[0]).toContain("Created file successfully: b")
      expect(outputs[1]).toContain("Edited a")
      expect(outputs[2]).toContain("1: two")
      expect(outputs[3]).toContain("Created file successfully")
      for (const [index, action] of [
        [4, "edit"],
        [5, "edit"],
        [6, "read"],
        [7, "edit"],
        [8, "edit"],
      ] as const)
        expect(outputs[index]).toContain(`Permission denied: ${action}`)
      expect(existsSync(outside)).toBe(false)
      expect(text(copy, ".env")).toBe("TOKEN=hunter2\n")
      expect(holding("hunter2\\n")).toEqual([])
      expect(await open(copy)).toEqual([])

      const patched = await server.run(
        copy,
        "patches",
        each([
          patch("*** Add File: d", "+x", "*** Delete File: b"),
          patch("*** Add File: e", "+x", `*** Add File: ${outside}`, "+x"),
        ]),
        { model: "gpt", permissions: writing(...PRIVATE) },
      )
      expect(patched.results[0].output).toContain("A d\nD b")
      expect(patched.results[1].output).toContain("Permission denied: edit")
      for (const path of [join(copy, "b"), join(copy, "e"), outside])
        expect(existsSync(path)).toBe(false)
    },
    TEST_MS,
  )

  test(
    "hold for a folder outside the copy, by the request OpenCode's tool makes",
    async () => {
      const { server, world, holding, open } = on()
      const copy = filled()
      const closed = join(world.home, "closed")
      const notes = join(world.home, "notes")
      put(join(closed, "f"), "NOT-THIS\n")
      put(join(notes, "n"), "a note\n")
      put(join(notes, "deep/n"), "NOT-THIS\n")
      const denied = [closed, join(notes, "deep")].flatMap((folder) =>
        rules("external_directory", "deny", join(folder, "*")),
      )
      const calls = [
        read(closed),
        read(join(closed, "f")),
        write(join(closed, "g")),
        edit(join(closed, "f"), "NOT-THIS", "x"),
        // A read of a folder names that folder, and not the one it lies in.
        read(join(notes, "deep")),
        // An ask passes, as every ask does here.
        read(notes),
        read(join(notes, "n")),
      ]
      const { results } = await server.run(copy, "folders", each(calls), {
        permissions: denied,
      })
      const patched = await server.run(
        copy,
        "folders-patch",
        each([patch("*** Add File: h", "+x", `*** Delete File: ${closed}/f`)]),
        { model: "gpt", permissions: denied },
      )
      for (const result of [...results.slice(0, 5), patched.results[0]])
        expect(result.output).toContain("Permission denied: external_directory")
      expect(results[5].output).toContain("deep/\nn")
      expect(results[6].output).toContain("1: a note")
      expect(text(closed, "f")).toBe("NOT-THIS\n")
      for (const path of [join(closed, "g"), join(copy, "h")])
        expect(existsSync(path)).toBe(false)
      expect(holding("NOT-THIS\\n")).toEqual([])
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "hold for a subagent whose agent edits nothing",
    async () => {
      const { server, open } = on()
      const copy = filled()
      const child = each([write("b"), edit("a", "one", "two"), read("a")])
      server.prepare("reading", child)
      await server.run(
        copy,
        "parent",
        each([
          {
            name: "subagent",
            args: {
              agent: "reader",
              description: "read",
              prompt: "CASE:reading",
            },
          },
        ]),
        { permissions: writing(...PRIVATE) },
      )
      const [wrote, edited, seen] = await server.finished("reading", child)
      expect(wrote.output).toContain("Permission denied: edit")
      expect(edited.output).toContain("Permission denied: edit")
      expect(seen.output).toContain("1: one")
      expect(existsSync(join(copy, "b"))).toBe(false)
      expect(text(copy, "a")).toBe("one\n")
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "refuse every change where no rule names the private folder",
    async () => {
      const { server, open } = on()
      const copy = filled()
      const { results } = await server.run(
        copy,
        "unnamed",
        each([write("b"), edit("a", "one", "two"), read("a")]),
        { permissions: writing() },
      )
      const patched = await server.run(
        copy,
        "unnamed-patch",
        each([patch("*** Add File: b", "+x", "*** Delete File: a")]),
        { model: "gpt", permissions: writing() },
      )
      for (const result of [results[0], results[1], patched.results[0]])
        expect(result.output).toContain("Permission denied: edit")
      expect(results[2].output).toContain("1: one")
      expect(existsSync(join(copy, "b"))).toBe(false)
      expect(text(copy, "a")).toBe("one\n")
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )
})
