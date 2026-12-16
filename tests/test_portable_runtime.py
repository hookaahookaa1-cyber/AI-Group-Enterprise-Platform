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
from ai_group_api.runner import build_configured_app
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

    def test_integer_environment_values_are_bounded(self):
        self.assertEqual(env_int("PORT", "8080", default=1, minimum=1, maximum=65535), 8080)
        with self.assertRaises(RuntimeConfigurationError):
            env_int("PORT", "70000", default=1, minimum=1, maximum=65535)

    def test_float_environment_values_are_bounded(self):
        self.assertEqual(env_float("POLL", "2.5", default=1.0, minimum=0.1, maximum=10.0), 2.5)
        with self.assertRaises(RuntimeConfigurationError):
            env_float("POLL", "nan", default=1.0, minimum=0.1, maximum=10.0)

    def test_json_formatter_redacts_bearer_and_secret_fields(self):
        record = logging.LogRecord(
            "test", logging.INFO, __file__, 1,
            "request Authorization: Bearer abc.def api_key=supersecret",
            (), None,
        )
        rendered = SafeJsonFormatter().format(record)
        self.assertNotIn("abc.def", rendered)
        self.assertNotIn("supersecret", rendered)
        self.assertEqual(json.loads(rendered)["level"], "INFO")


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

    async def test_worker_runtime_must_have_explicit_close(self):
        with self.assertRaises(RuntimeConfigurationError):
            validate_managed_runtime(SimpleNamespace(worker=SimpleNamespace(run_once=lambda **_: None)))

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
