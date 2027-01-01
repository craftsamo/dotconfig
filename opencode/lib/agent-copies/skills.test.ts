import { describe, expect, test } from "bun:test"
import { join } from "node:path"
import { Copy } from "./copy"
import { FOLDERS, link, useWorld, write } from "./fixture"
import { isPersons, listed } from "./skills"

const world = useWorld()

describe("the person's skills", () => {
  test("are those listed below their folders", () => {
    const { home, env, copy } = world()
    for (const path of [
      "skill://opencode/SKILL.md",
      join(home, ".agents/skills/a/SKILL.md"),
      join(home, ".claude/skills/a.md"),
      join(env.XDG_CONFIG_HOME, "opencode/skill/a/SKILL.md"),
      join(env.XDG_CONFIG_HOME, "opencode/skills/a/SKILL.md"),
      join(env.XDG_CACHE_HOME, "opencode/npm/p@1/n/skills/a/SKILL.md"),
      join(env.XDG_CACHE_HOME, "opencode/skills/h/a/SKILL.md"),
    ])
      expect([path, isPersons(path)]).toEqual([path, true])
    for (const path of [
      join(copy, ".agents/skills/a/SKILL.md"),
      join(home, ".agents/other/a/SKILL.md"),
      join(home, ".agents/skills/../../a/SKILL.md"),
      join(env.XDG_CONFIG_HOME, "opencode/commands/a.md"),
    ])
      expect([path, isPersons(path)]).toEqual([path, false])
  })

  test("count by the real path of a folder that is a link", () => {
    const { base, home } = world()
    const real = join(base, "dotfiles/skills")
    write(join(real, "a/SKILL.md"), "x")
    link(real, join(home, ".agents/skills"))
    expect(isPersons(join(real, "a/SKILL.md"))).toBe(true)
  })

  test("are none that a link in a copy leads to", () => {
    const { home, copy } = world()
    write(join(home, ".agents/skills/a/SKILL.md"), "x")
    const path = join(copy, ".agents/skills/a/SKILL.md")
    link(join(home, ".agents/skills/a/SKILL.md"), path)
    expect(isPersons(path)).toBe(false)
  })
})

test("lists another skill only where its file lies in the copy", () => {
  const { home, copy, scratch } = world()
  const here = Copy.at(copy, FOLDERS)!
  write(join(copy, "docs/skills/in/SKILL.md"), "x")
  link("../docs/skills", join(copy, ".agents/skills"))
  write(join(scratch, "SKILL.md"), "x")
  link(join(scratch, "SKILL.md"), join(copy, ".opencode/skills/out/SKILL.md"))
  expect(listed(here, join(copy, ".agents/skills/in/SKILL.md"))).toBe(true)
  expect(listed(here, join(copy, ".opencode/skills/out/SKILL.md"))).toBe(false)
  expect(listed(here, join(copy, "gone/SKILL.md"))).toBe(false)
  expect(listed(here, join(home, ".claude/skills/a/SKILL.md"))).toBe(true)
})
