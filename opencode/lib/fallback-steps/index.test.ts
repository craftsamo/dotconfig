import { describe, expect, test } from "bun:test"
import { readFile, writeFile } from "node:fs/promises"
import { EMPTY_PROBE_MS } from "./empty-lanes"
import { statePath } from "./deps"
import {
  credits,
  emptyLane,
  fresh,
  LANE,
  LANE_AT,
  LOGINS,
  NOW,
  part,
  RESET,
  row,
  savedFile,
  setup,
  UNTIL,
  USABLE,
  useTempDir,
} from "./fixture"
import plugin from "./index"
import { readOptions } from "./options"

useTempDir()

describe("registration", () => {
  test("registers both handlers, listens for limits, and disposes", async () => {
    const f = await setup()
    expect(f.handlers.usable).toBeFunction()
    expect(f.handlers.limit).toBeFunction()
    expect(f.listeners.size).toBe(1)
    await f.cleanup()
    expect(f.calls.disposed).toBe(true)
    expect(f.listeners.size).toBe(0)
  })
  test("the plugin is named for dotconfig and keeps its state beside the old one", () => {
    expect(plugin.id).toBe("dotconfig.fallback-steps")
    expect(statePath({ XDG_STATE_HOME: "/s" }, "/h")).toBe(
      "/s/opencode/fallback-steps.json",
    )
    expect(statePath({}, "/h")).toBe(
      "/h/.local/state/opencode/fallback-steps.json",
    )
  })
})

describe("Claude subscription", () => {
  test("the active login with quota left, or no data, is usable", async () => {
    const f = await setup({}, fresh("anthropic", row("anthropic", "Main")))
    expect(await f.ask("anthropic/claude-opus-5-5#high")).toEqual(USABLE)
    expect(f.calls.refresh).toEqual([])
    const unknown = await setup({}, {})
    expect(await unknown.ask("anthropic/claude-opus-5-5")).toEqual(USABLE)
  })
  test("an exhausted active login is refused, naming it and the reset", async () => {
    const f = await setup({}, fresh("anthropic", row("anthropic", "Main", 0)))
    expect(await f.ask("anthropic/claude-opus-5-5#high")).toEqual({
      usable: false,
      reason: `the active Claude login has no included quota left until ${UNTIL}`,
    })
  })
  test("a sole labelled active login is refused when exhausted rows have no account text", async () => {
    const { account, ...unlabelled } = row("anthropic", "Main", 0)
    const f = await setup({}, fresh("anthropic", unlabelled))
    expect(await f.ask("anthropic/claude-opus-5-5")).toEqual({
      usable: false,
      reason: `the active Claude login has no included quota left until ${UNTIL}`,
    })
  })
  test("no approved Claude login is refused", async () => {
    const f = await setup({}, {}, { logins: { ...LOGINS, anthropic: [] } })
    expect(await f.ask("anthropic/claude-opus-5-5")).toEqual({
      usable: false,
      reason: "no approved Claude login",
    })
  })
})

describe("Claude Code subscription", () => {
  const STEP = "claude-agent/claude-opus-5-5"
  // Quota exports Claude Code's login under Claude; a login without account
  // text, as Quota 6 reports it.
  const weekly = (percent: number) => {
    const { account, ...rest } = row("anthropic", "", percent)
    return { ...rest, id: "anthropic.weekly", window: "Weekly" }
  }
  test("the active login with quota left, or no data, is usable", async () => {
    const f = await setup({}, fresh("anthropic", weekly(90)))
    expect(await f.ask(STEP)).toEqual(USABLE)
    expect(f.calls.refresh).toEqual([])
    const unknown = await setup({}, {})
    expect(await unknown.ask(STEP)).toEqual(USABLE)
  })
  test("a spent weekly window is refused, naming the login and the reset", async () => {
    const f = await setup({}, fresh("anthropic", weekly(0)))
    expect(await f.ask(STEP)).toEqual({
      usable: false,
      reason: `the active Claude Code login has no included quota left until ${UNTIL}`,
    })
  })
  test("no approved Claude Code login is refused", async () => {
    const logins = { ...LOGINS, "claude-agent": [] }
    const f = await setup({}, {}, { logins })
    expect(await f.ask(STEP)).toEqual({
      usable: false,
      reason: "no approved Claude Code login",
    })
  })
  test("stale data asks Quota to check Claude, not the provider's own name", async () => {
    const stale = {
      anthropic: part([weekly(90)], NOW / 1000 - 3_600),
    }
    const f = await setup({}, stale)
    expect(await f.ask(STEP)).toEqual(USABLE)
    expect(f.calls.refresh).toEqual([
      { reason: "poll", providerIds: ["anthropic"] },
    ])
  })
  test("is no credit lane, even when the option names it", async () => {
    expect(
      readOptions({ creditLanes: ["claude-agent", "anthropic", "lane"] })
        .creditLanes,
    ).toEqual(["lane"])
  })
})

