"""Tests for end-to-end composition of TIA country desk search execution."""
import unittest

from group_operating_systems.research.search_provider import (
    SearchLead, SearchProviderFailure, SearchResponse,
)
from group_operating_systems.research.search_provider_registry import (
    ResearchSearchProviderRegistry, SearchProviderRegistration,
)
from tia.discovery.country_intelligence import CountryIntelligenceQueryHandoff
from tia.discovery.query_planner import (
    CountryDeskResearchIntent, CountryRole, LocalizedQueryTerms,
    build_country_desk_query_plan,
)
from tia.discovery.country_desk_execution import execute_country_desk_search


class FakeSearchProvider:
    provider_id = "fixture-search"
    provider_version = "2.1"

    def search(self, request):
        first, second = request.queries
        return SearchResponse(
            provider_id=self.provider_id,
            provider_version=self.provider_version,
            request_id=request.request_id,
            request_version=request.request_version,
            plan_digest=request.plan_digest,
            completed_at="2026-12-26T13:00:00Z",
            results=(SearchLead(
                query_id=first.query_id, rank=1,
                url="https://example.pl/apples",
                title="Apple producer directory",
                snippet="Public directory listing; not a confirmed supplier.",
                observed_at="2026-12-26T12:59:00Z",
            ),),
            failures=(SearchProviderFailure(
                query_id=second.query_id, category="provider_timeout",
                retryable=True,
            ),),
            attempted_query_ids=(first.query_id, second.query_id),
            completed_query_ids=(first.query_id,),
            partial=True,
        )


def handoff():
    intent = CountryDeskResearchIntent(
        request_id="REQ-EXEC-1", request_version=4,
        product_name="fresh apples",
        country_roles=(CountryRole("PL", "Poland", "production"),),
        localized_terms=(LocalizedQueryTerms(
            language="en",
            product_terms=("fresh apples",),
            supplier_terms=("producer", "exporter"),
            source_category_terms=(
                ("business_registry", ("business registry",)),
                ("producer_packer_exporter", ("apple producer exporter",)),
            ),
        ),),
        source_categories=("business_registry", "producer_packer_exporter"),
        max_queries=5,
    )
    plan = build_country_desk_query_plan(intent)
    return CountryIntelligenceQueryHandoff(
        discovery_plan_digest="discovery-plan-digest",
        query_plan=plan,
        source_target_count=0,
        unique_query_cell_count=2,
        catalogue_covered_query_cell_count=0,
    )


def ready_registry(provider=None):
    provider = provider or FakeSearchProvider()
    return ResearchSearchProviderRegistry((SearchProviderRegistration(
        provider_id=provider.provider_id,
        provider_version=provider.provider_version,
        adapter=provider,
        capabilities=frozenset({"web_search", "multi_language"}),
        accepted_data_classifications=frozenset({"public"}),
        enabled=True,
        ready=True,
        health="healthy",
        conformance_passed=True,
    ),))


