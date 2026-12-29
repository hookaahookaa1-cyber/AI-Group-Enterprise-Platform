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

    def list_current_d03_project_evidence_as(self, context, **kwargs):
        self.calls.append((context, kwargs))
        return self.outcome

    def link_d03_project_as(self, context, **kwargs):
        self.link_calls.append((context, kwargs))
        if self.link_error:
            raise self.link_error
        return self.link_outcome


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
