from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from group_foundation.application import FoundationApplication
from group_foundation.evidence import InMemoryEvidenceContentStore
from group_foundation.models import Scope
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.search_disclosure_approval import SEARCH_DISCLOSURE_APPROVAL_ACTION
from group_operating_systems.research.search_disclosure import (
    AuthorizedSearchRequestClassificationResolver, search_request_payload_sha256,
)
from group_operating_systems.research.foundation_search_disclosure import (
    DeterministicSearchDisclosureApprovalRequestLookup,
    FoundationSearchDisclosureAuthorizationAdapter,
)
from tests.test_research_search_provider_runtime import (
    FakeAdapter, FakeClassificationResolver, make_runtime,
)
from tests.test_tia_research_desk_orchestrator import request as trade_request
from tia.application import TIAApplication
from tia.discovery.country_map import ExplicitCountryConstraint
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import TIAResearchDeskInputs, TIAResearchDeskService


NOW = datetime.now(timezone.utc)


class InputsProvider:
    def load(self, supplied_request, *, now, trusted_context, correlation_id):
        return TIAResearchDeskInputs(
            product_key="fresh-apples",
            explicit_constraints=(ExplicitCountryConstraint(
                country_code="PL", country_name="Poland",
                role="production", rationale="User-approved source-country research scope",
            ),),
            country_market_evidence=(),
            exploratory_signals=(),
            localized_terms=(LocalizedQueryTerms(
                language="pl",
                product_terms=("jabłka",),
                supplier_terms=("producent", "eksporter"),
                source_category_terms=((
                    "producer_packer_exporter", ("eksporter owoców",),
                ),),
            ),),
            commodity_categories=("fresh_fruit",),
            source_categories=("producer_packer_exporter",),
            localized_country_names=(),
            catalogue_profiles=(),
            catalogue_sources=(),
        )


@pytest.fixture
def composed_tia_disclosure():
    repository = InMemoryRegistryRepository()
    evidence_store = InMemoryEvidenceContentStore()
    foundation = FoundationApplication(repository, evidence_content_store=evidence_store)
    scope = Scope(group_id="group-1", company_id="company-1", business_id="business-1")
    foundation.create_group(scope.group_id, "Group")
    foundation.create_company(scope.company_id, scope.group_id, "Company")
    foundation.create_business(scope.business_id, scope.group_id, scope.company_id, "TIA")
    foundation.create_employee("EMP-REQUESTER", "Requester")
    foundation.create_permission_definition(
        permission_id=SEARCH_DISCLOSURE_APPROVAL_ACTION,
        description="Owner approval for exact outbound research search disclosure",
        owner_reserved=True, actor_id="OWNER",
    )
    foundation.transition_permission_definition(
        SEARCH_DISCLOSURE_APPROVAL_ACTION, target="active", actor_id="OWNER",
    )
    foundation.create_authority_rule(
        rule_id="AR-SEARCH-DISCLOSURE",
        action=SEARCH_DISCLOSURE_APPROVAL_ACTION,
        scope_key=f"business:{scope.business_id}",
        approver_type="OWNER_ONLY", independent_review_required=True,
        actor_id="OWNER",
    )
    foundation.transition_authority_rule(
        "AR-SEARCH-DISCLOSURE", target="active", actor_id="OWNER",
    )
    request = trade_request(scope=scope, version=4)
    trade_requests = SimpleNamespace(
        get_for_business=lambda request_id, business_id: request,
    )
    lookup = DeterministicSearchDisclosureApprovalRequestLookup()
    adapter = FoundationSearchDisclosureAuthorizationAdapter(
        repository=repository, owner_id="OWNER",
        evidence_content_reader=foundation.evidence.read_verified_content,
        approval_request_lookup=lookup, clock=lambda: NOW,
    )
    resolver = AuthorizedSearchRequestClassificationResolver(
        authorization_reader=adapter, authority_verifier=adapter, clock=lambda: NOW,
    )
    runtime, provider, verifier, guard = make_runtime(classification_resolver=resolver)
    app = TIAApplication(
        foundation,
        trade_requests=trade_requests,
        counterparties=object(), evidence=object(), discovery=object(),
        verification=object(), website_inspection=object(),
        research_desk_service=TIAResearchDeskService(InputsProvider()),
        country_desk_search_runtime=runtime,
        country_desk_search_provider_id="fixture-search",
        country_desk_search_provider_version="1.0",
        search_disclosure_require_durable_store=False,
        clock=lambda: NOW,
    )
    app._authorize_business = lambda context, permission, business_id: "EMP-REQUESTER"
    yield app, foundation, request, provider, guard, adapter, repository


