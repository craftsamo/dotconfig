import { expect, test } from "bun:test"
import { renaming } from "./names"

const stand = (index: number, name: string, given: string) => ({
  at: `/t/agent-copies-x/${index}/${name}`,
  given,
  path: `/copy/${given}`,
})

test("names every file as the model did, wherever a string holds it", () => {
  class Page {
    constructor(readonly path: string) {}
  }
  const bytes = new Uint8Array([1])
  const renamed = renaming([stand(0, "a b.ts", "sub/a b.ts")])
  const at = "/t/agent-copies-x/0/a b.ts"
  const result = renamed({
    content: `Edited ${at}`,
    metadata: { files: [{ file: at, patch: `--- ${at}\n+++ ${at}` }] },
    url: "file:///t/agent-copies-x/0/a%20b.ts",
    page: new Page(at),
    bytes,
    rest: [1, null, true],
  })
  expect(result).toEqual({
    content: "Edited sub/a b.ts",
    metadata: {
      files: [
        { file: "sub/a b.ts", patch: "--- sub/a b.ts\n+++ sub/a b.ts" },
      ],
    },
    url: "file:///copy/sub/a%20b.ts",
    page: new Page("sub/a b.ts"),
    bytes,
    rest: [1, null, true],
  })
  expect(result.page).toBeInstanceOf(Page)
  expect(result.bytes).toBe(bytes)
})

test("takes the folder for the one of the model's name", () => {
  // A link or `.` resolves to another name than the model wrote.
  const renamed = renaming([
    stand(0, "b", "."),
    stand(1, "p.png", "x/pic"),
    stand(10, "k", "deep/k"),
  ])
  expect(renamed("/t/agent-copies-x/0/b/src")).toBe("./src")
  expect(renamed("/t/agent-copies-x/1/p.png /t/agent-copies-x/1/other")).toBe(
    "x/pic x/other",
  )
  expect(renamed("/t/agent-copies-x/10/k /t/agent-copies-x/10")).toBe(
    "deep/k deep",
  )
  expect(renaming([stand(0, "a", "a")])("/t/agent-copies-x/0/z $&")).toBe(
    "z $&",
  )
})
