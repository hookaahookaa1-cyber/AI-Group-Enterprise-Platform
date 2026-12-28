"""Exact, Owner-authorized disclosure contract for outbound research search.

This is a typed adapter seam, not an approval authority. A production
composition must provide an authoritative Foundation approval reader and a
verifier for Owner authority, evidence readback, revocation and currentness.
No authorization is inferred from a query's apparent harmlessness.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol

from .search_provider import SearchRequest


SEARCH_DISCLOSURE_PURPOSE = "tia.research.search"


class SearchDisclosureDisposition(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class SearchRequestDisclosureAuthorization:
    """Immutable decision binding one exact request to one search destination."""

    authorization_id: str
    authorization_version: int
    business_id: str
    actor_id: str
    task_id: str
    request_id: str
    request_version: int
    plan_digest: str
    payload_sha256: str
    provider_id: str
    provider_version: str
    service_id: str
    purpose: str
    disposition: SearchDisclosureDisposition
    effective_classification: str
    approved_query_ids: tuple[str, ...]
    source_lineage_refs: tuple[str, ...]
    decision_actor_id: str
    decision_authority_ref: str
    approval_ref: str
    decided_at: str
    expires_at: str
    record_digest: str
    authority_evidence_ref: str

    def __post_init__(self) -> None:
        for name in (
            "authorization_id", "business_id", "actor_id", "task_id",
            "request_id", "plan_digest", "provider_id", "provider_version",
            "service_id", "purpose", "effective_classification", "decision_actor_id",
            "decision_authority_ref", "approval_ref", "decided_at",
            "expires_at", "record_digest", "authority_evidence_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("authorization_version", "request_version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        digest = self.payload_sha256.removeprefix("sha256:")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("payload_sha256 must be a SHA-256 digest")
        record_digest = self.record_digest.removeprefix("sha256:")
        if len(record_digest) != 64 or any(c not in "0123456789abcdef" for c in record_digest):
            raise ValueError("record_digest must be a SHA-256 digest")
        object.__setattr__(self, "disposition", SearchDisclosureDisposition(self.disposition))
        if self.purpose != SEARCH_DISCLOSURE_PURPOSE:
            raise ValueError("search disclosure purpose is invalid")
        if self.effective_classification != "public":
            raise ValueError("outbound search authorization must attest an effective public projection")
        if (not isinstance(self.approved_query_ids, tuple)
                or not self.approved_query_ids or len(self.approved_query_ids) > 100):
            raise ValueError("approved_query_ids must be a non-empty immutable tuple of at most 100 entries")
        if len(set(self.approved_query_ids)) != len(self.approved_query_ids):
            raise ValueError("approved_query_ids must be unique")
        for name, values in (
            ("approved_query_ids", self.approved_query_ids),
            ("source_lineage_refs", self.source_lineage_refs),
        ):
            for value in values:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{name} entries must be non-empty")
        if (not isinstance(self.source_lineage_refs, tuple)
                or not self.source_lineage_refs or len(self.source_lineage_refs) > 256):
            raise ValueError("source_lineage_refs must be a non-empty immutable tuple of at most 256 entries")
        if len(set(self.source_lineage_refs)) != len(self.source_lineage_refs):
            raise ValueError("source_lineage_refs must be unique")
        decided = _utc(self.decided_at, "decided_at")
        expires = _utc(self.expires_at, "expires_at")
        if expires <= decided:
            raise ValueError("authorization expiry must follow Owner decision time")


class SearchRequestDisclosureAuthorizationReader(Protocol):
    """Authoritative, append-only lookup for the exact approved outbound payload."""

    def find_current_authorization(
        self, *, business_id: str, actor_id: str, task_id: str,
        request_id: str, request_version: int, plan_digest: str,
        payload_sha256: str, provider_id: str, provider_version: str,
        service_id: str, purpose: str,
    ) -> SearchRequestDisclosureAuthorization | None: ...


class SearchRequestDisclosureAuthorityVerifier(Protocol):
    """Must verify Foundation Owner authority, evidence integrity, revocation and decision integrity."""

    def verify_authorization(
        self, authorization: SearchRequestDisclosureAuthorization,
    ) -> bool: ...


def search_request_payload_sha256(request: SearchRequest) -> str:
    """Hash the complete immutable SearchRequest, including query lineage metadata."""
    if not isinstance(request, SearchRequest):
        raise TypeError("a typed Group SearchRequest is required")
    payload = {
        "request_id": request.request_id,
        "request_version": request.request_version,
        "plan_digest": request.plan_digest,
        "total_result_limit": request.total_result_limit,
        "queries": [asdict(query) for query in request.queries],
    }
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class AuthorizedSearchRequestClassificationResolver:
    """Resolve PUBLIC only from a current, exact, verified disclosure decision.

    The injected reader and verifier are security authorities. Synthetic
    implementations are suitable for tests only. Missing records, mismatches,
    expired/revoked records and verifier errors fail closed.
    """

    def __init__(
        self, *, authorization_reader: SearchRequestDisclosureAuthorizationReader,
        authority_verifier: SearchRequestDisclosureAuthorityVerifier,
        clock=None,
    ) -> None:
        if not callable(getattr(authorization_reader, "find_current_authorization", None)):
            raise TypeError("authoritative search disclosure reader is required")
        if not callable(getattr(authority_verifier, "verify_authorization", None)):
            raise TypeError("search disclosure authority verifier is required")
        self._reader = authorization_reader
        self._verifier = authority_verifier
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def resolve(
        self, request: SearchRequest, *, business_id: str, actor_id: str,
        task_id: str, provider_id: str, provider_version: str, service_id: str,
    ) -> str:
        for name, value in (
            ("business_id", business_id), ("actor_id", actor_id), ("task_id", task_id),
            ("provider_id", provider_id), ("provider_version", provider_version),
            ("service_id", service_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        payload_digest = search_request_payload_sha256(request)
        authorization = self._reader.find_current_authorization(
            business_id=business_id, actor_id=actor_id, task_id=task_id,
            request_id=request.request_id, request_version=request.request_version,
            plan_digest=request.plan_digest, payload_sha256=payload_digest,
            provider_id=provider_id, provider_version=provider_version,
            service_id=service_id, purpose=SEARCH_DISCLOSURE_PURPOSE,
        )
        if not isinstance(authorization, SearchRequestDisclosureAuthorization):
            raise ValueError("exact Owner-authorized search disclosure record is missing")
        expected = (
            business_id, actor_id, task_id, request.request_id,
            request.request_version, request.plan_digest, payload_digest,
            provider_id, provider_version, service_id, SEARCH_DISCLOSURE_PURPOSE,
            tuple(query.query_id for query in request.queries),
        )
        actual = (
            authorization.business_id, authorization.actor_id, authorization.task_id,
            authorization.request_id, authorization.request_version,
            authorization.plan_digest, authorization.payload_sha256.removeprefix("sha256:"),
            authorization.provider_id, authorization.provider_version,
            authorization.service_id, authorization.purpose,
            authorization.approved_query_ids,
        )
        if actual != expected:
            raise ValueError("search disclosure authorization binding mismatch")
        request_lineage_refs = {
            ref
            for query in request.queries
            for ref in (*query.country_source_refs, *query.language_source_refs)
        }
        if not request_lineage_refs.issubset(set(authorization.source_lineage_refs)):
            raise ValueError("search disclosure authorization omits query source lineage")
        if not self._verifier.verify_authorization(authorization):
            raise ValueError("search disclosure Owner authority or evidence integrity is not verified")
        current = self._clock()
        if not isinstance(current, datetime) or current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("search disclosure validation clock must be timezone-aware")
        current = current.astimezone(timezone.utc)
        if not (_utc(authorization.decided_at, "decided_at") <= current < _utc(authorization.expires_at, "expires_at")):
            raise ValueError("search disclosure authorization is not current")
        if authorization.disposition is not SearchDisclosureDisposition.ALLOW:
            raise ValueError("search disclosure decision does not allow this outbound request")
        return authorization.effective_classification


def _utc(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must be an ISO-8601 UTC timestamp")
    return parsed
