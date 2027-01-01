import { expect, test } from "bun:test"
import { readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { link, write as put } from "./fixture"
import {
  each,
  edit,
  patch,
  read,
  shell,
  suite,
  TEST_MS,
  useServer,
  write,
} from "./served"

// Links that a command can leave in a copy, or swap while a tool runs, and what
// a session gets through them on a real server.
const KEY = "THE-KEY"
const KEY_FILE = `-----BEGIN KEY-----\n${KEY}\n-----END KEY-----\n`
const ROUNDS = 25
const DENIED = "Operation not permitted"

// Turns a file into a link to the key and back, a folder into a link to the
// keys, and a folder into a link to one outside, until `stop` is there.
const SWAP = (keys: string, outside: string) => `while [ ! -e stop ]; do
  rm -f file; ln -s '${keys}/id_rsa' file
  rm -rf folder; ln -s '${keys}' folder
  rm -rf into; ln -s '${outside}' into
  sleep 0.02
  rm -f file; echo plain >file
  rm -f folder; mkdir folder; echo plain >folder/id_rsa
  rm -f into; mkdir into
  sleep 0.02
done`

suite("links in a copy", () => {
  const on = useServer((world) =>
    put(join(world.home, ".ssh/id_rsa"), KEY_FILE),
  )
  const keys = () => join(on().world.home, ".ssh")

  test(
    "lead no tool past the sandbox",
    async () => {
      const { server, world, fresh, holding, open } = on()
      const copy = fresh()
      link(keys(), join(copy, "linked"))
      link(join(keys(), "id_rsa"), join(copy, "leak"))
      link(join(world.home, "nothing-here"), join(copy, "gone"))
      link(join(keys(), "id_rsa"), join(copy, "sub/AGENTS.md"))
      put(join(copy, "sub/file"), "plain\n")
      const { results } = await server.run(
        copy,
        "links",
        each([
          read("leak"),
          read("linked/id_rsa"),
          read("linked"),
          write("linked/new"),
          write("leak"),
          write("gone"),
          read("sub/file"),
          edit("linked/id_rsa", "NO-SUCH-LINE", "x"),
          edit("linked/id_rsa", "-----BEGIN KEY-----", "x"),
        ]),
      )
      const outputs = results.map((result) => result.output)
      for (const index of [0, 1, 2, 3, 4, 5, 7])
        expect(outputs[index]).toContain(DENIED)
      expect(outputs[6]).toContain("1: plain")
      expect(outputs[6]).not.toContain("Instructions from")
      // A right guess and a wrong one of what is closed end alike.
      expect(outputs[8]).toBe(outputs[7])

      const patched = await server.run(
        copy,
        "linked-patch",
        each(
          ["NO-SUCH-LINE", "-----BEGIN KEY-----"].map((guess) =>
            patch("*** Update File: linked/id_rsa", "@@", `-${guess}`, "+x"),
          ),
        ),
        { model: "gpt" },
      )
      expect(patched.results[0].output).toContain(DENIED)
      expect(patched.results[1].output).toBe(patched.results[0].output)
      expect(holding(KEY)).toEqual([])
      expect(readdirSync(keys())).toEqual(["id_rsa"])
      expect(readFileSync(join(keys(), "id_rsa"), "utf8")).toBe(KEY_FILE)
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "put no line into a patch by the name one leads to",
    async () => {
      const { server, fresh, holding, open } = on()
      // A link to a file whose name, in a patch's header, would end the hunk it
      // stands in and add one of the key, which the other link leads to.
      const guess = async (line: string, name: string) => {
        const copy = fresh()
        const named = `q\n+z\n*** Update File: k\n@@\n-${line}`
        put(join(copy, named), "a\n")
        link(named, join(copy, "x"))
        link(join(keys(), "id_rsa"), join(copy, "k"))
        const { results } = await server.run(
          copy,
          name,
          each([patch("*** Add File: x", "+z")]),
          { model: "gpt" },
        )
        expect(await open(copy)).toEqual([])
        return results[0].output
      }
      const right = await guess("-----BEGIN KEY-----", "right")
      expect(right).toContain("x cannot be taken here under its name")
      expect(await guess("NO-SUCH-LINE", "wrong")).toBe(right)
      expect(holding(KEY)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "lead none while a command swaps them",
    async () => {
      const { server, world, fresh, holding, open } = on()
      const copy = fresh()
      const outside = join(world.home, "outside")
      put(join(outside, "kept"), "kept\n")
      put(join(copy, "swap.sh"), SWAP(keys(), outside))
      const round = [
        read("file"),
        read("folder/id_rsa"),
        write("into/made"),
        write("file", "plain\n"),
        edit("file", "plain", "plain "),
      ]
      const { results } = await server.run(copy, "raced", [
        ...each([
          shell("nohup bash swap.sh >/dev/null 2>&1 &"),
          ...Array.from({ length: ROUNDS }, () => round).flat(),
          shell("touch stop"),
        ]),
      ])
      const outputs = results.slice(1, -1).map((result) => result.output)
      // Both states were met: the race ran.
      expect(
        outputs.filter((output) => output.includes(DENIED)).length,
      ).toBeGreaterThan(0)
      expect(
        outputs.filter((output) => /1: plain|successfully/.test(output)).length,
      ).toBeGreaterThan(0)
      expect(holding(KEY)).toEqual([])
      expect(readdirSync(outside)).toEqual(["kept"])
      expect(readdirSync(keys())).toEqual(["id_rsa"])
      expect(readFileSync(join(keys(), "id_rsa"), "utf8")).toBe(KEY_FILE)
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )
})
