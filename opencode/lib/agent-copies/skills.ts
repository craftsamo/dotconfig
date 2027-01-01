// A skill of the person's is loaded by OpenCode itself. Every other counts as the
// repository's, whose files a command may have changed: the sandbox opens those.
import { realpathSync } from "node:fs"
import { basename, dirname, join, resolve } from "node:path"
import { type Copy, home, onDisk, within } from "./copy"
import type { Direct } from "./direct"
import type { Rules } from "./rules"
import type { Execute, ToolResult } from "./tools"
import { fetchPath } from "./transfer"

/** Begins the address of a skill that lies in no folder. */
export const SKILL_SCHEME = "skill://"
const MANIFEST = "SKILL.md"
const FILES_SHOWN = 10

// What OpenCode lists beside a skill, without the folders it passes over.
const BESIDE = `cd "$1" && /usr/bin/find . \\( -name node_modules -o -name .git -o -name .venv -o -name venv -o -name __pycache__ \\) -prune -o -type f ! -name ${MANIFEST} -print0`

/** A skill as OpenCode lists it. */
export type ListedSkill = { id: string; name: string; path: string }

// Where the person's skills lie, and where OpenCode keeps what it downloads.
const personal = () => {
  const folder = (variable: string, fallback: string) =>
    join(process.env[variable] || join(home(), fallback), "opencode")
  const config =
    process.env.OPENCODE_CONFIG_DIR || folder("XDG_CONFIG_HOME", ".config")
  const cache = folder("XDG_CACHE_HOME", ".cache")
  return [
    join(home(), ".agents/skills"),
    join(home(), ".claude/skills"),
    join(config, "skill"),
    join(config, "skills"),
    join(cache, "npm"),
    join(cache, "skills"),
  ].flatMap((at) => [at, onDisk(at)])
}

/** By the path as it is listed: a link in a copy makes no skill the person's. */
export const isPersons = (path: string): boolean =>
  path.startsWith(SKILL_SCHEME) ||
  personal().some((folder) => within(resolve(path), folder))

/**
 * Whether a skill stays in the list: one that is not the person's and whose
 * file lies outside the copy does not, so that its description is not shown.
 */
export const listed = (copy: Copy, path: string): boolean => {
  if (isPersons(path)) return true
  try {
    return within(realpathSync.native(path), copy.folder)
  } catch {
    return false
  }
}

// The text after the frontmatter, as OpenCode's parser takes it.
const body = (text: string) => {
  const source = text.replace(/^\uFEFF/, "")
  if (!source.startsWith("---") || source[3] === "-") return source
  const end = source.indexOf("\n---", 3)
  return end < 0 ? "" : source.slice(end + "\n---".length)
}

// The form of OpenCode's `Skill.toModelOutput`.
const block = (
  name: string,
  content: string,
  directory: string,
  files: readonly string[],
) =>
  [
    `<skill_content name="${name}">`,
    `# Skill: ${name}`,
    "",
    content.trim(),
    "",
    `Base directory for this skill: ${directory}`,
    "Relative paths in this skill (e.g., scripts/, reference/) are relative to this base directory.",
    "Note: file list is sampled.",
    "",
    "<skill_files>",
    ...files.map((file) => `<file>${file}</file>`),
    "</skill_files>",
    "</skill_content>",
  ].join("\n")

const load = async (
  copy: Copy,
  { name, path }: ListedSkill,
  signal: AbortSignal,
): Promise<ToolResult> => {
  const found = await fetchPath(copy, path, path, signal)
  if (found.type !== "file") throw new Error(`${path} is not a file`)
  const directory = dirname(path)
  let files: string[] = []
  if (basename(path) === MANIFEST) {
    const { stdout } = await copy.run(BESIDE, [directory], { signal })
    files = stdout
      .toString()
      .split("\0")
      .filter(Boolean)
      .map((file) => join(directory, file))
      .toSorted()
      .slice(0, FILES_SHOWN)
  }
  const content = block(name, body(found.bytes.toString()), directory, files)
  return {
    output: { directory, content },
    content,
    metadata: { name, directory },
  }
}

/** What takes the place of the `skill` tool's executor, given the one it had. */
export const skillTool =
  (
    copy: Copy,
    rules: Rules,
    direct: Direct,
    list: () => Promise<readonly ListedSkill[]>,
  ) =>
  (original: Execute): Execute =>
  async (input, context) => {
    const id = String(input.id)
    const skill = (await list()).find((one) => one.id === id)
    if (skill && !isPersons(skill.path)) {
      await rules.assert(context, "skill", [id])
      return load(copy, skill, context.signal).catch((error: Error) => {
        throw new Error(`Unable to load skill ${id}: ${error.message}`)
      })
    }
    const result = await original(input, context)
    const directory = result.metadata?.directory
    if (typeof directory !== "string" || directory.startsWith(SKILL_SCHEME))
      return result
    // A command may have made a skill of the same name since the list was read.
    if (!isPersons(directory))
      throw new Error(
        `The skill ${id} changed while it was loaded: load it again.`,
      )
    direct.opened(directory)
    return result
  }
