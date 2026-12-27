"""Disabled-by-default You.com Web Search API adapter for public discovery.

Uses snippets only: no extraction, crawl, page fetch, answer synthesis or MCP.
Each query is one metered POST call. Usage headers are provider estimates, not
final invoice charges. Group's governed runtime and exact disclosure remain
mandatory; this module never registers or activates the provider.
"""
from __future__ import annotations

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
)
from .search_provider_runtime import SearchProviderInvocation, SearchUsageProfile

YOU_PROVIDER_ID = "you.com"
YOU_PROVIDER_VERSION = "you-web-search-v1"
YOU_SERVICE_ID = "you.web_search"
YOU_SEARCH_ENDPOINT = "https://ydc-index.io/v1/search"
YOU_MAX_QUERIES_PER_INVOCATION = 25
YOU_MAX_RESULTS_PER_QUERY = 50
YOU_MAX_ESTIMATED_COST_PER_CALL = Decimal("0.005")
MAX_RESPONSE_BYTES = 2_000_000


class YouProviderNotEnabled(RuntimeError):
    """You.com adapter is intentionally disabled until deployment activation."""


class YouSearchOutcomeUnknown(RuntimeError):
    """The request may have reached You.com but usage cannot safely be reconciled."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True, slots=True)
class YouHTTPResponse:
    status_code: int
    headers: tuple[tuple[str, str], ...]
    body: bytes
    tls_verified: bool

    def __post_init__(self) -> None:
        if isinstance(self.status_code, bool) or not isinstance(self.status_code, int) or not 100 <= self.status_code <= 599:
            raise ValueError("You.com HTTP status code is invalid")
        if not isinstance(self.body, bytes) or len(self.body) > MAX_RESPONSE_BYTES:
            raise ValueError("You.com response body is invalid or exceeds the bound")
        if not isinstance(self.tls_verified, bool):
            raise ValueError("TLS verification status must be boolean")


class YouHTTPSearchHTTPClient:
    """Pinned HTTPS transport with TLS verification, no proxy and no redirects."""

    def post(self, *, url: str, headers: dict[str, str], body: bytes, timeout: float) -> YouHTTPResponse:
        if url != YOU_SEARCH_ENDPOINT:
            raise ValueError("You.com transport only permits the pinned Web Search endpoint")
        if not isinstance(body, bytes) or len(body) > 32_768:
            raise ValueError("You.com request body exceeds the bound")
        request = Request(url, data=body, headers=headers, method="POST")
        opener = build_opener(ProxyHandler({}), _NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
        try:
            response = opener.open(request, timeout=timeout)
        except HTTPError as exc:
            payload = exc.read(MAX_RESPONSE_BYTES + 1)
            return YouHTTPResponse(
                status_code=exc.code,
                headers=tuple((str(k), str(v)) for k, v in exc.headers.items()),
                body=payload,
                tls_verified=True,
            )
        except URLError as exc:
            raise YouSearchOutcomeUnknown("You.com HTTPS outcome is unknown") from exc
        with response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            return YouHTTPResponse(
                status_code=response.status,
                headers=tuple((str(k), str(v)) for k, v in response.headers.items()),
                body=payload,
                tls_verified=True,
            )


@dataclass(frozen=True, slots=True)
class YouQueryUsageEvidence:
    query_id: str
    request_body: bytes
    request_body_sha256: str
    status_code: int
    response_body: bytes
    response_body_sha256: str
    usage_header: str | None
    tls_verified: bool

    def __post_init__(self) -> None:
        if not isinstance(self.query_id, str) or not self.query_id.strip():
            raise ValueError("You.com query evidence requires query_id")
        for name in ("request_body", "response_body"):
            if not isinstance(getattr(self, name), bytes):
                raise TypeError(f"{name} must be bytes")
        if sha256(self.request_body).hexdigest() != self.request_body_sha256:
            raise ValueError("You.com request body digest mismatch")
        if sha256(self.response_body).hexdigest() != self.response_body_sha256:
            raise ValueError("You.com response body digest mismatch")
        if self.usage_header is not None and (not isinstance(self.usage_header, str) or len(self.usage_header) > 8192):
            raise ValueError("You.com usage header is invalid")
        if not isinstance(self.tls_verified, bool):
            raise ValueError("TLS verification status must be boolean")


@dataclass(frozen=True, slots=True)
class YouUsageEvidence:
    provider_id: str
    provider_version: str
    service_id: str
    attempt_id: str
    request_id: str
    plan_digest: str
    request_payload_sha256: str
    attempted_query_ids: tuple[str, ...]
    responses: tuple[YouQueryUsageEvidence, ...]

    def __post_init__(self) -> None:
        for name in ("provider_id", "provider_version", "service_id", "attempt_id", "request_id", "plan_digest", "request_payload_sha256"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"You.com usage evidence requires {name}")
        if not isinstance(self.attempted_query_ids, tuple) or not isinstance(self.responses, tuple):
            raise TypeError("You.com evidence collections must be immutable tuples")
        if len(self.attempted_query_ids) != len(set(self.attempted_query_ids)):
            raise ValueError("You.com attempted query IDs must be unique")
        if tuple(item.query_id for item in self.responses) != self.attempted_query_ids:
            raise ValueError("You.com response evidence must align exactly with attempted query IDs")


class YouSearchProviderAdapter:
    """One snippet-only You.com Web Search request per query; disabled by default."""

    provider_id = YOU_PROVIDER_ID
    provider_version = YOU_PROVIDER_VERSION
    service_id = YOU_SERVICE_ID

    def __init__(
        self, *, api_key_provider: Callable[[], str], http_client=None,
        enabled: bool = False, max_queries_per_invocation: int = YOU_MAX_QUERIES_PER_INVOCATION,
        requests_per_second: float = 5.0, timeout_seconds: float = 15.0,
        clock: Callable[[], datetime] | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not callable(api_key_provider):
            raise TypeError("You.com API key must be supplied by an injected secret provider")
        if http_client is not None and not callable(getattr(http_client, "post", None)):
            raise TypeError("You.com HTTP client must expose post")
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be boolean")
        if isinstance(max_queries_per_invocation, bool) or not isinstance(max_queries_per_invocation, int) or not 1 <= max_queries_per_invocation <= YOU_MAX_QUERIES_PER_INVOCATION:
            raise ValueError("max_queries_per_invocation must be between 1 and 25")
        if isinstance(requests_per_second, bool) or not isinstance(requests_per_second, (int, float)) or not math.isfinite(requests_per_second) or not 0 < requests_per_second <= 10:
            raise ValueError("You.com local request rate must be greater than 0 and at most 10 QPS")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 1 <= timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        self._api_key_provider = api_key_provider
        self._http = http_client or YouHTTPSearchHTTPClient()
        self._enabled = enabled
        self._max_queries = max_queries_per_invocation
        self._interval = 1.0 / float(requests_per_second)
        self._timeout = float(timeout_seconds)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._monotonic = monotonic
        self._sleep = sleeper

    def validate_usage_profile(self, profile: SearchUsageProfile, *, query_count: int) -> None:
        if not self._enabled:
            raise YouProviderNotEnabled("You.com Web Search adapter is disabled pending deployment activation")
        if not isinstance(profile, SearchUsageProfile):
            raise TypeError("You.com requires a typed SearchUsageProfile")
        required = min(query_count, self._max_queries)
        units, cost = profile.reservation_for(query_count)
        if profile.service_id != self.service_id or profile.currency != "USD" or units < required or cost < YOU_MAX_ESTIMATED_COST_PER_CALL * required:
            raise ValueError("SearchUsageProfile under-reserves You.com Web Search units, estimate ceiling, service or currency")
        key = self._api_key_provider()
        if not isinstance(key, str) or not key.strip() or key != key.strip():
            raise ValueError("You.com API key secret is absent or malformed")

    def search(self, request: SearchRequest) -> SearchResponse:
        raise RuntimeError("You.com Search must run through Group's governed search_with_usage path")

    def search_with_usage(self, request: SearchRequest, *, attempt_id: str) -> SearchProviderInvocation:
        if not self._enabled:
            raise YouProviderNotEnabled("You.com Web Search adapter is disabled pending deployment activation")
        if not isinstance(request, SearchRequest) or not isinstance(attempt_id, str) or not attempt_id.strip():
            raise TypeError("typed Group SearchRequest and usage attempt_id are required")
        api_key = self._api_key_provider()
        if not isinstance(api_key, str) or not api_key.strip() or api_key != api_key.strip():
            raise ValueError("You.com API key secret is absent or malformed")

        attempted, completed, failures, leads, records = [], [], [], [], []
        last_call = None
        observed_at = self._utc_now()
        for query in request.queries[:self._max_queries]:
            if len(leads) >= request.total_result_limit:
                break
            now = self._monotonic()
            if last_call is not None:
                wait = self._interval - (now - last_call)
                if wait > 0:
                    self._sleep(wait)
            last_call = self._monotonic()
            body = {"query": query.query_text, "count": min(query.max_results, YOU_MAX_RESULTS_PER_QUERY)}
            if query.country_code is not None:
                body["country"] = query.country_code
            if query.language is not None:
                body["language"] = query.language
            request_body = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            attempted.append(query.query_id)
            try:
                response = self._http.post(
                    url=YOU_SEARCH_ENDPOINT,
                    headers={"X-API-Key": api_key, "Content-Type": "application/json"},
                    body=request_body, timeout=self._timeout,
                )
            except YouSearchOutcomeUnknown:
                raise
            except Exception as exc:
                raise YouSearchOutcomeUnknown("You.com Search request outcome is unknown") from exc
            if not isinstance(response, YouHTTPResponse) or not response.tls_verified:
                raise YouSearchOutcomeUnknown("You.com transport did not establish typed TLS-verified response")
            usage_header = next((v for k, v in response.headers if k.lower() == "x-ydc-usage"), None)
            record = YouQueryUsageEvidence(
                query_id=query.query_id, request_body=request_body,
                request_body_sha256=sha256(request_body).hexdigest(),
                status_code=response.status_code, response_body=response.body,
                response_body_sha256=sha256(response.body).hexdigest(),
                usage_header=usage_header, tls_verified=response.tls_verified,
            )
            records.append(record)
            if response.status_code >= 500 or 300 <= response.status_code < 400:
                raise YouSearchOutcomeUnknown("You.com server/redirect outcome requires usage reconciliation")
            try:
                payload = json.loads(response.body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise YouSearchOutcomeUnknown("You.com response body is not valid JSON") from exc
            if not isinstance(payload, dict):
                raise YouSearchOutcomeUnknown("You.com response body is not a JSON object")
            if response.status_code != 200:
                category, retryable = self._failure_for_status(response.status_code)
                failures.append(SearchProviderFailure(query_id=query.query_id, category=category, retryable=retryable))
                if response.status_code in {401, 402, 403, 429}:
                    break
                continue
            if usage_header is None:
                raise YouSearchOutcomeUnknown("successful You.com response is missing X-YDC-Usage")
            web_results = payload.get("results", {}).get("web") if isinstance(payload.get("results"), dict) else None
            if not isinstance(web_results, list):
                failures.append(SearchProviderFailure(query_id=query.query_id, category="invalid_provider_results", retryable=False))
                continue
            completed.append(query.query_id)
            for rank, item in enumerate(web_results, start=1):
                if len(leads) >= request.total_result_limit or rank > min(query.max_results, YOU_MAX_RESULTS_PER_QUERY):
                    break
                lead = self._lead(query.query_id, rank, item, observed_at)
                if lead is not None:
                    leads.append(lead)

        result = SearchResponse(
            provider_id=self.provider_id, provider_version=self.provider_version,
            request_id=request.request_id, request_version=request.request_version,
            plan_digest=request.plan_digest, completed_at=self._utc_now(),
            results=tuple(leads), failures=tuple(failures),
            attempted_query_ids=tuple(attempted), completed_query_ids=tuple(completed),
            incomplete_query_ids=(), usage_units=sum(1 for item in records if item.status_code == 200),
            partial=(len(attempted) != len(request.queries) or bool(failures)),
        )
        evidence = YouUsageEvidence(
            provider_id=self.provider_id, provider_version=self.provider_version,
            service_id=self.service_id, attempt_id=attempt_id, request_id=request.request_id,
            plan_digest=request.plan_digest, request_payload_sha256=search_request_payload_sha256(request),
            attempted_query_ids=tuple(attempted), responses=tuple(records),
        )
        return SearchProviderInvocation(response=result, usage_evidence=evidence)

    def _utc_now(self) -> str:
        value = self._clock()
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value):
            raise ValueError("You.com adapter clock must return an aware UTC datetime")
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _failure_for_status(status: int) -> tuple[str, bool]:
        if status == 400 or status == 422:
            return "provider_request_rejected", False
        if status in {401, 403}:
            return "provider_authentication_or_scope_rejected", False
        if status == 402:
            return "provider_credits_exhausted", False
        if status == 429:
            return "provider_rate_limited", True
        return "provider_http_error", False

    @staticmethod
    def _lead(query_id: str, rank: int, item: object, observed_at: str) -> SearchLead | None:
        if not isinstance(item, dict):
            return None
        title, url = item.get("title"), item.get("url")
        if not isinstance(title, str) or not title.strip() or not isinstance(url, str) or not url.startswith("https://"):
            return None
        description = item.get("description")
        snippets = item.get("snippets")
        snippet = description.strip() if isinstance(description, str) and description.strip() else ""
        if not snippet and isinstance(snippets, list):
            snippet = " ".join(value.strip() for value in snippets if isinstance(value, str) and value.strip())
        if not snippet:
            return None
        metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        ref = metadata.get("search_uuid") or item.get("id")
        if not isinstance(ref, str) or not ref.strip() or len(ref) > 256:
            ref = "you-result:" + sha256(url.encode("utf-8")).hexdigest()
        try:
            return SearchLead(query_id=query_id, rank=rank, url=url, title=title.strip()[:1024],
                              snippet=snippet[:4096], observed_at=observed_at,
                              provider_result_ref=ref)
        except ValueError:
            return None


class YouSearchUsageEvidenceVerifier:
    """Verify raw response bytes, exact request projection and estimated usage header."""

    provider_id = YOU_PROVIDER_ID
    provider_version = YOU_PROVIDER_VERSION
    service_id = YOU_SERVICE_ID

    def verify(self, evidence: object, *, provider_id: str, provider_version: str,
               service_id: str, attempt_id: str, request_id: str, plan_digest: str,
               search_request: SearchRequest, search_response: SearchResponse,
               payload_sha256: str) -> ProviderUsageReceipt:
        if not isinstance(evidence, YouUsageEvidence):
            raise TypeError("typed YouUsageEvidence is required")
        if (provider_id != self.provider_id or provider_version != self.provider_version
                or service_id != self.service_id or evidence.provider_id != provider_id
                or evidence.provider_version != provider_version or evidence.service_id != service_id
                or evidence.attempt_id != attempt_id or evidence.request_id != request_id
                or evidence.plan_digest != plan_digest or evidence.request_payload_sha256 != payload_sha256
                or search_request.request_id != request_id or search_request.plan_digest != plan_digest):
            raise ValueError("You.com evidence does not bind the exact governed SearchRequest")
        if tuple(q.query_id for q in search_request.queries[:YOU_MAX_QUERIES_PER_INVOCATION]) != evidence.attempted_query_ids:
            raise ValueError("You.com attempted query frontier differs from the approved SearchRequest")
        queries = {q.query_id: q for q in search_request.queries}
        response_payloads, request_refs = {}, []
        units, estimated_cost = 0, Decimal("0")
        completed, failed, expected_failures = set(), set(), {}
        for record in evidence.responses:
            query = queries[record.query_id]
            if not record.tls_verified or sha256(record.request_body).hexdigest() != record.request_body_sha256 or sha256(record.response_body).hexdigest() != record.response_body_sha256:
                raise ValueError("You.com TLS or response digest evidence is invalid")
            outbound = json.loads(record.request_body.decode("utf-8"))
            expected = {"query": query.query_text, "count": min(query.max_results, YOU_MAX_RESULTS_PER_QUERY)}
            if query.country_code is not None:
                expected["country"] = query.country_code
            if query.language is not None:
                expected["language"] = query.language
            if outbound != expected:
                raise ValueError("You.com outbound request differs from approved SearchQuery projection")
            payload = json.loads(record.response_body.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("You.com raw response is not an object")
            response_payloads[record.query_id] = payload
            if record.status_code == 200:
                if record.usage_header is None:
                    raise ValueError("You.com success lacks X-YDC-Usage")
                try:
                    usage = json.loads(record.usage_header)
                    cost = Decimal(str(usage["estimated_cost_usd"]))
                except (KeyError, TypeError, ValueError, InvalidOperation, json.JSONDecodeError) as exc:
                    raise ValueError("You.com estimated usage header is invalid") from exc
                if usage.get("v") != 1 or usage.get("pricing") not in {"plan", "credits"}:
                    raise ValueError("You.com usage header version or pricing basis is unsupported")
                billed = usage.get("usage")
                if not isinstance(billed, list) or billed != [{"sku": "web_search", "count": 1}]:
                    raise ValueError("You.com billed SKU set differs from snippet-only Web Search")
                if not cost.is_finite() or cost < 0 or cost > YOU_MAX_ESTIMATED_COST_PER_CALL:
                    raise ValueError("You.com estimated cost exceeds the approved per-call ceiling")
                estimated_cost += cost
                units += 1
                web = payload.get("results", {}).get("web") if isinstance(payload.get("results"), dict) else None
                if isinstance(web, list):
                    completed.add(record.query_id)
                else:
                    failed.add(record.query_id)
                    expected_failures[record.query_id] = "invalid_provider_results"
                meta = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
                search_uuid = meta.get("search_uuid")
                if isinstance(search_uuid, str) and search_uuid.strip():
                    request_refs.append(search_uuid)
            elif record.status_code in {400, 401, 402, 403, 422, 429}:
                if record.usage_header is not None:
                    raise ValueError("You.com error response unexpectedly included a success usage header")
                failed.add(record.query_id)
                expected_failures[record.query_id] = YouSearchProviderAdapter._failure_for_status(record.status_code)[0]
            else:
                raise ValueError("You.com response status has an unknown accounting outcome")
        if (completed != set(search_response.completed_query_ids)
                or failed != {f.query_id for f in search_response.failures}
                or expected_failures != {f.query_id: f.category for f in search_response.failures}
                or search_response.usage_units != units
                or any(lead.query_id not in completed for lead in search_response.results)):
            raise ValueError("You.com raw usage evidence differs from normalized SearchResponse")
        for lead in search_response.results:
            web = response_payloads[lead.query_id]["results"]["web"]
            if not 1 <= lead.rank <= len(web):
                raise ValueError("You.com lead rank is not backed by response evidence")
            expected_lead = YouSearchProviderAdapter._lead(lead.query_id, lead.rank, web[lead.rank - 1], lead.observed_at)
            if expected_lead != lead:
                raise ValueError("You.com SearchLead differs from raw response evidence")
        aggregate = sha256("|".join(request_refs or [attempt_id]).encode()).hexdigest()
        evidence_digest = sha256(json.dumps({
            "provider": provider_id, "version": provider_version, "service": service_id,
            "attempt": attempt_id, "request": request_id, "plan": plan_digest,
            "payload": payload_sha256,
            "responses": [{"query_id": r.query_id, "status": r.status_code,
                           "request_sha256": r.request_body_sha256,
                           "response_sha256": r.response_body_sha256,
                           "usage_header_sha256": sha256((r.usage_header or "").encode()).hexdigest()}
                          for r in evidence.responses],
        }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return ProviderUsageReceipt(
            provider_id=provider_id, service_id=service_id, attempt_id=attempt_id,
            provider_request_id="you-batch:" + aggregate, units=units,
            actual_cost=estimated_cost, currency="USD",
            provider_receipt_ref="you-provider-estimate:sha256:" + evidence_digest,
            cost_basis="PROVIDER_ESTIMATE",
        )


def you_web_search_usage_profile(*, policy_id: str) -> SearchUsageProfile:
    """Bounded estimate reservation: one web_search call per query at $0.005/call."""
    return SearchUsageProfile(
        policy_id=policy_id, service_id=YOU_SERVICE_ID, reserved_units=0,
        reserved_cost=Decimal("0"), currency="USD", reserved_units_per_query=1,
        reserved_cost_per_query=YOU_MAX_ESTIMATED_COST_PER_CALL,
        max_queries_per_reservation=YOU_MAX_QUERIES_PER_INVOCATION,
    )
