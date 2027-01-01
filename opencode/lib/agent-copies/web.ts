import { lookup } from "node:dns/promises"
import { BlockList, isIP } from "node:net"

export type Resolve = (host: string) => Promise<readonly { address: string }[]>

const PROTOCOLS = ["http:", "https:"]
const LOCAL_SUFFIXES = [".localhost", ".local", ".internal"]

// Loopback, private, link-local, shared, unspecified, multicast and reserved.
const HIDDEN_4 = new BlockList()
for (const [address, prefix] of [
  ["0.0.0.0", 8],
  ["10.0.0.0", 8],
  ["100.64.0.0", 10],
  ["127.0.0.0", 8],
  ["169.254.0.0", 16],
  ["172.16.0.0", 12],
  ["192.0.0.0", 24],
  ["192.0.2.0", 24],
  ["192.88.99.0", 24],
  ["192.168.0.0", 16],
  ["198.18.0.0", 15],
  ["198.51.100.0", 24],
  ["203.0.113.0", 24],
  ["224.0.0.0", 4],
  ["240.0.0.0", 4],
] as const)
  HIDDEN_4.addSubnet(address, prefix, "ipv4")

// IPv6 is public in the global unicast space alone, less what is reserved there.
const GLOBAL_6 = new BlockList()
GLOBAL_6.addSubnet("2000::", 3, "ipv6")
const HIDDEN_6 = new BlockList()
for (const [address, prefix] of [
  ["2001::", 23],
  ["2001:db8::", 32],
  ["3fff::", 20],
] as const)
  HIDDEN_6.addSubnet(address, prefix, "ipv6")

// The eight 16-bit words of an IPv6 address.
const words = (address: string): number[] => {
  const dotted = /(\d+)\.(\d+)\.(\d+)\.(\d+)$/.exec(address)
  const hex = dotted
    ? `${address.slice(0, dotted.index)}${((Number(dotted[1]) << 8) | Number(dotted[2])).toString(16)}:${((Number(dotted[3]) << 8) | Number(dotted[4])).toString(16)}`
    : address
  const [head, tail] = hex.split("::")
  const parts = (text: string | undefined) =>
    text ? text.split(":").map((word) => parseInt(word, 16)) : []
  const before = parts(head)
  const after = parts(tail)
  return [
    ...before,
    ...Array<number>(8 - before.length - after.length).fill(0),
    ...after,
  ]
}

// The IPv4 address that an IPv6 address stands for: mapped, NAT64 or 6to4.
const carried = (address: string): string | undefined => {
  const all = words(address)
  const dotted = (high: number, low: number) =>
    [high >> 8, high & 255, low >> 8, low & 255].join(".")
  const zero = (from: number, to: number) =>
    all.slice(from, to).every((word) => word === 0)
  if (zero(0, 5) && all[5] === 0xffff) return dotted(all[6], all[7])
  if (all[0] === 0x64 && all[1] === 0xff9b && zero(2, 6))
    return dotted(all[6], all[7])
  if (all[0] === 0x2002) return dotted(all[1], all[2])
  return undefined
}

const isPublic = (address: string): boolean => {
  const bare = address.split("%")[0]
  if (isIP(bare) === 4) return !HIDDEN_4.check(bare, "ipv4")
  const inside = carried(bare)
  if (inside) return isPublic(inside)
  return GLOBAL_6.check(bare, "ipv6") && !HIDDEN_6.check(bare, "ipv6")
}

const resolveAll: Resolve = (host) => lookup(host, { all: true })

/**
 * Why a page must not be read, or undefined. The sandbox closes other programs'
 * ports on this machine to commands, and a page must not be the way around it.
 */
export async function webRefusal(
  url: string,
  resolve: Resolve = resolveAll,
): Promise<string | undefined> {
  const parsed = URL.parse(url)
  if (!parsed || !PROTOCOLS.includes(parsed.protocol))
    return `Only http and https pages are read here, not ${url}.`
  const host = parsed.hostname.replace(/^\[|\]$/g, "").replace(/\.+$/, "")
  const closed = `${url} is on this machine or its own network: sessions here read public hosts alone.`
  if (isIP(host)) return isPublic(host) ? undefined : closed
  if (
    !host.includes(".") ||
    LOCAL_SUFFIXES.some((suffix) => host.endsWith(suffix))
  )
    return closed
  // A name that does not resolve passes: the request fails by itself.
  const addresses = await resolve(host).catch(() => [])
  return addresses.every(({ address }) => isPublic(address))
    ? undefined
    : closed
}
