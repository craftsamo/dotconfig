from __future__ import annotations

import ast
import asyncio
import concurrent.futures
import importlib.util
import io
import json
import logging
import sys
import threading
import types
import unittest
import weakref
from pathlib import Path
from unittest import mock


HERMES_DIR = Path(__file__).resolve().parents[2]
IDLE_SERVER_PATH = HERMES_DIR / "engines" / "irodori-tts" / "idle_server.py"

SPEECH_SCOPE = {"type": "http", "method": "POST", "path": "/v1/audio/speech"}
IDLE_SECONDS = 600.0


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class FakeRuntime:
    """Weak-referenceable stand-in for the upstream runtime.

    The module under test must never call `unload()`: it records the call in
    `unloads` (a test cleanup asserts the list stays empty), deletes the model
    like the upstream does and raises, so a user of an unloaded runtime fails
    in `synthesize()`.
    """

    def __init__(self, *, unloads: list[int] | None = None) -> None:
        self.model = object()
        self._unloads = unloads if unloads is not None else []

    def synthesize(self) -> object:
        return self.model

    def unload(self) -> None:
        self._unloads.append(id(self))
        del self.model
        raise AssertionError("the idle releaser must not call unload()")


class UnweakrefableRuntime:
    __slots__ = ()


class FakeManager:
    def __init__(self, runtime: object | None = None) -> None:
        self._lock = threading.Lock()
        self._runtime = runtime
        self.checkpoint_path = "/models/checkpoint.safetensors"
        self.get_calls = 0
        self.builds = 0

    @property
    def is_loaded(self) -> bool:
        return self._runtime is not None

    def get(self) -> object:
        self.get_calls += 1
        if self._runtime is None:
            self.builds += 1
            self._runtime = FakeRuntime()
        return self._runtime


class ManagerWithoutRuntime:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.is_loaded = True


class ManagerWithoutIsLoaded:
    def __init__(self, runtime: object) -> None:
        self._lock = threading.Lock()
        self._runtime = runtime


class RecordingApp:
    """Inner ASGI app: records the scopes it saw and what the activity said."""

    def __init__(self, activity=None) -> None:
        self.activity = activity
        self.scopes: list[dict] = []
        self.in_flight_seen: list[int] = []

    async def __call__(self, scope, receive, send) -> None:
        self.scopes.append(scope)
        if self.activity is not None:
            self.in_flight_seen.append(self.activity.in_flight)


class GateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("irodori_idle_server_gate_test", IDLE_SERVER_PATH)

    def make_gate(self, app, clock: FakeClock | None = None):
        activity = self.module.SpeechActivity(clock or FakeClock())
        return self.module.SpeechGate(app, activity), activity

    def call(self, gate, scope) -> None:
        asyncio.run(gate(scope, mock.Mock(), mock.Mock()))

    def test_module_imports_without_heavy_dependencies(self) -> None:
        blocked = {
            name: None
            for name in ("irodori_openai_tts", "irodori_openai_tts.app", "uvicorn", "torch")
        }
        with mock.patch.dict(sys.modules, blocked):
            load_module("irodori_idle_server_import_test", IDLE_SERVER_PATH)

    def test_other_requests_pass_through_without_touching_activity(self) -> None:
        for scope in (
            {"type": "http", "method": "GET", "path": "/health"},
            {"type": "http", "method": "GET", "path": "/v1/audio/speech"},
            {"type": "http", "method": "POST", "path": "/v1/audio/speech/extra"},
            {"type": "http", "method": "POST", "path": "/v1/audio/voices"},
            {"type": "lifespan"},
            {"type": "websocket", "path": "/v1/audio/speech"},
        ):
            with self.subTest(scope=scope):
                clock = FakeClock()
                app = RecordingApp()
                gate, activity = self.make_gate(app, clock)
                clock.now = 50.0

                self.call(gate, scope)

                self.assertEqual(app.scopes, [scope])
                self.assertEqual(activity.in_flight, 0)
                self.assertEqual(activity.last_ended, 0.0)

    def test_lifespan_passes_receive_and_send_to_the_app(self) -> None:
        received: list[tuple] = []

        async def app(scope, receive, send) -> None:
            received.append((scope, receive, send))

        gate, _ = self.make_gate(app)
        receive, send = mock.Mock(), mock.Mock()

        asyncio.run(gate({"type": "lifespan"}, receive, send))

        self.assertIs(received[0][1], receive)
        self.assertIs(received[0][2], send)

    def test_speech_request_is_in_flight_only_while_the_app_runs(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)
        app = RecordingApp(activity)
        gate = self.module.SpeechGate(app, activity)

        async def run() -> None:
            clock.now = 12.0
            await gate(SPEECH_SCOPE, mock.Mock(), mock.Mock())

        asyncio.run(run())

        self.assertEqual(app.in_flight_seen, [1])
        self.assertEqual(activity.in_flight, 0)
        self.assertEqual(activity.last_ended, 12.0)

    def test_streamed_response_stays_in_flight_until_the_app_returns(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)
        seen: list[int] = []

        async def streaming_app(scope, receive, send) -> None:
            await send({"type": "http.response.start"})
            await asyncio.sleep(0)
            seen.append(activity.in_flight)
            await send({"type": "http.response.body", "more_body": True})
            await asyncio.sleep(0)
            seen.append(activity.in_flight)

        gate = self.module.SpeechGate(streaming_app, activity)
        send = mock.AsyncMock()

        asyncio.run(gate(SPEECH_SCOPE, mock.Mock(), send))

        self.assertEqual(seen, [1, 1])
        self.assertEqual(activity.in_flight, 0)

    def test_count_is_restored_when_the_app_raises(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)

        async def failing_app(scope, receive, send) -> None:
            clock.now = 7.0
            raise RuntimeError("boom")

        gate = self.module.SpeechGate(failing_app, activity)

        with self.assertRaises(RuntimeError):
            asyncio.run(gate(SPEECH_SCOPE, mock.Mock(), mock.Mock()))

        self.assertEqual(activity.in_flight, 0)
        self.assertEqual(activity.last_ended, 7.0)

    def test_count_is_restored_when_the_task_is_cancelled(self) -> None:
        activity = self.module.SpeechActivity(FakeClock())

        async def run() -> None:
            running = asyncio.Event()

            async def hanging_app(scope, receive, send) -> None:
                running.set()
                await asyncio.Event().wait()

            gate = self.module.SpeechGate(hanging_app, activity)
            task = asyncio.create_task(gate(SPEECH_SCOPE, mock.Mock(), mock.Mock()))
            await running.wait()
            self.assertEqual(activity.in_flight, 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

        asyncio.run(run())

        self.assertEqual(activity.in_flight, 0)

    def test_concurrent_speech_requests_are_counted_together(self) -> None:
        activity = self.module.SpeechActivity(FakeClock())

        async def run() -> list[int]:
            seen: list[int] = []
            release = asyncio.Event()

            async def app(scope, receive, send) -> None:
                seen.append(activity.in_flight)
                await release.wait()

            gate = self.module.SpeechGate(app, activity)
            tasks = [
                asyncio.create_task(gate(SPEECH_SCOPE, mock.Mock(), mock.Mock()))
                for _ in range(2)
            ]
            while len(seen) < 2:
                await asyncio.sleep(0)
            release.set()
            await asyncio.gather(*tasks)
            return seen

        self.assertEqual(asyncio.run(run()), [1, 2])
        self.assertEqual(activity.in_flight, 0)

    def test_speech_request_waits_while_an_unload_is_in_progress(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)
        app = RecordingApp(activity)
        gate = self.module.SpeechGate(app, activity)
        clock.now = IDLE_SECONDS
        self.assertIsNotNone(activity.begin_unload(IDLE_SECONDS))

        async def run() -> None:
            with mock.patch.object(self.module, "_UNLOAD_WAIT_POLL_SECONDS", 0.001):
                task = asyncio.create_task(
                    gate(SPEECH_SCOPE, mock.Mock(), mock.Mock())
                )
                await asyncio.sleep(0.05)
                self.assertEqual(app.scopes, [])
                self.assertFalse(task.done())
                activity.end_unload()
                await asyncio.wait_for(task, timeout=2)

        asyncio.run(run())

        self.assertEqual(app.scopes, [SPEECH_SCOPE])
        self.assertEqual(activity.in_flight, 0)

    def test_request_cancelled_while_waiting_leaves_the_count_alone(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)
        gate = self.module.SpeechGate(RecordingApp(), activity)
        self.assertIsNotNone(activity.begin_unload(0.0))

        async def run() -> None:
            with mock.patch.object(self.module, "_UNLOAD_WAIT_POLL_SECONDS", 0.001):
                task = asyncio.create_task(
                    gate(SPEECH_SCOPE, mock.Mock(), mock.Mock())
                )
                await asyncio.sleep(0.02)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task

        asyncio.run(run())

        self.assertEqual(activity.in_flight, 0)
        self.assertTrue(activity.unloading)


class SpeechActivityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("irodori_idle_server_activity_test", IDLE_SERVER_PATH)

    def test_last_ended_starts_at_construction_time(self) -> None:
        clock = FakeClock()
        clock.now = 99.0

        activity = self.module.SpeechActivity(clock)

        self.assertEqual(activity.last_ended, 99.0)

    def test_begin_unload_requires_idle_and_nothing_in_flight(self) -> None:
        clock = FakeClock()
        activity = self.module.SpeechActivity(clock)

        clock.now = 9.0
        self.assertIsNone(activity.begin_unload(10.0))
        clock.now = 10.0
        self.assertEqual(activity.begin_unload(10.0), 10.0)
        self.assertTrue(activity.unloading)
        self.assertIsNone(activity.begin_unload(10.0))
        self.assertFalse(activity.try_begin())
        activity.end_unload()
        self.assertTrue(activity.try_begin())
        clock.now = 100.0
        self.assertIsNone(activity.begin_unload(10.0))


class IdleReleaserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("irodori_idle_server_release_test", IDLE_SERVER_PATH)

    def setUp(self) -> None:
        handler = logging.NullHandler()
        self.module.logger.addHandler(handler)
        self.addCleanup(self.module.logger.removeHandler, handler)
        self.clock = FakeClock()
        self.activity = self.module.SpeechActivity(self.clock)
        self.release_cache = mock.Mock()
        self.unloads: list[int] = []
        self.addCleanup(lambda: self.assertEqual(self.unloads, []))

    def make_releaser(self, manager, idle_unload_seconds: float = IDLE_SECONDS):
        return self.module.IdleReleaser(
            manager,
            self.activity,
            idle_unload_seconds,
            release_cache=self.release_cache,
        )

    def new_runtime(self) -> FakeRuntime:
        return FakeRuntime(unloads=self.unloads)

    def loaded_manager(self) -> tuple[FakeManager, FakeRuntime]:
        """A manager and the runtime it holds; the caller's reference keeps it alive."""
        runtime = self.new_runtime()
        return FakeManager(runtime), runtime

    def assertStillAttached(self, manager, runtime) -> None:
        self.assertIs(manager._runtime, runtime)
        self.assertTrue(manager.is_loaded)
        self.assertFalse(self.activity.unloading)
        self.assertFalse(manager._lock.locked())

    def unreferenced_manager(self) -> tuple[FakeManager, weakref.ref]:
        """A manager that is the only holder of its runtime."""
        manager = FakeManager(self.new_runtime())
        return manager, weakref.ref(manager._runtime)

    def assertQuiet(self, manager, runtime) -> None:
        self.assertIs(manager._runtime, runtime)
        self.assertEqual(self.unloads, [])
        self.release_cache.assert_not_called()
        self.assertFalse(self.activity.unloading)

    def test_keeps_the_model_before_the_idle_time(self) -> None:
        manager, runtime = self.loaded_manager()
        releaser = self.make_releaser(manager)

        self.clock.now = IDLE_SECONDS - 1

        self.assertIs(releaser.release_if_idle(), False)
        self.assertQuiet(manager, runtime)

    def test_releases_after_the_idle_time_by_dropping_the_reference(self) -> None:
        manager, ref = self.unreferenced_manager()
        gone_when_flushed: list[bool] = []
        self.release_cache.side_effect = lambda: gone_when_flushed.append(
            ref() is None
        )
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS

        with self.assertLogs(self.module.logger, level="INFO") as logs:
            released = releaser.release_if_idle()

        self.assertIs(released, True)
        self.assertIsNone(ref())
        self.assertIsNone(manager._runtime)
        self.assertFalse(manager.is_loaded)
        self.release_cache.assert_called_once_with()
        self.assertEqual(gone_when_flushed, [True])
        self.assertFalse(self.activity.unloading)
        self.assertFalse(manager._lock.locked())
        self.assertEqual(len(logs.output), 1)
        self.assertIn("model released after 600 s idle", logs.output[0])

    def test_idle_time_counts_from_the_last_request_end(self) -> None:
        manager, ref = self.unreferenced_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS - 1
        self.assertTrue(self.activity.try_begin())
        self.clock.now = IDLE_SECONDS + 5
        self.activity.end()

        self.clock.now = 2 * IDLE_SECONDS
        self.assertIs(releaser.release_if_idle(), False)
        self.assertIsNotNone(ref())
        self.release_cache.assert_not_called()

        self.clock.now = 2 * IDLE_SECONDS + 5
        self.assertIs(releaser.release_if_idle(), True)
        self.assertIsNone(ref())

    def test_keeps_the_model_while_a_request_is_in_flight(self) -> None:
        manager, runtime = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.assertTrue(self.activity.try_begin())

        self.clock.now = 10 * IDLE_SECONDS

        self.assertIs(releaser.release_if_idle(), False)
        self.assertQuiet(manager, runtime)

    def test_does_nothing_when_the_model_is_not_loaded(self) -> None:
        manager = FakeManager()
        releaser = self.make_releaser(manager)
        self.clock.now = 10 * IDLE_SECONDS

        self.assertIs(releaser.release_if_idle(), False)
        self.assertFalse(self.activity.unloading)
        self.release_cache.assert_not_called()

    def test_zero_or_negative_idle_time_never_releases(self) -> None:
        for seconds in (0.0, -1.0):
            with self.subTest(seconds=seconds):
                manager, runtime = self.loaded_manager()
                releaser = self.make_releaser(manager, seconds)
                self.clock.now = 10 * IDLE_SECONDS

                self.assertIs(releaser.release_if_idle(), False)
                self.assertQuiet(manager, runtime)

    def test_skips_a_round_while_the_load_lock_is_held(self) -> None:
        manager, ref = self.unreferenced_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS
        manager._lock.acquire()
        self.addCleanup(lambda: manager._lock.locked() and manager._lock.release())

        self.assertIs(releaser.release_if_idle(), False)
        self.assertIsNotNone(ref())
        self.assertIs(manager._runtime, ref())
        self.release_cache.assert_not_called()
        self.assertFalse(self.activity.unloading)
        self.assertTrue(manager._lock.locked())

        manager._lock.release()
        self.assertIs(releaser.release_if_idle(), True)
        self.assertIsNone(ref())

    def test_gives_up_when_the_runtime_vanished_before_the_lock(self) -> None:
        manager, runtime = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS
        real_lock = manager._lock

        class DetachingLock:
            def acquire(self, blocking: bool = True) -> bool:
                manager._runtime = None
                return real_lock.acquire(blocking)

            def release(self) -> None:
                real_lock.release()

        manager._lock = DetachingLock()

        self.assertIs(releaser.release_if_idle(), False)
        self.assertEqual(self.unloads, [])
        self.release_cache.assert_not_called()
        self.assertFalse(real_lock.locked())
        self.assertFalse(self.activity.unloading)

    def test_releases_again_after_a_later_load(self) -> None:
        manager, first_ref = self.unreferenced_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS
        self.assertIs(releaser.release_if_idle(), True)
        self.assertIsNone(first_ref())

        self.clock.now = IDLE_SECONDS + 10
        self.assertTrue(self.activity.try_begin())
        manager._runtime = self.new_runtime()
        second_ref = weakref.ref(manager._runtime)
        self.activity.end()

        self.clock.now = IDLE_SECONDS + 10 + IDLE_SECONDS - 1
        self.assertIs(releaser.release_if_idle(), False)
        self.assertIsNotNone(second_ref())

        self.clock.now = IDLE_SECONDS + 10 + IDLE_SECONDS
        self.assertIs(releaser.release_if_idle(), True)
        self.assertIsNone(second_ref())
        self.assertEqual(self.unloads, [])
        self.assertEqual(self.release_cache.call_count, 2)
        self.assertIsNone(manager._runtime)

    def test_failing_cache_release_is_logged_and_the_release_still_counts(self) -> None:
        manager, ref = self.unreferenced_manager()
        self.release_cache.side_effect = RuntimeError("cache")
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS

        with self.assertLogs(self.module.logger, level="INFO") as logs:
            released = releaser.release_if_idle()

        self.assertIs(released, True)
        self.assertIsNone(ref())
        self.assertIsNone(manager._runtime)
        self.assertFalse(self.activity.unloading)
        self.assertFalse(manager._lock.locked())
        self.assertIn("accelerator cache release failed", logs.output[0])
        self.assertIn("model released after 600 s idle", logs.output[1])

    def test_a_runtime_still_referenced_is_put_back_and_reported_once(self) -> None:
        manager, holder = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS

        with self.assertLogs(self.module.logger, level="INFO") as logs:
            results = [releaser.release_if_idle() for _ in range(3)]

        self.assertEqual(results, [False, False, False])
        self.assertStillAttached(manager, holder)
        self.release_cache.assert_not_called()
        self.assertEqual(len(logs.output), 1)
        self.assertIn("still in use", logs.output[0])
        self.assertIn("postponed", logs.output[0])
        self.assertIs(holder.synthesize(), holder.model)

    def test_a_postponed_release_succeeds_once_the_holder_lets_go(self) -> None:
        manager, holder = self.loaded_manager()
        ref = weakref.ref(holder)
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS
        self.assertIs(releaser.release_if_idle(), False)

        del holder
        with self.assertLogs(self.module.logger, level="INFO") as logs:
            released = releaser.release_if_idle()

        self.assertIs(released, True)
        self.assertIsNone(ref())
        self.assertIsNone(manager._runtime)
        self.release_cache.assert_called_once_with()
        self.assertEqual(len(logs.output), 1)
        self.assertIn("model released after 600 s idle", logs.output[0])

    def test_a_different_held_runtime_is_reported_again(self) -> None:
        manager, first = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS

        with self.assertLogs(self.module.logger, level="INFO") as logs:
            releaser.release_if_idle()
            releaser.release_if_idle()
            second = manager._runtime = self.new_runtime()
            releaser.release_if_idle()
            releaser.release_if_idle()

        self.assertEqual(len(logs.output), 2)
        self.assertStillAttached(manager, second)
        self.assertIsNot(second, first)

    def test_an_error_after_the_detach_puts_the_runtime_back_and_disables_once(
        self,
    ) -> None:
        manager, holder = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS

        with mock.patch.object(
            self.module.gc, "collect", side_effect=RuntimeError("boom")
        ), self.assertLogs(self.module.logger, level="ERROR") as logs:
            self.assertIs(releaser.release_if_idle(), False)

        self.assertStillAttached(manager, holder)
        self.release_cache.assert_not_called()
        self.assertEqual(len(logs.output), 1)
        self.assertIn("stays loaded", logs.output[0])
        self.assertIsNotNone(logs.records[0].exc_info)

        with self.assertNoLogs(self.module.logger, level="DEBUG"):
            self.assertIs(releaser.release_if_idle(), False)
            self.assertIs(releaser.release_if_idle(), False)
        self.assertStillAttached(manager, holder)
        self.release_cache.assert_not_called()

    def test_drift_disables_the_releaser_with_one_error_and_touches_nothing(self) -> None:
        def without_lock() -> FakeManager:
            manager = FakeManager(self.new_runtime())
            del manager._lock
            return manager

        cases = {
            "no _lock": without_lock,
            "no _runtime": ManagerWithoutRuntime,
            "no is_loaded": lambda: ManagerWithoutIsLoaded(self.new_runtime()),
            "runtime not weak-referenceable": lambda: FakeManager(
                UnweakrefableRuntime()
            ),
        }
        for name, make_manager in cases.items():
            with self.subTest(name):
                self.release_cache.reset_mock()
                manager = make_manager()
                runtime = getattr(manager, "_runtime", None)
                releaser = self.make_releaser(manager)
                self.clock.now = 10 * IDLE_SECONDS

                with mock.patch.object(self.module.logger, "error") as error:
                    self.assertIs(releaser.release_if_idle(), False)
                    self.assertIs(releaser.release_if_idle(), False)

                error.assert_called_once()
                message = error.call_args.args[0] % error.call_args.args[1:]
                self.assertIn("unavailable", message)
                self.assertIn("pinned server changed", message)
                self.assertIn("stays loaded", message)
                self.assertIs(getattr(manager, "_runtime", None), runtime)
                lock = getattr(manager, "_lock", None)
                self.assertTrue(lock is None or not lock.locked())
                self.assertFalse(self.activity.unloading)
                self.release_cache.assert_not_called()
                self.assertEqual(self.unloads, [])

    def test_request_cancelled_mid_synthesis_keeps_one_runtime_for_the_worker(
        self,
    ) -> None:
        manager = FakeManager(self.new_runtime())
        ref = weakref.ref(manager._runtime)
        releaser = self.make_releaser(manager)
        started = threading.Event()
        proceed = threading.Event()
        outcome: list[object] = []
        served_the_attached_runtime: list[bool] = []
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self.addCleanup(executor.shutdown)
        self.addCleanup(proceed.set)

        def synthesize(runtime: FakeRuntime) -> None:
            started.set()
            proceed.wait()
            try:
                outcome.append(runtime.synthesize())
            except Exception as exc:  # noqa: BLE001 - the test reads the failure
                outcome.append(exc)

        async def upstream(scope, receive, send) -> None:
            runtime = manager.get()
            served_the_attached_runtime.append(runtime is ref())
            if len(served_the_attached_runtime) == 1:
                await asyncio.get_running_loop().run_in_executor(
                    executor, synthesize, runtime
                )

        gate = self.module.SpeechGate(upstream, self.activity)

        async def run() -> None:
            task = asyncio.create_task(gate(SPEECH_SCOPE, mock.Mock(), mock.Mock()))
            self.assertTrue(await asyncio.to_thread(started.wait, 5))
            self.assertEqual(self.activity.in_flight, 1)
            task.cancel()
            await asyncio.wait([task])
            self.assertTrue(task.cancelled())
            self.assertEqual(self.activity.in_flight, 0)

            self.clock.now = IDLE_SECONDS
            with self.assertLogs(self.module.logger, level="INFO") as logs:
                self.assertIs(releaser.release_if_idle(), False)
                self.assertIs(manager._runtime, ref())

                await gate(SPEECH_SCOPE, mock.Mock(), mock.Mock())

                self.clock.now = 2 * IDLE_SECONDS
                self.assertIs(releaser.release_if_idle(), False)
            self.assertEqual(len(logs.output), 1)
            self.assertIn("postponed", logs.output[0])
            self.assertEqual(manager.builds, 0)
            self.assertEqual(served_the_attached_runtime, [True, True])
            self.release_cache.assert_not_called()

            proceed.set()
            await asyncio.to_thread(executor.shutdown, True)

        asyncio.run(run())

        self.assertEqual(len(outcome), 1)
        self.assertNotIsInstance(outcome[0], Exception)
        self.assertIsNotNone(ref())

        self.clock.now = 3 * IDLE_SECONDS
        self.assertIs(releaser.release_if_idle(), True)
        self.assertIsNone(ref())
        self.assertIsNone(manager._runtime)
        self.release_cache.assert_called_once_with()
        self.assertEqual(manager.builds, 0)

    def test_unexpected_error_is_logged_once_and_disables_the_releaser(self) -> None:
        manager, runtime = self.loaded_manager()
        releaser = self.make_releaser(manager)
        self.clock.now = IDLE_SECONDS
        with mock.patch.object(
            self.activity, "begin_unload", side_effect=ValueError("odd")
        ) as begin_unload, self.assertLogs(self.module.logger, level="ERROR") as logs:
            self.assertIs(releaser.release_if_idle(), False)
            self.assertIs(releaser.release_if_idle(), False)

        self.assertEqual(len(logs.output), 1)
        begin_unload.assert_called_once_with(IDLE_SECONDS)
        self.assertIs(manager._runtime, runtime)

    def test_the_module_never_touches_the_runtimes_unload(self) -> None:
        tree = ast.parse(IDLE_SERVER_PATH.read_text(encoding="utf-8"))

        unload_uses = [
            node
            for node in ast.walk(tree)
            if (isinstance(node, ast.Attribute) and node.attr == "unload")
            or (isinstance(node, ast.Constant) and node.value == "unload")
        ]

        self.assertEqual(unload_uses, [])
        self.assertFalse(hasattr(self.module.IdleReleaser, "settle_pending"))
        self.assertNotIn("settle_pending", IDLE_SERVER_PATH.read_text(encoding="utf-8"))

    def test_start_returns_none_when_disabled(self) -> None:
        for seconds in (0.0, -5.0):
            with self.subTest(seconds=seconds):
                releaser = self.make_releaser(FakeManager(), seconds)

                self.assertIsNone(releaser.start())

    def test_started_thread_calls_release_if_idle_each_tick_and_stops(self) -> None:
        ticked_twice = threading.Event()
        ticks: list[None] = []
        releaser = self.make_releaser(FakeManager(), 0.01)

        def release_once() -> bool:
            ticks.append(None)
            if len(ticks) >= 2:
                ticked_twice.set()
            return False

        with mock.patch.object(
            self.module, "_IDLE_WATCH_MIN_INTERVAL_SECONDS", 0.01
        ), mock.patch.object(releaser, "release_if_idle", side_effect=release_once):
            thread = releaser.start()
            self.assertIsNotNone(thread)
            self.assertTrue(thread.daemon)
            self.assertTrue(ticked_twice.wait(timeout=5))
            releaser.stop()
            thread.join(timeout=5)

        self.assertFalse(thread.is_alive())

    def test_default_cache_release_runs_gc_and_mps_empty_cache(self) -> None:
        empty_cache = mock.Mock()
        torch = types.ModuleType("torch")
        torch.mps = types.SimpleNamespace(empty_cache=empty_cache)

        with mock.patch.dict(sys.modules, {"torch": torch}), mock.patch.object(
            self.module.gc, "collect"
        ) as collect:
            self.module._release_accelerator_cache()

        collect.assert_called_once_with()
        empty_cache.assert_called_once_with()

    def test_default_cache_release_tolerates_missing_torch(self) -> None:
        with mock.patch.dict(sys.modules, {"torch": None}), mock.patch.object(
            self.module.gc, "collect"
        ) as collect:
            self.module._release_accelerator_cache()

        collect.assert_called_once_with()

    def test_default_cache_release_tolerates_torch_without_mps(self) -> None:
        with mock.patch.dict(sys.modules, {"torch": types.ModuleType("torch")}):
            self.module._release_accelerator_cache()


class CommandLineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("irodori_idle_server_cli_test", IDLE_SERVER_PATH)

    def setUp(self) -> None:
        patcher = mock.patch.object(self.module.logging, "basicConfig")
        patcher.start()
        self.addCleanup(patcher.stop)

    def stub_upstream(self, manager: FakeManager | None = None) -> types.ModuleType:
        upstream = types.ModuleType("irodori_openai_tts.app")
        upstream.app = RecordingApp()
        upstream.runtime_manager = manager or FakeManager()
        patcher = mock.patch.dict(
            sys.modules, {"irodori_openai_tts.app": upstream}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        return upstream

    def stub_uvicorn(self) -> types.ModuleType:
        uvicorn = types.ModuleType("uvicorn")
        uvicorn.run = mock.Mock()
        patcher = mock.patch.dict(sys.modules, {"uvicorn": uvicorn})
        patcher.start()
        self.addCleanup(patcher.stop)
        return uvicorn

    def run_main(self, *arguments: str) -> str:
        output = io.StringIO()
        with mock.patch.object(
            sys, "argv", ["idle_server.py", *arguments]
        ), mock.patch("sys.stdout", output):
            self.module.main()
        return output.getvalue()

    def test_subcommand_is_required(self) -> None:
        with mock.patch.object(sys, "argv", ["idle_server.py"]), mock.patch(
            "sys.stderr", io.StringIO()
        ), self.assertRaises(SystemExit) as raised:
            self.module.main()

        self.assertNotEqual(raised.exception.code, 0)

    def test_serve_defaults(self) -> None:
        args = self.module.build_parser().parse_args(["serve"])

        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 10103)
        self.assertEqual(args.idle_unload_seconds, 600.0)

    def test_serve_rejects_a_negative_idle_time(self) -> None:
        self.stub_upstream()
        uvicorn = self.stub_uvicorn()

        with self.assertRaises(SystemExit) as raised:
            self.run_main("serve", "--idle-unload-seconds=-1")

        self.assertIn("negative", str(raised.exception.code))
        uvicorn.run.assert_not_called()

    def test_serve_rejects_a_non_finite_idle_time(self) -> None:
        self.stub_upstream()
        uvicorn = self.stub_uvicorn()

        for value in ("nan", "inf", "-inf"):
            with self.subTest(value=value):
                with self.assertRaises(SystemExit) as raised:
                    self.run_main("serve", f"--idle-unload-seconds={value}")

                self.assertEqual(
                    raised.exception.code,
                    "idle unload seconds must be a finite number",
                )
                uvicorn.run.assert_not_called()

    def test_serve_wires_the_gate_the_releaser_and_uvicorn(self) -> None:
        upstream = self.stub_upstream()
        uvicorn = self.stub_uvicorn()

        with mock.patch.object(self.module, "IdleReleaser") as releaser_class:
            events: list[str] = []
            releaser = releaser_class.return_value
            releaser.start.side_effect = lambda: events.append("start")
            releaser.stop.side_effect = lambda: events.append("stop")
            uvicorn.run.side_effect = lambda *a, **k: events.append("run")

            with self.assertLogs(self.module.logger, level="INFO") as logs:
                self.run_main(
                    "serve",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "10199",
                    "--idle-unload-seconds",
                    "123",
                )

        uvicorn.run.assert_called_once()
        app = uvicorn.run.call_args.args[0]
        self.assertIsInstance(app, self.module.SpeechGate)
        self.assertIs(app.app, upstream.app)
        self.assertEqual(
            uvicorn.run.call_args.kwargs, {"host": "127.0.0.1", "port": 10199}
        )
        releaser_class.assert_called_once()
        manager, activity, seconds = releaser_class.call_args.args
        self.assertIs(manager, upstream.runtime_manager)
        self.assertIs(activity, app.activity)
        self.assertEqual(seconds, 123.0)
        self.assertEqual(events, ["start", "run", "stop"])
        self.assertIn("first speech request", logs.output[0])
        self.assertIn("123 s", logs.output[0])

    def test_serve_stops_the_releaser_when_uvicorn_fails(self) -> None:
        self.stub_upstream()
        uvicorn = self.stub_uvicorn()
        uvicorn.run.side_effect = OSError("address in use")

        with mock.patch.object(self.module, "IdleReleaser") as releaser_class:
            with self.assertRaises(OSError):
                self.run_main("serve")

        releaser_class.return_value.stop.assert_called_once_with()

    def test_serve_with_zero_idle_time_says_the_model_is_kept(self) -> None:
        self.stub_upstream()
        self.stub_uvicorn()

        with self.assertLogs(self.module.logger, level="INFO") as logs:
            self.run_main("serve", "--idle-unload-seconds", "0")

        self.assertIn("kept once loaded", logs.output[0])

    def test_check_model_prints_ok_without_serving(self) -> None:
        manager = FakeManager()
        self.stub_upstream(manager)
        uvicorn = self.stub_uvicorn()

        output = self.run_main("check-model")

        self.assertEqual(
            json.loads(output),
            {"status": "ok", "checkpoint": "/models/checkpoint.safetensors"},
        )
        self.assertEqual(manager.get_calls, 1)
        uvicorn.run.assert_not_called()

    def test_check_model_exits_non_zero_when_the_load_fails(self) -> None:
        manager = FakeManager()
        manager.get = mock.Mock(side_effect=RuntimeError("no weights"))
        self.stub_upstream(manager)

        with self.assertRaises(SystemExit) as raised:
            self.run_main("check-model")

        self.assertEqual(raised.exception.code, "model check failed: no weights")

    def test_check_model_exits_non_zero_when_the_upstream_is_missing(self) -> None:
        with mock.patch.dict(
            sys.modules, {"irodori_openai_tts.app": None}
        ), self.assertRaises(SystemExit) as raised:
            self.run_main("check-model")

        self.assertTrue(str(raised.exception.code).startswith("model check failed:"))


if __name__ == "__main__":
    unittest.main()
