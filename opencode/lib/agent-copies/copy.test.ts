import { describe, expect, test } from "bun:test"
import { spawnSync } from "node:child_process"
import { mkdirSync, rmSync, symlinkSync } from "node:fs"
import { join } from "node:path"
import { Copy, Unready } from "./copy"
import { FOLDERS, PLUGIN, useWorld, write } from "./fixture"

const world = useWorld()
const at = (directory = world().copy) => {
  const copy = Copy.at(directory, FOLDERS)
  if (!copy) throw new Error(`no copy at ${directory}`)
  return copy
}
const settings = (content: string) => {
  const file = join(world().copies, "opencode.jsonc")
  rmSync(file, { force: true })
  write(file, content)
}
const shell = () => `${process.env.HOME}/.config/opencode/lib/agent-copies/bash`

describe("Copy.at", () => {
  test("is a copy below the folder of the copies alone", () => {
    const { home, copies, copy } = world()
    symlinkSync(copy, join(home, "shortcut"))
    mkdirSync(join(home, "Worktrees/engineer-else/o/r/b"), { recursive: true })
    for (const [directory, folder] of [
      [copy, copy],
      [`${copy}/`, copy],
      [join(home, "shortcut"), copy],
      [join(home, "worktrees/ENGINEER/o/r/b"), copy],
      [join(copies, "o"), join(copies, "o")],
      [join(copy, "sub"), join(copy, "sub")],
      [join(copies, "o/r/gone"), join(copies, "o/r/gone")],
      [copies, undefined],
      [home, undefined],
      [join(home, "Worktrees/engineer-else/o/r/b"), undefined],
    ] as const)
      expect([directory, Copy.at(directory, FOLDERS)?.folder]).toEqual([
        directory,
        folder,
      ])
  })

  test("knows no copy without a folder of copies", () => {
    expect(Copy.at(world().copy, [])).toBeUndefined()
    expect(Copy.at(world().copy, ["~/Worktrees/else"])).toBeUndefined()
  })
})

describe("ready", () => {
  test("names the sandbox's scratch folder, asked once for all callers", async () => {
    const copy = at()
    const both = await Promise.all([copy.ready(), copy.ready()])
    await copy.ready()
    expect(both).toEqual([
      { scratch: world().scratch },
      { scratch: world().scratch },
    ])
    expect(world().launches()).toHaveLength(1)
  })

  test("refuses a Location that is not a copy's top", async () => {
    for (const directory of [
      join(world().copies, "o/r"),
      join(world().copy, "sub"),
    ])
      await expect(at(directory).ready()).rejects.toThrow(
        "is not a copy of a repository",
      )
    expect(world().launches()).toEqual([])
  })

  test("refuses settings that do not hold", async () => {
    for (const [content, reason] of [
      ["{", "cannot be read"],
      ["1", "does not set anything"],
      ["{}", `"snapshots": false`],
      [`{ "snapshots": false }`, `"formatter": false`],
      [`{ "snapshots": false, "formatter": true }`, `"formatter": false`],
      [`{ "snapshots": false, "formatter": false }`, "an absolute shell"],
      [
        `{ "snapshots": false, "formatter": false, "shell": "bash" }`,
        "an absolute shell",
      ],
      [
        `{ "snapshots": false, "formatter": false, "shell": "/no/such/bash" }`,
        "cannot be started",
      ],
    ]) {
      settings(content)
      const refused = await at()
        .ready()
        .catch((error: unknown) => error)
      expect(refused).toBeInstanceOf(Unready)
      expect((refused as Error).message).toContain(reason)
    }
  })

  test("says where there are no settings", async () => {
    rmSync(join(world().copies, "opencode.jsonc"))
    await expect(at().ready()).rejects.toThrow("install.sh")
    expect(at().shell()).toBeUndefined()
  })

  test("gives the shell's own line, and asks again until it succeeds", async () => {
    const copy = at()
    world().uninstall()
    await expect(copy.ready()).rejects.toThrow(
      "there is no sandbox launcher at",
    )
    write(
      world().launcher,
      "#!/bin/sh\necho 'not a copy of mine' >&2\nexit 126\n",
      0o755,
    )
    await expect(copy.ready()).rejects.toThrow(/^not a copy of mine$/)
    world().install()
    await expect(copy.ready()).resolves.toEqual({ scratch: world().scratch })
  })

  test("refuses a sandbox that names no scratch folder", async () => {
    write(world().launcher, "#!/bin/sh\nexit 0\n", 0o755)
    await expect(at().ready()).rejects.toThrow("names no scratch folder")
  })
})

describe("run", () => {
  test("runs the script through the sandbox, in the copy, with its arguments", async () => {
    process.env.SOME_KEY = "secret"
    const ran = await at().run(
      'printf "%s|" "$PWD" "$0" "$1" "$2" "$IN_SANDBOX" "$SOME_KEY"; echo no >&2; exit 3',
      ["a b", "$(id)"],
    )
    delete process.env.SOME_KEY
    expect(ran.code).toBe(3)
    expect(ran.stdout.toString()).toBe(
      `${world().copy}|agent-copies|a b|$(id)|1||`,
    )
    expect(ran.stderr.toString()).toContain("no")
    expect(ran.cut).toBe(false)
  })

  test("keeps output up to the limit", async () => {
    const ran = await at().run("printf 0123456789", [], { limit: 4 })
    const { code, stdout, cut } = ran
    expect([code, stdout.toString(), cut]).toEqual([0, "0123", true])
  })

  test("ends the whole group after the time limit and on abort", async () => {
    const marker = join(world().copy, "late")
    const script = `(sleep 1; touch late) & sleep 5`
    const started = Date.now()
    expect((await at().run(script, [], { timeout: 300 })).code).not.toBe(0)
    const abort = new AbortController()
    setTimeout(() => abort.abort(), 300)
    expect((await at().run(script, [], { signal: abort.signal })).code).not.toBe(
      0,
    )
    expect(Date.now() - started).toBeLessThan(3_000)
    await expect(
      at().run("true", [], { signal: AbortSignal.abort() }),
    ).rejects.toThrow()
    await Bun.sleep(1_200)
    expect(await Bun.file(marker).exists()).toBe(false)
  })
})

describe("the shell of the settings", () => {
  test("is the one beside the settings, by HOME", () => {
    expect(at().shell()).toBe(shell())
  })

  test("runs the launcher with its arguments, or nothing", () => {
    const bash = (...args: string[]) =>
      spawnSync(join(PLUGIN, "bash"), args, {
        cwd: world().copy,
        env: { HOME: world().home, PATH: "/usr/bin:/bin" },
        encoding: "utf8",
      })
    const through = bash("-c", 'printf %s "$IN_SANDBOX $1"', "x", "a  b")
    expect([through.status, through.stdout]).toEqual([0, "1 a  b"])
    world().uninstall()
    for (const prepare of [
      () => {},
      () => write(world().launcher, "#!/bin/sh\n", 0o644),
      () => {
        rmSync(world().launcher)
        mkdirSync(world().launcher)
      },
    ]) {
      prepare()
      const refused = bash("-c", "echo ran")
      expect([refused.status, refused.stdout]).toEqual([126, ""])
      expect(refused.stderr.trim().split("\n")).toHaveLength(1)
      expect(refused.stderr).toContain("Hermes makes it")
    }
  })
})
