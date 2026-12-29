from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_group_api.dependencies import get_trusted_context
from ai_group_api.tia_commercial import register_tia_commercial_routes
from tia.application import TIAResearchIntegrationError, TIAD03ReceiptBindingHistoryItem, TIAD03ReceiptBindingHistoryOutcome
from tia.provenance.d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from tia.research_integration.contracts import D03EvidenceStatus
from group_foundation.models import Scope


def binding():
    return TIAEvidenceD03ReceiptBinding(
        binding_id="BIND-1",
        scope=Scope("GRP-1", company_id="CO-1", business_id="BUS-1"),
        tia_evidence_id="TIA-EV-1",
        d03_evidence_id="D03-EV-1",
        d03_evidence_version=3,
        d03_evidence_status=D03EvidenceStatus.VERIFIED,
        d03_project_id="D03-PROJ-1",
        d03_project_version=2,
        d03_source_id="D03-SRC-1",
        d03_source_record_version=4,
        d03_source_version_label="registry-v4",
        source_url="https://registry.example/company/1",
        document_ref="object://d03/private/evidence/1",
        content_hash="a" * 64,
        size_bytes=4096,
        storage_verifier_id="D03-STORAGE-VERIFIER",
        verification_ref="verification:receipt-1",
        policy_verification_ref="policy:source-1",
        transfer_authorization_ref="transfer:internal-analysis",
        purpose="TIA commercial analysis D03 evidence receipt verification",
        destination_class="TIA_INTERNAL_ANALYSIS",
        verified_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        tia_request_id="REQ-1",
        tia_request_version=2,
        tia_project_link_id="LINK-2",
    )


class FakeTIA:
    def __init__(self, outcome=None, error=None):
        self.outcome = outcome
        self.error = error
        self.calls = []

    def list_counterparty_d03_receipt_bindings_as_owner(self, context, **kwargs):
        self.calls.append((context, kwargs))
        if getattr(context.principal, "principal_id", None) != "OWNER":
            raise PermissionError("Owner required")
        if self.error:
            raise self.error
        return self.outcome


def client_for(tia, context=None):
    app = FastAPI()
    trusted = context or SimpleNamespace(
        principal=SimpleNamespace(principal_id="OWNER", employee_id="EMP-1"),
    )
    app.dependency_overrides[get_trusted_context] = lambda: trusted
    register_tia_commercial_routes(app, tia)
    return TestClient(app)


def test_owner_receipt_binding_history_api_returns_typed_receipt_metadata_only():
    record = binding()
    outcome = TIAD03ReceiptBindingHistoryOutcome(
        request_id="REQ-1", current_request_version=2,
        counterparty_id="CP-1",
        items=(TIAD03ReceiptBindingHistoryItem(record, "CURRENT"),),
        history_complete=True, truncated=False,
    )
    tia = FakeTIA(outcome=outcome)
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/counterparties/CP-1/d03-receipt-bindings?business_id=BUS-1&limit=50",
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["current_request_version"] == 2
    assert body["history_complete"] is True
    assert body["truncated"] is False
    item = body["items"][0]
    assert item["request_link_status"] == "CURRENT"
    assert item["d03_evidence_status"] == "verified"
    assert item["document_ref"] == "object://d03/private/evidence/1"
    assert item["content_hash"] == "a" * 64
    assert item["size_bytes"] == 4096
    assert item["verification_ref"] == "verification:receipt-1"
    assert item["policy_verification_ref"] == "policy:source-1"
    assert item["transfer_authorization_ref"] == "transfer:internal-analysis"
    assert "document_bytes" not in item
    assert "signed_download_url" not in item
    assert tia.calls[0][1] == {
        "request_id": "REQ-1", "counterparty_id": "CP-1",
        "business_id": "BUS-1", "limit": 50,
    }


def test_receipt_binding_history_api_rejects_non_owner():
    tia = FakeTIA(outcome=None)
    employee = SimpleNamespace(
        principal=SimpleNamespace(principal_id="EMPLOYEE", employee_id="EMP-2"),
    )
    response = client_for(tia, employee).get(
        "/api/v1/tia/requests/REQ-1/counterparties/CP-1/d03-receipt-bindings?business_id=BUS-1",
    )
    assert response.status_code == 403
    assert tia.calls == [(employee, {
        "request_id": "REQ-1", "counterparty_id": "CP-1",
        "business_id": "BUS-1", "limit": 200,
    })]


def test_receipt_binding_history_api_reports_unconfigured_repository():
    tia = FakeTIA(error=TIAResearchIntegrationError("repository not configured"))
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/counterparties/CP-1/d03-receipt-bindings?business_id=BUS-1",
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "tia_d03_receipt_binding_history_unavailable"
