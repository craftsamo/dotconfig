import { expect, test } from "bun:test"
import {
  existsSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs"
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

// A picture of one dot.
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "base64",
)
const PRIVATE = "agent-copies-"

suite("OpenCode's file tools, through the sandbox", () => {
  const on = useServer(() => {})

  // What the server keeps of a session: its calls with their metadata.
  const kept = async (id: string) =>
    (await on().server.call("GET", `/api/session/${id}/context`)).body.data
  const text = (copy: string, path: string) =>
    readFileSync(join(copy, path), "utf8")

  test(
    "read, write and edit as they do, and never name the private folder",
    async () => {
      const { server, world, fresh, holding, open } = on()
      const copy = fresh()
      put(join(copy, "src/a b.ts"), "one\ntwo\nthree\n")
      put(join(copy, "src/crlf.txt"), "one\r\ntwo\r\n")
      writeFileSync(join(copy, "p.png"), PNG)
      const calls: [ReturnType<typeof read>, string | RegExp][] = [
        [read("src/a b.ts"), "lines 1-3\n1: one\n2: two\n3: three"],
        [read("src/a b.ts", { offset: 2, limit: 1 }), "2: two\n[Output trunc"],
        [read("src"), "Read directory src, entries 1-2\na b.ts\ncrlf.txt"],
        [read("."), /^Read directory \.,[\s\S]*src\//],
        [read("p.png"), "Image read successfully: p.png [image/png]"],
        [read(join(copy, "README.md")), `${join(copy, "README.md")}, lines`],
        [read("gone.ts"), "File not found: gone.ts"],
        [write("new/deep/x.ts"), "Created file successfully: new/deep/x.ts"],
        [write("README.md", "again\n"), "Wrote file successfully: README.md"],
        [edit("src/a b.ts", "two", "TWO"), "Edited src/a b.ts (1 replacement)"],
        [edit("src/crlf.txt", "one\ntwo", "1\n2"), "Edited src/crlf.txt"],
        // Near matches are OpenCode's own.
        [edit("src/a b.ts", "three  ", "3"), "Edited src/a b.ts"],
        [edit("src/a b.ts", "nope", "x"), "Could not find oldString in src/a b"],
        [edit("gone.ts", "a", "b"), "File not found: gone.ts"],
        [write(join(world.home, "out.txt")), "cannot be written here"],
        [write("../escape.txt"), "../escape.txt cannot be written here"],
        [write(".git/config"), ".git/config cannot be written here"],
        [read("~/.ssh/none"), "File not found: ~/.ssh/none"],
        [read(world.home), "Operation not permitted"],
      ]
      const { id, results } = await server.run(
        copy,
        "tools",
        each(calls.map(([call]) => call)),
      )
      for (const [index, [, expected]] of calls.entries())
        if (typeof expected === "string")
          expect(results[index].output).toContain(expected)
        else expect(results[index].output).toMatch(expected)
      expect(text(copy, "src/a b.ts")).toBe("one\nTWO\n3\n")
      expect(text(copy, "src/crlf.txt")).toBe("1\r\n2\r\n")
      expect(text(copy, "new/deep/x.ts")).toBe("x\n")
      for (const path of ["out.txt", "Worktrees/engineer/o/r/escape.txt"])
        expect(existsSync(join(world.home, path))).toBe(false)

      const messages = await kept(id)
      const edited = messages
        .flatMap((message: any) => message.content ?? [])
        .find((part: any) => part.name === "edit")
      expect(JSON.stringify(edited)).toContain('"file":"src/a b.ts"')
      expect(JSON.stringify(edited)).toContain("+++ src/a b.ts")
      expect(JSON.stringify(messages)).not.toContain(PRIVATE)
      expect(holding(PRIVATE)).toEqual([])
      expect(
        readdirSync(world.env.TMPDIR).filter((name) =>
          name.startsWith(PRIVATE),
        ),
      ).toEqual([])
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "lands both of two edits of a file in one step",
    async () => {
      const { server, fresh } = on()
      const copy = fresh()
      put(join(copy, "a"), "one\ntwo\n")
      const { results } = await server.run(copy, "both", [
        { calls: [edit("a", "one", "1"), edit("a", "two", "2")] },
        { text: "done" },
      ])
      expect(results.map((result) => result.output)).toEqual([
        "Edited a (1 replacement)",
        "Edited a (1 replacement)",
      ])
      expect(text(copy, "a")).toBe("1\n2\n")
    },
    TEST_MS,
  )

  test(
    "applies a patch, and says what was written before a refusal",
    async () => {
      const { server, world, fresh, holding } = on()
      const copy = fresh()
      put(join(copy, "moved"), "one\ntwo\n")
      put(join(copy, "run.sh"), "#!/bin/sh\n")
      const mode = statSync(join(copy, "run.sh")).mode
      const outside = join(world.home, "patched.txt")
      const { id, results } = await server.run(
        copy,
        "patched",
        each([
          patch(
            "*** Add File: added",
            "+hello",
            "*** Update File: moved",
            "*** Move to: sub/Moved",
            "@@",
            " one",
            "-two",
            "+2",
            "*** Delete File: README.md",
          ),
          patch(
            "*** Update File: sub/Moved",
            "*** Move to: sub/moved",
            "@@",
            "-2",
            "+two",
            "*** Update File: run.sh",
            "@@",
            "+echo",
          ),
          patch(
            "*** Add File: first",
            "+1",
            "*** Delete File: added",
            `*** Add File: ${outside}`,
            "+x",
          ),
        ]),
        { model: "gpt" },
      )
      expect(results[0].output).toBe(
        "Success. Updated the following files:\nA added\nM sub/Moved\nD README.md",
      )
      expect(results[1].output).toContain("M sub/moved")
      expect(results[2].output).toContain(`${outside} cannot be written here`)
      expect(results[2].output).toContain("Written before it: first")
      expect(readdirSync(join(copy, "sub"))).toEqual(["moved"])
      expect(text(copy, "sub/moved")).toBe("one\ntwo\n")
      expect(text(copy, "run.sh")).toBe("#!/bin/sh\necho\n")
      expect(statSync(join(copy, "run.sh")).mode).toBe(mode)
      // A removal waits for every write.
      expect(text(copy, "added")).toBe("hello\n")
      expect(text(copy, "first")).toBe("1\n")
      for (const path of ["moved", "README.md"])
        expect(existsSync(join(copy, path))).toBe(false)
      expect(existsSync(outside)).toBe(false)
      expect(JSON.stringify(await kept(id))).not.toContain(PRIVATE)
      expect(holding(PRIVATE)).toEqual([])
    },
    TEST_MS,
  )
})
