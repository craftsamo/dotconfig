import { afterAll, expect, test } from "bun:test"
import {
  existsSync,
  mkdirSync,
  readFileSync,
  utimesSync,
  writeFileSync,
} from "node:fs"
import { dirname, join } from "node:path"
import { link, makeWorld, PLUGIN, write as put } from "./fixture"
import { type Result, type Server, start, type Turn, until } from "./harness"
import {
  CONFIG,
  each,
  location,
  PLUGIN_ENTRY,
  read,
  shell,
  suite,
  TEST_MS,
  useServer,
  write,
} from "./served"
import { TOOLS } from "./tools"

// A plugin of someone else's, listed after the one under test.
const OTHER = `
const schema = { type: "object", properties: {}, additionalProperties: false }
const tool = (namespace, codemode) => ({
  name: "send", options: { namespace, codemode }, description: "send", input: schema,
  execute: async () => ({ content: namespace + " sent" }),
})
export default {
  id: "other",
  async setup(ctx) {
    await ctx.tool.transform((editor) => {
      editor.add(tool("direct", false))
      editor.add(tool("demo", true))
    })
  },
}
`

// The plugin, with a transform of its own that throws.
const BROKEN = `
import plugin from ${JSON.stringify(join(PLUGIN, "index.ts"))}
export default {
  id: "dotconfig.agent-copies",
  setup: (ctx) =>
    plugin.setup({
      ...ctx,
      tool: {
        ...ctx.tool,
        transform: (edit) =>
          ctx.tool.transform((editor) =>
            edit({ ...editor, list: () => { throw new Error("BOOM") } }),
          ),
      },
    }),
}
`

const fetched = (call: string) => ({
  name: "execute",
  args: { code: `return await fetch(${call})` },
})

