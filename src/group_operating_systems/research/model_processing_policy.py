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
    """Trusted, exact-source decision for one model-processing destination."""

    authorization_ref: str
    authorizer_id: str
    source_id: str
    source_version: int
    scope: Scope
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
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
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
        purpose: str,
        destination_class: str,
        policy_receipt: SourcePolicyVerificationReceipt,
        now: str,
    ) -> bool:
        """Return true only for a live ALLOW matching the exact verified policy."""
        if not isinstance(policy_receipt, SourcePolicyVerificationReceipt):
            return False
        if (
            self.disposition is not ProviderTransferDisposition.ALLOW
            or purpose != MODEL_PROCESSING_PURPOSE
            or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
            or self.purpose != purpose
            or self.destination_class != destination_class
            or (self.source_id, self.source_version, self.scope)
            != (source_id, source_version, scope)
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
        return issued <= current < expires


class ModelProcessingSourceAuthorizer(Protocol):
    """Trusted D03 port; must revalidate source and evidence at point of use.

    Implementations must authenticate the caller, read the exact current source
    version and project/scope, verify independently VERIFIED evidence belongs
    to that source/version, obtain a fresh SourcePolicyVerificationReceipt for
    model_processing, and explicitly decide provider transfer. Missing or
    ambiguous transfer policy MUST produce DENY. Reference presence alone is
    never evidence verification.
    """

    def authorize_model_processing_source(
        self,
        trusted_context: object,
        *,
        source_id: str,
        source_version: int,
        scope: Scope,
        evidence_ids: tuple[str, ...],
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
