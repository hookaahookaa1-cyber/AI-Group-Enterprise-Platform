from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_group_api.dependencies import get_trusted_context, require_csrf
from ai_group_api.tia_commercial import register_tia_commercial_routes
from group_foundation.models import Scope
from tia.evidence import ClaimAssessment, EvidenceClassification


class FakeTIA:
    def __init__(self):
        self.calls = []
        self.error = None

    def list_counterparty_claim_assessments_as(self, context, **kwargs):
        self.list_calls = getattr(self, "list_calls", [])
        self.list_calls.append((context, kwargs))
        return (ClaimAssessment(
            assessment_id="ASM-1", scope=Scope("GRP-1", "CO-1", "BUS-1"),
            subject_type="counterparty", subject_id="CP-1",
            claim_key="export_capability",
            classification=EvidenceClassification.UNVERIFIED,
            evidence_ids=("EVD-1",), rationale="Owner review remains unverified.",
            assessed_by="EMP-OWNER", assessed_at="2026-12-29T12:00:00+00:00",
        ),)

    def assess_claim_as_owner(self, context, **kwargs):
        self.calls.append((context, kwargs))
        if self.error:
            raise self.error
        return ClaimAssessment(
            assessment_id="ASM-1", scope=kwargs["scope"],
            subject_type=kwargs["subject_type"], subject_id=kwargs["subject_id"],
            claim_key=kwargs["claim_key"], classification=kwargs["classification"],
            evidence_ids=kwargs["evidence_ids"], rationale=kwargs["rationale"],
            assessed_by="EMP-OWNER", assessed_at="2026-12-29T12:00:00+00:00",
        )


def client_for(tia, principal_id="OWNER"):
    app = FastAPI()
    context = SimpleNamespace(
        principal=SimpleNamespace(principal_id=principal_id, employee_id="EMP-OWNER"),
    )
    app.dependency_overrides[get_trusted_context] = lambda: context
    app.dependency_overrides[require_csrf] = lambda: context
    register_tia_commercial_routes(app, tia)
    return TestClient(app)


def payload():
    return {
        "scope": {"group_id": "GRP-1", "company_id": "CO-1", "business_id": "BUS-1"},
        "subject_type": "counterparty", "subject_id": "CP-1",
        "claim_key": "export_capability", "classification": "unverified",
        "evidence_ids": ["EVD-1"],
        "rationale": "Supplier source states export activity; independent verification remains outstanding.",
    }


def test_owner_claim_assessment_route_requires_idempotency_key_and_returns_attribution():
    tia = FakeTIA()
    response = client_for(tia).post(
        "/api/v1/tia/claim-assessments",
        headers={"Idempotency-Key": "owner-assessment-1"}, json=payload(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["assessment_id"] == "ASM-1"
    assert response.json()["assessed_by"] == "EMP-OWNER"
    assert response.json()["classification"] == "unverified"
    assert tia.calls[0][1]["idempotency_key"] == "owner-assessment-1"


def test_claim_assessment_route_requires_idempotency_key():
    response = client_for(FakeTIA()).post(
        "/api/v1/tia/claim-assessments", json=payload(),
    )
    assert response.status_code == 400


def test_claim_assessment_route_maps_non_owner_denial():
    tia = FakeTIA()
    tia.error = PermissionError("Owner required")
    response = client_for(tia, principal_id="EMPLOYEE").post(
        "/api/v1/tia/claim-assessments",
        headers={"Idempotency-Key": "owner-assessment-2"}, json=payload(),
    )
    assert response.status_code == 403

def test_counterparty_claim_assessment_history_route_uses_exact_business_scope():
    tia = FakeTIA()
    response = client_for(tia).get(
        "/api/v1/tia/counterparties/CP-1/claim-assessments?business_id=BUS-1",
    )
    assert response.status_code == 200, response.text
    assert response.json()["count"] == 1
    assert response.json()["items"][0]["assessment_id"] == "ASM-1"
    assert response.json()["items"][0]["assessed_by"] == "EMP-OWNER"
    assert tia.list_calls[0][1] == {
        "counterparty_id": "CP-1", "business_id": "BUS-1", "limit": 200,
    }