describe("ChatGPT and xAI subscriptions", () => {
  test.each([
    ["openai", "ChatGPT", "openai/gpt-6.1-sol#high"],
    ["xai", "xAI", "xai/grok-4.7#low"],
  ])("%s: spent is refused, with quota left usable, no login refused", async (providerID, name, step) => {
    const spent = await setup({}, fresh(providerID, row(providerID, "Acct", 0)))
    expect(await spent.ask(step)).toEqual({
      usable: false,
      reason: `the active ${name} login has no included quota left until ${UNTIL}`,
    })
    const left = await setup({}, fresh(providerID, row(providerID, "Acct")))
    expect(await left.ask(step)).toEqual({ usable: true })
    const logins = { ...LOGINS, [providerID]: [] }
    const none = await setup({}, {}, { logins })
    expect(await none.ask(step)).toEqual({
      usable: false,
      reason: `no approved ${name} login`,
    })
  })
})

describe("ChatGPT credits", () => {
  const STEP = "openai/gpt-6.2-sol#high"
  const PLAIN = `the active ChatGPT login has no included quota left until ${UNTIL}`
  const spent = (...rows: unknown[]) =>
    fresh("openai", row("openai", "Acct", 0), ...rows)
  const option = { spendCredits: ["openai"] }

  test("a positive balance keeps a spent login usable", async () => {
    const f = await setup(option, spent(credits("6,270.14 credits left")))
    expect(await f.ask(STEP)).toEqual({ usable: true })
  })
  test("an empty balance is refused, saying so", async () => {
    const f = await setup(option, spent(credits("0 credits left")))
    expect(await f.ask(STEP)).toEqual({
      usable: false,
      reason: `${PLAIN} and no credits left`,
    })
  })
  test("no credit row keeps the plain refusal", async () => {
    const f = await setup(option, spent())
    expect(await f.ask(STEP)).toEqual({ usable: false, reason: PLAIN })
  })
  test("a window remembered spent still spends credits, never remembers a balance", async () => {
    const f = await setup(option, spent(credits("6,270.14 credits left")))
    expect(await f.ask(STEP)).toEqual({ usable: true })
    const rewrite = (providers: Record<string, unknown>) =>
      writeFile(
        f.deps.exportFile,
        JSON.stringify({ version: 3, providers }),
      )
    await rewrite(fresh("openai", credits("6,270.14 credits left")))
    expect(await f.ask(STEP)).toEqual({ usable: true })
    await rewrite({})
    expect(await f.ask(STEP)).toEqual({ usable: false, reason: PLAIN })
    f.clock.now = RESET + 1
    expect(await f.ask(STEP)).toEqual({ usable: true })
  })
  test("without the option credits are not spent", async () => {
    const f = await setup({}, spent(credits("6,270.14 credits left")))
    expect(await f.ask(STEP)).toEqual({ usable: false, reason: PLAIN })
  })
  test("a window a limit holds is refused even with credits", async () => {
    const f = await setup(option, spent(credits("6,270.14 credits left")))
    await f.limited(STEP)
    expect((await f.ask(STEP)).usable).toBe(false)
  })
  test("options keep only providers whose credits Quota exports", () => {
    expect(
      readOptions({ spendCredits: ["openai", "anthropic", 3] }).spendCredits,
    ).toEqual(["openai"])
    expect(readOptions({}).spendCredits).toEqual([])
  })
})

