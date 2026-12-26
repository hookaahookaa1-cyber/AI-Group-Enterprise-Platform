"""Authenticated request-to-adaptive-research-desk application tests."""
import asyncio
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from group_foundation.models import Scope
from group_operating_systems.research.search_provider import SearchLead, SearchResponse
from group_operating_systems.research.search_provider_runtime import SearchProviderInvocation
from tests.test_research_search_provider_runtime import FakeAdapter, make_runtime
from tia.application import TIAApplication
from tia.discovery.country_map import CountryLocalizedName, ExplicitCountryConstraint
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.requests.models import (
    BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus,
)


class TransactionProbeRepository:
    def __init__(self):
        self.active = False
        self.transactions = 0

    @contextmanager
    def transaction(self):
        if self.active:
            raise AssertionError("unexpected nested transaction")
        self.active = True
        self.transactions += 1
        try:
            yield
        finally:
            self.active = False


class AllQueriesAdapter(FakeAdapter):
    def __init__(self, repository):
        super().__init__()
        self.repository = repository

    def search_with_usage(self, request, *, attempt_id):
        if self.repository.active:
            raise AssertionError("provider call must run outside the TIA database transaction")
        self.calls += 1
        query_ids = tuple(query.query_id for query in request.queries)
        first = request.queries[0]
        response = SearchResponse(
            provider_id=self.provider_id,
            provider_version=self.provider_version,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest,
            completed_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            results=(SearchLead(
                query_id=first.query_id, rank=1,
                url="https://example.pl/public-producer",
                title="Public producer lead",
                snippet="Discovery lead only; not a verified supplier.",
                observed_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            ),),
            attempted_query_ids=query_ids,
            completed_query_ids=query_ids,
            partial=False,
        )
        return SearchProviderInvocation(response=response, usage_evidence={"opaque": "proof"})


def request(*, version=4):
    return TradeRequest(
        request_id="REQ-AUTO-DESK-1",
        scope=Scope("group-1", company_id="company-1", business_id="business-1"),
        title="Source fresh apples",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements(
            product_name="Fresh apples",
            grade_or_intended_use="Premium export grade",
            other_requirements=("No bruising", "Cold-chain suitable"),
        ),
        target_countries=("Egypt",),
        status=TradeRequestStatus.IN_DISCOVERY,
        version=version,
        created_by="EMP-OWNER",
        created_at="2026-12-20T10:00:00Z",
    )


def terms():
    return (
        LocalizedQueryTerms(
            language="en",
            product_terms=("fresh apples",),
            supplier_terms=("producer", "exporter"),
            source_category_terms=(
                ("business_registry", ("business registry",)),
                ("producer_packer_exporter", ("apple producer", "fruit exporter")),
            ),
        ),
        LocalizedQueryTerms(
            language="pl",
            product_terms=("jabłka",),
            supplier_terms=("producent", "eksporter"),
            source_category_terms=(
                ("business_registry", ("rejestr firm",)),
                ("producer_packer_exporter", ("producent jabłek", "eksporter owoców")),
            ),
        ),
    )


def constraints():
    return (
        ExplicitCountryConstraint("PL", "Poland", "origin", "User selected origin market"),
        ExplicitCountryConstraint("EG", "Egypt", "destination", "User selected destination market"),
    )


def country_names():
    return (
        CountryLocalizedName("PL", "pl", "Polska"),
        CountryLocalizedName("EG", "pl", "Egipt"),
    )


