import { describe, expect, test } from "bun:test"
import { type Reach, refusal } from "./decide"

const reach: Reach = {
  mirrored: (path) => path.startsWith("/private/"),
  reads: (resource) => resource.startsWith("skill://"),
  lists: (folder) => folder === "/saved",
}
const judge = (action: string, resources: string[], tool?: string) =>
  refusal({ action, resources }, tool, reach)

describe("refusal", () => {
  test("lets the shell tool alone run commands", async () => {
    expect(await judge("shell", ["ls"], "shell")).toBeUndefined()
    for (const tool of ["execute", "read", undefined])
      expect(await judge("shell", ["ls"], tool)).toContain(
        "Only the shell tool",
      )
  })

  test("passes the private folder and what is read as it stands", async () => {
    for (const [action, resources, refused] of [
      ["read", ["/private/0/a", "skill://x/y"], undefined],
      ["read", ["/private/0/a", "a.txt"], "a.txt"],
      ["read", ["/saved/file"], "/saved/file"],
      ["edit", ["/private/0/a"], undefined],
      ["edit", ["skill://x/y"], "skill://x/y"],
      ["edit", ["/private/0/a", "b"], "b"],
      ["external_directory", ["/private/0/*", "/saved/*"], undefined],
      ["external_directory", ["/saved/*", "/other/*"], "/other/*"],
      ["external_directory", ["*"], "*"],
    ] as const) {
      const reason = await judge(action, [...resources], "read")
      expect([action, resources, reason?.split(" is not")[0]]).toEqual([
        action,
        resources,
        refused,
      ])
    }
    expect(await judge("external_directory", ["/other/*"], "shell")).toBe(
      undefined,
    )
  })

  test("reads pages for the webfetch tool alone, by the web's rule", async () => {
    const page = (url: string, tool?: string) => judge("webfetch", [url], tool)
    expect(await page("http://127.0.0.1/", "webfetch")).toContain(
      "public hosts",
    )
    expect(await page("http://93.184.216.34/", "webfetch")).toBeUndefined()
    for (const tool of ["execute", "shell", undefined])
      expect(await page("http://93.184.216.34/", tool)).toContain(
        "with the webfetch tool",
      )
  })

  test("allows the named tools, and refuses everything else", async () => {
    for (const action of [
      "skill",
      "subagent",
      "todowrite",
      "question",
      "websearch",
      "execute",
      "context7_query-docs",
      "github_pr_read",
    ])
      expect(await judge(action, ["x"])).toBeUndefined()
    for (const action of [
      "git_commit_create",
      "github_pr_create",
      "opencode_read_mcp_resource",
      "session_move",
      "glob",
      "grep",
      "anything",
      "*",
    ])
      expect(await judge(action, ["x"])).toContain("not available")
  })
})
