"""Authorized TIA application composition for governed Country Desk search."""
import asyncio
import unittest
from datetime import datetime
from contextlib import contextmanager
from types import SimpleNamespace

from group_operating_systems.research.search_provider_runtime import SearchProviderInvocation
from group_operating_systems.research.search_provider import SearchLead, SearchResponse
from group_foundation.models import Scope
from tests.test_research_search_provider_runtime import FakeAdapter, make_runtime
from tests.test_tia_country_desk_search_execution import handoff
from tests.test_tia_research_desk_orchestrator import request as research_request, localized_terms
from tests.test_tia_country_evidence_projection import NOW, records
from tia.discovery.country_map import CountryLocalizedName, CountryMarketSignal, ExplicitCountryConstraint
from tia.discovery.research_desk import CountryMarketEvidenceBundle, TIAResearchDeskInputs, TIAResearchDeskService
from tia.application import TIAApplication, TIAResearchIntegrationError
from tia.requests.models import TradeRequestStatus


class TransactionProbeRepository:
    def __init__(self):
        self.active = False
        self.transactions = 0

    @contextmanager
    def transaction(self):
        if self.active:
            raise AssertionError("nested transaction not expected")
        self.active = True
        self.transactions += 1
        try:
            yield
        finally:
            self.active = False


class TransactionAwareCountryDeskAdapter(FakeAdapter):
    def __init__(self, repository):
        super().__init__()
        self.repository = repository

    def search_with_usage(self, request, *, attempt_id):
        if self.repository.active:
            raise AssertionError("external provider call must not run inside the TIA/Foundation DB transaction")
        self.calls += 1
        query = request.queries[0]
        from group_operating_systems.research.search_provider import SearchLead, SearchResponse
        response = SearchResponse(
            provider_id=self.provider_id,
            provider_version=self.provider_version,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest,
            completed_at="2026-12-26T13:00:00Z",
            results=(SearchLead(
                query_id=query.query_id, rank=1,
                url="https://example.pl/apples", title="Apple producer",
                snippet="Public lead only.", observed_at="2026-12-26T12:59:00Z",
            ),),
            attempted_query_ids=(query.query_id,),
            completed_query_ids=(query.query_id,),
            usage_units=1,
            partial=True,
        )
        return SearchProviderInvocation(response=response, usage_evidence={"opaque": "proof"})


