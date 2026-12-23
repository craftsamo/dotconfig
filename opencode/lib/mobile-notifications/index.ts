import official from "opencode-mobile-notifications"
import type { Cleanup, WaitingContext, WaitingDeps } from "./runtime"
import { defaultWaitingDeps, watchWaiting } from "./waiting"

export type NotifyDeps = WaitingDeps & {
  official(ctx: WaitingContext): Promise<Cleanup | void>
}

export const defaultDeps: NotifyDeps = {
  ...defaultWaitingDeps,
  official: (ctx) => official.setup(ctx as never),
}

/**
 * The official opencode-mobile-notifications plugin, unchanged, plus a push
 * when a run has been waiting for a permission or a question answer.
 *
 * The id below is the official one on purpose: plugin storage is namespaced by
 * plugin id, and the iOS app looks for an active plugin with that id. Keeping
 * it keeps the existing pairing and lets the watcher read the official
 * plugin's storage keys.
 */
export async function setupMobileNotifications(
  ctx: WaitingContext,
  deps: NotifyDeps = defaultDeps,
): Promise<() => Promise<void>> {
  const cleanup = await deps.official(ctx)
  let stop: (() => void) | undefined
  try {
    stop = watchWaiting(ctx, deps)
  } catch {
    console.warn("[mobile-notifications] Waiting notifications unavailable.")
  }
  return async () => {
    stop?.()
    await cleanup?.()
  }
}

export default {
  id: "opencode-notify-callback",
  setup: setupMobileNotifications,
}
