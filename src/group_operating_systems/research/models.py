"""Evidence-first research and intelligence records."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from decimal import Decimal
from datetime import date, datetime, timezone
from enum import StrEnum
import unicodedata
import hashlib
import json
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext


class ResearchRetrievalMode(StrEnum):
    MANUAL = "manual"
    AUTOMATED_HTTP_V1 = "automated_http_v1"


class ResearchStatus(StrEnum):
    DRAFT="draft"
    ACTIVE="active"
    REVIEWED="reviewed"
    APPROVED="approved"
    COMPLETED="completed"
    REJECTED="rejected"
    ARCHIVED="archived"


class ResearchSourceType(StrEnum):
    OFFICIAL_REGISTRY="official_registry"
    REGULATOR="regulator"
    COMPANY_PRIMARY="company_primary"
    INDUSTRY_ASSOCIATION="industry_association"
    LICENSED_DATABASE="licensed_database"
    NEWS="news"
    TRADE_PUBLICATION="trade_publication"
    MARKETPLACE="marketplace"
    COMMUNITY="community"


class ResearchTrustTier(StrEnum):
    TIER_1="tier_1_primary"
    TIER_2="tier_2_reliable_secondary"
    TIER_3="tier_3_unverified_secondary"
    TIER_4="tier_4_community_or_lead"


class ResearchEvidenceStatus(StrEnum):
    CAPTURED="captured"
    VERIFIED="verified"
    REJECTED="rejected"


class ResearchFindingStatus(StrEnum):
    DRAFT="draft"
    REVIEWED="reviewed"
    REJECTED="rejected"


class ResearchReadOutcome(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    DENIED = "denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


class ResearchCoverageDimension(StrEnum):
    GEOGRAPHY = "geography"
    INDUSTRY = "industry"
    PRODUCT = "product"
    EVIDENCE_CATEGORY = "evidence_category"


class ResearchCoverageDisposition(StrEnum):
    SUPPORTED = "supported"
    EXPLICITLY_EXCLUDED = "explicitly_excluded"


class ResearchCoverageFreshness(StrEnum):
    UNKNOWN = "unknown"
    FRESH = "fresh"
    STALE = "stale"
    INACCESSIBLE = "inaccessible"
    CONFLICTING = "conflicting"


def _bounded_research_text(value: object, maximum_utf8_bytes: int, *, allow_empty: bool = False) -> bool:
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    if (not encoded and not allow_empty) or len(encoded) > maximum_utf8_bytes:
        return False
    if any(unicodedata.category(character) == "Cc" for character in value):
        return False
    return "http://" not in value.lower() and "https://" not in value.lower()


def _valid_utc_timestamp(value: object, maximum_utf8_bytes: int = 64) -> bool:
    if not _bounded_research_text(value, maximum_utf8_bytes):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


@dataclass(frozen=True, slots=True)
class ResearchReadPage:
    """D03-owned, auditable read result with explicit completeness proof."""

    outcome: ResearchReadOutcome
    scope: Scope
    query_fingerprint: str
    snapshot_ref: str | None
    ordering: str | None
    terminal_page: bool
    next_cursor: str | None
    items: tuple[Any, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "outcome", ResearchReadOutcome(self.outcome))
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        if not isinstance(self.query_fingerprint, str) or not self.query_fingerprint.strip():
            raise ValueError("Read query fingerprint is required")
        if not isinstance(self.items, tuple):
            raise ValueError("Read page items must be an immutable tuple")
        if self.outcome == ResearchReadOutcome.COMPLETE:
            if not self.snapshot_ref or not self.ordering or not self.terminal_page:
                raise ValueError("COMPLETE requires snapshot, deterministic ordering and terminal-page proof")
            if self.next_cursor is not None:
                raise ValueError("COMPLETE terminal page cannot have a continuation cursor")
        elif self.outcome in {ResearchReadOutcome.DENIED, ResearchReadOutcome.NOT_FOUND,
                              ResearchReadOutcome.UNKNOWN} and self.items:
            raise ValueError("Non-readable outcomes cannot expose records")
        elif self.outcome == ResearchReadOutcome.INCOMPLETE and self.terminal_page:
            raise ValueError("INCOMPLETE cannot claim terminal-page proof")


@dataclass(frozen=True,slots=True)
class ResearchSource:
    source_id:str
    scope:Scope
    name:str
    source_type:ResearchSourceType
    trust_tier:ResearchTrustTier
    source_locator:str
    permitted_use:str
    terms_ref:str
    license_ref:str
    access_policy_ref:str
    robots_policy_ref:str
    retrieval_mode:str
    rate_limit_per_minute:int
    created_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("source_id","name","source_locator","permitted_use","terms_ref","license_ref",
                    "access_policy_ref","robots_policy_ref","retrieval_mode","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        object.__setattr__(self,"source_type",ResearchSourceType(self.source_type))
        object.__setattr__(self,"trust_tier",ResearchTrustTier(self.trust_tier))
        object.__setattr__(self,"retrieval_mode",ResearchRetrievalMode(self.retrieval_mode).value)
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if isinstance(self.rate_limit_per_minute,bool) or not isinstance(self.rate_limit_per_minute,int) or self.rate_limit_per_minute<1:
            raise ValueError("Source rate limit must be a positive integer")
        if self.status in {ResearchStatus.REVIEWED,ResearchStatus.APPROVED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed source requires independent review")
        if self.status==ResearchStatus.APPROVED and not self.owner_approval_ref:
            raise ValueError("Approved source requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchProject:
    project_id:str
    scope:Scope
    title:str
    research_question:str
    decision_context:str
    market:str
    geography:str
    period_start:str
    period_end:str
    methodology:str
    source_ids:tuple[str,...]
    created_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    approval_ref:str|None=None
    version:int=1
    jurisdiction_context:ActivityJurisdictionContext=field(default_factory=ActivityJurisdictionContext.egypt_default)

    def __post_init__(self):
        for key in ("project_id","title","research_question","decision_context","market","geography",
                    "period_start","period_end","methodology","created_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.jurisdiction_context,ActivityJurisdictionContext): raise ValueError("Research activity jurisdiction context required")
        if not isinstance(self.source_ids,tuple) or not self.source_ids or any(not isinstance(x,str) or not x.strip() for x in self.source_ids):
            raise ValueError("Research project requires approved source IDs")
        if len(set(self.source_ids))!=len(self.source_ids): raise ValueError("Research source IDs must be unique")
        if self.period_end<self.period_start: raise ValueError("Research period is invalid")
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if self.status==ResearchStatus.ACTIVE and not self.approval_ref:
            raise ValueError("Active research project requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchEvidence:
    evidence_id:str
    project_id:str
    source_id:str
    scope:Scope
    source_url:str
    publisher:str
    title:str
    published_at:str
    retrieved_at:str
    document_ref:str
    content_hash:str
    source_version:str
    extraction_method:str
    prepared_by:str
    status:ResearchEvidenceStatus=ResearchEvidenceStatus.CAPTURED
    verified_by:str|None=None
    verified_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("evidence_id","project_id","source_id","source_url","publisher","title",
                    "published_at","retrieved_at","document_ref","content_hash","source_version",
                    "extraction_method","prepared_by"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if len(self.content_hash)<32: raise ValueError("Evidence content hash is too short")
        object.__setattr__(self,"status",ResearchEvidenceStatus(self.status))
        if self.status==ResearchEvidenceStatus.VERIFIED and not all((self.verified_by,self.verified_at)):
            raise ValueError("Verified evidence requires independent verifier")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True, slots=True)
class ResearchEvidenceObjectReadReceipt:
    """D03 receipt for a fresh byte-level read-back of one canonical evidence object."""

    evidence_id: str
    evidence_version: int
    project_id: str
    source_id: str
    source_record_version: int
    document_ref: str
    content_hash: str
    size_bytes: int
    scope: Scope
    verifier_id: str
    verification_ref: str
    policy_verification_ref: str
    transfer_authorization_ref: str
    purpose: str
    destination_class: str
    verified_at: str

    def __post_init__(self):
        for key in (
            "evidence_id", "project_id", "source_id", "document_ref",
            "content_hash", "verifier_id", "verification_ref",
            "policy_verification_ref", "transfer_authorization_ref",
            "purpose", "destination_class",
        ):
            value = getattr(self, key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} is required")
        for key in ("evidence_version", "source_record_version", "size_bytes"):
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{key} must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        if not _valid_utc_timestamp(self.verified_at):
            raise ValueError("verified_at must be a valid UTC timestamp")
        digest = self.content_hash.removeprefix("sha256:")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("content_hash must contain a canonical SHA-256 digest")


@dataclass(frozen=True, slots=True)
class ResearchCoverageAssertion:
    """D03-governed, source-version-bound coverage metadata; no evidence bytes."""

    assertion_id: str
    source_id: str
    source_version: int
    assertion_version: int
    scope: Scope
    dimension: ResearchCoverageDimension
    coverage_disposition: ResearchCoverageDisposition
    claim_label: str
    evidence_refs: tuple[str, ...]
    freshness_state: ResearchCoverageFreshness
    created_by: str
    created_at: str
    status: ResearchStatus = ResearchStatus.DRAFT
    canonical_ref: str | None = None
    taxonomy_id: str | None = None
    taxonomy_version: str | None = None
    coverage_period_start: str | None = None
    coverage_period_end: str | None = None
    limitations: str = ""
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    version: int = 1

    def __post_init__(self):
        for key in ("assertion_id", "source_id", "created_by"):
            if not _bounded_research_text(getattr(self, key), 128):
                raise ValueError(f"{key} must be a non-empty identifier of at most 128 UTF-8 bytes")
        if not isinstance(self.scope, Scope):
            raise ValueError("Foundation scope required")
        for key in ("source_version", "assertion_version", "version"):
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{key} must be a positive integer")
        object.__setattr__(self, "dimension", ResearchCoverageDimension(self.dimension))
        object.__setattr__(self, "coverage_disposition", ResearchCoverageDisposition(self.coverage_disposition))
        object.__setattr__(self, "freshness_state", ResearchCoverageFreshness(self.freshness_state))
        object.__setattr__(self, "status", ResearchStatus(self.status))
        if self.status not in {
            ResearchStatus.DRAFT, ResearchStatus.REVIEWED,
            ResearchStatus.APPROVED, ResearchStatus.REJECTED,
        }:
            raise ValueError("Coverage assertion status is outside its lifecycle")
        if not _bounded_research_text(self.claim_label, 512):
            raise ValueError("claim_label must be 1–512 UTF-8 bytes without URLs or control characters")
        if not _bounded_research_text(self.limitations, 2048, allow_empty=True):
            raise ValueError("limitations exceed the bounded metadata contract")
        if not isinstance(self.evidence_refs, tuple) or not 1 <= len(self.evidence_refs) <= 50:
            raise ValueError("Coverage assertion requires 1–50 evidence references")
        if any(not _bounded_research_text(ref, 128) for ref in self.evidence_refs):
            raise ValueError("Evidence references must be bounded opaque identifiers")
        if len(set(self.evidence_refs)) != len(self.evidence_refs):
            raise ValueError("Evidence references must be unique")
        taxonomy_values = (self.canonical_ref, self.taxonomy_id, self.taxonomy_version)
        if any(value is not None for value in taxonomy_values):
            if not all(_bounded_research_text(value, 128) for value in taxonomy_values):
                raise ValueError("Canonical and taxonomy references must be supplied as one bounded tuple")
        if not _valid_utc_timestamp(self.created_at):
            raise ValueError("created_at must be an aware UTC timestamp")
        for key in ("coverage_period_start", "coverage_period_end"):
            value = getattr(self, key)
            if value is not None:
                if not _bounded_research_text(value, 10):
                    raise ValueError(f"{key} must be a valid ISO date")
                try:
                    date.fromisoformat(value)
                except ValueError as exc:
                    raise ValueError(f"{key} must be a valid ISO date") from exc
        if self.coverage_period_start and self.coverage_period_end:
            if date.fromisoformat(self.coverage_period_end) < date.fromisoformat(self.coverage_period_start):
                raise ValueError("Coverage period end cannot precede its start")
        if self.status in {ResearchStatus.REVIEWED, ResearchStatus.APPROVED}:
            if not _bounded_research_text(self.reviewed_by, 128) or not _valid_utc_timestamp(self.reviewed_at):
                raise ValueError("Reviewed coverage assertion requires a reviewer and aware UTC timestamp")
            if self.reviewed_by == self.created_by:
                raise ValueError("Coverage assertion requires independent review")


@dataclass(frozen=True,slots=True)
class ResearchFinding:
    finding_id:str
    project_id:str
    scope:Scope
    claim:str
    claim_type:str
    evidence_refs:tuple[str,...]
    confidence:Decimal
    confidence_rationale:str
    limitations:str
    prepared_by:str
    created_at:str
    status:ResearchFindingStatus=ResearchFindingStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("finding_id","project_id","claim","claim_type","confidence_rationale",
                    "limitations","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.evidence_refs,tuple) or not self.evidence_refs or any(not isinstance(x,str) or not x.strip() for x in self.evidence_refs):
            raise ValueError("Findings require evidence references")
        if len(set(self.evidence_refs))!=len(self.evidence_refs): raise ValueError("Evidence references must be unique")
        if not isinstance(self.confidence,Decimal) or not self.confidence.is_finite() or not Decimal("0")<=self.confidence<=Decimal("1"):
            raise ValueError("Confidence must be a Decimal between 0 and 1")
        object.__setattr__(self,"status",ResearchFindingStatus(self.status))
        if self.status==ResearchFindingStatus.REVIEWED and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed finding requires independent review")
        if self.version<1: raise ValueError("Version must be positive")


@dataclass(frozen=True,slots=True)
class ResearchReport:
    report_id:str
    project_id:str
    scope:Scope
    executive_summary:str
    finding_refs:tuple[str,...]
    methodology:str
    assumptions:str
    limitations:str
    recommendation:str
    prepared_by:str
    created_at:str
    status:ResearchStatus=ResearchStatus.DRAFT
    reviewed_by:str|None=None
    reviewed_at:str|None=None
    owner_approval_ref:str|None=None
    version:int=1

    def __post_init__(self):
        for key in ("report_id","project_id","executive_summary","methodology","assumptions",
                    "limitations","recommendation","prepared_by","created_at"):
            value=getattr(self,key)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{key} is required")
        if not isinstance(self.scope,Scope): raise ValueError("Foundation scope required")
        if not isinstance(self.finding_refs,tuple) or not self.finding_refs or any(not isinstance(x,str) or not x.strip() for x in self.finding_refs):
            raise ValueError("Research report requires reviewed findings")
        object.__setattr__(self,"status",ResearchStatus(self.status))
        if self.status in {ResearchStatus.REVIEWED,ResearchStatus.APPROVED} and not all((self.reviewed_by,self.reviewed_at)):
            raise ValueError("Reviewed report requires independent reviewer")
        if self.status==ResearchStatus.APPROVED and not self.owner_approval_ref:
            raise ValueError("Approved report requires Owner approval")
        if self.version<1: raise ValueError("Version must be positive")


def model_processing_transfer_approval_identity(
    *,
    source_id: str,
    source_version: int,
    scope: Scope,
    project_id: str,
    project_version: int,
    evidence_ids: tuple[str, ...],
    evidence_versions: tuple[int, ...],
    evidence_content_hashes: tuple[str, ...],
    purpose: str,
    destination_class: str,
    policy_verification_ref: str,
    policy_evidence_refs: tuple[str, ...],
    approved_by: str,
    expires_at: str,
) -> str:
    """Stable approval task identity bound to every transfer-relevant field."""
    payload = {
        "source_id": source_id,
        "source_version": source_version,
        "scope": {
            "group_id": scope.group_id,
            "company_id": scope.company_id,
            "business_id": scope.business_id,
        },
        "project_id": project_id,
        "project_version": project_version,
        "evidence_ids": list(evidence_ids),
        "evidence_versions": list(evidence_versions),
        "evidence_content_hashes": list(evidence_content_hashes),
        "purpose": purpose,
        "destination_class": destination_class,
        "policy_verification_ref": policy_verification_ref,
        "policy_evidence_refs": list(policy_evidence_refs),
        "approved_by": approved_by,
        "expires_at": expires_at,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"D03-MPTA-{digest}"


@dataclass(frozen=True, slots=True)
class ModelProcessingTransferApproval:
    """Append-only Owner/reviewer approval for one exact D03 transfer snapshot."""

    approval_id: str
    source_id: str
    source_version: int
    scope: Scope
    project_id: str
    project_version: int
    evidence_ids: tuple[str, ...]
    evidence_versions: tuple[int, ...]
    evidence_content_hashes: tuple[str, ...]
    purpose: str
    destination_class: str
    policy_verification_ref: str
    policy_evidence_refs: tuple[str, ...]
    approved_by: str
    approved_at: str
    approval_ref: str
    expires_at: str
    status: ResearchStatus = ResearchStatus.APPROVED
    version: int = 1

    def __post_init__(self):
        for name in (
            "approval_id", "source_id", "project_id", "purpose",
            "destination_class", "policy_verification_ref", "approved_by",
            "approved_at", "approval_ref", "expires_at",
        ):
            if not _bounded_research_text(getattr(self, name), 256):
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        for name in ("source_version", "project_version", "version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.version != 1:
            raise ValueError("Transfer approvals are append-only version-1 records")
        if self.purpose != "model_processing" or self.destination_class != "unpaid_external_model":
            raise ValueError("Approval purpose and destination must be exact model-processing values")
        evidence_ids = tuple(self.evidence_ids)
        evidence_versions = tuple(self.evidence_versions)
        evidence_content_hashes = tuple(self.evidence_content_hashes)
        policy_evidence_refs = tuple(self.policy_evidence_refs)
        if (
            not evidence_ids or len(evidence_ids) > 50
            or any(not _bounded_research_text(item, 256) for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
        ):
            raise ValueError("Approval requires a bounded exact unique evidence ID tuple")
        if (
            len(evidence_versions) != len(evidence_ids)
            or any(isinstance(item, bool) or not isinstance(item, int) or item < 1
                   for item in evidence_versions)
        ):
            raise ValueError("Approval evidence versions must align with exact evidence IDs")
        if len(evidence_content_hashes) != len(evidence_ids):
            raise ValueError("Approval content hashes must align with exact evidence IDs")
        for content_hash in evidence_content_hashes:
            digest = content_hash.removeprefix("sha256:") if isinstance(content_hash, str) else ""
            if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                raise ValueError("Approval evidence hashes must be lowercase SHA-256 digests")
        if (
            not policy_evidence_refs or len(policy_evidence_refs) > 10
            or any(not _bounded_research_text(item, 256) for item in policy_evidence_refs)
            or len(set(policy_evidence_refs)) != len(policy_evidence_refs)
        ):
            raise ValueError("Approval requires verified policy evidence references")
        if not _valid_utc_timestamp(self.approved_at) or not _valid_utc_timestamp(self.expires_at):
            raise ValueError("Approval timestamps must be aware UTC values")
        if datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(
            self.approved_at.replace("Z", "+00:00")
        ):
            raise ValueError("Approval expiry must follow approval time")
        object.__setattr__(self, "evidence_ids", evidence_ids)
        object.__setattr__(self, "evidence_versions", evidence_versions)
        object.__setattr__(self, "evidence_content_hashes", evidence_content_hashes)
        object.__setattr__(self, "policy_evidence_refs", policy_evidence_refs)
        object.__setattr__(self, "status", ResearchStatus(self.status))
        if self.status is not ResearchStatus.APPROVED:
            raise ValueError("Transfer approval records must be APPROVED")
        if self.approval_id != model_processing_transfer_approval_identity(
            source_id=self.source_id,
            source_version=self.source_version,
            scope=self.scope,
            project_id=self.project_id,
            project_version=self.project_version,
            evidence_ids=self.evidence_ids,
            evidence_versions=self.evidence_versions,
            evidence_content_hashes=self.evidence_content_hashes,
            purpose=self.purpose,
            destination_class=self.destination_class,
            policy_verification_ref=self.policy_verification_ref,
            policy_evidence_refs=self.policy_evidence_refs,
            approved_by=self.approved_by,
            expires_at=self.expires_at,
        ):
            raise ValueError("Approval ID must bind the exact immutable transfer snapshot")


@dataclass(frozen=True, slots=True)
class ModelProcessingTransferApprovalRevocation:
    """Append-only revocation event for one exact transfer approval."""

    revocation_id: str
    approval_id: str
    scope: Scope
    revoked_by: str
    revoked_at: str
    revocation_ref: str
    status: ResearchStatus = ResearchStatus.COMPLETED
    version: int = 1

    def __post_init__(self):
        for name in ("revocation_id", "approval_id", "revoked_by", "revoked_at", "revocation_ref"):
            if not _bounded_research_text(getattr(self, name), 256):
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("Exact Foundation scope is required")
        if not _valid_utc_timestamp(self.revoked_at):
            raise ValueError("Revocation timestamp must be aware UTC")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version != 1:
            raise ValueError("Transfer revocations are append-only version-1 records")
        object.__setattr__(self, "status", ResearchStatus(self.status))
        if self.status is not ResearchStatus.COMPLETED:
            raise ValueError("Transfer revocation records must be COMPLETED")
