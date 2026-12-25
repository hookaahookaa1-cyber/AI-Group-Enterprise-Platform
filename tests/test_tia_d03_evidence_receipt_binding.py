from datetime import datetime, timezone

import pytest

from group_foundation.models import Scope
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.provenance.d03_receipt_binding import (
    TIAEvidenceD03ReceiptBindingError,
    build_tia_evidence_d03_receipt_binding,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchProjectReference,
    ResearchSourceMetadata,
)
from tia.research_integration.link_models import ResearchProjectLink


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
SOURCE_URL = "https://registry.example/record/1"
DIGEST = "a" * 64


def _tia_evidence(*, scope=SCOPE, source_url=SOURCE_URL):
    return EvidenceItem(
        evidence_id="TIA-EVD-001",
        scope=scope,
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="registry_identity",
        source_url=source_url,
        source_name="Official registry",
        collected_at="2026-12-25T09:00:00Z",
        observation="Registry record captured for review.",
        polarity=EvidencePolarity.SUPPORTS,
    )


def _d03_evidence(*, scope=SCOPE, version=4, source_url=SOURCE_URL, digest=DIGEST):
    return ResearchEvidenceReference(
        evidence_id="D03-EVD-009",
        project_id="D03-PROJECT-001",
        source_id="D03-SOURCE-001",
        version=version,
        status=D03EvidenceStatus.VERIFIED,
        scope=scope,
        source_url=source_url,
        document_ref="foundation-evidence://BUSINESS-1/OBJECT-009",
        content_hash=digest,
        source_version="registry-revision-12",
        publisher="Official Registry",
        title="Company registration record",
        published_at="2026-12-20T00:00:00Z",
        retrieved_at="2026-12-21T00:00:00Z",
    )



def _project(*, project_version=5, scope=SCOPE):
    return ResearchProjectReference(
        project_id="D03-PROJECT-001",
        project_version=project_version,
        status="active",
        scope=scope,
    )


def _project_link(*, project_version=5, request_id="REQ-001", request_version=2, scope=SCOPE):
    return ResearchProjectLink(
        link_id="TIA-D03-LINK-001",
        request_id=request_id,
        request_version=request_version,
        project_id="D03-PROJECT-001",
        project_version=project_version,
        scope=scope,
        created_by="EMP-001",
        created_at="2026-12-25T08:00:00Z",
    )


def _approved_source(*, version=7, scope=SCOPE):
    return ResearchSourceMetadata(
        source_id="D03-SOURCE-001",
        source_version=version,
        status="approved",
        scope=scope,
        trust_tier="official",
        permitted_use="internal_research",
        coverage={},
        metadata_version="source-metadata-v1",
    )


def _receipt(*, scope=SCOPE, evidence_version=4, digest=DIGEST, document_ref="foundation-evidence://BUSINESS-1/OBJECT-009"):
    return D03EvidenceIntegrityReceipt(
        evidence_id="D03-EVD-009",
        evidence_version=evidence_version,
        project_id="D03-PROJECT-001",
        source_id="D03-SOURCE-001",
        source_version=7,
        document_ref=document_ref,
        content_hash=digest,
        size_bytes=812,
        scope=scope,
        storage_verifier_id="foundation-filesystem-reader-v1",
        verification_ref="verification:D03-EVD-009:4",
        policy_verification_ref="policy:approved-source-7",
        transfer_authorization_ref="transfer:owner-approved",
        purpose="model_processing",
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        verified_at=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
    )


