from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
import asyncio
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
    FakeAdapter, FakeClassificationResolver, FakeUsageGuard, make_runtime,
)
from tests.test_tia_research_desk_orchestrator import request as trade_request
from tia.application import TIAApplication
from tia.discovery.country_map import ExplicitCountryConstraint
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.discovery.research_desk import TIAResearchDeskInputs, TIAResearchDeskService
from tia.discovery.search_request import build_group_exploratory_search_request, build_group_search_request
from tia.discovery.research_run_coverage import (
    TIAResearchProviderAttempt, TIAResearchRunCoverage, idempotency_digest,
)
from tia.postgres_runtime import _build_postgres_search_usage_audit


NOW = datetime.now(timezone.utc) + timedelta(minutes=5)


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



def install_retry_prior_coverage(app, request):
    plan = app.plan_country_desk_search_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        correlation_id="retry-disclosure-integration-plan",
    )
    full_request = (
        build_group_search_request(plan.query_handoff.query_plan)
        if plan.query_handoff is not None
        else build_group_exploratory_search_request(plan.exploratory_plan)
    )
    query_ids = tuple(query.query_id for query in full_request.queries)
    attempt = TIAResearchProviderAttempt(
        provider_id="fixture-search", provider_version="1.0", service_id="search-api",
        usage_reservation_id="prior-usage-reservation",
        attempted_query_ids=query_ids, completed_query_ids=(),
        incomplete_query_ids=query_ids, not_started_query_ids=(),
        retryable_query_ids=query_ids,
    )
    prior = TIAResearchRunCoverage(
        run_id="TRUN-RETRY-PRIOR", scope=request.scope,
        request_id=request.request_id, request_version=request.version,
        plan_digest=full_request.plan_digest,
        payload_digest=search_request_payload_sha256(full_request),
        idempotency_key_sha256=idempotency_digest("prior-research-run"),
        planned_query_ids=query_ids, attempted_query_ids=query_ids,
        completed_query_ids=(), incomplete_query_ids=query_ids,
        not_started_query_ids=(), provider_attempts=(attempt,),
        run_status="PARTIAL", created_at=NOW.isoformat(),
        retryable_query_ids=query_ids,
    )

    class CoverageRepository:
        def __init__(self):
            self.runs = [prior]
            self.events = []
            self.after_add = None

        def get_for_business(self, run_id, *, business_id):
            matches = [
                item for item in self.runs
                if item.run_id == run_id and item.scope.business_id == business_id
            ]
            if len(matches) != 1:
                raise ValueError("run not found")
            return matches[0]

        def list_for_business(self, request_id, *, business_id, limit):
            return tuple(
                item for item in self.runs
                if item.request_id == request_id and item.scope.business_id == business_id
            )[:limit]

        def list_attempt_events_for_business(self, run_id, *, business_id, limit=100):
            return tuple(
                item for item in self.events
                if item.run_id == run_id and item.scope.business_id == business_id
            )[:limit]

        def list_attempt_events_for_request(self, request_id, *, business_id, limit=200):
            return tuple(
                item for item in self.events
                if item.request_id == request_id and item.scope.business_id == business_id
            )[:limit]

        def add(self, item):
            self.runs.append(item)
            if self.after_add is not None:
                self.after_add()
            return item

        def append_attempt_event(self, item):
            self.events.append(item)
            return item

    repository = CoverageRepository()
    app.research_run_coverage_repository = repository
    return plan, full_request, prior, query_ids, repository


def install_fallback_runtime(
    app, adapter, *, provider_id="fallback-search", provider_version="1.0",
    foundation=None, lose_settlement_ack=False,
):
    class FallbackAdapter(FakeAdapter):
        pass

    FallbackAdapter.provider_id = provider_id
    FallbackAdapter.provider_version = provider_version
    resolver = AuthorizedSearchRequestClassificationResolver(
        authorization_reader=adapter, authority_verifier=adapter, clock=lambda: NOW,
    )

    class FallbackUsageGuard(FakeUsageGuard):
        def get_policy(self, policy_id, *, business_id):
            return SimpleNamespace(
                provider_id=provider_id, service_id="search-api", business_id=business_id,
            )

        def settle(self, *args, **kwargs):
            settled = super().settle(*args, **kwargs)
            if lose_settlement_ack:
                raise RuntimeError("simulated settlement commit acknowledgement loss")
            return settled

    runtime, provider, _verifier, guard = make_runtime(
        adapter=FallbackAdapter(), guard=FallbackUsageGuard(),
        classification_resolver=resolver,
    )
    if foundation is not None:
        runtime._audit = _build_postgres_search_usage_audit(foundation.repository)
    app.country_desk_search_fallback_runtime = runtime
    app.country_desk_search_fallback_provider_id = provider_id
    app.country_desk_search_fallback_provider_version = provider_version
    return provider, guard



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
    event = next(
        item for item in foundation.repository.audit_events
        if item.action == "tia.research.search_disclosure.prepare"
    )
    assert event.resource_type == "search_disclosure_approval"
    assert event.resource_id == outcome.approval_request_id
    assert event.actor_id == "EMP-REQUESTER"
    assert event.scope_key == f"business:{request.scope.business_id}"
    assert event.outcome == "completed"


