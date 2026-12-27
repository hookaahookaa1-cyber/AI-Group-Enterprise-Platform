from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from group_foundation.application import FoundationApplication
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.search_disclosure_approval import (
    SEARCH_DISCLOSURE_APPROVAL_ACTION,
    FoundationSearchDisclosureApprovalWorkflow,
    SearchDisclosureApprovalCase, search_disclosure_approval_request_id,
)
from group_operating_systems.research.foundation_search_disclosure import (
    DeterministicSearchDisclosureApprovalRequestLookup,
    FoundationSearchDisclosureAuthorizationAdapter,
)
from group_operating_systems.research.search_disclosure import (
    AuthorizedSearchRequestClassificationResolver,
    search_request_payload_sha256,
)
from group_operating_systems.research.search_provider import SearchQuery, SearchRequest


NOW = datetime.now(timezone.utc) + timedelta(minutes=5)


@pytest.fixture
def approved_search_disclosure():
    repository = InMemoryRegistryRepository()
    store = InMemoryEvidenceContentStore()
    app = FoundationApplication(repository, evidence_content_store=store)
    app.create_group("G-1", "Group")
    app.create_company("C-1", "G-1", "Company")
    app.create_business("B-1", "G-1", "C-1", "TIA")
    for employee_id in ("EMP-REQUESTER", "EMP-PREPARER", "EMP-REVIEWER"):
        app.create_employee(employee_id, employee_id)
    app.create_permission_definition(
        permission_id=SEARCH_DISCLOSURE_APPROVAL_ACTION,
        description="Owner approval for exact outbound research search disclosure",
        owner_reserved=True, actor_id="OWNER",
    )
    app.transition_permission_definition(
        SEARCH_DISCLOSURE_APPROVAL_ACTION, target="active", actor_id="OWNER",
    )
    app.create_authority_rule(
        rule_id="AR-SEARCH-DISCLOSURE",
        action=SEARCH_DISCLOSURE_APPROVAL_ACTION,
        scope_key="business:B-1", approver_type="OWNER_ONLY",
        independent_review_required=True, actor_id="OWNER",
    )
    app.transition_authority_rule(
        "AR-SEARCH-DISCLOSURE", target="active", actor_id="OWNER",
    )

    request = SearchRequest(
        request_id="REQ-SEARCH-1", request_version=2, plan_digest="plan-digest-2",
        queries=(SearchQuery(
            query_id="query-pl-1",
            query_text="polski producent jabłek eksport",
            language="pl", country_code="PL", country_role="production",
            source_category="producer_packer_exporter",
            country_source_refs=("snapshot:country:PL:v1",),
            language_source_refs=("snapshot:language:pl:v1",),
        ),),
    )
    created = NOW - timedelta(minutes=10)
    approval_request_id = search_disclosure_approval_request_id(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1",
        service_id="search-api", purpose="tia.research.search",
    )
    case = SearchDisclosureApprovalCase(
        authorization_id="AUTH-SEARCH-1",
        approval_request_id=approval_request_id,
        group_id="G-1", company_id="C-1", business_id="B-1",
        actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest,
        payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1",
        service_id="search-api", purpose="tia.research.search",
        effective_classification="public",
        approved_query_ids=("query-pl-1",),
        source_lineage_refs=("snapshot:country:PL:v1", "snapshot:language:pl:v1"),
        created_at=created.isoformat(),
        expires_at=(NOW + timedelta(hours=1)).isoformat(),
    )
    workflow = FoundationSearchDisclosureApprovalWorkflow(app, require_durable_store=False)
    submitted, evidence = workflow.create_and_submit(
        case, requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
    )
    assert submitted.status.value == "submitted"
    app.review_approval_request(
        case.approval_request_id, reviewer_id="EMP-REVIEWER",
        approved=True, reason="Independent review of exact public search payload",
    )
    app.decide_approval_request(
        case.approval_request_id, approver_id="OWNER", approved=True,
        reason="Owner approves this exact provider-bound search disclosure",
    )
    lookup = DeterministicSearchDisclosureApprovalRequestLookup()
    adapter = FoundationSearchDisclosureAuthorizationAdapter(
        repository=repository, owner_id="OWNER",
        evidence_content_reader=app.evidence.read_verified_content,
        approval_request_lookup=lookup, clock=lambda: NOW,
    )
    resolver = AuthorizedSearchRequestClassificationResolver(
        authorization_reader=adapter, authority_verifier=adapter,
        clock=lambda: NOW,
    )
    yield app, repository, store, request, case, evidence, adapter, resolver, lookup


