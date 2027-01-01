// OpenCode's `read`, `write`, `edit` and `patch`, each on files the sandbox
// hands out: the model keeps the tools it knows, and the kernel decides about
// every file.
import { statSync } from "node:fs"
import { dirname, isAbsolute, join } from "node:path"
import type { Copy } from "./copy"
import type { Direct } from "./direct"
import type { Instructions } from "./instructions"
import type { Mirror } from "./mirror"
import { patchPaths } from "./patch"
import type { Rules } from "./rules"
import { SKILL_SCHEME } from "./skills"
import type { Execute, ToolContext, ToolResult } from "./tools"

const followed = (result: ToolResult, text: string): ToolResult => {
  if (!text) return result
  const { content } = result
  return {
    ...result,
    content:
      typeof content === "string"
        ? `${content}\n\n${text}`
        : [...(content ?? []), { type: "text", text: `\n\n${text}` }],
  }
}

// As OpenCode's own tool asks whether it is a folder.
const isFolder = (path: string) => {
  try {
    return statSync(path).isDirectory()
  } catch {
    return false
  }
}

/** What takes the place of each tool's executor, given the one it had. */
export function fileTools(
  copy: Copy,
  rules: Rules,
  mirror: Mirror,
  direct: Direct,
  instructions: Instructions,
): Record<string, (original: Execute) => Execute> {
  // A deny of the rules holds for the name the model gave, before anything is
  // opened. Outside the copy, what OpenCode's tool would ask for first: a read
  // of a folder names that folder, and every other call the one a file lies in.
  const allowed = async (
    context: ToolContext,
    action: "read" | "edit",
    given: readonly string[],
  ) => {
    const named = given.map((name) => {
      const path = copy.path(name)
      return { path, resource: copy.resource(path) }
    })
    const outside = named.flatMap(({ path, resource }) =>
      isAbsolute(resource)
        ? [join(action === "read" && isFolder(path) ? path : dirname(path), "*")]
        : [],
    )
    if (outside.length > 0)
      await rules.assert(context, "external_directory", [...new Set(outside)])
    await rules.assert(context, action, [
      ...new Set(named.map(({ resource }) => resource)),
    ])
  }

  const read =
    (original: Execute): Execute =>
    async (input, context) => {
      const given = String(input.path)
      const path = copy.path(given)
      // OpenCode's own asks then name what the model named.
      if (given.startsWith(SKILL_SCHEME) || direct.reads(path))
        return original(input, context)
      await allowed(context, "read", [given])
      const beside = instructions.beside(
        context.sessionID,
        path,
        context.signal,
      )
      const result = await mirror.read(given, context.signal, (at) =>
        original({ ...input, path: at }, context),
      )
      return followed(result, (await beside)())
    }

  const change =
    (original: Execute): Execute =>
    async (input, context) => {
      const given = String(input.path)
      await allowed(context, "edit", [given])
      return mirror.change([given], context.signal, (at) =>
        original({ ...input, path: at(given) }, context),
      )
    }

  const patch =
    (original: Execute): Execute =>
    async (input, context) => {
      const named = patchPaths(String(input.patchText))
      // Such a patch fails on its text, before it opens anything.
      if (named.paths.length === 0) return original(input, context)
      await allowed(context, "edit", named.paths)
      return mirror.change(named.paths, context.signal, (at) =>
        original({ ...input, patchText: named.with(at) }, context),
      )
    }

  return { read, write: change, edit: change, patch }
}
