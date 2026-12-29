from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_group_api.dependencies import require_csrf
from ai_group_api.tia_research_approvals import register_tia_research_approval_routes
from group_foundation.errors import AccessDeniedError
from group_foundation.models import ApprovalRequestStatus
from group_foundation.search_disclosure_approval import SEARCH_DISCLOSURE_APPROVAL_ACTION


class FakeFoundation:
    def __init__(self, *, action=SEARCH_DISCLOSURE_APPROVAL_ACTION, scope="business:BUS-1"):
        self.record = SimpleNamespace(
            request_id="APR-1", action=action, scope_key=scope,
            evidence_refs=("evidence://approval/1",),
            status=ApprovalRequestStatus.SUBMITTED, approver_id=None,
            decision_reason="", updated_at="2026-12-29T00:00:00Z",
        )
        self.evidence = SimpleNamespace(
            resource_type="approval_request", resource_id="APR-1",
            filename="search-disclosure-approval.json", uploaded_by="EMP-OWNER",
            status="integrity_verified",
        )
        self.repository = SimpleNamespace(
            get_approval_request=lambda request_id: self.record if request_id == "APR-1" else None,
            get_evidence_record_by_ref=lambda evidence_ref: self.evidence
            if evidence_ref == "evidence://approval/1" else None,
        )
        self.calls = []
        self.access = SimpleNamespace(decide_approval_request=self.decide)

    def _require_owner_context(self, context):
        if context.principal.principal_id != "OWNER":
            raise AccessDeniedError("Owner required")
        return context.principal.employee_id

    def decide(self, request_id, *, approver_id, approved, reason):
        self.calls.append((request_id, approver_id, approved, reason))
        self.record.status = ApprovalRequestStatus.APPROVED if approved else ApprovalRequestStatus.REJECTED
        self.record.approver_id = approver_id
        self.record.decision_reason = reason
        return self.record


def build_client(foundation, *, principal_id="OWNER"):
    app = FastAPI()
    context = SimpleNamespace(
        principal=SimpleNamespace(principal_id=principal_id, employee_id="EMP-OWNER"),
    )
    app.dependency_overrides[require_csrf] = lambda: context
    register_tia_research_approval_routes(
        app, SimpleNamespace(foundation=foundation),
    )
    return TestClient(app)


def test_owner_can_decide_exact_business_search_disclosure_through_foundation():
    foundation = FakeFoundation()
    client = build_client(foundation)
    response = client.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": True},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "approved"
    assert foundation.calls == [("APR-1", "OWNER", True, "")]
    assert foundation.record.approver_id == "OWNER"


def test_non_owner_cannot_decide_search_disclosure():
    client = build_client(FakeFoundation(), principal_id="EMPLOYEE-1")
    response = client.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": True},
    )
    assert response.status_code == 403


def test_decision_route_cannot_target_another_business_or_action():
    wrong_business = build_client(FakeFoundation())
    response = wrong_business.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-2",
        json={"approved": True},
    )
    assert response.status_code == 404

    wrong_action = build_client(FakeFoundation(action="legal.execute"))
    response = wrong_action.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": True},
    )
    assert response.status_code == 404


def test_rejection_requires_a_reason_and_does_not_call_foundation_decision():
    foundation = FakeFoundation()
    client = build_client(foundation)
    response = client.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": False},
    )
    assert response.status_code == 422
    assert foundation.calls == []



def test_opaque_or_wrongly_bound_evidence_reference_blocks_decision():
    foundation = FakeFoundation()
    foundation.record.evidence_refs = ("https://example.test/disclosure.json",)
    client = build_client(foundation)
    response = client.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": True},
    )
    assert response.status_code == 409
    assert foundation.calls == []

def test_missing_evidence_blocks_decision_before_foundation_transition():
    foundation = FakeFoundation()
    foundation.record.evidence_refs = ()
    client = build_client(foundation)
    response = client.post(
        "/api/v1/tia/research-disclosures/APR-1/decision?business_id=BUS-1",
        json={"approved": True},
    )
    assert response.status_code == 409
    assert foundation.calls == []
