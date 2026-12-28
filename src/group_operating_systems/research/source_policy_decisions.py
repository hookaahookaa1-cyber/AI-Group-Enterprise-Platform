"""D03 source-policy decision record contract and fail-closed receipt adapter.

This module supplies typed contracts only. A production deployment must compose
an authoritative immutable decision reader and a cryptographic/Owner-authority
verifier. No local or synthetic implementation is an approval authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol

from group_foundation.models import Scope
from .retrieval_policy import PolicyVerification, SourcePolicyVerificationReceipt


class SourcePolicyDimension(StrEnum):
    TERMS = "terms"
    LICENSE = "license"
    ACCESS = "access"
    ROBOTS = "robots"


class SourcePolicyDecision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class SourcePolicyDimensionDecision:
    """One functionally assessed policy dimension with a content-addressed evidence link."""

    dimension: SourcePolicyDimension
    decision: SourcePolicyDecision
    policy_ref: str
    evidence_ref: str | None
    evidence_sha256: str | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "dimension", SourcePolicyDimension(self.dimension))
        object.__setattr__(self, "decision", SourcePolicyDecision(self.decision))
        if not isinstance(self.policy_ref, str) or not self.policy_ref.strip():
            raise ValueError("policy_ref is required")
        if self.decision is SourcePolicyDecision.APPROVED:
            if not self.evidence_ref or not self.evidence_ref.strip():
                raise ValueError("approved policy dimension requires evidence_ref")
            digest = (self.evidence_sha256 or "").removeprefix("sha256:")
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("approved policy dimension requires a SHA-256 evidence digest")
        elif self.evidence_sha256 is not None:
            digest = self.evidence_sha256.removeprefix("sha256:")
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("evidence_sha256 must be a SHA-256 digest when supplied")


@dataclass(frozen=True, slots=True)
class SourcePolicyDecisionRecord:
    """Immutable, exact-source policy decision; it records an authorized decision and its evidence, not an ungrounded AI opinion."""

    decision_id: str
    source_id: str
    source_version: int
    scope: Scope
    source_locator: str
    permitted_use: str
    retrieval_mode: str
    purpose: str
    dimensions: tuple[SourcePolicyDimensionDecision, ...]
    disposition: SourcePolicyDecision
    decision_actor_id: str
    decision_authority_ref: str
    decided_at: str
    expires_at: str
    record_digest: str
    signature_ref: str

    def __post_init__(self) -> None:
        for name in (
            "decision_id", "source_id", "source_locator", "permitted_use",
            "retrieval_mode", "purpose", "decision_actor_id", "decision_authority_ref",
            "decided_at", "expires_at", "signature_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        object.__setattr__(self, "disposition", SourcePolicyDecision(self.disposition))
        if not isinstance(self.dimensions, tuple) or len(self.dimensions) != 4:
            raise ValueError("exactly four immutable policy dimension decisions are required")
        if any(not isinstance(item, SourcePolicyDimensionDecision) for item in self.dimensions):
            raise ValueError("dimensions must contain typed policy decisions")
        if {item.dimension for item in self.dimensions} != set(SourcePolicyDimension):
            raise ValueError("terms, license, access and robots decisions are all required")
        if len({item.dimension for item in self.dimensions}) != 4:
            raise ValueError("policy dimensions must be unique")
        digest = self.record_digest.removeprefix("sha256:")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("record_digest must be a SHA-256 digest")
        decided = _utc(self.decided_at, "decided_at")
        expires = _utc(self.expires_at, "expires_at")
        if expires <= decided:
            raise ValueError("decision expiry must follow Owner decision time")
        if self.disposition is SourcePolicyDecision.APPROVED and any(
            item.decision is not SourcePolicyDecision.APPROVED for item in self.dimensions
        ):
            raise ValueError("overall APPROVED requires all four dimensions APPROVED")
        if self.disposition is SourcePolicyDecision.REJECTED and not any(
            item.decision is SourcePolicyDecision.REJECTED for item in self.dimensions
        ):
            raise ValueError("overall REJECTED requires at least one rejected dimension")


class SourcePolicyDecisionReader(Protocol):
    """Authoritative append-only D03 decision-record lookup."""

    def find_current_decision(
        self, *, source_id: str, source_version: int, scope: Scope,
        source_locator: str, permitted_use: str, retrieval_mode: str, purpose: str,
    ) -> SourcePolicyDecisionRecord | None: ...


class SourcePolicyDecisionAuthorityVerifier(Protocol):
    """Must verify record digest/signature and Owner authority for this decision."""

    def verify_record(self, record: SourcePolicyDecisionRecord) -> bool: ...


class D03SourcePolicyDecisionReceiptAdapter:
    """Translate an authoritative D03 decision record into the existing receipt contract.

    This adapter is safe only when both injected ports are production-authoritative.
    The adapter itself does not make policy judgments or authenticate signatures.
    """

    def __init__(
        self, *, decision_reader: SourcePolicyDecisionReader,
        authority_verifier: SourcePolicyDecisionAuthorityVerifier, verifier_id: str,
    ) -> None:
        if not isinstance(verifier_id, str) or not verifier_id.strip():
            raise ValueError("verifier_id is required")
        self.decision_reader = decision_reader
        self.authority_verifier = authority_verifier
        self.verifier_id = verifier_id

    def verify_source_policy(
        self, source_locator: str, *, source_id: str, source_version: int,
        scope: Scope, permitted_use: str, retrieval_mode: str, purpose: str,
        terms_ref: str, license_ref: str, access_policy_ref: str,
        robots_policy_ref: str, now: str,
    ) -> SourcePolicyVerificationReceipt:
        current = _utc(now, "now")
        record = self.decision_reader.find_current_decision(
            source_id=source_id, source_version=source_version, scope=scope,
            source_locator=source_locator, permitted_use=permitted_use,
            retrieval_mode=retrieval_mode, purpose=purpose,
        )
        if not isinstance(record, SourcePolicyDecisionRecord):
            raise ValueError("authoritative D03 source-policy decision record is missing")
        expected = (
            source_id, source_version, scope, source_locator, permitted_use,
            retrieval_mode, purpose,
        )
        actual = (
            record.source_id, record.source_version, record.scope, record.source_locator,
            record.permitted_use, record.retrieval_mode, record.purpose,
        )
        if actual != expected:
            raise ValueError("D03 source-policy decision record binding mismatch")
        if not self.authority_verifier.verify_record(record):
            raise ValueError("D03 decision signature or Owner authority is not verified")
        if not (_utc(record.decided_at, "decided_at") <= current < _utc(record.expires_at, "expires_at")):
            raise ValueError("D03 source-policy decision is not current")
        by_dimension = {item.dimension: item for item in record.dimensions}
        expected_refs = {
            SourcePolicyDimension.TERMS: terms_ref,
            SourcePolicyDimension.LICENSE: license_ref,
            SourcePolicyDimension.ACCESS: access_policy_ref,
            SourcePolicyDimension.ROBOTS: robots_policy_ref,
        }
        if any(by_dimension[key].policy_ref != value for key, value in expected_refs.items()):
            raise ValueError("D03 policy reference mismatch")
        if record.disposition is SourcePolicyDecision.APPROVED:
            statuses = {key: PolicyVerification.VERIFIED for key in SourcePolicyDimension}
        elif record.disposition is SourcePolicyDecision.REJECTED:
            statuses = {
                key: (PolicyVerification.REJECTED if by_dimension[key].decision is SourcePolicyDecision.REJECTED
                      else PolicyVerification.UNKNOWN)
                for key in SourcePolicyDimension
            }
        else:
            statuses = {key: PolicyVerification.UNKNOWN for key in SourcePolicyDimension}
        def evidence(key: SourcePolicyDimension) -> str | None:
            item = by_dimension[key]
            return item.evidence_ref if statuses[key] is PolicyVerification.VERIFIED else None
        return SourcePolicyVerificationReceipt(
            verification_ref=record.decision_id, verifier_id=self.verifier_id,
            source_id=record.source_id, source_version=record.source_version,
            scope=record.scope, source_locator=record.source_locator,
            permitted_use=record.permitted_use, retrieval_mode=record.retrieval_mode,
            purpose=record.purpose, terms_ref=terms_ref, license_ref=license_ref,
            access_policy_ref=access_policy_ref, robots_policy_ref=robots_policy_ref,
            terms_verification=statuses[SourcePolicyDimension.TERMS],
            license_verification=statuses[SourcePolicyDimension.LICENSE],
            access_verification=statuses[SourcePolicyDimension.ACCESS],
            robots_verification=statuses[SourcePolicyDimension.ROBOTS],
            terms_evidence_ref=evidence(SourcePolicyDimension.TERMS),
            license_evidence_ref=evidence(SourcePolicyDimension.LICENSE),
            access_evidence_ref=evidence(SourcePolicyDimension.ACCESS),
            robots_evidence_ref=evidence(SourcePolicyDimension.ROBOTS),
            verified_at=record.decided_at, expires_at=record.expires_at,
        )


def _utc(value: str, field_name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp")
    return parsed
