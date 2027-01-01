// The list of a copy's changes, for OpenCode's own git commands would run
// outside the sandbox: every git here runs through the copy's shell, once a
// call.
import type { Copy } from "./copy"

type FileStatus = {
  file: string
  additions: number
  deletions: number
  status: "added" | "deleted" | "modified"
}

type FileDiff = FileStatus & { patch: string }

type Mode = "working" | "branch" | "committed"

type Signal = { signal: AbortSignal }

/** OpenCode's definition of a version control system, as far as a copy has one. */
export type VcsDefinition = {
  id: string
  name: string
  info(
    input: unknown,
    context: Signal,
  ): Promise<{ branch: { current?: string; default?: string } }>
  base(
    input: unknown,
    context: Signal,
  ): Promise<{ name: string; ref: string; source: "default" } | null>
  branches(
    input: { search?: string; limit?: number },
    context: Signal,
  ): Promise<string[]>
  status(input: unknown, context: Signal): Promise<FileStatus[]>
  diff(
    input: {
      mode: Mode
      base?: string
      context: number
      maxOutputBytes: number
    },
    context: Signal,
  ): Promise<FileDiff[]>
}

const REMOTE_PREFIX = "refs/remotes/origin/"
const ORIGIN_HEAD = `${REMOTE_PREFIX}HEAD`
/** Bytes of output for the list of files, beside those for their patches. */
const LIST_BYTES = 4 * 1024 * 1024
const PATCH_START = "diff --git "

const GIT = `
g() { git --no-optional-locks -c core.fsmonitor=false -c core.quotepath=false "$@"; }
`

const INFO = `${GIT}
g symbolic-ref --quiet --short HEAD
printf '\\0'
g symbolic-ref --quiet ${ORIGIN_HEAD}
true
`

const BASE = `${GIT}
g rev-parse --quiet --verify HEAD >/dev/null || exit 0
ref=$(g symbolic-ref --quiet ${ORIGIN_HEAD}) || exit 0
g rev-parse --quiet --verify "$ref^{commit}" >/dev/null || exit 0
printf %s "$ref"
`

const BRANCHES = `${GIT}
g for-each-ref --sort=refname --sort=-committerdate '--format=%(refname:lstrip=2)%00%(symref)' refs/heads refs/remotes
`

// Arguments: the mode, the base or nothing, and for patches their context lines.
// Untracked files are added to a copy of the index, with its times: git tells by
// them which files to read again.
const CHANGES = `set -eu
${GIT}
mode=$1 base=$2 context=$3
head=$(g rev-parse --quiet --verify HEAD) || head=
if [ "$mode" = working ] || [ -z "$head" ]; then
  [ "$mode" != committed ] || [ -n "$head" ] || exit 0
  from=\${head:-$(g hash-object -t tree /dev/null)}
else
  [ -n "$base" ] || base=$(g symbolic-ref --quiet ${ORIGIN_HEAD}) || { echo "No review base available" >&2; exit 1; }
  commit=$(g rev-parse --quiet --verify --end-of-options "$base^{commit}") &&
    from=$(g merge-base "$commit" "$head") || { echo "No merge base available for $base" >&2; exit 1; }
fi
set -- "$from"
if [ "$mode" = committed ]; then
  set -- "$from" "$head"
else
  cd "$(g rev-parse --show-toplevel)"
  work=$(mktemp -d "\${TMPDIR:-/tmp}/agent-copies.XXXXXX")
  trap 'rm -rf "$work"' EXIT
  index=$(g rev-parse --git-path index)
  if [ -f "$index" ]; then cp -p "$index" "$work/index"; fi
  export GIT_INDEX_FILE="$work/index"
  g diff --name-only -z --diff-filter=U >"$work/unmerged"
  g update-index --add --remove -z --stdin <"$work/unmerged"
  g ls-files -z --others --exclude-standard >"$work/all"
  while IFS= read -r -d '' file; do
    case $file in */) ;; *) printf '%s\\0' "$file" ;; esac
  done <"$work/all" >"$work/new"
  if [ -s "$work/new" ]; then
    g --literal-pathspecs -c core.splitIndex=false add --intent-to-add --ignore-errors --pathspec-from-file="$work/new" --pathspec-file-nul
  fi
fi
if [ -n "$context" ]; then
  patch="--patch --unified=$context"
else
  patch=
fi
g diff --raw --numstat -z $patch --no-renames --no-ext-diff --no-textconv --no-color --submodule=short --src-prefix=a/ --dst-prefix=b/ "$@" --
`

const failed = (run: { code: number; stderr: Buffer }) =>
  new Error(
    run.stderr.toString().trim() || `git ended with status ${run.code}`,
  )

