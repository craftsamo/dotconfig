import { expect, test } from "bun:test"
import { otherTool, TOOLS } from "./tools"

test("of the account's tools, only those that read are named", () => {
  const github = [...TOOLS].filter((name) => name.startsWith("github_"))
  expect(github.filter((name) => !name.endsWith("_read"))).toEqual([])
  expect([...TOOLS].filter((name) => name.startsWith("git_"))).toEqual([])
})

test("a refused git tool says to use git in the shell", () => {
  expect(otherTool("git_push_send")).toContain("use git in the shell")
  expect(otherTool("session_move")).toStartWith(
    "session_move is not available",
  )
  expect(otherTool("session_move")).not.toContain("use git")
})
