import type { Sender, Session, WaitingContext, WaitingDeps } from "./runtime"
import { watchWaiting } from "./waiting"

const DIRECTORY = "/work/here"
export const RELAY = "https://relay.test"
export const NOW = 1_800_000_000_000

type Payload = Parameters<Sender["post"]>[1]

/** Claims outlive a test, so no two tests may share a request id. */
let requestCount = 0
const nextID = (prefix: string) => `${prefix}_${++requestCount}`

/** Lets every pending microtask chain run to its end. */
export const flush = () => new Promise<void>((done) => setTimeout(done, 0))

export function gate() {
  let open = () => {}
  const closed = new Promise<void>((done) => (open = done))
  return { open, closed }
}

export const session = (
  id: string,
  extra: Partial<Session> = {},
): Session => ({
  id,
  location: { directory: DIRECTORY },
  ...extra,
})

export function memoryStorage() {
  const values = new Map<string, unknown>()
  const storage = {
    get: async (key: string) => values.get(key),
    set: async (key: string, value: unknown) => {
      values.set(key, value)
    },
    remove: async (key: string) => {
      values.delete(key)
    },
    scan: async ({ prefix }: { prefix: string }) => ({
      entries: [...values]
        .filter(([key]) => key.startsWith(prefix))
        .map(([key, value]) => ({ key, value })),
    }),
  } as unknown as WaitingContext["storage"]
  return { values, storage }
}

type Config = {
  options?: Record<string, unknown>
  sessions?: Session[]
  /** Stored values of the official plugin's `phone:<sessionID>` keys. */
  phones?: Record<string, unknown>
}

export function fixture(config: Config = {}) {
  const { values, storage } = memoryStorage()
  for (const [id, value] of Object.entries(config.phones ?? {}))
    values.set(`phone:${id}`, value)

  const sessions = new Map(
    (config.sessions ?? [session("ses_main")]).map((item) => [item.id, item]),
  )
  const posts: { url: string; payload: Payload }[] = []
  const renewed = new Map<string, string>()
  const holds: { session?: Promise<void>; current?: Promise<void> } = {}
  const relay = { sent: true }
  const timers = new Set<{ run: () => void; ms: number }>()
  const subscribers: ((event: unknown) => void)[] = []
  const signals: AbortSignal[] = []
  const senderOptions: Parameters<WaitingDeps["createSender"]>[0][] = []

  const sender: Sender = {
    accept: (value) =>
      typeof value === "string" && value.startsWith(RELAY) ? value : undefined,
    current: async (url) => {
      await holds.current
      return renewed.get(url) ?? url
    },
    pair: async () => ({ publicKey: "" }),
    post: async (url, payload) => {
      posts.push({ url, payload })
      return { sent: relay.sent }
    },
  }

  const deps: WaitingDeps = {
    createSender: (options) => {
      senderOptions.push(options)
      return sender
    },
    now: () => NOW,
    schedule: (run, ms) => {
      const timer = { run, ms }
      timers.add(timer)
      return () => {
        timers.delete(timer)
      }
    },
  }

  const context = (directory = DIRECTORY): WaitingContext => ({
    options: config.options ?? {},
    location: { directory },
    storage,
    event: {
      subscribe: ({ signal }) => {
        const queue: unknown[] = []
        let wake = () => {}
        signals.push(signal)
        subscribers.push((event) => {
          queue.push(event)
          wake()
        })
        signal.addEventListener("abort", () => wake())
        return (async function* () {
          while (!signal.aborted) {
            while (queue.length > 0) yield queue.shift()
            await new Promise<void>((done) => (wake = done))
          }
        })()
      },
    },
    session: {
      get: async ({ sessionID }) => {
        await holds.session
        const found = sessions.get(sessionID)
        if (!found) throw new Error("no such session")
        return found
      },
    },
  })

  const send = async (event: unknown) => {
    for (const push of subscribers) push(event)
    await flush()
  }
  const emit = (type: string, data: unknown) =>
    send({ id: nextID("evt"), type, data })

  return {
    values,
    posts,
    renewed,
    holds,
    relay,
    timers,
    signals,
    senderOptions,
    deps,
    context,
    send,
    emit,
    start: (directory?: string) => watchWaiting(context(directory), deps),
    /**
     * Runs the armed timers in order, the oldest `count` or all of them,
     * skipping any an earlier one cancels.
     */
    expire: async (count = Infinity) => {
      for (const timer of timers) {
        if (count-- <= 0) break
        timers.delete(timer)
        timer.run()
      }
      await flush()
    },
    permission: async (
      sessionID = "ses_main",
      action = "bash",
      resources: string[] = ["git push"],
    ) => {
      const id = nextID("per")
      await emit("permission.asked", { id, sessionID, action, resources })
      return id
    },
    question: async (
      sessionID = "ses_main",
      fields: object[] = [{ title: "Branch", description: "Which branch?" }],
      metadata: object = { kind: "question" },
    ) => {
      const id = nextID("frm")
      await emit("form.created", {
        form: { id, sessionID, title: "Questions", metadata, fields },
      })
      return id
    },
  }
}
