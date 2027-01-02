import { type AgentHost, Agents } from "./agents"
import { changes, type VcsDefinition } from "./changes"
import { retell } from "./claude"
import { Copy } from "./copy"
import { type Reach, refusal } from "./decide"
import { Direct } from "./direct"
import { fileTools } from "./file-tools"
import { Instructions } from "./instructions"
import { Mirror } from "./mirror"
import { note, place, type SystemPart, unready } from "./note"
import { type Asked, type Assert, callKey, Rules } from "./rules"
import { type ListedSkill, listed, SKILL_SCHEME, skillTool } from "./skills"
import { type Execute, otherTool, TOOLS } from "./tools"
import {
  cutUpdates,
  instructionFiles,
  type RequestMessage,
  replaceSections,
} from "./top-instructions"

type Call = { tool: string; id: string; sessionID: string }

type PermissionEvent = Asked & {
  effect: "allow" | "ask" | "deny"
  message?: string
}

type SessionEvent = {
  sessionID: string
  system: SystemPart[]
  messages: RequestMessage[]
  options?: Record<string, unknown>
  tools?: Record<string, unknown>
}

type Hook<Events> = <Name extends keyof Events>(
  name: Name,
  callback: (event: Events[Name]) => void | Promise<void>,
) => Promise<unknown>

/** V2 structural API with no SDK dependency: what the plugin uses. */
export type Context = {
  options: Record<string, unknown>
  location: { directory: string }
  agent: AgentHost["agent"]
  tool: {
    transform(
      edit: (editor: {
        list(): readonly { id: string }[]
        remove(id: string): void
        update(id: string, change: (tool: { execute: Execute }) => void): void
      }) => void,
    ): Promise<unknown>
    hook: Hook<{ "execute.before": Call; "execute.after": Call }>
  }
  skill: {
    list(): Promise<{ data: readonly ListedSkill[] }>
    transform(
      edit: (editor: {
        list(): readonly ListedSkill[]
        remove(id: string): void
      }) => void,
    ): Promise<unknown>
  }
  permission: { assert: Assert; hook: Hook<{ evaluate: PermissionEvent }> }
  shell: { hook: Hook<{ "create.before": { shell: string } }> }
  session: AgentHost["session"] & {
    hook: Hook<
      Record<"context" | "compaction" | "generate", SessionEvent> & {
        prompt: unknown
      }
    >
  }
  vcs: {
    transform(
      edit: (editor: { add(definition: VcsDefinition): void }) => void,
    ): Promise<unknown>
  }
}

const message = (error: unknown) =>
  error instanceof Error ? error.message : String(error)

/**
 * Keeps the sessions of an agent's copy in the sandbox that holds the agent's
 * shell, and asks nobody anything there (opencode/README.md, "Sessions in an
 * agent's copies"). Registers nothing in any other folder.
 */
