import { basename, dirname } from "node:path"
import { otherTool, TOOLS } from "./tools"
import { webRefusal } from "./web"

/** What OpenCode's permission hook says of one request. */
export type Request = {
  action: string
  resources: readonly string[]
}

/** What the file actions reach without the sandbox. */
export type Reach = {
  /** A path in the private folder of a running call. */
  mirrored(path: string): boolean
  /** A resource that is read as it stands. */
  reads(resource: string): boolean
  /** A folder outside the Location that may be asked for. */
  lists(folder: string): boolean
}

const closed = (resource: string) =>
  `${resource} is not reached this way here: read and change files with read, write, edit and patch, or in the shell.`

/**
 * Why a request is refused in a copy, or undefined where it is allowed, whatever
 * the person's rules would have asked. `tool` is the name of the call that
 * asks: for a call inside Code Mode, `execute`.
 */
export async function refusal(
  request: Request,
  tool: string | undefined,
  reach: Reach,
): Promise<string | undefined> {
  const { action, resources } = request
  const unless = (passes: (resource: string) => boolean) => {
    const refused = resources.find((resource) => !passes(resource))
    return refused === undefined ? undefined : closed(refused)
  }
  switch (action) {
    case "shell":
      return tool === "shell"
        ? undefined
        : "Only the shell tool runs commands here: OpenCode's own API is outside the sandbox."
    case "external_directory":
      if (tool === "shell") return undefined
      return unless((resource) => {
        const folder = basename(resource) === "*" ? dirname(resource) : resource
        return reach.mirrored(folder) || reach.lists(folder)
      })
    case "read":
      return unless((path) => reach.mirrored(path) || reach.reads(path))
    case "edit":
      return unless((path) => reach.mirrored(path))
    case "webfetch": {
      // A program's `fetch` asks this too, and takes options, such as a socket
      // or a proxy, that the request does not show.
      if (tool !== "webfetch")
        return "`fetch` does not work here: read a page with the webfetch tool."
      for (const url of resources) {
        const refused = await webRefusal(url)
        if (refused !== undefined) return refused
      }
      return undefined
    }
    default:
      return TOOLS.has(action) ? undefined : otherTool(action)
  }
}
