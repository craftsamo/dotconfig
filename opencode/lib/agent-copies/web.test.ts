import { describe, expect, test } from "bun:test"
import { type Resolve, webRefusal } from "./web"

const NAMES: Record<string, string[]> = {
  "public.example": ["93.184.216.34", "2606:4700::1"],
  "nat64.example": ["64:ff9b::5db8:d822"],
  "rebound.example": ["93.184.216.34", "127.0.0.1"],
  "private.example": ["10.0.0.5"],
  "mapped.example": ["::ffff:192.168.0.1"],
  "linked.example": ["fe80::1%en0"],
}
const resolve: Resolve = async (host) => {
  if (!NAMES[host]) throw new Error("ENOTFOUND")
  return NAMES[host].map((address) => ({ address }))
}

describe("webRefusal", () => {
  test("passes reads of public hosts", async () => {
    for (const url of [
      "https://public.example/a?b=c",
      "http://public.example:8080",
      "https://PUBLIC.example./",
      "https://nat64.example",
      "https://nothing.invalid",
      "http://93.184.216.34",
      "http://100.63.255.255",
      "http://172.32.0.1",
      "http://[2606:4700::1]/",
      "http://[::ffff:93.184.216.34]/",
      "http://[2002:5db8:d822::1]/",
    ])
      expect([url, await webRefusal(url, resolve)]).toEqual([url, undefined])
  })

  test("refuses every other address", async () => {
    for (const host of [
      "127.0.0.1",
      "127.255.0.1",
      "0x7f.1",
      "2130706433",
      "0.0.0.0",
      "10.1.2.3",
      "100.64.0.1",
      "100.127.255.255",
      "169.254.169.254",
      "172.16.0.1",
      "172.31.255.255",
      "192.168.1.1",
      "198.18.0.1",
      "224.0.0.1",
      "240.0.0.1",
      "255.255.255.255",
      "[::]",
      "[::1]",
      "[::127.0.0.1]",
      "[::ffff:127.0.0.1]",
      "[::ffff:10.0.0.1]",
      "[64:ff9b::7f00:1]",
      "[64:ff9b:1::1]",
      "[2002:7f00:1::]",
      "[2001::1]",
      "[2001:db8::1]",
      "[fc00::1]",
      "[fd12::1]",
      "[fe80::1]",
      "[fec0::1]",
      "[ff02::1]",
      "[100::1]",
      "localhost",
      "LocalHost.",
      "app.localhost",
      "printer.local",
      "service.internal",
      "intranet",
      "rebound.example",
      "private.example",
      "mapped.example",
      "linked.example",
    ])
      expect([host, await webRefusal(`http://${host}/`, resolve)]).toEqual([
        host,
        expect.stringContaining("public hosts"),
      ])
  })

  test("refuses other protocols", async () => {
    for (const url of [
      "file:///etc/hosts",
      "data:text/plain,x",
      "s3://bucket/key",
      "ftp://public.example",
      "public.example",
    ])
      expect([url, await webRefusal(url, resolve)]).toEqual([
        url,
        expect.stringContaining("http and https"),
      ])
  })

  test("resolves by the system where no resolver is given", async () => {
    expect(await webRefusal("http://localtest.invalid")).toBeUndefined()
  })
})
