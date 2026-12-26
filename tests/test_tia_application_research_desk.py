"""TIA application tests for trusted Research Desk reads and server clock."""
import asyncio
from dataclasses import replace
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace

from tia.application import TIAApplication
from tia.discovery.reference_errors import TIAResearchReferenceResolutionError
from tia.discovery.research_desk import TIAResearchDeskInputs, TIAResearchDeskService
from tia.discovery.query_planner import LocalizedQueryTerms
from tests.test_tia_research_desk_orchestrator import request


class TransactionProbeRepository:
    def __init__(self):
        self.transactions = 0

    @contextmanager
    def transaction(self):
        self.transactions += 1
        yield


class InputsProvider:
    def __init__(self):
        self.calls = []

    def load(self, supplied_request, *, now, trusted_context, correlation_id):
        self.calls.append({
            "request": supplied_request, "now": now,
            "trusted_context": trusted_context, "correlation_id": correlation_id,
        })
        return TIAResearchDeskInputs(
            product_key="fresh-apples",
            explicit_constraints=(),
            country_market_evidence=(),
            exploratory_signals=(),
            localized_terms=(
                LocalizedQueryTerms(
                    language="en", product_terms=("fresh apples",),
                    supplier_terms=("producer",),
                    source_category_terms=(("business_registry", ("business registry",)),),
                ),
            ),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry",),
            localized_country_names=(),
            catalogue_profiles=(),
            catalogue_sources=(),
        )


class TIAApplicationResearchDeskTests(unittest.TestCase):
    def build_app(self, *, clock, current_request=None):
        repository = TransactionProbeRepository()
        current_request = current_request or request()
        trade_requests = SimpleNamespace(
            get_for_business=lambda request_id, business_id: current_request,
        )
        provider = InputsProvider()
        service = TIAResearchDeskService(provider)
        audit = []
        app = TIAApplication(
            SimpleNamespace(repository=repository),
            trade_requests=trade_requests,
            counterparties=object(), evidence=object(), discovery=object(),
            verification=object(), website_inspection=object(),
            research_desk_service=service,
            clock=clock,
        )
        app._authorize_business = lambda context, permission, business_id: "EMP-OWNER"
        app._audit = lambda *args: audit.append(args)
        return app, current_request, provider, repository, audit

    def test_application_passes_trusted_context_and_server_utc_time_to_d03_provider(self):
        fixed = datetime(2026, 12, 26, 20, 45, tzinfo=timezone.utc)
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: fixed)
        context = object()
        plan = app.plan_country_desk_search_as(
            context, request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="corr-app-desk-1",
        )
        self.assertEqual(plan.disposition, "NO_SELECTED_COUNTRY_ROLES")
        self.assertIs(provider.calls[0]["request"], current_request)
        self.assertEqual(provider.calls[0]["now"], "2026-12-26T20:45:00Z")
        self.assertIs(provider.calls[0]["trusted_context"], context)
        self.assertEqual(provider.calls[0]["correlation_id"], "corr-app-desk-1")
        self.assertEqual(repository.transactions, 2)
        self.assertEqual(audit[0][2], "country_desk_research_plan")

    def test_application_returns_exploratory_plan_when_product_reference_is_unresolved(self):
        fixed = datetime(2026, 12, 26, 20, 45, tzinfo=timezone.utc)
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: fixed)

        class UnresolvedReferenceProvider:
            def load(self, supplied_request, *, now, trusted_context, correlation_id):
                raise TIAResearchReferenceResolutionError("product alias not found")

        app.research_desk_service = TIAResearchDeskService(UnresolvedReferenceProvider())
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="corr-app-exploratory",
        )
        self.assertEqual(plan.disposition, "EXPLORATORY_ONLY")
        self.assertIsNone(plan.query_handoff)
        self.assertIsNotNone(plan.exploratory_plan)
        self.assertGreater(len(plan.exploratory_plan.queries), 0)
        self.assertEqual(audit[0][2], "country_desk_research_plan")

    def test_application_rejects_non_utc_clock_values(self):
        app, current_request, provider, repository, audit = self.build_app(
            clock=lambda: datetime(2026, 12, 26, 20, 45),
        )
        with self.assertRaisesRegex(ValueError, "timezone-aware UTC datetime"):
            app.plan_country_desk_search_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, correlation_id="corr-app-desk-2",
            )
        self.assertEqual(provider.calls, [])
        self.assertEqual(audit, [])

    def test_run_research_desk_returns_explicit_no_role_outcome_without_provider_reservation(self):
        fixed = datetime(2026, 12, 26, 20, 45, tzinfo=timezone.utc)
        request_without_country_frontier = replace(request(), target_countries=())
        app, current_request, provider, repository, audit = self.build_app(
            clock=lambda: fixed, current_request=request_without_country_frontier,
        )
        outcome = asyncio.run(app.run_research_desk_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            idempotency_key="desk-run-1", correlation_id="corr-app-desk-3",
        ))
        self.assertEqual(outcome.plan.disposition, "NO_SELECTED_COUNTRY_ROLES")
        self.assertIsNotNone(outcome.plan.exploratory_plan)
        self.assertEqual(len(outcome.plan.exploratory_plan.queries), 0)
        self.assertIsNone(outcome.execution)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(audit[0][2], "country_desk_research_plan")


if __name__ == "__main__":
    unittest.main()
