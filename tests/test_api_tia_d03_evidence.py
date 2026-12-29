from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_group_api.dependencies import get_trusted_context, require_csrf
from ai_group_api.tia_d03_evidence import (
    TIA_D03_EVIDENCE_REVIEW_PURPOSE,
    register_tia_d03_evidence_routes,
)
from group_foundation.models import Scope
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchReadOutcome, ResearchReadPage,
)
from tia.research_integration.link_models import ResearchProjectLink


class FakeTIA:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = []
        self.link_calls = []
        self.research_read_port = object()
        self.research_project_links = object()
        self.link_outcome = None
        self.link_error = None
        self.provenance_outcome = None
        self.provenance_error = None
        self.provenance_calls = []

    def list_current_d03_project_evidence_as(self, context, **kwargs):
        self.calls.append((context, kwargs))
        return self.outcome

    def link_d03_project_as(self, context, **kwargs):
        self.link_calls.append((context, kwargs))
        if self.link_error:
            raise self.link_error
        return self.link_outcome


    def preview_capability_evidence_provenance_as(self, context, **kwargs):
        self.provenance_calls.append((context, kwargs))
        if self.provenance_error:
            raise self.provenance_error
        return self.provenance_outcome


def client_for(tia):
    app = FastAPI()
    context = SimpleNamespace(principal=SimpleNamespace(employee_id="EMP-1"))
    app.dependency_overrides[get_trusted_context] = lambda: context
    app.dependency_overrides[require_csrf] = lambda: context
    register_tia_d03_evidence_routes(app, tia)
    return TestClient(app)


def test_owner_d03_project_link_route_binds_exact_project_and_business():
    scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
    link = ResearchProjectLink(
        "LINK-1", "REQ-1", 2, "PROJ-1", 3, scope, "EMP-OWNER", "2026-12-29T10:00:00Z",
    )
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        project_link=link, page=None,
    ))
    tia.link_outcome = SimpleNamespace(project_link=link, created=True)
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/d03-project-link?business_id=BUS-1",
        headers={"X-Request-ID": "link-correlation"},
        json={"project_id": "PROJ-1"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["created"] is True
    assert response.json()["request_version"] == 2
    assert response.json()["project_id"] == "PROJ-1"
    assert response.json()["project_version"] == 3
    assert tia.link_calls[0][1] == {
        "request_id": "REQ-1", "business_id": "BUS-1",
        "project_id": "PROJ-1", "correlation_id": "link-correlation",
    }


def test_d03_project_link_route_rejects_project_id_whitespace():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="NOT_LINKED",
        project_link=None, page=None,
    ))
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/d03-project-link?business_id=BUS-1",
        json={"project_id": " PROJ-1 "},
    )
    assert response.status_code == 422
    assert tia.link_calls == []


def test_d03_project_link_route_reports_owner_denial():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="NOT_LINKED",
        project_link=None, page=None,
    ))
    tia.link_error = PermissionError("Owner required")
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/d03-project-link?business_id=BUS-1",
        json={"project_id": "PROJ-1"},
    )
    assert response.status_code == 403


def test_d03_project_link_route_requires_configured_read_and_link_ports():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="NOT_LINKED",
        project_link=None, page=None,
    ))
    tia.research_project_links = None
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/d03-project-link?business_id=BUS-1",
        json={"project_id": "PROJ-1"},
    )
    assert response.status_code == 503