def test_disclosure_audit_failure_occurs_after_approval_commit_and_exact_replay_reuses_case(composed_tia_disclosure):
    app, foundation, request, provider, guard, adapter, repository = composed_tia_disclosure
    original_append = foundation.repository.append_audit

    def reject_preparation_audit(event):
        if event.action == "tia.research.search_disclosure.prepare":
            raise RuntimeError("injected search disclosure preparation audit rejection")
        return original_append(event)

    foundation.repository.append_audit = reject_preparation_audit
    try:
        with pytest.raises(RuntimeError, match="injected search disclosure preparation audit rejection"):
            app.prepare_research_desk_search_disclosure_as(
                object(), request_id=request.request_id, business_id=request.scope.business_id,
                idempotency_key="disclosure-audit-failure-1", correlation_id="corr-disclosure-audit-failure-1",
            )
    finally:
        foundation.repository.append_audit = original_append

    # The approval workflow has already created/submitted its exact case before
    # the separate TIA action-audit transaction. A retry must reuse that case.
    replay = app.prepare_research_desk_search_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        idempotency_key="disclosure-audit-failure-1", correlation_id="corr-disclosure-audit-replay-1",
    )
    assert replay.idempotent_replay is True
    assert replay.approval_status == "submitted"
    assert repository.get_approval_request(replay.approval_request_id).status.value == "submitted"
    assert len(repository.evidence_records) == 1
    assert provider.calls == 0
    assert guard.reserve_calls == 0
    events = [
        item for item in foundation.repository.audit_events
        if item.action == "tia.research.search_disclosure.prepare"
    ]
    assert len(events) == 1
    assert events[0].resource_id == replay.approval_request_id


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




def test_retry_disclosure_and_execution_share_exact_subset_task_provider_and_service(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, _repository = composed_tia_disclosure
    _plan, _full_request, prior, query_ids, coverage_repository = install_retry_prior_coverage(app, request)
    fallback_provider, fallback_guard = install_fallback_runtime(app, adapter)

    disclosure = app.prepare_research_desk_retry_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-disclosure-client-key",
        correlation_id="retry-disclosure-exact",
    )
    assert disclosure.approval_status == "submitted"
    assert disclosure.prior_run_id == prior.run_id
    assert tuple(query.query_id for query in disclosure.search_request.queries) == query_ids
    assert disclosure.task_id.startswith("tia-research-retry:")
    assert primary_provider.calls == 0
    assert fallback_provider.calls == 0
    assert primary_guard.reserve_calls == 0
    assert fallback_guard.reserve_calls == 0

    foundation.decide_approval_request(
        disclosure.approval_request_id, approver_id="OWNER", approved=True,
        reason="Owner approves this exact retry subset and fallback provider",
    )
    outcome = asyncio.run(app.run_research_desk_retry_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-execution-client-key",
        correlation_id="retry-execution-exact",
    ))

    assert outcome.coverage_persistence_status == "PERSISTED"
    assert outcome.prior_run_id == prior.run_id
    assert fallback_provider.calls == 1
    assert fallback_guard.reserve_calls == 1
    assert primary_provider.calls == 0
    assert primary_guard.reserve_calls == 0
    child_events = tuple(
        event for event in coverage_repository.events if event.run_id == outcome.run_id
    )
    assert tuple(event.event_type for event in child_events) == ("STARTED", "FINALIZED")
    assert all(event.prior_run_id == prior.run_id for event in child_events)
    assert all(event.provider_id == "fallback-search" for event in child_events)
    assert all(event.provider_version == "1.0" for event in child_events)
    assert all(event.service_id == "search-api" for event in child_events)


