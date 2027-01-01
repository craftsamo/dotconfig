import { expect, test } from "bun:test"
import { join } from "node:path"
import { Direct } from "./direct"
import { useWorld, write } from "./fixture"

const world = useWorld()

test("reads a file of saved output, and never a folder of them", () => {
  const data = join(world().env.XDG_DATA_HOME, "opencode")
  const direct = new Direct()
  for (const file of ["tool-output/tool_1", "shell/s/out"]) {
    write(join(data, file), "x")
    expect(direct.reads(join(data, file))).toBe(true)
    expect(direct.lists(join(data, file, ".."))).toBe(true)
  }
  write(join(data, "auth.json"), "x")
  for (const path of [
    "tool-output",
    "shell/s",
    "shell",
    "auth.json",
    "tool-output/gone",
  ])
    expect([path, direct.reads(join(data, path))]).toEqual([path, false])
  expect(direct.lists(data)).toBe(false)
})

test("reads the folder of a skill once it was loaded", () => {
  const skill = join(world().home, ".agents/skills/a")
  const direct = new Direct()
  expect(direct.reads(join(skill, "x"))).toBe(false)
  direct.opened(skill)
  expect(direct.reads(join(skill, "x"))).toBe(true)
  expect(direct.lists(join(skill, "deep"))).toBe(true)
  expect(direct.reads(`${skill}-other/x`)).toBe(false)
})
