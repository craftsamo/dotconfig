import { readFile } from "node:fs/promises"
import { homedir } from "node:os"
import { join } from "node:path"
import { recordCheckpoint } from "../credit-lanes/collect"
import { readLaneBook, type LaneBook } from "./empty-lanes"
import { CLAUDE_AGENT_PROVIDER, CLAUDE_QUOTA_PROVIDER } from "./models"
import type { SavedStore } from "./saved"
import {
  QUOTA_MAX_AGE_MS,
  type AccountProof,
  type QuotaProof,
} from "./policy"

export type Dependencies = {
  readExport: (path: string) => Promise<string>
  now: () => number
  // A lane reported an empty balance: a checkpoint for the balance estimate
  // (lib/credit-lanes).
  creditEmpty?: (provider: string) => Promise<void>
  // The balance estimate's lanes and state, to pass over lanes known empty.
  // Without it no lane is.
  readLanes?: () => LaneBook | undefined
  // Lane cooldowns and daily tries kept across restarts. Without it they
  // last as long as the process.
  saved?: SavedStore
  // Waits that long; a timer by default.
  sleep?: (ms: number) => Promise<void>
}

export const dependencies: Dependencies = {
  readExport: (path) => readFile(path, "utf8"),
  now: Date.now,
  creditEmpty: (provider) => recordCheckpoint(provider, 0, "empty"),
  readLanes: readLaneBook,
}

export function exportPath(
  env: Readonly<Record<string, string | undefined>> = process.env,
  home = homedir(),
): string {
  return join(
    env.XDG_CACHE_HOME?.trim() || join(home, ".cache"),
    "opencode",
    "quota-export.json",
  )
}

const record = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v)
const finite = (v: unknown): v is number =>
  typeof v === "number" && Number.isFinite(v)

type Row = Record<string, unknown>

// A provider-reported percentage of a 5h or weekly window. Only those decide
// launch preference: plans differ (ChatGPT may lack 5h; xAI has only the
// weekly pool), and monthly credit and code-review rows aren't shared chat
// quota. Claude and xAI report quota; ChatGPT reported rate_limit in Quota 5.
const chatWindow = (row: unknown): row is Row =>
  record(row) &&
  ["quota", "rate_limit"].includes(String(row.resultType)) &&
  row.authority === "provider_reported" &&
  row.acquisitionMethod === "remote_api" &&
  row.renderType === "percent" &&
  (row.window === "5h" || row.window === "Weekly")

/**
 * The part of Quota's export that holds a provider's usage, where it is not
 * the provider's own name: OpenCode Quota reads Claude Code's login as Claude.
 */
const QUOTA_PROVIDERS: Readonly<Record<string, string>> = {
  [CLAUDE_AGENT_PROVIDER]: CLAUDE_QUOTA_PROVIDER,
}
export const quotaProvider = (providerID: string): string =>
  Object.hasOwn(QUOTA_PROVIDERS, providerID)
    ? QUOTA_PROVIDERS[providerID]
    : providerID

// Quota 5 (v2): sourceId is the OpenCode credential connection ID.
const v2Rows = (entries: unknown[], account: AccountProof): Row[] =>
  entries.filter(
    (row): row is Row =>
      chatWindow(row) && row.sourceId === account.connectionID,
  )

/**
 * The rows Quota 6 keeps per window, by id. A Claude model-specific window
 * (Fable) is weekly too, so the window alone no longer singles them out.
 */
const V3_IDS: Readonly<Record<string, readonly string[]>> = {
  [CLAUDE_QUOTA_PROVIDER]: [
    `${CLAUDE_QUOTA_PROVIDER}.five_hour`,
    `${CLAUDE_QUOTA_PROVIDER}.weekly`,
  ],
  openai: ["openai.five_hour", "openai.weekly"],
  xai: ["xai.credits"],
}

// Quota 6 (v3) exports no connection ID: a row's `account` is the login's
// label (with a plan after it in parentheses, as ChatGPT has), or nothing for
// a login without one. The integration's only login owns every row; another
// needs a label no other login has.
function ownRows(rows: Row[], account: AccountProof): Row[] {
  const label = account.label
  if (account.sole) return rows
  if (!label) return []
  return rows.filter(
    (row) =>
      typeof row.account === "string" &&
      (row.account === label || row.account.startsWith(`${label} (`)),
  )
}

// The login's own window rows. Two rows for one window are two logins Quota
// cannot tell apart, which proves nothing.
function v3Rows(entries: unknown[], account: AccountProof): Row[] {
  const ids = V3_IDS[quotaProvider(account.providerID)] ?? []
  const windows = entries.filter(
    (row): row is Row => chatWindow(row) && ids.includes(String(row.id)),
  )
  const own = ownRows(windows, account)
  return new Set(own.map((row) => row.id)).size === own.length ? own : []
}

// The row of each provider's paid credit balance (Quota 6).
const CREDIT_IDS: Readonly<Record<string, string>> = {
  openai: "openai.codex_credits",
}
export const CREDIT_PROVIDERS: readonly string[] = Object.keys(CREDIT_IDS)