def test_retry_recovers_group_settlement_and_tia_finalization_ack_loss_without_replay(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, _repository = composed_tia_disclosure
    _plan, _full_request, prior, query_ids, coverage_repository = install_retry_prior_coverage(app, request)
    fallback_provider, fallback_guard = install_fallback_runtime(
        app, adapter, foundation=foundation, lose_settlement_ack=True,
    )
    disclosure = app.prepare_research_desk_retry_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-ack-disclosure-key",
        correlation_id="retry-ack-disclosure",
    )
    foundation.decide_approval_request(
        disclosure.approval_request_id, approver_id="OWNER", approved=True,
        reason="Owner approves the exact retry subset and fallback provider",
    )

    class CommitAcknowledgementLossRepository:
        def __init__(self, inner):
            self.inner = inner
            self.lose_next_commit_ack = False

        @contextmanager
        def transaction(self):
            with self.inner.transaction():
                yield
            if self.lose_next_commit_ack:
                self.lose_next_commit_ack = False
                raise RuntimeError("simulated TIA finalization commit acknowledgement loss")

        def __getattr__(self, name):
            return getattr(self.inner, name)

    foundation_repository = CommitAcknowledgementLossRepository(foundation.repository)
    foundation.repository = foundation_repository
    coverage_repository.after_add = lambda: setattr(
        foundation_repository, "lose_next_commit_ack", True,
    )

    first = asyncio.run(app.run_research_desk_retry_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-ack-execution-key",
        correlation_id="retry-ack-first-execution",
    ))
    assert first.coverage_persistence_status == "UNAVAILABLE"
    assert first.run_id is None
    assert fallback_provider.calls == 1
    assert fallback_guard.reserve_calls == 1
    assert fallback_guard.settle_calls == 1

    child = next(item for item in coverage_repository.runs if item.prior_run_id == prior.run_id)
    child_events = tuple(
        event for event in coverage_repository.events if event.run_id == child.run_id
    )
    assert tuple(event.event_type for event in child_events) == ("STARTED", "FINALIZED")
    assert child.provider_attempts[-1].usage_reservation_id == child_events[-1].usage_reservation_id
    assert child.provider_attempts[-1].usage_reservation_id in fallback_guard.reservations
    reservation_id = child.provider_attempts[-1].usage_reservation_id
    assert fallback_guard.get_reservation(
        reservation_id, business_id=request.scope.business_id,
    ).status.value == "SETTLED"
    settlement_event_id = f"provider-usage-settled:{reservation_id}"
    settlement_event = fallback_guard.get_provider_usage_audit_outbox_event(
        settlement_event_id, business_id=request.scope.business_id,
    )
    assert settlement_event is not None
    assert settlement_event["provider_id"] == "fallback-search"
    assert settlement_event["service_id"] == "search-api"
    assert settlement_event["provider_request_id"]
    assert settlement_event["provider_receipt_ref"]
    assert settlement_event["cost_basis"]

    replay = asyncio.run(app.run_research_desk_retry_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-ack-execution-key",
        correlation_id="retry-ack-replay",
    ))
    assert replay.run_id == child.run_id
    assert replay.coverage_persistence_status == "REPLAYED_FROM_DURABLE_COVERAGE"
    assert replay.execution is None
    assert fallback_provider.calls == 1
    assert fallback_guard.reserve_calls == 1
    assert fallback_guard.settle_calls == 1
    assert primary_provider.calls == 0
    assert primary_guard.reserve_calls == 0


def test_retry_subset_change_after_owner_approval_is_denied_before_usage_or_provider(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, _repository = composed_tia_disclosure
    _plan, _full_request, prior, query_ids, _coverage_repository = install_retry_prior_coverage(app, request)
    fallback_provider, fallback_guard = install_fallback_runtime(app, adapter)
    assert len(query_ids) >= 1

    disclosure = app.prepare_research_desk_retry_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-disclosure-exact-key",
        correlation_id="retry-disclosure-exact-subset",
    )
    foundation.decide_approval_request(
        disclosure.approval_request_id, approver_id="OWNER", approved=True,
        reason="Owner approves the exact full retry subset",
    )

    changed_subset = query_ids[:-1] if len(query_ids) > 1 else (query_ids[0] + "-changed",)
    with pytest.raises(Exception):
        asyncio.run(app.run_research_desk_retry_as(
            object(), request_id=request.request_id, business_id=request.scope.business_id,
            prior_run_id=prior.run_id, query_ids=changed_subset,
            idempotency_key="retry-execution-changed-subset",
            correlation_id="retry-execution-changed-subset",
        ))
    assert fallback_provider.calls == 0
    assert fallback_guard.reserve_calls == 0
    assert primary_provider.calls == 0
    assert primary_guard.reserve_calls == 0


def test_retry_provider_version_change_after_owner_approval_is_denied_before_usage_or_provider(composed_tia_disclosure):
    app, foundation, request, primary_provider, primary_guard, adapter, _repository = composed_tia_disclosure
    _plan, _full_request, prior, query_ids, _coverage_repository = install_retry_prior_coverage(app, request)
    fallback_provider, fallback_guard = install_fallback_runtime(app, adapter)

    disclosure = app.prepare_research_desk_retry_disclosure_as(
        object(), request_id=request.request_id, business_id=request.scope.business_id,
        prior_run_id=prior.run_id, query_ids=query_ids,
        idempotency_key="retry-disclosure-provider-key",
        correlation_id="retry-disclosure-provider-version",
    )
    foundation.decide_approval_request(
        disclosure.approval_request_id, approver_id="OWNER", approved=True,
        reason="Owner approves fallback provider version 1.0 only",
    )
    app.country_desk_search_fallback_provider_version = "2.0"

    with pytest.raises(Exception):
        asyncio.run(app.run_research_desk_retry_as(
            object(), request_id=request.request_id, business_id=request.scope.business_id,
            prior_run_id=prior.run_id, query_ids=query_ids,
            idempotency_key="retry-execution-provider-version",
            correlation_id="retry-execution-provider-version",
        ))
    assert fallback_provider.calls == 0
    assert fallback_guard.reserve_calls == 0
    assert primary_provider.calls == 0
    assert primary_guard.reserve_calls == 0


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
