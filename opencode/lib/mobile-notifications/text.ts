// A relative path, past the package's `exports` (see waiting.ts).
import { clip } from "../../node_modules/opencode-mobile-notifications/src/notification"

/** What a run waits on, as far as the lock screen says it. */
export type Subject =
  | { kind: "permission"; action: string; resource?: string }
  | { kind: "question"; text: string }

type Wording = Record<Subject["kind"], string> & {
  /** Says how many other requests wait too. */
  more: (count: number) => string
}

const WORDINGS = {
  en: {
    permission: "Needs permission: ",
    question: "Question: ",
    more: (count) => ` (+${count} more)`,
  },
  ja: {
    permission: "承認待ち: ",
    question: "質問: ",
    more: (count) => `（ほか ${count} 件）`,
  },
} satisfies Record<string, Wording>

export type Language = keyof typeof WORDINGS

/** The `language` option; English when unset or not one of ours. */
export const readLanguage = (value: unknown): Language =>
  typeof value === "string" && Object.hasOwn(WORDINGS, value)
    ? (value as Language)
    : "en"

/** The sender clips a body here, which would cut the suffix off. */
const BODY_LIMIT = 300

function detail(subject: Subject): string {
  if (subject.kind === "question") return subject.text
  const { action, resource } = subject
  const named = resource?.trim() && resource !== "*"
  return named ? `${action} — ${resource}` : action
}

export function waitingBody(
  subject: Subject,
  more: number,
  language: Language,
): string {
  const wording: Wording = WORDINGS[language]
  const prefix = wording[subject.kind]
  const suffix = more > 0 ? wording.more(more) : ""
  const room = BODY_LIMIT - Array.from(prefix + suffix).length
  return prefix + clip(detail(subject), room) + suffix
}