def test_tia_prepares_exact_provider_bound_foundation_approval_without_invoking_search(composed_tia_disclosure):
    app, foundation, request, provider, guard, adapter, repository = composed_tia_disclosure
    outcome = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-prepare-1", correlation_id="corr-disclosure-1",
    )
    assert outcome.approval_status == "submitted"
    assert outcome.search_request.request_id == request.request_id
    assert outcome.search_request.request_version == request.version
    assert outcome.search_request.queries
    assert outcome.evidence_ref.startswith("evidence://")
    assert outcome.expires_at
    assert provider.calls == 0
    assert guard.reserve_calls == 0
    approval = repository.get_approval_request(outcome.approval_request_id)
    assert approval.action == SEARCH_DISCLOSURE_APPROVAL_ACTION
    assert approval.status.value == "submitted"
    assert len(approval.evidence_refs) == 1
    evidence = repository.get_evidence_record_by_ref(outcome.evidence_ref)
    payload = foundation.evidence.read_verified_content(evidence.evidence_id).decode("utf-8")
    assert "query_text" in payload
    assert "jabłka" in payload
    assert "idempotency_key_sha256" in payload


def test_pending_foundation_review_blocks_provider_invocation_and_usage_reservation(composed_tia_disclosure):
    import asyncio
    from group_operating_systems.research.search_provider_runtime import ResearchSearchInvocationError

    app, foundation, request, provider, guard, adapter, repository = composed_tia_disclosure
    outcome = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-prepare-2", correlation_id="corr-disclosure-2",
    )
    with pytest.raises(ResearchSearchInvocationError, match="classification could not be resolved"):
        asyncio.run(app.run_research_desk_as(
            object(), request_id=request.request_id,
            business_id=request.scope.business_id,
            idempotency_key="disclosure-prepare-2",
            correlation_id="corr-disclosure-run-2",
        ))
    assert provider.calls == 0
    assert guard.reserve_calls == 0
    assert adapter.find_current_authorization(
        business_id=request.scope.business_id,
        actor_id="EMP-REQUESTER",
        task_id=outcome.task_id,
        request_id=outcome.search_request.request_id,
        request_version=outcome.search_request.request_version,
        plan_digest=outcome.search_request.plan_digest,
        payload_sha256=search_request_payload_sha256(outcome.search_request),
        provider_id="fixture-search", provider_version="1.0",
        service_id="search-api", purpose="tia.research.search",
    ) is None


def test_tia_disclosure_preparation_replays_same_foundation_request_for_same_idempotency_key(composed_tia_disclosure):
    app, foundation, request, provider, guard, adapter, repository = composed_tia_disclosure
    first = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-replay-1", correlation_id="corr-disclosure-replay-1",
    )
    second = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-replay-1", correlation_id="corr-disclosure-replay-2",
    )
    assert second.approval_request_id == first.approval_request_id
    assert second.evidence_ref == first.evidence_ref
    assert second.task_id == first.task_id
    assert second.idempotent_replay is True
    assert len(repository.evidence_records) == 1
    assert provider.calls == 0
    assert guard.reserve_calls == 0



def test_fallback_subset_disclosure_binds_only_selected_queries_and_never_invokes_provider(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, repository = composed_tia_disclosure

    class FallbackAdapter(FakeAdapter):
        provider_id = "fallback-search"

    fallback_runtime, fallback_provider, _, fallback_guard = make_runtime(
        adapter=FallbackAdapter(), classification_resolver=FakeClassificationResolver("public"),
    )
    app.country_desk_search_fallback_runtime = fallback_runtime
    app.country_desk_search_fallback_provider_id = "fallback-search"
    app.country_desk_search_fallback_provider_version = "1.0"

    full_plan = app.plan_country_desk_search_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        correlation_id="corr-subset-plan",
    )
    from tia.discovery.search_request import build_group_search_request
    full_request = build_group_search_request(full_plan.query_handoff.query_plan)
    selected_id = full_request.queries[0].query_id
    outcome = app.prepare_research_desk_fallback_subset_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        query_ids=(selected_id,), idempotency_key="fallback-subset-disclosure-1",
        correlation_id="corr-subset-disclosure-1",
    )

    assert len(outcome.search_request.queries) == 1
    assert outcome.search_request.queries[0].query_id == selected_id
    assert outcome.search_request.plan_digest != full_request.plan_digest
    assert outcome.approval_status == "submitted"
    assert outcome.evidence_ref.startswith("evidence://")
    approval = repository.get_approval_request(outcome.approval_request_id)
    evidence = repository.get_evidence_record_by_ref(outcome.evidence_ref)
    payload = foundation.evidence.read_verified_content(evidence.evidence_id).decode("utf-8")
    assert approval.status.value == "submitted"
    assert '"provider_id":"fallback-search"' in payload
    assert selected_id in payload
    assert primary_provider.calls == 0
    assert fallback_provider.calls == 0
    assert primary_guard.reserve_calls == 0
    assert fallback_guard.reserve_calls == 0


