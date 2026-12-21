from __future__ import annotations

import asyncio
import json
import logging
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI

from ai_group_platform.runtime_entrypoints import RuntimeConfigurationError, env_float, env_int, load_factory
from ai_group_platform.structured_logging import SafeJsonFormatter
from ai_group_api.runner import build_configured_app, graceful_shutdown_seconds
from tia.agents.worker_runner import run_worker_loop, validate_managed_runtime


def sample_factory():
    return FastAPI()


class RuntimeEntrypointTests(unittest.TestCase):
    def test_factory_must_be_explicit(self):
        with self.assertRaises(RuntimeConfigurationError):
            load_factory(None, setting_name="AI_GROUP_API_FACTORY")

    def test_factory_syntax_is_validated(self):
        with self.assertRaises(RuntimeConfigurationError):
            load_factory("not-a-module", setting_name="AI_GROUP_API_FACTORY")

    def test_factory_must_resolve_to_callable(self):
        with self.assertRaises(RuntimeConfigurationError):
            load_factory("tests.test_portable_runtime:missing", setting_name="FACTORY")

    def test_factory_resolves_explicit_callable(self):
        self.assertIs(
            load_factory("tests.test_portable_runtime:sample_factory", setting_name="FACTORY"),
            sample_factory,
        )

    def test_api_factory_is_required_and_does_not_fall_back_to_module_app(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                build_configured_app()

    def test_api_factory_returns_asgi_application(self):
        with patch.dict(
            os.environ,
            {"AI_GROUP_API_FACTORY": "tests.test_portable_runtime:sample_factory"},
            clear=True,
        ):
            self.assertIsInstance(build_configured_app(), FastAPI)

    def test_api_factory_rejects_non_callable_application(self):
        with patch("ai_group_api.runner.load_factory", return_value=lambda: object()):
            with self.assertRaises(RuntimeConfigurationError):
                build_configured_app()

    def test_integer_environment_values_are_bounded(self):
        self.assertEqual(env_int("PORT", "8080", default=1, minimum=1, maximum=65535), 8080)
        with self.assertRaises(RuntimeConfigurationError):
            env_int("PORT", "70000", default=1, minimum=1, maximum=65535)

    def test_float_environment_values_are_bounded(self):
        self.assertEqual(env_float("POLL", "2.5", default=1.0, minimum=0.1, maximum=10.0), 2.5)
        with self.assertRaises(RuntimeConfigurationError):
            env_float("POLL", "nan", default=1.0, minimum=0.1, maximum=10.0)

    def test_api_shutdown_budget_stays_inside_cloud_run_sigterm_window(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(graceful_shutdown_seconds(), 8)
        with patch.dict(os.environ, {"AI_GROUP_API_GRACEFUL_SHUTDOWN_SECONDS": "9"}, clear=True):
            self.assertEqual(graceful_shutdown_seconds(), 9)
        with patch.dict(os.environ, {"AI_GROUP_API_GRACEFUL_SHUTDOWN_SECONDS": "10"}, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                graceful_shutdown_seconds()

    def test_json_formatter_redacts_bearer_and_secret_fields(self):
        record = logging.LogRecord(
            "test", logging.INFO, __file__, 1,
            "request Authorization: Bearer abc.def api_key=supersecret",
            (), None,
        )
        rendered = SafeJsonFormatter().format(record)
        self.assertNotIn("abc.def", rendered)
        self.assertNotIn("supersecret", rendered)
        parsed = json.loads(rendered)
        self.assertEqual(parsed["level"], "INFO")
        record.claimed = 3
        record.event = "tia.worker.batch.completed"
        parsed = json.loads(SafeJsonFormatter().format(record))
        self.assertEqual(parsed["claimed"], 3)
        self.assertEqual(parsed["event"], "tia.worker.batch.completed")


class WorkerLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_sigterm_boundary_finishes_batch_then_closes_runtime(self):
        stop = asyncio.Event()

        class FakeWorker:
            async def run_once(self, *, limit, worker_id):
                self.limit = limit
                self.worker_id = worker_id
                stop.set()
                return SimpleNamespace(claimed=1, succeeded=1, retried=0, dead_lettered=0)

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            def close(self):
                self.closed = True

        runtime = Managed()
        await run_worker_loop(
            runtime, stop, worker_id="worker-test", batch_size=2, poll_seconds=0.1,
        )
        self.assertTrue(runtime.closed)
        self.assertEqual(runtime.worker.limit, 2)
        self.assertEqual(runtime.worker.worker_id, "worker-test")

    async def test_worker_loop_forwards_restart_stable_supervisor_identity(self):
        stop = asyncio.Event()

        class FakeWorker:
            async def run_once(self, *, limit, worker_id, supervisor_id):
                self.limit = limit
                self.worker_id = worker_id
                self.supervisor_id = supervisor_id
                stop.set()
                return SimpleNamespace(claimed=0, succeeded=0, retried=0, dead_lettered=0)

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            def close(self):
                self.closed = True

        runtime = Managed()
        await run_worker_loop(
            runtime, stop, worker_id="worker-test", batch_size=1,
            poll_seconds=0.1, supervisor_id="supervisor-stable-across-restarts",
        )
        self.assertEqual(runtime.worker.supervisor_id, "supervisor-stable-across-restarts")
        self.assertTrue(runtime.closed)

    async def test_supervisor_intent_mode_rejects_multi_lease_batch(self):
        class FakeWorker:
            async def run_once(self, **_):
                raise AssertionError("worker must not be called")

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            def close(self):
                self.closed = True

        runtime = Managed()
        with self.assertRaisesRegex(RuntimeConfigurationError, "BATCH_SIZE=1"):
            await run_worker_loop(
                runtime, asyncio.Event(), worker_id="worker-test",
                batch_size=2, poll_seconds=0.1, supervisor_id="stable-supervisor",
            )
        self.assertTrue(runtime.closed)

    async def test_worker_runtime_must_have_explicit_close(self):
        with self.assertRaises(RuntimeConfigurationError):
            validate_managed_runtime(SimpleNamespace(worker=SimpleNamespace(run_once=lambda **_: None)))

    async def test_direct_worker_loop_closes_runtime_when_contract_is_invalid(self):
        class PartialRuntime:
            def __init__(self):
                self.closed = False

            async def close(self):
                await asyncio.sleep(0)
                self.closed = True

        runtime = PartialRuntime()
        with self.assertRaisesRegex(RuntimeConfigurationError, "worker.run_once"):
            await run_worker_loop(
                runtime, asyncio.Event(), worker_id="worker-test",
                batch_size=1, poll_seconds=0.1,
            )
        self.assertTrue(runtime.closed)

    async def test_invalid_runtime_cleanup_failure_preserves_contract_error(self):
        class PartialRuntime:
            def close(self):
                raise RuntimeError("synthetic cleanup failure")

        with self.assertLogs("tia.worker", level="ERROR") as captured:
            with self.assertRaisesRegex(RuntimeConfigurationError, "worker.run_once"):
                await run_worker_loop(
                    PartialRuntime(), asyncio.Event(), worker_id="worker-test",
                    batch_size=1, poll_seconds=0.1,
                )
        self.assertTrue(any("cleanup failed" in line for line in captured.output))

    async def test_worker_loop_awaits_async_close(self):
        stop = asyncio.Event()

        class FakeWorker:
            async def run_once(self, **_):
                stop.set()
                return SimpleNamespace(claimed=0, succeeded=0, retried=0, dead_lettered=0)

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            async def close(self):
                await asyncio.sleep(0)
                self.closed = True

        runtime = Managed()
        await run_worker_loop(
            runtime, stop, worker_id="worker-test", batch_size=1, poll_seconds=0.1,
        )
        self.assertTrue(runtime.closed)

    async def test_worker_factory_contract_failure_closes_partial_runtime(self):
        from tia.agents import worker_runner

        class PartialRuntime:
            def __init__(self):
                self.closed = False

            def close(self):
                self.closed = True

        runtime = PartialRuntime()
        env = {
            "AI_GROUP_WORKER_ID": "worker-test",
            "AI_GROUP_TIA_WORKER_FACTORY": "tests.test_portable_runtime:sample_factory",
        }
        with patch.dict(os.environ, env, clear=True):
            with patch.object(worker_runner, "load_factory", return_value=lambda: runtime):
                with self.assertRaises(RuntimeConfigurationError):
                    worker_runner.main()
        self.assertTrue(runtime.closed)

    async def test_invalid_worker_configuration_is_rejected_before_factory(self):
        from tia.agents import worker_runner

        with patch.dict(
            os.environ,
            {"AI_GROUP_WORKER_ID": "worker-test", "AI_GROUP_WORKER_BATCH_SIZE": "0"},
            clear=True,
        ):
            with patch.object(worker_runner, "load_factory") as factory_loader:
                with self.assertRaises(RuntimeConfigurationError):
                    worker_runner.main()
        factory_loader.assert_not_called()

    async def test_worker_resources_close_when_batch_is_cancelled(self):
        entered = asyncio.Event()
        never_finish = asyncio.Event()

        class FakeWorker:
            async def run_once(self, **_):
                entered.set()
                await never_finish.wait()

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            async def close(self):
                await asyncio.sleep(0)
                self.closed = True

        runtime = Managed()
        task = asyncio.create_task(
            run_worker_loop(
                runtime, asyncio.Event(), worker_id="worker-test",
                batch_size=1, poll_seconds=0.1,
            )
        )
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(runtime.closed)

    async def test_worker_close_failure_does_not_mask_batch_failure(self):
        class FakeWorker:
            async def run_once(self, **_):
                raise ValueError("primary batch failure")

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()

            async def close(self):
                raise RuntimeError("secondary cleanup failure")

        with self.assertLogs("tia.worker", level="ERROR") as captured:
            with self.assertRaisesRegex(ValueError, "primary batch failure"):
                await run_worker_loop(
                    Managed(), asyncio.Event(), worker_id="worker-test",
                    batch_size=1, poll_seconds=0.1,
                )
        self.assertTrue(any("cleanup failed" in line for line in captured.output))

    async def test_worker_close_failure_does_not_mask_cancellation(self):
        entered = asyncio.Event()
        never_finish = asyncio.Event()

        class FakeWorker:
            async def run_once(self, **_):
                entered.set()
                await never_finish.wait()

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()

            async def close(self):
                raise RuntimeError("secondary cleanup failure")

        task = asyncio.create_task(
            run_worker_loop(
                Managed(), asyncio.Event(), worker_id="worker-test",
                batch_size=1, poll_seconds=0.1,
            )
        )
        await entered.wait()
        task.cancel()
        with self.assertLogs("tia.worker", level="ERROR") as captured:
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertTrue(any("cleanup failed" in line for line in captured.output))

    async def test_worker_close_failure_is_visible_when_no_primary_error_exists(self):
        stop = asyncio.Event()

        class FakeWorker:
            async def run_once(self, **_):
                stop.set()
                return SimpleNamespace(claimed=0, succeeded=0, retried=0, dead_lettered=0)

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()

            async def close(self):
                raise RuntimeError("cleanup-only failure")

        with self.assertRaisesRegex(RuntimeError, "cleanup-only failure"):
            await run_worker_loop(
                Managed(), stop, worker_id="worker-test",
                batch_size=1, poll_seconds=0.1,
            )

    async def test_worker_resources_close_when_batch_fails(self):
        class FakeWorker:
            async def run_once(self, **_):
                raise RuntimeError("synthetic")

        class Managed:
            def __init__(self):
                self.worker = FakeWorker()
                self.closed = False

            def close(self):
                self.closed = True

        runtime = Managed()
        with self.assertRaises(RuntimeError):
            await run_worker_loop(
                runtime, asyncio.Event(), worker_id="worker-test", batch_size=1, poll_seconds=0.1,
            )
        self.assertTrue(runtime.closed)
