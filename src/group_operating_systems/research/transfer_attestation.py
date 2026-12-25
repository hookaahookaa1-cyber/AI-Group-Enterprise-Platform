"""Immutable, provider-neutral D03 transfer-decision attestation snapshots.

Records prove only that a typed synthetic/test decision was captured against an
exact source/project/evidence snapshot. They are not signatures, Owner approvals,
production authorizations, or permission to transfer bytes.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum

from group_foundation.models import Scope
from .models import ResearchEvidenceObjectReadReceipt
from .model_processing_policy import (
    MODEL_PROCESSING_PURPOSE,
    ModelProcessingSourceAuthorization,
    ProviderTransferDisposition,
)
from .retrieval_policy import SourcePolicyVerificationReceipt


class TransferAttestationStatus(StrEnum):
    RECORDED = "recorded"


@dataclass(frozen=True, slots=True)
class ModelProcessingTransferAttestation:
    attestation_id: str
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
    issued_at: str
    expires_at: str
    attested_by_principal_id: str
    attested_by_employee_id: str
    attested_at: str
    correlation_id: str
    status: TransferAttestationStatus = TransferAttestationStatus.RECORDED
    version: int = 1

    def __post_init__(self) -> None:
        for name in (
            "attestation_id", "authorization_ref", "authorizer_id", "source_id",
            "project_id", "purpose", "destination_class", "policy_verification_ref",
            "issued_at", "expires_at", "attested_by_principal_id",
            "attested_by_employee_id", "attested_at", "correlation_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not all((
            self.scope.group_id, self.scope.company_id, self.scope.business_id,
        )):
            raise ValueError("exact Group/Company/Business scope is required")
        for name in ("source_version", "project_version", "version"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        ids = tuple(self.evidence_ids)
        versions = tuple(self.evidence_versions)
        hashes = tuple(self.evidence_content_hashes)
        if not ids or len(ids) > 50 or len(set(ids)) != len(ids):
            raise ValueError("bounded unique evidence IDs are required")
        if any(not isinstance(value, str) or not value.strip() for value in ids):
            raise ValueError("evidence IDs must be non-empty text")
        if len(versions) != len(ids) or any(
            isinstance(value, bool) or not isinstance(value, int) or value < 1
            for value in versions
        ):
            raise ValueError("evidence versions must align with exact evidence IDs")
        if len(hashes) != len(ids):
            raise ValueError("evidence hashes must align with exact evidence IDs")
        for value in hashes:
            digest = value.removeprefix("sha256:") if isinstance(value, str) else ""
            if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                raise ValueError("evidence hashes must be lowercase SHA-256 digests")
        object.__setattr__(self, "evidence_ids", ids)
        object.__setattr__(self, "evidence_versions", versions)
        object.__setattr__(self, "evidence_content_hashes", hashes)
        object.__setattr__(self, "disposition", ProviderTransferDisposition(self.disposition))
        object.__setattr__(self, "status", TransferAttestationStatus(self.status))
        if self.status is not TransferAttestationStatus.RECORDED or self.version != 1:
            raise ValueError("transfer attestations are immutable version-1 records")
        for field_name in ("issued_at", "expires_at", "attested_at"):
            parsed = datetime.fromisoformat(getattr(self, field_name).replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
                raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp")
        if datetime.fromisoformat(self.expires_at.replace("Z", "+00:00")) <= datetime.fromisoformat(self.issued_at.replace("Z", "+00:00")):
            raise ValueError("attestation expiry must follow issuance")

    @classmethod
    def from_authorization(
        cls, authorization: ModelProcessingSourceAuthorization, *,
        attestation_id: str, principal_id: str, employee_id: str,
        attested_at: str, correlation_id: str,
    ) -> "ModelProcessingTransferAttestation":
        if not isinstance(authorization, ModelProcessingSourceAuthorization):
            raise TypeError("typed D03 model-processing authorization is required")
        if authorization.disposition is not ProviderTransferDisposition.ALLOW:
            raise ValueError("only an exact ALLOW decision can be attested")
        return cls(
            attestation_id=attestation_id,
            authorization_ref=authorization.authorization_ref,
            authorizer_id=authorization.authorizer_id,
            source_id=authorization.source_id,
            source_version=authorization.source_version,
            scope=authorization.scope,
            project_id=authorization.project_id,
            project_version=authorization.project_version,
            evidence_ids=authorization.evidence_ids,
            evidence_versions=authorization.evidence_versions,
            evidence_content_hashes=authorization.evidence_content_hashes,
            purpose=authorization.purpose,
            destination_class=authorization.destination_class,
            disposition=authorization.disposition,
            policy_verification_ref=authorization.policy_verification_ref,
            issued_at=authorization.issued_at,
            expires_at=authorization.expires_at,
            attested_by_principal_id=principal_id,
            attested_by_employee_id=employee_id,
            attested_at=attested_at,
            correlation_id=correlation_id,
        )


class ModelProcessingTransferAttestationVerifier:
    """Pure verifier; does not authenticate the attestor or authorize a transfer."""

    @staticmethod
    def verify(
        attestation: ModelProcessingTransferAttestation,
        authorization: ModelProcessingSourceAuthorization,
        policy_receipt: SourcePolicyVerificationReceipt,
        *,
        now: str,
    ) -> bool:
        if not isinstance(attestation, ModelProcessingTransferAttestation):
            return False
        if not isinstance(authorization, ModelProcessingSourceAuthorization):
            return False
        try:
            issued_at = datetime.fromisoformat(authorization.issued_at.replace("Z", "+00:00"))
            expires_at = datetime.fromisoformat(authorization.expires_at.replace("Z", "+00:00"))
            attested_at = datetime.fromisoformat(attestation.attested_at.replace("Z", "+00:00"))
            current_time = datetime.fromisoformat(now.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError):
            return False
        if not (issued_at <= attested_at <= expires_at and attested_at <= current_time):
            return False
        if (
            attestation.authorization_ref != authorization.authorization_ref
            or attestation.authorizer_id != authorization.authorizer_id
            or attestation.source_id != authorization.source_id
            or attestation.source_version != authorization.source_version
            or attestation.scope != authorization.scope
            or attestation.project_id != authorization.project_id
            or attestation.project_version != authorization.project_version
            or attestation.evidence_ids != authorization.evidence_ids
            or attestation.evidence_versions != authorization.evidence_versions
            or attestation.evidence_content_hashes != authorization.evidence_content_hashes
            or attestation.purpose != MODEL_PROCESSING_PURPOSE
            or attestation.purpose != authorization.purpose
            or attestation.destination_class != authorization.destination_class
            or attestation.disposition is not ProviderTransferDisposition.ALLOW
            or attestation.policy_verification_ref != authorization.policy_verification_ref
            or attestation.issued_at != authorization.issued_at
            or attestation.expires_at != authorization.expires_at
        ):
            return False
        return authorization.permits(
            source_id=authorization.source_id,
            source_version=authorization.source_version,
            scope=authorization.scope,
            project_id=authorization.project_id,
            project_version=authorization.project_version,
            evidence_ids=authorization.evidence_ids,
            evidence_versions=authorization.evidence_versions,
            evidence_content_hashes=authorization.evidence_content_hashes,
            purpose=authorization.purpose,
            destination_class=authorization.destination_class,
            policy_receipt=policy_receipt,
            now=now,
        )


    @staticmethod
    def verify_read_receipt(
        attestation: ModelProcessingTransferAttestation,
        receipt: ResearchEvidenceObjectReadReceipt,
        *,
        now: str,
    ) -> bool:
        """Bind one exact D03 byte-read receipt to its immutable transfer snapshot."""
        if (
            not isinstance(attestation, ModelProcessingTransferAttestation)
            or not isinstance(receipt, ResearchEvidenceObjectReadReceipt)
            or attestation.status is not TransferAttestationStatus.RECORDED
            or attestation.disposition is not ProviderTransferDisposition.ALLOW
        ):
            return False
        try:
            issued_at = datetime.fromisoformat(attestation.issued_at.replace("Z", "+00:00"))
            expires_at = datetime.fromisoformat(attestation.expires_at.replace("Z", "+00:00"))
            verified_at = datetime.fromisoformat(receipt.verified_at.replace("Z", "+00:00"))
            current_time = datetime.fromisoformat(now.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError):
            return False
        if any(
            value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value)
            for value in (issued_at, expires_at, verified_at, current_time)
        ):
            return False
        if not (issued_at <= verified_at <= expires_at and verified_at <= current_time):
            return False
        try:
            evidence_index = attestation.evidence_ids.index(receipt.evidence_id)
        except ValueError:
            return False
        expected_hash = attestation.evidence_content_hashes[evidence_index].removeprefix("sha256:")
        actual_hash = receipt.content_hash.removeprefix("sha256:")
        return (
            receipt.evidence_version == attestation.evidence_versions[evidence_index]
            and receipt.source_id == attestation.source_id
            and receipt.source_record_version == attestation.source_version
            and receipt.project_id == attestation.project_id
            and receipt.scope == attestation.scope
            and actual_hash == expected_hash
            and receipt.transfer_authorization_ref == attestation.authorization_ref
            and receipt.policy_verification_ref == attestation.policy_verification_ref
            and receipt.purpose == attestation.purpose == MODEL_PROCESSING_PURPOSE
            and receipt.destination_class == attestation.destination_class
            and bool(receipt.document_ref.strip())
            and bool(receipt.verifier_id.strip())
            and bool(receipt.verification_ref.strip())
            and receipt.size_bytes > 0
        )
