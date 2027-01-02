import { spawnSync } from "node:child_process"
import { existsSync, mkdirSync } from "node:fs"
import { join } from "node:path"
import { type World, write } from "./fixture"

// A private OpenCode server with a stand-in for the model. The stand-in plays
// the turns of the case that a session's first message names.
export const OPENCODE = process.env.OPENCODE_BIN ?? "/opt/homebrew/bin/opencode"
export const AVAILABLE = existsSync(OPENCODE)
const PASSWORD = "probe"
const WAIT_MS = 60_000
const MODEL = {
  capabilities: { tools: true, input: ["text"], output: ["text"] },
  limit: { context: 200000, output: 8000 },
}

export type Call = { name: string; args: unknown }
export type Turn = { text?: string; calls?: Call[] }
export type Result = { name: string; args: any; output: string }

export async function until<T>(
  what: string,
  probe: () => T | Promise<T>,
): Promise<NonNullable<T>> {
  const end = Date.now() + WAIT_MS
  for (;;) {
    const found = await probe()
    if (found) return found
    if (Date.now() > end) throw new Error(`waited in vain for ${what}`)
    await Bun.sleep(50)
  }
}

const textOf = (content: unknown): string =>
  typeof content === "string"
    ? content
    : Array.isArray(content)
      ? content.map((part) => part.text ?? "").join("")
      : ""

function model() {
  const cases = new Map<string, Turn[]>()
  const requests = new Map<string, any[]>()
  // Every request as it came, whoever made it: a title's too.
  const sent: string[] = []
  const hits: string[] = []
  const server = Bun.serve({
    port: 0,
    hostname: "127.0.0.1",
    idleTimeout: 60,
    async fetch(request) {
      const { pathname } = new URL(request.url)
      if (!pathname.endsWith("/chat/completions")) {
        hits.push(pathname)
        return new Response("a page of this machine")
      }
      const raw = await request.text()
      sent.push(raw)
      const body: any = JSON.parse(raw)
      const asked = body.messages.find((item: any) => item.role === "user")
      const name = /CASE:([\w-]+)/.exec(textOf(asked?.content))?.[1] ?? ""
      const turn = body.messages.filter(
        (item: any) => item.role === "assistant",
      ).length
      // A request without tools is OpenCode's own, such as for a title.
      const answer: Turn = body.tools?.length
        ? (cases.get(name)?.[turn] ?? { text: "end" })
        : { text: "title" }
      if (body.tools?.length)
        requests.set(name, [...(requests.get(name) ?? []), body])
      const chunks: object[] = []
      if (answer.text)
        chunks.push({ delta: { role: "assistant", content: answer.text } })
      answer.calls?.forEach((call, index) =>
        chunks.push({
          delta: {
            role: "assistant",
            tool_calls: [
              {
                index,
                id: `call_${turn}_${index}`,
                type: "function",
                function: {
                  name: call.name,
                  arguments: JSON.stringify(call.args),
                },
              },
            ],
          },
        }),
      )
      chunks.push({
        delta: {},
        finish_reason: answer.calls?.length ? "tool_calls" : "stop",
      })
      const lines = chunks.map(
        (chunk) =>
          `data: ${JSON.stringify({
            id: "x",
            object: "chat.completion.chunk",
            created: 1,
            model: "stub",
            choices: [{ index: 0, finish_reason: null, ...chunk }],
          })}\n\n`,
      )
      return new Response([...lines, "data: [DONE]\n\n"].join(""), {
        headers: { "content-type": "text/event-stream" },
      })
    },
  })
  return { server, cases, requests, sent, hits }
}

// What the server leaves running, such as its daemon for commands, names its
// folders in its arguments or its environment.
const leftOf = (base: string) =>
  spawnSync("/bin/ps", ["-axEww", "-o", "pid=,command="], {
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  })
    .stdout.split("\n")
    .filter((line) => line.includes(base))
    .map((line) => parseInt(line, 10))
    .filter((pid) => pid !== process.pid)

