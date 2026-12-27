"""Disabled-by-default Exa Search Lite adapter for public-only TIA discovery.

The adapter performs no page fetches: Exa Lite serves indexed/cached content.
It returns leads only. Exact PUBLIC disclosure approval and Group usage
reservation/verification remain mandatory in GovernedResearchSearchRuntime.
"""
from __future__ import annotations

# This module never registers, enables, or provisions the provider; deployment must do so explicitly.

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import math
import ssl
import time
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, HTTPSHandler, ProxyHandler

from ai_group_platform.provider_execution import ProviderUsageReceipt
from group_operating_systems.research.search_disclosure import search_request_payload_sha256
from group_operating_systems.research.search_provider import (
    SearchLead, SearchProviderFailure, SearchRequest, SearchResponse,
    validate_search_response,
)
from .search_provider_runtime import SearchProviderInvocation, SearchUsageProfile


EXA_PROVIDER_ID = "exa"
EXA_PROVIDER_VERSION = "exa-search-lite-v1"
EXA_SERVICE_ID = "exa.search"
EXA_SEARCH_ENDPOINT = "https://api.exa.ai/search"
EXA_LITE_MAX_RESULTS = 10
EXA_MAX_QUERIES_PER_INVOCATION = 25
EXA_LITE_COST_PER_1000_REQUESTS = Decimal("4")
EXA_LITE_MAX_COST_PER_REQUEST = EXA_LITE_COST_PER_1000_REQUESTS / Decimal("1000")
MAX_RESPONSE_BYTES = 2_000_000


class ExaProviderNotEnabled(RuntimeError):
    """The provider adapter is intentionally disabled until deployment approval."""


