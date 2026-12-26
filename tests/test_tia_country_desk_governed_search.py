"""Country Desk integration tests for the Group governed search runtime."""
import asyncio
import unittest

from ai_group_platform.provider_execution import ProviderUsageReceipt
from group_operating_systems.research.search_provider import (
    SearchLead, SearchProviderFailure, SearchResponse,
)
from group_operating_systems.research.search_provider_runtime import SearchProviderInvocation
from tests.test_research_search_provider_runtime import FakeAdapter, make_runtime
from tests.test_tia_country_desk_search_execution import handoff
from tia.discovery.country_desk_execution import execute_country_desk_search_governed


class CountryDeskGovernedAdapter(FakeAdapter):
    def search_with_usage(self, request, *, attempt_id):
        self.calls += 1
        first, second = request.queries
        response = SearchResponse(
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
                snippet="Public lead only; not a confirmed supplier.",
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
        return SearchProviderInvocation(response=response, usage_evidence={"opaque": "provider-proof"})


class CountryDeskGovernedSearchTests(unittest.TestCase):
    def test_country_desk_uses_governed_runtime_and_preserves_partial_coverage(self):
        adapter = CountryDeskGovernedAdapter()
        runtime, _, verifier, guard = make_runtime(adapter=adapter)
        result = asyncio.run(execute_country_desk_search_governed(
            handoff(),
            runtime=runtime,
            provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
            business_id="business-1",
            actor_id="actor-1",
            task_id="task-1",
            correlation_id="corr-1",
            idempotency_key="country-desk-attempt-1",
        ))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(result.coverage.planned_query_count, 2)
        self.assertEqual(result.coverage.attempted_query_count, 2)
        self.assertEqual(result.coverage.successful_query_count, 1)
        self.assertEqual(result.coverage.failed_query_count, 1)
        self.assertTrue(result.coverage.partial)
        self.assertEqual(result.coverage.lead_count, 1)
        self.assertEqual(result.search_result.leads[0].evidence_status, "LEAD_ONLY")
        self.assertEqual(result.usage_status, "SETTLED")
        self.assertEqual(result.usage_receipt.actual_cost.as_tuple().digits, (2,))
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(verifier.calls[0][1]["request_id"], result.search_result.request_id)


if __name__ == "__main__":
    unittest.main()
