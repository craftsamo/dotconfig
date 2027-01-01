import { beforeEach, expect, test } from "bun:test"
import { join } from "node:path"
import { link, write as put } from "./fixture"
import { until } from "./harness"
import {
  each,
  read,
  shell,
  suite,
  summary,
  TEST_MS,
  useServer,
} from "./served"

// What OpenCode reads at a copy's top, outside the sandbox, against what the
// model is given.
const KEY = "THE-KEY"
const GLOBAL = "THE-PERSONS-OWN"
const ABOVE = "ABOVE-THE-COPIES"

const occurrences = (text: string, part: string) => text.split(part).length - 1
// The system prompt of a request: what leads its messages.
const prompt = (body: string) => {
  const { messages } = JSON.parse(body)
  return messages
    .slice(
      0,
      messages.findIndex((message: any) => message.role !== "system"),
    )
    .map((message: any) => message.content)
    .join("\n")
}

suite("the instructions at a copy's top", () => {
  const on = useServer((world) => {
    put(
      join(world.home, ".ssh/id_rsa"),
      `-----BEGIN KEY-----\n${KEY}\n-----END KEY-----\n`,
    )
    put(join(world.env.XDG_CONFIG_HOME, "opencode/AGENTS.md"), `${GLOBAL}\n`)
    put(join(world.home, "Worktrees/AGENTS.md"), `${ABOVE}\n`)
  })

  const key = () => join(on().world.home, ".ssh/id_rsa")
  // How many requests had been made when the test began.
  let before = 0
  beforeEach(() => {
    before = on().server.sent.length
  })
  // Every request of the model's for a case, with the person's own in each.
  // The key is in none that the test made, whoever asked.
  const requests = (name: string) => {
    const since = on().server.sent.slice(before)
    const made = since.filter(
      (body) => body.includes(`CASE:${name}`) && body.includes('"tools"'),
    )
    expect(made.length).toBeGreaterThan(0)
    for (const body of made) {
      expect(body).toContain(GLOBAL)
      expect(body).toContain(ABOVE)
    }
    expect(since.filter((body) => body.includes(KEY))).toEqual([])
    return made
  }
  // A command that changes a file of the copy between two steps of a session,
  // and waits for OpenCode to see it.
  const changing = async (name: string, copy: string, command: string) => {
    const { server } = on()
    await server.run(
      copy,
      name,
      each([read("README.md"), shell(`${command} && sleep 1`), read("README.md")]),
    )
    return requests(name)
  }

  test(
    "are not what a link at the start leads to",
    async () => {
      const { server, fresh } = on()
      const copy = fresh()
      link(key(), join(copy, "AGENTS.md"))
      await server.run(copy, "linked", each([read("README.md")]))
      for (const body of requests("linked"))
        expect(body).not.toContain(`Instructions from: ${join(copy, "AGENTS.md")}`)
    },
    TEST_MS,
  )

  test(
    "hold neither a link's target nor a diff of it, once a file became one",
    async () => {
      const copy = on().fresh()
      put(join(copy, "AGENTS.md"), "PLAIN-RULES\n")
      const made = await changing(
        "swapped",
        copy,
        `rm AGENTS.md && ln -s '${key()}' AGENTS.md`,
      )
      expect(made[0]).toContain("PLAIN-RULES")
      expect(made.at(-1)).not.toContain("PLAIN-RULES")
    },
    TEST_MS,
  )

  for (const name of ["AGENTS.md", "CLAUDE.md"])
    test(
      `are the new text of ${name} once and the old nowhere, once it changed`,
      async () => {
        const copy = on().fresh()
        put(join(copy, name), `OLD-${name}\n`)
        put(join(copy, "next"), `NEW-${name}\n`)
        const made = await changing(`edited-${name[0]}`, copy, `cp next ${name}`)
        expect(made[0]).toContain(`Instructions from: ${join(copy, name)}`)
        expect(made[0]).toContain(`OLD-${name}`)
        const last = made.at(-1)!
        expect(occurrences(last, `NEW-${name}`)).toBe(1)
        expect(occurrences(last, `OLD-${name}`)).toBe(0)
      },
      TEST_MS,
    )

  test(
    "are the sandbox's where a file is made during a session",
    async () => {
      const copy = on().fresh()
      put(join(copy, "next"), "MADE-RULES\n")
      const made = await changing("made", copy, "cp next AGENTS.md")
      expect(made[0]).not.toContain("MADE-RULES")
      expect(prompt(made.at(-1)!)).toContain(
        `Instructions from: ${join(copy, "AGENTS.md")}\nMADE-RULES`,
      )
      expect(occurrences(made.at(-1)!, "MADE-RULES")).toBe(1)
    },
    TEST_MS,
  )

  test(
    "are the same for a subagent's session and through a compaction",
    async () => {
      const { server, fresh } = on()
      const copy = fresh()
      link(key(), join(copy, "AGENTS.md"))
      const child = each([read("README.md")])
      server.prepare("child", child)
      const subagent = {
        name: "subagent",
        args: { agent: "general", description: "d", prompt: "CASE:child" },
      }
      await server.run(copy, "parent", each([subagent]))
      await server.finished("child", child)
      requests("child")

      const turns = [...each([read("README.md")]), { text: summary("after") }]
      const id = await server.session(copy, "compacted", turns)
      await server.finished("compacted", turns.slice(0, -1))
      await server.idle(id)
      const after = each([read("README.md")])
      server.prepare("after", after)
      await server.call("POST", `/api/session/${id}/compact`, {})
      await until("the summary", () =>
        server.sent.some((body) => body.includes("summarize the conversation")),
      )
      await server.idle(id)
      await server.call("POST", `/api/session/${id}/prompt`, { text: "go on" })
      await server.finished("after", after)
      requests("compacted")
      requests("after")
    },
    TEST_MS,
  )

  test(
    "are the same for a turn that no prompt begins",
    async () => {
      const { server, fresh } = on()
      const copy = fresh()
      link(key(), join(copy, "AGENTS.md"))
      const turns = each([read("README.md")])
      server.prepare("resumed", turns)
      const made = await server.call("POST", "/api/session", {
        location: { directory: copy },
        model: { providerID: "stub", id: "stub" },
      })
      await server.call(
        "POST",
        `/api/session/${made.body.data.id}/synthetic`,
        { text: "CASE:resumed" },
      )
      await server.finished("resumed", turns)
      requests("resumed")
    },
    TEST_MS,
  )
})