def test_d03_evidence_route_returns_safe_metadata_from_exact_linked_page():
    scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
    link = ResearchProjectLink(
        "LINK-1", "REQ-1", 2, "PROJ-1", 3, scope, "EMP-1", "2026-12-29T10:00:00Z",
    )
    evidence = ResearchEvidenceReference(
        "EVD-1", "PROJ-1", "SRC-1", 4, D03EvidenceStatus.VERIFIED, scope,
        "https://registry.example/entity/1", "object://private/document/1",
        "a" * 64, "source-v3", "Official registry", "Company record",
        "2026-12-20", "2026-12-29T10:00:00Z", "D03-REVIEWER", "2026-12-29T10:05:00Z",
    )
    page = ResearchReadPage(
        ResearchReadOutcome.COMPLETE, scope, "query-fingerprint", "snapshot-1",
        "evidence_id ASC", True, None, (evidence,),
    )
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        project_link=link, page=page,
    ))
    client = client_for(tia)
    response = client.get(
        "/api/v1/tia/requests/REQ-1/d03-evidence?business_id=BUS-1&page_size=20&cursor=cursor-1",
        headers={"X-Request-ID": "corr-1"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["link_status"] == "LINKED"
    assert body["request_version"] == 2
    assert body["project_id"] == "PROJ-1"
    assert body["project_version"] == 3
    assert body["page_outcome"] == "complete"
    assert body["read_complete"] is True
    assert body["items"][0]["evidence_id"] == "EVD-1"
    assert body["items"][0]["status"] == "verified"
    assert body["items"][0]["source_url"] == "https://registry.example/entity/1"
    assert "document_ref" not in body["items"][0]
    assert "content_hash" not in body["items"][0]
    assert tia.calls[0][1] == {
        "request_id": "REQ-1", "business_id": "BUS-1",
        "purpose": TIA_D03_EVIDENCE_REVIEW_PURPOSE,
        "correlation_id": "corr-1", "page_size": 20, "cursor": "cursor-1",
    }


def test_d03_evidence_route_reports_missing_runtime_read_ports_as_unavailable():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="NOT_LINKED",
        project_link=None, page=None,
    ))
    tia.research_read_port = None
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/d03-evidence?business_id=BUS-1",
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "D03 evidence read is not configured"


def test_d03_evidence_route_reports_unlinked_without_fabricating_a_project():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="NOT_LINKED",
        project_link=None, page=None,
    ))
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/d03-evidence?business_id=BUS-1",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["link_status"] == "NOT_LINKED"
    assert body["project_id"] is None
    assert body["page_outcome"] is None
    assert body["items"] == []
    assert body["read_complete"] is False


def test_d03_evidence_route_withholds_credential_bearing_source_url():
    scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
    link = ResearchProjectLink(
        "LINK-1", "REQ-1", 1, "PROJ-1", 1, scope, "EMP-1", "2026-12-29T10:00:00Z",
    )
    evidence = ResearchEvidenceReference(
        "EVD-1", "PROJ-1", "SRC-1", 1, D03EvidenceStatus.CAPTURED, scope,
        "https://user:secret@registry.example/company", "object://private/document/1",
        "b" * 64, "source-v1", "Registry", "Company record",
        "2026-12-20", "2026-12-29T10:00:00Z",
    )
    page = ResearchReadPage(
        ResearchReadOutcome.COMPLETE, scope, "query-fingerprint", "snapshot-1",
        "evidence_id ASC", True, None, (evidence,),
    )
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="LINKED",
        project_link=link, page=page,
    ))
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/d03-evidence?business_id=BUS-1",
    )
    assert response.status_code == 200
    assert response.json()["items"][0]["source_url"] is None
    assert "user:secret" not in response.text


def test_d03_denied_read_remains_explicit_and_returns_no_evidence():
    scope = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
    link = ResearchProjectLink(
        "LINK-1", "REQ-1", 1, "PROJ-1", 1, scope, "EMP-1", "2026-12-29T10:00:00Z",
    )
    page = ResearchReadPage(
        ResearchReadOutcome.DENIED, scope, "query-fingerprint", None,
        None, False, None, (),
    )
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=1, link_status="LINKED",
        project_link=link, page=page,
    ))
    response = client_for(tia).get(
        "/api/v1/tia/requests/REQ-1/d03-evidence?business_id=BUS-1",
    )
    assert response.status_code == 200
    assert response.json()["page_outcome"] == "denied"
    assert response.json()["items"] == []
    assert response.json()["read_complete"] is False


