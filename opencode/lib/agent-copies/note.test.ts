import { expect, test } from "bun:test"
import { note, place, type SystemPart, unready } from "./note"

const system = (): SystemPart[] => [
  { type: "text", text: "You are an agent." },
  {
    type: "text",
    text: "date\n\nPrefer /t over /tmp.\n\nrules",
    metadata: {
      experimental: {
        instructions: [
          { key: "core/date", text: "date" },
          { key: "core/temp-dir", text: "Prefer /t over /tmp." },
        ],
      },
    },
  },
]

test("takes the place of the line on the temporary folder, once", () => {
  const parts = system()
  const text = note("/scratch/$&")
  place(parts, text)
  place(parts, text)
  expect(parts).toHaveLength(2)
  expect(parts[1].text).toBe(`date\n\n${text}\n\nrules`)
  expect(parts[1].metadata?.experimental?.instructions?.[1].text).toBe(text)
})

test("comes last where there is no such line", () => {
  const parts = system().slice(0, 1)
  place(parts, unready("no launcher"))
  expect(parts[1]).toEqual({
    type: "text",
    text: expect.stringContaining("nothing works here: no launcher"),
  })
})

test("names the scratch folder", () => {
  expect(note("/scratch")).toContain(
    "Write in this folder and in /scratch (`$TMPDIR` in the shell).",
  )
})
