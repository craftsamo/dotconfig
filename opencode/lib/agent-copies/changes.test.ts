import { describe, expect, test } from "bun:test"
import {
  readFileSync,
  renameSync,
  rmSync,
  symlinkSync,
  utimesSync,
} from "node:fs"
import { join } from "node:path"
import { changes } from "./changes"
import { Copy } from "./copy"
import { useWorld, write } from "./fixture"

const world = useWorld()
const context = { signal: new AbortController().signal }
const vcs = () =>
  changes(Copy.at(world().copy, [world().copies]) as Copy)
const git = (...args: string[]) => world().git(world().copy, ...args)
const file = (name: string, content: string) =>
  write(join(world().copy, name), content)
const commit = (message: string) => {
  git("add", "-A")
  git("commit", "-qm", message)
}
const status = () => vcs().status({}, context)
const diff = (
  mode: "working" | "branch" | "committed",
  options: { base?: string; context?: number; maxOutputBytes?: number } = {},
) =>
  vcs().diff(
    { mode, context: 3, maxOutputBytes: 1_000_000, ...options },
    context,
  )
const brief = (files: { file: string; status: string }[]) =>
  files.map((entry) => `${entry.status} ${entry.file}`)
// A repository without a commit, where the copy was.
const unborn = () => {
  rmSync(join(world().copy, ".git"), { recursive: true })
  rmSync(join(world().copy, "README.md"))
  git("init", "-q", "-b", "main")
}

describe("info, base and branches", () => {
  test("names the branch and origin's default", async () => {
    git("switch", "-qc", "topic")
    expect(await vcs().info({}, context)).toEqual({
      branch: { current: "topic", default: "main" },
    })
    expect(await vcs().base({}, context)).toEqual({
      name: "main",
      ref: "origin/main",
      source: "default",
    })
  })

  test("without a branch or an origin names neither", async () => {
    git("checkout", "-q", "--detach")
    git("remote", "remove", "origin")
    expect(await vcs().info({}, context)).toEqual({
      branch: { current: undefined, default: undefined },
    })
    expect(await vcs().base({}, context)).toBeNull()
  })

  test("has no base without a commit", async () => {
    unborn()
    expect(await vcs().base({}, context)).toBeNull()
    expect((await vcs().info({}, context)).branch.current).toBe("main")
  })

  test("lists branches, searched and limited, without symbolic ones", async () => {
    git("branch", "Feature/one")
    git("branch", "other")
    const all = await vcs().branches({}, context)
    expect(all.toSorted()).toEqual(
      ["Feature/one", "main", "origin/main", "other"].toSorted(),
    )
    expect(await vcs().branches({ search: " FEAT " }, context)).toEqual([
      "Feature/one",
    ])
    expect(await vcs().branches({ limit: 2 }, context)).toEqual(all.slice(0, 2))
  })
})