class ExaSearchOutcomeUnknown(RuntimeError):
    """A request may have reached Exa but no trustworthy usage response was obtained."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True, slots=True)
class ExaHTTPResponse:
    status_code: int
    headers: tuple[tuple[str, str], ...]
    body: bytes
    tls_verified: bool

    def __post_init__(self) -> None:
        if isinstance(self.status_code, bool) or not isinstance(self.status_code, int) or not 100 <= self.status_code <= 599:
            raise ValueError("Exa HTTP status code is invalid")
        if not isinstance(self.body, bytes) or len(self.body) > MAX_RESPONSE_BYTES:
            raise ValueError("Exa response body is invalid or exceeds the bound")
        if not isinstance(self.tls_verified, bool):
            raise ValueError("TLS verification status must be boolean")


class ExaHTTPSearchHTTPClient:
    """Standard-library HTTPS transport with certificate verification and no redirects."""

    def post(self, *, url: str, headers: dict[str, str], body: bytes, timeout: float) -> ExaHTTPResponse:
        if url != EXA_SEARCH_ENDPOINT:
            raise ValueError("Exa transport only permits the pinned Search endpoint")
        if not isinstance(body, bytes) or len(body) > 32_768:
            raise ValueError("Exa request body exceeds the bound")
        request = Request(url, data=body, headers=headers, method="POST")
        opener = build_opener(
            ProxyHandler({}),
            _NoRedirect(),
            HTTPSHandler(context=ssl.create_default_context()),
        )
        try:
            response = opener.open(request, timeout=timeout)
        except HTTPError as exc:
            payload = exc.read(MAX_RESPONSE_BYTES + 1)
            return ExaHTTPResponse(
                status_code=exc.code,
                headers=tuple((str(k), str(v)) for k, v in exc.headers.items()),
                body=payload,
                tls_verified=True,
            )
        except URLError as exc:
            raise ExaSearchOutcomeUnknown("Exa HTTPS outcome is unknown") from exc
        with response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            return ExaHTTPResponse(
                status_code=response.status,
                headers=tuple((str(k), str(v)) for k, v in response.headers.items()),
                body=payload,
                tls_verified=True,
            )


@dataclass(frozen=True, slots=True)
class ExaQueryUsageEvidence:
    query_id: str
    request_body: bytes
    request_body_sha256: str
    status_code: int
    response_body: bytes
    response_body_sha256: str
    tls_verified: bool

    def __post_init__(self) -> None:
        if not isinstance(self.query_id, str) or not self.query_id.strip():
            raise ValueError("Exa query evidence requires query_id")
        for name in ("request_body", "response_body"):
            if not isinstance(getattr(self, name), bytes):
                raise TypeError(f"{name} must be bytes")
        if sha256(self.request_body).hexdigest() != self.request_body_sha256:
            raise ValueError("Exa request body digest mismatch")
        if sha256(self.response_body).hexdigest() != self.response_body_sha256:
            raise ValueError("Exa response body digest mismatch")
        if not isinstance(self.tls_verified, bool):
            raise ValueError("TLS verification status must be boolean")


@dataclass(frozen=True, slots=True)
class ExaUsageEvidence:
    provider_id: str
    provider_version: str
    service_id: str
    attempt_id: str
    request_id: str
    plan_digest: str
    request_payload_sha256: str
    attempted_query_ids: tuple[str, ...]
    responses: tuple[ExaQueryUsageEvidence, ...]

    def __post_init__(self) -> None:
        for name in (
            "provider_id", "provider_version", "service_id", "attempt_id",
            "request_id", "plan_digest", "request_payload_sha256",
        ):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"Exa usage evidence requires {name}")
        if not isinstance(self.attempted_query_ids, tuple) or not isinstance(self.responses, tuple):
            raise TypeError("Exa usage evidence collections must be immutable tuples")
        if len(self.attempted_query_ids) != len(set(self.attempted_query_ids)):
            raise ValueError("Exa attempted query IDs must be unique")
        if any(not isinstance(item, ExaQueryUsageEvidence) for item in self.responses):
            raise TypeError("Exa responses must be ExaQueryUsageEvidence")
        if tuple(item.query_id for item in self.responses) != self.attempted_query_ids:
            raise ValueError("Exa response evidence must align exactly with attempted query IDs")


class ExaSearchProviderAdapter:
    """One Exa Lite request per planned query; disabled unless explicitly activated."""

    provider_id = EXA_PROVIDER_ID
    provider_version = EXA_PROVIDER_VERSION
    service_id = EXA_SERVICE_ID

    def __init__(
        self, *, api_key_provider: Callable[[], str],
        http_client=None, enabled: bool = False,
        max_queries_per_invocation: int = EXA_MAX_QUERIES_PER_INVOCATION,
        max_results_per_query: int = EXA_LITE_MAX_RESULTS,
        requests_per_second: float = 5.0,
        timeout_seconds: float = 15.0,
        clock: Callable[[], datetime] | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not callable(api_key_provider):
            raise TypeError("Exa API key must be supplied by an injected secret provider")
        if http_client is not None and not callable(getattr(http_client, "post", None)):
            raise TypeError("Exa HTTP client must expose post")
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be boolean")
        if isinstance(max_queries_per_invocation, bool) or not isinstance(max_queries_per_invocation, int) or not 1 <= max_queries_per_invocation <= EXA_MAX_QUERIES_PER_INVOCATION:
            raise ValueError("max_queries_per_invocation must be between 1 and 25")
        if max_results_per_query != EXA_LITE_MAX_RESULTS:
            raise ValueError("Exa Lite adapter uses a fixed 10-result ceiling to preserve its cost bound")
        if isinstance(requests_per_second, bool) or not isinstance(requests_per_second, (int, float)) or not math.isfinite(requests_per_second) or not 0 < requests_per_second <= 10:
            raise ValueError("Exa Starter rate must be greater than 0 and at most 10 QPS")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 1 <= timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        self._api_key_provider = api_key_provider
        self._http = http_client or ExaHTTPSearchHTTPClient()
        self._enabled = enabled
        self._max_queries = max_queries_per_invocation
        self._max_results = max_results_per_query
        self._interval = 1.0 / float(requests_per_second)
        self._timeout = float(timeout_seconds)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._monotonic = monotonic
        self._sleep = sleeper

    def validate_usage_profile(self, profile: SearchUsageProfile, *, query_count: int) -> None:
        """Fail before reservation if the profile cannot cover every permitted Lite call."""
        if not self._enabled:
            raise ExaProviderNotEnabled("Exa Search adapter is disabled pending Owner provider activation")
        if not isinstance(profile, SearchUsageProfile):
            raise TypeError("Exa requires a typed SearchUsageProfile")
        required_queries = min(query_count, self._max_queries)
        reserved_units, reserved_cost = profile.reservation_for(query_count)
        if (
            profile.service_id != self.service_id
            or profile.currency != "USD"
            or reserved_units < required_queries
            or reserved_cost < EXA_LITE_MAX_COST_PER_REQUEST * required_queries
        ):
            raise ValueError("SearchUsageProfile under-reserves Exa Lite units, cost, service or currency")
        api_key = self._api_key_provider()
        if not isinstance(api_key, str) or not api_key.strip() or api_key != api_key.strip():
            raise ValueError("Exa API key secret is absent or malformed")

    def search(self, request: SearchRequest) -> SearchResponse:
        raise RuntimeError("Exa Search must run through Group's governed search_with_usage path")

    def search_with_usage(self, request: SearchRequest, *, attempt_id: str) -> SearchProviderInvocation:
        if not self._enabled:
            raise ExaProviderNotEnabled("Exa Search adapter is disabled pending Owner provider activation")
        if not isinstance(request, SearchRequest):
            raise TypeError("typed Group SearchRequest is required")
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            raise ValueError("Group usage attempt_id is required")
        api_key = self._api_key_provider()
        if not isinstance(api_key, str) or not api_key.strip() or api_key != api_key.strip():
            raise ValueError("Exa API key secret is absent or malformed")

        request_digest = search_request_payload_sha256(request)
        attempted: list[str] = []
        completed: list[str] = []
        failures: list[SearchProviderFailure] = []
        leads: list[SearchLead] = []
        records: list[ExaQueryUsageEvidence] = []
        last_call: float | None = None
        observed_at = self._utc_now()

        for query in request.queries[:self._max_queries]:
            if len(leads) >= request.total_result_limit:
                break
            now_mono = self._monotonic()
            if last_call is not None:
                wait = self._interval - (now_mono - last_call)
                if wait > 0:
                    self._sleep(wait)
            last_call = self._monotonic()

            body = {
                "query": query.query_text,
                "type": "lite",
                "numResults": min(query.max_results, self._max_results),
                "contents": {"highlights": True},
                "moderation": True,
            }
            if query.country_code is not None:
                body["userLocation"] = query.country_code
            request_body = json.dumps(
                body, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")
            attempted.append(query.query_id)
            try:
                response = self._http.post(
                    url=EXA_SEARCH_ENDPOINT,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    body=request_body, timeout=self._timeout,
                )
            except ExaSearchOutcomeUnknown:
                raise
            except Exception as exc:
                raise ExaSearchOutcomeUnknown("Exa Search request outcome is unknown") from exc
            if not isinstance(response, ExaHTTPResponse):
                raise ExaSearchOutcomeUnknown("Exa HTTP transport returned an untyped response")
            if not response.tls_verified:
                raise ExaSearchOutcomeUnknown("Exa HTTPS certificate verification was not established")
            record = ExaQueryUsageEvidence(
                query_id=query.query_id,
                request_body=request_body,
                request_body_sha256=sha256(request_body).hexdigest(),
                status_code=response.status_code,
                response_body=response.body,
                response_body_sha256=sha256(response.body).hexdigest(),
                tls_verified=response.tls_verified,
            )
            records.append(record)
            if response.status_code >= 500 or 300 <= response.status_code < 400:
                raise ExaSearchOutcomeUnknown("Exa server/redirect outcome requires usage reconciliation")
            try:
                payload = json.loads(response.body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ExaSearchOutcomeUnknown("Exa response body is not valid JSON") from exc
            if not isinstance(payload, dict) or not isinstance(payload.get("requestId"), str) or not payload["requestId"].strip():
                raise ExaSearchOutcomeUnknown("Exa response lacks provider request ID")

            if response.status_code != 200:
                category, retryable = self._failure_for_status(response.status_code)
                failures.append(SearchProviderFailure(
                    query_id=query.query_id, category=category, retryable=retryable,
                ))
                if response.status_code in {401, 402, 403, 429}:
                    break
                continue

            raw_results = payload.get("results")
            if not isinstance(raw_results, list):
                failures.append(SearchProviderFailure(
                    query_id=query.query_id, category="invalid_provider_results", retryable=False,
                ))
                continue
            completed.append(query.query_id)
            for rank, item in enumerate(raw_results, start=1):
                if len(leads) >= request.total_result_limit or rank > min(query.max_results, self._max_results):
                    break
                lead = self._lead(query.query_id, rank, item, observed_at)
                if lead is not None:
                    leads.append(lead)

        completed_at = self._utc_now()
        response = SearchResponse(
            provider_id=self.provider_id,
            provider_version=self.provider_version,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest,
            completed_at=completed_at,
            results=tuple(leads),
            failures=tuple(failures),
            attempted_query_ids=tuple(attempted),
            completed_query_ids=tuple(completed),
            incomplete_query_ids=(),
            usage_units=sum(1 for record in records if record.status_code == 200),
            partial=(len(attempted) != len(request.queries) or bool(failures)),
        )
        evidence = ExaUsageEvidence(
            provider_id=self.provider_id, provider_version=self.provider_version,
            service_id=self.service_id, attempt_id=attempt_id,
            request_id=request.request_id, plan_digest=request.plan_digest,
            request_payload_sha256=request_digest,
            attempted_query_ids=tuple(attempted), responses=tuple(records),
        )
        return SearchProviderInvocation(response=response, usage_evidence=evidence)

    def _utc_now(self) -> str:
        value = self._clock()
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value):
            raise ValueError("Exa adapter clock must return an aware UTC datetime")
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _failure_for_status(status_code: int) -> tuple[str, bool]:
        if status_code == 400:
            return "provider_request_rejected", False
        if status_code in {401, 403}:
            return "provider_authentication_rejected", False
        if status_code == 402:
            return "provider_credits_exhausted", False
        if status_code == 429:
            return "provider_rate_limited", True
        return "provider_http_error", False

    @staticmethod
    def _lead(query_id: str, rank: int, item: object, observed_at: str) -> SearchLead | None:
        if not isinstance(item, dict):
            return None
        title = item.get("title")
        url = item.get("url")
        highlights = item.get("highlights")
        if not isinstance(title, str) or not title.strip() or not isinstance(url, str) or not url.startswith("https://"):
            return None
        if isinstance(highlights, list):
            snippet = " ".join(value.strip() for value in highlights if isinstance(value, str) and value.strip())
        else:
            snippet = ""
        if not snippet:
            return None
        provider_ref = item.get("id")
        if not isinstance(provider_ref, str) or not provider_ref.strip() or len(provider_ref) > 256:
            provider_ref = "exa-result:" + sha256(url.encode("utf-8")).hexdigest()
        try:
            return SearchLead(
                query_id=query_id, rank=rank, url=url, title=title.strip()[:1024],
                snippet=snippet.strip()[:4096], observed_at=observed_at,
                provider_result_ref=provider_ref,
            )
        except ValueError:
            return None


class ExaSearchUsageEvidenceVerifier:
    """Validate raw Exa HTTPS response bytes and provider-reported cost for one exact request."""

    provider_id = EXA_PROVIDER_ID
    provider_version = EXA_PROVIDER_VERSION
    service_id = EXA_SERVICE_ID

    def verify(
        self, evidence: object, *, provider_id: str, provider_version: str,
        service_id: str, attempt_id: str, request_id: str, plan_digest: str,
        search_request: SearchRequest, search_response: SearchResponse,
        payload_sha256: str,
    ) -> ProviderUsageReceipt:
        if not isinstance(evidence, ExaUsageEvidence):
            raise TypeError("typed ExaUsageEvidence is required")
        if (
            evidence.provider_id != provider_id or provider_id != self.provider_id
            or evidence.provider_version != provider_version or provider_version != self.provider_version
            or evidence.service_id != service_id or service_id != self.service_id
            or evidence.attempt_id != attempt_id or evidence.request_id != request_id
            or evidence.plan_digest != plan_digest
            or evidence.request_payload_sha256 != payload_sha256
            or not isinstance(search_request, SearchRequest)
            or not isinstance(search_response, SearchResponse)
            or search_request_payload_sha256(search_request) != payload_sha256
            or search_request.request_id != request_id or search_request.plan_digest != plan_digest
        ):
            raise ValueError("Exa usage evidence is not bound to the exact governed SearchRequest")
        validate_search_response(search_request, search_response)
        if search_response.attempted_query_ids != evidence.attempted_query_ids:
            raise ValueError("Exa usage evidence attempted queries differ from normalized SearchResponse")
        by_id = {query.query_id: query for query in search_request.queries}
        if not evidence.responses or len(evidence.responses) != len(evidence.attempted_query_ids):
            raise ValueError("Exa usage evidence must cover each attempted query")
        expected_attempted_prefix = tuple(
            query.query_id for query in search_request.queries[:len(evidence.attempted_query_ids)]
        )
        if (
            any(query_id not in by_id for query_id in evidence.attempted_query_ids)
            or evidence.attempted_query_ids != expected_attempted_prefix
        ):
            raise ValueError("Exa usage evidence does not follow the planned query order")

        request_ids: list[str] = []
        units = 0
        actual_cost = Decimal("0")
        completed_ids: set[str] = set()
        failed_ids: set[str] = set()
        response_payloads: dict[str, dict] = {}
        expected_failures: dict[str, str] = {}
        for record in evidence.responses:
            query = by_id[record.query_id]
            if not record.tls_verified:
                raise ValueError("Exa response did not pass TLS certificate verification")
            if sha256(record.request_body).hexdigest() != record.request_body_sha256:
                raise ValueError("Exa request body digest mismatch")
            if sha256(record.response_body).hexdigest() != record.response_body_sha256:
                raise ValueError("Exa response body digest mismatch")
            request_body = json.loads(record.request_body.decode("utf-8"))
            expected_request_keys = {"query", "type", "numResults", "contents", "moderation"}
            if query.country_code is not None:
                expected_request_keys.add("userLocation")
            if (
                set(request_body) != expected_request_keys
                or request_body.get("query") != query.query_text
                or request_body.get("type") != "lite"
                or request_body.get("numResults") != min(query.max_results, EXA_LITE_MAX_RESULTS)
                or request_body.get("contents") != {"highlights": True}
                or request_body.get("moderation") is not True
                or request_body.get("userLocation") != query.country_code
            ):
                raise ValueError("Exa outbound request does not match the approved SearchQuery projection")
            response_body = json.loads(record.response_body.decode("utf-8"))
            if not isinstance(response_body, dict):
                raise ValueError("Exa response evidence must contain a JSON object")
            response_payloads[record.query_id] = response_body
            provider_request_id = response_body.get("requestId")
            if not isinstance(provider_request_id, str) or not provider_request_id.strip():
                raise ValueError("Exa response is missing its provider request ID")
            request_ids.append(provider_request_id)
            if record.status_code == 200:
                cost_data = response_body.get("costDollars")
                if not isinstance(cost_data, dict):
                    raise ValueError("Exa successful response is missing provider cost evidence")
                try:
                    cost = Decimal(str(cost_data.get("total")))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise ValueError("Exa provider cost evidence is not a valid decimal") from exc
                if not cost.is_finite() or cost < 0 or cost > EXA_LITE_MAX_COST_PER_REQUEST:
                    raise ValueError("Exa Lite cost exceeds the exact bounded 10-result price")
                actual_cost += cost
                units += 1
                if isinstance(response_body.get("results"), list):
                    completed_ids.add(record.query_id)
                else:
                    failed_ids.add(record.query_id)
                    expected_failures[record.query_id] = "invalid_provider_results"
            elif record.status_code in {400, 401, 402, 403, 429}:
                cost_data = response_body.get("costDollars")
                if isinstance(cost_data, dict):
                    try:
                        error_cost = Decimal(str(cost_data.get("total", "0")))
                    except (InvalidOperation, TypeError, ValueError) as exc:
                        raise ValueError("Exa error cost evidence is invalid") from exc
                    if not error_cost.is_finite() or error_cost != 0:
                        raise ValueError("Exa error response unexpectedly reports billable cost")
                failed_ids.add(record.query_id)
                expected_failures[record.query_id] = ExaSearchProviderAdapter._failure_for_status(record.status_code)[0]
            else:
                raise ValueError("Exa response status is not a definitive billable/non-billable outcome")

        if tuple(record.query_id for record in evidence.responses) != evidence.attempted_query_ids:
            raise ValueError("Exa usage response ordering does not match attempted query ordering")
        if (
            completed_ids != set(search_response.completed_query_ids)
            or failed_ids != {failure.query_id for failure in search_response.failures}
            or expected_failures != {failure.query_id: failure.category for failure in search_response.failures}
            or search_response.usage_units != units
            or any(lead.query_id not in completed_ids for lead in search_response.results)
        ):
            raise ValueError("Exa provider usage evidence differs from normalized SearchResponse outcomes")
        for lead in search_response.results:
            raw_results = response_payloads[lead.query_id].get("results")
            if not isinstance(raw_results, list) or not 1 <= lead.rank <= len(raw_results):
                raise ValueError("Exa SearchLead rank is not backed by provider response evidence")
            expected_lead = ExaSearchProviderAdapter._lead(
                lead.query_id, lead.rank, raw_results[lead.rank - 1], lead.observed_at,
            )
            if expected_lead != lead:
                raise ValueError("Exa SearchLead fields differ from raw provider response evidence")
        if len(request_ids) != len(set(request_ids)):
            raise ValueError("Exa provider request IDs must be unique within one attempt")
        aggregate = sha256("|".join(request_ids).encode("utf-8")).hexdigest()
        evidence_digest = sha256(
            json.dumps({
                "provider_id": provider_id, "provider_version": provider_version,
                "service_id": service_id, "attempt_id": attempt_id,
                "request_id": request_id, "plan_digest": plan_digest,
                "payload_sha256": payload_sha256,
                "responses": [{
                    "query_id": item.query_id, "request_id": request_ids[index],
                    "status_code": item.status_code,
                    "request_body_sha256": item.request_body_sha256,
                    "response_body_sha256": item.response_body_sha256,
                } for index, item in enumerate(evidence.responses)],
            }, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return ProviderUsageReceipt(
            provider_id=provider_id, service_id=service_id, attempt_id=attempt_id,
            provider_request_id="exa-batch:" + aggregate,
            units=units, actual_cost=actual_cost, currency="USD",
            provider_receipt_ref="exa-usage-evidence:sha256:" + evidence_digest,
        )


def exa_lite_search_usage_profile(*, policy_id: str) -> SearchUsageProfile:
    """Free Starter credit usage profile: one Lite request per query, 10 results max."""
    return SearchUsageProfile(
        policy_id=policy_id, service_id=EXA_SERVICE_ID,
        reserved_units=0, reserved_cost=Decimal("0"), currency="USD",
        reserved_units_per_query=1,
        reserved_cost_per_query=EXA_LITE_MAX_COST_PER_REQUEST,
        max_queries_per_reservation=EXA_MAX_QUERIES_PER_INVOCATION,
    )
