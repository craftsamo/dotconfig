#!/usr/bin/env python3
"""Serve the pinned Irodori-TTS server and release its model when idle.

The pinned `irodori_openai_tts` server loads its model on the first speech
request and never releases it, so the process holds the model's accelerator
memory until it exits. This entry point serves the upstream ASGI app
unchanged, wrapped in a gate that counts speech requests, and a watcher
thread that releases the model after a stretch without one. The process and
its listener stay up; the next speech request rebuilds the model.

Run by launchd with the engine's venv Python and the server checkout as the
working directory (the upstream reads its `.env` there). Only the standard
library is imported at module level: the upstream, uvicorn and torch load
inside the commands that need them.

Coupling to the pinned server: the release detaches
`runtime_manager._runtime` under `runtime_manager._lock` (two private
members), relies on the public `runtime_manager.is_loaded`, and needs the
runtime to be weak-referenceable. When one of them is missing the release logs
an error and leaves the model loaded. It never calls the server's own
`unload()`: a request cancelled during a synthesis leaves a worker thread
using the runtime, so a runtime is released only when nothing else references
it; otherwise it is put back and the release is tried again later.
"""

from __future__ import annotations

import argparse
import asyncio
import gc
import importlib
import json
import logging
import math
import threading
import time
import weakref
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

logger = logging.getLogger("irodori-tts-idle-server")

_UPSTREAM_MODULE = "irodori_openai_tts.app"
_SPEECH_PATH = "/v1/audio/speech"
_DEFAULT_HOST = "127.0.0.1"
_DEFAULT_PORT = 10103
_DEFAULT_IDLE_UNLOAD_SECONDS = 600.0
_IDLE_WATCH_MIN_INTERVAL_SECONDS = 1.0
_IDLE_WATCH_MAX_INTERVAL_SECONDS = 30.0
_UNLOAD_WAIT_POLL_SECONDS = 0.05

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]


