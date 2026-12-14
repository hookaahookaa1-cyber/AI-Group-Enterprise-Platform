import asyncio
import unittest
from datetime import datetime, timedelta, timezone

from tia.agents.model_pool import (
    ModelPoolConfig,
    ModelPoolConfigurationError,
    ModelPoolKey,
    ModelPoolManager,
    ModelPoolUnavailable,
    ModelRateLimitError,
    PooledModelAdapter,
)
from tia.agents.model_runtime import (
    ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding,
    ModelRequest,
    ModelResponse,
)


class FakeAdapter:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = 0
        self.execution_contexts = []

    async def assert_target(self, binding):
        return True

    async def generate(self, request, *, execution_context):
        self.execution_contexts.append(execution_context)
        self.calls += 1
        if self.error is not None:
            raise self.error
        return ModelResponse(
            provider_id=request.target_binding.provider_id,
            model_id=request.target_binding.model_id,
            finish_reason="stop",
            output_payload={"ok": True},
            input_tokens=3,
            output_tokens=2,
            latency_ms=1,
            usage_metadata={"provider_request_id": "request-1"},
        )

    async def cancel(self, attempt_id):
        return ModelCancellationAcknowledgement(True, True)


class ModelPoolManagerTests(unittest.TestCase):
    def setUp(self):
        self.now = [100.0]
        self.lite = ModelPoolKey("google", "gemini-3.5-flash-lite", "google-project-a")
        self.advanced = ModelPoolKey("google", "gemini-3.6-flash", "google-project-a")
        self.manager = ModelPoolManager(
            (
                ModelPoolConfig(self.lite, max_concurrent_requests=1,
                                base_cooldown_seconds=4, max_cooldown_seconds=60),
                ModelPoolConfig(self.advanced, max_concurrent_requests=1,
                                base_cooldown_seconds=8, max_cooldown_seconds=120),
            ),
            monotonic=lambda: self.now[0],
            jitter=lambda maximum: 0.0,
        )

    def test_cooldown_isolated_per_model(self):
        self.manager.record_rate_limit(self.lite, retry_after_seconds=15)
        self.assertFalse(self.manager.is_available(self.lite))
        self.assertTrue(self.manager.is_available(self.advanced))
        self.now[0] += 15
        self.assertTrue(self.manager.is_available(self.lite))

    def test_retry_after_is_honored_and_capped(self):
        delay = self.manager.record_rate_limit(self.lite, retry_after_seconds=10_000)
        self.assertEqual(delay, 60)
        self.assertEqual(self.manager.snapshot(self.lite).cooldown_remaining_seconds, 60)

    def test_missing_retry_after_uses_bounded_exponential_backoff_with_jitter(self):
        self.assertEqual(self.manager.record_rate_limit(self.lite), 4)
        self.now[0] += 4
        self.assertEqual(self.manager.record_rate_limit(self.lite), 8)
        self.now[0] += 8
        self.assertEqual(self.manager.record_rate_limit(self.lite), 16)

    def test_concurrency_limit_is_separate_from_cooldown(self):
        self.manager.acquire(self.lite)
        with self.assertRaisesRegex(ModelPoolUnavailable, "concurrency"):
            self.manager.acquire(self.lite)
        self.assertEqual(self.manager.snapshot(self.lite).in_flight, 1)
        self.manager.release(self.lite)
        self.assertTrue(self.manager.is_available(self.lite))

    def test_success_does_not_clear_a_concurrent_rate_limit_cooldown(self):
        self.manager.acquire(self.lite)
        self.manager.record_rate_limit(self.lite, retry_after_seconds=12)
        self.manager.record_success(self.lite)
        self.assertEqual(self.manager.snapshot(self.lite).cooldown_remaining_seconds, 12)
        self.manager.release(self.lite)

    def test_unknown_pool_fails_closed(self):
        unknown = ModelPoolKey("google", "unknown-model", "google-project-a")
        with self.assertRaisesRegex(Exception, "no explicit pool"):
            self.manager.is_available(unknown)

    def test_provider_retry_after_cools_only_the_wrapped_model(self):
        adapter = FakeAdapter(error=ModelRateLimitError(
            "429 RESOURCE_EXHAUSTED", retry_after_seconds=20,
        ))
        pooled = PooledModelAdapter(adapter, self.manager, self.lite)
        binding = ModelExecutionTargetBinding(
            target_id="lite", provider_id="google", model_id=self.lite.model_id,
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="config-hash", provider_account_id="google-account-a",
            provider_project_id="google-project-a", quota_scope_id="google-project-a",
            api_surface="gemini.generateContent", secret_reference_id="secret://group/tia/google-gemini",
        )
        request = ModelRequest(
            task_id="task-1", role_id="role-1", correlation_id="corr-1",
            system_instruction="Return structured output",
            input_contract="Input", input_payload={"value": "x"}, constraints=(),
            output_contract="Output", max_output_tokens=128,
            deadline_at=datetime.now(timezone.utc) + timedelta(minutes=1),
            target_binding=binding,
        )
        execution_context = object()
        with self.assertRaises(ModelRateLimitError):
            asyncio.run(pooled.generate(request, execution_context=execution_context))
        self.assertIs(adapter.execution_contexts[0], execution_context)
        self.assertEqual(adapter.calls, 1)
        self.assertFalse(self.manager.is_available(self.lite))
        self.assertTrue(self.manager.is_available(self.advanced))
        self.assertEqual(self.manager.snapshot(self.lite).in_flight, 0)

    def test_target_quota_scope_must_match_pool_key(self):
        adapter = FakeAdapter()
        pooled = PooledModelAdapter(adapter, self.manager, self.lite)
        binding = ModelExecutionTargetBinding(
            target_id="lite", provider_id="google", model_id=self.lite.model_id,
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="config-hash", quota_scope_id="different-project",
            api_surface="gemini.generateContent", secret_reference_id="secret://group/tia/google-gemini",
        )
        request = ModelRequest(
            task_id="task-2", role_id="role-1", correlation_id="corr-2",
            system_instruction="Return structured output", input_contract="Input",
            input_payload={"value": "x"}, constraints=(), output_contract="Output",
            max_output_tokens=128, deadline_at=datetime.now(timezone.utc) + timedelta(minutes=1),
            target_binding=binding,
        )
        with self.assertRaisesRegex(ModelPoolConfigurationError, "quota scope"):
            asyncio.run(pooled.generate(request, execution_context=object()))
        self.assertEqual(adapter.calls, 0)

    def test_pool_readiness_callback_tracks_cooldown(self):
        check = self.manager.readiness_check(self.lite)
        self.assertTrue(check())
        self.manager.record_rate_limit(self.lite, retry_after_seconds=5)
        self.assertFalse(check())


if __name__ == "__main__":
    unittest.main()
