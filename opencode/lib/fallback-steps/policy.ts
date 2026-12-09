import {
  CLAUDE_AGENT_METHODS,
  CLAUDE_AGENT_PACKAGE,
  CLAUDE_AGENT_PROVIDER,
  CLAUDE_METHODS,
} from "./models"

export type QuotaProof = {
  state: "available" | "exhausted" | "unknown"
  observedAt: number
  resetAt?: number
  reason?: string
}

export type AccountProof = {
  connectionID: string
  providerID: string
  methodID: string
  type: "oauth" | "external"
  // How Quota 6 names this login's rows, its export having no connection ID:
  // the login's label when no other login of the integration carries it, and
  // whether it is the integration's only subscription login.
  label?: string
  sole?: boolean
}

// Quota checks a provider when something asks (the TUI's sidebar, /quota, a
// model turn, a limit), at most every providers.checking.minIntervalMs (two
// minutes here, five by default). This allows the default and a missed check.
export const QUOTA_MAX_AGE_MS = 6 * 60_000

/**
 * How a subscription provider's login is held: `type` is both the active
 * connection's method and the resolved credential's type, and `methods` are
 * the login methods the provider's built-in plugin registers. An API key
 * never qualifies. An external login (Claude Code's own) has no token for
 * OpenCode to read and belongs to one package, named by `package`.
 */
export type LoginPolicy = {
  type: AccountProof["type"]
  methods: readonly string[]
  package?: string
}

// The subscription logins that qualify, by provider.
export const LOGINS: Readonly<Record<string, LoginPolicy>> = {
  anthropic: { type: "oauth", methods: CLAUDE_METHODS },
  openai: { type: "oauth", methods: ["chatgpt-browser", "chatgpt-headless"] },
  xai: { type: "oauth", methods: ["device"] },
  [CLAUDE_AGENT_PROVIDER]: {
    type: "external",
    methods: CLAUDE_AGENT_METHODS,
    package: CLAUDE_AGENT_PACKAGE,
  },
}

export function freshState(
  quota: QuotaProof,
  now: number,
): "available" | "exhausted" | undefined {
  if (!Number.isFinite(quota.observedAt) || !Number.isFinite(now))
    return undefined
  const age = now - quota.observedAt
  if (age < 0) return undefined
  if (quota.state === "exhausted") {
    // A window can't recover before its reset, however old the observation.
    if (quota.resetAt !== undefined)
      return Number.isFinite(quota.resetAt) && quota.resetAt > now
        ? "exhausted"
        : undefined
    return age <= QUOTA_MAX_AGE_MS ? "exhausted" : undefined
  }
  if (age > QUOTA_MAX_AGE_MS) return undefined
  if (quota.state === "available") return "available"
  return undefined
}
