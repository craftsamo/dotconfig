import { expect, test } from "bun:test"
import { retell } from "./claude"
import { note, place, type SystemPart } from "./note"

const entries = (...instructions: { key: string; text: string }[]) => ({
  type: "text" as const,
  text: instructions.map(({ text }) => text).join("\n\n"),
  metadata: { experimental: { instructions } },
})
const system = (): SystemPart[] => [
  { type: "text", text: "OpenCode's own prompt" },
  entries(
    { key: "core/date", text: "date" },
    { key: "core/temp-dir", text: "Prefer /t over /tmp." },
    { key: "core/instructions", text: "rules" },
  ),
  { type: "text", text: "a part without entries" },
]

test("gives Claude the system prompt as it was changed", () => {
  const parts = system()
  const options = { claudeCodeInstructions: "Prefer /t over /tmp.\n\nrules" }
  place(parts, note("/scratch"))
  retell(parts, options)
  expect(options.claudeCodeInstructions).toBe(
    `${note("/scratch")}\n\nrules\n\na part without entries`,
  )
})

test("leaves out an entry that was emptied", () => {
  const parts = system()
  parts[1].metadata!.experimental!.instructions![2].text = ""
  const options = { claudeCodeInstructions: "rules" }
  retell(parts, options)
  expect(options.claudeCodeInstructions).toBe(
    "Prefer /t over /tmp.\n\na part without entries",
  )
})

test("leaves every other provider's request as it is", () => {
  const options = { maxTokens: 1 }
  retell(system(), options)
  retell(system(), undefined)
  expect(options).toEqual({ maxTokens: 1 })
})