def test_binding_preserves_distinct_tia_and_d03_ids_and_exact_receipt_fields():
    binding = build_tia_evidence_d03_receipt_binding(
        "TIA-D03-BIND-001", _tia_evidence(), _d03_evidence(), _project(), _approved_source(), _receipt(),
        request_id="REQ-001", request_version=2, project_link=_project_link(),
    )

    assert binding.binding_id == "TIA-D03-BIND-001"
    assert binding.tia_evidence_id == "TIA-EVD-001"
    assert binding.d03_evidence_id == "D03-EVD-009"
    assert binding.tia_evidence_id != binding.d03_evidence_id
    assert binding.d03_evidence_version == 4
    assert binding.d03_project_version == 5
    assert binding.tia_request_id == "REQ-001"
    assert binding.tia_request_version == 2
    assert binding.tia_project_link_id == "TIA-D03-LINK-001"
    assert binding.d03_evidence_status is D03EvidenceStatus.VERIFIED
    assert binding.d03_source_record_version == 7
    assert binding.d03_source_version_label == "registry-revision-12"
    assert binding.document_ref == "foundation-evidence://BUSINESS-1/OBJECT-009"
    assert binding.content_hash == DIGEST
    assert binding.size_bytes == 812
    assert binding.storage_verifier_id == "foundation-filesystem-reader-v1"
    assert binding.verification_ref == "verification:D03-EVD-009:4"
    assert binding.policy_verification_ref == "policy:approved-source-7"
    assert binding.transfer_authorization_ref == "transfer:owner-approved"
    assert binding.scope == SCOPE


def test_binding_rejects_non_exact_source_url():
    with pytest.raises(TIAEvidenceD03ReceiptBindingError, match="source URLs must match byte-for-byte"):
        build_tia_evidence_d03_receipt_binding(
            "TIA-D03-BIND-002",
            _tia_evidence(source_url=SOURCE_URL + "?tracking=1"),
            _d03_evidence(),
            _project(),
            _approved_source(),
            _receipt(),
            request_id="REQ-001", request_version=2, project_link=_project_link(),
        )


def test_binding_rejects_cross_business_receipt():
    other_scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-OTHER")
    with pytest.raises(TIAEvidenceD03ReceiptBindingError, match="exact Business scope"):
        build_tia_evidence_d03_receipt_binding(
            "TIA-D03-BIND-003",
            _tia_evidence(),
            _d03_evidence(),
            _project(scope=other_scope),
            _approved_source(scope=other_scope),
            _receipt(scope=other_scope),
            request_id="REQ-001", request_version=2,
            project_link=_project_link(scope=other_scope),
        )


@pytest.mark.parametrize(
    "d03,receipt",
    [
        (_d03_evidence(version=4), _receipt(evidence_version=5)),
        (_d03_evidence(digest="b" * 64), _receipt(digest=DIGEST)),
        (_d03_evidence(), _receipt(document_ref="foundation-evidence://BUSINESS-1/OTHER")),
    ],
)
def test_binding_rejects_receipt_drift_from_exact_d03_snapshot(d03, receipt):
    with pytest.raises(TIAEvidenceD03ReceiptBindingError, match="does not match the exact D03 evidence snapshot"):
        build_tia_evidence_d03_receipt_binding(
            "TIA-D03-BIND-004",
            _tia_evidence(),
            d03,
            _project(),
            _approved_source(),
            receipt,
            request_id="REQ-001",
            request_version=2,
            project_link=_project_link(),
        )


def test_binding_rejects_request_or_project_link_version_drift():
    with pytest.raises(TIAEvidenceD03ReceiptBindingError, match="exact request and active D03 project version"):
        build_tia_evidence_d03_receipt_binding(
            "TIA-D03-BIND-006",
            _tia_evidence(),
            _d03_evidence(),
            _project(),
            _approved_source(),
            _receipt(),
            request_id="REQ-001",
            request_version=3,
            project_link=_project_link(request_version=2),
        )


def test_binding_rejects_stale_approved_source_version():
    with pytest.raises(TIAEvidenceD03ReceiptBindingError, match="exact current approved D03 source version"):
        build_tia_evidence_d03_receipt_binding(
            "TIA-D03-BIND-005",
            _tia_evidence(),
            _d03_evidence(),
            _project(),
            _approved_source(version=6),
            _receipt(),
            request_id="REQ-001", request_version=2, project_link=_project_link(),
        )