/**
 * Splits `git diff --raw --numstat -z`, with its patches where asked: the
 * entries of each file, a NUL, and the patches.
 */
function parse(output: Buffer) {
  let at = 0
  const field = () => {
    const end = output.indexOf(0, at)
    if (end < 0) return undefined
    const value = output.toString("utf8", at, end)
    at = end + 1
    return value
  }
  const kinds = new Map<string, FileStatus["status"]>()
  const files: FileStatus[] = []
  let value = field()
  for (; value; value = field()) {
    if (value.startsWith(":")) {
      const letter = value.slice(value.lastIndexOf(" ") + 1)
      const file = field()
      if (file === undefined) break
      kinds.set(
        file,
        letter === "A" ? "added" : letter === "D" ? "deleted" : "modified",
      )
      continue
    }
    const [additions, deletions, ...name] = value.split("\t")
    const file = name.join("\t")
    files.push({
      file,
      // A binary file counts no lines: `-`.
      additions: Number(additions) || 0,
      deletions: Number(deletions) || 0,
      status: kinds.get(file) ?? "modified",
    })
  }
  // Patches follow the NUL that ends the list.
  return {
    files,
    patches: output.subarray(at).toString("utf8"),
    ended: value === "",
  }
}

/**
 * The patch of each file, in git's order. A file that became a link has two with
 * the same first line.
 */
function byFile(patches: string) {
  const grouped: { header: string; patch: string }[] = []
  let start = patches.indexOf(PATCH_START)
  while (start >= 0) {
    const next = patches.indexOf(`\n${PATCH_START}`, start)
    const chunk = patches.slice(start, next < 0 ? undefined : next + 1)
    const header = chunk.slice(0, chunk.indexOf("\n"))
    const last = grouped.at(-1)
    if (last?.header === header) last.patch += chunk
    else grouped.push({ header, patch: chunk })
    start = next < 0 ? -1 : next + 1
  }
  return grouped.map(({ patch }) => patch)
}

const sorted = <T extends { file: string }>(files: T[]) =>
  files.toSorted((a, b) => a.file.localeCompare(b.file))

/** The `git` of a copy, which takes the place of OpenCode's own. */
export function changes(copy: Copy): VcsDefinition {
  const git = async (
    script: string,
    signal: AbortSignal,
    args: readonly string[] = [],
    limit = LIST_BYTES,
  ) => {
    const run = await copy.run(script, args, { signal, limit })
    if (run.code !== 0) throw failed(run)
    return run
  }
  const listed = async (
    signal: AbortSignal,
    mode: Mode,
    base = "",
    context = "",
    patchBytes = 0,
  ) => {
    const run = await git(
      CHANGES,
      signal,
      [mode, base, context],
      LIST_BYTES + patchBytes,
    )
    const { files, patches, ended } = parse(run.stdout)
    if (run.cut && !ended)
      throw new Error("The list of changes is too long to show.")
    return { files, patches, cut: run.cut }
  }

  return {
    id: "git",
    name: "Git",
    async info(_input, { signal }) {
      const run = await git(INFO, signal)
      const [current, head] = run.stdout.toString().split("\0")
      return {
        branch: {
          current: current.trim() || undefined,
          default: head?.trim().slice(REMOTE_PREFIX.length) || undefined,
        },
      }
    },
    async base(_input, { signal }) {
      const ref = (await git(BASE, signal)).stdout.toString()
      if (!ref) return null
      const name = ref.slice(REMOTE_PREFIX.length)
      return { name, ref: `origin/${name}`, source: "default" }
    },
    async branches({ search, limit }, { signal }) {
      const wanted = search?.trim().toLowerCase()
      return (await git(BRANCHES, signal)).stdout
        .toString()
        .split("\n")
        .flatMap((line) => {
          const [name, symbolic] = line.split("\0")
          if (!name || symbolic) return []
          return wanted && !name.toLowerCase().includes(wanted) ? [] : [name]
        })
        .slice(0, limit)
    },
    async status(_input, { signal }) {
      return sorted((await listed(signal, "working")).files)
    },
    async diff({ mode, base, context, maxOutputBytes }, { signal }) {
      const { files, patches, cut } = await listed(
        signal,
        mode,
        base,
        String(context),
        maxOutputBytes,
      )
      const whole = byFile(patches)
      // The last one of a cut output may have lost its end.
      if (cut) whole.pop()
      let left = maxOutputBytes
      return sorted(
        files.map((file, index) => {
          const patch = whole[index] ?? ""
          left -= Buffer.byteLength(patch)
          return { ...file, patch: left >= 0 ? patch : "" }
        }),
      )
    },
  }
}
