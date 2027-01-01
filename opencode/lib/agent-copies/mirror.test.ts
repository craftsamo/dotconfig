import { describe, expect, test } from "bun:test"
import { spawnSync } from "node:child_process"
import {
  chmodSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  truncateSync,
  writeFileSync,
} from "node:fs"
import { join } from "node:path"
import { Copy } from "./copy"
import { FOLDERS, link, useWorld, write } from "./fixture"
import { Mirror } from "./mirror"

const world = useWorld()
const signal = new AbortController().signal

const here = () => new Mirror(Copy.at(world().copy, FOLDERS)!)
const at = (path: string) => join(world().copy, path)
const text = (path: string) => readFileSync(at(path), "utf8")
const left = () =>
  readdirSync(world().env.TMPDIR).filter((name) =>
    name.startsWith("agent-copies-"),
  )

describe("a read through the private folder", () => {
  test("hands out a file under the name it resolves to", async () => {
    write(at("real.txt"), "one\n")
    link("real.txt", at("linked"))
    const mirror = here()
    const seen = await mirror.read("linked", signal, async (file) => {
      expect(mirror.holds(file)).toBe(true)
      expect(file.startsWith(join(world().env.TMPDIR, "agent-copies-"))).toBe(
        true,
      )
      return [file.split("/").at(-1), readFileSync(file, "utf8")]
    })
    // The name of what the link leads to, by which a tool tells the file's type.
    expect(seen).toEqual(["real.txt", "one\n"])
    expect(left()).toEqual([])
  })

  test("gives a folder as empty entries, and leaves a missing file so", async () => {
    write(at("sub/a"), "kept")
    mkdirSync(at("sub/inner"))
    const entries = await here().read("sub", signal, async (folder) =>
      readdirSync(folder, { withFileTypes: true })
        .toSorted((a, b) => a.name.localeCompare(b.name))
        .map((entry) => [
          entry.name,
          entry.isDirectory(),
          entry.isFile() ? statSync(join(folder, entry.name)).size : 0,
        ]),
    )
    expect(entries).toEqual([
      ["a", false, 0],
      ["inner", true, 0],
    ])
    expect(
      await here().read("sub/gone", signal, async (file) => existsSync(file)),
    ).toBe(false)
  })

  test("refuses what is closed, no regular file, or too large", async () => {
    write(join(world().home, ".ssh/id_rsa"), "KEY")
    link(join(world().home, ".ssh/id_rsa"), at("key"))
    spawnSync("/usr/bin/mkfifo", [at("pipe")])
    write(at("large"), "")
    truncateSync(at("large"), 32 * 1024 * 1024 + 1)
    for (const [given, reason] of [
      ["key", "Operation not permitted"],
      ["~/.ssh/id_rsa", "Operation not permitted"],
      ["pipe", "not a regular file"],
      ["large", "use the shell"],
    ]) {
      let called = false
      await expect(
        here().read(given, signal, async () => (called = true)),
      ).rejects.toThrow(reason)
      expect([given, called]).toEqual([given, false])
    }
    expect(left()).toEqual([])
  })

  test("says a failure of the call by the model's name, and removes all", async () => {
    write(at("a.txt"), "x")
    await expect(
      here().read("a.txt", signal, async (file) => {
        throw new Error(`Unable to read ${file}`)
      }),
    ).rejects.toThrow("Unable to read a.txt")
    expect(left()).toEqual([])
  })
})

