import { CLAUDE_AGENT_PROVIDER, type ModelRef } from "./models"
import { LOGIN_NAMES } from "./names"

const FABLE = /fable/i

/**
 * A usage window several steps share: a credit lane (every model of it) or a
 * subscription provider. The fallback package cools down only the model that
 * hit a limit.
 */
export type Window = { key: string; name: string }

export type WindowEnv = {
  creditLanes: readonly string[]
}

// The window a model draws on; undefined for a model that shares none.
export async function windowOf(
  model: ModelRef,
  env: WindowEnv,
): Promise<Window | undefined> {
  const { providerID } = model
  if (env.creditLanes.includes(providerID))
    return { key: `lane:${providerID}`, name: `credit lane ${providerID}` }
  if (Object.hasOwn(LOGIN_NAMES, providerID)) {
    const login = `the active ${LOGIN_NAMES[providerID]} login`
    // Fable has a weekly window of its own on the Claude Code account.
    if (providerID === CLAUDE_AGENT_PROVIDER && FABLE.test(model.id))
      return { key: `${providerID}:fable`, name: `Fable on ${login}` }
    return { key: providerID, name: login }
  }
  return undefined
}

// Windows held spent until the end a limit gave, in memory only.
export class Windows {
  private until = new Map<string, number>()

  get empty(): boolean {
    return this.until.size === 0
  }

  // A later end wins; one already past holds nothing.
  hold(key: string, until: number, now: number): void {
    if (!Number.isFinite(until) || until <= now) return
    this.until.set(key, Math.max(until, this.until.get(key) ?? 0))
  }

  // The end of the hold on a window, or undefined once it is over.
  heldUntil(key: string, now: number): number | undefined {
    const until = this.until.get(key)
    if (until === undefined) return undefined
    if (until <= now) {
      this.until.delete(key)
      return undefined
    }
    return until
  }
}