const CREDIT_VALUE = /^(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s+credits?\b/

// The login's credit balance, or undefined when Quota does not prove it.
// No freshness check: a stale positive balance is corrected by the
// provider's own limit error, which the limit/hold path handles.
export function readCredits(
  snapshot: unknown,
  account: AccountProof | undefined,
): number | undefined {
  if (
    !account ||
    !record(snapshot) ||
    snapshot.version !== 3 ||
    !record(snapshot.providers)
  )
    return undefined
  const provider = snapshot.providers[quotaProvider(account.providerID)]
  const id = CREDIT_IDS[account.providerID]
  if (
    !id ||
    !record(provider) ||
    !["ok", "partial"].includes(String(provider.status)) ||
    !Array.isArray(provider.entries)
  )
    return undefined
  const rows = ownRows(
    provider.entries.filter(
      (row): row is Row =>
        record(row) &&
        row.id === id &&
        row.resultType === "balance" &&
        row.authority === "provider_reported",
    ),
    account,
  )
  if (rows.length !== 1) return undefined
  const [row] = rows
  if (finite(row.balance)) return row.balance
  const match =
    typeof row.value === "string" ? CREDIT_VALUE.exec(row.value) : null
  return match
    ? Number(`${match[1].replaceAll(",", "")}${match[2] ?? ""}`)
    : undefined
}

// Consume Quota's public JSON (v2 from Quota 5, v3 from Quota 6), not
// provider responses or human text. Never combine logins.
export function readQuota(
  snapshot: unknown,
  account: AccountProof | undefined,
  now: number,
): QuotaProof {
  const unknown = (): QuotaProof => ({ state: "unknown", observedAt: now })
  if (
    !account ||
    !record(snapshot) ||
    (snapshot.version !== 2 && snapshot.version !== 3) ||
    !record(snapshot.providers)
  )
    return unknown()
  const provider = snapshot.providers[quotaProvider(account.providerID)]
  if (
    !record(provider) ||
    !["ok", "partial"].includes(String(provider.status)) ||
    !finite(provider.fetchedAt) ||
    !Array.isArray(provider.entries)
  )
    return unknown()
  const observedAt = provider.fetchedAt * 1000
  if (now < observedAt) return unknown()
  const fresh = now - observedAt <= QUOTA_MAX_AGE_MS
  const rows =
    snapshot.version === 2
      ? v2Rows(provider.entries, account)
      : v3Rows(provider.entries, account)
  if (!rows.length) return unknown()
  if (
    rows.some(
      (row) =>
        !finite(row.percentRemaining) ||
        row.percentRemaining > 100 ||
        (row.resetAt !== undefined && !finite(row.resetAt)),
    )
  )
    return unknown()
  const empty = (row: Record<string, unknown>) =>
    (row.percentRemaining as number) <= 0
  const pending = (row: Record<string, unknown>) =>
    finite(row.resetAt) && row.resetAt * 1000 > now
  // Either window at (rounded) 0% means the provider is exhausted; credits
  // may already be spent behind the scenes, so prefer the other provider.
  // A window cannot recover before its reset, so an empty row stays reliable
  // however old the export is (Quota checks only when something asks, so
  // with no TUI open it can stay unchanged for hours).
  const exhausted = rows.filter((row) => empty(row) && pending(row))
  if (exhausted.length)
    return {
      state: "exhausted",
      observedAt,
      resetAt: Math.max(
        ...exhausted.map((row) => (row.resetAt as number) * 1000),
      ),
    }
  // Everything else (available, or an empty row without a reset time) needs
  // fresh data whose windows haven't reset since it was observed.
  if (!fresh || rows.some((row) => row.resetAt !== undefined && !pending(row)))
    return unknown()
  return {
    state: rows.some(empty) ? "exhausted" : "available",
    observedAt,
  }
}

// Logins Quota reported spent, until the reset it gave. The export keeps
// only a provider's last check, and a failed check leaves no rows, so a
// login known spent would read as unknown again. A window cannot recover
// before its reset, so that reading stands until then when nothing newer is
// known; any other reading replaces it.
export class SpentWindows {
  private spent = new Map<string, QuotaProof>()
  recall(
    account: AccountProof | undefined,
    proof: QuotaProof,
    now: number,
  ): QuotaProof {
    if (!account) return proof
    const key = `${account.providerID}/${account.connectionID}`
    if (proof.state === "unknown") {
      const kept = this.spent.get(key)
      if (kept?.resetAt !== undefined && kept.resetAt > now) return kept
      this.spent.delete(key)
      return proof
    }
    if (proof.state === "exhausted" && proof.resetAt !== undefined)
      this.spent.set(key, proof)
    else this.spent.delete(key)
    return proof
  }
}

export async function loadQuotaExport(
  deps: Dependencies,
  path: string,
): Promise<unknown> {
  try {
    return JSON.parse(await deps.readExport(path))
  } catch {
    // Unavailable Quota data keeps native defaults; it does not prove exhaustion.
    return undefined
  }
}
