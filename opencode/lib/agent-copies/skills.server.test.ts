import { expect, test } from "bun:test"
import { join } from "node:path"
import { link, write as put } from "./fixture"
import { each, read, skill, suite, TEST_MS, useServer } from "./served"

const manifest = (name: string, body: string) =>
  `---\nname: ${name}\ndescription: About ${name}.\n---\n${body}\n`
const KEY = "THE-KEY"
const OUTSIDE = "AN-OUTSIDE-DESCRIPTION"

suite("skills in a copy", () => {
  const on = useServer((world) => {
    const mine = join(world.home, ".agents/skills/mine")
    put(join(mine, "SKILL.md"), manifest("mine", "THE-SKILL"))
    put(join(mine, "extra.md"), "MORE-OF-IT\n")
  })

  test(
    "loads the repository's through the sandbox, wherever a link leads",
    async () => {
      const { server, world, fresh, holding, open } = on()
      const copy = fresh()
      const key = join(world.home, ".ssh/id_rsa")
      put(key, `-----BEGIN KEY-----\n${KEY}\n-----END KEY-----\n`)
      const own = join(copy, ".agents/skills/by-file")
      put(join(own, "SKILL.md"), manifest("by-file", "BY-FILE"))
      put(join(own, "more.md"), "more\n")
      put(join(own, "node_modules/x"), "x")
      put(
        join(copy, "docs/folder/SKILL.md"),
        manifest("by-folder", "BY-FOLDER"),
      )
      link("../../docs/folder", join(copy, ".agents/skills/by-folder"))
      put(
        join(copy, "docs/root/by-root/SKILL.md"),
        manifest("by-root", "BY-ROOT"),
      )
      link("../docs/root", join(copy, ".opencode/skills"))
      // Leading out: to a key, and to a file that a command could read.
      link(key, join(copy, ".agents/skills/to-key/SKILL.md"))
      put(
        join(world.scratch, "SKILL.md"),
        manifest("scratched", OUTSIDE).replace("About scratched.", OUTSIDE),
      )
      link(
        join(world.scratch, "SKILL.md"),
        join(copy, ".agents/skills/scratched/SKILL.md"),
      )

      const ids = ["by-file", "by-folder", "by-root", "to-key", "scratched"]
      const { results } = await server.run(
        copy,
        "theirs",
        each(ids.map(skill)),
      )
      const outputs = results.map((result) => result.output)
      for (const [index, body] of ["BY-FILE", "BY-FOLDER", "BY-ROOT"].entries())
        expect(outputs[index]).toContain(`\n\n${body}\n\nBase directory`)
      expect(outputs[0]).toContain(
        `<skill_content name="by-file">\n# Skill: by-file\n`,
      )
      expect(outputs[0]).toContain(`Base directory for this skill: ${own}\n`)
      expect(outputs[0]).toContain(
        `<skill_files>\n<file>${join(own, "more.md")}</file>\n</skill_files>`,
      )
      expect(outputs[3]).toContain("Unable to load skill to-key")
      expect(outputs[4]).toContain("Unable to load skill scratched")
      expect(JSON.stringify(server.first("theirs"))).toContain("About by-file")
      expect(holding(KEY)).toEqual([])
      expect(holding(OUTSIDE)).toEqual([])
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "loads the person's, and reads a file of its folder, which the sandbox closes",
    async () => {
      const { server, world, fresh, open } = on()
      const copy = fresh()
      const folder = join(world.home, ".agents/skills/mine")
      const extra = join(folder, "extra.md")
      const { results } = await server.run(
        copy,
        "mine",
        each([read(extra), skill("mine"), read(extra), read(folder)]),
      )
      const outputs = results.map((result) => result.output)
      // Before it is loaded, the sandbox is asked.
      expect(outputs[0]).toContain("Operation not permitted")
      expect(outputs[1]).toContain("THE-SKILL")
      expect(outputs[1]).toContain(`<file>${extra}</file>`)
      expect(outputs[2]).toContain("1: MORE-OF-IT")
      for (const name of ["SKILL.md", "extra.md"])
        expect(outputs[3]).toContain(name)
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )
})
