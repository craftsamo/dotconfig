// The package's `exports` exposes only ".", so the sender is imported by a
// relative path, which bypasses it. These are internals: re-check them (and
// the storage keys read below) whenever the pinned version is bumped.
import {
  createNotificationSender,
  DEFAULT_RELAY_ORIGINS,
} from "../../node_modules/opencode-mobile-notifications/src/encryption"
import type { Session, WaitingContext, WaitingDeps } from "./runtime"
import { readLanguage, type Subject, waitingBody } from "./text"

const DEFAULT_WAIT_SECONDS = 30
const MAX_WAIT_SECONDS = 3_600
/** Past the longest wait, so no copy's timer outlives another's claim. */
const CLAIM_TTL_MS = 2 * 60 * 60_000
/** The official plugin's lifetime for a stored phone callback. */
const PHONE_TTL_MS = 30 * 24 * 60 * 60_000
const MAX_ANCESTRY = 8

type Request = { id: string; sessionID: string; subject: Subject }

type Tracked = Request & { settled: boolean; cancel: () => void }

/**
 * Request ids already announced, shared by every copy of this plugin in the
 * server process: a reload can leave an older copy listening.
 */
const claims: Map<string, number> = ((
  globalThis as { __dotconfigMobileWaiting?: Map<string, number> }
).__dotconfigMobileWaiting ??= new Map())

/** The requests not announced yet; synchronous, so no copy can interleave. */
function claim(requests: Tracked[], now: number): Tracked[] {
  for (const [id, at] of claims)
    if (now - at > CLAIM_TTL_MS) claims.delete(id)
  return requests.filter(({ id }) => {
    if (claims.has(id)) return false
    claims.set(id, now)
    return true
  })
}

const warn = (message: string) =>
  console.warn(`[mobile-notifications] ${message}`)

export const defaultWaitingDeps: WaitingDeps = {
  createSender: createNotificationSender,
  now: Date.now,
  schedule: (run, ms) => {
    const timer = setTimeout(run, ms)
    timer.unref?.()
    return () => clearTimeout(timer)
  },
}

type Data = Record<string, unknown>

const record = (value: unknown): Data | undefined =>
  value && typeof value === "object" && !Array.isArray(value)
    ? (value as Data)
    : undefined

/** The request an event starts waiting on, if it starts one. */
function asked(type: unknown, data: Data): Request | undefined {
  if (type === "permission.asked") {
    const { id, sessionID, action, resources } = data
    if (typeof id !== "string" || typeof sessionID !== "string") return
    const resource = Array.isArray(resources) ? resources[0] : undefined
    return {
      id,
      sessionID,
      subject: {
        kind: "permission",
        action: typeof action === "string" ? action : "",
        resource: typeof resource === "string" ? resource : undefined,
      },
    }
  }
  if (type === "form.created") {
    const form = record(data.form)
    if (record(form?.metadata)?.kind !== "question") return
    const { id, sessionID, title, fields } = form as Data
    if (typeof id !== "string" || typeof sessionID !== "string") return
    const field = record(Array.isArray(fields) ? fields[0] : undefined)
    const text = [field?.description, field?.title, title].find(
      (value): value is string =>
        typeof value === "string" && value.trim() !== "",
    )
    return { id, sessionID, subject: { kind: "question", text: text ?? "" } }
  }
}

function waitMs(options: Record<string, unknown>): number {
  const value = options.waitSeconds
  const seconds =
    typeof value === "number" && Number.isFinite(value)
      ? Math.min(MAX_WAIT_SECONDS, Math.max(0, value))
      : DEFAULT_WAIT_SECONDS
  return seconds * 1_000
}

/** Read as the official plugin does, so both accept the same URLs. */
function relayOptions(options: Record<string, unknown>) {
  const origins: unknown[] = Array.isArray(options.relayOrigins)
    ? options.relayOrigins
    : DEFAULT_RELAY_ORIGINS
  return {
    allowHTTP: options.allowHTTP === true,
    relayOrigins: new Set(
      origins.flatMap((value) => {
        try {
          return typeof value === "string" ? [new URL(value).origin] : []
        } catch {
          return []
        }
      }),
    ),
  }
}

/**
 * Pushes to the phone when a permission or a question has gone unanswered for
 * `waitSeconds`. Returns the function that stops it.
 */