export async function setup(ctx: Context): Promise<void> {
  const { folders } = ctx.options
  const copy = Copy.at(
    ctx.location.directory,
    Array.isArray(folders) ? folders.map(String) : [],
  )
  if (!copy) return
  // Why nothing runs here: for good, or until a later prompt finds the agents.
  let failed: string | undefined
  let unsettled: string | undefined
  const stopped = () => failed ?? unsettled
  const fail = (error: unknown) => {
    failed = `the plugin that holds this copy in its sandbox failed (${message(error)})`
  }
  // A transform that throws would have OpenCode drop the plugin, and with it
  // every refusal.
  const guarded =
    <Editor>(edit: (editor: Editor) => void) =>
    (editor: Editor) => {
      try {
        edit(editor)
      } catch (error) {
        fail(error)
      }
    }
  const calls = new Map<string, string>()

  const register = async () => {
    const rules = new Rules((input) => ctx.permission.assert(input))
    const mirror = new Mirror(copy)
    const direct = new Direct()
    const instructions = new Instructions(copy)
    const reach: Reach = {
      mirrored: (path) => mirror.holds(path),
      reads: (resource) =>
        resource.startsWith(SKILL_SCHEME) || direct.reads(copy.path(resource)),
      lists: (folder) => direct.lists(folder),
    }
    await ctx.permission.hook("evaluate", async (event) => {
      let reason = stopped()
      try {
        reason ??= rules.own(event)
          ? undefined
          : await refusal(
              event,
              event.source &&
                calls.get(callKey(event.sessionID, event.source.id)),
              reach,
            )
      } catch (error) {
        reason = `Refused, since it could not be decided here: ${message(error)}`
      }
      event.effect = reason === undefined ? "allow" : "deny"
      if (reason !== undefined) event.message = reason
    })
    await ctx.shell.hook("create.before", (event) => {
      const reason = stopped()
      if (reason) throw new Error(`Nothing runs here: ${reason}`)
      const shell = copy.shell()
      if (!shell)
        throw new Error(
          "Nothing runs here: the settings of the copies name no shell. Run dotconfig's install.sh, which links them.",
        )
      event.shell = shell
    })

    // What OpenCode adds from the copy after every plugin's setup is taken out
    // here: skills that lead outside, and the copy's agents.
    const agents = new Agents(
      {
        agent: {
          ...ctx.agent,
          transform: (edit) => ctx.agent.transform(guarded(edit)),
        },
        session: ctx.session,
      },
      copy.copies,
    )
    let hidden: Promise<unknown> | undefined
    const settle = async () => {
      try {
        await (hidden ??= ctx.skill.transform(
          guarded((editor) => {
            for (const skill of editor.list())
              if (!listed(copy, skill.path)) editor.remove(skill.id)
          }),
        ))
        await agents.settle()
        unsettled = undefined
      } catch (error) {
        unsettled = `the agents of ${copy.copies} cannot be had (${message(error)})`
      }
    }
    let settled: Promise<void> | undefined
    await ctx.session.hook("prompt", () => (settled = settle()))

    const tell = async ({ system, messages, options }: SessionEvent) => {
      // A resumed turn has no prompt, and its first system prompt is built by now.
      await (settled ??= settle())
      const reason = stopped()
      // OpenCode's go also where nothing works, and the sandbox reads none.
      const files = instructionFiles(copy)
      replaceSections(system, files, reason ? "" : await instructions.top())
      cutUpdates(messages, files.theirs)
      place(
        system,
        reason
          ? unready(reason)
          : await copy.ready().then(
              ({ scratch }) => note(scratch),
              (error: unknown) => unready(message(error)),
            ),
      )
      retell(system, options)
    }
    await ctx.session.hook("context", async (event) => {
      for (const name of Object.keys(event.tools ?? {}))
        if (!TOOLS.has(name)) delete event.tools?.[name]
      await tell(event)
    })
    await ctx.session.hook("compaction", async (event) => {
      instructions.forget(event.sessionID)
      await tell(event)
    })
    await ctx.session.hook("generate", tell)
    await ctx.tool.hook("execute.after", ({ sessionID, id }) => {
      calls.delete(callKey(sessionID, id))
    })
    await ctx.vcs.transform(guarded((editor) => editor.add(changes(copy))))

    const replaced = {
      ...fileTools(copy, rules, mirror, direct, instructions),
      skill: skillTool(
        copy,
        rules,
        direct,
        async () => (await ctx.skill.list()).data,
      ),
    }
    await ctx.tool.transform(
      guarded((editor) => {
        for (const { id } of editor.list())
          if (!TOOLS.has(id)) editor.remove(id)
        for (const [id, over] of Object.entries(replaced))
          editor.update(id, (tool) => {
            tool.execute = over(tool.execute)
          })
      }),
    )
  }

  // First, so that whatever fails after it leaves every call refused.
  await ctx.tool.hook("execute.before", async ({ tool, sessionID, id }) => {
    const reason = stopped()
    if (reason) throw new Error(`Nothing works here: ${reason}`)
    if (!TOOLS.has(tool)) throw new Error(otherTool(tool))
    await copy.ready()
    calls.set(callKey(sessionID, id), tool)
  })
  // A setup that rejected would have OpenCode drop the refusals with it.
  await register().catch(fail)
}

export default { id: "dotconfig.agent-copies", setup }
