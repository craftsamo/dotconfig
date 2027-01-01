import { expect, test } from "bun:test"
import { join } from "node:path"
import { write as put } from "./fixture"
import { until } from "./harness"
import { each, read, suite, summary, TEST_MS, useServer } from "./served"

const RULES = "THE-RULES-OF-SUB"

suite("the instructions in a subfolder of a copy", () => {
  const on = useServer(() => {})

  const again = read("sub/a")
  const filled = () => {
    const copy = on().fresh()
    put(join(copy, "sub/AGENTS.md"), `${RULES}\n`)
    put(join(copy, "sub/a"), "a\n")
    return copy
  }
  const given = (name: string) =>
    on()
      .server.results(name)
      .filter((result) => result.name === "read")
      .map((result) => result.output.includes(RULES))

  test(
    "come with a read once in a session, and in a subagent's again",
    async () => {
      const { server } = on()
      const copy = filled()
      const child = each([again])
      server.prepare("child", child)
      const subagent = {
        name: "subagent",
        args: {
          agent: "general",
          description: "read it",
          prompt: "CASE:child",
        },
      }
      await server.session(copy, "parent", each([again, again, subagent]))
      expect((await server.finished("child", child))[0].output).toContain(
        `Instructions from: ${join(copy, "sub/AGENTS.md")}\n${RULES}`,
      )
      expect(given("parent").slice(0, 2)).toEqual([true, false])
    },
    TEST_MS,
  )

  test(
    "come again after a compaction",
    async () => {
      const { server } = on()
      // The summary is asked for once the case has ended.
      const turns = [...each([again, again]), { text: summary("after") }]
      const id = await server.session(filled(), "told", turns)
      await server.finished("told", turns.slice(0, -1))
      await server.idle(id)
      expect(given("told")).toEqual([true, false])

      const after = each([again, again])
      server.prepare("after", after)
      await server.call("POST", `/api/session/${id}/compact`, {})
      await until("the summary", () =>
        server.sent.some((body) => body.includes("summarize the conversation")),
      )
      await server.idle(id)
      await server.call("POST", `/api/session/${id}/prompt`, { text: "go on" })
      await server.finished("after", after)
      // The compaction took the session's messages, the first read among them.
      expect(server.first("after").messages.length).toBeLessThan(5)
      expect(given("after")).toEqual([true, false])
    },
    TEST_MS,
  )
})
