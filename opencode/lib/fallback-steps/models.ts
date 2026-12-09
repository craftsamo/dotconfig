export type ModelRef = {
  id: string
  providerID: string
  variant?: string
}

export const OAUTH_PROVIDER = "anthropic"

/** The OAuth method the Claude login plugin registers. An API key never qualifies. */
export const CLAUDE_METHODS: readonly string[] = ["claude-max"]

/** OpenCode's built-in provider that runs on Claude Code's own login. */
export const CLAUDE_AGENT_PROVIDER = "claude-agent"

/** The package of the `claude-agent` provider, without any `aisdk:` prefix. */
export const CLAUDE_AGENT_PACKAGE = "@opencode/claude-agent"

/** The external login method OpenCode registers for Claude Code's login. */
export const CLAUDE_AGENT_METHODS: readonly string[] = ["claude-login"]
