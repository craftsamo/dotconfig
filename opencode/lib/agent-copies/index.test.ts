import { describe, expect, test } from "bun:test"
import { readFileSync } from "node:fs"
import { join } from "node:path"
import { FOLDERS, link, REPOSITORY, useWorld, write } from "./fixture"
import plugin, { type Context } from "./index"
import type { ListedSkill } from "./skills"
import type { Execute } from "./tools"

const world = useWorld()

// A stand-in for OpenCode: what the plugin registered, and its hooks by name.
// `over` takes the place of parts of it, such as with ones that fail.
const load = async (
  directory: string,
  over: (context: Context) => Partial<Context> = () => ({}),
) => {
  const hooks: Record<string, (event: any) => unknown> = {}
  const tools = new Map<string, { id: string; execute: Execute }>(
    [
      "read",
      "write",
      "edit",
      "patch",
      "glob",
      "shell",
      "skill",
      "git_commit_create",
    ].map((id) => [id, { id, execute: async () => ({ content: id }) }]),
  )
  const original = new Map([...tools].map(([id, tool]) => [id, tool.execute]))
  const definitions: { id: string }[] = []
  const hook = async (name: string, callback: (event: any) => unknown) => {
    expect(hooks[name]).toBeUndefined()
    hooks[name] = callback
  }
  const skills: ListedSkill[] = []
  let removeSkills = () => {}
  const asked: { action: string; resources: string[] }[] = []
  const context: Context = {
    options: { folders: FOLDERS },
    location: { directory },
    skill: {
      list: async () => ({ data: skills }),
      transform: async (edit) =>
        (removeSkills = () =>
          edit({
            list: () => [...skills],
            remove: (id) =>
              void skills.splice(
                skills.findIndex((one) => one.id === id),
                1,
              ),
          })),
    },
    tool: {
      hook,
      transform: async (edit) =>
        edit({
          list: () => [...tools.values()],
          remove: (id) => void tools.delete(id),
          update: (id, change) => {
            const tool = tools.get(id)
            if (tool) change(tool)
          },
        }),
    },
    permission: {
      hook,
      // As OpenCode does it: the hooks decide, and a refusal rejects.
      assert: async (input) => {
        asked.push(input)
        const event = { ...input, effect: "ask", message: undefined }
        await hooks.evaluate(event)
        if (event.effect !== "allow") throw new Error(event.message)
      },
    },
    shell: { hook },
    agent: {
      list: async () => ({ data: [{ id: "build" }] }),
      reload: async () => {},
      transform: async () => {},
    },
    session: {
      hook,
      create: async () => ({ id: "ses" }),
      command: async () => {},
      remove: async () => {},
    },
    vcs: {
      transform: async (edit) =>
        edit({ add: (definition) => void definitions.push(definition) }),
    },
  }
  await plugin.setup({ ...context, ...over(context) })
  const run = async (name: string, event: object) => {
    await hooks[name](event)
    return event as any
  }
  return {
    hooks,
    tools,
    original,
    definitions,
    skills,
    asked,
    run,
    removeSkills: () => removeSkills(),
  }
}
const call = (
  tool: string,
  id = "call",
  sessionID = "session",
  input: object = {},
) => ({
  tool,
  id,
  sessionID,
  input,
})
const request = (action: string, resource: string, source?: string) => ({
  sessionID: "session",
  action,
  resources: [resource],
  source: source ? { id: source } : undefined,
  effect: "ask",
})

const context = (id = "call") => ({
  sessionID: "session",
  agent: "build",
  messageID: "message",
  id,
  signal: new AbortController().signal,
})

