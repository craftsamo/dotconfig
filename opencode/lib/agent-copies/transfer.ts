// How a file crosses the sandbox: every read, write and removal is a script of
// the copy's shell, so the kernel decides about each. Programs are named by their
// full paths, since a command can put others first on the shell's `PATH`.
import { createHash } from "node:crypto"
import { basename } from "node:path"
import type { Copy, Run } from "./copy"

/** The most of a file that crosses. */
const FILE_LIMIT = 32 * 1024 * 1024
/** The most entries of a folder that crosses, each of which is laid out. */
const ENTRY_LIMIT = 10_000
/** Bytes of output kept beside a file's own, for its name. */
const NAME_ROOM = 64 * 1024
const FOLDER = 3
const MISSING = 4
/** Stands for the SHA-256 of a file that was not there. */
const ABSENT = "-"

// Writes the resolved name, a NUL, and then the file or the folder's entries.
// `cat` tells a file that is not there from one the sandbox closes.
const FETCH = `/bin/realpath "$1" 2>/dev/null || printf '%s\\n' "$1"
printf '\\0'
if [ -d "$1" ]; then /bin/ls -1Ap "$1/" || exit 1; exit ${FOLDER}; fi
if [ -f "$1" ]; then exec /usr/bin/head -c ${FILE_LIMIT + 1} "$1"; fi
[ ! -e "$1" ] || { echo "not a regular file" >&2; exit 1; }
why=$(LC_ALL=C /bin/cat "$1" 2>&1 >/dev/null) && { echo "it changed while it was opened" >&2; exit 1; }
case $why in *"No such file or directory") exit ${MISSING} ;; esac
printf '%s\\n' "$why" >&2
exit 1`

// Whether `$1` is still what was fetched: `$2` is its SHA-256, or says that it
// was not there.
const UNCHANGED = `unchanged() {
  if [ "$2" = ${ABSENT} ]; then [ ! -e "$1" ]; return; fi
  [ -f "$1" ] && sum=$(/sbin/sha256sum 2>/dev/null <"$1") && [ "\${sum%% *}" = "$2" ]
}
refused() { echo "it changed since it was read: read it again" >&2; exit 1; }`

// Written into the file that is there, so that its mode stays and the kernel
// judges where a link leads. `$3` is a file to rename to `$1` first, fetched as
// `$4`.
const STORE = `${UNCHANGED}
unchanged "$1" "$2" || refused
[ -z "$3" ] || unchanged "$3" "$4" || refused
folder=\${1%/*}
[ -z "$folder" ] || [ -d "$folder" ] || /bin/mkdir -p "$folder" || exit 1
[ -z "$3" ] || /bin/mv "$3" "$1" || exit 1
exec /bin/cat >"$1"`

const REMOVE = `${UNCHANGED}
unchanged "$1" "$2" || refused
exec /bin/rm "$1"`

/** What the sandbox found at a path, under the name the path resolves to. */
export type Found = { name: string } & (
  | { type: "file"; bytes: Buffer }
  | { type: "folder"; entries: string[] }
  | { type: "missing" }
)

/** A file and what was fetched of it, by which a change since is seen. */
export type Fetched = { path: string; found: Found }

const why = ({ code, stderr }: Run) =>
  stderr.toString().trim() || `the shell ended with status ${code}`

const failure = (run: Run) => (run.code === 0 ? undefined : why(run))

const digest = ({ found }: Fetched) =>
  found.type === "file"
    ? createHash("sha256").update(found.bytes).digest("hex")
    : ABSENT

/** `given` is what an error calls the path. */
export async function fetchPath(
  copy: Copy,
  path: string,
  given: string,
  signal: AbortSignal,
): Promise<Found> {
  const run = await copy.run(FETCH, [path], {
    signal,
    limit: FILE_LIMIT + NAME_ROOM,
  })
  signal.throwIfAborted()
  const end = run.stdout.indexOf(0)
  const bytes = run.stdout.subarray(end + 1)
  if (end < 0 || ![0, FOLDER, MISSING].includes(run.code))
    throw new Error(`${given} cannot be opened here: ${why(run)}`)
  const entries =
    run.code === FOLDER ? bytes.toString().split("\n").filter(Boolean) : []
  if (entries.length > ENTRY_LIMIT)
    throw new Error(
      `${given} holds more than ${ENTRY_LIMIT.toLocaleString("en-US")} entries: list it in the shell.`,
    )
  if (run.cut || bytes.length > FILE_LIMIT)
    throw new Error(
      `${given} holds more than ${FILE_LIMIT / 1024 / 1024} MB, which this tool does not take here: use the shell.`,
    )
  const resolved = run.stdout.toString("utf8", 0, end).replace(/\n$/, "")
  const name = basename(resolved) || "root"
  // The name goes into a patch's text, where a line break would add lines and
  // OpenCode trims a header.
  if (name !== name.trim() || /\p{Cc}/u.test(name))
    throw new Error(
      `${given} cannot be taken here under its name: use the shell`,
    )
  if (run.code === MISSING) return { name, type: "missing" }
  if (run.code === FOLDER) return { name, type: "folder", entries }
  return { name, type: "file", bytes }
}

/** Why a file was not written, or undefined. `renamed` is moved to it first. */
export const storeFile = async (
  copy: Copy,
  file: Fetched,
  bytes: Buffer,
  renamed?: Fetched,
): Promise<string | undefined> =>
  failure(
    await copy.run(
      STORE,
      [
        file.path,
        digest(file),
        renamed?.path ?? "",
        renamed ? digest(renamed) : "",
      ],
      { input: bytes },
    ),
  )

/** Why a file was not removed, or undefined. */
export const removeFile = async (
  copy: Copy,
  file: Fetched,
): Promise<string | undefined> =>
  failure(await copy.run(REMOVE, [file.path, digest(file)]))
