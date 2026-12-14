"""Google Gemini GenerateContent adapter behind the TIA provider-neutral boundary.

The adapter is intentionally credential-free at construction time. A Google API
key is supplied per invocation as Foundation JIT SecretMaterial and is never
stored on the adapter, request, task, or response.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import time
from email.utils import parsedate_to_datetime
from typing import Mapping, Protocol
from urllib.parse import quote

from group_foundation.secrets import SecretMaterial

from .execution import AgentExecutionContext
from .model_pool import ModelRateLimitError
from .model_runtime import (
    ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding,
    ModelRequest,
    ModelResponse,
)


GEMINI_PROVIDER_ID = "google"
GEMINI_GENERATE_CONTENT_API_SURFACE = "gemini.generateContent"
GEMINI_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
GEMINI_FREE_MODEL_IDS = ("gemini-3.5-flash-lite",)


class GeminiAdapterError(RuntimeError):
    """Base class for normalized Gemini adapter failures."""


class GeminiTargetRejected(GeminiAdapterError):
    pass


class GeminiAccessDenied(GeminiAdapterError):
    """Provider/project/API-key access is denied (HTTP 401/403)."""


class GeminiBillingRequired(GeminiAdapterError):
    """The provider requires payment or reports a spend/billing restriction."""


class GeminiQuotaExhausted(GeminiAdapterError):
    """A non-transient or ambiguous quota/eligibility restriction needs review."""


class GeminiModelUnavailable(GeminiAdapterError):
    pass


class GeminiInvalidRequest(GeminiAdapterError):
    pass


class GeminiProviderUnavailable(GeminiAdapterError):
    """The provider returned a server-side failure; execution may be uncertain."""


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
    """Optional httpx transport. The caller owns and must close its lifecycle."""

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


def _json_object(value: object) -> Mapping[str, object] | None:
    return value if isinstance(value, dict) else None


def _retry_after_seconds(headers: Mapping[str, str], error: Mapping[str, object]) -> float | None:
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
            detail = _json_object(item)
            if detail and detail.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
                delay = detail.get("retryDelay")
                if isinstance(delay, str) and delay.endswith("s"):
                    try:
                        return max(0.0, float(delay[:-1]))
                    except ValueError:
                        pass
    return None


def _raise_provider_error(status: int, body: object, headers: Mapping[str, str]) -> None:
    root = _json_object(body) or {}
    error = _json_object(root.get("error")) or {}
    provider_status = error.get("status")
    message = error.get("message")
    details = error.get("details")
    searchable = " ".join(
        [str(provider_status or ""), str(message or ""),
         json.dumps(details, ensure_ascii=True) if details is not None else ""]
    ).lower()

    if status in (401, 403):
        raise GeminiAccessDenied("Gemini rejected API/project access")
    if status == 402:
        raise GeminiBillingRequired("Gemini reported a payment or billing restriction")
    if status == 429:
        retry_after = _retry_after_seconds(headers, error)
        transient_terms = (
            "per minute", "requests_per_minute", "tokens_per_minute",
            "rate limit", "too many requests", "retryinfo",
        )
        permanent_terms = (
            "per day", "requests_per_day", "daily quota", "quota exhausted",
            "quota limit: 0", "project quota tier unavailable",
        )
        if retry_after is not None or any(term in searchable for term in transient_terms):
            raise ModelRateLimitError(
                "Gemini model/project rate limit reached",
                retry_after_seconds=retry_after,
                confirmed_not_executed=False,
            )
        if any(term in searchable for term in permanent_terms) or "quota" in searchable:
            raise GeminiQuotaExhausted(
                "Gemini quota or project eligibility is exhausted; inspect the project quota before resuming"
            )
        raise GeminiQuotaExhausted(
            "Gemini returned an unclassified 429; automatic retry is disabled pending quota inspection"
        )
    if status == 404:
        raise GeminiModelUnavailable("Gemini model or GenerateContent endpoint is unavailable")
    if status == 400:
        raise GeminiInvalidRequest("Gemini rejected the structured generation request")
    if status in (500, 502, 503, 504):
        raise GeminiProviderUnavailable(
            "Gemini service returned a server-side failure; invocation outcome may require reconciliation"
        )
    raise GeminiAdapterError(f"Gemini request failed with HTTP status {status}")


class GeminiGenerateContentAdapter:
    """Secret-aware adapter for the approved Gemini 3.5 Flash-Lite target.

    It implements the existing ModelAdapter contract through
    FoundationJITModelAdapter. It does not verify provider billing receipts and
    therefore returns diagnostic token metadata only.
    """

    def __init__(
        self, transport: GeminiHttpTransport, *,
        api_root: str = GEMINI_API_ROOT,
    ) -> None:
        if transport is None or not callable(getattr(transport, "post", None)):
            raise TypeError("an asynchronous Gemini HTTP transport is required")
        if not isinstance(api_root, str) or not api_root.startswith("https://"):
            raise ValueError("Gemini API root must be an HTTPS URL")
        self._transport = transport
        self._api_root = api_root.rstrip("/")
        self._attempt_tasks: dict[str, asyncio.Task] = {}
        self._attempt_lock = asyncio.Lock()

    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool:
        return bool(
            isinstance(binding, ModelExecutionTargetBinding)
            and binding.provider_id == GEMINI_PROVIDER_ID
            and binding.model_id in GEMINI_FREE_MODEL_IDS
            and binding.api_surface == GEMINI_GENERATE_CONTENT_API_SURFACE
            and binding.provider_account_id
            and binding.provider_project_id
            and binding.quota_scope_id == binding.provider_project_id
            and binding.secret_reference_id
            and binding.requesting_business_id
            and "structured_output" in binding.capabilities
        )

    @staticmethod
    def _request_payload(request: ModelRequest) -> Mapping[str, object]:
        user_input = {
            "input_contract": request.input_contract,
            "input_payload": dict(request.input_payload),
            "constraints": list(request.constraints),
            "output_contract": request.output_contract,
        }
        return {
            "systemInstruction": {"parts": [{"text": request.system_instruction}]},
            "contents": [{
                "role": "user",
                "parts": [{
                    "text": json.dumps(
                        user_input, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
                    )
                }],
            }],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": request.max_output_tokens,
            },
        }

    @staticmethod
    def _extract_response(
        body: object, binding: ModelExecutionTargetBinding, latency_ms: int,
    ) -> ModelResponse:
        root = _json_object(body)
        if root is None:
            raise GeminiMalformedResponse("Gemini returned a non-object response")
        candidates = root.get("candidates")
        if not isinstance(candidates, list) or len(candidates) != 1:
            raise GeminiMalformedResponse("Gemini must return exactly one structured candidate")
        candidate = _json_object(candidates[0])
        if candidate is None:
            raise GeminiMalformedResponse("Gemini candidate is malformed")
        finish = candidate.get("finishReason")
        if not isinstance(finish, str) or not finish:
            raise GeminiMalformedResponse("Gemini response has no finish reason")
        finish_map = {
            "STOP": "stop",
            "MAX_TOKENS": "max_tokens",
            "SAFETY": "safety",
            "RECITATION": "recitation",
            "OTHER": "other",
        }
        finish_reason = finish_map.get(finish, finish.lower())

        content = _json_object(candidate.get("content"))
        parts = content.get("parts") if content else None
        if not isinstance(parts, list):
            raise GeminiMalformedResponse("Gemini response has no content parts")
        text_parts = []
        for part in parts:
            item = _json_object(part)
            if item is None or not isinstance(item.get("text"), str):
                raise GeminiMalformedResponse("Gemini returned a non-text part outside the structured-output contract")
            text_parts.append(item["text"])
        if not text_parts:
            raise GeminiMalformedResponse("Gemini returned empty structured output")
        try:
            output = json.loads("".join(text_parts))
        except (TypeError, ValueError) as exc:
            raise GeminiMalformedResponse("Gemini structured output is not valid JSON") from exc
        if not isinstance(output, dict):
            raise GeminiMalformedResponse("Gemini structured output must be a JSON object")

        usage = _json_object(root.get("usageMetadata"))
        if usage is None:
            raise GeminiMalformedResponse("Gemini response omitted usageMetadata")
        prompt_tokens = usage.get("promptTokenCount")
        output_tokens = usage.get("candidatesTokenCount")
        for name, value in (("promptTokenCount", prompt_tokens), ("candidatesTokenCount", output_tokens)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise GeminiMalformedResponse(f"Gemini response has invalid {name}")
        response_id = root.get("responseId")
        normalized_usage: dict[str, object] = {
            "provider_usage": {
                key: value for key, value in usage.items()
                if key in {
                    "promptTokenCount", "candidatesTokenCount", "totalTokenCount",
                    "cachedContentTokenCount", "thoughtsTokenCount",
                } and isinstance(value, (str, int, float, bool))
            }
        }
        if isinstance(response_id, str) and response_id.strip():
            normalized_usage["provider_request_id"] = response_id
        return ModelResponse(
            provider_id=binding.provider_id,
            model_id=binding.model_id,
            finish_reason=finish_reason,
            output_payload=output,
            input_tokens=prompt_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            usage_metadata=normalized_usage,
        )

    async def generate_with_secret(
        self, request: ModelRequest, *, secret_material: SecretMaterial,
    ) -> ModelResponse:
        if not isinstance(request, ModelRequest):
            raise GeminiTargetRejected("a typed ModelRequest is required")
        binding = request.target_binding
        if not isinstance(binding, ModelExecutionTargetBinding) or not await self.assert_target(binding):
            raise GeminiTargetRejected("Gemini execution target is not approved by this adapter")
        if not request.attempt_id or request.attempt_id.strip() == "":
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
        url = f"{self._api_root}/{quote(binding.model_id, safe='-')}:generateContent"
        headers = {"content-type": "application/json", "x-goog-api-key": api_key}
        payload = self._request_payload(request)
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
                    url, headers=headers, json=payload, timeout=remaining,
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
                raise GeminiMalformedResponse("Gemini returned a non-JSON response") from exc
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
            # Cancelling the local HTTP coroutine cannot prove that Google did
            # not receive or execute the request. Preserve OUTCOME_UNKNOWN.
            return ModelCancellationAcknowledgement(True, False)

    async def aclose(self) -> None:
        close = getattr(self._transport, "aclose", None)
        if callable(close):
            await close()
