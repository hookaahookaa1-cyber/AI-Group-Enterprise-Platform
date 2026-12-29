"""Immutable consumer-side contracts for TIA ↔ D03 research references."""
from __future__ import annotations

from decimal import Decimal

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping

from group_foundation.models import Scope


def _freeze_metadata_value(value: Any) -> Any:
    """Copy supported metadata values into immutable consumer-side values.

    Reject opaque objects rather than retaining a potentially mutable reference.
    """
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("coverage metadata mapping keys must be strings")
        return MappingProxyType({key: _freeze_metadata_value(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_metadata_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_metadata_value(item) for item in value)
    if isinstance(value, bytearray):
        return bytes(value)
    if value is None or isinstance(value, (str, int, float, bool, bytes)):
        return value
    raise ValueError("coverage metadata contains an unsupported mutable or opaque value")


class ResearchReadOutcome(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    DENIED = "denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


class D03EvidenceStatus(StrEnum):
    CAPTURED = "captured"
    VERIFIED = "verified"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class SourceCoverageQuery:
    """A query against D03-owned, approved coverage metadata.

    Values are selectors only. They are not evidence that a source covers a
    country/product, and they never imply legal activity jurisdiction.
    """

    countries: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    evidence_types: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("countries", "products", "evidence_types"):
            values = getattr(self, field_name)
            if not isinstance(values, tuple):
                raise ValueError(f"{field_name} must be an immutable tuple")
            if any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{field_name} must contain non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{field_name} must not contain duplicates")


@dataclass(frozen=True, slots=True)
class ResearchSourceMetadata:
    """Read-only D03 source metadata; coverage remains D03-governed."""

    source_id: str
    source_version: int
    status: str
    scope: Scope
    trust_tier: str
    permitted_use: str
    coverage: Mapping[str, Any]
    metadata_version: str

    def __post_init__(self) -> None:
        for name in ("source_id", "status", "trust_tier", "permitted_use", "metadata_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.coverage, Mapping):
            raise ValueError("coverage must be a mapping")
        object.__setattr__(self, "coverage", _freeze_metadata_value(self.coverage))
        if self.status != "approved":
            raise ValueError("TIA may consume only D03 APPROVED source metadata")


@dataclass(frozen=True, slots=True)
class D03SourcePolicyVerificationReceipt:
    """Immutable TIA-side projection of a trusted D03 source-policy verification receipt."""

    verification_ref: str
    verifier_id: str
    source_id: str
    source_version: int
    scope: Scope
    source_locator: str
    permitted_use: str
    retrieval_mode: str
    purpose: str
    terms_ref: str
    license_ref: str
    access_policy_ref: str
    robots_policy_ref: str
    terms_verification: str
    license_verification: str
    access_verification: str
    robots_verification: str
    terms_evidence_refs: tuple[str, ...]
    license_evidence_refs: tuple[str, ...]
    access_evidence_refs: tuple[str, ...]
    robots_evidence_refs: tuple[str, ...]
    verified_at: str
    expires_at: str

    def __post_init__(self) -> None:
        for name in (
            "verification_ref", "verifier_id", "source_id", "source_locator",
            "permitted_use", "retrieval_mode", "purpose", "terms_ref",
            "license_ref", "access_policy_ref", "robots_policy_ref",
            "terms_verification", "license_verification", "access_verification",
            "robots_verification", "verified_at", "expires_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        for name in (
            "terms_evidence_refs", "license_evidence_refs",
            "access_evidence_refs", "robots_evidence_refs",
        ):
            refs = getattr(self, name)
            if (
                not isinstance(refs, tuple) or not refs
                or any(not isinstance(item, str) or not item.strip() for item in refs)
                or len(set(refs)) != len(refs)
            ):
                raise ValueError(f"{name} must be a non-empty unique tuple of evidence references")
        verified = self._parse_time(self.verified_at)
        expires = self._parse_time(self.expires_at)
        if expires <= verified:
            raise ValueError("policy receipt expiry must follow verification time")

    @staticmethod
    def _parse_time(value: str) -> datetime:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("policy receipt timestamps must be timezone-aware")
        return parsed.astimezone(timezone.utc)

    def matches(
        self, *, source: ResearchSourceMetadata, purpose: str, now: datetime,
    ) -> bool:
        if not isinstance(source, ResearchSourceMetadata):
            return False
        if (
            self.source_id != source.source_id
            or self.source_version != source.source_version
            or self.scope != source.scope
            or self.permitted_use != source.permitted_use
            or self.purpose != purpose
        ):
            return False
        if any(status != "verified" for status in (
            self.terms_verification, self.license_verification,
            self.access_verification, self.robots_verification,
        )):
            return False
        if not all((
            self.terms_evidence_refs, self.license_evidence_refs,
            self.access_evidence_refs, self.robots_evidence_refs,
        )):
            return False
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            return False
        current = now.astimezone(timezone.utc)
        return self._parse_time(self.verified_at) <= current < self._parse_time(self.expires_at)

    def to_dict(self) -> dict[str, object]:
        return {
            "verification_ref": self.verification_ref,
            "verifier_id": self.verifier_id,
            "source_id": self.source_id,
            "source_version": self.source_version,
            "scope": {
                "group_id": self.scope.group_id,
                "company_id": self.scope.company_id,
                "business_id": self.scope.business_id,
            },
            "source_locator": self.source_locator,
            "permitted_use": self.permitted_use,
            "retrieval_mode": self.retrieval_mode,
            "purpose": self.purpose,
            "terms_ref": self.terms_ref,
            "license_ref": self.license_ref,
            "access_policy_ref": self.access_policy_ref,
            "robots_policy_ref": self.robots_policy_ref,
            "terms_verification": self.terms_verification,
            "license_verification": self.license_verification,
            "access_verification": self.access_verification,
            "robots_verification": self.robots_verification,
            "terms_evidence_refs": list(self.terms_evidence_refs),
            "license_evidence_refs": list(self.license_evidence_refs),
            "access_evidence_refs": list(self.access_evidence_refs),
            "robots_evidence_refs": list(self.robots_evidence_refs),
            "verified_at": self.verified_at,
            "expires_at": self.expires_at,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "D03SourcePolicyVerificationReceipt":
        if not isinstance(value, Mapping) or not isinstance(value.get("scope"), Mapping):
            raise ValueError("source policy receipt record is invalid")
        for name in (
            "terms_evidence_refs", "license_evidence_refs",
            "access_evidence_refs", "robots_evidence_refs",
        ):
            if not isinstance(value.get(name), (list, tuple)):
                raise ValueError(f"{name} must be an array of evidence references")
        return cls(
            verification_ref=value["verification_ref"],
            verifier_id=value["verifier_id"],
            source_id=value["source_id"],
            source_version=value["source_version"],
            scope=Scope(**value["scope"]),
            source_locator=value["source_locator"],
            permitted_use=value["permitted_use"],
            retrieval_mode=value["retrieval_mode"],
            purpose=value["purpose"],
            terms_ref=value["terms_ref"],
            license_ref=value["license_ref"],
            access_policy_ref=value["access_policy_ref"],
            robots_policy_ref=value["robots_policy_ref"],
            terms_verification=value["terms_verification"],
            license_verification=value["license_verification"],
            access_verification=value["access_verification"],
            robots_verification=value["robots_verification"],
            terms_evidence_refs=tuple(value["terms_evidence_refs"]),
            license_evidence_refs=tuple(value["license_evidence_refs"]),
            access_evidence_refs=tuple(value["access_evidence_refs"]),
            robots_evidence_refs=tuple(value["robots_evidence_refs"]),
            verified_at=value["verified_at"],
            expires_at=value["expires_at"],
        )


@dataclass(frozen=True, slots=True)
class ResearchCoverageAssertionReference:
    """Read-only reference to one D03-approved source-version coverage assertion."""

    assertion_id: str
    source_id: str
    source_version: int
    assertion_version: int
    scope: Scope
    dimension: str
    coverage_disposition: str
    claim_label: str
    evidence_refs: tuple[str, ...]
    freshness_state: str
    status: str
    version: int
    canonical_ref: str | None = None
    taxonomy_id: str | None = None
    taxonomy_version: str | None = None
    coverage_period_start: str | None = None
    coverage_period_end: str | None = None
    limitations: str = ""

    def __post_init__(self) -> None:
        for name in ("assertion_id", "source_id", "dimension", "coverage_disposition",
                     "claim_label", "freshness_state", "status"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in ("source_version", "assertion_version", "version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be positive")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if self.status != "approved":
            raise ValueError("TIA may consume only D03 APPROVED coverage assertions")
        if self.dimension not in {"geography", "industry", "product", "evidence_category"}:
            raise ValueError("unsupported coverage dimension")
        if self.coverage_disposition not in {"supported", "explicitly_excluded"}:
            raise ValueError("unsupported coverage disposition")
        if self.freshness_state not in {"unknown", "fresh", "stale", "inaccessible", "conflicting"}:
            raise ValueError("unsupported coverage freshness state")
        if not isinstance(self.evidence_refs, tuple) or not 1 <= len(self.evidence_refs) <= 50:
            raise ValueError("coverage evidence references must be a non-empty tuple of at most 50 IDs")
        if any(not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs):
            raise ValueError("coverage evidence references must contain non-empty string IDs")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("coverage evidence references must be unique")
        taxonomy_values = (self.canonical_ref, self.taxonomy_id, self.taxonomy_version)
        if any(value is not None for value in taxonomy_values):
            if not all(isinstance(value, str) and value.strip() for value in taxonomy_values):
                raise ValueError("canonical and taxonomy references must be supplied together")


@dataclass(frozen=True, slots=True)
class ResearchProjectReference:
    project_id: str
    project_version: int
    status: str
    scope: Scope

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id is required")
        if isinstance(self.project_version, bool) or not isinstance(self.project_version, int) or self.project_version < 1:
            raise ValueError("project_version must be a positive integer")
        if self.status != "active":
            raise ValueError("TIA may consume only ACTIVE D03 project references")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")


@dataclass(frozen=True, slots=True)
class ResearchSourceReference:
    """Read-only source identity/lifecycle DTO for evidence provenance validation."""

    source_id: str
    source_version: int
    status: str
    scope: Scope
    source_type: str
    trust_tier: str

    def __post_init__(self) -> None:
        for name in ("source_id", "status", "source_type", "trust_tier"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if self.status not in {"reviewed", "approved"}:
            raise ValueError("TIA may consume only REVIEWED or APPROVED D03 source references")


@dataclass(frozen=True, slots=True)
class ResearchFindingReference:
    """Read-only D03 finding DTO; only independently REVIEWED findings cross into TIA."""

    finding_id: str
    project_id: str
    scope: Scope
    claim: str
    claim_type: str
    evidence_refs: tuple[str, ...]
    confidence: Decimal
    confidence_rationale: str
    limitations: str
    prepared_by: str
    created_at: str
    reviewed_by: str
    reviewed_at: str
    version: int
    status: str = "reviewed"

    def __post_init__(self) -> None:
        for name in (
            "finding_id", "project_id", "claim", "claim_type",
            "confidence_rationale", "limitations", "prepared_by",
            "created_at", "reviewed_by", "reviewed_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs:
            raise ValueError("finding evidence references must be a non-empty tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.evidence_refs):
            raise ValueError("finding evidence references must contain non-empty IDs")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("finding evidence references must be unique")
        if (
            not isinstance(self.confidence, Decimal)
            or not self.confidence.is_finite()
            or not Decimal("0") <= self.confidence <= Decimal("1")
        ):
            raise ValueError("finding confidence must be a Decimal between zero and one")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("finding version must be a positive integer")
        if self.status != "reviewed":
            raise ValueError("TIA may consume only independently REVIEWED D03 findings")


@dataclass(frozen=True, slots=True)
class ResearchEvidenceReference:
    evidence_id: str
    project_id: str
    source_id: str
    version: int
    status: D03EvidenceStatus
    scope: Scope
    source_url: str
    document_ref: str
    content_hash: str
    source_version: str
    publisher: str
    title: str
    published_at: str
    retrieved_at: str
    verified_by: str | None = None
    verified_at: str | None = None

    def __post_init__(self) -> None:
        for name in ("evidence_id", "project_id", "source_id", "source_url",
                     "document_ref", "content_hash", "source_version", "publisher",
                     "title", "published_at", "retrieved_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.status, D03EvidenceStatus):
            object.__setattr__(self, "status", D03EvidenceStatus(self.status))
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")


@dataclass(frozen=True, slots=True)
class ResearchReadPage:
    """One page with explicit completeness and stable-snapshot semantics.

    COMPLETE is accepted only with a pinned snapshot, exact query fingerprint,
    deterministic ordering, terminal-page proof, and no continuation cursor.
    An empty page alone is never proof of completeness.
    """

    outcome: ResearchReadOutcome
    scope: Scope
    query_fingerprint: str
    snapshot_ref: str | None
    ordering: str | None
    terminal_page: bool
    next_cursor: str | None
    items: tuple[Any, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, ResearchReadOutcome):
            raise ValueError("outcome must be a ResearchReadOutcome")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.query_fingerprint, str) or not self.query_fingerprint.strip():
            raise ValueError("query_fingerprint is required")
        if not isinstance(self.items, tuple):
            raise ValueError("items must be an immutable tuple")
        if not isinstance(self.terminal_page, bool):
            raise ValueError("terminal_page must be boolean")
        for name in ("snapshot_ref", "ordering", "next_cursor"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be non-empty text when supplied")
        if self.outcome == ResearchReadOutcome.COMPLETE:
            if not self.snapshot_ref or not self.ordering or not self.terminal_page:
                raise ValueError("COMPLETE requires snapshot, deterministic ordering and terminal-page proof")
            if self.next_cursor is not None:
                raise ValueError("COMPLETE terminal page cannot have a next_cursor")
        elif self.outcome in {
            ResearchReadOutcome.DENIED,
            ResearchReadOutcome.NOT_FOUND,
            ResearchReadOutcome.UNKNOWN,
        } and self.items:
            raise ValueError("non-readable outcomes cannot expose items")
        elif self.outcome == ResearchReadOutcome.INCOMPLETE and self.terminal_page:
            raise ValueError("INCOMPLETE cannot claim terminal-page proof")