class TIAAuthenticatedResearchDeskTests(unittest.TestCase):
    def build_application(self, *, runtime=None, adapter=None, record=None):
        repository = TransactionProbeRepository()
        trade_request = record or request()
        trade_requests = SimpleNamespace(
            get_for_business=lambda request_id, business_id: trade_request,
        )
        foundation = SimpleNamespace(repository=repository)
        app = TIAApplication(
            foundation,
            trade_requests=trade_requests,
            counterparties=object(), evidence=object(), discovery=object(),
            verification=object(), website_inspection=object(),
            country_desk_search_runtime=runtime,
            country_desk_search_provider_id=None if adapter is None else adapter.provider_id,
            country_desk_search_provider_version=None if adapter is None else adapter.provider_version,
        )
        app._authorize_business = lambda context, permission, business_id: "EMP-OWNER"
        audit = []
        app._audit = lambda *args: audit.append(args)
        return app, repository, audit

    def test_plan_is_built_from_exact_request_and_explicit_user_country_roles(self):
        app, repository, audit = self.build_application()
        plan = app.plan_country_desk_research_as(
            SimpleNamespace(), request_id="REQ-AUTO-DESK-1", business_id="business-1",
            expected_request_version=4, explicit_constraints=constraints(),
            localized_terms=terms(), commodity_categories=("fresh_fruit",),
            localized_country_names=country_names(), correlation_id="corr-plan-1",
        )
        self.assertEqual(plan.disposition, "READY")
        self.assertEqual(plan.request_id, "REQ-AUTO-DESK-1")
        self.assertEqual(plan.request_version, 4)
        self.assertTrue(plan.product_key.startswith("request-product:v1:"))
        self.assertEqual(plan.source_target_count, 0)
        self.assertEqual(plan.uncovered_cells, plan.coverage_denominator)
        self.assertIn("grade or intended use: Premium export grade", plan.specification_terms)
        self.assertIn("No bruising", plan.specification_terms)
        self.assertEqual({query.language for query in plan.query_handoff.query_plan.queries}, {"en", "pl"})
        self.assertEqual({query.country_role for query in plan.query_handoff.query_plan.queries}, {"origin", "destination"})
        self.assertEqual(repository.transactions, 1)
        self.assertEqual(audit[0][2], "country_desk_research_plan")

    def test_rejects_stale_request_version_and_missing_english_pack(self):
        app, _, _ = self.build_application()
        with self.assertRaisesRegex(ValueError, "does not match the current TradeRequest"):
            app.plan_country_desk_research_as(
                SimpleNamespace(), request_id="REQ-AUTO-DESK-1", business_id="business-1",
                expected_request_version=3, explicit_constraints=constraints(),
                localized_terms=terms(), commodity_categories=("fresh_fruit",),
                correlation_id="corr-plan-2",
            )
        with self.assertRaisesRegex(ValueError, "English query-term pack"):
            app.plan_country_desk_research_as(
                SimpleNamespace(), request_id="REQ-AUTO-DESK-1", business_id="business-1",
                expected_request_version=4, explicit_constraints=constraints(),
                localized_terms=(terms()[1],), commodity_categories=("fresh_fruit",),
                correlation_id="corr-plan-3",
            )

    def test_combined_application_flow_plans_then_invokes_governed_runtime(self):
        repository = TransactionProbeRepository()
        adapter = AllQueriesAdapter(repository)
        runtime, _, _, guard = make_runtime(adapter=adapter)
        app, repository, audit = self.build_application(runtime=runtime, adapter=adapter)
        adapter.repository = repository
        outcome = asyncio.run(app.run_country_desk_research_as(
            SimpleNamespace(), request_id="REQ-AUTO-DESK-1", business_id="business-1",
            expected_request_version=4, explicit_constraints=constraints(),
            localized_terms=terms(), commodity_categories=("fresh_fruit",),
            localized_country_names=country_names(),
            idempotency_key="research-desk-run-1", correlation_id="corr-run-1",
        ))
        self.assertEqual(outcome.disposition, "EXECUTED")
        self.assertIsNotNone(outcome.execution)
        self.assertGreater(outcome.plan.query_count, 0)
        self.assertEqual(outcome.execution.coverage.planned_query_count, outcome.plan.query_count)
        self.assertEqual(outcome.execution.coverage.successful_query_count, outcome.plan.query_count)
        self.assertEqual(outcome.execution.coverage.lead_count, 1)
        self.assertEqual(outcome.execution.search_result.leads[0].evidence_status, "LEAD_ONLY")
        self.assertEqual(outcome.execution.usage_status, "SETTLED")
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(repository.transactions, 3)
        self.assertFalse(repository.active)
        self.assertEqual([item[2] for item in audit], [
            "country_desk_research_plan", "country_desk_search",
        ])

    def test_no_selected_country_roles_does_not_reserve_or_invoke_provider(self):
        runtime, adapter, _, guard = make_runtime()
        app, repository, audit = self.build_application(runtime=runtime, adapter=adapter)
        outcome = asyncio.run(app.run_country_desk_research_as(
            SimpleNamespace(), request_id="REQ-AUTO-DESK-1", business_id="business-1",
            expected_request_version=4, explicit_constraints=(),
            localized_terms=terms(), commodity_categories=("fresh_fruit",),
            idempotency_key="research-desk-run-2", correlation_id="corr-run-2",
        ))
        self.assertEqual(outcome.disposition, "NO_SELECTED_COUNTRY_ROLES")
        self.assertIsNone(outcome.execution)
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(guard.reserve_calls, 0)
        self.assertEqual(guard.settle_calls, 0)
        self.assertEqual(repository.transactions, 1)
        self.assertEqual(audit[0][2], "country_desk_research_plan")


if __name__ == "__main__":
    unittest.main()