class TIAApplicationCountryDeskSearchTests(unittest.TestCase):
    def build_application(
        self, *, runtime=None, provider_id=None, provider_version=None,
        research_desk_service=None, trade_request=None,
    ):
        repository = TransactionProbeRepository()
        request = trade_request or SimpleNamespace(
            request_id="REQ-EXEC-1", version=4,
            scope=Scope("GRP-1", "COMP-1", "business-1"),
            status=TradeRequestStatus.IN_DISCOVERY,
        )
        request_scope = getattr(request, "scope", Scope("GRP-1", "COMP-1", "business-1"))
        repository.get_business = lambda business_id: (
            SimpleNamespace(
                group_id=request_scope.group_id,
                company_id=request_scope.company_id,
                business_id=request_scope.business_id,
            )
            if business_id == request_scope.business_id else None
        )
        trade_requests = SimpleNamespace(
            get_for_business=lambda request_id, business_id: request,
        )
        foundation = SimpleNamespace(repository=repository)
        app = TIAApplication(
            foundation,
            trade_requests=trade_requests,
            counterparties=object(), evidence=object(), discovery=object(),
            verification=object(), website_inspection=object(),
            country_desk_search_runtime=runtime,
            country_desk_search_provider_id=provider_id,
            country_desk_search_provider_version=provider_version,
            research_desk_service=research_desk_service,
            clock=lambda: datetime.fromisoformat("2026-12-26T12:00:00+00:00"),
        )
        app._authorize_business = lambda context, permission, business_id: "EMP-OWNER"
        audit_events = []
        app._audit = lambda *args: audit_events.append(args)
        return app, repository, audit_events

    def test_application_uses_governed_runtime_and_keeps_external_call_outside_database_uow(self):
        repository = TransactionProbeRepository()
        adapter = TransactionAwareCountryDeskAdapter(repository)
        runtime, _, _, guard = make_runtime(adapter=adapter)
        app, repository, audit_events = self.build_application(
            runtime=runtime,
            provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
        )
        # The application owns the exact repository used by the provider probe.
        adapter.repository = repository
        result = asyncio.run(app.run_country_desk_search_as(
            SimpleNamespace(), request_id="REQ-EXEC-1", business_id="business-1",
            handoff=handoff(), idempotency_key="search-key-1",
            correlation_id="corr-1",
        ))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(result.coverage.planned_query_count, 2)
        self.assertEqual(result.coverage.partial, True)
        self.assertEqual(result.usage_status, "SETTLED")
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(repository.transactions, 2)
        self.assertFalse(repository.active)
        self.assertEqual(audit_events[0][1], "tia.discovery.run")
        self.assertEqual(audit_events[0][2], "country_desk_search")

    def test_postgres_composition_injects_only_explicit_governed_provider_binding(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
        from ai_group_platform.provider_execution import GovernedProviderExecutor

        class Connection:
            def cursor(self):
                return None

            def transaction(self):
                return None

        connection = Connection()
        foundation_repository = SimpleNamespace(
            connection=connection,
            get_business=lambda business_id: SimpleNamespace(group_id="GRP-1", company_id="COMP-1"),
            append_audit=lambda event: None,
            list_audit_events=lambda **filters: (),
        )
        foundation = SimpleNamespace(repository=foundation_repository)
        runtime, _, _, _ = make_runtime(invocation_guard=lambda **identity: None)
        pg_guard = PostgreSQLProviderUsageGuard.__new__(PostgreSQLProviderUsageGuard)
        pg_guard._connection = connection
        pg_guard._approval_verifier = None
        runtime._executor = GovernedProviderExecutor(pg_guard)
        service = TIAResearchDeskService(SimpleNamespace(load=lambda request, *, now: None))
        composition = build_postgres_tia_composition(
            connection,
            foundation_application=foundation,
            country_desk_search_runtime=runtime,
            country_desk_search_provider_id="fixture-search",
            country_desk_search_provider_version="1.0",
            research_desk_service=service,
        )
        self.assertIs(composition.tia_application.country_desk_search_runtime, runtime)
        self.assertEqual(composition.tia_application.country_desk_search_provider_id, "fixture-search")
        self.assertEqual(composition.tia_application.country_desk_search_provider_version, "1.0")
        self.assertIs(composition.tia_application.research_desk_service, service)

    def test_run_research_desk_builds_plan_then_executes_governed_search(self):
        class AllQueryAdapter(TransactionAwareCountryDeskAdapter):
            def search_with_usage(self, request, *, attempt_id):
                if self.repository.active:
                    raise AssertionError("external search must run outside database UoW")
                self.calls += 1
                results = tuple(SearchLead(
                    query_id=query.query_id, rank=1,
                    url=f"https://example.pl/{index}",
                    title="Polish apple producer",
                    snippet="Public search lead only.",
                    observed_at="2026-12-26T12:59:00Z",
                ) for index, query in enumerate(request.queries))
                response = SearchResponse(
                    provider_id=self.provider_id,
                    provider_version=self.provider_version,
                    request_id=request.request_id,
                    request_version=request.request_version,
                    plan_digest=request.plan_digest,
                    completed_at="2026-12-26T13:00:00Z",
                    results=results,
                    attempted_query_ids=tuple(query.query_id for query in request.queries),
                    completed_query_ids=tuple(query.query_id for query in request.queries),
                    usage_units=len(request.queries),
                    partial=False,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"opaque": "proof"})

        source, evidence, finding, claim = records()
        inputs = TIAResearchDeskInputs(
            product_key="fresh-apples",
            explicit_constraints=(ExplicitCountryConstraint(
                "EG", "Egypt", "destination", "User specified destination",
            ),),
            country_market_evidence=(CountryMarketEvidenceBundle(
                claim, source, evidence, finding,
            ),),
            exploratory_signals=(),
            localized_terms=localized_terms(),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
            localized_country_names=(
                CountryLocalizedName("PL", "pl", "Polska"),
                CountryLocalizedName("EG", "pl", "Egipt"),
            ),
            catalogue_profiles=(),
            catalogue_sources=(),
        )
        service = TIAResearchDeskService(
            SimpleNamespace(load=lambda request, *, now, trusted_context, correlation_id: inputs)
        )
        trade_request = research_request()
        adapter = AllQueryAdapter(TransactionProbeRepository())
        runtime, _, _, guard = make_runtime(adapter=adapter)
        app, repository, audit_events = self.build_application(
            runtime=runtime,
            provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
            research_desk_service=service,
            trade_request=trade_request,
        )
        adapter.repository = repository
        outcome = asyncio.run(app.run_research_desk_as(
            SimpleNamespace(), request_id=trade_request.request_id,
            business_id=trade_request.scope.business_id,
            idempotency_key="research-desk-key-1", correlation_id="corr-1",
        ))
        self.assertEqual(outcome.plan.disposition, "READY")
        self.assertEqual(outcome.plan.query_count, 4)
        self.assertEqual(outcome.plan.source_target_count, 0)
        self.assertIsNotNone(outcome.execution)
        self.assertEqual(outcome.execution.coverage.attempted_query_count, 4)
        self.assertEqual(outcome.execution.usage_status, "SETTLED")
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(repository.transactions, 4)
        self.assertFalse(repository.active)
        self.assertEqual(audit_events[0][2], "country_desk_research_plan")
        self.assertEqual(audit_events[1][2], "country_desk_search")

    def test_research_desk_execution_uses_stable_task_idempotency_across_client_keys(self):
        inputs = TIAResearchDeskInputs(
            product_key="fresh-apples", explicit_constraints=(), country_market_evidence=(),
            exploratory_signals=(), localized_terms=localized_terms(),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
            localized_country_names=(), catalogue_profiles=(), catalogue_sources=(),
        )
        service = TIAResearchDeskService(
            SimpleNamespace(load=lambda request, *, now, trusted_context, correlation_id: inputs)
        )
        trade_request = research_request()

        class AllQueryAdapter(FakeAdapter):
            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                query_ids = tuple(query.query_id for query in request.queries)
                results = tuple(SearchLead(
                    query_id=query.query_id, rank=1,
                    url=f"https://example.com/{query.query_id}", title="Public lead",
                    snippet="Public listing", observed_at=NOW,
                ) for query in request.queries)
                response = SearchResponse(
                    provider_id=self.provider_id, provider_version=self.provider_version,
                    request_id=request.request_id, request_version=request.request_version,
                    plan_digest=request.plan_digest, completed_at=NOW,
                    results=results, attempted_query_ids=query_ids,
                    completed_query_ids=query_ids, usage_units=len(query_ids), partial=False,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"signed": attempt_id})

        adapter = AllQueryAdapter()
        runtime, _, _, guard = make_runtime(adapter=adapter)
        app, repository, audit_events = self.build_application(
            runtime=runtime, provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
            research_desk_service=service, trade_request=trade_request,
        )
        first = asyncio.run(app.run_research_desk_as(
            SimpleNamespace(), request_id=trade_request.request_id,
            business_id=trade_request.scope.business_id,
            idempotency_key="client-key-first", correlation_id="corr-first",
        ))
        self.assertIsNotNone(first.execution)
        with self.assertRaisesRegex(AssertionError, "duplicate reservation"):
            asyncio.run(app.run_research_desk_as(
                SimpleNamespace(), request_id=trade_request.request_id,
                business_id=trade_request.scope.business_id,
                idempotency_key="client-key-different", correlation_id="corr-second",
            ))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.reserve_calls, 2)

    def test_ambiguous_user_target_country_runs_exploratory_search_without_promoting_ai_hypotheses(self):
        hypothesis = CountryMarketSignal(
            product_key="fresh-apples", country_code="IT", country_name="Italy",
            role="production", evidence_state="AI_INFERRED",
            rationale="Unverified hypothesis",
        )
        inputs = TIAResearchDeskInputs(
            product_key="fresh-apples", explicit_constraints=(),
            country_market_evidence=(), exploratory_signals=(hypothesis,),
            localized_terms=localized_terms(), commodity_categories=("fresh_fruit",),
            source_categories=("business_registry", "producer_packer_exporter"),
            localized_country_names=(), catalogue_profiles=(), catalogue_sources=(),
        )
        service = TIAResearchDeskService(SimpleNamespace(
            load=lambda request, *, now, trusted_context, correlation_id: inputs,
        ))

        class AllQueryAdapter(FakeAdapter):
            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                results = tuple(SearchLead(
                    query_id=query.query_id, rank=1,
                    url="https://example.com/lead/" + str(index),
                    title="Public business lead",
                    snippet="Public listing; not verified.",
                    observed_at="2026-12-26T12:59:00Z",
                ) for index, query in enumerate(request.queries))
                response = SearchResponse(
                    provider_id=self.provider_id, provider_version=self.provider_version,
                    request_id=request.request_id, request_version=request.request_version,
                    plan_digest=request.plan_digest, completed_at="2026-12-26T13:00:00Z",
                    results=results,
                    attempted_query_ids=tuple(query.query_id for query in request.queries),
                    completed_query_ids=tuple(query.query_id for query in request.queries),
                    usage_units=len(request.queries),
                    partial=False,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"opaque": "proof"})

        adapter = AllQueryAdapter()
        runtime, _, _, guard = make_runtime(adapter=adapter)
        trade_request = research_request()
        app, repository, audit_events = self.build_application(
            runtime=runtime, provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
            research_desk_service=service, trade_request=trade_request,
        )
        outcome = asyncio.run(app.run_research_desk_as(
            SimpleNamespace(), request_id=trade_request.request_id,
            business_id=trade_request.scope.business_id,
            idempotency_key="research-desk-key-2", correlation_id="corr-2",
        ))
        self.assertEqual(outcome.plan.disposition, "NO_SELECTED_COUNTRY_ROLES")
        self.assertIsNone(outcome.plan.query_handoff)
        self.assertIsNotNone(outcome.plan.exploratory_plan)
        self.assertGreater(len(outcome.plan.exploratory_plan.queries), 0)
        self.assertIsNotNone(outcome.execution)
        self.assertEqual(outcome.execution.coverage.planned_query_count, len(outcome.plan.exploratory_plan.queries))
        self.assertEqual(outcome.execution.coverage.attempted_query_count, len(outcome.plan.exploratory_plan.queries))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(audit_events[1][2], "exploratory_country_desk_search")
        self.assertFalse(repository.active)

    def test_application_fails_closed_when_governed_runtime_is_not_configured(self):
        app, _, _ = self.build_application()
        with self.assertRaises(TIAResearchIntegrationError):
            asyncio.run(app.run_country_desk_search_as(
                SimpleNamespace(), request_id="REQ-EXEC-1", business_id="business-1",
                handoff=handoff(), idempotency_key="search-key-1",
                correlation_id="corr-1",
            ))

    def test_application_rejects_stale_handoff_before_provider_reservation(self):
        runtime, adapter, _, guard = make_runtime()
        app, _, _ = self.build_application(
            runtime=runtime,
            provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
        )
        stale = handoff()
        from dataclasses import replace
        stale = replace(stale, query_plan=replace(stale.query_plan, request_version=3))
        with self.assertRaisesRegex(ValueError, "exact current trade request version"):
            asyncio.run(app.run_country_desk_search_as(
                SimpleNamespace(), request_id="REQ-EXEC-1", business_id="business-1",
                handoff=stale, idempotency_key="search-key-1",
                correlation_id="corr-1",
            ))
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(guard.reserve_calls, 0)


if __name__ == "__main__":
    unittest.main()
