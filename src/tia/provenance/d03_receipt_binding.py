"""Explicit TIA EvidenceItem ↔ D03 evidence byte-read receipt binding.

This module creates a consumer-side immutable cross-domain reference. It does
not copy evidence bytes, replace D03 as evidence system of record, authenticate
the original source claim, or authorize external model processing.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from group_foundation.models import Scope
from tia.evidence.models import EvidenceItem
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchProjectReference,
    ResearchSourceMetadata,
)
from tia.research_integration.link_models import ResearchProjectLink
from tia.agents.task_payload_provenance import D03EvidenceIntegrityReceipt


class TIAEvidenceD03ReceiptBindingError(ValueError):
    """TIA, D03 metadata and byte-read receipt do not identify one exact object."""


@dataclass(frozen=True, slots=True)
class TIAEvidenceD03ReceiptBinding:
    """Immutable identity bridge without equating TIA and D03 evidence IDs."""

    binding_id: str
    scope: Scope
    tia_evidence_id: str
    d03_evidence_id: str
    d03_evidence_version: int
    d03_evidence_status: D03EvidenceStatus
    d03_project_id: str
    d03_source_id: str
    d03_source_record_version: int
    d03_source_version_label: str
    source_url: str
    document_ref: str
    content_hash: str
    size_bytes: int
    storage_verifier_id: str
    verification_ref: str
    policy_verification_ref: str
    transfer_authorization_ref: str
    purpose: str
    destination_class: str
    verified_at: datetime
    d03_project_version: int | None = None
    tia_request_id: str | None = None
    tia_request_version: int | None = None
    tia_project_link_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "binding_id", "tia_evidence_id", "d03_evidence_id", "d03_project_id",
            "d03_source_id", "d03_source_version_label", "source_url",
            "document_ref", "content_hash", "storage_verifier_id",
            "verification_ref", "policy_verification_ref",
            "transfer_authorization_ref", "purpose", "destination_class",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation Business scope is required")
        if not isinstance(self.d03_evidence_status, D03EvidenceStatus):
            raise ValueError("d03_evidence_status must preserve the exact D03 evidence state")
        if self.d03_project_version is not None and (
            isinstance(self.d03_project_version, bool)
            or not isinstance(self.d03_project_version, int)
            or self.d03_project_version < 1
        ):
            raise ValueError("d03_project_version must be a positive integer when known")
        request_link_values = (
            self.tia_request_id, self.tia_request_version, self.tia_project_link_id,
        )
        if any(value is not None for value in request_link_values):
            if (
                not isinstance(self.tia_request_id, str) or not self.tia_request_id.strip()
                or isinstance(self.tia_request_version, bool)
                or not isinstance(self.tia_request_version, int)
                or self.tia_request_version < 1
                or not isinstance(self.tia_project_link_id, str)
                or not self.tia_project_link_id.strip()
            ):
                raise ValueError("TIA request and immutable project-link identity must be supplied together")
        for name in ("d03_evidence_version", "d03_source_record_version", "size_bytes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.verified_at, datetime) or self.verified_at.tzinfo is None or self.verified_at.utcoffset() is None:
            raise ValueError("verified_at must be timezone-aware")


def build_tia_evidence_d03_receipt_binding(
    binding_id: str,
    tia_evidence: EvidenceItem,
    d03_evidence: ResearchEvidenceReference,
    d03_project: ResearchProjectReference,
    approved_source: ResearchSourceMetadata,
    receipt: D03EvidenceIntegrityReceipt,
    *,
    request_id: str,
    request_version: int,
    project_link: ResearchProjectLink,
) -> TIAEvidenceD03ReceiptBinding:
    """Bind one TIA source item to one exact D03 record and typed byte-read receipt.

    Matching is exact on source URL, evidence ID/version, project/source,
    document reference, digest and Business scope. TIA and D03 evidence IDs
    remain distinct and are never inferred to be equivalent.
    """
    if not isinstance(tia_evidence, EvidenceItem):
        raise TypeError("tia_evidence must be an EvidenceItem")
    if not isinstance(d03_evidence, ResearchEvidenceReference):
        raise TypeError("d03_evidence must be a ResearchEvidenceReference")
    if not isinstance(d03_project, ResearchProjectReference):
        raise TypeError("d03_project must be the exact active ResearchProjectReference")
    if not isinstance(approved_source, ResearchSourceMetadata):
        raise TypeError("approved_source must be the exact current approved ResearchSourceMetadata")
    if not isinstance(receipt, D03EvidenceIntegrityReceipt):
        raise TypeError("receipt must be a typed D03EvidenceIntegrityReceipt")
    if not isinstance(project_link, ResearchProjectLink):
        raise TypeError("project_link must be the exact immutable TIA ResearchProjectLink")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValueError("request_id is required")
    if isinstance(request_version, bool) or not isinstance(request_version, int) or request_version < 1:
        raise ValueError("request_version must be a positive integer")

    if (
        tia_evidence.scope != d03_evidence.scope
        or tia_evidence.scope != receipt.scope
        or tia_evidence.scope != approved_source.scope
        or tia_evidence.scope != d03_project.scope
        or tia_evidence.scope != project_link.scope
    ):
        raise TIAEvidenceD03ReceiptBindingError("TIA evidence, D03 evidence, approved source and receipt must match the exact Business scope")
    if (
        project_link.request_id != request_id
        or project_link.request_version != request_version
        or project_link.project_id != d03_project.project_id
        or project_link.project_version != d03_project.project_version
    ):
        raise TIAEvidenceD03ReceiptBindingError("TIA project link does not match the exact request and active D03 project version")
    if (
        d03_project.status != "active"
        or d03_project.project_id != d03_evidence.project_id
    ):
        raise TIAEvidenceD03ReceiptBindingError("D03 evidence must belong to the exact active project version")
    if (
        approved_source.source_id != d03_evidence.source_id
        or approved_source.source_version != receipt.source_version
        or approved_source.status != "approved"
    ):
        raise TIAEvidenceD03ReceiptBindingError("Receipt must match the exact current approved D03 source version")
    if tia_evidence.source_url != d03_evidence.source_url:
        raise TIAEvidenceD03ReceiptBindingError("TIA and D03 source URLs must match byte-for-byte")
    expected = (
        d03_evidence.evidence_id, d03_evidence.version, d03_evidence.project_id,
        d03_evidence.source_id, d03_evidence.document_ref, d03_evidence.content_hash,
        d03_evidence.scope,
    )
    actual = (
        receipt.evidence_id, receipt.evidence_version, receipt.project_id,
        receipt.source_id, receipt.document_ref, receipt.content_hash, receipt.scope,
    )
    if actual != expected:
        raise TIAEvidenceD03ReceiptBindingError("D03 byte-read receipt does not match the exact D03 evidence snapshot")

    return TIAEvidenceD03ReceiptBinding(
        binding_id=binding_id,
        scope=tia_evidence.scope,
        tia_evidence_id=tia_evidence.evidence_id,
        d03_evidence_id=d03_evidence.evidence_id,
        d03_evidence_version=d03_evidence.version,
        d03_evidence_status=d03_evidence.status,
        d03_project_id=d03_evidence.project_id,
        d03_source_id=d03_evidence.source_id,
        d03_source_record_version=receipt.source_version,
        d03_source_version_label=d03_evidence.source_version,
        source_url=tia_evidence.source_url,
        document_ref=receipt.document_ref,
        content_hash=receipt.content_hash,
        size_bytes=receipt.size_bytes,
        storage_verifier_id=receipt.storage_verifier_id,
        verification_ref=receipt.verification_ref,
        policy_verification_ref=receipt.policy_verification_ref,
        transfer_authorization_ref=receipt.transfer_authorization_ref,
        purpose=receipt.purpose,
        destination_class=receipt.destination_class,
        verified_at=receipt.verified_at,
        d03_project_version=d03_project.project_version,
        tia_request_id=request_id,
        tia_request_version=request_version,
        tia_project_link_id=project_link.link_id,
    )