describe("a change through the private folder", () => {
  test("writes back what changed, and removes what is gone", async () => {
    write(at("run.sh"), "old\n", 0o755)
    write(at("gone"), "x")
    write(at("same"), "same")
    const names = ["run.sh", "gone", "same", "new/deep/file"]
    const launched = world().launches().length
    const said = await here().change(names, signal, async (file) => {
      writeFileSync(file("run.sh"), "new\n")
      rmSync(file("gone"))
      mkdirSync(join(file("new/deep/file"), ".."), { recursive: true })
      writeFileSync(file("new/deep/file"), "made\n")
      return `wrote ${file("run.sh")}`
    })
    expect(said).toBe("wrote run.sh")
    expect(text("run.sh")).toBe("new\n")
    expect(statSync(at("run.sh")).mode & 0o777).toBe(0o755)
    expect(existsSync(at("gone"))).toBe(false)
    expect(text("new/deep/file")).toBe("made\n")
    // A start for each fetch, and one for each file that differs.
    expect(world().launches().length - launched).toBe(names.length + 3)
    expect(left()).toEqual([])
  })

  test("names what was written before a refusal, and removes nothing after it", async () => {
    write(at("source"), "x")
    write(at("locked"), "kept")
    chmodSync(at("locked"), 0o444)
    await expect(
      here().change(["first", "locked", "source"], signal, async (file) => {
        writeFileSync(file("first"), "1")
        writeFileSync(file("locked"), "2")
        rmSync(file("source"))
      }),
    ).rejects.toThrow(
      /^locked cannot be written here: .*denied.*Written before it: first$/s,
    )
    expect([text("first"), text("locked"), text("source")]).toEqual([
      "1",
      "kept",
      "x",
    ])
  })

  test("keeps the file of a move that changes the case alone", async () => {
    write(at("low.ts"), "old\n")
    await here().change(["low.ts", "Low.ts"], signal, async (file) => {
      writeFileSync(file("Low.ts"), "new\n")
      rmSync(file("low.ts"))
    })
    expect(readdirSync(world().copy)).toContain("Low.ts")
    expect(text("Low.ts")).toBe("new\n")
  })

  test("keeps it where that move changes nothing else", async () => {
    write(at("low.ts"), "same\n")
    await here().change(["low.ts", "Low.ts"], signal, async (file) => {
      writeFileSync(file("Low.ts"), "same\n")
      rmSync(file("low.ts"))
    })
    expect(readdirSync(world().copy)).toContain("Low.ts")
    expect(text("Low.ts")).toBe("same\n")
  })

  // What a command does between a fetch and the store.
  const changed = "it changed since it was read: read it again"
  test("overwrites and removes nothing that changed since it was read", async () => {
    for (const [before, made, reason] of [
      ["old", "new text", "written"],
      [undefined, "new text", "written"],
      ["old", undefined, "removed"],
    ] as const) {
      rmSync(at("a"), { force: true })
      if (before) write(at("a"), before)
      await expect(
        here().change(["a"], signal, async (file) => {
          write(at("a"), "THEIRS")
          if (made) write(file("a"), made)
          else rmSync(file("a"))
        }),
      ).rejects.toThrow(`a cannot be ${reason} here: ${changed}`)
      expect(text("a")).toBe("THEIRS")
    }
    // Also where what the tool wrote is what was there.
    write(at("a"), "old")
    await expect(
      here().change(["a"], signal, async (file) => {
        write(at("a"), "THEIRS")
        write(file("a"), "old")
      }),
    ).rejects.toThrow(changed)
    expect(text("a")).toBe("THEIRS")
  })

  test("removes no source of a move that changed since it was read", async () => {
    for (const to of ["b", "A"]) {
      rmSync(at("b"), { force: true })
      write(at("a"), "old")
      await expect(
        here().change(["a", to], signal, async (file) => {
          write(at("a"), "THEIRS")
          write(file(to), "moved")
          rmSync(file("a"))
        }),
      ).rejects.toThrow(changed)
      expect(text("a")).toBe("THEIRS")
    }
  })

  test("writes over the target of a move, and through a link", async () => {
    write(at("a"), "moved")
    write(at("b"), "target")
    link("b", at("linked"))
    await here().change(["a", "linked"], signal, async (file) => {
      write(file("linked"), "moved")
      rmSync(file("a"))
    })
    expect([existsSync(at("a")), text("b")]).toEqual([false, "moved"])
  })

  test("refuses a name that a patch's text would not keep", async () => {
    write(at("q\n*** Update File: k"), "x")
    link("q\n*** Update File: k", at("lines"))
    write(at("spaced "), "x")
    link("spaced ", at("trimmed"))
    write(at("ends\n"), "x")
    link("ends\n", at("ending"))
    for (const given of ["lines", "trimmed", "ending", "new\tfile"]) {
      let called = false
      await expect(
        here().read(given, signal, async () => (called = true)),
      ).rejects.toThrow(`${given} cannot be taken here under its name`)
      expect(called).toBe(false)
    }
  })

  test("lays out no folder of more than 10,000 entries", async () => {
    mkdirSync(at("huge"))
    for (let index = 0; index < 10_000; index++)
      writeFileSync(at(`huge/${index}`), "")
    const count = async (folder: string) => readdirSync(folder).length
    expect(await here().read("huge", signal, count)).toBe(10_000)
    writeFileSync(at("huge/one-more"), "")
    await expect(here().read("huge", signal, count)).rejects.toThrow(
      "huge holds more than 10,000 entries: list it in the shell.",
    )
    expect(left()).toEqual([])
  })

  test("takes two spellings of a file for one", async () => {
    write(at("a"), "x")
    await here().change(["a", "./a", at("a")], signal, async (file) => {
      expect(new Set([file("a"), file("./a"), file(at("a"))]).size).toBe(1)
      writeFileSync(file("./a"), "y")
    })
    expect(text("a")).toBe("y")
  })

  test("runs one after another, so that both of two edits land", async () => {
    write(at("a"), "")
    const mirror = here()
    const add = (line: string) =>
      mirror.change(["a"], signal, async (file) => {
        const before = readFileSync(file("a"), "utf8")
        await Bun.sleep(100)
        writeFileSync(file("a"), `${before}${line}\n`)
      })
    const failed = mirror.change(["a"], signal, async () => {
      throw new Error("failed")
    })
    await Promise.all([add("1"), failed.catch(() => {}), add("2")])
    expect(text("a")).toBe("1\n2\n")
  })

  test("writes nothing once the call is stopped", async () => {
    write(at("a"), "x")
    const stop = new AbortController()
    await expect(
      here().change(["a"], stop.signal, async (file) => {
        writeFileSync(file("a"), "y")
        stop.abort()
      }),
    ).rejects.toThrow()
    expect(text("a")).toBe("x")
    expect(left()).toEqual([])
  })
})
