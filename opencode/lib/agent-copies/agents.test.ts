import { describe, expect, test } from "bun:test"
import { type Agent, type AgentEditor, type AgentHost, Agents } from "./agents"

type Full = Agent & Record<string, unknown>

// OpenCode as far as the agents go: the reference folder's list, and what the
// copy's agents become when its transforms run.
const host = (reference: Full[], copy: Full[]) => {
  const done: string[] = []
  let transform: ((editor: AgentEditor) => void) | undefined
  const agents = new Map(copy.map((agent) => [agent.id, { ...agent }]))
  const editor: AgentEditor = {
    list: () => [...agents.values()],
    remove: (id) => void agents.delete(id),
    update: (id, change) => {
      const agent = agents.get(id) ?? { id, permissions: ["default"] }
      agents.set(id, agent)
      change(agent)
    },
  }
  const opencode: AgentHost = {
    agent: {
      list: async ({ location }) => {
        done.push(`list ${location.directory}`)
        return { data: structuredClone(reference) }
      },
      reload: async () => {
        done.push("reload")
        transform?.(editor)
      },
      transform: async (edit) => {
        done.push("register")
        transform = edit
        edit(editor)
      },
    },
    session: {
      create: async () => {
        done.push("create")
        return { id: "s" }
      },
      command: async () => {
        done.push("wait")
        throw { _tag: "Command.NotFoundError" }
      },
      remove: async () => void done.push("remove"),
    },
  }
  return { opencode, agents, done }
}

const theirs = [{ id: "build", permissions: ["deny"], system: "mine" }]
const copys = [
  {
    id: "build",
    permissions: ["deny", "allow"],
    model: "other",
    system: "theirs",
  },
  { id: "free", permissions: ["allow"] },
]

describe("the agents of a copy", () => {
  test("are the folder of the copies' own, whole, and no others", async () => {
    const { opencode, agents } = host(
      [...theirs, { id: "gone", permissions: [] }],
      copys,
    )
    await new Agents(opencode, "/copies").settle()
    expect([...agents.values()]).toEqual([
      ...theirs,
      { id: "gone", permissions: [] },
    ])
  })

  test("wait for that folder only where its list differs", async () => {
    const reference = structuredClone(theirs)
    const { opencode, agents, done } = host(reference, copys)
    const kept = new Agents(opencode, "/copies")
    await Promise.all([kept.settle(), kept.settle()])
    const read = "list /copies"
    expect(done).toEqual([
      read,
      "create",
      "wait",
      "remove",
      read,
      "register",
      read,
    ])
    done.length = 0
    reference[0].system = "changed"
    await kept.settle()
    expect(done).toEqual([read, "create", "wait", "remove", read, "reload"])
    expect(agents.get("build")?.system).toBe("changed")
  })

  test("are not settled where the list cannot be had, and are tried again", async () => {
    const reference: Full[] = []
    const { opencode, done } = host(reference, copys)
    const kept = new Agents(opencode, "/copies")
    await expect(kept.settle()).rejects.toThrow("the list is empty")
    expect(done).not.toContain("register")
    opencode.session.command = async () => {
      throw new Error("BOOM")
    }
    await expect(kept.settle()).rejects.toThrow("BOOM")
    // The session of a failed wait is removed too.
    expect(done.at(-1)).toBe("remove")
    opencode.session.command = async () => {}
    reference.push(...theirs)
    await kept.settle()
    expect(done).toContain("register")
  })
})