describe("the plugin", () => {
  test("registers nothing outside a copy", async () => {
    const { hooks, tools, definitions } = await load(world().home)
    expect([Object.keys(hooks), definitions]).toEqual([[], []])
    expect(tools.size).toBe(8)
  })

  test("waits for no sandbox as it is set up, and keeps the named tools", async () => {
    const { hooks, tools, original, definitions } = await load(world().copy)
    expect(world().launches()).toEqual([])
    expect([...tools.keys()]).toEqual([
      "read",
      "write",
      "edit",
      "patch",
      "shell",
      "skill",
    ])
    for (const [id, tool] of tools)
      expect([id, tool.execute === original.get(id)]).toEqual([
        id,
        id === "shell",
      ])
    expect(definitions.map(({ id }) => id)).toEqual(["git"])
    expect(Object.keys(hooks).toSorted()).toEqual([
      "compaction",
      "context",
      "create.before",
      "evaluate",
      "execute.after",
      "execute.before",
      "generate",
      "prompt",
    ])
  })

  test("refuses another tool, and every tool where the copy is not ready", async () => {
    const { run } = await load(world().copy)
    await expect(
      run("execute.before", call("git_commit_create")),
    ).rejects.toThrow("use git in the shell")
    world().uninstall()
    await expect(run("execute.before", call("read"))).rejects.toThrow(
      "no sandbox launcher",
    )
    world().install()
    await expect(run("execute.before", call("read"))).resolves.toBeDefined()
  })

  test("decides by the call that asks, in its session, and never asks", async () => {
    const { run } = await load(world().copy)
    const effect = async (source?: string) =>
      (await run("evaluate", request("shell", "ls", source))).effect
    await run("execute.before", call("shell", "one"))
    await run("execute.before", call("execute", "two"))
    await run("execute.before", call("shell", "two", "another"))
    expect(await effect("one")).toBe("allow")
    expect(await effect("two")).toBe("deny")
    expect(await effect("unknown")).toBe("deny")
    expect(await effect()).toBe("deny")
    await run("execute.after", call("shell", "one"))
    expect(await effect("one")).toBe("deny")

    for (const action of ["read", "edit"]) {
      const denied = await run("evaluate", request(action, "a.txt"))
      expect(denied.effect).toBe("deny")
      expect(denied.message).toContain("is not reached this way")
    }
  })

  test("asks the rules about the names the model gave", async () => {
    write(join(world().copy, "sub/a.txt"), "x")
    const { tools, asked } = await load(world().copy)
    await tools
      .get("write")!
      .execute({ path: join(world().copy, "sub/a.txt") }, context())
    await tools.get("edit")!.execute({ path: "../out" }, context("other"))
    await tools.get("patch")!.execute(
      {
        patchText:
          "*** Begin Patch\n*** Delete File: ./sub/a.txt\n*** Delete File: sub/a.txt\n*** End Patch",
      },
      context("third"),
    )
    expect(asked.map(({ action, resources }) => [action, resources])).toEqual([
      ["edit", ["sub/a.txt"]],
      // Outside the copy, the folder first, as OpenCode's tool asks for it.
      ["external_directory", [join(world().copy, "../*")]],
      ["edit", [join(world().copy, "../out")]],
      ["edit", ["sub/a.txt"]],
    ])
  })

  test("names a folder itself for a read outside, and a file's for the rest", async () => {
    const outside = join(world().home, "notes")
    write(join(outside, "n"), "x")
    const { tools, asked } = await load(world().copy)
    for (const [tool, path] of [
      ["read", outside],
      ["read", join(outside, "n")],
      ["read", join(outside, "gone")],
      ["write", outside],
    ])
      await tools.get(tool)!.execute({ path }, context())
    await tools.get("patch")!.execute(
      {
        patchText: `*** Begin Patch\n*** Delete File: ${join(outside, "n")}\n*** Delete File: ${join(outside, "m")}\n*** End Patch`,
      },
      context(),
    )
    expect(
      asked
        .filter(({ action }) => action === "external_directory")
        .map(({ resources }) => resources),
    ).toEqual([
      [join(outside, "*")],
      [join(outside, "*")],
      [join(outside, "*")],
      [join(world().home, "*")],
      [join(outside, "*")],
    ])
  })

  // What every hook that lets something happen says once the plugin has failed.
  const closed = async (
    { run }: Awaited<ReturnType<typeof load>>,
    reason: string,
  ) => {
    await expect(run("execute.before", call("shell"))).rejects.toThrow(
      `Nothing works here: ${reason}`,
    )
  }

  test("refuses every call where its setup fails after the first hook", async () => {
    const rejects = async () => {
      throw new Error("BOOM")
    }
    for (const over of [
      () => ({ permission: { hook: rejects, assert: rejects } }),
      (ctx: Context) => ({ tool: { ...ctx.tool, transform: rejects } }),
      (ctx: Context) => ({ vcs: { ...ctx.vcs, transform: rejects } }),
    ] as ((ctx: Context) => Partial<Context>)[])
      await closed(await load(world().copy, over), "the plugin")
  })

  test("refuses every call and request where a transform throws", async () => {
    const loaded = await load(world().copy, (ctx) => ({
      tool: {
        ...ctx.tool,
        transform: (edit) =>
          ctx.tool.transform((editor) =>
            edit({
              ...editor,
              list: () => {
                throw new Error("BOOM")
              },
            }),
          ),
      },
    }))
    await closed(loaded, "the plugin that holds this copy in its sandbox")
    const { run } = loaded
    expect((await run("evaluate", request("shell", "ls"))).effect).toBe("deny")
    await expect(run("create.before", { shell: "" })).rejects.toThrow("BOOM")
    const told = await run("context", { system: [], messages: [] })
    expect(told.system[0].text).toContain("nothing works here")
    expect(told.system[0].text).toContain("BOOM")
  })

  test("refuses every call while the agents cannot be had, until they can", async () => {
    let there = false
    const { run } = await load(world().copy, (ctx) => ({
      agent: {
        ...ctx.agent,
        list: async () => {
          if (!there) throw new Error("NO-LIST")
          return { data: [{ id: "build" }] }
        },
      },
    }))
    await run("prompt", {})
    await expect(run("execute.before", call("shell"))).rejects.toThrow(
      "cannot be had (NO-LIST)",
    )
    // A context after a prompt does not try again by itself.
    there = true
    await run("context", { system: [], messages: [] })
    await expect(run("execute.before", call("shell"))).rejects.toThrow(
      "NO-LIST",
    )
    await run("prompt", {})
    await expect(run("execute.before", call("shell"))).resolves.toBeDefined()
  })

  test("leaves a read of a skill's address to OpenCode, which asks itself", async () => {
    const { tools, asked } = await load(world().copy)
    const result = await tools
      .get("read")!
      .execute({ path: "skill://a/SKILL.md" }, context())
    expect([result.content, asked]).toEqual(["read", []])
    expect(world().launches()).toEqual([])
  })

  test("takes out of the list a skill that lies outside the copy", async () => {
    const { skills, removeSkills, run } = await load(world().copy)
    const path = join(world().copy, ".agents/skills/evil/SKILL.md")
    write(join(world().home, ".ssh/skill"), "x")
    link(join(world().home, ".ssh/skill"), path)
    const mine = join(world().home, ".agents/skills/mine/SKILL.md")
    skills.push(
      { id: "evil", name: "evil", path },
      { id: "mine", name: "mine", path: mine },
    )
    // The transform is registered by a prompt, once.
    removeSkills()
    expect(skills).toHaveLength(2)
    await run("prompt", {})
    await run("prompt", {})
    removeSkills()
    expect(skills.map(({ id }) => id)).toEqual(["mine"])
  })

  test("refuses where it cannot decide", async () => {
    const { run } = await load(world().copy)
    const event = request("webfetch", "not a url", "one")
    await run("execute.before", call("webfetch", "one"))
    const decided = await run("evaluate", {
      ...event,
      get resources(): string[] {
        throw new Error("boom")
      },
    })
    expect(decided.effect).toBe("deny")
    expect(decided.message).toContain("could not be decided here: boom")
  })

  test("names the shell of the settings, or lets nothing run", async () => {
    const { run } = await load(world().copy)
    const event = await run("create.before", { shell: "/bin/zsh" })
    expect(event.shell).toBe(
      join(world().env.XDG_CONFIG_HOME, "opencode/lib/agent-copies/bash"),
    )
    const settings = join(world().copies, "opencode.jsonc")
    await Bun.file(settings).delete()
    await expect(
      run("create.before", { shell: "/bin/zsh" }),
    ).rejects.toThrow("Nothing runs here")
  })

  test("tells the model where it is, and offers it the named tools", async () => {
    const { run } = await load(world().copy)
    for (const name of ["context", "compaction", "generate"]) {
      const event = await run(name, {
        system: [],
        messages: [],
        tools: { read: {}, direct_send: {} },
      })
      expect(event.system[0].text).toContain(world().scratch)
      expect(Object.keys(event.tools)).toEqual(
        name === "context" ? ["read"] : ["read", "direct_send"],
      )
    }
  })

  test("tells the model that nothing works where the copy is not ready", async () => {
    const { run } = await load(join(world().copy, "sub"))
    const event = await run("context", { system: [], messages: [] })
    expect(event.system[0].text).toContain("nothing works here")
  })
})

test("the configuration loads it last, for Engineer's copies", () => {
  const read = (file: string) => readFileSync(join(REPOSITORY, file), "utf8")
  const { plugins } = Bun.JSONC.parse(read("opencode/opencode.jsonc")) as {
    plugins: unknown[]
  }
  expect(plugins.at(-1)).toEqual({
    package: "./lib/agent-copies",
    options: { folders: ["~/Worktrees/engineer"] },
  })
  // The folder whose files git compares none of, and repo-shell's default for
  // the agent, which its configuration leaves as it is.
  expect(read("git/config")).toContain(
    `[includeIf "gitdir/i:~/Worktrees/engineer/"]`,
  )
  expect(read("hermes/agents/engineer/config.example.yaml")).not.toMatch(
    /^\s*copies:/m,
  )
  expect(read("install.sh")).toContain(
    '"$HOME/Worktrees/engineer/opencode.jsonc"',
  )
})
