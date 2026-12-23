import type { createNotificationSender } from "../../node_modules/opencode-mobile-notifications/src/encryption"

export type Cleanup = () => unknown

export type Sender = ReturnType<typeof createNotificationSender>

export type Session = {
  id: string
  parentID?: string
  title?: string
  metadata?: Record<string, unknown>
  location: { directory: string }
}

/** V2 structural API with no SDK dependency: what the watcher reads. */
export type WaitingContext = {
  options: Record<string, unknown>
  location: { directory: string }
  storage: Parameters<typeof createNotificationSender>[0]["storage"]
  event: {
    subscribe(input: { signal: AbortSignal }): AsyncIterable<unknown>
  }
  session: {
    get(
      input: { sessionID: string },
      options: { signal: AbortSignal },
    ): Promise<Session>
  }
}

export type WaitingDeps = {
  createSender: typeof createNotificationSender
  now(): number
  /** Runs `run` after `ms`; calling the result cancels it. */
  schedule(run: () => void, ms: number): () => void
}
