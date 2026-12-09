import { LOGINS, type AccountProof, type LoginPolicy } from "./policy"

export type Connection = {
  type: string
  id?: string
  method?: string
  /** Set when OpenCode found the login's tool missing or signed out. */
  status?: unknown
}
export type OAuth = {
  type: string
  methodID?: string
  access?: string
  expires?: number
  metadata?: Record<string, unknown>
}
export type AccountsContext = {
  provider: {
    get(input: {
      providerID: string
    }): Promise<{ data: { package: string; integrationID?: string } }>
  }
  integration: {
    connection: {
      active(providerID: string): Promise<Connection | undefined>
      resolve(connection: Connection): Promise<OAuth | undefined>
    }
  }
}
export type Subscription = {
  proof: AccountProof
  /** Absent for an external login: OpenCode never sees its token. */
  access?: string
  accountID?: string
}
export type IdentityContext = {
  integration: {
    get(input: { integrationID: string }): Promise<{
      data: {
        connections: readonly {
          type: string
          id?: string
          label?: string
          method?: string
        }[]
      }
    }>
  }
}

// Quota 6 exports no connection ID: it names a login's rows after the login's
// label. Adds the label when it names this login alone, and whether this is
// the integration's only subscription login. Never throws; without either,
// the login's rows in a Quota 6 export stay unmatched.
export async function identify(
  ctx: IdentityContext,
  proof: AccountProof,
): Promise<AccountProof> {
  // An external login already carries what Quota needs (`sole`).
  if (proof.type !== "oauth") return proof
  let connections: unknown
  try {
    connections = (
      await ctx.integration.get({ integrationID: proof.providerID })
    ).data.connections
  } catch {
    return proof
  }
  if (!Array.isArray(connections)) return proof
  const logins = connections.filter(
    (c) =>
      c?.type === "credential" &&
      c.method === "oauth" &&
      typeof c.id === "string" &&
      c.id !== "",
  )
  const own = logins.find((c) => c.id === proof.connectionID)
  if (!own) return proof
  const labelOf = (c: { label?: unknown }) =>
    typeof c.label === "string" ? c.label.trim() : ""
  const label = labelOf(own)
  const named =
    label !== "" && logins.filter((c) => labelOf(c) === label).length === 1
  return {
    ...proof,
    ...(named ? { label } : {}),
    ...(logins.length === 1 ? { sole: true } : {}),
  }
}

// OpenCode's own package for the provider, or an entrypoint of it: since 2.2
// the package is the one most of the provider's catalog models use, which for
// OpenAI is `@opencode/ai/providers/openai/responses`. A sibling such as
// `…/openai-compatible` is another package.
function nativePackage(pkg: string, providerID: string): boolean {
  const own = `@opencode/ai/providers/${providerID}`
  return pkg === own || pkg.startsWith(`${own}/`)
}

/** The prefix the provider catalog may put on an external login's package. */
const AISDK_PREFIX = /^aisdk:/

/**
 * A provider's own package: a native one for an OAuth provider, the named one
 * (the provider catalog may prefix it with `aisdk:`) for an external login.
 */
function ownPackage(
  login: LoginPolicy,
  pkg: string,
  providerID: string,
): boolean {
  return login.package
    ? pkg.replace(AISDK_PREFIX, "") === login.package
    : nativePackage(pkg, providerID)
}

// Access tokens stay in memory. Never include them (or provider response bodies)
// in errors, metadata, logs, snapshots, or test failure diagnostics.
export async function subscription(
  ctx: AccountsContext,
  providerID: string,
): Promise<Subscription | undefined> {
  if (!Object.hasOwn(LOGINS, providerID)) return undefined
  const login = LOGINS[providerID]
  const provider = (await ctx.provider.get({ providerID })).data
  if (!ownPackage(login, provider.package, providerID)) return undefined
  if ((provider.integrationID ?? providerID) !== providerID) return undefined
  const connection = await ctx.integration.connection.active(providerID)
  if (
    connection?.type !== "credential" ||
    connection.method !== login.type ||
    !connection.id
  )
    return undefined
  // OpenCode reports a Claude Code login it found missing or signed out.
  if (login.type === "external" && connection.status != null) return undefined
  const credential = await ctx.integration.connection.resolve(connection)
  if (credential?.type !== login.type) return undefined
  const access = login.type === "oauth" ? credential.access : undefined
  if (login.type === "oauth" && !access) return undefined
  const methodID = credential.methodID
  if (!login.methods.includes(methodID ?? "")) return undefined
  const accountID = credential.metadata?.accountID
  if (providerID === "openai" && (typeof accountID !== "string" || !accountID))
    return undefined
  return {
    proof: {
      connectionID: connection.id,
      providerID,
      methodID: methodID!,
      type: login.type,
      // Quota reads the one Claude Code login, which this login owns alone.
      ...(login.type === "external" ? { sole: true } : {}),
    },
    ...(access ? { access } : {}),
    ...(typeof accountID === "string" ? { accountID } : {}),
  }
}
