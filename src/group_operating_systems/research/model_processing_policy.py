"""D03-owned authorization contract for model-processing provider transfer.

This is a domain/port contract only. It does not implement a production
authorizer, classify TIA payloads, or authorize any live provider invocation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol

from group_foundation.models import Scope
from .retrieval_policy import SourcePolicyVerificationReceipt


MODEL_PROCESSING_PURPOSE = "model_processing"
UNPAID_EXTERNAL_MODEL_DESTINATION = "unpaid_external_model"


class ProviderTransferDisposition(StrEnum):
    DENY = "deny"
    ALLOW = "allow"


@dataclass(frozen=True, slots=True)
class ModelProcessingSourceAuthorization:
    """Trusted decision bound to one exact source, project and evidence snapshot."""

    authorization_ref: str
    authorizer_id: str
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
    disposition: ProviderTransferDisposition
    policy_verification_ref: str
    verified_evidence_refs: tuple[str, ...]
    issued_at: str
    expires_at: str

    def __post_init__(self) -> None:
        for name in (
            "authorization_ref", "authorizer_id", "source_id", "purpose",
            "destination_class", "policy_verification_ref", "issued_at", "expires_at",
            "project_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if isinstance(self.project_version, bool) or not isinstance(self.project_version, int) or self.project_version < 1:
            raise ValueError("project_version must be a positive integer")
        try:
            evidence_ids = tuple(self.evidence_ids)
            evidence_versions = tuple(self.evidence_versions)
            evidence_content_hashes = tuple(self.evidence_content_hashes)
        except TypeError as exc:
            raise ValueError("exact evidence identity, version and digest tuples are required") from exc
        if (
            not evidence_ids or len(evidence_ids) > 50
            or any(not isinstance(item, str) or not item.strip() for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
        ):
            raise ValueError("exact unique evidence IDs are required")
        if (
            len(evidence_versions) != len(evidence_ids)
            or any(isinstance(item, bool) or not isinstance(item, int) or item < 1
                   for item in evidence_versions)
        ):
            raise ValueError("exact positive evidence versions must align with evidence IDs")
        if len(evidence_content_hashes) != len(evidence_ids):
            raise ValueError("exact evidence content hashes must align with evidence IDs")
        for content_hash in evidence_content_hashes:
            digest = content_hash.removeprefix("sha256:") if isinstance(content_hash, str) else ""
            if (
                not isinstance(content_hash, str) or not content_hash.strip()
                or len(digest) != 64
                or any(char not in "0123456789abcdef" for char in digest)
            ):
                raise ValueError("evidence content hashes must be exact lowercase SHA-256 digests")
        object.__setattr__(self, "evidence_ids", evidence_ids)
        object.__setattr__(self, "evidence_versions", evidence_versions)
        object.__setattr__(self, "evidence_content_hashes", evidence_content_hashes)
        object.__setattr__(self, "disposition", ProviderTransferDisposition(self.disposition))
        refs = tuple(self.verified_evidence_refs)
        if not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise ValueError("verified evidence references are required")
        if len(set(refs)) != len(refs):
            raise ValueError("verified evidence references must be unique")
        object.__setattr__(self, "verified_evidence_refs", refs)
        issued = _parse_utc(self.issued_at, "issued_at")
        expires = _parse_utc(self.expires_at, "expires_at")
        if expires <= issued:
            raise ValueError("authorization expiry must follow issuance")

    def permits(
        self,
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
        policy_receipt: SourcePolicyVerificationReceipt,
        now: str,
    ) -> bool:
        """Return true only for a live ALLOW matching the exact verified policy."""
        if not isinstance(policy_receipt, SourcePolicyVerificationReceipt):
            return False
        try:
            requested_evidence_ids = tuple(evidence_ids)
            requested_evidence_versions = tuple(evidence_versions)
            requested_evidence_content_hashes = tuple(evidence_content_hashes)
        except TypeError:
            return False
        if (
            self.disposition is not ProviderTransferDisposition.ALLOW
            or purpose != MODEL_PROCESSING_PURPOSE
            or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
            or self.purpose != purpose
            or self.destination_class != destination_class
            or (self.source_id, self.source_version, self.scope)
            != (source_id, source_version, scope)
            or self.project_id != project_id
            or self.project_version != project_version
            or self.evidence_ids != requested_evidence_ids
            or self.evidence_versions != requested_evidence_versions
            or self.evidence_content_hashes != requested_evidence_content_hashes
            or self.policy_verification_ref != policy_receipt.verification_ref
            or (policy_receipt.source_id, policy_receipt.source_version, policy_receipt.scope)
            != (source_id, source_version, scope)
            or policy_receipt.purpose != purpose
        ):
            return False
        if any(
            status.value != "verified"
            for status in (
                policy_receipt.terms_verification,
                policy_receipt.license_verification,
                policy_receipt.access_verification,
                policy_receipt.robots_verification,
            )
        ):
            return False
        if not set((
            policy_receipt.terms_evidence_ref,
            policy_receipt.license_evidence_ref,
            policy_receipt.access_evidence_ref,
            policy_receipt.robots_evidence_ref,
        )).issubset(set(self.verified_evidence_refs)):
            return False
        try:
            current = _parse_utc(now, "now")
            issued = _parse_utc(self.issued_at, "issued_at")
            expires = _parse_utc(self.expires_at, "expires_at")
        except (TypeError, ValueError, AttributeError):
            return False
        try:
            policy_verified = _parse_utc(policy_receipt.verified_at, "policy_receipt.verified_at")
            policy_expires = _parse_utc(policy_receipt.expires_at, "policy_receipt.expires_at")
        except (TypeError, ValueError, AttributeError):
            return False
        return (
            issued <= current < expires
            and policy_verified <= current < policy_expires
        )

    def covers_evidence_object(
        self, *, evidence_id: str, evidence_version: int,
        project_id: str, project_version: int, content_hash: str,
    ) -> bool:
        """Check one byte-read target is inside this exact batch authorization."""
        if project_id != self.project_id or project_version != self.project_version:
            return False
        try:
            index = self.evidence_ids.index(evidence_id)
        except ValueError:
            return False
        return (
            self.evidence_versions[index] == evidence_version
            and self.evidence_content_hashes[index] == content_hash
        )


class ModelProcessingSourceAuthorizer(Protocol):
    """Trusted D03 port; must revalidate source and evidence at point of use.

    Implementations must authenticate the caller, read the exact current source
    version and project/scope, verify independently VERIFIED evidence belongs
    to that source/version/project, and return the exact ordered evidence IDs,
    versions and SHA-256 digests covered by the decision. It must obtain a fresh
    SourcePolicyVerificationReceipt for model_processing and explicitly decide
    provider transfer. Missing or ambiguous transfer policy MUST produce DENY.
    Reference presence alone is never evidence verification.
    """

    def authorize_model_processing_source(
        self,
        trusted_context: object,
        *,
        source_id: str,
        source_version: int,
        scope: Scope,
        project_id: str,
        project_version: int,
        evidence_ids: tuple[str, ...],
        evidence_versions: tuple[int, ...],
        evidence_content_hashes: tuple[str, ...],
        destination_class: str,
        correlation_id: str,
    ) -> ModelProcessingSourceAuthorization:
        """Return a typed ALLOW/DENY result for the exact requested identity."""
        ...


def _parse_utc(value: str, field_name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp")
    return parsed
