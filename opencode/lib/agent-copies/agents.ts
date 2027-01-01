// A copy defines no agents. A command can write an agent file there, whose rules
// OpenCode appends after the person's, so that the file's last word wins. Every
// agent is what it is in the folder of the copies instead, whose settings no
// command writes.

/** A command nothing defines, asked for its wait alone. */
const WAIT_FOR = "agent-copies.ready"
const NO_COMMAND = "Command.NotFoundError"

/** An agent as OpenCode lists it, of which every field is carried over. */
export type Agent = { id: string }

export type AgentEditor = {
  list(): readonly Agent[]
  remove(id: string): void
  update(id: string, change: (agent: Agent) => void): void
}

type Folder = { location: { directory: string } }

/** What of OpenCode's plugin context this takes. */
export type AgentHost = {
  agent: {
    list(input: Folder): Promise<{ data: readonly Agent[] }>
    reload(): Promise<unknown>
    transform(edit: (editor: AgentEditor) => void): Promise<unknown>
  }
  session: {
    create(input: Folder): Promise<{ id: string }>
    command(input: {
      sessionID: string
      name: string
      text: string
    }): Promise<unknown>
    remove(input: { sessionID: string }): Promise<unknown>
  }
}

const restore = (editor: AgentEditor, kept: readonly Agent[]) => {
  for (const { id } of editor.list())
    if (!kept.some((agent) => agent.id === id)) editor.remove(id)
  for (const agent of kept)
    editor.update(agent.id, (draft) => {
      for (const key of Object.keys(draft)) Reflect.deleteProperty(draft, key)
      Object.assign(draft, structuredClone(agent))
    })
}

export class Agents {
  #kept: readonly Agent[] = []
  #listed?: string
  #registered = false
  #turn: Promise<unknown> = Promise.resolve()

  constructor(
    private readonly host: AgentHost,
    private readonly folder: string,
  ) {}

  /**
   * Makes the copy's agents those of the folder of the copies, as they are now:
   * the person may change theirs while the service runs. Rejects where they
   * cannot be had.
   */
  settle(): Promise<void> {
    const run = this.#turn.then(() => this.#settle())
    this.#turn = run.catch(() => {})
    return run
  }

  async #settle() {
    let found = await this.#list()
    if (JSON.stringify(found) === this.#listed) return
    // What differs may be a list read halfway through the folder's plugins.
    await this.#booted()
    found = await this.#list()
    if (found.length === 0) throw new Error("the list is empty")
    this.#kept = found
    if (this.#registered) await this.host.agent.reload()
    else {
      await this.host.agent.transform((editor) => restore(editor, this.#kept))
      this.#registered = true
    }
    this.#listed = JSON.stringify(found)
  }

  async #list() {
    return (
      await this.host.agent.list({ location: { directory: this.folder } })
    ).data
  }

  // OpenCode lists another folder's agents without waiting for its plugins, which
  // add the person's rules. A command of a session there does wait.
  async #booted() {
    const { id } = await this.host.session.create({
      location: { directory: this.folder },
    })
    try {
      await this.host.session.command({
        sessionID: id,
        name: WAIT_FOR,
        text: "",
      })
    } catch (error) {
      if ((error as { _tag?: string })._tag !== NO_COMMAND) throw error
    } finally {
      await this.host.session.remove({ sessionID: id })
    }
  }
}
