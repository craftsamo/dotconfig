import { afterEach, describe, expect, spyOn, test } from "bun:test"
import { fixture, flush, gate, NOW, RELAY, session } from "./fixture"

const DAY_MS = 24 * 60 * 60_000
const MAIN = `${RELAY}/main`
const stored = (url: string, savedAt = NOW) => ({ url, savedAt })

/** A started watcher for a session the phone prompted. */
function watching(config: Parameters<typeof fixture>[0] = {}) {
  const f = fixture({
    sessions: [session("ses_main", { title: "Fix the build" })],
    phones: { ses_main: stored(MAIN) },
    ...config,
  })
  return { ...f, stop: f.start() }
}

const warnings = spyOn(console, "warn").mockImplementation(() => {})
afterEach(() => warnings.mockClear())

describe("answered or not", () => {
  test("an answer in time sends nothing", async () => {
    const f = watching()
    const permission = await f.permission()
    await f.emit("permission.replied", {
      sessionID: "ses_main",
      requestID: permission,
    })
    const replied = await f.question()
    await f.emit("form.replied", { id: replied, sessionID: "ses_main" })
    const cancelled = await f.question()
    await f.emit("form.cancelled", { id: cancelled, sessionID: "ses_main" })
    expect(f.timers.size).toBe(0)
    await f.expire()
    expect(f.posts).toEqual([])
  })

  test("an unanswered permission sends once", async () => {
    const f = watching()
    await f.permission()
    expect(f.posts).toEqual([])
    await f.expire()
    await f.expire()
    expect(f.posts).toEqual([
      {
        url: MAIN,
        payload: {
          title: "Fix the build",
          body: "Needs permission: bash — git push",
          sessionID: "ses_main",
          status: "succeeded",
        },
      },
    ])
  })

  test("a wildcard or missing resource is left out", async () => {
    const f = watching()
    await f.permission("ses_main", "edit", ["*"])
    await f.expire()
    await f.permission("ses_main", "webfetch", [])
    await f.expire()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Needs permission: edit",
      "Needs permission: webfetch",
    ])
  })

  test("an unanswered question sends once", async () => {
    const f = watching({ sessions: [session("ses_main")] })
    await f.question()
    await f.expire()
    expect(f.posts.map((post) => post.payload)).toEqual([
      {
        title: "OpenCode",
        body: "Question: Which branch?",
        sessionID: "ses_main",
        status: "succeeded",
      },
    ])
  })

  test("a question falls back to the field's title, then the form's", async () => {
    const f = watching()
    await f.question("ses_main", [{ title: "Pick\n  a   branch" }])
    await f.expire()
    await f.question("ses_main", [{}])
    await f.expire()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Question: Pick a branch",
      "Question: Questions",
    ])
  })

  test("a form that is no question is ignored", async () => {
    const f = watching()
    await f.question("ses_main", [{ title: "Token" }], { kind: "auth" })
    await f.question("ses_main", [{ title: "Token" }], {})
    expect(f.timers.size).toBe(0)
    await f.expire()
    expect(f.posts).toEqual([])
  })

  test.each([
    "session.execution.succeeded",
    "session.execution.failed",
    "session.execution.interrupted",
  ])("%s settles permissions, not a question left open", async (type) => {
    const f = watching()
    await f.permission()
    await f.question()
    await f.emit(type, { sessionID: "ses_main" })
    await f.expire()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Question: Which branch?",
    ])
  })

  test.each([
    "session.deleted",
    "session.archived",
  ])("%s settles the session's requests only", async (type) => {
    const f = watching({
      sessions: [session("ses_main"), session("ses_other")],
      phones: { ses_main: stored(MAIN), ses_other: stored(`${RELAY}/other`) },
    })
    await f.permission()
    await f.question()
    await f.permission("ses_other")
    await f.emit(type, { sessionID: "ses_main" })
    await f.expire()
    expect(f.posts.map((post) => post.url)).toEqual([`${RELAY}/other`])
  })

  test("an unreadable event does not end the loop", async () => {
    const f = watching()
    await f.send(null)
    await f.send("text")
    await f.send({
      get type(): string {
        throw new Error("broken")
      },
    })
    await f.emit("permission.asked", undefined)
    await f.emit("form.created", {})
    await f.emit("permission.replied", null)
    await f.permission()
    await f.expire()
    expect(f.posts).toHaveLength(1)
  })
})