describe("stale and unknown Quota data", () => {
  test("stale data never refuses; it asks Quota for one check without delaying the answer", async () => {
    const stale = {
      anthropic: part([row("anthropic", "Main")], NOW / 1000 - 3_600),
    }
    const f = await setup({}, stale)
    const started = Date.now()
    expect(await f.ask("anthropic/claude-opus-5-5")).toEqual({ usable: true })
    expect(await f.ask("anthropic/claude-opus-5-5")).toEqual({ usable: true })
    expect(Date.now() - started).toBeLessThan(1_000)
    expect(f.calls.refresh).toEqual([
      { reason: "poll", providerIds: ["anthropic"] },
    ])
  })
  test("a spent window stays spent however stale the export, until its reset", async () => {
    const old = {
      anthropic: part([row("anthropic", "Main", 0)], NOW / 1000 - 3_600),
    }
    const f = await setup({}, old)
    expect((await f.ask("anthropic/claude-opus-5-5")).usable).toBe(false)
  })
  test("an unreadable export is usable", async () => {
    const f = await setup({}, {}, { readExport: async () => "not json" })
    expect(await f.ask("anthropic/claude-opus-5-5")).toEqual({ usable: true })
  })
})

describe("credit lanes", () => {
  const options = { creditLanes: [LANE.provider] }
  const book = () => ({ lanes: [LANE], state: { [LANE.provider]: emptyLane } })

  test("a lane known empty is refused; other steps are untouched", async () => {
    const f = await setup(options, {}, { readLanes: book })
    f.clock.now = LANE_AT + 60_000
    expect((await f.ask(`${LANE.provider}/claude-opus-5-5`)).usable).toBe(false)
    expect(await f.ask("openrouter/some-model")).toEqual({ usable: true })
  })
  test("a lane with no estimate, or one not configured, is usable", async () => {
    const f = await setup(options, {}, { readLanes: () => undefined })
    expect(await f.ask(`${LANE.provider}/claude-opus-5-5`)).toEqual({
      usable: true,
    })
    const off = await setup({}, {}, { readLanes: book })
    off.clock.now = LANE_AT + 60_000
    expect(await off.ask(`${LANE.provider}/claude-opus-5-5`)).toEqual({
      usable: true,
    })
  })
  test("a lane due for its daily try passes once and the try is saved", async () => {
    const f = await setup(options, {}, { readLanes: book })
    f.clock.now = LANE_AT + EMPTY_PROBE_MS + 1_000
    const step = `${LANE.provider}/claude-opus-5-5#high`
    expect(await f.ask(step)).toEqual({ usable: true })
    expect((await f.ask(step)).usable).toBe(false)
    expect(JSON.parse(await readFile(savedFile(), "utf8")).probed).toEqual({
      [LANE.provider]: f.clock.now,
    })
  })
  test("a restart restores the saved try", async () => {
    const at = LANE_AT + EMPTY_PROBE_MS + 1_000
    await writeFile(
      savedFile(),
      JSON.stringify({ probed: { [LANE.provider]: at - 1_000 } }),
    )
    const f = await setup(options, {}, { readLanes: book, now: () => at })
    expect((await f.ask(`${LANE.provider}/claude-opus-5-5`)).usable).toBe(false)
  })
})

describe("failures", () => {
  test("an unknown provider or a text that is no step is usable", async () => {
    const f = await setup()
    expect(await f.ask("openrouter/some-model#high")).toEqual({ usable: true })
    expect(await f.ask("nonsense")).toEqual({ usable: true })
  })
  test("an internal failure never refuses", async () => {
    const f = await setup({}, fresh("openai", row("openai", "Acct", 0)))
    f.ctx.provider.get = async () => {
      throw new Error("provider lookup failed")
    }
    expect(await f.ask("openai/gpt-6.1-sol")).toEqual({ usable: true })
  })
})