def test_fallback_subset_disclosure_rejects_unknown_or_duplicate_query_ids(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, repository = composed_tia_disclosure

    class FallbackAdapter(FakeAdapter):
        provider_id = "fallback-search"

    fallback_runtime, fallback_provider, _, fallback_guard = make_runtime(
        adapter=FallbackAdapter(), classification_resolver=FakeClassificationResolver("public"),
    )
    app.country_desk_search_fallback_runtime = fallback_runtime
    app.country_desk_search_fallback_provider_id = "fallback-search"
    app.country_desk_search_fallback_provider_version = "1.0"

    with pytest.raises(ValueError, match="selected from the current Research Desk plan"):
        app.prepare_research_desk_fallback_subset_disclosure_as(
            object(), request_id=request.request_id, business_id=request.scope.business_id,
            query_ids=("not-a-planned-query",), idempotency_key="fallback-subset-invalid-1",
            correlation_id="corr-subset-invalid-1",
        )
    with pytest.raises(ValueError, match="must not contain duplicates"):
        app.prepare_research_desk_fallback_subset_disclosure_as(
            object(), request_id=request.request_id, business_id=request.scope.business_id,
            query_ids=("same-query", "same-query"), idempotency_key="fallback-subset-invalid-2",
            correlation_id="corr-subset-invalid-2",
        )
    assert not repository.approval_requests
    assert primary_provider.calls == 0
    assert fallback_provider.calls == 0
    assert primary_guard.reserve_calls == 0
    assert fallback_guard.reserve_calls == 0


def test_rotating_idempotency_key_cannot_reopen_identical_disclosure_payload(composed_tia_disclosure):
    app, foundation, request, provider, guard, adapter, repository = composed_tia_disclosure
    first = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-denied-attempt-1", correlation_id="corr-denied-1",
    )
    with pytest.raises(Exception, match="different payload"):
        app.prepare_research_desk_search_disclosure_as(
            object(), request_id=request.request_id, business_id=request.scope.business_id,
            idempotency_key="disclosure-denied-attempt-2", correlation_id="corr-denied-2",
        )
    assert repository.get_approval_request(first.approval_request_id).status.value == "submitted"
    assert provider.calls == 0
    assert guard.reserve_calls == 0


def test_dual_provider_disclosure_preparation_creates_separate_exact_provider_cases(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, repository = composed_tia_disclosure

    class FallbackAdapter(FakeAdapter):
        provider_id = "fallback-search"

    fallback_runtime, fallback_provider, _, fallback_guard = make_runtime(
        adapter=FallbackAdapter(), classification_resolver=FakeClassificationResolver("public"),
    )
    app.country_desk_search_fallback_runtime = fallback_runtime
    app.country_desk_search_fallback_provider_id = "fallback-search"
    app.country_desk_search_fallback_provider_version = "1.0"

    outcome = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="dual-disclosure-prepare", correlation_id="corr-dual-disclosure",
    )

    assert outcome.approval_status == "submitted"
    assert len(outcome.additional_provider_preparations) == 1
    fallback_case = outcome.additional_provider_preparations[0]
    assert fallback_case["provider_id"] == "fallback-search"
    assert fallback_case["service_id"] == fallback_runtime.service_id
    assert fallback_case["approval_status"] == "submitted"
    assert fallback_provider.calls == 0
    assert primary_provider.calls == 0
    assert primary_guard.reserve_calls == 0
    assert fallback_guard.reserve_calls == 0

    fallback_approval = repository.get_approval_request(fallback_case["approval_request_id"])
    assert fallback_approval.status.value == "submitted"
    fallback_evidence = repository.get_evidence_record_by_ref(fallback_case["evidence_ref"])
    payload = foundation.evidence.read_verified_content(fallback_evidence.evidence_id).decode("utf-8")
    assert '"provider_id":"fallback-search"' in payload
    assert outcome.search_request.queries
