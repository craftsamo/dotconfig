// The rules of a session, asked about the names the model gave: OpenCode's own
// tools only ever ask about the private folder.

import type { Request } from "./decide"
import type { ToolContext } from "./tools"

/** The call a request comes from, as a tool is told it. */
export type Caller = Omit<ToolContext, "signal">

export type Assert = (input: {
  sessionID: string
  agent: string
  action: string
  resources: string[]
  source: { type: "tool"; messageID: string; id: string }
}) => Promise<void>

export type Asked = Request & {
  sessionID: string
  source?: { id: string }
}

export const callKey = (sessionID: string, id: string): string =>
  `${sessionID}/${id}`

export class Rules {
  readonly #asking = new Map<string, Asked>()

  constructor(private readonly ask: Assert) {}

  /** Rejects with the words of the rule that denies it. */
  async assert(
    { sessionID, agent, messageID, id }: Caller,
    action: string,
    resources: readonly string[],
  ): Promise<void> {
    const key = callKey(sessionID, id)
    this.#asking.set(key, { sessionID, action, resources })
    try {
      await this.ask({
        sessionID,
        agent,
        action,
        resources: [...resources],
        source: { type: "tool", messageID, id },
      })
    } finally {
      this.#asking.delete(key)
    }
  }

  /**
   * Whether a request is one that was asked here. One from inside Code Mode
   * names the `execute` call as its source, and so is none.
   */
  own({ sessionID, action, resources, source }: Asked): boolean {
    const asking = source && this.#asking.get(callKey(sessionID, source.id))
    return (
      asking?.action === action &&
      resources.every((resource) => asking.resources.includes(resource))
    )
  }
}
