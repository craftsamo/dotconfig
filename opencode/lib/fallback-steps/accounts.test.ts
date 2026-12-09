import { describe, expect, test } from "bun:test"
import {
  identify,
  subscription,
  type AccountsContext,
  type IdentityContext,
} from "./accounts"
import type { AccountProof } from "./policy"

function fixture(providerID = "anthropic") {
  const state = {
    provider: {
      // As OpenCode 2.2+ reports them: OpenAI's is its Responses entrypoint.
      package:
        providerID === "openai"
          ? "@opencode/ai/providers/openai/responses"
          : `@opencode/ai/providers/${providerID}`,
      integrationID: providerID,
    },
    connection: { type: "credential", id: "fixture", method: "oauth" } as any,
    credential: {
      type: "oauth",
      access: "fixture-token",
      methodID: providerID === "anthropic" ? "claude-max" : "chatgpt-browser",
      metadata: { accountID: "fixture-account" },
    } as any,
    resolves: 0,
  }
  const ctx: AccountsContext = {
    provider: { get: async () => ({ data: state.provider }) },
    integration: {
      connection: {
        active: async () => state.connection,
        resolve: async () => {
          state.resolves++
          return state.credential
        },
      },
    },
  }
  return { state, ctx }
}

describe("native subscription identity", () => {
  test("accepts Claude Max, both ChatGPT login methods and the xAI device login", async () => {
    for (const [provider, method] of [
      ["anthropic", "claude-max"],
      ["openai", "chatgpt-browser"],
      ["openai", "chatgpt-headless"],
      ["xai", "device"],
    ]) {
      const { ctx, state } = fixture(provider)
      state.credential.methodID = method
      const auth = await subscription(ctx, provider)
      expect(auth?.proof).toEqual({
        connectionID: "fixture",
        providerID: provider,
        methodID: method,
        type: "oauth",
      })
      expect(auth?.access).toBe("fixture-token")
    }
  })
  test("rejects unknown providers, nonnative packages and redirected integrations", async () => {
    const { ctx, state } = fixture()
    expect(await subscription(ctx, "other")).toBeUndefined()
    state.provider.package = "third-party"
    expect(await subscription(ctx, "anthropic")).toBeUndefined()
    state.provider.package = "@opencode/ai/providers/anthropic-compatible"
    expect(await subscription(ctx, "anthropic")).toBeUndefined()
    state.provider.package = "@opencode/ai/providers/anthropic"
    state.provider.integrationID = "other"
    expect(await subscription(ctx, "anthropic")).toBeUndefined()
    expect(state.resolves).toBe(0)
  })
  test("accepts an entrypoint of the provider's own package", async () => {
    for (const [provider, pkg] of [
      ["openai", "@opencode/ai/providers/openai/responses"],
      ["openai", "@opencode/ai/providers/openai"],
      ["anthropic", "@opencode/ai/providers/anthropic/messages"],
    ]) {
      const { ctx, state } = fixture(provider)
      state.provider.package = pkg
      expect((await subscription(ctx, provider))?.proof.providerID).toBe(
        provider,
      )
    }
  })
  test("rejects env/API/absent connections before resolving", async () => {
    for (const connection of [
      undefined,
      { type: "env", id: "fixture", method: "oauth" },
      { type: "credential", id: "fixture", method: "api" },
      { type: "credential", method: "oauth" },
    ]) {
      const { ctx, state } = fixture()
      state.connection = connection
      expect(await subscription(ctx, "anthropic")).toBeUndefined()
      expect(state.resolves).toBe(0)
    }
  })
  test("rejects missing access, wrong credential type or login method", async () => {
    for (const change of [
      { access: undefined },
      { type: "api" },
      { methodID: "console-api" },
      { methodID: undefined },
    ]) {
      const { ctx, state } = fixture()
      Object.assign(state.credential, change)
      expect(await subscription(ctx, "anthropic")).toBeUndefined()
    }
  })
  test("xAI needs no account metadata, but only its device login qualifies", async () => {
    const { ctx, state } = fixture("xai")
    state.credential.methodID = "device"
    state.credential.metadata = undefined
    const auth = await subscription(ctx, "xai")
    expect(auth?.proof.methodID).toBe("device")
    expect(auth?.accountID).toBeUndefined()
    for (const methodID of ["browser", "api", "claude-max", undefined]) {
      state.credential.methodID = methodID
      expect(await subscription(ctx, "xai")).toBeUndefined()
    }
  })
  test("ChatGPT requires a nonempty native account ID", async () => {
    for (const metadata of [
      undefined,
      {},
      { accountID: "" },
      { accountID: 1 },
    ]) {
      const { ctx, state } = fixture("openai")
      state.credential.metadata = metadata
      expect(await subscription(ctx, "openai")).toBeUndefined()
    }
  })
})