describe("folding", () => {
  test("requests of one session share a push; a later one sends again", async () => {
    const f = watching()
    await f.permission()
    await f.question()
    expect(f.timers.size).toBe(2)
    await f.expire()
    await f.question()
    await f.expire()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Needs permission: bash — git push (+1 more)",
      "Question: Which branch?",
    ])
  })

  test("a request arriving while a push is prepared joins it", async () => {
    const f = watching()
    const lookup = gate()
    f.holds.session = lookup.closed
    await f.permission()
    await f.expire()
    await f.question()
    lookup.open()
    await flush()
    expect(f.timers.size).toBe(0)
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Needs permission: bash — git push (+1 more)",
    ])
  })

  test("a younger request keeps its own wait when the due one is answered", async () => {
    const f = watching()
    const lookup = gate()
    f.holds.current = lookup.closed
    const due = await f.permission()
    await f.question()
    await f.expire(1)
    await f.emit("permission.replied", {
      sessionID: "ses_main",
      requestID: due,
    })
    lookup.open()
    await flush()
    expect(f.posts).toEqual([])
    expect(f.timers.size).toBe(1)
    await f.expire()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Question: Which branch?",
    ])
  })

  test("a long resource keeps the suffix within the limit", async () => {
    const f = watching()
    await f.permission("ses_main", "bash", ["x".repeat(1_000)])
    await f.question()
    await f.expire()
    const [post] = f.posts
    const body = post!.payload.body
    expect(Array.from(body)).toHaveLength(300)
    expect(body.startsWith("Needs permission: bash — x")).toBe(true)
    expect(body.endsWith("x… (+1 more)")).toBe(true)
  })
})

describe("settled while the push is prepared", () => {
  test.each(["session", "current"] as const)(
    "during the %s lookup, nothing is sent",
    async (step) => {
      const f = watching()
      const lookup = gate()
      f.holds[step] = lookup.closed
      const id = await f.permission()
      await f.expire()
      await f.emit("permission.replied", {
        sessionID: "ses_main",
        requestID: id,
      })
      lookup.open()
      await flush()
      expect(f.posts).toEqual([])
    },
  )

  test("the oldest still waiting is described", async () => {
    const f = watching()
    const lookup = gate()
    f.holds.current = lookup.closed
    const first = await f.permission()
    await f.question()
    await f.expire()
    await f.emit("permission.replied", {
      sessionID: "ses_main",
      requestID: first,
    })
    lookup.open()
    await flush()
    expect(f.posts.map((post) => post.payload.body)).toEqual([
      "Question: Which branch?",
    ])
  })
})

describe("which phone", () => {
  const parent = session("ses_main", { title: "Parent" })
  const child = session("ses_sub", { parentID: "ses_main", title: "Child" })

  test("a subagent's request goes to the parent's phone", async () => {
    const f = watching({ sessions: [parent, child] })
    await f.permission("ses_sub")
    await f.expire()
    expect(f.posts).toHaveLength(1)
    expect(f.posts[0]!.url).toBe(MAIN)
    expect(f.posts[0]!.payload).toMatchObject({
      title: "Parent",
      sessionID: "ses_main",
    })
  })

  test.each([
    [8, 1],
    [9, 0],
  ])("a callback on session %i of the chain sends %i", async (length, sent) => {
    const chain = Array.from({ length }, (_, index) =>
      session(`ses_${index}`, {
        parentID: index + 1 < length ? `ses_${index + 1}` : undefined,
      }),
    )
    const f = watching({
      sessions: chain,
      phones: { [`ses_${length - 1}`]: stored(MAIN) },
    })
    await f.permission("ses_0")
    await f.expire()
    expect(f.posts).toHaveLength(sent)
  })

  const always = {
    notification: { always: true, callbackURL: `${RELAY}/always` },
  }

  test("an Always Notify session needs no stored phone", async () => {
    const f = watching({
      sessions: [session("ses_main", { metadata: always })],
      phones: {},
    })
    f.renewed.set(`${RELAY}/always`, `${RELAY}/renewed`)
    await f.permission()
    await f.expire()
    expect(f.posts.map((post) => post.url)).toEqual([`${RELAY}/renewed`])
    expect(f.values.size).toBe(0)
  })

  test.each([
    ["the switch off", { metadata: { notification: { always: false } } }],
    [
      "an unaccepted URL",
      {
        metadata: {
          notification: { always: true, callbackURL: "https://evil.test/x" },
        },
      },
    ],
    ["inherited metadata", { metadata: always, parentID: "ses_gone" }],
    ["nothing at all", {}],
  ])("no callback (%s) sends nothing", async (_, extra) => {
    const f = watching({
      sessions: [session("ses_main", extra), session("ses_gone")],
      phones: {},
    })
    await f.permission()
    await f.expire()
    expect(f.posts).toEqual([])
  })

  test("an expired phone is skipped and left in storage", async () => {
    const expired = stored(MAIN, NOW - 31 * DAY_MS)
    const f = watching({ phones: { ses_main: expired } })
    await f.permission()
    await f.expire()
    expect(f.posts).toEqual([])
    expect(f.values.get("phone:ses_main")).toEqual(expired)
  })

  test("an expired subagent phone yields to the parent's", async () => {
    const f = watching({
      sessions: [parent, child],
      phones: {
        ses_sub: stored(`${RELAY}/sub`, NOW - 31 * DAY_MS),
        ses_main: stored(MAIN, NOW - 29 * DAY_MS),
      },
    })
    await f.permission("ses_sub")
    await f.expire()
    expect(f.posts.map((post) => post.url)).toEqual([MAIN])
  })

  test("a legacy string is used and not rewritten", async () => {
    const f = watching({ phones: { ses_main: MAIN } })
    await f.permission()
    await f.expire()
    expect(f.posts.map((post) => post.url)).toEqual([MAIN])
    expect(f.values.get("phone:ses_main")).toBe(MAIN)
  })
})

