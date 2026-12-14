"""Google Gemini Interactions API adapter behind the TIA provider-neutral boundary.

The adapter is credential-free at construction time. An API key is supplied
per invocation as Foundation JIT SecretMaterial and is never retained.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import time
from email.utils import parsedate_to_datetime
from typing import Mapping, Protocol

from group_foundation.secrets import SecretMaterial

from .model_pool import ModelRateLimitError
from .model_runtime import (
    ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding,
    ModelRequest,
    ModelResponse,
)


GEMINI_PROVIDER_ID = "google"
GEMINI_INTERACTIONS_API_SURFACE = "gemini.interactions.create"
GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_FREE_MODEL_IDS = ("gemini-3.5-flash-lite",)


class GeminiAdapterError(RuntimeError):
    """Base class for normalized Gemini adapter failures."""


class GeminiTargetRejected(GeminiAdapterError):
    pass


class GeminiAccessDenied(GeminiAdapterError):
    """Provider/project/API-key access is denied (HTTP 401/403)."""


class GeminiBillingRequired(GeminiAdapterError):
    pass


class GeminiQuotaExhausted(GeminiAdapterError):
    pass


class GeminiModelUnavailable(GeminiAdapterError):
    pass


class GeminiInvalidRequest(GeminiAdapterError):
    pass


class GeminiProviderUnavailable(GeminiAdapterError):
    """Provider server-side failure; invocation outcome may be uncertain."""


class GeminiTransportOutcomeUnknown(GeminiAdapterError):
    """Transport failed after invocation entry; provider execution is unknown."""


class GeminiMalformedResponse(GeminiAdapterError):
    pass


class GeminiHttpResponse(Protocol):
    status_code: int
    headers: Mapping[str, str]

    def json(self) -> object: ...


class GeminiHttpTransport(Protocol):
    async def post(
        self, url: str, *, headers: Mapping[str, str],
        json: Mapping[str, object], timeout: float,
    ) -> GeminiHttpResponse: ...

    async def aclose(self) -> None: ...


class HttpxGeminiTransport:
    """Optional httpx transport. The composition owner controls its lifecycle."""

    def __init__(self, client=None) -> None:
        try:
            import httpx
        except ImportError as exc:
            raise RuntimeError(
                "Install the optional 'gemini' dependency group to use HttpxGeminiTransport"
            ) from exc
        self._client = client or httpx.AsyncClient()

    async def post(self, url, *, headers, json, timeout):
        return await self._client.post(url, headers=dict(headers), json=dict(json), timeout=timeout)

    async def aclose(self) -> None:
        close = getattr(self._client, "aclose", None)
        if callable(close):
            await close()


def _object(value: object) -> Mapping[str, object] | None:
    return value if isinstance(value, dict) else None


def _retry_after(headers: Mapping[str, str], error: Mapping[str, object]) -> float | None:
    for key, value in headers.items():
        if key.lower() == "retry-after" and isinstance(value, str):
            try:
                return max(0.0, float(value))
            except ValueError:
                try:
                    parsed = parsedate_to_datetime(value)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                    return max(0.0, (parsed - datetime.now(timezone.utc)).total_seconds())
                except (TypeError, ValueError, OverflowError):
                    pass
    details = error.get("details")
    if isinstance(details, list):
        for item in details:
            detail = _object(item)
            if detail and detail.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
                delay = detail.get("retryDelay")
                if isinstance(delay, str) and delay.endswith("s"):
                    try:
                        return max(0.0, float(delay[:-1]))
                    except ValueError:
                        pass
    return None


def _raise_provider_error(status: int, body: object, headers: Mapping[str, str]) -> None:
    root = _object(body) or {}
    error = _object(root.get("error")) or {}
    message = error.get("message")
    provider_status = error.get("status")
    searchable = " ".join((str(message or ""), str(provider_status or ""))).lower()
    if status in (401, 403):
        raise GeminiAccessDenied("Gemini rejected API/project access")
    if status == 402:
        raise GeminiBillingRequired("Gemini reported a payment or billing restriction")
    if status == 429:
        delay = _retry_after(headers, error)
        rate_terms = ("per minute", "requests_per_minute", "tokens_per_minute", "rate limit", "too many requests")
        if delay is not None or any(term in searchable for term in rate_terms):
            raise ModelRateLimitError(
                "Gemini model/project rate limit reached",
                retry_after_seconds=delay,
                confirmed_not_executed=False,
            )
        raise GeminiQuotaExhausted(
            "Gemini returned a quota restriction; automatic retry is disabled pending project quota inspection"
        )
    if status == 404:
        raise GeminiModelUnavailable("Gemini model or Interactions endpoint is unavailable")
    if status == 400:
        raise GeminiInvalidRequest("Gemini rejected the structured interaction request")
    if status in (500, 502, 503, 504):
        raise GeminiProviderUnavailable(
            "Gemini service returned a server-side failure; invocation outcome may require reconciliation"
        )
    raise GeminiAdapterError(f"Gemini request failed with HTTP status {status}")


class GeminiInteractionsAdapter:
    """Secret-aware adapter for the approved Gemini 3.5 Flash-Lite Free target.

    Uses stateless Interactions API requests (store=false). It returns diagnostic
    usage metadata only; it does not create or verify an authenticated billing
    receipt and cannot authorize settlement.
    """

    def __init__(
        self, transport: GeminiHttpTransport, *,
        endpoint: str = GEMINI_INTERACTIONS_URL,
    ) -> None:
        if transport is None or not callable(getattr(transport, "post", None)):
            raise TypeError("an asynchronous Gemini HTTP transport is required")
        if not isinstance(endpoint, str) or not endpoint.startswith("https://"):
            raise ValueError("Gemini Interactions endpoint must be HTTPS")
        self._transport = transport
        self._endpoint = endpoint
        self._attempt_tasks: dict[str, asyncio.Task] = {}
        self._attempt_lock = asyncio.Lock()

    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool:
        return bool(
            isinstance(binding, ModelExecutionTargetBinding)
            and binding.provider_id == GEMINI_PROVIDER_ID
            and binding.model_id in GEMINI_FREE_MODEL_IDS
            and binding.api_surface == GEMINI_INTERACTIONS_API_SURFACE
            and binding.provider_account_id
            and binding.provider_project_id
            and binding.quota_scope_id == binding.provider_project_id
            and binding.secret_reference_id
            and binding.requesting_business_id
            and "structured_output" in binding.capabilities
        )

    @staticmethod
    def _request_payload(request: ModelRequest, model_id: str) -> Mapping[str, object]:
        prompt = {
            "input_contract": request.input_contract,
            "input_payload": dict(request.input_payload),
            "constraints": list(request.constraints),
            "output_contract": request.output_contract,
        }
        return {
            "model": model_id,
            "system_instruction": request.system_instruction,
            "input": json.dumps(prompt, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
            "generation_config": {"max_output_tokens": request.max_output_tokens},
            "response_format": {"type": "text", "mime_type": "application/json"},
            "store": False,
        }

    @staticmethod
    def _extract_response(
        body: object, binding: ModelExecutionTargetBinding, latency_ms: int,
    ) -> ModelResponse:
        root = _object(body)
        if root is None:
            raise GeminiMalformedResponse("Gemini returned a non-object interaction")
        if root.get("status") != "completed":
            raise GeminiMalformedResponse("Gemini interaction did not complete successfully")
        if root.get("model") != binding.model_id:
            raise GeminiMalformedResponse("Gemini response model identity does not match the selected target")
        steps = root.get("steps")
        if not isinstance(steps, list):
            raise GeminiMalformedResponse("Gemini interaction omitted execution steps")
        text_parts: list[str] = []
        for step in steps:
            item = _object(step)
            if item is None:
                raise GeminiMalformedResponse("Gemini interaction step is malformed")
            if item.get("type") == "model_output":
                contents = item.get("content")
                if not isinstance(contents, list):
                    raise GeminiMalformedResponse("Gemini model output has no content list")
                for content in contents:
                    block = _object(content)
                    if block is None or block.get("type") != "text" or not isinstance(block.get("text"), str):
                        raise GeminiMalformedResponse("Gemini returned non-text content outside the output contract")
                    text_parts.append(block["text"])
            elif item.get("type") in {"function_call", "mcp_call", "tool_call"}:
                raise GeminiMalformedResponse("Gemini attempted an undeclared tool call")
        if not text_parts:
            raise GeminiMalformedResponse("Gemini interaction returned no model text")
        try:
            output = json.loads("".join(text_parts))
        except (TypeError, ValueError) as exc:
            raise GeminiMalformedResponse("Gemini structured output is not valid JSON") from exc
        if not isinstance(output, dict):
            raise GeminiMalformedResponse("Gemini structured output must be a JSON object")

        usage = _object(root.get("usage"))
        if usage is None:
            raise GeminiMalformedResponse("Gemini interaction omitted usage metadata")
        input_tokens = usage.get("total_input_tokens")
        output_tokens = usage.get("total_output_tokens")
        for name, value in (("total_input_tokens", input_tokens), ("total_output_tokens", output_tokens)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise GeminiMalformedResponse(f"Gemini interaction has invalid {name}")
        interaction_id = root.get("id")
        metadata: dict[str, object] = {
            "provider_usage": {
                key: value for key, value in usage.items()
                if key in {
                    "total_input_tokens", "total_output_tokens", "total_thought_tokens",
                    "total_cached_tokens", "total_tool_use_tokens", "total_tokens",
                } and isinstance(value, (str, int, float, bool))
            },
            "provider_storage": "disabled",
        }
        if isinstance(interaction_id, str) and interaction_id.strip():
            metadata["provider_request_id"] = interaction_id
        return ModelResponse(
            provider_id=binding.provider_id,
            model_id=binding.model_id,
            finish_reason="stop",
            output_payload=output,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            usage_metadata=metadata,
        )

    async def generate_with_secret(
        self, request: ModelRequest, *, secret_material: SecretMaterial,
    ) -> ModelResponse:
        if not isinstance(request, ModelRequest):
            raise GeminiTargetRejected("a typed ModelRequest is required")
        binding = request.target_binding
        if not isinstance(binding, ModelExecutionTargetBinding) or not await self.assert_target(binding):
            raise GeminiTargetRejected("Gemini execution target is not approved by this adapter")
        if not request.attempt_id:
            raise GeminiTargetRejected("a persisted model attempt ID is required")
        if not isinstance(secret_material, SecretMaterial):
            raise GeminiTargetRejected("Foundation JIT SecretMaterial is required")
        if secret_material.scope_key != f"business:{binding.requesting_business_id}":
            raise GeminiTargetRejected("provider secret is not scoped to the requesting Business")
        try:
            api_key = secret_material.value.decode("ascii")
        except (AttributeError, UnicodeDecodeError) as exc:
            raise GeminiTargetRejected("Foundation provider credential must be non-empty ASCII bytes") from exc
        if not api_key or api_key.strip() != api_key or any(ord(char) < 33 or ord(char) > 126 for char in api_key):
            raise GeminiTargetRejected("Foundation provider credential has an invalid format")
        remaining = (request.deadline_at - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0:
            raise GeminiTransportOutcomeUnknown("model request deadline expired before Gemini transport entry")

        task = asyncio.current_task()
        if task is None:
            raise GeminiAdapterError("Gemini adapter requires an active asyncio task")
        async with self._attempt_lock:
            if request.attempt_id in self._attempt_tasks:
                raise GeminiTargetRejected("Gemini attempt is already active")
            self._attempt_tasks[request.attempt_id] = task
        started = time.perf_counter()
        try:
            try:
                response = await self._transport.post(
                    self._endpoint,
                    headers={"content-type": "application/json", "x-goog-api-key": api_key},
                    json=self._request_payload(request, binding.model_id),
                    timeout=remaining,
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                raise GeminiTransportOutcomeUnknown(
                    "Gemini transport failed after invocation entry; outcome is unknown"
                ) from exc
            latency_ms = max(0, int((time.perf_counter() - started) * 1000))
            try:
                body = response.json()
            except Exception as exc:
                raise GeminiMalformedResponse("Gemini returned a non-JSON interaction response") from exc
            if not isinstance(response.status_code, int):
                raise GeminiMalformedResponse("Gemini transport returned an invalid HTTP status")
            if response.status_code < 200 or response.status_code >= 300:
                _raise_provider_error(response.status_code, body, response.headers)
            return self._extract_response(body, binding, latency_ms)
        finally:
            async with self._attempt_lock:
                if self._attempt_tasks.get(request.attempt_id) is task:
                    self._attempt_tasks.pop(request.attempt_id, None)

    async def cancel(self, attempt_id: str) -> ModelCancellationAcknowledgement:
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            return ModelCancellationAcknowledgement(False, False)
        async with self._attempt_lock:
            task = self._attempt_tasks.get(attempt_id)
            if task is None or task.done():
                return ModelCancellationAcknowledgement(False, False)
            task.cancel()
            # Local cancellation cannot prove Google did not execute the call.
            return ModelCancellationAcknowledgement(True, False)

    async def aclose(self) -> None:
        close = getattr(self._transport, "aclose", None)
        if callable(close):
            await close()
