import { describe, expect, test } from "bun:test"
import { Windows, windowOf, type WindowEnv } from "./windows"

const env: WindowEnv = {
  creditLanes: ["lane-a"],
}
const of = (providerID: string, id: string) =>
  windowOf({ providerID, id }, env)

describe("windowOf", () => {
  test("every model of a lane shares the lane", async () => {
    const lane = { key: "lane:lane-a", name: "credit lane lane-a" }
    expect(await of("lane-a", "claude-opus-5-5")).toEqual(lane)
    expect(await of("lane-a", "claude-haiku-5-5")).toEqual(lane)
  })
  test("Claude models share the active login's window", async () => {
    const claude = {
      key: "anthropic",
      name: "the active Claude login",
    }
    expect(await of("anthropic", "claude-opus-5-5")).toEqual(claude)
    expect(await of("anthropic", "claude-haiku-5-5")).toEqual(claude)
  })
  test("Claude Code models share its login's window, Fable one of its own", async () => {
    const claude = { key: "claude-agent", name: "the active Claude Code login" }
    const fable = {
      key: "claude-agent:fable",
      name: "Fable on the active Claude Code login",
    }
    expect(await of("claude-agent", "claude-opus-5-5")).toEqual(claude)
    expect(await of("claude-agent", "claude-sonnet-5-5")).toEqual(claude)
    expect(await of("claude-agent", "haiku")).toEqual(claude)
    expect(await of("claude-agent", "claude-fable-5-2")).toEqual(fable)
    expect(await of("claude-agent", "Fable")).toEqual(fable)
    expect(await of("anthropic", "claude-fable-5-2")).toEqual({
      key: "anthropic",
      name: "the active Claude login",
    })
  })
  test("ChatGPT and xAI are one window each", async () => {
    expect(await of("openai", "gpt-6.1-sol")).toEqual({
      key: "openai",
      name: "the active ChatGPT login",
    })
    expect(await of("xai", "grok-4.7")).toEqual({
      key: "xai",
      name: "the active xAI login",
    })
  })
  test("anything else shares nothing", async () => {
    expect(await of("openrouter", "some-model")).toBeUndefined()
    expect(await of("constructor", "x")).toBeUndefined()
  })
})

describe("Windows", () => {
  test("holds a window until its end, then lets go", () => {
    const windows = new Windows()
    expect(windows.empty).toBe(true)
    windows.hold("a", 2_000, 1_000)
    expect(windows.empty).toBe(false)
    expect(windows.heldUntil("a", 1_999)).toBe(2_000)
    expect(windows.heldUntil("a", 2_000)).toBeUndefined()
    expect(windows.empty).toBe(true)
  })
  test("a later end wins and an earlier one does not shorten it", () => {
    const windows = new Windows()
    windows.hold("a", 3_000, 1_000)
    windows.hold("a", 2_000, 1_000)
    expect(windows.heldUntil("a", 1_000)).toBe(3_000)
    windows.hold("a", 5_000, 1_000)
    expect(windows.heldUntil("a", 1_000)).toBe(5_000)
  })
  test("an end already past, or not a time, holds nothing", () => {
    const windows = new Windows()
    windows.hold("a", 1_000, 1_000)
    windows.hold("b", Number.NaN, 1_000)
    expect(windows.empty).toBe(true)
    expect(windows.heldUntil("a", 0)).toBeUndefined()
  })
})
