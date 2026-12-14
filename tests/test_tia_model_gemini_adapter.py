import asyncio
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.secrets import SecretMaterial, SecretReference
from tia.agents.gemini_model_adapter import (
    GEMINI_FREE_MODEL_IDS,
    GEMINI_INTERACTIONS_API_SURFACE,
    GEMINI_INTERACTIONS_URL,
    GeminiAccessDenied,
    GeminiBillingRequired,
    GeminiInteractionsAdapter,
    GeminiMalformedResponse,
    GeminiModelUnavailable,
    GeminiProviderUnavailable,
    GeminiQuotaExhausted,
    GeminiTargetRejected,
    GeminiTransportOutcomeUnknown,
)
from tia.agents.model_pool import ModelRateLimitError
from tia.agents.model_runtime import ModelExecutionTargetBinding, ModelRequest


class FakeResponse:
    def __init__(self, status_code=200, body=None, headers=None):
        self.status_code = status_code
        self._body = body or {}
        self.headers = headers or {}

    def json(self):
        return self._body


class FakeTransport:
    def __init__(self, response=None, error=None):
        self.response = response or FakeResponse(body={
            "id": "provider-interaction-1",
            "model": GEMINI_FREE_MODEL_IDS[0],
            "status": "completed",
            "steps": [{
                "type": "model_output",
                "content": [{"type": "text", "text": '{"result":"ok"}'}],
            }],
            "usage": {
                "total_input_tokens": 11,
                "total_output_tokens": 4,
                "total_thought_tokens": 2,
                "total_tokens": 17,
            },
        })
        self.error = error
        self.calls = []
        self.closed = False

    async def post(self, url, *, headers, json, timeout):
        self.calls.append({
            "url": url, "headers": dict(headers), "json": dict(json), "timeout": timeout,
        })
        if self.error is not None:
            raise self.error
        return self.response

    async def aclose(self):
        self.closed = True


class BlockingTransport(FakeTransport):
    def __init__(self):
        super().__init__()
        self.entered = asyncio.Event()

    async def post(self, url, *, headers, json, timeout):
        self.calls.append({"url": url, "headers": dict(headers), "json": dict(json), "timeout": timeout})
        self.entered.set()
        await asyncio.Future()


