// What the tests on a real server share: a server with the plugin over a world of
// its own, and the calls a stand-in model makes.
import { afterAll, beforeAll, describe, expect } from "bun:test"
import { join } from "node:path"
import { FOLDERS, makeWorld, type World } from "./fixture"
import { AVAILABLE, OPENCODE, type Server, start, type Turn } from "./harness"

export const TEST_MS = 120_000
export const PLUGIN_ENTRY = {
  package: "./lib/agent-copies",
  options: { folders: FOLDERS },
}
// Everything asks, so that a request nobody judged would be left open.
export const CONFIG = {
  permissions: [{ action: "*", resource: "*", effect: "ask" }],
}

export const suite = (title: string, tests: () => void) =>
  describe.skipIf(!AVAILABLE)(
    AVAILABLE
      ? title
      : `${title} (SKIPPED: there is no OpenCode at ${OPENCODE})`,
    tests,
  )

/**
 * A compaction's summary in the form OpenCode asks for, naming the case that
 * follows it.
 */
export const summary = (next: string) => `## Objective
- CASE:${next}

## Requirements
- (none)

## Decisions
- (none)

## Work State
### Completed
- (none)

### Active
- (none)

### Blocked
- (none)

## Next Move
1. go on

## Relevant Files
- (none)

## Important Context
- (none)
`

/** The query by which the server's API is asked about a folder. */
export const location = (directory: string) =>
  `location[directory]=${encodeURIComponent(directory)}`

/**
 * Starts a server for the tests of a suite. `prepare` writes what must be there
 * before it starts, and names the plugins listed after the one under test.
 * `own` adds rules of the person's, by the world they are about.
 */
export function useServer(
  prepare: (world: World) => unknown[] | void,
  own: (world: World) => object[] = () => [],
) {
  let world: World
  let server: Server
  let copies = 0

  beforeAll(async () => {
    world = makeWorld()
    const others = prepare(world) ?? []
    server = await start(world, {
      name: "server",
      plugins: [PLUGIN_ENTRY, ...others],
      config: { permissions: [...CONFIG.permissions, ...own(world)] },
    })
  }, TEST_MS)

  afterAll(async () => {
    try {
      await server?.stop()
      expect(server?.left()).toEqual([])
    } finally {
      world?.remove()
    }
  }, TEST_MS)

  return () => ({
    world,
    server,
    /** A copy of its own, to be filled before any session opens it. */
    fresh: () => world.clone(join(world.copies, `o/r/n${++copies}`)),
    /** The requests of the model that hold a text. */
    holding: (text: string) =>
      server.sent.filter((body) => body.includes(text)),
    open: async (directory: string) =>
      (
        await server.call(
          "GET",
          `/api/permission/request?${location(directory)}`,
        )
      ).body.data,
  })
}

/** One call a turn, then the end. */
export const each = (calls: NonNullable<Turn["calls"]> = []): Turn[] => [
  ...calls.map((call) => ({ calls: [call] })),
  { text: "done" },
]

const call = (name: string, args: Record<string, unknown>) => ({ name, args })
export const shell = (command: string) => call("shell", { command })
export const read = (path: string, page: object = {}) =>
  call("read", { path, ...page })
export const write = (path: string, content = "x\n") =>
  call("write", { path, content })
export const edit = (path: string, oldString: string, newString: string) =>
  call("edit", { path, oldString, newString })
export const skill = (id: string) => call("skill", { id })
export const patch = (...lines: string[]) =>
  call("patch", {
    patchText: ["*** Begin Patch", ...lines, "*** End Patch"].join("\n"),
  })