describe("which copy", () => {
  test("another location's instance stays quiet and claims nothing", async () => {
    const f = fixture({ phones: { ses_main: stored(MAIN) } })
    f.start("/work/elsewhere")
    await f.permission()
    await f.expire()
    expect(f.posts).toEqual([])
    f.start()
    await f.permission()
    await f.expire()
    expect(f.posts).toHaveLength(1)
  })

  test("two copies of the plugin send only once", async () => {
    const f = watching()
    f.start()
    await f.permission()
    expect(f.timers.size).toBe(2)
    await f.expire()
    expect(f.posts).toHaveLength(1)
  })
})

describe("stopping and failing", () => {
  test("stopping before the timer clears it and the subscription", async () => {
    const f = watching()
    await f.permission()
    f.stop()
    expect(f.timers.size).toBe(0)
    expect(f.signals.every((signal) => signal.aborted)).toBe(true)
    await f.permission()
    await f.expire()
    expect(f.posts).toEqual([])
  })

  test.each(["session", "current"] as const)(
    "stopping during the %s lookup posts nothing",
    async (step) => {
      const f = watching()
      const lookup = gate()
      f.holds[step] = lookup.closed
      await f.permission()
      await f.expire()
      f.stop()
      lookup.open()
      await flush()
      expect(f.posts).toEqual([])
      expect(warnings).not.toHaveBeenCalled()
    },
  )

  test("a session that cannot be loaded warns and sends nothing", async () => {
    const f = watching()
    await f.permission("ses_missing")
    await f.expire()
    expect(f.posts).toEqual([])
    expect(warnings.mock.calls).toEqual([
      ["[mobile-notifications] Waiting notification failed."],
    ])
  })

  test("a refused post warns once without content, URL or ids", async () => {
    const f = watching()
    f.relay.sent = false
    await f.permission()
    await f.expire()
    expect(warnings.mock.calls).toEqual([
      ["[mobile-notifications] Waiting notification not sent."],
    ])
  })
})

describe("options", () => {
  test("language ja words the body in Japanese, suffix within the limit", async () => {
    const f = watching({ options: { language: "ja" } })
    await f.permission("ses_main", "bash", ["x".repeat(1_000)])
    await f.question()
    await f.expire()
    await f.question()
    await f.expire()
    const [long, question] = f.posts.map((post) => post.payload.body)
    expect(Array.from(long!)).toHaveLength(300)
    expect(long!.startsWith("承認待ち: bash — x")).toBe(true)
    expect(long!.endsWith("x…（ほか 1 件）")).toBe(true)
    expect(question).toBe("質問: Which branch?")
  })

  test.each(["fr", "toString", 7])(
    "language %p falls back to English",
    async (language) => {
      const f = watching({ options: { language } })
      await f.question()
      await f.expire()
      expect(f.posts.map((post) => post.payload.body)).toEqual([
        "Question: Which branch?",
      ])
    },
  )

  test.each([
    [undefined, 30_000],
    ["5", 30_000],
    [Number.NaN, 30_000],
    [Number.POSITIVE_INFINITY, 30_000],
    [-5, 0],
    [0, 0],
    [12.5, 12_500],
    [99_999, 3_600_000],
  ])("waitSeconds %p arms %i ms", async (waitSeconds, ms) => {
    const f = watching({ options: { waitSeconds } })
    await f.permission()
    expect([...f.timers].map((timer) => timer.ms)).toEqual([ms])
  })

  test("the sender accepts what the official plugin would", () => {
    const f = watching({
      options: {
        allowHTTP: true,
        relayOrigins: ["http://localhost:8787/path", "not a url", 7],
      },
    })
    const [options] = f.senderOptions
    expect(options!.allowHTTP).toBe(true)
    expect([...options!.relayOrigins!]).toEqual(["http://localhost:8787"])
  })
})
