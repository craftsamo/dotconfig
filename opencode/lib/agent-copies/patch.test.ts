import { describe, expect, test } from "bun:test"
import { patchPaths } from "./patch"

const patch = (...lines: string[]) =>
  ["*** Begin Patch", ...lines, "*** End Patch"].join("\n")
const renamed = (text: string) => patchPaths(text).with((path) => `/p/${path}`)

describe("patchPaths", () => {
  test("finds each header where OpenCode's parser sees one", () => {
    const text = patch(
      "  *** Add File: a b.ts  ",
      "+one",
      "\t*** Update File: u.ts ",
      "*** Move to: v.ts  ",
      "@@",
      "-x",
      "  *** Delete File: d.ts",
    )
    // Inside an update the next header counts at the start of its line alone.
    expect(patchPaths(text).paths).toEqual(["a b.ts", "u.ts", "v.ts"])
    const both = patch(
      "*** Update File: u.ts",
      "@@",
      "-x",
      "*** Delete File: d.ts ",
      " *** Add File: e.ts",
      "+y",
    )
    expect(patchPaths(both).paths).toEqual(["u.ts", "d.ts", "e.ts"])
    expect(renamed(both)).toBe(
      patch(
        "*** Update File: /p/u.ts",
        "@@",
        "-x",
        "*** Delete File: /p/d.ts",
        "*** Add File: /p/e.ts",
        "+y",
      ),
    )
  })

  test("leaves a context line and an added line that look like headers", () => {
    const body = [
      "@@",
      " *** Add File: x",
      " *** Move to: x",
      "+*** Delete File: y",
      "-*** Update File: z",
    ]
    const text = patch("*** Update File: u.ts", ...body)
    expect(patchPaths(text).paths).toEqual(["u.ts"])
    expect(renamed(text)).toBe(patch("*** Update File: /p/u.ts", ...body))
    const added = patch("*** Add File: a", "+*** Add File: b")
    expect(renamed(added)).toBe(
      patch("*** Add File: /p/a", "+*** Add File: b"),
    )
  })

  test("takes a move right after the header of an update alone", () => {
    const moved = patch(
      "*** Update File: u",
      "*** End of File",
      "*** Move to: v",
      "@@",
      "+x",
    )
    expect(patchPaths(moved).paths).toEqual(["u", "v"])
    for (const text of [
      patch("*** Update File: u", " *** Move to: v", "+x"),
      patch("*** Update File: u", "@@", "*** Move to: v"),
      patch("*** Delete File: u", "*** Move to: v"),
    ])
      expect(patchPaths(text).paths).toEqual(["u"])
  })

  test("reads a heredoc and CRLF as the parser does", () => {
    const text = `cat <<'EOF'\n${patch("*** Delete File: d").replaceAll("\n", "\r\n")}\r\nEOF`
    expect(patchPaths(text).paths).toEqual(["d"])
    expect(renamed(text)).toBe(
      "*** Begin Patch\r\n*** Delete File: /p/d\r\n*** End Patch\r",
    )
  })

  test("leaves a text that is no patch as it was written", () => {
    for (const text of ["*** Add File: a", `  ${patch()}  `, ""]) {
      expect(patchPaths(text).paths).toEqual([])
      expect(renamed(text)).toBe(text)
    }
  })
})