describe("Claude Code external login", () => {
  function external() {
    const f = fixture("claude-agent")
    f.state.provider.package = "aisdk:@opencode/claude-agent"
    f.state.connection = {
      type: "credential",
      id: "cred_fixture",
      label: "Claude Agent",
      method: "external",
    }
    f.state.credential = { type: "external", methodID: "claude-login" }
    return f
  }

  test("accepts an external connection, with no access token and the sole login", async () => {
    const { ctx } = external()
    const auth = await subscription(ctx, "claude-agent")
    expect(auth?.proof).toEqual({
      connectionID: "cred_fixture",
      providerID: "claude-agent",
      methodID: "claude-login",
      type: "external",
      sole: true,
    })
    expect(auth).not.toHaveProperty("access")
  })
  test("accepts the package with or without the aisdk prefix", async () => {
    for (const pkg of [
      "@opencode/claude-agent",
      "aisdk:@opencode/claude-agent",
    ]) {
      const { ctx, state } = external()
      state.provider.package = pkg
      expect(await subscription(ctx, "claude-agent")).toBeDefined()
    }
  })
  test("a connection OpenCode reports a problem on is refused before resolving", async () => {
    const { ctx, state } = external()
    state.connection.status = {
      status: "needs_auth",
      message: "Claude Code is signed out",
    }
    expect(await subscription(ctx, "claude-agent")).toBeUndefined()
    expect(state.resolves).toBe(0)
  })
  test("rejects other connection methods and absent connections before resolving", async () => {
    for (const connection of [
      undefined,
      { type: "env", id: "cred_fixture", method: "external" },
      { type: "credential", id: "cred_fixture", method: "oauth" },
      { type: "credential", id: "cred_fixture", method: "key" },
      { type: "credential", method: "external" },
    ]) {
      const { ctx, state } = external()
      state.connection = connection
      expect(await subscription(ctx, "claude-agent")).toBeUndefined()
      expect(state.resolves).toBe(0)
    }
  })
  test("rejects a credential that is not Claude Code's external login", async () => {
    for (const credential of [
      undefined,
      { type: "oauth", methodID: "claude-login", access: "fixture-token" },
      { type: "api", methodID: "claude-login" },
      { type: "external", methodID: "other" },
      { type: "external" },
    ]) {
      const { ctx, state } = external()
      state.credential = credential
      expect(await subscription(ctx, "claude-agent")).toBeUndefined()
    }
  })
  test("rejects another package or a redirected integration", async () => {
    for (const change of [
      { package: "@opencode/ai/providers/claude-agent" },
      { package: "@opencode/claude-agent-compatible" },
      { package: "third-party" },
      { integrationID: "other" },
    ]) {
      const { ctx, state } = external()
      Object.assign(state.provider, change)
      expect(await subscription(ctx, "claude-agent")).toBeUndefined()
      expect(state.resolves).toBe(0)
    }
  })
  test("an OAuth provider is still refused an external connection", async () => {
    const { ctx, state } = fixture()
    state.connection = { type: "credential", id: "fixture", method: "external" }
    expect(await subscription(ctx, "anthropic")).toBeUndefined()
    expect(state.resolves).toBe(0)
  })
  test("identify leaves the proof as it is, sole included", async () => {
    const { ctx } = external()
    const auth = await subscription(ctx, "claude-agent")
    const failing: IdentityContext = {
      integration: {
        get: async () => {
          throw new Error("fixture")
        },
      },
    }
    expect(await identify(failing, auth!.proof)).toEqual(auth!.proof)
    const listed: IdentityContext = {
      integration: {
        get: async () => ({
          data: {
            connections: [
              { type: "credential", id: "cred_fixture", method: "external" },
            ],
          },
        }),
      },
    }
    expect(await identify(listed, auth!.proof)).toEqual(auth!.proof)
  })
})

describe("login identity for Quota 6 rows", () => {
  const proof: AccountProof = {
    connectionID: "fixture-a",
    providerID: "anthropic",
    methodID: "claude-max",
    type: "oauth",
  }
  const login = (id: string, label?: string, method = "oauth") => ({
    type: "credential",
    id,
    method,
    ...(label === undefined ? {} : { label }),
  })
  const ctx = (connections: unknown): IdentityContext => ({
    integration: {
      get: async ({ integrationID }) => {
        expect(integrationID).toBe("anthropic")
        return { data: { connections: connections as any } }
      },
    },
  })

  test("a label only this login carries names it", async () => {
    expect(
      await identify(
        ctx([login("fixture-a", " Work "), login("fixture-b", "Home")]),
        proof,
      ),
    ).toEqual({ ...proof, label: "Work" })
  })
  test("the only subscription login is sole, labelled or not", async () => {
    expect(
      await identify(
        ctx([login("fixture-a"), login("fixture-key", "Key", "api")]),
        proof,
      ),
    ).toEqual({ ...proof, sole: true })
    expect(await identify(ctx([login("fixture-a", "Work")]), proof)).toEqual({
      ...proof,
      label: "Work",
      sole: true,
    })
  })
  test("a shared, blank or missing label names nothing", async () => {
    for (const connections of [
      [login("fixture-a", "Work"), login("fixture-b", "Work ")],
      [login("fixture-a", "  "), login("fixture-b", "Home")],
      [login("fixture-a"), login("fixture-b")],
    ])
      expect(await identify(ctx(connections), proof)).toEqual(proof)
  })
  test("an unlisted login or an unreadable integration adds nothing", async () => {
    expect(await identify(ctx([login("fixture-b", "Work")]), proof)).toEqual(
      proof,
    )
    expect(await identify(ctx(undefined), proof)).toEqual(proof)
    const failing: IdentityContext = {
      integration: {
        get: async () => {
          throw new Error("fixture")
        },
      },
    }
    expect(await identify(failing, proof)).toEqual(proof)
  })
})
