import { expect, test } from "bun:test"
import { Rules } from "./rules"

const caller = { sessionID: "s", agent: "a", messageID: "m", id: "c" }
const request = (action: string, resources: string[], id = "c") => ({
  sessionID: "s",
  action,
  resources,
  source: { id },
})

test("knows its own request, while it is being asked and no longer", async () => {
  const asked: unknown[] = []
  const seen: boolean[] = []
  const rules: Rules = new Rules(async (input) => {
    asked.push(input)
    for (const one of [
      request("edit", ["a", "b"]),
      request("edit", ["b"]),
      request("read", ["a"]),
      request("edit", ["a", "x"]),
      // As one from inside Code Mode, which names the outer call.
      request("edit", ["a"], "outer"),
      { ...request("edit", ["a"]), sessionID: "another" },
      { sessionID: "s", action: "edit", resources: ["a"] },
    ])
      seen.push(rules.own(one))
  })
  await rules.assert(caller, "edit", ["a", "b"])
  expect(seen).toEqual([true, true, false, false, false, false, false])
  expect(rules.own(request("edit", ["a"]))).toBe(false)
  expect(asked).toEqual([
    {
      sessionID: "s",
      agent: "a",
      action: "edit",
      resources: ["a", "b"],
      source: { type: "tool", messageID: "m", id: "c" },
    },
  ])
})

test("forgets a request that was denied", async () => {
  const rules = new Rules(async () => {
    throw new Error("Permission denied: edit")
  })
  await expect(rules.assert(caller, "edit", ["a"])).rejects.toThrow("denied")
  expect(rules.own(request("edit", ["a"]))).toBe(false)
})