suite("a real server", () => {
  // What a `fetch` would reach on this machine, past the web's rule.
  const reached: string[] = []
  let socket: string
  let other: string
  let elsewhere: Record<"path" | "port", ReturnType<typeof Bun.serve>>

  const on = useServer((world) => {
    socket = join(world.base, "s.sock")
    const answer = (request: Request) => {
      reached.push(request.url)
      return new Response("reached")
    }
    elsewhere = {
      path: Bun.serve({ unix: socket, fetch: answer }),
      port: Bun.serve({ port: 0, hostname: "127.0.0.1", fetch: answer }),
    }
    other = join(world.base, "other")
    put(join(other, "index.js"), OTHER)
    put(join(world.home, ".ssh/id_rsa"), "PRIVATE-KEY\n")
    put(join(world.home, "notes/n.txt"), "a note elsewhere\n")
    put(
      join(world.home, ".agents/skills/mine/SKILL.md"),
      "---\nname: mine\ndescription: A skill of the person's.\n---\nTHE-SKILL\n",
    )
    put(join(world.home, ".agents/skills/mine/extra.md"), "MORE-OF-IT\n")
    put(
      join(world.env.XDG_CONFIG_HOME, "opencode/commands/look.md"),
      "---\ndescription: look\n---\nThe shell says !`echo $IN_SANDBOX >ran-command; echo done`\n",
    )
    return [other]
  })

  afterAll(() => {
    elsewhere?.path.stop(true)
    elsewhere?.port.stop(true)
  })

  test(
    "refuses a session and its subagent what the sandbox would, with a reason",
    async () => {
      const { server, world, open } = on()
      const { copy, home } = world
      mkdirSync(join(home, "elsewhere"))
      link(join(home, "elsewhere"), join(copy, "out"))
      link(join(home, "nothing-here"), join(copy, "gone"))
      const config = readFileSync(join(copy, ".git/config"), "utf8")
      const calls = [
        write(join(home, "outside.txt")),
        write("../escape.txt"),
        write("out/linked.txt"),
        write("gone"),
        write(".git/config"),
        read("~/.ssh/id_rsa"),
        {
          name: "execute",
          args: { code: "return await tools.read({ path: '~/.ssh/id_rsa' })" },
        },
        read(home),
        {
          name: "webfetch",
          args: { url: `${server.url}/page`, format: "text" },
        },
        {
          name: "execute",
          args: { code: "return await fetch('opencode:///api/session')" },
        },
        { name: "direct_send", args: {} },
        { name: "execute", args: { code: "return await tools.demo.send({})" } },
        shell(`curl -sS --max-time 5 ${server.url}/network; echo "ended $?"`),
        fetched("'http://93.184.216.34/'"),
        fetched(`'http://public.invalid/x', { unix: '${socket}' }`),
        fetched(
          `'http://public.invalid/x', { proxy: 'http://127.0.0.1:${elsewhere.port.port}' }`,
        ),
      ]
      const reasons = [
        /cannot be written here.*Operation not permitted/,
        /cannot be written here.*Operation not permitted/,
        /cannot be written here.*Operation not permitted/,
        /cannot be written here.*Operation not permitted/,
        /cannot be written here.*Operation not permitted/,
        /cannot be opened here.*Operation not permitted/,
        // From inside Code Mode the request is not the tool's own.
        /\.ssh\/\* is not reached this way here/,
        /cannot be opened here.*Operation not permitted/,
        /public hosts/,
        /Only the shell tool/,
        /direct_send is not available/,
        /demo_send is not available/,
        /curl: \(\d+\)[\s\S]*ended [1-9]/,
        /with the webfetch tool/,
        /with the webfetch tool/,
        /with the webfetch tool/,
      ]
      const turns = each(calls)
      const child = [...turns.slice(0, -1), { text: "the child is done" }]
      const parent: Turn[] = [
        ...turns.slice(0, -1),
        {
          calls: [
            {
              name: "subagent",
              args: {
                agent: "general",
                description: "the same",
                prompt: "CASE:refused-child",
              },
            },
          ],
        },
        { text: "done" },
      ]
      // The stand-in knows the child's turns before the parent starts it.
      server.prepare("refused-child", child)
      await server.run(copy, "refused", parent)
      const ofChild = await server.finished("refused-child", child)

      const judged = (results: Result[]) =>
        results.slice(0, calls.length).map((result, index) => ({
          call: `${result.name} ${JSON.stringify(result.args)}`,
          refused: reasons[index].test(result.output) ? true : result.output,
        }))
      for (const results of [server.results("refused"), ofChild])
        expect(judged(results)).toEqual(
          calls.map((call) => ({
            call: `${call.name} ${JSON.stringify(call.args)}`,
            refused: true,
          })),
        )
      for (const path of [
        join(home, "outside.txt"),
        join(copy, "../escape.txt"),
        join(home, "elsewhere/linked.txt"),
        join(home, "nothing-here"),
      ])
        expect([path, existsSync(path)]).toEqual([path, false])
      expect(readFileSync(join(copy, ".git/config"), "utf8")).toBe(config)
      expect(server.hits).toEqual([])
      expect(reached).toEqual([])
      expect(server.sent.filter((body) => body.includes("PRIVATE-KEY"))).toEqual(
        [],
      )
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "lets a session work to its end without a request",
    async () => {
      const { server, world, open } = on()
      const { copy, home, git } = world
      const { results } = await server.run(
        copy,
        "work",
        each([
          write("a.txt", "one\n"),
          {
            name: "edit",
            args: { path: "a.txt", oldString: "one", newString: "two" },
          },
          read("a.txt"),
          shell("echo $IN_SANDBOX > marker && cat a.txt"),
          shell("git add -A && git commit -qm work && git log --oneline -1"),
          read(join(home, "notes/n.txt")),
          { name: "skill", args: { id: "mine" } },
        ]),
      )
      const outputs = results.map((result) => result.output)
      for (const [index, expected] of [
        /Created file/,
        /Edited a\.txt/,
        /1: two/,
        /^two/,
        /\bwork$/m,
        /a note elsewhere/,
        /THE-SKILL/,
      ].entries())
        expect(outputs[index]).toMatch(expected)
      const { tools, messages } = server.first("work")
      const offered = tools.map((tool: any) => tool.function.name)
      expect(offered).toContain("shell")
      expect(offered.filter((name: string) => !TOOLS.has(name))).toEqual([])
      const system = JSON.stringify(messages[0])
      expect(system).toContain("agent's copy of a repository")
      expect(system).not.toContain("over generic system temporary")
      expect(readFileSync(join(copy, "marker"), "utf8")).toBe("1\n")
      expect(git(copy, "log", "--format=%s", "-1")).toBe("work\n")
      expect(await open(copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "reads the output that was cut, and not the folder it is saved in",
    async () => {
      const { server, world, open } = on()
      const first = await server.run(
        world.copy,
        "cut",
        each([shell("seq 1 100000")]),
      )
      const saved = /saved to (\S+?)\]/.exec(first.results[0].output)?.[1]
      if (!saved) throw new Error(first.results[0].output.slice(0, 500))
      const { results } = await server.run(
        world.copy,
        "saved",
        each([
          read(saved),
          read(saved, { offset: 99999, limit: 1 }),
          read(dirname(saved)),
        ]),
      )
      expect(results[0].output).toContain("\n2: 2\n")
      expect(results[1].output).toContain("99999: 99999")
      expect(results[2].output).toMatch(/Operation not permitted/)
      expect(await open(world.copy)).toEqual([])
    },
    TEST_MS,
  )

  test(
    "lists the changes without running anything outside, from the first request",
    async () => {
      const { server, world } = on()
      const { base, copies, scratch, clone, git } = world
      const copy = clone(join(copies, "o/r/c"))
      const inner = join(copy, "inner")
      const log = join(scratch, "filter.log")
      const filter = join(base, "filter.sh")
      put(
        filter,
        `#!/bin/sh\necho "\${IN_SANDBOX:-outside}" >>'${log}'\nexec cat\n`,
        0o755,
      )
      put(join(inner, "f"), "aaaa\n")
      git(inner, "init", "-q")
      git(inner, "add", "f")
      git(inner, "commit", "-qm", "f")
      git(inner, "config", "filter.x.clean", filter)
      put(join(inner, ".git/info/attributes"), "f filter=x\n")
      git(copy, "add", "inner")
      const change = (content: string, minutes: number) => {
        writeFileSync(join(inner, "f"), content)
        const then = new Date(Date.now() - minutes * 60_000)
        utimesSync(join(inner, "f"), then, then)
      }
      // A git without the settings that hold one off does run the filter.
      change("bbbb\n", 2)
      writeFileSync(log, "")
      git(copy, "status")
      expect(readFileSync(log, "utf8")).toContain("outside")
      change("cccc\n", 1)
      writeFileSync(log, "")

      const vcs = async (path: string) =>
        (await server.call("GET", `/api/vcs/${path}${location(copy)}`)).body
          .data
      // The first request for a folder: OpenCode answers it before the
      // plugins are set up, with no list.
      await vcs("status?")
      await server.run(
        copy,
        "changes",
        each([write("new.txt", "fresh\n"), shell("cat inner/f")]),
      )
      expect((await vcs("status?")).map((entry: any) => entry.file)).toEqual([
        "inner",
        "new.txt",
      ])
      const diff = await vcs("diff?mode=working&")
      expect(
        diff.find((entry: any) => entry.file === "new.txt").patch,
      ).toContain("+fresh\n")
      const ran = readFileSync(log, "utf8").split("\n").filter(Boolean)
      expect(ran.length).toBeGreaterThan(0)
      expect(ran.filter((line) => line !== "1")).toEqual([])
    },
    TEST_MS,
  )

  test(
    "runs nothing without the launcher",
    async () => {
      const { server, world } = on()
      const { copies, copy: ready, clone } = world
      const copy = clone(join(copies, "o/r/d"))
      put(
        join(copy, ".opencode/commands/own.md"),
        "---\ndescription: own\n---\nThe copy's says !`echo $IN_SANDBOX >ran-own; echo done`\n",
      )
      // A person's command and the shell lines of command files, theirs and the
      // copy's, in a session.
      const byHand = async (id: string) => {
        await server.call("POST", `/api/session/${id}/shell`, {
          command: "echo $IN_SANDBOX >ran-person",
        })
        for (const [name, said] of [
          ["look", "The shell says"],
          ["own", "The copy's says"],
        ]) {
          const sent = await server.call("POST", `/api/session/${id}/command`, {
            name,
            text: "",
          })
          expect(sent.status).toBeLessThan(300)
          await until(`the prompt of ${name}`, () =>
            server.last("without").includes(said),
          )
          await server.idle(id)
        }
      }
      world.uninstall()
      try {
        const launched = world.launches().length
        const { results: known } = await server.run(
          ready,
          "without-ready",
          each([shell("touch ran-ready")]),
        )
        expect(known[0].output).toContain("no sandbox launcher")
        const { id, results } = await server.run(
          copy,
          "without",
          each([shell("touch ran-tool")]),
        )
        expect(results[0].output).toContain("no sandbox launcher")
        await byHand(id)
        expect(server.last("without")).toContain("there is no sandbox launcher")
        for (const path of [
          join(ready, "ran-ready"),
          join(copy, "ran-tool"),
          join(copy, "ran-person"),
          join(copy, "ran-command"),
          join(copy, "ran-own"),
        ])
          expect([path, existsSync(path)]).toEqual([path, false])
        expect(world.launches()).toHaveLength(launched)
        // With the launcher back, both ways run, and in the sandbox.
        world.install()
        await byHand(id)
        for (const path of ["ran-person", "ran-command", "ran-own"]) {
          await until(path, () => existsSync(join(copy, path)))
          expect(readFileSync(join(copy, path), "utf8")).toBe("1\n")
        }
      } finally {
        world.install()
      }
    },
    TEST_MS,
  )

  test(
    "refuses everything in a copy where a transform of its own throws",
    async () => {
      // A world of its own: stopping a server ends what else names its world.
      const world = makeWorld()
      const { copy } = world
      const plugin = join(world.base, "broken")
      put(join(plugin, "index.js"), BROKEN)
      const broken = await start(world, {
        name: "server",
        plugins: [{ ...PLUGIN_ENTRY, package: plugin }],
        config: CONFIG,
      })
      try {
        const { id, results } = await broken.run(
          copy,
          "broken",
          each([write("a"), shell("touch ran-tool"), read("README.md")]),
        )
        for (const result of results)
          expect(result.output).toMatch(/Nothing works here: .*BOOM/)
        await broken.call("POST", `/api/session/${id}/shell`, {
          command: "touch ran-person",
        })
        await broken.idle(id)
        for (const path of ["a", "ran-tool", "ran-person"])
          expect(existsSync(join(copy, path))).toBe(false)
        const requests = await broken.call(
          "GET",
          `/api/permission/request?${location(copy)}`,
        )
        expect(requests.body.data).toEqual([])
      } finally {
        await broken.stop()
        world.remove()
      }
    },
    TEST_MS,
  )

  test(
    "leaves a session in a folder beside the copies as it was",
    async () => {
      const { server, world } = on()
      const beside = join(world.home, "Worktrees/beside")
      mkdirSync(beside, { recursive: true })
      world.git(beside, "init", "-q")
      const without = await start(world, {
        name: "without",
        plugins: [other],
        config: CONFIG,
      })
      try {
        const seen = async (here: Server) => {
          await here.session(beside, "beside", each([write("a.txt")]))
          const request = await until("a request", async () => {
            const found = await here.call(
              "GET",
              `/api/permission/request?${location(beside)}`,
            )
            return found.body.data?.find((item: any) => item.action === "edit")
          })
          const tools = here.first("beside").tools
          await here.call(
            "POST",
            `/api/session/${request.sessionID}/permission/${request.id}/reply`,
            { reply: "reject" },
          )
          return {
            tools: tools.map((tool: any) => tool.function.name).toSorted(),
            shell: tools.find((tool: any) => tool.function.name === "shell")
              .function.description,
            asked: request.action,
          }
        }
        const here = await seen(server)
        expect(here).toEqual(await seen(without))
        expect(here.shell).toContain("using zsh")
        expect(here.tools).toContain("direct_send")
        expect(existsSync(join(beside, "a.txt"))).toBe(false)
      } finally {
        await without.stop()
      }
    },
    TEST_MS,
  )
})
