"""The way out of repo-shell to the hosts that packages come from.

A command that begins with ``online`` reaches this proxy alone, and it passes connections on to the hosts it was given,
over TLS and by their name. It looks into none, so a program could still send a host what it reads: that is why such a
command reads one folder only (``seatbelt.py``). It listens on one of a few fixed ports, which every other command is
refused, one that was started before the proxy too.
"""

from __future__ import annotations

import asyncio
import logging
import threading

PORTS = range(47630, 47646)
HEAD_BYTES = 16 * 1024
CHUNK_BYTES = 64 * 1024
HEAD_SECONDS = 20
START_SECONDS = 10

# Where the package managers of the languages in use fetch from, with what their install steps download.
PACKAGE_HOSTS = frozenset({
    "registry.npmjs.org", "registry.yarnpkg.com", "npm.jsr.io", "jsr.io", "nodejs.org",
    "pypi.org", "files.pythonhosted.org",
    "crates.io", "index.crates.io", "static.crates.io", "static.rust-lang.org",
    "proxy.golang.org", "sum.golang.org", "go.dev", "dl.google.com",
    "rubygems.org", "index.rubygems.org",
    "repo.maven.apache.org", "repo1.maven.org", "maven.google.com", "plugins.gradle.org", "services.gradle.org",
    "downloads.gradle.org",
    "github.com", "api.github.com", "codeload.github.com", "raw.githubusercontent.com", "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "fonts.googleapis.com", "fonts.gstatic.com",
    "cdn.playwright.dev", "playwright.download.prss.microsoft.com",
    "binaries.prisma.sh", "binaries.soliditylang.org",
})

logger = logging.getLogger(__name__)


class Refused(Exception):
    """The connection is not passed on, with the status line's words."""


def _target(head: bytes, hosts: frozenset[str]) -> str:
    """The host that a request for a tunnel names, where it may be reached."""
    try:
        method, target, _ = head.split(b"\r\n", 1)[0].decode("ascii").split()
    except ValueError:
        raise Refused("400 not a request for a tunnel") from None
    host, _, port = target.rpartition(":")
    if method != "CONNECT":
        raise Refused("405 only https is passed on")
    if host.lower() not in hosts or port != "443":
        raise Refused(f"403 {target} is not one of the package hosts this shell reaches")
    return host


async def _pass_on(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(CHUNK_BYTES):
            writer.write(data)
            await writer.drain()
    except ConnectionError:
        pass  # one side hung up, which ends the other as well
    finally:
        writer.close()


class Proxy:
    """Serves from a thread of its own for as long as the process lives."""

    def __init__(self, hosts: frozenset[str]) -> None:
        self.hosts = hosts
        self.port: int | None = None
        self._ready = threading.Event()
        threading.Thread(target=self._run, name="repo-shell-proxy", daemon=True).start()
        self._ready.wait(START_SECONDS)
        if self.port is None:
            raise RuntimeError(f"repo-shell: no port of {PORTS[0]}-{PORTS[-1]} is free for the package hosts' proxy")

    def _run(self) -> None:
        try:
            asyncio.run(self._serve())
        finally:
            self._ready.set()

    async def _serve(self) -> None:
        for port in PORTS:
            try:
                server = await asyncio.start_server(self._client, "127.0.0.1", port, limit=HEAD_BYTES)
            except OSError:
                continue  # another gateway or CLI has it
            self.port = port
            self._ready.set()
            await server.serve_forever()

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_SECONDS)
            host = _target(head, self.hosts)
            from_host, to_host = await asyncio.open_connection(host, 443)
        except Refused as refused:
            logger.info("repo-shell: %s", refused)
            await self._answer(writer, str(refused))
        except OSError as exc:
            await self._answer(writer, f"502 {exc.strerror or type(exc).__name__}")
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError):
            writer.close()
        else:
            writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            await asyncio.gather(_pass_on(reader, to_host), _pass_on(from_host, writer))

    @staticmethod
    async def _answer(writer: asyncio.StreamWriter, status: str) -> None:
        writer.write(f"HTTP/1.1 {status}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode("ascii", "replace"))
        try:
            await writer.drain()
        except ConnectionError:
            pass
        writer.close()


_running: dict[frozenset[str], Proxy] = {}
_starting = threading.Lock()


def port_for(hosts: frozenset[str]) -> int:
    """The port of this process's proxy to ``hosts``, started where none runs yet."""
    with _starting:
        if hosts not in _running:
            _running[hosts] = Proxy(hosts)
        return _running[hosts].port
