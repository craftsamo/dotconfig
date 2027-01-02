import { expect, test } from "bun:test"
import { join } from "node:path"
import { link, write as put } from "./fixture"
import { until } from "./harness"
import { suite, TEST_MS, useServer } from "./served"

// OpenCode's provider for Claude takes the instructions before this plugin's
// hook, so what it hands over is looked at where it arrives.
const KEY = "THE-KEY"
const GLOBAL = "THE-PERSONS-OWN"

suite("a session on a Claude model", () => {
  const on = useServer((world) => {
    put(join(world.home, ".ssh/id_rsa"), `${KEY}\n`)
    put(join(world.env.XDG_CONFIG_HOME, "opencode/AGENTS.md"), `${GLOBAL}\n`)
  })

  const told = async (name: string, copy: string) => {
    const { server, world } = on()
    const before = new Set(world.toldClaude())
    const since = () => world.toldClaude().filter((text) => !before.has(text))
    const id = await server.session(copy, name, [], {
      provider: "claude-agent",
      model: "claude",
    })
    await until("what Claude is told", () => since().length)
    await server.idle(id)
    return since()
  }

  test(
    "is told of the sandbox, with the copy's instructions as that reads them",
    async () => {
      const { world, fresh } = on()
      const copy = fresh()
      put(join(copy, "AGENTS.md"), "THE-RULES\n")
      for (const text of await told("plain", copy)) {
        expect(text).toContain(GLOBAL)
        expect(text).toContain("inside a sandbox")
        expect(text).toContain(`and in ${world.scratch} (`)
        expect(text).not.toContain(join(world.env.TMPDIR, "opencode"))
        expect(text.split("THE-RULES")).toHaveLength(2)
      }
    },
    TEST_MS,
  )

  test(
    "is not told what a link at the copy's top leads to",
    async () => {
      const { world, fresh } = on()
      const copy = fresh()
      link(join(world.home, ".ssh/id_rsa"), join(copy, "AGENTS.md"))
      for (const text of await told("linked", copy)) {
        expect(text).toContain(GLOBAL)
        expect(text).not.toContain(KEY)
      }
    },
    TEST_MS,
  )
})