def test_full_foundation_owner_workflow_resolves_only_the_exact_approved_search(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    assert resolver.resolve(
        request, business_id="B-1", actor_id="EMP-REQUESTER",
        task_id="TASK-SEARCH-1", provider_id="public-search",
        provider_version="2.1", service_id="search-api",
    ) == "public"
    assert search_disclosure_approval_request_id(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1",
        service_id="search-api", purpose="tia.research.search",
    ) == case.approval_request_id


def test_changed_query_or_provider_cannot_reuse_foundation_approval(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    changed = replace(request, queries=(replace(
        request.queries[0], query_text="different query",
    ),))
    with pytest.raises(ValueError, match="record is missing"):
        resolver.resolve(
            changed, business_id="B-1", actor_id="EMP-REQUESTER",
            task_id="TASK-SEARCH-1", provider_id="public-search",
            provider_version="2.1", service_id="search-api",
        )
    with pytest.raises(ValueError, match="record is missing"):
        resolver.resolve(
            request, business_id="B-1", actor_id="EMP-REQUESTER",
            task_id="TASK-SEARCH-1", provider_id="another-provider",
            provider_version="2.1", service_id="search-api",
        )


def test_live_evidence_tampering_invalidates_authorization(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    scope = f"approval_request:{case.approval_request_id}"
    stored, created_at = store._objects[(scope, evidence.storage_key)]
    store._objects[(scope, evidence.storage_key)] = (b"tampered approved payload", created_at)
    assert adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    ) is None


def test_retired_foundation_authority_revokes_existing_disclosure(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    authorization = adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    )
    assert authorization is not None
    app.transition_authority_rule(
        "AR-SEARCH-DISCLOSURE", target="retired", actor_id="OWNER",
        reason="Owner retired search disclosure authority",
    )
    assert adapter.verify_authorization(authorization) is False


def test_expired_foundation_disclosure_is_not_resolved(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    expired_adapter = FoundationSearchDisclosureAuthorizationAdapter(
        repository=repository, owner_id="OWNER",
        evidence_content_reader=app.evidence.read_verified_content,
        approval_request_lookup=lookup,
        clock=lambda: NOW + timedelta(hours=2),
    )
    assert expired_adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    ) is not None
    authorization = expired_adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    )
    assert expired_adapter.verify_authorization(authorization) is False


def test_approval_request_scope_and_independent_reviewer_are_revalidated(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    authorization = adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    )
    live = repository.approval_requests[case.approval_request_id]
    repository.update_approval_request(replace(live, reviewer_id="EMP-REQUESTER"))
    assert adapter.verify_authorization(authorization) is False



def test_only_owner_can_revoke_exact_approved_disclosure_and_runtime_observes_revocation(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    authorization = adapter.find_current_authorization(
        business_id="B-1", actor_id="EMP-REQUESTER", task_id="TASK-SEARCH-1",
        request_id=request.request_id, request_version=request.request_version,
        plan_digest=request.plan_digest, payload_sha256=search_request_payload_sha256(request),
        provider_id="public-search", provider_version="2.1", service_id="search-api",
        purpose="tia.research.search",
    )
    workflow = FoundationSearchDisclosureApprovalWorkflow(app, require_durable_store=False)
    from group_foundation.errors import AccessDeniedError
    with pytest.raises(AccessDeniedError, match="configured Owner"):
        workflow.revoke(case.approval_request_id, actor_id="EMP-REVIEWER", reason="not Owner")
    revoked = workflow.revoke(
        case.approval_request_id, actor_id="OWNER", reason="Owner revoked this exact disclosure",
    )
    assert revoked.status.value == "rejected"
    assert adapter.verify_authorization(authorization) is False
    assert any(
        event.action == "search_disclosure_approval.revoke"
        and event.resource_id == case.approval_request_id
        and event.outcome == "revoked"
        for event in repository.audit_events
    )


def test_production_workflow_rejects_ephemeral_evidence_store(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    with pytest.raises(ValueError, match="durable Foundation evidence storage"):
        FoundationSearchDisclosureApprovalWorkflow(app)



def test_rotating_task_id_cannot_create_a_new_locator_for_identical_payload(approved_search_disclosure):
    app, repository, store, request, case, evidence, adapter, resolver, lookup = approved_search_disclosure
    from group_foundation.search_disclosure_approval import search_disclosure_approval_request_id
    rotated = replace(case, task_id="TASK-ROTATED")
    assert search_disclosure_approval_request_id(
        business_id=case.business_id, actor_id=case.actor_id,
        task_id=case.task_id, request_id=case.request_id,
        request_version=case.request_version, plan_digest=case.plan_digest,
        payload_sha256=case.payload_sha256, provider_id=case.provider_id,
        provider_version=case.provider_version, service_id=case.service_id,
        purpose=case.purpose,
    ) == search_disclosure_approval_request_id(
        business_id=rotated.business_id, actor_id=rotated.actor_id,
        task_id=rotated.task_id, request_id=rotated.request_id,
        request_version=rotated.request_version, plan_digest=rotated.plan_digest,
        payload_sha256=rotated.payload_sha256, provider_id=rotated.provider_id,
        provider_version=rotated.provider_version, service_id=rotated.service_id,
        purpose=rotated.purpose,
    )
    workflow = FoundationSearchDisclosureApprovalWorkflow(app, require_durable_store=False)
    with pytest.raises(Exception, match="different payload"):
        workflow.create_and_submit(
            rotated, requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
        )
