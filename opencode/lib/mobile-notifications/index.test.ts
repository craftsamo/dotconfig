import { describe, expect, spyOn, test } from "bun:test"
import {
  createDecipheriv,
  createECDH,
  hkdfSync,
  randomUUID,
} from "node:crypto"
import {
  createNotificationSender,
  DEFAULT_RELAY_ORIGINS,
} from "../../node_modules/opencode-mobile-notifications/src/encryption"
import { fixture, NOW, RELAY, session } from "./fixture"
import plugin, { defaultDeps, setupMobileNotifications } from "./index"

const INFO = "OpenCode mobile notifications v2"

describe("the wrapper", () => {
  const stored = { url: `${RELAY}/main`, savedAt: NOW }

  test("keeps the official id", () => {
    expect(plugin.id).toBe("opencode-notify-callback")
  })

  test("runs the official plugin and cleans both up", async () => {
    const f = fixture({ phones: { ses_main: stored } })
    const ctx = f.context()
    const seen: unknown[] = []
    let cleaned = 0
    const cleanup = await setupMobileNotifications(ctx, {
      ...f.deps,
      official: async (given) => {
        seen.push(given)
        return () => {
          cleaned++
        }
      },
    })
    expect(seen).toEqual([ctx])
    await f.permission()
    await cleanup()
    expect(cleaned).toBe(1)
    expect(f.timers.size).toBe(0)
    await f.expire()
    expect(f.posts).toEqual([])
  })

  test("keeps the official part when the watcher cannot start", async () => {
    const warnings = spyOn(console, "warn").mockImplementation(() => {})
    const f = fixture()
    let cleaned = 0
    const ctx = f.context()
    ctx.event.subscribe = () => {
      throw new Error("no events")
    }
    const cleanup = await setupMobileNotifications(ctx, {
      ...f.deps,
      official: async () => () => {
        cleaned++
      },
    })
    expect(warnings.mock.calls).toEqual([
      ["[mobile-notifications] Waiting notifications unavailable."],
    ])
    warnings.mockRestore()
    await cleanup()
    expect(cleaned).toBe(1)
  })

  test("the default dependencies run the real official plugin", async () => {
    const f = fixture({ options: { tool: false } })
    let registered = 0
    const ctx = {
      ...f.context(),
      rpc: {
        register: async () => {
          registered++
        },
      },
    }
    const cleanup = await setupMobileNotifications(ctx, defaultDeps)
    expect(registered).toBe(1)
    expect(f.signals.map((signal) => signal.aborted)).toEqual([false, false])
    await cleanup()
    expect(f.signals.map((signal) => signal.aborted)).toEqual([true, true])
  })
})

describe("with the official sender", () => {
  test("the phone can decrypt the posted box", async () => {
    const f = fixture({
      sessions: [session("ses_main", { title: "Fix the build" })],
    })
    const ctx = f.context()
    const url = `${DEFAULT_RELAY_ORIGINS[0]}/v2/notify/sealed_token`
    const phone = createECDH("prime256v1")
    const publicKey = phone.generateKeys().toString("base64")
    const ref = randomUUID()
    const { publicKey: serverKey } = await createNotificationSender({
      storage: ctx.storage,
    }).pair({ callbackURL: url, ref, publicKey })
    f.values.set("phone:ses_main", { url, savedAt: NOW })

    const original = globalThis.fetch
    const requests: { url: string; body: string }[] = []
    globalThis.fetch = (async (target: string, init: { body: string }) => {
      requests.push({ url: target, body: init.body })
      return new Response(null, { status: 202 })
    }) as unknown as typeof fetch
    const cleanup = await setupMobileNotifications(ctx, {
      ...f.deps,
      createSender: createNotificationSender,
      official: async () => {},
    })
    try {
      await f.permission()
      await f.expire()
    } finally {
      await cleanup()
      globalThis.fetch = original
    }

    expect(requests.map((request) => request.url)).toEqual([url])
    const box = Buffer.from(JSON.parse(requests[0]!.body).box, "base64")
    const secret = phone.computeSecret(Buffer.from(serverKey, "base64"))
    const key = Buffer.from(
      hkdfSync("sha256", secret, Buffer.from(ref), Buffer.from(INFO), 32),
    )
    const decipher = createDecipheriv("aes-256-gcm", key, box.subarray(0, 12))
    decipher.setAAD(Buffer.from(`${INFO}:${ref}`))
    decipher.setAuthTag(box.subarray(-16))
    const plaintext = Buffer.concat([
      decipher.update(box.subarray(12, -16)),
      decipher.final(),
    ])
    expect(JSON.parse(plaintext.toString())).toEqual({
      title: "Fix the build",
      body: "Needs permission: bash — git push",
      sessionID: "ses_main",
      status: "succeeded",
    })
  })
})
