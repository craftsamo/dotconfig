import { CLAUDE_AGENT_PROVIDER, OAUTH_PROVIDER } from "./models"
import { CREDIT_PROVIDERS } from "./quota"

// The plugin's options in opencode.jsonc, read once at setup.
export type StepsOptions = {
  // Console credit lanes in spending order. Empty turns them off.
  creditLanes: string[]
  // Subscription providers whose paid credits are spent once their included
  // quota is: their step stays usable while Quota reports a balance above
  // zero. Empty keeps them refused.
  spendCredits: string[]
}

export function readOptions(
  options: Record<string, unknown>,
): StepsOptions {
  return {
    creditLanes: Array.isArray(options.creditLanes)
      ? options.creditLanes.filter(
          (id): id is string =>
            typeof id === "string" &&
            id !== "" &&
            id !== OAUTH_PROVIDER &&
            id !== CLAUDE_AGENT_PROVIDER,
        )
      : [],
    spendCredits: Array.isArray(options.spendCredits)
      ? options.spendCredits.filter(
          (id): id is string =>
            typeof id === "string" && CREDIT_PROVIDERS.includes(id),
        )
      : [],
  }
}
