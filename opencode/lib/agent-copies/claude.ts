import type { SystemPart } from "./note"

/**
 * Where OpenCode's provider for Claude keeps the instructions it hands over. It
 * takes them out of the system prompt in a hook that runs before this plugin's
 * (OpenCode's claude-agent/instructions.ts).
 */
const TAKEN = "claudeCodeInstructions"
/** The entries that Claude Code writes by itself, which the provider leaves out. */
const WRITTEN_BY_CLAUDE = new Set(["core/date", "core/environment"])

/**
 * Has Claude told what stands in the system prompt now, as every other model is.
 * Changes nothing in a request for another provider.
 */
export function retell(
  system: readonly SystemPart[],
  options: Record<string, unknown> | undefined,
): void {
  if (options?.[TAKEN] === undefined) return
  // The first part is OpenCode's own prompt, whose place Claude Code's takes.
  options[TAKEN] = system
    .slice(1)
    .flatMap(
      (part) =>
        part.metadata?.experimental?.instructions
          ?.filter(({ key }) => !WRITTEN_BY_CLAUDE.has(key))
          .map(({ text }) => text) ?? [part.text],
    )
    .filter(Boolean)
    .join("\n\n")
}