class SpeechActivity:
    """Thread-safe record of speech requests in flight and of an unload."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._in_flight = 0
        self._last_ended = clock()
        self._unloading = False

    @property
    def in_flight(self) -> int:
        with self._lock:
            return self._in_flight

    @property
    def unloading(self) -> bool:
        with self._lock:
            return self._unloading

    @property
    def last_ended(self) -> float:
        with self._lock:
            return self._last_ended

    def try_begin(self) -> bool:
        """Count a speech request in flight; False while an unload runs."""
        with self._lock:
            if self._unloading:
                return False
            self._in_flight += 1
            return True

    def end(self) -> None:
        with self._lock:
            self._in_flight -= 1
            self._last_ended = self._clock()

    def begin_unload(self, min_idle_seconds: float) -> float | None:
        """Mark an unload in progress if nothing is in flight and enough time
        passed since the last request ended; return the idle seconds, or None.

        The check and the mark share one lock hold, so a request that arrives
        afterwards waits in the gate instead of racing the unload.
        """
        with self._lock:
            idle = self._clock() - self._last_ended
            if self._unloading or self._in_flight > 0 or idle < min_idle_seconds:
                return None
            self._unloading = True
            return idle

    def end_unload(self) -> None:
        with self._lock:
            self._unloading = False


class SpeechGate:
    """ASGI middleware that counts speech requests around the upstream app.

    Every other scope, lifespan included, goes to the app untouched.
    """

    def __init__(self, app: ASGIApp, activity: SpeechActivity) -> None:
        self.app = app
        self.activity = activity

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not _is_speech_request(scope):
            await self.app(scope, receive, send)
            return
        while not self.activity.try_begin():
            await asyncio.sleep(_UNLOAD_WAIT_POLL_SECONDS)
        try:
            await self.app(scope, receive, send)
        finally:
            self.activity.end()


def _is_speech_request(scope: Scope) -> bool:
    return (
        scope.get("type") == "http"
        and scope.get("method") == "POST"
        and scope.get("path") == _SPEECH_PATH
    )


def _release_accelerator_cache() -> None:
    gc.collect()
    try:
        import torch
    except ImportError:
        return
    empty_cache = getattr(getattr(torch, "mps", None), "empty_cache", None)
    if empty_cache is not None:
        empty_cache()


class IdleReleaser:
    """Release the upstream runtime once no speech request has run for a while.

    A runtime is released only when nothing else references it: it is detached
    from the manager, and if something still holds it (a worker that outlived
    its cancelled request) it is put back and the release is tried again later.
    """

    def __init__(
        self,
        manager: Any,
        activity: SpeechActivity,
        idle_unload_seconds: float,
        release_cache: Callable[[], None] = _release_accelerator_cache,
    ) -> None:
        self._manager = manager
        self._activity = activity
        self._idle_unload_seconds = idle_unload_seconds
        self._release_cache = release_cache
        self._unavailable = False
        self._postponed_reported: weakref.ref | None = None
        self._stop = threading.Event()

    def release_if_idle(self) -> bool:
        """Release the model if it is idle and safe to; never raises.

        An unexpected error is logged once and disables the releaser.
        """
        if self._unavailable or self._idle_unload_seconds <= 0:
            return False
        try:
            return self._release_if_idle()
        except Exception:  # noqa: BLE001 - keep the watcher alive
            self._unavailable = True
            logger.exception("idle release failed; the model stays loaded")
            return False

    def _release_if_idle(self) -> bool:
        manager = self._manager
        for name in ("_lock", "_runtime", "is_loaded"):
            if not hasattr(manager, name):
                self._disable(f"runtime manager has no {name}")
                return False
        if not manager.is_loaded:
            return False
        idle = self._activity.begin_unload(self._idle_unload_seconds)
        if idle is None:
            return False
        try:
            if not self._drop_runtime():
                return False
            self._empty_cache()
            logger.info("model released after %.0f s idle", idle)
            return True
        finally:
            self._activity.end_unload()

    def _drop_runtime(self) -> bool:
        """Detach the manager's runtime and report whether it is gone.

        Everything happens under the manager's load lock, so a load that
        starts meanwhile waits and then finds the runtime attached again when
        something still referenced it. This frame keeps no strong reference to
        the runtime once it returns.
        """
        manager = self._manager
        load_lock = manager._lock
        if not load_lock.acquire(blocking=False):
            return False
        try:
            ref = self._detach(manager)
            if ref is None:
                return False
            try:
                gc.collect()
                runtime = ref()
                if runtime is None:
                    return True
                manager._runtime = runtime
                self._report_postponed(runtime, ref)
                return False
            except BaseException:
                self._reattach_if_alive(manager, ref)
                raise
        finally:
            load_lock.release()

    def _detach(self, manager: Any) -> weakref.ref | None:
        """Clear `manager._runtime`; return a weak reference to what it held."""
        runtime = manager._runtime
        if runtime is None:
            return None
        try:
            ref = weakref.ref(runtime)
        except TypeError:
            self._disable("runtime cannot be weakly referenced")
            return None
        manager._runtime = None
        return ref

    @staticmethod
    def _reattach_if_alive(manager: Any, ref: weakref.ref) -> None:
        runtime = ref()
        if runtime is not None and manager._runtime is None:
            manager._runtime = runtime

    def _report_postponed(self, runtime: Any, ref: weakref.ref) -> None:
        """Log once per runtime that something still references it."""
        reported = self._postponed_reported
        if reported is not None and reported() is runtime:
            return
        self._postponed_reported = ref
        logger.info(
            "the runtime is still in use after its request ended; "
            "the release is postponed"
        )

    def _empty_cache(self) -> None:
        try:
            self._release_cache()
        except Exception:  # noqa: BLE001 - the release itself is already done
            logger.exception("accelerator cache release failed")

    def _disable(self, detail: str) -> None:
        self._unavailable = True
        logger.error(
            "idle release is unavailable because the pinned server changed (%s); "
            "the model stays loaded",
            detail,
        )

    def start(self) -> threading.Thread | None:
        if self._idle_unload_seconds <= 0:
            return None
        interval = max(
            _IDLE_WATCH_MIN_INTERVAL_SECONDS,
            min(self._idle_unload_seconds, _IDLE_WATCH_MAX_INTERVAL_SECONDS),
        )

        def watch() -> None:
            while not self._stop.wait(interval):
                self.release_if_idle()

        thread = threading.Thread(
            target=watch, name="irodori-tts-idle-watch", daemon=True
        )
        thread.start()
        return thread

    def stop(self) -> None:
        self._stop.set()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve")
    serve.add_argument("--host", default=_DEFAULT_HOST)
    serve.add_argument("--port", type=int, default=_DEFAULT_PORT)
    serve.add_argument(
        "--idle-unload-seconds",
        type=float,
        default=_DEFAULT_IDLE_UNLOAD_SECONDS,
        help=(
            "seconds without a speech request before the model is released; "
            "0 keeps it once loaded"
        ),
    )

    commands.add_parser("check-model")
    return parser


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s:%(name)s:%(message)s",
    )


def _serve(host: str, port: int, idle_unload_seconds: float) -> None:
    if not math.isfinite(idle_unload_seconds):
        raise SystemExit("idle unload seconds must be a finite number")
    if idle_unload_seconds < 0:
        raise SystemExit("idle unload seconds must not be negative")
    _configure_logging()
    import uvicorn

    upstream = importlib.import_module(_UPSTREAM_MODULE)
    activity = SpeechActivity()
    releaser = IdleReleaser(upstream.runtime_manager, activity, idle_unload_seconds)
    app = SpeechGate(upstream.app, activity)
    releaser.start()
    if idle_unload_seconds > 0:
        logger.info(
            "the model loads on the first speech request and is released after "
            "%.0f s without one",
            idle_unload_seconds,
        )
    else:
        logger.info(
            "the model loads on the first speech request and is kept once loaded"
        )
    try:
        uvicorn.run(app, host=host, port=port)
    finally:
        releaser.stop()


def _check_model() -> None:
    """Prove the model loads without binding a port."""
    _configure_logging()
    try:
        upstream = importlib.import_module(_UPSTREAM_MODULE)
        upstream.runtime_manager.get()
        print(
            json.dumps(
                {
                    "status": "ok",
                    "checkpoint": upstream.runtime_manager.checkpoint_path,
                }
            )
        )
    except Exception as exc:  # noqa: BLE001 - one failure line for the launcher
        raise SystemExit(f"model check failed: {exc}") from exc


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "serve":
        _serve(args.host, args.port, args.idle_unload_seconds)
    else:
        _check_model()


if __name__ == "__main__":
    main()
