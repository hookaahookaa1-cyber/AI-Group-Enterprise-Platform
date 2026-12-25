"""Portable JSON codec for immutable TIA↔D03 receipt bindings."""
from __future__ import annotations

import json
from datetime import datetime

from group_foundation.models import Scope
from tia.research_integration.contracts import D03EvidenceStatus

from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding


def dump_tia_evidence_d03_receipt_binding(item: TIAEvidenceD03ReceiptBinding) -> str:
    if not isinstance(item, TIAEvidenceD03ReceiptBinding):
        raise TypeError("item must be a TIAEvidenceD03ReceiptBinding")
    return json.dumps({
        "binding_id": item.binding_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "tia_evidence_id": item.tia_evidence_id,
        "d03_evidence_id": item.d03_evidence_id,
        "d03_evidence_version": item.d03_evidence_version,
        "d03_evidence_status": item.d03_evidence_status.value,
        "d03_project_id": item.d03_project_id,
        "d03_project_version": item.d03_project_version,
        "tia_request_id": item.tia_request_id,
        "tia_request_version": item.tia_request_version,
        "tia_project_link_id": item.tia_project_link_id,
        "d03_source_id": item.d03_source_id,
        "d03_source_record_version": item.d03_source_record_version,
        "d03_source_version_label": item.d03_source_version_label,
        "source_url": item.source_url,
        "document_ref": item.document_ref,
        "content_hash": item.content_hash,
        "size_bytes": item.size_bytes,
        "storage_verifier_id": item.storage_verifier_id,
        "verification_ref": item.verification_ref,
        "policy_verification_ref": item.policy_verification_ref,
        "transfer_authorization_ref": item.transfer_authorization_ref,
        "purpose": item.purpose,
        "destination_class": item.destination_class,
        "verified_at": item.verified_at.isoformat(),
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def load_tia_evidence_d03_receipt_binding(raw: str) -> TIAEvidenceD03ReceiptBinding:
    data = json.loads(raw)
    scope = data["scope"]
    return TIAEvidenceD03ReceiptBinding(
        binding_id=data["binding_id"],
        scope=Scope(
            scope["group_id"],
            company_id=scope.get("company_id"),
            business_id=scope["business_id"],
        ),
        tia_evidence_id=data["tia_evidence_id"],
        d03_evidence_id=data["d03_evidence_id"],
        d03_evidence_version=data["d03_evidence_version"],
        d03_evidence_status=D03EvidenceStatus(data["d03_evidence_status"]),
        d03_project_id=data["d03_project_id"],
        d03_project_version=data.get("d03_project_version"),
        tia_request_id=data.get("tia_request_id"),
        tia_request_version=data.get("tia_request_version"),
        tia_project_link_id=data.get("tia_project_link_id"),
        d03_source_id=data["d03_source_id"],
        d03_source_record_version=data["d03_source_record_version"],
        d03_source_version_label=data["d03_source_version_label"],
        source_url=data["source_url"],
        document_ref=data["document_ref"],
        content_hash=data["content_hash"],
        size_bytes=data["size_bytes"],
        storage_verifier_id=data["storage_verifier_id"],
        verification_ref=data["verification_ref"],
        policy_verification_ref=data["policy_verification_ref"],
        transfer_authorization_ref=data["transfer_authorization_ref"],
        purpose=data["purpose"],
        destination_class=data["destination_class"],
        verified_at=datetime.fromisoformat(data["verified_at"]),
    )