export function watchWaiting(
  ctx: WaitingContext,
  deps: WaitingDeps = defaultWaitingDeps,
): () => void {
  const controller = new AbortController()
  const { signal } = controller
  const wait = waitMs(ctx.options)
  const language = readLanguage(ctx.options.language)
  const sender = deps.createSender({
    storage: ctx.storage,
    ...relayOptions(ctx.options),
    signal,
  })
  /** Every request still waiting, oldest first. */
  const requests = new Map<string, Tracked>()

  const load = (sessionID: string) =>
    ctx.session.get({ sessionID }, { signal })

  /** The official plugin's stored callback. Read only: its keys are its own. */
  const storedURL = async (sessionID: string) => {
    const value = await ctx.storage
      .get(`phone:${sessionID}`)
      .catch(() => undefined)
    const entry: Data =
      typeof value === "string" ? { url: value } : (record(value) ?? {})
    if (
      typeof entry.savedAt === "number" &&
      deps.now() - entry.savedAt > PHONE_TTL_MS
    )
      return undefined
    return sender.accept(entry.url)
  }

  /** The app's Always Notify switch, which subagents inherit but never use. */
  const alwaysURL = (session: Session) => {
    if (session.parentID) return undefined
    const notification = record(session.metadata?.notification)
    return notification?.always === true
      ? sender.accept(notification.callbackURL)
      : undefined
  }

  /** The callback of the asking session, or of its nearest ancestor. */
  const findPhone = async (asking: Session) => {
    let session = asking
    for (let depth = 1; ; depth++) {
      const url = (await storedURL(session.id)) ?? alwaysURL(session)
      if (url) return { url: await sender.current(url), session }
      if (!session.parentID || depth >= MAX_ANCESTRY) return undefined
      session = await load(session.parentID)
    }
  }

  /**
   * Announces a request that waited long enough, with everything else its
   * session waits on by then. The others are folded in only when the push goes
   * out: if this one is answered during the lookup, they keep their own timers.
   */
  const announce = async (request: Tracked) => {
    const asking = await load(request.sessionID)
    if (signal.aborted) return
    if (asking.location.directory !== ctx.location.directory) return
    const phone = await findPhone(asking)
    if (signal.aborted || !phone || request.settled) return
    if (claims.has(request.id)) return
    const batch = claim(
      [...requests.values()].filter(
        ({ sessionID }) => sessionID === request.sessionID,
      ),
      deps.now(),
    )
    for (const { cancel } of batch) cancel()
    const { sent } = await sender.post(phone.url, {
      title: phone.session.title || "OpenCode",
      body: waitingBody(
        (batch[0] ?? request).subject,
        batch.length - 1,
        language,
      ),
      sessionID: phone.session.id,
      // The app rejects any status but succeeded, failed and interrupted; the
      // official notify_phone tool sends "succeeded" for the same reason.
      status: "succeeded",
    })
    if (!sent && !signal.aborted) warn("Waiting notification not sent.")
  }

  const fire = (id: string) => {
    const request = requests.get(id)
    if (!request) return
    announce(request).catch(() => {
      if (!signal.aborted) warn("Waiting notification failed.")
    })
  }

  const track = (request: Request) => {
    if (requests.has(request.id)) return
    requests.set(request.id, {
      ...request,
      settled: false,
      cancel: deps.schedule(() => fire(request.id), wait),
    })
  }

  const settle = (request: Tracked) => {
    request.settled = true
    request.cancel()
    requests.delete(request.id)
  }

  const settleRequest = (id: unknown) => {
    const request = typeof id === "string" ? requests.get(id) : undefined
    if (request) settle(request)
  }

  const settleSession = (sessionID: unknown, kind?: Subject["kind"]) => {
    for (const request of requests.values())
      if (
        request.sessionID === sessionID &&
        (!kind || request.subject.kind === kind)
      )
        settle(request)
  }

  const handle = (event: unknown) => {
    const { type, data: payload } = record(event) ?? {}
    const data = record(payload)
    if (!data) return
    switch (type) {
      case "permission.replied":
        settleRequest(data.requestID)
        break
      case "form.replied":
      case "form.cancelled":
        settleRequest(data.id)
        break
      // A run that ends takes its permissions with it. A question can outlive
      // the run that asked, and has its own cancelled event.
      case "session.execution.succeeded":
      case "session.execution.failed":
      case "session.execution.interrupted":
        settleSession(data.sessionID, "permission")
        break
      case "session.deleted":
      case "session.archived":
        settleSession(data.sessionID)
        break
      default: {
        const request = asked(type, data)
        if (request) track(request)
      }
    }
  }

  const events = ctx.event.subscribe({ signal })
  const listen = async () => {
    for await (const event of events) {
      if (signal.aborted) break
      try {
        handle(event)
      } catch {
        warn("Skipped an unreadable event.")
      }
    }
  }
  listen().catch(() => {
    if (!signal.aborted) warn("Event stream ended.")
  })

  return () => {
    controller.abort()
    for (const request of requests.values()) request.cancel()
    requests.clear()
  }
}
