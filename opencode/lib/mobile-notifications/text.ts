// A relative path, past the package's `exports` (see waiting.ts).
import { clip } from "../../node_modules/opencode-mobile-notifications/src/notification"

/** What a run waits on, as far as the lock screen says it. */
export type Subject =
  | { kind: "permission"; action: string; resource?: string }
  | { kind: "question"; text: string }

/** The sender clips a body here, which would cut the suffix off. */
const BODY_LIMIT = 300

/** The fixed lead of a body, and the variable part that may be shortened. */
function parts(subject: Subject): [prefix: string, detail: string] {
  if (subject.kind === "question") return ["質問: ", subject.text]
  const { action, resource } = subject
  const named = resource?.trim() && resource !== "*"
  return ["承認待ち: ", named ? `${action} — ${resource}` : action]
}

export function waitingBody(subject: Subject, more: number): string {
  const [prefix, detail] = parts(subject)
  const suffix = more > 0 ? `（ほか ${more} 件）` : ""
  const room = BODY_LIMIT - Array.from(prefix + suffix).length
  return prefix + clip(detail, room) + suffix
}