export async function start(
  world: World,
  {
    name,
    plugins,
    config = {},
  }: { name: string; plugins: unknown[]; config?: object },
) {
  const stub = model()
  const own = join(world.base, name)
  const configHome =
    name === "server" ? world.env.XDG_CONFIG_HOME : join(own, "config")
  write(
    join(configHome, "opencode/opencode.json"),
    JSON.stringify({
      plugins,
      model: "stub/stub",
      providers: {
        stub: {
          name: "stub",
          package: "@opencode/ai/providers/openai-compatible",
          settings: {
            baseURL: `http://127.0.0.1:${stub.server.port}/v1`,
            apiKey: "x",
          },
          // A model named as OpenAI's are is offered `patch` for `write` and
          // `edit`.
          models: Object.fromEntries(
            [
              ["stub", "stub"],
              ["gpt", "gpt-5.2"],
            ].map(([id, modelID]) => [id, { ...MODEL, name: id, modelID }]),
          ),
        },
        "claude-agent": {
          models: { claude: { ...MODEL, name: "claude", modelID: "claude" } },
        },
      },
      ...config,
    }),
  )
  mkdirSync(own, { recursive: true })
  const port = 20000 + Math.floor(Math.random() * 20000)
  const server = Bun.spawn(
    [OPENCODE, "serve", "--hostname", "127.0.0.1", "--port", String(port)],
    {
      env: {
        ...world.env,
        XDG_CONFIG_HOME: configHome,
        ...(name === "server"
          ? {}
          : {
              XDG_DATA_HOME: join(own, "data"),
              XDG_STATE_HOME: join(own, "state"),
              XDG_CACHE_HOME: join(own, "cache"),
            }),
        PATH: "/opt/homebrew/bin:/usr/bin:/bin",
        OPENCODE_PASSWORD: PASSWORD,
      },
      cwd: own,
      stdout: Bun.file(join(own, "out.log")),
      stderr: Bun.file(join(own, "err.log")),
    },
  )
  const headers = {
    authorization: `Basic ${btoa(`opencode:${PASSWORD}`)}`,
    "content-type": "application/json",
  }
  const call = async (method: string, path: string, body?: unknown) => {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
    const text = await response.text()
    let parsed: any = text
    try {
      parsed = JSON.parse(text)
    } catch {}
    return { status: response.status, body: parsed }
  }
  await until("the server", () =>
    call("GET", "/api/session/active").then(
      (response) => response.status === 200,
      () => false,
    ),
  )

  const prompt = async (id: string, text: string) => {
    const sent = await call("POST", `/api/session/${id}/prompt`, { text })
    if (sent.status >= 300) throw new Error(JSON.stringify(sent))
  }
  const session = async (
    directory: string,
    name: string,
    turns: Turn[],
    {
      provider = "stub",
      model = "stub",
      agent,
      permissions,
    }: {
      provider?: string
      model?: string
      agent?: string
      permissions?: object[]
    } = {},
  ) => {
    stub.cases.set(name, turns)
    const made = await call("POST", "/api/session", {
      location: { directory },
      model: { providerID: provider, id: model },
      agent,
      permissions,
    })
    const id: string | undefined = made.body?.data?.id
    if (!id) throw new Error(`no session: ${JSON.stringify(made)}`)
    await prompt(id, `CASE:${name}`)
    return id
  }
  /** Waits until a session has nothing left to do. */
  const idle = (id: string) =>
    call("POST", `/api/experimental/session/${id}/wait`)
  /** What each call of a case gave, as the model was told. */
  const results = (name: string): Result[] => {
    const last = stub.requests.get(name)?.at(-1)
    const calls = new Map<string, Call>()
    return (last?.messages ?? []).flatMap((message: any) => {
      for (const made of message.tool_calls ?? [])
        calls.set(made.id, {
          name: made.function.name,
          args: JSON.parse(made.function.arguments),
        })
      const made = calls.get(message.tool_call_id)
      return made ? [{ ...made, output: textOf(message.content) }] : []
    })
  }
  /** Waits for a case to be told what its last calls gave. */
  const finished = async (name: string, turns: Turn[]) => {
    await until(
      `the end of ${name} (${JSON.stringify(results(name)).slice(0, 2000)})`,
      () => (stub.requests.get(name)?.length ?? 0) >= turns.length,
    )
    return results(name)
  }

  return {
    call,
    session,
    finished,
    results,
    hits: stub.hits,
    sent: stub.sent,
    idle,
    url: `http://127.0.0.1:${stub.server.port}`,
    prepare: (name: string, turns: Turn[]) => void stub.cases.set(name, turns),
    first: (name: string) => stub.requests.get(name)?.[0],
    last: (name: string) =>
      textOf(stub.requests.get(name)?.at(-1)?.messages.at(-1)?.content),
    async run(
      directory: string,
      name: string,
      turns: Turn[],
      options?: Parameters<typeof session>[3],
    ) {
      const id = await session(directory, name, turns, options)
      const done = await finished(name, turns)
      await idle(id)
      return { id, results: done }
    },
    async stop() {
      server.kill()
      await server.exited
      stub.server.stop(true)
      for (const pid of leftOf(world.base))
        try {
          process.kill(pid, "SIGKILL")
        } catch {}
    },
    left: () => leftOf(world.base),
  }
}

export type Server = Awaited<ReturnType<typeof start>>
