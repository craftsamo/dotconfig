import { CLAUDE_AGENT_PROVIDER, OAUTH_PROVIDER } from "./models"

// How the subscription providers a step can run on are named in a reason.
export const LOGIN_NAMES: Readonly<Record<string, string>> = {
  [OAUTH_PROVIDER]: "Claude",
  [CLAUDE_AGENT_PROVIDER]: "Claude Code",
  openai: "ChatGPT",
  xai: "xAI",
}