class CountryDeskSearchExecutionTests(unittest.TestCase):
    def test_executes_without_catalogue_targets_and_preserves_partial_success(self):
        result = execute_country_desk_search(handoff(), provider=FakeSearchProvider())
        self.assertEqual(result.coverage.planned_query_count, 2)
        self.assertEqual(result.coverage.attempted_query_count, 2)
        self.assertEqual(result.coverage.successful_query_count, 1)
        self.assertEqual(result.coverage.failed_query_count, 1)
        self.assertEqual(result.coverage.incomplete_query_count, 0)
        self.assertEqual(result.coverage.not_started_query_count, 0)
        self.assertEqual(result.coverage.completed_without_results_count, 0)
        self.assertEqual(result.coverage.attempted_query_ids, tuple(
            query.query_id for query in handoff().query_plan.queries
        ))
        self.assertEqual(result.coverage.lead_count, 1)
        self.assertTrue(result.coverage.partial)
        self.assertEqual(result.search_result.leads[0].evidence_status, "LEAD_ONLY")
        self.assertEqual(result.search_result.failures[0].category, "provider_timeout")

    def test_resolves_provider_through_group_owned_registry(self):
        provider = FakeSearchProvider()
        result = execute_country_desk_search(
            handoff(), provider_registry=ready_registry(provider),
            provider_id=provider.provider_id, provider_version=provider.provider_version,
        )
        self.assertEqual(result.search_result.provider_id, provider.provider_id)
        self.assertEqual(result.coverage.lead_count, 1)

    def test_registry_execution_requires_exact_provider_identity(self):
        with self.assertRaisesRegex(ValueError, "exact provider_id and provider_version"):
            execute_country_desk_search(
                handoff(), provider_registry=ready_registry(), provider_id="fixture-search",
            )

    def test_rejects_provider_identity_mismatch(self):
        class MismatchedProvider(FakeSearchProvider):
            provider_id = "expected-adapter"

            def search(self, request):
                response = super().search(request)
                return SearchResponse(
                    provider_id="different-provider",
                    provider_version=response.provider_version,
                    request_id=response.request_id,
                    request_version=response.request_version,
                    plan_digest=response.plan_digest,
                    completed_at=response.completed_at,
                    results=response.results,
                    failures=response.failures,
                    attempted_query_ids=response.attempted_query_ids,
                    completed_query_ids=response.completed_query_ids,
                    incomplete_query_ids=response.incomplete_query_ids,
                    partial=True,
                )

        with self.assertRaisesRegex(ValueError, "provider identity"):
            execute_country_desk_search(handoff(), provider=MismatchedProvider())

    def test_provider_exception_is_not_fabricated_as_query_outcome(self):
        class UnavailableProvider(FakeSearchProvider):
            def search(self, request):
                raise RuntimeError("provider unavailable")

        with self.assertRaisesRegex(RuntimeError, "provider unavailable"):
            execute_country_desk_search(handoff(), provider=UnavailableProvider())

    def test_does_not_count_unattempted_query_as_successful_empty(self):
        class StoppedEarlyProvider(FakeSearchProvider):
            def search(self, request):
                first = request.queries[0]
                return SearchResponse(
                    provider_id=self.provider_id,
                    provider_version=self.provider_version,
                    request_id=request.request_id,
                    request_version=request.request_version,
                    plan_digest=request.plan_digest,
                    completed_at="2026-12-26T13:00:00Z",
                    results=(SearchLead(
                        query_id=first.query_id, rank=1,
                        url="https://example.pl/apples",
                        title="Apple producer directory",
                        snippet="Public directory listing; not a confirmed supplier.",
                        observed_at="2026-12-26T12:59:00Z",
                    ),),
                    attempted_query_ids=(first.query_id,),
                    completed_query_ids=(first.query_id,),
                    partial=True,
                )

        result = execute_country_desk_search(handoff(), provider=StoppedEarlyProvider())
        self.assertEqual(result.coverage.planned_query_count, 2)
        self.assertEqual(result.coverage.attempted_query_count, 1)
        self.assertEqual(result.coverage.successful_query_count, 1)
        self.assertEqual(result.coverage.failed_query_count, 0)
        self.assertEqual(result.coverage.not_started_query_count, 1)
        self.assertEqual(result.coverage.completed_without_results_count, 0)
        self.assertEqual(len(result.coverage.not_started_query_ids), 1)

    def test_counts_completed_empty_and_interrupted_queries_separately(self):
        class InterruptedProvider(FakeSearchProvider):
            def search(self, request):
                first, second = request.queries
                return SearchResponse(
                    provider_id=self.provider_id,
                    provider_version=self.provider_version,
                    request_id=request.request_id,
                    request_version=request.request_version,
                    plan_digest=request.plan_digest,
                    completed_at="2026-12-26T13:00:00Z",
                    results=(),
                    attempted_query_ids=(first.query_id, second.query_id),
                    completed_query_ids=(first.query_id,),
                    incomplete_query_ids=(second.query_id,),
                    partial=True,
                )

        result = execute_country_desk_search(handoff(), provider=InterruptedProvider())
        self.assertEqual(result.coverage.successful_query_count, 1)
        self.assertEqual(result.coverage.completed_without_results_count, 1)
        self.assertEqual(result.coverage.incomplete_query_count, 1)
        self.assertEqual(result.coverage.failed_query_count, 0)


if __name__ == "__main__":
    unittest.main()
