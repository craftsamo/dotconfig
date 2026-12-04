import { describe, expect, test } from "bun:test"
import { classify, type Decision } from "./lanes"

const none: Decision = { retry: false }

describe("classify", () => {
  test("an empty balance is recognised by its text, not by the status alone", () => {
    const credit = {
      type: "provider.invalid-request",
      status: 400,
      message: "Your credit balance is too low to access the Anthropic API.",
    }
    expect(classify(credit, none)).toBe("credit")
    expect(
      classify(
        {
          ...credit,
          message: "x",
          response: { body: "credit balance is too low" },
        },
        none,
      ),
    ).toBe("credit")
    expect(
      classify({ ...credit, message: "bad max_tokens" }, none),
    ).toBeUndefined()
  })
  test("bad keys are auth failures", () => {
    expect(classify({ type: "provider.auth", message: "x" }, none)).toBe("auth")
    expect(classify({ type: "x", status: 401, message: "x" }, none)).toBe(
      "auth",
    )
    expect(classify({ type: "x", status: 403, message: "x" }, none)).toBe(
      "auth",
    )
  })
  test("only a long wait makes a rate limit a window limit", () => {
    const limit = { type: "provider.rate-limit", status: 429, message: "x" }
    expect(classify(limit, { retry: true, delay: 900_000 })).toBe("quota")
    expect(classify(limit, { retry: true, delay: 5_000 })).toBeUndefined()
    expect(classify(limit, none)).toBeUndefined()
    expect(classify({ type: "provider.quota", message: "x" }, none)).toBe(
      "quota",
    )
  })
})
