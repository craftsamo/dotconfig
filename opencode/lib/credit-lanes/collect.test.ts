import { afterAll, describe, expect, test } from "bun:test"
import { mkdtempSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import {
  collect,
  configPath,
  loadConfig,
  paceWindow,
  recordCheckpoint,
  recordGrant,
  resolveLane,
  type Config,
  type Sources,
} from "./collect"
import type { LaneState, StatsModel } from "./core"
import type { HermesUsage } from "./hermes"
import type { State } from "./state"

const A = "anthropic-credit-a"
const B = "anthropic-credit-b"
const CONFIG: Config = {
  lanes: [
    { provider: A, label: "A", amount: 100, renewalDay: 15 },
    { provider: B, label: "B", amount: 100, renewalDay: 1 },
  ],
  hermes: { root: "/fixture", order: [B, A] },
}
const AT = new Date(2026, 9, 14, 15, 50)
const NOW = new Date(2026, 9, 14, 21, 50)
const LATER = new Date(2026, 9, 15, 9)

const fixture = (
  lanes: Record<string, LaneState>,
  options: {
    // Cost per provider for `stats --days N`.
    stats?: (days: number) => Record<string, number>
    hermes?: HermesUsage | undefined
    // The wall clock, read again after the stats runs.
    clock?: () => Date
    // Another writer's change, committed just before the first update takes
    // the lock.
    meanwhile?: (state: State) => void
  } = {},
) => {
  let meanwhile = options.meanwhile
  const env = {
    state: structuredClone({ version: 1, revision: 0, lanes }) as State,
    saves: 0,
    statsCalls: [] as number[],
  }
  const src: Sources = {
    clock: options.clock ?? (() => NOW),
    stats: async (days) => {
      env.statsCalls.push(days)
      return Object.entries(options.stats?.(days) ?? {}).map(
        ([providerID, cost]): StatsModel => ({
          model: { providerID, id: "claude-opus-5-5" },
          cost,
        }),
      )
    },
    hermes: async () => ("hermes" in options ? options.hermes : {}),
    load: () => structuredClone(env.state),
    update: async (fn) => {
      if (meanwhile) {
        meanwhile(env.state)
        env.state.revision++
        meanwhile = undefined
      }
      const state = structuredClone(env.state)
      const before = JSON.stringify(state)
      const result = await fn(state)
      if (JSON.stringify(state) !== before) {
        env.saves++
        state.revision++
        env.state = state
      }
      return result
    },
  }
  return { env, src }
}

// Two lanes read at the same moment.
const CONSOLE: Record<string, LaneState> = {
  [A]: {
    grants: [
      { amount: 100, granted: "2026-10-03", expires: "2026-10-15", source: "console" },
      { amount: 100, granted: "2026-10-05", expires: "2026-11-15", source: "console" },
    ],
    checkpoint: {
      at: AT.toISOString(),
      balance: 60,
      source: "console",
      opencodeFrom: "2026-10-14",
      opencodeBase: 40,
      hermes: { a: 10 },
    },
  },
  [B]: {
    grants: [
      { amount: 100, granted: "2026-10-03", expires: "2026-11-01", source: "console" },
    ],
    checkpoint: {
      at: AT.toISOString(),
      balance: 20,
      source: "console",
      opencodeFrom: "2026-10-14",
      opencodeBase: 0,
      hermes: { a: 10 },
    },
  },
}

describe("loadConfig", () => {
  const dir = mkdtempSync(join(tmpdir(), "credit-lanes-config-"))
  afterAll(() => rmSync(dir, { recursive: true, force: true }))
  test("reads the file, and a missing one is no lanes", () => {
    const file = join(dir, "lanes.json")
    writeFileSync(file, JSON.stringify(CONFIG))
    expect(loadConfig(file)).toEqual(CONFIG)
    expect(loadConfig(join(dir, "absent.json"))).toEqual({ lanes: [] })
  })
  test("no lanes collect to nothing, without a stats run", async () => {
    const { env, src } = fixture({})
    expect(await collect(NOW, { lanes: [] }, src)).toEqual([])
    expect(env.statsCalls).toEqual([])
    expect(env.saves).toBe(0)
  })
  test("the private file lives in the config directory, not beside the source", () => {
    expect(configPath({}, "/home/x")).toBe("/home/x/.config/opencode/credit-lanes.json")
    expect(configPath({ XDG_CONFIG_HOME: "/c" }, "/home/x")).toBe("/c/opencode/credit-lanes.json")
  })
  test("the tracked example has the shape", () => {
    const example = loadConfig(new URL("./lanes.example.json", import.meta.url))
    expect(example.lanes.length).toBeGreaterThan(0)
    for (const lane of example.lanes) {
      expect(typeof lane.provider).toBe("string")
      expect(typeof lane.keyEnv).toBe("string")
      expect(lane.amount).toBeGreaterThan(0)
      expect(lane.renewalDay).toBeGreaterThanOrEqual(1)
      expect(lane.renewalDay).toBeLessThanOrEqual(31)
    }
    for (const id of example.hermes?.order ?? [])
      expect(example.lanes.some((lane) => lane.provider === id)).toBe(true)
  })
})

describe("collect", () => {
  test("counts OpenCode since the checkpoint, and Hermes on B first, then A", async () => {
    const { env, src } = fixture(CONSOLE, {
      stats: () => ({ [A]: 45, [B]: 5 }),
      // Hermes spent $25 since: a grew by 20, b is new.
      hermes: { a: 30, b: 5 },
    })
    const [a, b] = await collect(NOW, CONFIG, src)
    expect(b.spent).toEqual({ opencode: 5, hermes: 15 })
    expect(b.remaining).toBeCloseTo(0, 5)
    expect(a.spent).toEqual({ opencode: 5, hermes: 10 })
    expect(a.remaining).toBeCloseTo(45, 5)
    expect(a.hermesCounted).toBe(true)
    // Both checkpoints are today: one run serves both, one more for the pace.
    expect(env.statsCalls).toEqual([1, 7])
    // OpenCode's $45 over six full days and today's 21h50m, and Hermes' $10
    // since the checkpoint counted over a day.
    expect(a.pacePerDay).toBeCloseTo(45 / paceWindow(NOW) + 10, 5)
    expect(paceWindow(NOW)).toBeCloseTo(6 + (21 * 60 + 50) / 1440, 5)
    expect(env.saves).toBe(0)
  })
  test("Hermes is not counted when it cannot be read", async () => {
    const { src } = fixture(CONSOLE, { hermes: undefined })
    const [a, b] = await collect(NOW, CONFIG, src)
    expect(a.hermesCounted).toBe(false)
    expect(b.spent.hermes).toBe(0)
  })
  test("a lane without a checkpoint counts its cycle's grant as full from the cycle start", async () => {
    const { env, src } = fixture({}, { stats: () => ({ [A]: 50 }) })
    const [a] = await collect(NOW, CONFIG, src)
    expect(a.checkpoint.source).toBe("none")
    expect(a.remaining).toBe(50)
    expect(a.hermesCounted).toBe(false)
    expect(env.statsCalls).toContain(30)
  })
  test("spend well beyond every known grant records the grant that must have arrived", async () => {
    const { env, src } = fixture(CONSOLE, {
      stats: () => ({ [B]: 60 }),
      hermes: { a: 10 },
    })
    const [, b] = await collect(NOW, CONFIG, src)
    expect(env.state.lanes[B].grants.at(-1)).toEqual({
      amount: 100,
      granted: NOW.toISOString(),
      expires: "2026-12-01",
      source: "inferred",
    })
    expect(b.remaining).toBeCloseTo(60, 5)
    // Inferred once: the next run finds it.
    await collect(NOW, CONFIG, src)
    expect(env.state.lanes[B].grants).toHaveLength(2)
  })
  test("a small overrun is taken as cost accounting running ahead, not a grant", async () => {
    const { env, src } = fixture(CONSOLE, { stats: () => ({ [B]: 24 }) })
    const [, b] = await collect(NOW, CONFIG, src)
    expect(b.remaining).toBeCloseTo(-4, 5)
    expect(env.saves).toBe(0)
  })
  const expiring = (options: { hermes?: HermesUsage; clock?: () => Date } = {}) =>
    fixture(CONSOLE, {
      stats: (days) => (days === 1 ? { [A]: 3 } : { [A]: 50 }),
      hermes: { a: 10, c: 1 },
      clock: () => LATER,
      ...options,
    })
  test("a grant expiring since the checkpoint carries every lane's balance forward", async () => {
    const { env, src } = expiring()
    const [a, b] = await collect(LATER, CONFIG, src)
    expect(env.state.lanes[A].checkpoint).toEqual({
      at: LATER.toISOString(),
      balance: 50,
      source: "rolled",
      // The same two-day run the $50 came from.
      opencodeFrom: "2026-10-14",
      opencodeBase: 50,
      hermes: { a: 10, c: 1 },
    })
    // B took Hermes' $1 and is re-based on the same baseline.
    expect(env.state.lanes[B].checkpoint).toMatchObject({
      balance: 19,
      source: "rolled",
      opencodeFrom: "2026-10-14",
      opencodeBase: 0,
      hermes: { a: 10, c: 1 },
    })
    expect(env.state.lanes[A].grants.map((g) => g.expires)).toEqual(["2026-11-15"])
    expect(a.remaining).toBeCloseTo(50, 5)
    expect(a.grants.map((g) => g.expired)).toEqual([false])
    expect(b.remaining).toBeCloseTo(19, 5)
    expect(env.saves).toBe(1)
  })
  test("nothing is carried forward while Hermes cannot be read", async () => {
    const { env, src } = expiring({ hermes: undefined })
    const [a] = await collect(LATER, CONFIG, src)
    expect(env.saves).toBe(0)
    expect(a.hermesCounted).toBe(false)
  })
  test("nothing is written over a write made after the reading began", async () => {
    // B's estimate is far below zero, which would infer a grant.
    const { env, src } = fixture(CONSOLE, {
      stats: () => ({ [B]: 60 }),
      meanwhile: (state) => {
        state.lanes[B].checkpoint!.balance = 80
      },
    })
    await collect(NOW, CONFIG, src)
    expect(env.saves).toBe(0)
    expect(env.state.lanes[B].checkpoint?.balance).toBe(80)
    expect(env.state.lanes[B].grants).toHaveLength(1)
  })
  test("nothing is written from a reading that crossed midnight", async () => {
    const { env, src } = expiring({ clock: () => new Date(2026, 9, 16, 0, 0, 1) })
    await collect(LATER, CONFIG, src)
    expect(env.saves).toBe(0)
  })
})

describe("recording", () => {
  test("a Console balance becomes the lane's checkpoint, the other lane's estimate is carried forward", async () => {
    const { env, src } = fixture(CONSOLE, {
      stats: () => ({ [A]: 12 }),
      hermes: { a: 40 },
    })
    await recordCheckpoint(A, 99.5, "console", CONFIG, src)
    expect(env.state.lanes[A].checkpoint).toEqual({
      at: NOW.toISOString(),
      balance: 99.5,
      source: "console",
      opencodeFrom: "2026-10-14",
      opencodeBase: 12,
      hermes: { a: 40 },
    })
    // Hermes' $30 since: B's $20 first.
    expect(env.state.lanes[B].checkpoint).toEqual({
      at: NOW.toISOString(),
      balance: 0,
      source: "rolled",
      opencodeFrom: "2026-10-14",
      opencodeBase: 0,
      hermes: { a: 40 },
    })
  })
  test("a checkpoint on B keeps what Hermes had already spent on A", async () => {
    const lanes = structuredClone(CONSOLE)
    lanes[A].checkpoint = { ...lanes[A].checkpoint!, balance: 100, opencodeBase: 0 }
    lanes[B].checkpoint = { ...lanes[B].checkpoint!, balance: 0 }
    const { src } = fixture(lanes, { hermes: { a: 40 } })
    expect((await collect(NOW, CONFIG, src))[0].remaining).toBeCloseTo(70, 5)
    await recordCheckpoint(B, 0, "empty", CONFIG, src)
    expect((await collect(NOW, CONFIG, src))[0].remaining).toBeCloseTo(70, 5)
  })
  test("a reading that crosses midnight is taken again", async () => {
    let reads = 0
    const { env, src } = fixture(CONSOLE, {
      clock: () => (reads++ === 0 ? new Date(2026, 9, 14, 23, 59, 59) : LATER),
    })
    await recordCheckpoint(A, 50, "console", CONFIG, src)
    expect(env.state.lanes[A].checkpoint?.at).toBe(LATER.toISOString())
    expect(reads).toBeGreaterThan(2)
  })
  test("a reading overtaken by another write is taken again, on top of it", async () => {
    const { env, src } = fixture(CONSOLE, {
      meanwhile: (state) => {
        state.lanes[B].checkpoint!.balance = 80
      },
    })
    await recordCheckpoint(A, 50, "console", CONFIG, src)
    expect(env.saves).toBe(1)
    expect(env.state.lanes[A].checkpoint).toMatchObject({ balance: 50, source: "console" })
    expect(env.state.lanes[B].checkpoint).toMatchObject({ balance: 80, source: "rolled" })
  })
  test("a carried estimate below zero is carried as zero, so it cannot infer a grant later", async () => {
    const lanes = structuredClone(CONSOLE)
    lanes[A].checkpoint = { ...lanes[A].checkpoint!, balance: 100 }
    // $109 spent since: -$9, within the 10% tolerance of that spend.
    const { env, src } = fixture(lanes, { stats: () => ({ [A]: 149 }) })
    expect((await collect(NOW, CONFIG, src))[0].remaining).toBeCloseTo(-9, 5)
    await recordCheckpoint(B, 0, "empty", CONFIG, src)
    expect(env.state.lanes[A].checkpoint?.balance).toBe(0)
    const saves = env.saves
    expect((await collect(NOW, CONFIG, src))[0].remaining).toBe(0)
    expect(env.saves).toBe(saves)
  })
  test("a checkpoint is refused while Hermes cannot be read", async () => {
    const { env, src } = fixture(CONSOLE, { hermes: undefined })
    await expect(recordCheckpoint(A, 50, "console", CONFIG, src)).rejects.toThrow(
      "Hermes usage could not be read",
    )
    expect(env.saves).toBe(0)
  })
  test("an empty balance drops live inferred grants and expired ones", async () => {
    const lanes = structuredClone(CONSOLE)
    lanes[B].grants.push(
      { amount: 100, granted: NOW.toISOString(), expires: "2026-12-01", source: "inferred" },
      { amount: 100, granted: "2026-09-01", expires: "2026-10-01", source: "console" },
    )
    const { env, src } = fixture(lanes)
    await recordCheckpoint(B, 0, "empty", CONFIG, src)
    expect(env.state.lanes[B].grants.map((g) => g.expires)).toEqual(["2026-11-01"])
    expect(env.state.lanes[B].checkpoint?.source).toBe("empty")
  })
  test("a listed grant replaces any grant expiring the same day, and 0 removes it", async () => {
    const lanes = structuredClone(CONSOLE)
    lanes[B].grants.push({
      amount: 100,
      granted: NOW.toISOString(),
      expires: "2026-12-01",
      source: "inferred",
    })
    const { env, src } = fixture(lanes)
    await recordGrant(B, 100, "2026-12-01", "2026-10-30", CONFIG, src)
    expect(env.state.lanes[B].grants.at(-1)).toEqual({
      amount: 100,
      granted: "2026-10-30",
      expires: "2026-12-01",
      source: "console",
    })
    await recordGrant(B, 0, "2026-12-01", "2026-10-30", CONFIG, src)
    expect(env.state.lanes[B].grants).toHaveLength(1)
  })
  test("lanes resolve by label or provider, and an unknown one is refused", () => {
    expect(resolveLane(CONFIG, "a").provider).toBe(A)
    expect(resolveLane(CONFIG, B).label).toBe("B")
    expect(() => resolveLane(CONFIG, "other")).toThrow("unknown lane")
  })
})
