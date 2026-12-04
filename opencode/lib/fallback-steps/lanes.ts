// Rate-limit retries above this wait count as quota limits.
export const LONG_WAIT_MS = 10_000

export type RetryError = {
  type: string
  status?: number
  message: string
  response?: { body?: string }
}
export type Decision = { retry: false } | { retry: true; delay: number }
// credit: the org's balance is empty. auth: the key is invalid or expired.
// quota: a window limit, i.e. a rate limit that asks for a long wait.
export type Failure = "credit" | "auth" | "quota"

export function classify(
  error: RetryError,
  decision: Decision,
): Failure | undefined {
  // The Anthropic API reports an empty balance as a plain 400, so only the
  // text tells it from any other invalid request.
  const text = `${error.message}\n${error.response?.body ?? ""}`
  if (error.status === 400 && /credit balance is too low/i.test(text))
    return "credit"
  if (
    error.type === "provider.auth" ||
    error.status === 401 ||
    error.status === 403
  )
    return "auth"
  if (error.type === "provider.quota") return "quota"
  if (
    (error.type === "provider.rate-limit" || error.status === 429) &&
    decision.retry &&
    decision.delay > LONG_WAIT_MS
  )
    return "quota"
  return undefined
}