def test_capability_provenance_preview_returns_only_exact_d03_metadata_and_never_persists():
    from tia.capabilities.models import CapabilityAssessmentState, CapabilityFamily

    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        project_link=None, page=None,
    ))
    record = SimpleNamespace(
        evidence_id="D03-EV-1", version=3, status=D03EvidenceStatus.VERIFIED,
        source_id="SRC-1", publisher="Official registry", title="Exporter registration",
        published_at="2026-12-20", retrieved_at="2026-12-29T10:00:00Z",
        verified_by="D03-EMP", verified_at="2026-12-29T10:05:00Z",
    )
    source_link = SimpleNamespace(tia_evidence_id="TIA-EV-1", d03_evidence=(record,))
    provenance = SimpleNamespace(
        has_exact_source_evidence=True, source_links=(source_link,),
        warnings=("exact_source_url_link_is_provenance_only",),
    )
    assertion = SimpleNamespace(
        assertion_id="CAPA-PREVIEW-1", counterparty_id="CP-1",
        claim_key="goods_supply.crude_fish_oil",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        assessment_state=CapabilityAssessmentState.UNASSESSED,
    )
    tia.provenance_outcome = SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        page_outcome="complete", assertion=assertion,
        provenance_link=provenance, gaps=(),
    )
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/capability-evidence-provenance?business_id=BUS-1",
        json={
            "counterparty_id": "CP-1", "evidence_id": "TIA-EV-1",
            "family": "goods_supply_manufacture", "activity": "supplies crude fish oil",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["persisted"] is False
    assert body["assessment_state"] == "unassessed"
    assert body["has_exact_source_evidence"] is True
    assert body["source_links"][0]["d03_evidence"][0]["evidence_id"] == "D03-EV-1"
    assert body["source_links"][0]["d03_evidence"][0]["version"] == 3
    assert "document_ref" not in body["source_links"][0]["d03_evidence"][0]
    assert "content_hash" not in body["source_links"][0]["d03_evidence"][0]
    assert tia.provenance_calls[0][1] == {
        "request_id": "REQ-1", "business_id": "BUS-1",
        "counterparty_id": "CP-1", "evidence_id": "TIA-EV-1",
        "family": CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        "activity": "supplies crude fish oil",
        "correlation_id": tia.provenance_calls[0][1]["correlation_id"],
    }


def test_capability_provenance_preview_preserves_incomplete_gap_without_false_match():
    from tia.capabilities.models import CapabilityAssessmentState, CapabilityFamily

    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        project_link=None, page=None,
    ))
    assertion = SimpleNamespace(
        assertion_id="CAPA-PREVIEW-2", counterparty_id="CP-1",
        claim_key="goods_supply.crude_fish_oil",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        assessment_state=CapabilityAssessmentState.UNASSESSED,
    )
    tia.provenance_outcome = SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        page_outcome="incomplete", assertion=assertion,
        provenance_link=None, gaps=("d03_evidence_page_not_complete_terminal_or_exhaustive",),
    )
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/capability-evidence-provenance?business_id=BUS-1",
        json={
            "counterparty_id": "CP-1", "evidence_id": "TIA-EV-1",
            "family": "goods_supply_manufacture", "activity": "supplies crude fish oil",
        },
    )
    assert response.status_code == 200
    assert response.json()["has_exact_source_evidence"] is False
    assert response.json()["source_links"] == []
    assert response.json()["gaps"] == ["d03_evidence_page_not_complete_terminal_or_exhaustive"]


def test_capability_provenance_preview_rejects_unauthorized_tia_or_d03_read():
    tia = FakeTIA(SimpleNamespace(
        request_id="REQ-1", request_version=2, link_status="LINKED",
        project_link=None, page=None,
    ))
    tia.provenance_error = PermissionError("D03 research.read denied")
    response = client_for(tia).post(
        "/api/v1/tia/requests/REQ-1/capability-evidence-provenance?business_id=BUS-1",
        json={
            "counterparty_id": "CP-1", "evidence_id": "TIA-EV-1",
            "family": "goods_supply_manufacture", "activity": "supplies crude fish oil",
        },
    )
    assert response.status_code == 403

