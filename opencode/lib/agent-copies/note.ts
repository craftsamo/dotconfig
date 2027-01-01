/** OpenCode's instructions on its temporary folder, whose place the note takes. */
const TEMP_DIR_KEY = "core/temp-dir"

/** A part of the system prompt, as OpenCode's session hooks give it. */
export type SystemPart = {
  type: "text"
  text: string
  metadata?: {
    experimental?: { instructions?: { key: string; text: string }[] }
  }
}

/** What the model is told in a copy. */
export const note = (scratch: string): string =>
  `This session works in an agent's copy of a repository, inside a sandbox. Nobody answers a request for a permission: what is refused stays refused, and the refusal says why.
- Write in this folder and in ${scratch} (\`$TMPDIR\` in the shell). You may also read the person's checkouts and the machine's programs; key files, \`.env\` files and the home folder are closed.
- Commands have no network. A command line that begins with \`online\` (\`online pnpm install\`) reaches the hosts packages come from and, to its end, sees no folder but this one. Look things up with webfetch, websearch and the tools inside \`execute\`, where \`fetch\` does not work.
- Find files and search their contents with \`rg\` in the shell.
- Use git in the shell. Commit what works: there is no undo here, and nothing is pushed from here.`

/** What the model is told where the copy is not ready. */
export const unready = (reason: string): string =>
  `This session is in an agent's copy of a repository, and nothing works here: ${reason}`

/** Puts a text in the place of OpenCode's line on its temporary folder, or last. */
export function place(system: SystemPart[], text: string): void {
  for (const part of system) {
    const line = part.metadata?.experimental?.instructions?.find(
      (item) => item.key === TEMP_DIR_KEY,
    )
    if (!line) continue
    part.text = part.text.replace(line.text, () => text)
    line.text = text
    return
  }
  system.push({ type: "text", text })
}