describe("status and the working diff", () => {
  test("lists what differs from HEAD, untracked files as added", async () => {
    file("gone.txt", "a\nb\n")
    file("staged.txt", "kept\n")
    file(".gitignore", "*.log\n")
    commit("more")
    rmSync(join(world().copy, "gone.txt"))
    git("rm", "-q", "--cached", "staged.txt")
    file("README.md", "readme\nmore\n")
    file("untracked/new.txt", "one\ntwo\n")
    file("staged-new.txt", "s\n")
    git("add", "staged-new.txt")
    file("ignored.log", "x\n")

    expect(await status()).toEqual([
      { file: "gone.txt", additions: 0, deletions: 2, status: "deleted" },
      { file: "README.md", additions: 1, deletions: 0, status: "modified" },
      { file: "staged-new.txt", additions: 1, deletions: 0, status: "added" },
      {
        file: "untracked/new.txt",
        additions: 2,
        deletions: 0,
        status: "added",
      },
    ])
    const patches = await diff("working")
    expect(brief(patches)).toEqual(brief(await status()))
    for (const entry of patches) {
      expect(entry.patch).toStartWith(`diff --git a/${entry.file} b/`)
      expect(entry.patch).toContain("@@")
    }
    expect(patches[3].patch).toContain("+one\n+two\n")
  })

  test("leaves the copy's index as it is, and runs the shell once", async () => {
    file("new.txt", "n\n")
    const index = () => readFileSync(join(world().copy, ".git/index"))
    const before = index()
    const launched = world().launches().length
    await diff("working")
    expect(index()).toEqual(before)
    expect(world().launches()).toHaveLength(launched + 1)
    expect(git("status", "--porcelain")).toBe("?? new.txt\n")
  })

  test("sees a change of the same length at the time of the index", async () => {
    const path = join(world().copy, "README.md")
    const past = new Date(Date.now() - 60_000)
    utimesSync(path, past, past)
    git("add", "README.md")
    utimesSync(join(world().copy, ".git/index"), past, past)
    file("README.md", "README\n")
    utimesSync(path, past, past)
    expect(brief(await status())).toEqual(["modified README.md"])
  })

  test("gets names, binary files and links right", async () => {
    const names = ["a b.txt", "new\nline", "tab\there", "日本語.md", "-x", "[*]"]
    file("link", "was a file\n")
    commit("link")
    rmSync(join(world().copy, "link"))
    symlinkSync("README.md", join(world().copy, "link"))
    for (const name of names) file(name, `${name}\n`)
    file("data.bin", "a\0b")
    file("z.txt", "last\n")

    const patches = await diff("working")
    expect(patches.map((entry) => entry.file)).toEqual(
      [...names, "data.bin", "link", "z.txt"].toSorted((a, b) =>
        a.localeCompare(b),
      ),
    )
    const of = (name: string) => patches.find((entry) => entry.file === name)
    for (const name of names)
      expect(of(name)?.patch).toContain(`+${name.split("\n")[0]}\n`)
    expect(of("data.bin")).toMatchObject({ additions: 0, status: "added" })
    expect(of("data.bin")?.patch).toContain("Binary files")
    // A file that became a link: both halves of git's patch, and no other's.
    expect(of("link")?.status).toBe("modified")
    expect(of("link")?.patch).toContain("deleted file mode 100644")
    expect(of("link")?.patch).toContain("new file mode 120000")
    expect(of("z.txt")?.patch).toContain("+last")
  })

  test("shows a conflict against HEAD", async () => {
    git("switch", "-qc", "other")
    file("README.md", "theirs\n")
    commit("theirs")
    git("switch", "-q", "main")
    file("README.md", "ours\n")
    commit("ours")
    expect(() => git("merge", "-q", "other")).toThrow()
    const index = git("ls-files", "--unmerged")
    const [conflicted, ...rest] = await diff("working")
    expect(rest).toEqual([])
    expect(conflicted).toMatchObject({
      file: "README.md",
      status: "modified",
    })
    expect(conflicted.patch).toContain("+<<<<<<< HEAD")
    expect(git("ls-files", "--unmerged")).toBe(index)
  })

  test("shows everything as new without a commit", async () => {
    unborn()
    file("a.txt", "a\n")
    file("b.txt", "b\n")
    git("add", "a.txt")
    expect(brief(await status())).toEqual(["added a.txt", "added b.txt"])
    expect(brief(await diff("working"))).toEqual(brief(await status()))
    expect(brief(await diff("branch"))).toEqual(brief(await status()))
    expect(await diff("committed")).toEqual([])
  })

  test("shows a repository inside as one entry, and one git does not follow not at all", async () => {
    const inner = join(world().copy, "inner")
    write(join(inner, "f"), "f\n")
    world().git(inner, "init", "-q")
    world().git(inner, "add", "f")
    world().git(inner, "commit", "-qm", "f")
    expect(await status()).toEqual([])
    git("add", "inner")
    const [entry, ...rest] = await diff("working")
    expect([entry.file, entry.status, rest]).toEqual(["inner", "added", []])
    expect(entry.patch).toContain("Subproject commit")
  })

  test("keeps to its own form whatever the copy's settings say", async () => {
    git("config", "diff.noprefix", "true")
    git("config", "diff.external", "false")
    git("config", "diff.renames", "copies")
    git("config", "color.ui", "always")
    renameSync(join(world().copy, "README.md"), join(world().copy, "moved.md"))
    const patches = await diff("working", { context: 0 })
    expect(brief(patches)).toEqual(["added moved.md", "deleted README.md"])
    expect(patches[0].patch).toContain("+++ b/moved.md\n")
  })

  test("keeps every file listed where their patches do not fit", async () => {
    for (const name of ["a", "b", "c"]) file(name, `${name.repeat(400)}\n`)
    const [first] = await diff("working")
    const room = Buffer.byteLength(first.patch) + 10
    const some = await diff("working", { maxOutputBytes: room })
    expect(some.map((entry) => [entry.file, entry.additions])).toEqual([
      ["a", 1],
      ["b", 1],
      ["c", 1],
    ])
    expect(some.map((entry) => entry.patch === "")).toEqual([false, true, true])
    // Past what the run keeps at all, the list is still whole.
    file("d", "d".repeat(5_000_000))
    const cut = await diff("working", { maxOutputBytes: 100 })
    expect(cut.map((entry) => entry.file)).toEqual(["a", "b", "c", "d"])
    expect(cut.every((entry) => entry.patch === "")).toBe(true)
  })
})

describe("the branch and what is committed", () => {
  const branched = () => {
    git("switch", "-qc", "topic")
    file("committed.txt", "c\n")
    commit("on topic")
    file("working.txt", "w\n")
  }

  test("go from where the branch left origin's default", async () => {
    branched()
    // The default moves on: the merge base stays where the branch left it.
    git("switch", "-q", "main")
    file("elsewhere.txt", "e\n")
    git("add", "elsewhere.txt")
    git("commit", "-qm", "elsewhere")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    git("switch", "-q", "topic")
    expect(brief(await diff("branch"))).toEqual([
      "added committed.txt",
      "added working.txt",
    ])
    expect(brief(await diff("committed"))).toEqual(["added committed.txt"])
    expect((await diff("committed"))[0].patch).toContain("+c\n")
  })

  test("go from a base that is given", async () => {
    branched()
    commit("working too")
    expect(brief(await diff("committed", { base: "HEAD~1" }))).toEqual([
      "added working.txt",
    ])
    expect(brief(await diff("branch", { base: "topic" }))).toEqual([])
  })

  test("reject a base that is none", async () => {
    branched()
    for (const base of ["nothing", "--output=written"])
      await expect(diff("committed", { base })).rejects.toThrow(
        "No merge base",
      )
    git("remote", "remove", "origin")
    await expect(diff("branch")).rejects.toThrow("No review base")
  })
})

test("fails where the sandbox cannot be reached", async () => {
  world().uninstall()
  await expect(status()).rejects.toThrow("no sandbox launcher")
})