class GeminiInteractionsAdapterTests(unittest.TestCase):
    def setUp(self):
        self.binding = ModelExecutionTargetBinding(
            target_id="gemini-lite",
            provider_id="google",
            model_id=GEMINI_FREE_MODEL_IDS[0],
            contract_version="1.0.0",
            capabilities=("structured_output",),
            configuration_identity="config-fingerprint",
            provider_account_id="google-account-1",
            provider_project_id="google-project-1",
            quota_scope_id="google-project-1-free-pool",
            api_surface=GEMINI_INTERACTIONS_API_SURFACE,
            secret_reference_id="secret://group/tia/google-gemini",
            requesting_business_id="BUSINESS-TIA",
        )
        now = datetime.now(timezone.utc)
        self.request = ModelRequest(
            task_id="task-1",
            role_id="tia.agent.discovery",
            correlation_id="correlation-1",
            system_instruction="Return one JSON object only.",
            input_contract="DiscoveryRequest",
            input_payload={"product": "synthetic sample"},
            constraints=("Use supplied facts only",),
            output_contract="CandidateSet",
            max_output_tokens=512,
            deadline_at=now + timedelta(seconds=20),
            target_binding=self.binding,
            attempt_id="attempt-1",
            idempotency_key="task-idempotency-1",
        )
        self.material = SecretMaterial(
            SecretReference("google-gemini-key", "business:BUSINESS-TIA"),
            "version-1",
            b"synthetic-test-api-key",
            now.isoformat(),
        )

    def test_target_requires_exact_google_model_api_and_quota_binding(self):
        adapter = GeminiInteractionsAdapter(FakeTransport())
        self.assertTrue(asyncio.run(adapter.assert_target(self.binding)))

        wrong_model = ModelExecutionTargetBinding(
            target_id="advanced", provider_id="google", model_id="gemini-3.6-flash",
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="x", provider_account_id="google-account-1",
            provider_project_id="google-project-1", quota_scope_id="google-project-1",
            api_surface=GEMINI_INTERACTIONS_API_SURFACE, secret_reference_id="secret://x",
            requesting_business_id="BUSINESS-TIA",
        )
        self.assertFalse(asyncio.run(adapter.assert_target(wrong_model)))

        wrong_api = ModelExecutionTargetBinding(
            target_id="bad-api", provider_id="google", model_id=GEMINI_FREE_MODEL_IDS[0],
            contract_version="1.0.0", capabilities=("structured_output",),
            configuration_identity="x", provider_account_id="google-account-1",
            provider_project_id="google-project-1", quota_scope_id="google-project-1",
            api_surface="gemini.generateContent", secret_reference_id="secret://x",
            requesting_business_id="BUSINESS-TIA",
        )
        self.assertFalse(asyncio.run(adapter.assert_target(wrong_api)))

    def test_generate_uses_jit_secret_and_stateless_interactions_request(self):
        transport = FakeTransport()
        adapter = GeminiInteractionsAdapter(transport)
        response = asyncio.run(adapter.generate_with_secret(
            self.request, secret_material=self.material,
        ))

        call = transport.calls[0]
        self.assertEqual(GEMINI_INTERACTIONS_URL, call["url"])
        self.assertEqual("synthetic-test-api-key", call["headers"]["x-goog-api-key"])
        self.assertNotIn("synthetic-test-api-key", str(call["json"]))
        self.assertEqual("application/json", call["headers"]["content-type"])
        self.assertEqual(GEMINI_FREE_MODEL_IDS[0], call["json"]["model"])
        self.assertEqual("Return one JSON object only.", call["json"]["system_instruction"])
        self.assertEqual(False, call["json"]["store"])
        self.assertEqual({"type": "text", "mime_type": "application/json"}, call["json"]["response_format"])
        self.assertEqual(512, call["json"]["generation_config"]["max_output_tokens"])
        self.assertEqual("stop", response.finish_reason)
        self.assertEqual({"result": "ok"}, dict(response.output_payload))
        self.assertEqual(11, response.input_tokens)
        self.assertEqual(4, response.output_tokens)
        self.assertEqual("provider-interaction-1", response.usage_metadata["provider_request_id"])
        self.assertEqual("disabled", response.usage_metadata["provider_storage"])
        self.assertIsNone(response.usage_receipt)
        self.assertNotIn("synthetic-test-api-key", repr(adapter))

    def test_wrong_business_secret_fails_before_transport(self):
        transport = FakeTransport()
        adapter = GeminiInteractionsAdapter(transport)
        wrong_scope = SecretMaterial(
            SecretReference("google-gemini-key", "business:BUSINESS-OTHER"),
            "version-1", b"synthetic-test-api-key", datetime.now(timezone.utc).isoformat(),
        )
        with self.assertRaises(GeminiTargetRejected):
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=wrong_scope))
        self.assertEqual([], transport.calls)

    def test_429_rate_limit_is_normalized_with_retry_after(self):
        transport = FakeTransport(response=FakeResponse(
            429,
            {"error": {"status": "RESOURCE_EXHAUSTED", "message": "Requests per minute limit exceeded"}},
            {"Retry-After": "7"},
        ))
        adapter = GeminiInteractionsAdapter(transport)
        with self.assertRaises(ModelRateLimitError) as caught:
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=self.material))
        self.assertEqual(7.0, caught.exception.retry_after_seconds)
        self.assertFalse(caught.exception.confirmed_not_executed)

    def test_429_daily_quota_is_not_treated_as_transient_rate_limit(self):
        transport = FakeTransport(response=FakeResponse(
            429,
            {"error": {"status": "RESOURCE_EXHAUSTED", "message": "Daily quota exhausted"}},
        ))
        adapter = GeminiInteractionsAdapter(transport)
        with self.assertRaises(GeminiQuotaExhausted):
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=self.material))

    def test_403_402_404_and_503_have_distinct_non_retrying_classes(self):
        cases = (
            (401, GeminiAccessDenied),
            (403, GeminiAccessDenied),
            (402, GeminiBillingRequired),
            (404, GeminiModelUnavailable),
            (503, GeminiProviderUnavailable),
        )
        for status, error_type in cases:
            with self.subTest(status=status):
                adapter = GeminiInteractionsAdapter(FakeTransport(
                    response=FakeResponse(status, {"error": {"status": "ERROR"}}),
                ))
                with self.assertRaises(error_type):
                    asyncio.run(adapter.generate_with_secret(
                        self.request, secret_material=self.material,
                    ))

    def test_provider_model_identity_mismatch_is_rejected(self):
        transport = FakeTransport(response=FakeResponse(200, {
            "id": "interaction-wrong-model",
            "model": "gemini-3.6-flash",
            "status": "completed",
            "steps": [{
                "type": "model_output",
                "content": [{"type": "text", "text": '{"result":"ok"}'}],
            }],
            "usage": {"total_input_tokens": 1, "total_output_tokens": 1},
        }))
        adapter = GeminiInteractionsAdapter(transport)
        with self.assertRaisesRegex(GeminiMalformedResponse, "model identity"):
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=self.material))

    def test_malformed_or_missing_usage_metadata_is_rejected_not_invented(self):
        transport = FakeTransport(response=FakeResponse(200, {
            "id": "interaction-2",
            "model": GEMINI_FREE_MODEL_IDS[0],
            "status": "completed",
            "steps": [{
                "type": "model_output",
                "content": [{"type": "text", "text": '{"result":"ok"}'}],
            }],
        }))
        adapter = GeminiInteractionsAdapter(transport)
        with self.assertRaises(GeminiMalformedResponse):
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=self.material))

    def test_transport_failure_is_outcome_unknown_and_secret_is_not_retained(self):
        adapter = GeminiInteractionsAdapter(FakeTransport(error=OSError("connection reset")))
        with self.assertRaises(GeminiTransportOutcomeUnknown):
            asyncio.run(adapter.generate_with_secret(self.request, secret_material=self.material))
        self.assertNotIn("synthetic-test-api-key", repr(adapter))

    def test_cancel_acknowledges_local_cancellation_without_claiming_non_execution(self):
        async def scenario():
            transport = BlockingTransport()
            adapter = GeminiInteractionsAdapter(transport)
            task = asyncio.create_task(adapter.generate_with_secret(
                self.request, secret_material=self.material,
            ))
            await transport.entered.wait()
            acknowledgement = await adapter.cancel("attempt-1")
            self.assertTrue(acknowledgement.cancellation_acknowledged)
            self.assertFalse(acknowledgement.confirmed_not_executed)
            with self.assertRaises(asyncio.CancelledError):
                await task
        asyncio.run(scenario())

    def test_transport_lifecycle_can_be_closed_by_composition_owner(self):
        transport = FakeTransport()
        adapter = GeminiInteractionsAdapter(transport)
        asyncio.run(adapter.aclose())
        self.assertTrue(transport.closed)


if __name__ == "__main__":
    unittest.main()
