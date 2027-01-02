"""TIA application tests for trusted Research Desk reads and server clock."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from copy import copy
import tia.application as tia_application_module
import hashlib
import json
import os
import sqlite3
import tempfile
from dataclasses import replace
import unittest
from contextlib import contextmanager
from uuid import uuid4
from datetime import datetime, timezone
from dataclasses import replace
from types import SimpleNamespace
from ai_group_platform.usage import UsageQuotaExceeded
from ai_group_platform.provider_execution import ProviderUsageReceipt, ProviderInvocationNotStarted
from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_operating_systems.research.search_provider import SearchLead, SearchProviderFailure, SearchResponse
from group_operating_systems.research.search_provider_runtime import SearchProviderInvocation
from tests.test_research_search_provider_runtime import (
    FakeAdapter, FakeUsageGuard, FakeVerifier, FakeClassificationResolver, make_runtime,
)

from tia.application import (
    TIAApplication, TIAResearchAttemptAlreadyClaimed, TIAResearchDeskRunOutcome,
    TIAResearchIntegrationError, TIAAuthorizationError,
    _tia_search_retry_disclosure_idempotency_key,
    _tia_search_execution_idempotency_key,
)
from tia.discovery.reference_errors import TIAResearchReferenceResolutionError
from tia.discovery.research_desk import TIAResearchDeskInputs, TIAResearchDeskService
from tia.discovery.search_request import build_group_exploratory_search_request, build_group_search_request
from tia.discovery.research_run_coverage import (
    TIAResearchProviderAttempt, TIAResearchRunAttemptEvent, TIAResearchRunCoverage,
    SQLiteTIAResearchRunCoverageRepository, PostgreSQLTIAResearchRunCoverageRepository,
    TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS, idempotency_digest,
)
from group_operating_systems.research.search_disclosure import search_request_payload_sha256
from group_operating_systems.research.search_provider_runtime import search_provider_attempt_identity
from tia.discovery.query_planner import LocalizedQueryTerms
from tia.postgres_runtime import _build_postgres_search_usage_audit
from tests.test_tia_research_desk_orchestrator import request

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None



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
                LocalizedQueryTerms(
                    language="pl", product_terms=("jabłka",),
                    supplier_terms=("producent",),
                    source_category_terms=(("business_registry", ("rejestr przedsiębiorstw",)),),
                ),
            ),
            commodity_categories=("fresh_fruit",),
            source_categories=("business_registry",),
            localized_country_names=(),
            catalogue_profiles=(),
            catalogue_sources=(),
        )


class TIAApplicationResearchDeskTests(unittest.TestCase):
    def build_app(self, *, clock, current_request=None, business_scope=None):
        repository = TransactionProbeRepository()
        current_request = current_request or request()
        business_scope = business_scope or current_request.scope
        repository.get_business = lambda business_id: (
            SimpleNamespace(
                group_id=business_scope.group_id,
                company_id=business_scope.company_id,
                business_id=business_scope.business_id,
            )
            if business_id == business_scope.business_id else None
        )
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

    def test_research_desk_plan_rejects_request_scope_drift_against_foundation_business(self):
        current = request()
        wrong_scope = replace(
            current,
            scope=type(current.scope)(
                "GRP-OTHER", current.scope.company_id, current.scope.business_id,
            ),
        )
        app, _, provider, _, _ = self.build_app(
            clock=lambda: datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc),
            current_request=wrong_scope, business_scope=current.scope,
        )
        with self.assertRaisesRegex(
            tia_application_module.TIAResearchIntegrationError,
            "authoritative Foundation Business scope",
        ):
            app.plan_country_desk_search_as(
                object(), request_id=wrong_scope.request_id,
                business_id=current.scope.business_id, correlation_id="wrong-group-scope",
            )
        self.assertEqual(provider.calls, [])

    def _build_retry_case(self):
        fixed = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: fixed)

        class UnresolvedReferenceProvider:
            def load(self, supplied_request, *, now, trusted_context, correlation_id):
                raise TIAResearchReferenceResolutionError("product alias not found")

        app.research_desk_service = TIAResearchDeskService(UnresolvedReferenceProvider())
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="retry-plan",
        )
        full_request = build_group_exploratory_search_request(plan.exploratory_plan)
        query_ids = tuple(query.query_id for query in full_request.queries)
        self.assertGreaterEqual(len(query_ids), 4)
        completed, retryable_ids, not_started = query_ids[0], query_ids[1:3], query_ids[3:]
        attempt = TIAResearchProviderAttempt(
            provider_id="youcom.web", provider_version="v1", service_id="web_search",
            usage_reservation_id="usage-initial", attempted_query_ids=(completed, *retryable_ids),
            completed_query_ids=(completed,), incomplete_query_ids=retryable_ids,
            not_started_query_ids=(), retryable_query_ids=retryable_ids,
        )
        prior = TIAResearchRunCoverage(
            run_id="TRUN-PRIOR", scope=current_request.scope,
            request_id=current_request.request_id, request_version=current_request.version,
            plan_digest=full_request.plan_digest,
            payload_digest=search_request_payload_sha256(full_request),
            idempotency_key_sha256=idempotency_digest("initial-run"),
            planned_query_ids=query_ids, attempted_query_ids=(completed, *retryable_ids),
            completed_query_ids=(completed,), incomplete_query_ids=retryable_ids,
            not_started_query_ids=not_started, provider_attempts=(attempt,),
            run_status="PARTIAL", created_at="2026-12-29T12:00:00Z",
            retryable_query_ids=retryable_ids,
        )

        class CoverageRepository:
            def get_for_business(self, run_id, *, business_id):
                if run_id != prior.run_id or business_id != current_request.scope.business_id:
                    raise RuntimeError("run not found")
                return prior

            def list_for_business(self, request_id, *, business_id, limit):
                if request_id != prior.request_id or business_id != current_request.scope.business_id:
                    raise RuntimeError("request not found")
                return (prior,)

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                if run_id != prior.run_id or business_id != current_request.scope.business_id:
                    raise RuntimeError("attempt history not found")
                return self.attempt_events

            attempt_events = ()
            def list_attempt_events_for_request(self, request_id, *, business_id, limit):
                if request_id != prior.request_id or business_id != current_request.scope.business_id:
                    raise RuntimeError("request attempt history not found")
                return self.request_events

            request_events = ()

        app.research_run_coverage_repository = CoverageRepository()
        return app, current_request, prior, query_ids

    def test_group_provider_attempt_identity_is_stable_and_provider_scoped(self):
        attempt_id, reservation_id = search_provider_attempt_identity(
            business_id="BUS-A", provider_id="youcom.web",
            provider_version="v1", idempotency_key="same-attempt",
        )
        self.assertTrue(attempt_id.startswith("research-search-attempt:"))
        self.assertTrue(reservation_id.startswith("research-search-reservation:"))
        self.assertEqual(
            (attempt_id, reservation_id),
            search_provider_attempt_identity(
                business_id="BUS-A", provider_id="youcom.web",
                provider_version="v1", idempotency_key="same-attempt",
            ),
        )
        self.assertNotEqual(
            reservation_id,
            search_provider_attempt_identity(
                business_id="BUS-A", provider_id="exa.search",
                provider_version="lite", idempotency_key="same-attempt",
            )[1],
        )

    def test_retry_blocks_unresolved_started_and_unknown_but_allows_not_started(self):
        for event_type in ("STARTED", "UNKNOWN"):
            app, current_request, prior, query_ids = self._build_retry_case()
            app.research_run_coverage_repository.attempt_events = (
                TIAResearchRunAttemptEvent(
                    event_id=f"TRAE-{event_type}", run_id=prior.run_id,
                    scope=prior.scope, request_id=prior.request_id,
                    request_version=prior.request_version, plan_digest=prior.plan_digest,
                    payload_digest=prior.payload_digest,
                    idempotency_key_sha256=prior.idempotency_key_sha256,
                    planned_query_ids=prior.planned_query_ids, event_type=event_type,
                    provider_id="youcom.web", provider_version="v1",
                    service_id="web_search", occurred_at="2027-01-01T00:00:00Z",
                    reason_code="test_unresolved",
                    usage_reservation_id="research-search-reservation:test",
                ),
            )
            with self.assertRaisesRegex(ValueError, "unresolved STARTED or UNKNOWN"):
                app._build_research_desk_retry_subset_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    prior_run_id=prior.run_id, query_ids=(query_ids[1],),
                    correlation_id=f"retry-{event_type.lower()}",
                )

        app, current_request, prior, query_ids = self._build_retry_case()
        app.research_run_coverage_repository.attempt_events = (
            TIAResearchRunAttemptEvent(
                event_id="TRAE-NOT-STARTED", run_id=prior.run_id,
                scope=prior.scope, request_id=prior.request_id,
                request_version=prior.request_version, plan_digest=prior.plan_digest,
                payload_digest=prior.payload_digest,
                idempotency_key_sha256=prior.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids, event_type="NOT_STARTED",
                provider_id="youcom.web", provider_version="v1",
                service_id="web_search", occurred_at="2027-01-01T00:00:00Z",
                reason_code="provider_invocation_not_started",
                usage_reservation_id="released-reservation",
            ),
        )
        plan, returned_prior, subset, _task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            prior_run_id=prior.run_id, query_ids=(query_ids[1],),
            correlation_id="retry-after-not-started",
        )
        self.assertEqual(returned_prior.run_id, prior.run_id)
        self.assertEqual(tuple(query.query_id for query in subset.queries), (query_ids[1],))

    def test_retry_disclosure_is_bound_to_the_fallback_provider(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        fallback_runtime = object()
        app.country_desk_search_fallback_runtime = fallback_runtime
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        captured = {}

        def prepare(context, **kwargs):
            captured.update(kwargs)
            return "prepared"

        app._prepare_research_desk_search_disclosure_for_provider_as = prepare
        _plan, _prior, expected_subset, expected_task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=(query_ids[1],), correlation_id="retry-disclosure",
        )
        result = app.prepare_research_desk_retry_disclosure_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=(query_ids[1],), idempotency_key="retry-disclosure-key",
            correlation_id="retry-disclosure",
        )
        self.assertEqual(result, "prepared")
        self.assertIs(captured["provider_runtime"], fallback_runtime)
        self.assertEqual(captured["provider_id"], "exa.search")
        self.assertEqual(captured["provider_version"], "lite")
        self.assertEqual(captured["prior_run_id"], prior.run_id)
        self.assertEqual(captured["task_id_override"], expected_task_id)
        self.assertEqual(
            captured["idempotency_key"],
            _tia_search_retry_disclosure_idempotency_key(expected_task_id),
        )
        self.assertEqual(
            tuple(item.query_id for item in captured["search_request_override"].queries),
            tuple(item.query_id for item in expected_subset.queries),
        )
        self.assertEqual(
            search_request_payload_sha256(captured["search_request_override"]),
            search_request_payload_sha256(expected_subset),
        )
        self.assertIn(
            f"tia-research-run://{prior.run_id}",
            captured["additional_source_lineage_refs"],
        )

    def test_retry_execution_uses_exact_disclosed_subset_task_and_fallback_identity(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        fallback_runtime = object()
        app.country_desk_search_fallback_runtime = fallback_runtime
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        _plan, _prior, expected_subset, expected_task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=(query_ids[1],), correlation_id="retry-execution-contract",
        )
        captured = {}
        execution = SimpleNamespace(run_id="TRUN-RETRY-CHILD")

        async def execute(context, **kwargs):
            captured.update(kwargs)
            return execution

        def persist(context, **kwargs):
            captured["persist"] = kwargs
            return kwargs["outcome"]

        app._run_group_search_request_as = execute
        app._persist_research_run_coverage_as = persist
        outcome = asyncio.run(app.run_research_desk_retry_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=(query_ids[1],), idempotency_key="client-retry-key",
            correlation_id="retry-execution-contract",
        ))

        self.assertEqual(outcome.run_id, execution.run_id)
        self.assertIs(captured["provider_runtime"], fallback_runtime)
        self.assertEqual(captured["provider_id"], "exa.search")
        self.assertEqual(captured["provider_version"], "lite")
        self.assertEqual(captured["prior_run_id"], prior.run_id)
        self.assertEqual(captured["task_id_override"], expected_task_id)
        self.assertEqual(
            captured["idempotency_key"],
            _tia_search_execution_idempotency_key(expected_task_id),
        )
        self.assertEqual(
            tuple(query.query_id for query in captured["search_request"].queries),
            tuple(query.query_id for query in expected_subset.queries),
        )
        self.assertEqual(
            search_request_payload_sha256(captured["search_request"]),
            search_request_payload_sha256(expected_subset),
        )
        self.assertEqual(captured["persist"]["attempt_search_request"], expected_subset)
        self.assertEqual(captured["persist"]["prior_run"], prior)

    def test_retry_disclosure_fails_closed_without_fallback_provider(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        with self.assertRaisesRegex(Exception, "fallback search runtime"):
            app.prepare_research_desk_retry_disclosure_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                query_ids=(query_ids[1],), idempotency_key="retry-no-fallback",
                correlation_id="retry-no-fallback",
            )

    def test_persisted_run_coverage_marks_definitive_provider_rate_limit_as_retryable(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        fixed = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="retry-persist-plan",
        )
        failed_id = query_ids[1]
        execution = SimpleNamespace(
            search_result=SimpleNamespace(
                provider_id="youcom.web", provider_version="v1",
                failures=(SimpleNamespace(
                    query_id=failed_id, category="provider_rate_limited", retryable=True,
                ),),
            ),
            coverage=SimpleNamespace(
                attempted_query_ids=(failed_id,), successful_query_ids=(),
                incomplete_query_ids=(), not_started_query_ids=tuple(query_ids[2:]),
            ),
            usage_receipt=ProviderUsageReceipt(
                provider_id="youcom.web", service_id="web_search",
                attempt_id="research-search-attempt:test",
                provider_request_id="provider-request-1", units=1,
                actual_cost=0.02, currency="USD",
                provider_receipt_ref="provider-receipt-1",
            ),
            usage_reservation_id="usage-retryable",
            usage_status="SETTLED",
        )

        class CaptureRepository:
            def __init__(self):
                self.events = []

            def add(self, item):
                self.item = item
                return item

            def append_attempt_event(self, item):
                self.events.append(item)
                return item

        repository = CaptureRepository()
        app.country_desk_search_runtime = SimpleNamespace(service_id="web_search")
        app.research_run_coverage_repository = repository
        outcome = app._persist_research_run_coverage_as(
            object(), outcome=TIAResearchDeskRunOutcome(
                plan=plan, execution=execution, run_id="TRUN-ATTEMPT-1",
            ),
            business_id=current_request.scope.business_id, idempotency_key="initial-rate-limit",
        )
        self.assertEqual(outcome.coverage_persistence_status, "PERSISTED")
        self.assertIn(failed_id, repository.item.incomplete_query_ids)
        self.assertIn(failed_id, repository.item.retryable_query_ids)
        self.assertEqual([item.event_type for item in repository.events], ["FINALIZED"])
        self.assertEqual(repository.events[0].run_id, "TRUN-ATTEMPT-1")

    def test_run_coverage_refuses_unsettled_or_mismatched_provider_usage(self):
        app, current_request, _prior, query_ids = self._build_retry_case()
        fixed = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="retry-settlement-plan",
        )
        app.country_desk_search_runtime = SimpleNamespace(service_id="web_search")
        failed_id = query_ids[1]
        valid_receipt = ProviderUsageReceipt(
            provider_id="youcom.web", service_id="web_search",
            attempt_id="research-search-attempt:test",
            provider_request_id="provider-request-1", units=1,
            actual_cost=0.02, currency="USD",
            provider_receipt_ref="provider-receipt-1",
        )

        class CaptureRepository:
            def __init__(self):
                self.records = []
                self.events = []

            def add(self, item):
                self.records.append(item)
                return item

            def append_attempt_event(self, item):
                self.events.append(item)
                return item

        cases = (
            ("unsettled", {"usage_status": "RESERVED", "usage_receipt": valid_receipt,
                           "usage_reservation_id": "usage-1"}),
            ("reconciliation_required", {"usage_status": "RECONCILIATION_REQUIRED",
                                         "usage_receipt": valid_receipt, "usage_reservation_id": "usage-2"}),
            ("missing_receipt", {"usage_status": "SETTLED", "usage_receipt": None,
                                 "usage_reservation_id": "usage-3"}),
            ("missing_reservation", {"usage_status": "SETTLED", "usage_receipt": valid_receipt,
                                     "usage_reservation_id": None}),
            ("wrong_provider", {"usage_status": "SETTLED",
                                "usage_receipt": replace(valid_receipt, provider_id="other-provider"),
                                "usage_reservation_id": "usage-4"}),
            ("wrong_service", {"usage_status": "SETTLED",
                               "usage_receipt": replace(valid_receipt, service_id="other-service"),
                               "usage_reservation_id": "usage-5"}),
        )
        for label, fields in cases:
            with self.subTest(label=label):
                repository = CaptureRepository()
                app.research_run_coverage_repository = repository
                execution = SimpleNamespace(
                    search_result=SimpleNamespace(
                        provider_id="youcom.web", provider_version="v1",
                        failures=(SimpleNamespace(
                            query_id=failed_id, category="provider_rate_limited", retryable=True,
                        ),),
                    ),
                    coverage=SimpleNamespace(
                        attempted_query_ids=(failed_id,), successful_query_ids=(),
                        incomplete_query_ids=(), not_started_query_ids=tuple(query_ids[2:]),
                    ),
                    **fields,
                )
                outcome = app._persist_research_run_coverage_as(
                    object(), outcome=TIAResearchDeskRunOutcome(
                        plan=plan, execution=execution, run_id="TRUN-INVALID-USAGE",
                    ),
                    business_id=current_request.scope.business_id,
                    idempotency_key="invalid-usage-" + label,
                )
                self.assertEqual(outcome.coverage_persistence_status, "UNAVAILABLE")
                self.assertIsNone(outcome.run_id)
                self.assertEqual(repository.records, [])
                self.assertEqual(repository.events, [])

    def test_tia_attempt_links_to_exact_group_provider_settlement_audit(self):
        app, current_request, _prior, query_ids = self._build_retry_case()
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="usage-link-plan",
        )
        search_request = (
            build_group_search_request(plan.query_handoff.query_plan)
            if plan.query_handoff is not None
            else build_group_exploratory_search_request(plan.exploratory_plan)
        )
        provider_id, provider_version, service_id = "youcom.web", "v1", "web_search"
        idempotency_key = "usage-link-idempotency"
        attempt_digest = hashlib.sha256(
            f"{current_request.scope.business_id}|{provider_id}|{provider_version}|{idempotency_key}".encode()
        ).hexdigest()
        reservation_id = f"research-search-reservation:{attempt_digest}"
        attempt_id = f"research-search-attempt:{attempt_digest}"
        receipt = ProviderUsageReceipt(
            provider_id=provider_id, service_id=service_id, attempt_id=attempt_id,
            provider_request_id="provider-request-usage-link", units=1,
            actual_cost=0.02, currency="USD",
            provider_receipt_ref="provider-receipt-usage-link",
            cost_basis="PROVIDER_ESTIMATE",
        )
        failed_id = query_ids[1]
        execution = SimpleNamespace(
            search_result=SimpleNamespace(
                provider_id=provider_id, provider_version=provider_version,
                failures=(SimpleNamespace(
                    query_id=failed_id, category="provider_rate_limited", retryable=True,
                ),),
            ),
            coverage=SimpleNamespace(
                attempted_query_ids=(failed_id,), successful_query_ids=(),
                incomplete_query_ids=(), not_started_query_ids=tuple(query_ids[2:]),
            ),
            usage_receipt=receipt, usage_reservation_id=reservation_id,
            usage_status="SETTLED",
        )

        class CaptureRepository:
            def add(self, item):
                self.item = item
                return item

            def append_attempt_event(self, item):
                self.event = item
                return item

        repository = CaptureRepository()
        app.country_desk_search_runtime = SimpleNamespace(service_id=service_id)
        app.research_run_coverage_repository = repository
        outcome = app._persist_research_run_coverage_as(
            object(), outcome=TIAResearchDeskRunOutcome(
                plan=plan, execution=execution, run_id="TRUN-USAGE-LINK",
            ),
            business_id=current_request.scope.business_id,
            idempotency_key=idempotency_key,
        )
        self.assertEqual(outcome.coverage_persistence_status, "PERSISTED")
        attempt = repository.item.provider_attempts[0]
        tia_event = repository.event
        raw_payload_digest = search_request_payload_sha256(search_request)
        self.assertEqual(attempt.usage_reservation_id, reservation_id)
        self.assertEqual(
            (attempt.provider_id, attempt.provider_version, attempt.service_id),
            (provider_id, provider_version, service_id),
        )
        self.assertEqual(tia_event.payload_digest, raw_payload_digest)
        self.assertEqual(tia_event.plan_digest, search_request.plan_digest)
        self.assertEqual(tia_event.planned_query_ids, tuple(query.query_id for query in search_request.queries))

        invocation_identity = {
            "request_id": search_request.request_id,
            "request_version": search_request.request_version,
            "plan_digest": search_request.plan_digest,
            "request_payload_sha256": raw_payload_digest,
            "provider_id": provider_id,
            "provider_version": provider_version,
            "service_id": service_id,
        }
        group_invocation_digest = hashlib.sha256(
            json.dumps(invocation_identity, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        foundation_repository = SimpleNamespace(get_business=lambda business_id: SimpleNamespace(
            group_id=current_request.scope.group_id,
            company_id=current_request.scope.company_id,
        ))
        audit = _build_postgres_search_usage_audit(foundation_repository)
        group_event = audit.settlement_event(
            reservation=SimpleNamespace(reservation_id=reservation_id, idempotency_key=attempt_id),
            receipt=receipt, business_id=current_request.scope.business_id,
            actor_id="actor-usage-link", task_id="task-usage-link",
            correlation_id="corr-usage-link", provider_id=provider_id,
            provider_version=provider_version, service_id=service_id,
            request_id=search_request.request_id, plan_digest=search_request.plan_digest,
            payload_digest=group_invocation_digest, idempotency_key=attempt_id,
            currency=receipt.currency,
        )
        self.assertEqual(group_event["event_id"], f"provider-usage-settled:{attempt.usage_reservation_id}")
        self.assertEqual(group_event["idempotency_key"], receipt.attempt_id)
        self.assertEqual(group_event["payload_digest"], group_invocation_digest)
        self.assertEqual(group_event["provider_request_id"], receipt.provider_request_id)
        self.assertEqual(group_event["provider_receipt_ref"], receipt.provider_receipt_ref)
        self.assertEqual(group_event["cost_basis"], receipt.cost_basis)
        self.assertEqual(group_event["provider_id"], attempt.provider_id)
        self.assertEqual(group_event["service_id"], attempt.service_id)

    def test_retry_execution_key_is_stable_across_client_idempotency_keys(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = object()
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        captured = []

        async def fake_execute(context, **kwargs):
            captured.append(kwargs)
            return SimpleNamespace(search_result=SimpleNamespace(failures=()), coverage=SimpleNamespace(
                attempted_query_ids=(), successful_query_ids=(), incomplete_query_ids=(),
                not_started_query_ids=tuple(query_ids[1:]),
            ), usage_reservation_id="usage-stub", run_id="TRUN-RETRY-STUB")

        persisted_attempt_requests = []

        def fake_persist(
            context, *, outcome, business_id, idempotency_key, prior_run,
            attempt_search_request=None,
        ):
            persisted_attempt_requests.append(attempt_search_request)
            return outcome

        app._run_group_search_request_as = fake_execute
        app._persist_research_run_coverage_as = fake_persist
        for key in ("client-retry-key-one", "client-retry-key-two"):
            asyncio.run(app.run_research_desk_retry_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                query_ids=None, idempotency_key=key, correlation_id="retry-stable",
            ))
        self.assertEqual(len(captured), 2)
        self.assertEqual(captured[0]["idempotency_key"], captured[1]["idempotency_key"])
        self.assertIs(captured[0]["provider_runtime"], app.country_desk_search_fallback_runtime)
        self.assertEqual(captured[0]["provider_id"], "exa.search")
        self.assertEqual(captured[0]["provider_version"], "lite")
        self.assertEqual(captured[0]["prior_run_id"], prior.run_id)
        self.assertTrue(captured[0]["task_id_override"].startswith("tia-research-retry:"))
        self.assertEqual(
            captured[0]["idempotency_key"],
            _tia_search_execution_idempotency_key(captured[0]["task_id_override"]),
        )
        self.assertEqual(captured[0]["task_id_override"], captured[1]["task_id_override"])
        self.assertEqual(len(persisted_attempt_requests), 2)
        self.assertEqual(
            tuple(query.query_id for query in persisted_attempt_requests[0].queries),
            tuple(query.query_id for query in captured[0]["search_request"].queries),
        )
        self.assertEqual(
            search_request_payload_sha256(persisted_attempt_requests[0]),
            search_request_payload_sha256(captured[0]["search_request"]),
        )

    def test_definitive_pre_invocation_release_is_recorded_and_retry_safe(self):
        app, current_request, _provider, _repository, _audit = self.build_app(
            clock=lambda: datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc),
        )
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="pre-invoke-plan",
        )
        search_request = build_group_exploratory_search_request(plan.exploratory_plan)
        provider_id, provider_version, service_id = "youcom.web", "v1", "web_search"
        idempotency_key = "pre-invocation-release"
        _attempt_id, reservation_id = search_provider_attempt_identity(
            business_id=current_request.scope.business_id,
            provider_id=provider_id, provider_version=provider_version,
            idempotency_key=idempotency_key,
        )

        class EventRepository:
            def __init__(self):
                self.events = []

            def append_attempt_event(self, event):
                self.events.append(event)
                return event

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                return tuple(event for event in self.events if event.run_id == run_id)[:limit]

        event_repository = EventRepository()
        app.research_run_coverage_repository = event_repository
        app.country_desk_search_runtime = SimpleNamespace(service_id=service_id)
        app.country_desk_search_provider_id = provider_id
        app.country_desk_search_provider_version = provider_version

        original = tia_application_module.execute_group_search_request_governed

        async def not_invoked(*args, **kwargs):
            raise ProviderInvocationNotStarted(reservation_id)

        tia_application_module.execute_group_search_request_governed = not_invoked
        try:
            with self.assertRaises(ProviderInvocationNotStarted):
                asyncio.run(app._run_group_search_request_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    search_request=search_request, idempotency_key=idempotency_key,
                    correlation_id="pre-invoke-release", audit_resource_type="research_run",
                ))
        finally:
            tia_application_module.execute_group_search_request_governed = original

        self.assertEqual(len(event_repository.events), 2)
        started, released = event_repository.events
        self.assertEqual(started.event_type, "STARTED")
        self.assertEqual(started.usage_reservation_id, reservation_id)
        self.assertEqual(released.event_type, "NOT_STARTED")
        self.assertEqual(released.reason_code, "provider_invocation_not_started")
        self.assertEqual(released.usage_reservation_id, reservation_id)
        with self.assertRaises(TIAResearchAttemptAlreadyClaimed):
            asyncio.run(app._run_group_search_request_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                search_request=search_request, idempotency_key=idempotency_key,
                correlation_id="pre-invoke-release-replay", audit_resource_type="research_run",
            ))

    def test_retry_subset_is_derived_only_from_persisted_incomplete_retryable_ids(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        plan, loaded, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="retry-prepare",
        )
        self.assertEqual(loaded, prior)
        self.assertEqual(
            set(item.query_id for item in subset.queries), set(query_ids[1:3]),
        )
        self.assertTrue(task_id.startswith("tia-research-retry:"))

    def test_retry_blocks_unresolved_or_truncated_prior_attempt_history(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        repository = app.research_run_coverage_repository

        def attempt(event_id, event_type, *, reason_code=None, usage_reservation_id=None):
            return TIAResearchRunAttemptEvent(
                event_id=event_id, run_id=prior.run_id, scope=prior.scope,
                request_id=prior.request_id, request_version=prior.request_version,
                plan_digest=prior.plan_digest, payload_digest=prior.payload_digest,
                idempotency_key_sha256=prior.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids, event_type=event_type,
                provider_id="youcom.web", provider_version="v1",
                service_id="web_search", occurred_at="2026-12-29T12:00:00Z",
                reason_code=reason_code, usage_reservation_id=usage_reservation_id,
            )

        for event_type in ("STARTED", "UNKNOWN"):
            repository.attempt_events = (attempt(f"TRAE-{event_type}", event_type),)
            with self.subTest(event_type=event_type):
                with self.assertRaisesRegex(ValueError, "unresolved STARTED or UNKNOWN"):
                    app._build_research_desk_retry_subset_as(
                        object(), request_id=current_request.request_id,
                        business_id=current_request.scope.business_id,
                        prior_run_id=prior.run_id, query_ids=None,
                        correlation_id=f"retry-{event_type.lower()}",
                    )

        repository.attempt_events = (attempt(
            "TRAE-RELEASED", "NOT_STARTED",
            reason_code="provider_invocation_not_started",
            usage_reservation_id="released-reservation",
        ),)
        _plan, _prior, released_subset, _task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            prior_run_id=prior.run_id, query_ids=None,
            correlation_id="retry-released",
        )
        self.assertEqual(set(item.query_id for item in released_subset.queries), set(query_ids[1:3]))

        repository.attempt_events = (attempt("TRAE-FINALIZED", "FINALIZED"),)
        _plan, _prior, subset, _task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            prior_run_id=prior.run_id, query_ids=None,
            correlation_id="retry-finalized",
        )
        self.assertEqual(set(item.query_id for item in subset.queries), set(query_ids[1:3]))

        repository.attempt_events = tuple(
            attempt(f"TRAE-BOUND-{index}", "FINALIZED") for index in range(200)
        )
        with self.assertRaisesRegex(ValueError, "bounded read limit"):
            app._build_research_desk_retry_subset_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                prior_run_id=prior.run_id, query_ids=None,
                correlation_id="retry-truncated",
            )

    def test_orphan_retry_attempt_is_bound_to_parent_and_blocks_an_alternate_subset(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        repository = app.research_run_coverage_repository
        child_event = TIAResearchRunAttemptEvent(
            event_id="TRAE-ORPHAN-CHILD", run_id="TRUN-ORPHAN-CHILD",
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=prior.plan_digest,
            payload_digest="subset-payload-digest",
            idempotency_key_sha256=idempotency_digest("orphan-retry-key"),
            planned_query_ids=(query_ids[1],), event_type="UNKNOWN",
            provider_id="exa.search", provider_version="lite",
            service_id="web_search", occurred_at="2026-12-29T12:00:00Z",
            prior_run_id=prior.run_id,
        )
        repository.request_events = (child_event,)
        with self.assertRaisesRegex(ValueError, "durable retry attempt"):
            app._build_research_desk_retry_subset_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                prior_run_id=prior.run_id, query_ids=(query_ids[2],),
                correlation_id="retry-alternate-subset",
            )

    def test_retry_accounting_failure_records_unknown_and_never_finalizes(self):
        from unittest.mock import patch
        from ai_group_platform.provider_execution import ProviderAccountingFailed

        app, current_request, _provider, _repository, _audit = self.build_app(
            clock=lambda: datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc),
        )
        events = []
        app._append_research_run_attempt_event = lambda **kwargs: (
            events.append(kwargs["event_type"]) or True
        )
        runtime = SimpleNamespace(service_id="web_search")

        async def accounting_failure(*args, **kwargs):
            raise ProviderAccountingFailed("usage-reservation-ambiguous")

        with patch("tia.application.execute_group_search_request_governed", accounting_failure):
            with self.assertRaises(ProviderAccountingFailed):
                asyncio.run(app._run_group_search_request_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    search_request=build_group_exploratory_search_request(
                        app.plan_country_desk_search_as(
                            object(), request_id=current_request.request_id,
                            business_id=current_request.scope.business_id,
                            correlation_id="retry-accounting-failure-plan",
                        ).exploratory_plan
                    ),
                    idempotency_key="retry-accounting-failure-key",
                    correlation_id="retry-accounting-failure",
                    audit_resource_type="research_desk_subset_retry",
                    task_id_override="retry-accounting-failure-task",
                    provider_runtime=runtime,
                    provider_id="exa.search", provider_version="lite",
                    prior_run_id="TRUN-PRIOR",
                ))
        self.assertEqual(events, ["STARTED", "UNKNOWN"])
        self.assertNotIn("FINALIZED", events)

    def test_real_group_runtime_accounting_ambiguity_links_reserved_usage_to_tia_unknown(self):
        app, current_request, prior, _query_ids = self._build_retry_case()
        adapter = FakeAdapter()
        runtime, _adapter, _verifier, guard = make_runtime(adapter=adapter)

        def fail_settlement(*args, **kwargs):
            guard.settle_calls += 1
            raise RuntimeError("simulated usage settlement acknowledgement ambiguity")

        guard.settle = fail_settlement
        app.country_desk_search_runtime = runtime
        app.country_desk_search_provider_id = adapter.provider_id
        app.country_desk_search_provider_version = adapter.provider_version
        events = []
        app._append_research_run_attempt_event = lambda **kwargs: (
            events.append(kwargs.copy()) or True
        )
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            correlation_id="group-tia-unknown-join",
        )
        full_request = build_group_exploratory_search_request(plan.exploratory_plan)
        search_request = replace(full_request, queries=(full_request.queries[0],))
        idempotency_key = "group-tia-unknown-join-key"
        _attempt_id, expected_reservation_id = search_provider_attempt_identity(
            business_id=current_request.scope.business_id,
            provider_id=adapter.provider_id, provider_version=adapter.provider_version,
            idempotency_key=idempotency_key,
        )

        from ai_group_platform.provider_execution import ProviderAccountingFailed
        with self.assertRaises(ProviderAccountingFailed) as raised:
            asyncio.run(app._run_group_search_request_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                search_request=search_request, idempotency_key=idempotency_key,
                correlation_id="group-tia-unknown-join",
                audit_resource_type="research_desk_subset_retry",
                prior_run_id=prior.run_id,
            ))

        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(raised.exception.reservation_id, expected_reservation_id)
        self.assertEqual(
            [event["event_type"] for event in events], ["STARTED", "UNKNOWN"],
        )
        # STARTED records the deterministic expected reservation identity, not proof
        # that the Group usage reservation has already been committed.
        self.assertEqual(events[0]["usage_reservation_id"], expected_reservation_id)
        self.assertEqual(events[1]["usage_reservation_id"], expected_reservation_id)
        self.assertEqual(events[1]["reason_code"], "provider_execution_raised")
        reservation = guard.reservations[expected_reservation_id]
        self.assertEqual(reservation.status.value, "RESERVED")
        self.assertIsNone(reservation.actual_units)
        self.assertIsNone(reservation.actual_cost)

    def test_real_group_provider_and_receipt_failures_both_remain_unknown_in_tia(self):
        from ai_group_platform.provider_execution import ProviderAccountingFailed, ProviderOperationFailed

        class FailingAdapter(FakeAdapter):
            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                raise TimeoutError("simulated provider response loss after adapter entry")

        class RejectingReceiptVerifier:
            def verify(self, evidence, **identity):
                raise ValueError("simulated provider receipt could not be verified")

        for failure_kind in ("provider_operation", "receipt_verification"):
            with self.subTest(failure_kind=failure_kind):
                app, current_request, prior, _query_ids = self._build_retry_case()
                adapter = FailingAdapter() if failure_kind == "provider_operation" else FakeAdapter()
                runtime, _adapter, _verifier, guard = make_runtime(
                    adapter=adapter,
                    verifier=(RejectingReceiptVerifier() if failure_kind == "receipt_verification" else None),
                )
                app.country_desk_search_runtime = runtime
                app.country_desk_search_provider_id = adapter.provider_id
                app.country_desk_search_provider_version = adapter.provider_version
                events = []
                app._append_research_run_attempt_event = lambda **kwargs: (
                    events.append(kwargs.copy()) or True
                )
                plan = app.plan_country_desk_search_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    correlation_id=f"unknown-{failure_kind}",
                )
                full_request = build_group_exploratory_search_request(plan.exploratory_plan)
                search_request = replace(full_request, queries=(full_request.queries[0],))
                idempotency_key = f"unknown-{failure_kind}-key"
                _attempt_id, expected_reservation_id = search_provider_attempt_identity(
                    business_id=current_request.scope.business_id,
                    provider_id=adapter.provider_id, provider_version=adapter.provider_version,
                    idempotency_key=idempotency_key,
                )

                expected_error = (
                    ProviderOperationFailed if failure_kind == "provider_operation"
                    else ProviderAccountingFailed
                )
                with self.assertRaises(expected_error) as raised:
                    asyncio.run(app._run_group_search_request_as(
                        object(), request_id=current_request.request_id,
                        business_id=current_request.scope.business_id,
                        search_request=search_request, idempotency_key=idempotency_key,
                        correlation_id=f"unknown-{failure_kind}",
                        audit_resource_type="research_desk_subset_retry",
                        prior_run_id=prior.run_id,
                    ))

                self.assertEqual(adapter.calls, 1)
                self.assertEqual(guard.reserve_calls, 1)
                self.assertEqual(guard.settle_calls, 0)
                self.assertEqual(raised.exception.reservation_id, expected_reservation_id)
                self.assertEqual([event["event_type"] for event in events], ["STARTED", "UNKNOWN"])
                self.assertEqual(events[-1]["usage_reservation_id"], expected_reservation_id)
                self.assertEqual(events[-1]["reason_code"], "provider_execution_raised")
                reservation = guard.reservations[expected_reservation_id]
                self.assertEqual(reservation.status.value, "RESERVED")
                self.assertIsNone(reservation.actual_units)
                self.assertIsNone(reservation.actual_cost)

    def test_pre_invocation_released_reservation_is_durable_not_started_not_unknown(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        events = []
        app._append_research_run_attempt_event = lambda **kwargs: (
            events.append(kwargs.copy()) or True
        )
        runtime = SimpleNamespace(service_id="web_search")

        async def pre_invocation_release(*args, **kwargs):
            raise ProviderInvocationNotStarted("released-reservation-123")

        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="not-started-plan",
        )
        search_request = build_group_exploratory_search_request(plan.exploratory_plan)
        original = tia_application_module.execute_group_search_request_governed
        tia_application_module.execute_group_search_request_governed = pre_invocation_release
        try:
            with self.assertRaises(ProviderInvocationNotStarted):
                asyncio.run(app._run_group_search_request_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    search_request=search_request,
                    idempotency_key="pre-invocation-release-key",
                    correlation_id="pre-invocation-release",
                    audit_resource_type="research_desk_subset_retry",
                    task_id_override="pre-invocation-release-task",
                    provider_runtime=runtime,
                    provider_id="exa.search", provider_version="lite",
                    prior_run_id=prior.run_id,
                ))
        finally:
            tia_application_module.execute_group_search_request_governed = original
        self.assertEqual([event["event_type"] for event in events], ["STARTED", "NOT_STARTED"])
        self.assertEqual(events[-1]["usage_reservation_id"], "released-reservation-123")
        self.assertEqual(events[-1]["reason_code"], "provider_invocation_not_started")

    def test_post_invocation_accounting_ambiguity_retains_reservation_and_records_unknown(self):
        from ai_group_platform.provider_execution import ProviderAccountingFailed
        app, current_request, prior, query_ids = self._build_retry_case()
        events = []
        app._append_research_run_attempt_event = lambda **kwargs: (
            events.append(kwargs.copy()) or True
        )
        runtime = SimpleNamespace(service_id="web_search")

        async def accounting_failure(*args, **kwargs):
            raise ProviderAccountingFailed("retained-reservation-456")

        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, correlation_id="unknown-reservation-plan",
        )
        search_request = build_group_exploratory_search_request(plan.exploratory_plan)
        original = tia_application_module.execute_group_search_request_governed
        tia_application_module.execute_group_search_request_governed = accounting_failure
        try:
            with self.assertRaises(ProviderAccountingFailed):
                asyncio.run(app._run_group_search_request_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id,
                    search_request=search_request,
                    idempotency_key="post-invocation-ambiguous-key",
                    correlation_id="post-invocation-ambiguous",
                    audit_resource_type="research_desk_subset_retry",
                    task_id_override="post-invocation-ambiguous-task",
                    provider_runtime=runtime,
                    provider_id="exa.search", provider_version="lite",
                    prior_run_id=prior.run_id,
                ))
        finally:
            tia_application_module.execute_group_search_request_governed = original
        self.assertEqual([event["event_type"] for event in events], ["STARTED", "UNKNOWN"])
        self.assertEqual(events[-1]["usage_reservation_id"], "retained-reservation-456")
        self.assertEqual(events[-1]["reason_code"], "provider_execution_raised")

    def test_retry_blocks_provider_invocation_when_started_intent_cannot_be_persisted(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        _plan, _prior, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="retry-no-started-intent",
        )
        provider_calls = []

        class Runtime:
            service_id = "web_search"

            async def execute(self, *args, **kwargs):
                provider_calls.append(kwargs)
                raise AssertionError("provider must not be invoked without durable STARTED")

        app._append_research_run_attempt_event = lambda **kwargs: False
        with self.assertRaisesRegex(Exception, "retry STARTED claim could not be reconciled"):
            asyncio.run(app._run_group_search_request_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                search_request=subset, idempotency_key="retry-stable-key",
                correlation_id="retry-no-started-intent",
                audit_resource_type="research_desk_subset_retry",
                task_id_override=task_id, provider_runtime=Runtime(),
                provider_id="exa.search", provider_version="lite",
                prior_run_id=prior.run_id,
            ))
        self.assertEqual(provider_calls, [])

    def test_retry_replays_exact_finalized_child_from_durable_coverage_without_provider_call(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        _plan, _prior, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="retry-replay-seed",
        )
        from tia.application import _tia_search_execution_idempotency_key
        stable_key = _tia_search_execution_idempotency_key(task_id)
        subset_ids = tuple(query.query_id for query in subset.queries)
        child_attempt = TIAResearchProviderAttempt(
            provider_id="exa.search", provider_version="lite", service_id="web_search",
            usage_reservation_id="usage-retry", attempted_query_ids=subset_ids,
            completed_query_ids=subset_ids, incomplete_query_ids=(),
            not_started_query_ids=(), retryable_query_ids=(),
        )
        child = replace(
            prior, run_id="TRUN-RETRY-CHILD",
            idempotency_key_sha256=idempotency_digest(stable_key),
            provider_attempts=prior.provider_attempts + (child_attempt,),
            prior_run_id=prior.run_id,
        )
        child_event = TIAResearchRunAttemptEvent(
            event_id="TRAE-RETRY-CHILD-FINAL", run_id=child.run_id,
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(stable_key),
            planned_query_ids=subset_ids, event_type="FINALIZED",
            provider_id="exa.search", provider_version="lite",
            service_id="web_search", occurred_at="2027-01-01T12:00:00Z",
            prior_run_id=prior.run_id,
        )

        class ReplayRepository:
            def get_for_business(self, run_id, *, business_id):
                return prior

            def list_for_business(self, request_id, *, business_id, limit):
                return (prior, child)

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                return (child_event,) if run_id == child.run_id else ()

            def list_attempt_events_for_request(self, request_id, *, business_id, limit):
                return (child_event,)

        app.research_run_coverage_repository = ReplayRepository()
        provider_calls = []
        async def unexpected_provider_call(*args, **kwargs):
            provider_calls.append(kwargs)
            raise AssertionError("durable replay must not invoke a provider")
        app._run_group_search_request_as = unexpected_provider_call

        outcome = asyncio.run(app.run_research_desk_retry_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, idempotency_key="client-retry-replay",
            correlation_id="retry-replay",
        ))
        self.assertEqual(outcome.run_id, child.run_id)
        self.assertEqual(outcome.coverage_persistence_status, "REPLAYED_FROM_DURABLE_COVERAGE")
        self.assertIsNone(outcome.execution)
        self.assertEqual(outcome.prior_run_id, prior.run_id)
        self.assertEqual(provider_calls, [])

    def test_lost_commit_acknowledgement_replays_durable_child_without_provider_call(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"

        _plan, prior, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="retry-lost-ack-seed",
        )
        stable_key = _tia_search_execution_idempotency_key(task_id)
        subset_ids = tuple(query.query_id for query in subset.queries)

        fd, database_path = tempfile.mkstemp(prefix="tia-retry-ack-", suffix=".sqlite3")
        os.close(fd)
        connection = sqlite3.connect(database_path)
        try:
            repository = SQLiteTIAResearchRunCoverageRepository(connection)
            parent_attempt = prior.provider_attempts[0]
            parent_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-ACK-APP-PARENT-FINAL",
                run_id=prior.run_id, scope=prior.scope,
                request_id=prior.request_id, request_version=prior.request_version,
                plan_digest=prior.plan_digest, payload_digest=prior.payload_digest,
                idempotency_key_sha256=prior.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids,
                event_type="FINALIZED", provider_id=parent_attempt.provider_id,
                provider_version=parent_attempt.provider_version,
                service_id=parent_attempt.service_id,
                occurred_at="2027-01-01T11:00:00Z",
                reason_code="provider_execution_finalized",
            )
            repository.add(prior)
            repository.append_attempt_event(parent_event)
            connection.commit()

            child_attempt = TIAResearchProviderAttempt(
                provider_id="exa.search", provider_version="lite",
                service_id="web_search", usage_reservation_id="usage-retry-child",
                attempted_query_ids=subset_ids, completed_query_ids=subset_ids,
                incomplete_query_ids=(), not_started_query_ids=(),
                retryable_query_ids=(),
            )
            child = replace(
                prior,
                run_id="TRUN-RETRY-CHILD-ACK",
                idempotency_key_sha256=idempotency_digest(stable_key),
                attempted_query_ids=tuple(sorted(set(prior.attempted_query_ids) | set(subset_ids))),
                completed_query_ids=tuple(sorted(set(prior.completed_query_ids) | set(subset_ids))),
                incomplete_query_ids=tuple(sorted(set(prior.incomplete_query_ids) - set(subset_ids))),
                provider_attempts=prior.provider_attempts + (child_attempt,),
                retryable_query_ids=tuple(sorted(set(prior.retryable_query_ids) - set(subset_ids))),
                prior_run_id=prior.run_id,
                created_at="2027-01-01T12:00:00Z",
            )
            child_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-ACK-APP-CHILD-FINAL",
                run_id=child.run_id, scope=child.scope,
                request_id=child.request_id, request_version=child.request_version,
                plan_digest=subset.plan_digest,
                payload_digest=search_request_payload_sha256(subset),
                idempotency_key_sha256=idempotency_digest(stable_key),
                planned_query_ids=subset_ids,
                event_type="FINALIZED", provider_id="exa.search",
                provider_version="lite", service_id="web_search",
                occurred_at="2027-01-01T12:00:00Z",
                reason_code="provider_execution_finalized",
                prior_run_id=prior.run_id,
            )

            with self.assertRaisesRegex(RuntimeError, "commit acknowledgement lost"):
                connection.execute("BEGIN")
                repository.add(child)
                repository.append_attempt_event(child_event)
                connection.commit()
                raise RuntimeError("commit acknowledgement lost")

            # Simulate process restart: close the connection and rebuild both
            # the repository adapter and the application transaction port.
            connection.close()
            connection = sqlite3.connect(database_path)
            repository = SQLiteTIAResearchRunCoverageRepository(connection)

            class SQLiteFoundationRepository:
                def get_business(self, business_id):
                    if business_id != current_request.scope.business_id:
                        return None
                    return SimpleNamespace(
                        group_id=current_request.scope.group_id,
                        company_id=current_request.scope.company_id,
                        business_id=current_request.scope.business_id,
                    )

                @contextmanager
                def transaction(self):
                    connection.execute("BEGIN")
                    try:
                        yield
                    except Exception:
                        connection.rollback()
                        raise
                    else:
                        connection.commit()

            app.foundation = SimpleNamespace(repository=SQLiteFoundationRepository())
            app.research_run_coverage_repository = repository
            provider_calls = []

            async def unexpected_provider_call(*args, **kwargs):
                provider_calls.append(kwargs)
                raise AssertionError("durable replay must not invoke a provider")

            app._run_group_search_request_as = unexpected_provider_call
            outcome = asyncio.run(app.run_research_desk_retry_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                prior_run_id=prior.run_id, query_ids=None,
                idempotency_key="client-key-after-lost-ack",
                correlation_id="retry-after-lost-ack",
            ))

            self.assertEqual(outcome.run_id, child.run_id)
            self.assertEqual(outcome.coverage_persistence_status, "REPLAYED_FROM_DURABLE_COVERAGE")
            self.assertIsNone(outcome.execution)
            self.assertEqual(outcome.prior_run_id, prior.run_id)
            self.assertEqual(provider_calls, [])
            recovered_events = repository.list_attempt_events_for_business(
                child.run_id, business_id=current_request.scope.business_id,
            )
            self.assertEqual(tuple(item.event_type for item in recovered_events), ("FINALIZED",))
            self.assertEqual(recovered_events[0].prior_run_id, prior.run_id)
        finally:
            connection.close()
            os.unlink(database_path)

    def test_retry_after_durable_not_started_uses_new_attempt_identity(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"

        _plan, _prior, subset, first_task = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="not-started-retry-first",
        )
        first_key = _tia_search_execution_idempotency_key(first_task)
        first_run_id = "TRUN-" + idempotency_digest(
            f"{current_request.scope.business_id}:{current_request.request_id}:{first_key}"
        )
        started = TIAResearchRunAttemptEvent(
            event_id="TRAE-STARTED-RETRY-1", run_id=first_run_id,
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(first_key),
            planned_query_ids=tuple(query.query_id for query in subset.queries),
            event_type="STARTED", provider_id="exa.search",
            provider_version="lite", service_id="web_search",
            occurred_at="2027-01-02T00:00:00Z",
            reason_code=None,
            prior_run_id=prior.run_id, usage_reservation_id="released-reservation-1",
        )
        released = TIAResearchRunAttemptEvent(
            event_id="TRAE-NOT-STARTED-RETRY-1", run_id=first_run_id,
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(first_key),
            planned_query_ids=tuple(query.query_id for query in subset.queries),
            event_type="NOT_STARTED", provider_id="exa.search",
            provider_version="lite", service_id="web_search",
            occurred_at="2027-01-02T00:00:00Z",
            reason_code="provider_invocation_not_started",
            prior_run_id=prior.run_id, usage_reservation_id="released-reservation-1",
        )
        app.research_run_coverage_repository.request_events = (started, released)

        _plan2, _prior2, subset2, second_task = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="not-started-retry-second",
        )
        self.assertEqual(
            tuple(query.query_id for query in subset.queries),
            tuple(query.query_id for query in subset2.queries),
        )
        self.assertNotEqual(first_task, second_task)
        second_key = _tia_search_execution_idempotency_key(second_task)
        self.assertNotEqual(first_key, second_key)
        second_run_id = "TRUN-" + idempotency_digest(
            f"{current_request.scope.business_id}:{current_request.request_id}:{second_key}"
        )
        started_second = replace(
            started, event_id="TRAE-STARTED-RETRY-2", run_id=second_run_id,
            idempotency_key_sha256=idempotency_digest(second_key),
            usage_reservation_id="released-reservation-2",
        )
        released_second = replace(
            released, event_id="TRAE-NOT-STARTED-RETRY-2", run_id=second_run_id,
            idempotency_key_sha256=idempotency_digest(second_key),
            usage_reservation_id="released-reservation-2",
        )
        app.research_run_coverage_repository.request_events = (
            started, released, started_second, released_second,
        )
        _plan3, _prior3, _subset3, third_task = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="not-started-retry-third",
        )
        self.assertNotEqual(second_task, third_task)

        _plan4, _prior4, _subset4, _third_task, replay_child = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="not-started-retry-run",
            allow_existing_child=True,
        )
        self.assertIsNone(replay_child)

    def test_retry_after_not_started_prepares_fresh_exact_subset_disclosure(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        _plan, _prior, subset, first_task = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="fresh-disclosure-seed",
        )
        first_key = _tia_search_execution_idempotency_key(first_task)
        first_run_id = "TRUN-" + idempotency_digest(
            f"{current_request.scope.business_id}:{current_request.request_id}:{first_key}"
        )
        started = TIAResearchRunAttemptEvent(
            event_id="TRAE-STARTED-DISCLOSURE-1", run_id=first_run_id,
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(first_key),
            planned_query_ids=tuple(query.query_id for query in subset.queries),
            event_type="STARTED", provider_id="exa.search",
            provider_version="lite", service_id="web_search",
            occurred_at="2027-01-02T00:00:00Z",
            reason_code=None,
            prior_run_id=prior.run_id, usage_reservation_id="released-reservation-disclosure",
        )
        released = TIAResearchRunAttemptEvent(
            event_id="TRAE-NOT-STARTED-DISCLOSURE-1", run_id=first_run_id,
            scope=prior.scope, request_id=prior.request_id,
            request_version=prior.request_version, plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(first_key),
            planned_query_ids=tuple(query.query_id for query in subset.queries),
            event_type="NOT_STARTED", provider_id="exa.search",
            provider_version="lite", service_id="web_search",
            occurred_at="2027-01-02T00:00:00Z",
            reason_code="provider_invocation_not_started",
            prior_run_id=prior.run_id, usage_reservation_id="released-reservation-disclosure",
        )
        app.research_run_coverage_repository.request_events = (started, released)
        captured = {}

        def prepare(context, **kwargs):
            captured.update(kwargs)
            return "fresh-disclosure-prepared"

        app._prepare_research_desk_search_disclosure_for_provider_as = prepare
        outcome = app.prepare_research_desk_retry_disclosure_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, idempotency_key="client-second-disclosure",
            correlation_id="fresh-disclosure-second-attempt",
        )
        self.assertEqual(outcome, "fresh-disclosure-prepared")
        self.assertNotEqual(captured["task_id_override"], first_task)
        self.assertEqual(
            captured["idempotency_key"],
            _tia_search_retry_disclosure_idempotency_key(captured["task_id_override"]),
        )
        self.assertNotEqual(captured["idempotency_key"], _tia_search_retry_disclosure_idempotency_key(first_task))
        self.assertEqual(captured["provider_id"], "exa.search")
        self.assertEqual(captured["provider_version"], "lite")
        self.assertEqual(
            search_request_payload_sha256(captured["search_request_override"]),
            search_request_payload_sha256(subset),
        )
        self.assertEqual(captured["prior_run_id"], prior.run_id)

    def test_retry_after_unknown_child_attempt_remains_blocked(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        _plan, _prior, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="unknown-child-seed",
        )
        key = _tia_search_execution_idempotency_key(task_id)
        run_id = "TRUN-" + idempotency_digest(
            f"{current_request.scope.business_id}:{current_request.request_id}:{key}"
        )
        unresolved = TIAResearchRunAttemptEvent(
            event_id="TRAE-UNKNOWN-RETRY-1", run_id=run_id, scope=prior.scope,
            request_id=prior.request_id, request_version=prior.request_version,
            plan_digest=subset.plan_digest,
            payload_digest=search_request_payload_sha256(subset),
            idempotency_key_sha256=idempotency_digest(key),
            planned_query_ids=tuple(query.query_id for query in subset.queries),
            event_type="UNKNOWN", provider_id="exa.search", provider_version="lite",
            service_id="web_search", occurred_at="2027-01-02T00:00:00Z",
            reason_code="provider_execution_raised", prior_run_id=prior.run_id,
            usage_reservation_id="retained-reservation-1",
        )
        app.research_run_coverage_repository.request_events = (unresolved,)
        with self.assertRaisesRegex(ValueError, "not definitively NOT_STARTED"):
            app._build_research_desk_retry_subset_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                query_ids=None, correlation_id="unknown-child-retry",
                allow_existing_child=True,
            )

    def test_retry_subset_accepts_only_selected_server_eligible_ids_and_task_id_is_stable(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        _plan, _loaded, _subset, task_all = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="retry-all",
        )
        _plan, _loaded, _subset, task_explicit = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=tuple(sorted(query_ids[1:3])), correlation_id="retry-explicit",
        )
        self.assertEqual(task_all, task_explicit)
        _plan, _loaded, _subset, task_partial = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=(query_ids[1],), correlation_id="retry-partial",
        )
        self.assertNotEqual(task_all, task_partial)

    def test_prior_run_with_existing_retry_child_cannot_be_replayed(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        child = replace(prior, run_id="TRUN-CHILD", prior_run_id=prior.run_id)

        class ChildCoverageRepository:
            def get_for_business(self, run_id, *, business_id):
                return prior

            def list_for_business(self, request_id, *, business_id, limit):
                return (prior, child)

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                return ()

            def list_attempt_events_for_request(self, request_id, *, business_id, limit):
                return ()

        app.research_run_coverage_repository = ChildCoverageRepository()
        with self.assertRaisesRegex(ValueError, "already has a retry child"):
            app._build_research_desk_retry_subset_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                query_ids=None, correlation_id="retry-child-block",
            )

    def test_retry_subset_rejects_completed_and_client_invented_query_ids(self):
        app, current_request, prior, query_ids = self._build_retry_case()
        for selected in ((query_ids[0],), (query_ids[3],), ("client-invented-query",)):
            with self.subTest(selected=selected):
                with self.assertRaisesRegex(ValueError, "subset of definitively retryable incomplete IDs"):
                    app._build_research_desk_retry_subset_as(
                        object(), request_id=current_request.request_id,
                        business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                        query_ids=selected, correlation_id="retry-invalid",
                    )

    def test_run_history_read_is_authorized_and_business_scoped(self):
        fixed = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: fixed)
        repository.get_business = lambda business_id: (
            SimpleNamespace(
                group_id=current_request.scope.group_id,
                company_id=current_request.scope.company_id,
                business_id=current_request.scope.business_id,
            )
            if business_id == current_request.scope.business_id else None
        )
        record = TIAResearchRunCoverage(
            run_id="TRUN-HISTORY", scope=current_request.scope,
            request_id=current_request.request_id, request_version=current_request.version,
            plan_digest="plan-digest", payload_digest="payload-digest",
            idempotency_key_sha256=idempotency_digest("history-key"),
            planned_query_ids=("q1",), attempted_query_ids=("q1",),
            completed_query_ids=("q1",), incomplete_query_ids=(), not_started_query_ids=(),
            provider_attempts=(), run_status="COMPLETED",
            created_at="2026-12-29T12:00:00Z",
        )

        class CoverageRepository:
            def list_for_business(self, request_id, *, business_id, limit):
                self.args = (request_id, business_id, limit)
                return (record,)

        coverage_repository = CoverageRepository()
        app.research_run_coverage_repository = coverage_repository
        result = app.list_research_run_coverage_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, limit=10,
        )
        self.assertEqual(result, (record,))
        self.assertEqual(coverage_repository.args, (current_request.request_id, current_request.scope.business_id, 10))
        self.assertEqual(audit[-1][1], "tia.request.read")
        self.assertEqual(audit[-1][2], "research_run_coverage")

        wrong_scope_record = replace(
            record, scope=replace(current_request.scope, group_id="GRP-OTHER"),
        )

        class WrongScopeCoverageRepository:
            def list_for_business(self, request_id, *, business_id, limit):
                return (wrong_scope_record,)

        app.research_run_coverage_repository = WrongScopeCoverageRepository()
        audit_count = len(audit)
        with self.assertRaisesRegex(TIAAuthorizationError, "different request scope"):
            app.list_research_run_coverage_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, limit=10,
            )
        self.assertEqual(len(audit), audit_count)

        wrong_request_record = replace(record, request_id="REQ-OTHER")
        class WrongRequestCoverageRepository:
            def list_for_business(self, request_id, *, business_id, limit):
                return (wrong_request_record,)

        app.research_run_coverage_repository = WrongRequestCoverageRepository()
        with self.assertRaisesRegex(TIAAuthorizationError, "different request scope"):
            app.list_research_run_coverage_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, limit=10,
            )
        self.assertEqual(len(audit), audit_count)

    def test_attempt_history_read_is_authorized_and_business_scoped(self):
        fixed = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: fixed)
        repository.get_business = lambda business_id: (
            SimpleNamespace(
                group_id=current_request.scope.group_id,
                company_id=current_request.scope.company_id,
                business_id=current_request.scope.business_id,
            )
            if business_id == current_request.scope.business_id else None
        )
        event = TIAResearchRunAttemptEvent(
            event_id="TRAE-HISTORY", run_id="TRUN-HISTORY", scope=current_request.scope,
            request_id=current_request.request_id, request_version=current_request.version,
            plan_digest="plan-digest", payload_digest="payload-digest",
            idempotency_key_sha256=idempotency_digest("history-key"),
            planned_query_ids=("q1",), event_type="STARTED", provider_id="youcom.web",
            provider_version="v1", service_id="web_search",
            occurred_at="2026-12-29T12:00:00Z",
        )

        class CoverageRepository:
            def list_attempt_events_for_request(self, request_id, *, business_id, limit):
                self.args = (request_id, business_id, limit)
                return (event,)

        coverage_repository = CoverageRepository()
        app.research_run_coverage_repository = coverage_repository
        result = app.list_research_run_attempt_events_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, limit=25,
        )
        self.assertEqual(result, (event,))
        self.assertEqual(coverage_repository.args, (current_request.request_id, current_request.scope.business_id, 25))
        self.assertEqual(audit[-1][1], "tia.request.read")
        self.assertEqual(audit[-1][2], "research_run_attempt_events")

        wrong_scope_event = replace(
            event, scope=replace(current_request.scope, company_id="CO-OTHER"),
        )

        class WrongScopeAttemptRepository:
            def list_attempt_events_for_request(self, request_id, *, business_id, limit):
                return (wrong_scope_event,)

        app.research_run_coverage_repository = WrongScopeAttemptRepository()
        audit_count = len(audit)
        with self.assertRaisesRegex(TIAAuthorizationError, "different request scope"):
            app.list_research_run_attempt_events_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, limit=25,
            )
        self.assertEqual(len(audit), audit_count)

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


    def test_research_desk_uses_governed_fallback_when_primary_quota_is_exhausted(self):
        now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)

        class MultiQueryAdapter:
            def __init__(self, provider_id):
                self.provider_id = provider_id
                self.provider_version = "1.0"
                self.calls = 0

            def search(self, request):
                raise AssertionError("governed runtime must call search_with_usage")

            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                query_ids = tuple(query.query_id for query in request.queries)
                results = tuple(SearchLead(
                    query_id=query.query_id, rank=1,
                    url=f"https://{self.provider_id}.example/{query.query_id}",
                    title=f"{self.provider_id} result", snippet="Public result snippet",
                    observed_at=now.isoformat(),
                ) for query in request.queries)
                response = SearchResponse(
                    provider_id=self.provider_id, provider_version=self.provider_version,
                    request_id=request.request_id, request_version=request.request_version,
                    plan_digest=request.plan_digest, completed_at=now.isoformat(),
                    results=results, attempted_query_ids=query_ids,
                    completed_query_ids=query_ids, usage_units=len(query_ids), partial=False,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"test": attempt_id})

        class ProviderGuard(FakeUsageGuard):
            def __init__(self, provider_id, *, quota_exhausted=False):
                super().__init__()
                self.provider_id = provider_id
                self.quota_exhausted = quota_exhausted

            def get_policy(self, policy_id, *, business_id):
                return SimpleNamespace(
                    provider_id=self.provider_id, service_id="search-api", business_id=business_id,
                )

            def reserve(self, **kwargs):
                if self.quota_exhausted:
                    self.reserve_calls += 1
                    raise UsageQuotaExceeded("provider quota exhausted before invocation")
                return super().reserve(**kwargs)

        primary_adapter = MultiQueryAdapter("you.com")
        fallback_adapter = MultiQueryAdapter("exa")
        primary_guard = ProviderGuard("you.com", quota_exhausted=True)
        fallback_guard = ProviderGuard("exa")
        resolver = FakeClassificationResolver("public")
        primary_runtime, _, _, _ = make_runtime(
            adapter=primary_adapter, verifier=FakeVerifier(), guard=primary_guard,
            classification_resolver=resolver,
        )
        fallback_runtime, _, _, _ = make_runtime(
            adapter=fallback_adapter, verifier=FakeVerifier(), guard=fallback_guard,
            classification_resolver=resolver,
        )
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: now)
        app.country_desk_search_runtime = primary_runtime
        app.country_desk_search_provider_id = "you.com"
        app.country_desk_search_provider_version = "1.0"
        app.country_desk_search_fallback_runtime = fallback_runtime
        app.country_desk_search_fallback_provider_id = "exa"
        app.country_desk_search_fallback_provider_version = "1.0"

        outcome = asyncio.run(app.run_research_desk_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            idempotency_key="dual-provider-quota-fallback",
            correlation_id="corr-dual-provider-quota-fallback",
        ))

        self.assertTrue(outcome.fallback_used)
        self.assertEqual(outcome.fallback_reason, "UsageQuotaExceeded")
        self.assertEqual(primary_adapter.calls, 0)
        self.assertEqual(fallback_adapter.calls, 1)
        self.assertEqual(primary_guard.reserve_calls, 1)
        self.assertEqual(fallback_guard.reserve_calls, 1)
        self.assertEqual(len(outcome.provider_executions), 1)
        self.assertEqual(outcome.provider_executions[0][0], "exa")
        self.assertEqual(outcome.execution.search_result.provider_id, "exa")
        self.assertGreater(outcome.execution.coverage.successful_query_count, 0)


    def test_research_desk_falls_back_after_definitive_provider_rate_limit_and_preserves_attribution(self):
        now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)

        class MultiQueryAdapter:
            def __init__(self, provider_id):
                self.provider_id = provider_id
                self.provider_version = "1.0"
                self.calls = 0

            def search(self, request):
                raise AssertionError("governed runtime must call search_with_usage")

            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                query_ids = tuple(query.query_id for query in request.queries)
                response = SearchResponse(
                    provider_id=self.provider_id, provider_version=self.provider_version,
                    request_id=request.request_id, request_version=request.request_version,
                    plan_digest=request.plan_digest, completed_at=now.isoformat(),
                    results=tuple(SearchLead(
                        query_id=query.query_id, rank=1,
                        url=f"https://{self.provider_id}.example/{query.query_id}",
                        title=f"{self.provider_id} result", snippet="Public result snippet",
                        observed_at=now.isoformat(),
                    ) for query in request.queries),
                    attempted_query_ids=query_ids, completed_query_ids=query_ids,
                    usage_units=len(query_ids), partial=False,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"test": attempt_id})

        class RateLimitedAdapter(MultiQueryAdapter):
            def search_with_usage(self, request, *, attempt_id):
                self.calls += 1
                query_ids = tuple(query.query_id for query in request.queries)
                response = SearchResponse(
                    provider_id=self.provider_id, provider_version=self.provider_version,
                    request_id=request.request_id, request_version=request.request_version,
                    plan_digest=request.plan_digest, completed_at=now.isoformat(),
                    results=(),
                    failures=tuple(SearchProviderFailure(
                        query_id=query_id, category="provider_rate_limited", retryable=True,
                    ) for query_id in query_ids),
                    attempted_query_ids=query_ids, completed_query_ids=(),
                    usage_units=0, partial=True,
                )
                return SearchProviderInvocation(response=response, usage_evidence={"test": attempt_id})

        class ProviderGuard(FakeUsageGuard):
            def __init__(self, provider_id):
                super().__init__()
                self.provider_id = provider_id

            def get_policy(self, policy_id, *, business_id):
                return SimpleNamespace(
                    provider_id=self.provider_id, service_id="search-api", business_id=business_id,
                )

        primary_adapter = RateLimitedAdapter("you.com")
        fallback_adapter = MultiQueryAdapter("exa")
        resolver = FakeClassificationResolver("public")
        primary_runtime, _, _, _ = make_runtime(
            adapter=primary_adapter, verifier=FakeVerifier(), guard=ProviderGuard("you.com"),
            classification_resolver=resolver,
        )
        fallback_runtime, _, _, _ = make_runtime(
            adapter=fallback_adapter, verifier=FakeVerifier(), guard=ProviderGuard("exa"),
            classification_resolver=resolver,
        )
        app, current_request, provider, repository, audit = self.build_app(clock=lambda: now)
        app.country_desk_search_runtime = primary_runtime
        app.country_desk_search_provider_id = "you.com"
        app.country_desk_search_provider_version = "1.0"
        app.country_desk_search_fallback_runtime = fallback_runtime
        app.country_desk_search_fallback_provider_id = "exa"
        app.country_desk_search_fallback_provider_version = "1.0"

        outcome = asyncio.run(app.run_research_desk_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            idempotency_key="dual-provider-rate-limit-fallback",
            correlation_id="corr-dual-provider-rate-limit-fallback",
        ))

        self.assertTrue(outcome.fallback_used)
        self.assertEqual(outcome.fallback_reason, "provider_rate_limited")
        self.assertEqual(primary_adapter.calls, 1)
        self.assertEqual(fallback_adapter.calls, 1)
        self.assertEqual(
            tuple((item[0], item[1]) for item in outcome.provider_executions),
            (("you.com", "1.0"), ("exa", "1.0")),
        )
        self.assertEqual(
            outcome.provider_executions[0][2].search_result.failures[0].category,
            "provider_rate_limited",
        )
        self.assertEqual(outcome.execution.search_result.provider_id, "you.com")
        self.assertEqual(outcome.failover_summary.leads[0].provider_id, "exa")
        self.assertGreater(len(outcome.failover_summary.leads), 0)
        self.assertEqual(outcome.failover_summary.leads[0].lead.evidence_status, "lead_only")


    def test_post_provider_tia_audit_failure_records_unknown_with_settled_reservation(self):
        now = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)
        app, current_request, _provider, _repository, audit_events = self.build_app(
            clock=lambda: now,
        )
        plan = app.plan_country_desk_search_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id,
            correlation_id="post-provider-audit-failure-plan",
        )
        if plan.query_handoff is not None:
            search_request = build_group_search_request(plan.query_handoff.query_plan)
        else:
            search_request = build_group_exploratory_search_request(plan.exploratory_plan)

        adapter = FakeAdapter()
        guard = FakeUsageGuard()
        runtime, _, _, _ = make_runtime(
            adapter=adapter, verifier=FakeVerifier(), guard=guard,
            classification_resolver=FakeClassificationResolver("public"),
        )
        app.country_desk_search_runtime = runtime
        app.country_desk_search_provider_id = adapter.provider_id
        app.country_desk_search_provider_version = adapter.provider_version

        class AttemptRepository:
            def __init__(self):
                self.events = []

            def append_attempt_event(self, event):
                self.events.append(event)

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                return tuple(event for event in self.events if event.run_id == run_id)

        attempts = AttemptRepository()
        app.research_run_coverage_repository = attempts

        def fail_only_final_application_audit(*args):
            if len(args) > 1 and args[1] == "tia.discovery.run":
                raise RuntimeError("injected TIA application audit failure")
            audit_events.append(args)

        app._audit = fail_only_final_application_audit
        with self.assertRaisesRegex(RuntimeError, "injected TIA application audit failure"):
            asyncio.run(app._run_group_search_request_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                search_request=search_request,
                idempotency_key="post-provider-audit-failure",
                correlation_id="post-provider-audit-failure",
                audit_resource_type="country_desk_search",
            ))

        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(
            tuple(event.event_type for event in attempts.events),
            ("STARTED", "UNKNOWN"),
        )
        self.assertEqual(
            attempts.events[-1].reason_code,
            "tia_application_audit_append_failed_after_provider_result",
        )
        self.assertTrue(attempts.events[-1].usage_reservation_id)
        self.assertEqual(
            attempts.events[-1].usage_reservation_id,
            attempts.events[0].usage_reservation_id,
        )
        with self.assertRaises(TIAResearchAttemptAlreadyClaimed):
            asyncio.run(app._run_group_search_request_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                search_request=search_request,
                idempotency_key="post-provider-audit-failure",
                correlation_id="post-provider-audit-failure-replay",
                audit_resource_type="country_desk_search",
            ))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.settle_calls, 1)


    def test_country_desk_post_provider_audit_failure_records_unknown(self):
        now = datetime(2027, 1, 2, 12, 30, tzinfo=timezone.utc)
        from tests.test_tia_country_desk_search_execution import handoff as build_country_desk_handoff
        current_request = replace(request(), request_id="REQ-EXEC-1")
        app, current_request, _provider, _repository, audit_events = self.build_app(
            clock=lambda: now, current_request=current_request,
        )
        country_desk_handoff = build_country_desk_handoff()

        adapter = FakeAdapter()
        guard = FakeUsageGuard()
        runtime, _, _, _ = make_runtime(
            adapter=adapter, verifier=FakeVerifier(), guard=guard,
            classification_resolver=FakeClassificationResolver("public"),
        )
        app.country_desk_search_runtime = runtime
        app.country_desk_search_provider_id = adapter.provider_id
        app.country_desk_search_provider_version = adapter.provider_version

        class AttemptRepository:
            def __init__(self):
                self.events = []

            def append_attempt_event(self, event):
                self.events.append(event)

            def list_attempt_events_for_business(self, run_id, *, business_id, limit):
                return tuple(event for event in self.events if event.run_id == run_id)

        attempts = AttemptRepository()
        app.research_run_coverage_repository = attempts

        def fail_only_final_application_audit(*args):
            if len(args) > 1 and args[1] == "tia.discovery.run":
                raise RuntimeError("injected Country Desk TIA audit failure")
            audit_events.append(args)

        app._audit = fail_only_final_application_audit
        with self.assertRaisesRegex(RuntimeError, "injected Country Desk TIA audit failure"):
            asyncio.run(app.run_country_desk_search_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                handoff=country_desk_handoff,
                idempotency_key="country-desk-post-audit-failure",
                correlation_id="country-desk-post-audit-failure",
            ))

        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(
            tuple(event.event_type for event in attempts.events),
            ("STARTED", "UNKNOWN"),
        )
        self.assertEqual(
            attempts.events[-1].reason_code,
            "tia_application_audit_append_failed_after_provider_result",
        )
        self.assertEqual(
            attempts.events[-1].usage_reservation_id,
            attempts.events[0].usage_reservation_id,
        )
        with self.assertRaises(TIAResearchAttemptAlreadyClaimed):
            asyncio.run(app.run_country_desk_search_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                handoff=country_desk_handoff,
                idempotency_key="country-desk-post-audit-failure",
                correlation_id="country-desk-post-audit-failure-replay",
            ))
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.settle_calls, 1)

@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")



class TIAApplicationResearchDeskPostgreSQLRetryReplayTests(unittest.TestCase):
    def test_lost_commit_acknowledgement_replays_durable_child_after_postgres_reconnect(self):
        fixture = TIAApplicationResearchDeskTests(
            "test_application_returns_exploratory_plan_when_product_reference_is_unresolved",
        )
        app, current_request, prior, _query_ids = fixture._build_retry_case()
        app.country_desk_search_fallback_runtime = SimpleNamespace(service_id="web_search")
        app.country_desk_search_fallback_provider_id = "exa.search"
        app.country_desk_search_fallback_provider_version = "lite"
        _plan, prior, subset, task_id = app._build_research_desk_retry_subset_as(
            object(), request_id=current_request.request_id,
            business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
            query_ids=None, correlation_id="postgres-retry-lost-ack-seed",
        )
        stable_key = _tia_search_execution_idempotency_key(task_id)
        subset_ids = tuple(query.query_id for query in subset.queries)
        schema = "tia_app_retry_" + uuid4().hex

        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{schema}"')

        connection = None
        try:
            connection = psycopg.connect(DSN)
            connection.execute(f'SET search_path TO "{schema}"')
            connection.commit()
            PostgresSchemaMigrationRunner(connection).apply(
                "tia.research-run-coverage", TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
            )
            repository = PostgreSQLTIAResearchRunCoverageRepository(connection)
            parent_attempt = prior.provider_attempts[0]
            parent_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-PG-ACK-PARENT-FINAL",
                run_id=prior.run_id, scope=prior.scope,
                request_id=prior.request_id, request_version=prior.request_version,
                plan_digest=prior.plan_digest, payload_digest=prior.payload_digest,
                idempotency_key_sha256=prior.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids,
                event_type="FINALIZED", provider_id=parent_attempt.provider_id,
                provider_version=parent_attempt.provider_version,
                service_id=parent_attempt.service_id,
                occurred_at="2027-01-01T11:00:00Z",
                reason_code="provider_execution_finalized",
            )
            repository.add(prior)
            repository.append_attempt_event(parent_event)
            connection.commit()

            child_attempt = TIAResearchProviderAttempt(
                provider_id="exa.search", provider_version="lite",
                service_id="web_search", usage_reservation_id="usage-pg-retry-child",
                attempted_query_ids=subset_ids, completed_query_ids=subset_ids,
                incomplete_query_ids=(), not_started_query_ids=(),
                retryable_query_ids=(),
            )
            child = replace(
                prior,
                run_id="TRUN-PG-RETRY-CHILD-ACK",
                idempotency_key_sha256=idempotency_digest(stable_key),
                attempted_query_ids=tuple(sorted(set(prior.attempted_query_ids) | set(subset_ids))),
                completed_query_ids=tuple(sorted(set(prior.completed_query_ids) | set(subset_ids))),
                incomplete_query_ids=tuple(sorted(set(prior.incomplete_query_ids) - set(subset_ids))),
                provider_attempts=prior.provider_attempts + (child_attempt,),
                retryable_query_ids=tuple(sorted(set(prior.retryable_query_ids) - set(subset_ids))),
                prior_run_id=prior.run_id,
                created_at="2027-01-01T12:00:00Z",
            )
            child_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-PG-ACK-CHILD-FINAL",
                run_id=child.run_id, scope=child.scope,
                request_id=child.request_id, request_version=child.request_version,
                plan_digest=subset.plan_digest,
                payload_digest=search_request_payload_sha256(subset),
                idempotency_key_sha256=idempotency_digest(stable_key),
                planned_query_ids=subset_ids,
                event_type="FINALIZED", provider_id="exa.search",
                provider_version="lite", service_id="web_search",
                occurred_at="2027-01-01T12:00:00Z",
                reason_code="provider_execution_finalized",
                prior_run_id=prior.run_id,
            )
            with self.assertRaisesRegex(RuntimeError, "commit acknowledgement lost"):
                connection.execute("BEGIN")
                repository.add(child)
                repository.append_attempt_event(child_event)
                connection.commit()
                raise RuntimeError("commit acknowledgement lost")

            connection.close()
            connection = psycopg.connect(DSN)
            connection.execute(f'SET search_path TO "{schema}"')
            connection.commit()
            repository = PostgreSQLTIAResearchRunCoverageRepository(connection)

            class PostgreSQLFoundationRepository:
                def get_business(self, business_id):
                    if business_id != current_request.scope.business_id:
                        return None
                    return SimpleNamespace(
                        group_id=current_request.scope.group_id,
                        company_id=current_request.scope.company_id,
                        business_id=current_request.scope.business_id,
                    )

                @contextmanager
                def transaction(self):
                    connection.execute("BEGIN")
                    try:
                        yield
                    except Exception:
                        connection.rollback()
                        raise
                    else:
                        connection.commit()

            app.foundation = SimpleNamespace(repository=PostgreSQLFoundationRepository())
            app.research_run_coverage_repository = repository
            provider_calls = []

            async def unexpected_provider_call(*args, **kwargs):
                provider_calls.append(kwargs)
                raise AssertionError("durable PostgreSQL replay must not invoke a provider")

            app._run_group_search_request_as = unexpected_provider_call
            outcome = asyncio.run(app.run_research_desk_retry_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id,
                prior_run_id=prior.run_id, query_ids=None,
                idempotency_key="client-key-after-postgres-lost-ack",
                correlation_id="postgres-retry-after-lost-ack",
            ))

            self.assertEqual(outcome.run_id, child.run_id)
            self.assertEqual(outcome.coverage_persistence_status, "REPLAYED_FROM_DURABLE_COVERAGE")
            self.assertIsNone(outcome.execution)
            self.assertEqual(outcome.prior_run_id, prior.run_id)
            self.assertEqual(provider_calls, [])
            recovered_events = repository.list_attempt_events_for_business(
                child.run_id, business_id=current_request.scope.business_id,
            )
            self.assertEqual(tuple(item.event_type for item in recovered_events), ("FINALIZED",))
            self.assertEqual(recovered_events[0].prior_run_id, prior.run_id)
        finally:
            if connection is not None:
                connection.close()
            with psycopg.connect(DSN) as admin:
                admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')


    def test_postgres_group_settlement_and_tia_finalization_ack_loss_replay_without_provider_call(self):
        from contextlib import contextmanager
        from datetime import timedelta
        from decimal import Decimal
        from pathlib import Path
        from ai_group_platform.usage import ProviderUsagePolicy
        from ai_group_platform.provider_account_rate_limit import (
            PostgreSQLProviderAccountRateLimiter, ProviderAccountRateLimit,
        )
        from group_operating_systems.research.search_provider_registry import (
            ResearchSearchProviderRegistry, SearchProviderRegistration,
        )
        from group_operating_systems.research.search_provider_runtime import SearchUsageProfile
        from tia.postgres_runtime import build_postgres_tia_research_search_runtime

        fixture = TIAApplicationResearchDeskTests(
            "test_application_returns_exploratory_plan_when_product_reference_is_unresolved",
        )
        app, current_request, prior, query_ids = fixture._build_retry_case()
        schema = "tia_group_settlement_replay_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{schema}"')

        connection = None
        try:
            connection = psycopg.connect(DSN)
            connection.execute(f'SET search_path TO "{schema}"')
            connection.commit()
            for migration in (
                "0001_create_provider_usage.sql",
                "0002_create_provider_account_rate_limits.sql",
                "0003_create_provider_search_circuit_states.sql",
                "0004_add_provider_usage_cost_basis.sql",
            ):
                connection.execute(Path("db/migrations/platform", migration).read_text())
            connection.commit()
            PostgresSchemaMigrationRunner(connection).apply(
                "tia.research-run-coverage", TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
            )
            connection.commit()

            from group_foundation.application import FoundationApplication
            from group_foundation.models import (
                Business, Company, Employee, Group, IdentityStatus, PrincipalIdentity,
            )
            from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
            from group_foundation.usage_approval import (
                FoundationProviderUsageApprovalVerifier, provider_usage_approval_action,
            )

            foundation_repository = PostgreSQLFoundationWorkforceRepository(connection)
            foundation_repository.add_group(Group(current_request.scope.group_id, "TIA Test Group"))
            foundation_repository.add_company(Company(
                current_request.scope.company_id, current_request.scope.group_id,
                "TIA Test Company", "active",
            ))
            foundation_repository.add_business(Business(
                current_request.scope.business_id, current_request.scope.group_id,
                current_request.scope.company_id, "TIA Test Business", "active",
            ))
            for employee_id, name in (
                ("EMP-OWNER", "Owner"), ("EMP-REQUESTER", "Requester"),
                ("EMP-PREPARER", "Preparer"),
            ):
                foundation_repository.add_employee(Employee(employee_id, name, "human"))
            foundation_repository.add_identity(PrincipalIdentity(
                "OWNER", "EMP-OWNER", "human", IdentityStatus.ACTIVE,
            ))
            connection.commit()
            foundation_application = FoundationApplication(foundation_repository)
            owner_id = foundation_application.access.owner_id
            approval_ref = "APR-TIA-PG-OWNER-" + uuid4().hex
            approval_action = provider_usage_approval_action("fixture-search", "search-api")
            scope_key = f"business:{current_request.scope.business_id}"
            foundation_application.access.create_permission_definition(
                permission_id=approval_action,
                description="Owner approval for exact provider/service usage",
                owner_reserved=True, actor_id=owner_id,
            )
            foundation_application.access.transition_permission_definition(
                approval_action, target="active", actor_id=owner_id,
            )
            rule = foundation_application.access.create_authority_rule(
                rule_id="RULE-TIA-PG-OWNER-" + uuid4().hex,
                action=approval_action, scope_key=scope_key,
                approver_type="OWNER_ONLY", independent_review_required=False,
                actor_id=owner_id,
            )
            foundation_application.access.transition_authority_rule(
                rule.rule_id, target="active", actor_id=owner_id,
            )
            foundation_application.access.create_approval_request(
                request_id=approval_ref, action=approval_action,
                business_id=current_request.scope.business_id,
                requester_id="EMP-REQUESTER", preparer_id="EMP-PREPARER",
                evidence_refs=("D03-OWNER-APPROVAL-TEST",),
            )
            foundation_application.access.submit_approval_request(
                approval_ref, actor_id="EMP-REQUESTER",
            )
            foundation_application.access.decide_approval_request(
                approval_ref, approver_id=owner_id, approved=True,
                reason="Owner approved this exact provider/service usage",
            )
            connection.commit()
            approval_snapshot = foundation_repository.get_approval_verification_snapshot(
                approval_ref, action=approval_action, scope_key=scope_key, owner_id=owner_id,
            )
            self.assertIsNone(approval_snapshot.request.reviewer_id)
            self.assertIsNone(approval_snapshot.approval.reviewer_id)
            self.assertFalse(approval_snapshot.authority_rules[0].independent_review_required)
            app.foundation = foundation_application

            foundation_repository.lose_next_commit_ack = False
            original_foundation_transaction = foundation_repository.transaction
            @contextmanager
            def foundation_transaction_with_lost_ack():
                with original_foundation_transaction():
                    yield
                if foundation_repository.lose_next_commit_ack:
                    foundation_repository.lose_next_commit_ack = False
                    raise RuntimeError("TIA finalization commit acknowledgement lost")
            foundation_repository.transaction = foundation_transaction_with_lost_ack

            repository = PostgreSQLTIAResearchRunCoverageRepository(connection)
            app.research_run_coverage_repository = repository

            parent_attempt = prior.provider_attempts[0]
            parent_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-PG-GROUP-SETTLEMENT-PARENT",
                run_id=prior.run_id, scope=prior.scope,
                request_id=prior.request_id, request_version=prior.request_version,
                plan_digest=prior.plan_digest, payload_digest=prior.payload_digest,
                idempotency_key_sha256=prior.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids,
                event_type="FINALIZED", provider_id=parent_attempt.provider_id,
                provider_version=parent_attempt.provider_version,
                service_id=parent_attempt.service_id,
                occurred_at="2027-01-01T11:00:00Z",
                reason_code="provider_execution_finalized",
            )
            repository.add(prior)
            repository.append_attempt_event(parent_event)
            connection.commit()

            provider_started = Event()
            release_provider = Event()

            class RetrySubsetAdapter(FakeAdapter):
                def search_with_usage(self, request, *, attempt_id):
                    provider_started.set()
                    if not release_provider.wait(timeout=15):
                        raise TimeoutError("concurrent retry provider fixture was not released")
                    invocation = super().search_with_usage(request, attempt_id=attempt_id)
                    response = replace(
                        invocation.response,
                        attempted_query_ids=tuple(query.query_id for query in request.queries),
                        incomplete_query_ids=tuple(
                            query.query_id for query in request.queries[1:]
                        ),
                    )
                    return SearchProviderInvocation(
                        response=response, usage_evidence=invocation.usage_evidence,
                    )

            provider = RetrySubsetAdapter()
            registry = ResearchSearchProviderRegistry((SearchProviderRegistration(
                provider_id=provider.provider_id, provider_version=provider.provider_version,
                adapter=provider, capabilities=frozenset({"web_search"}),
                accepted_data_classifications=frozenset({"public"}),
                enabled=True, ready=True, health="healthy", conformance_passed=True,
            ),))
            policy_id = "POLICY-TIA-PG-RETRY-" + uuid4().hex
            account_ref = "ACCOUNT-TIA-PG-RETRY-" + uuid4().hex
            now = datetime.now(timezone.utc)
            usage_profile = SearchUsageProfile(
                policy_id=policy_id, service_id="search-api", reserved_units=1,
                reserved_cost=Decimal("0.02"), currency="USD",
            )
            from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
            usage_guard = PostgreSQLProviderUsageGuard(connection)
            usage_guard.add_policy(ProviderUsagePolicy(
                policy_id=policy_id, business_id=current_request.scope.business_id,
                provider_id=provider.provider_id, service_id="search-api",
                window_start=now - timedelta(hours=1), window_end=now + timedelta(hours=2),
                unit_limit=20, spend_limit=Decimal("1.00"), currency="USD",
                paid_usage_approved=True, approval_reference=approval_ref,
            ))
            approval_verifier = FoundationProviderUsageApprovalVerifier(
                foundation_repository, owner_id=owner_id,
            )
            approved_policy = usage_guard.get_policy(
                policy_id, business_id=current_request.scope.business_id,
            )
            self.assertTrue(approval_verifier(approved_policy))
            self.assertFalse(approval_verifier(replace(
                approved_policy, approval_reference="APR-UNKNOWN",
            )))
            self.assertFalse(approval_verifier(replace(
                approved_policy, provider_id="different-provider",
            )))
            self.assertFalse(approval_verifier(replace(
                approved_policy, business_id="different-business",
            )))
            PostgreSQLProviderAccountRateLimiter(connection).add_limit(ProviderAccountRateLimit(
                account_ref=account_ref, provider_id=provider.provider_id,
                service_id="search-api", requests_per_minute=60, requests_per_day=1000,
            ))
            composed = build_postgres_tia_research_search_runtime(
                connection, foundation_repository=foundation_repository,
                registry=registry, provider_id=provider.provider_id,
                provider_version=provider.provider_version, usage_profile=usage_profile,
                receipt_verifier=FakeVerifier(),
                classification_resolver=FakeClassificationResolver(),
                paid_usage_approval_verifier=approval_verifier,
                provider_account_ref=account_ref,
            )
            app.country_desk_search_fallback_runtime = composed.runtime
            app.country_desk_search_fallback_provider_id = provider.provider_id
            app.country_desk_search_fallback_provider_version = provider.provider_version

            # A second independent TIAApplication and PostgreSQL connection race
            # the exact same deterministic retry attempt while the first provider
            # invocation is held in flight.
            second_connection = psycopg.connect(DSN)
            second_connection.execute(f'SET search_path TO "{schema}"')
            second_connection.commit()
            second_foundation_repository = PostgreSQLFoundationWorkforceRepository(second_connection)
            second_foundation_application = FoundationApplication(second_foundation_repository)
            second_coverage_repository = PostgreSQLTIAResearchRunCoverageRepository(second_connection)
            second_composed = build_postgres_tia_research_search_runtime(
                second_connection, foundation_repository=second_foundation_repository,
                registry=registry, provider_id=provider.provider_id,
                provider_version=provider.provider_version, usage_profile=usage_profile,
                receipt_verifier=FakeVerifier(),
                classification_resolver=FakeClassificationResolver(),
                paid_usage_approval_verifier=FoundationProviderUsageApprovalVerifier(
                    second_foundation_repository, owner_id=second_foundation_application.access.owner_id,
                ),
                provider_account_ref=account_ref,
            )
            second_app = copy(app)
            second_app.foundation = second_foundation_application
            second_app.research_run_coverage_repository = second_coverage_repository
            second_app.country_desk_search_fallback_runtime = second_composed.runtime

            # Force both application instances to finish their eligibility reads
            # before either tries to append STARTED; then let the first claim win.
            claim_barrier = Barrier(2)
            first_claim_committed = Event()
            first_append_attempt = app._append_research_run_attempt_event
            second_append_attempt = second_app._append_research_run_attempt_event

            def first_synchronized_append(*args, **kwargs):
                if kwargs.get("event_type") == "STARTED" and kwargs.get("prior_run_id") == prior.run_id:
                    claim_barrier.wait(timeout=10)
                    try:
                        return first_append_attempt(*args, **kwargs)
                    finally:
                        first_claim_committed.set()
                return first_append_attempt(*args, **kwargs)

            def second_synchronized_append(*args, **kwargs):
                if kwargs.get("event_type") == "STARTED" and kwargs.get("prior_run_id") == prior.run_id:
                    claim_barrier.wait(timeout=10)
                    if not first_claim_committed.wait(timeout=10):
                        raise TimeoutError("first retry did not finish its durable STARTED claim")
                return second_append_attempt(*args, **kwargs)

            app._append_research_run_attempt_event = first_synchronized_append
            second_app._append_research_run_attempt_event = second_synchronized_append

            original_settle = composed.usage_guard.settle
            def settle_then_lose_acknowledgement(*args, **kwargs):
                original_settle(*args, **kwargs)
                raise RuntimeError("Group settlement commit acknowledgement lost")
            composed.usage_guard.settle = settle_then_lose_acknowledgement

            original_add = repository.add
            def add_then_lose_tia_acknowledgement(item):
                result = original_add(item)
                if item.prior_run_id == prior.run_id:
                    foundation_repository.lose_next_commit_ack = True
                return result
            repository.add = add_then_lose_tia_acknowledgement

            def run_first_retry():
                return asyncio.run(app.run_research_desk_retry_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                    query_ids=None, idempotency_key="pg-group-settlement-retry-key",
                    correlation_id="pg-group-settlement-first",
                ))

            def run_duplicate_retry():
                return asyncio.run(second_app.run_research_desk_retry_as(
                    object(), request_id=current_request.request_id,
                    business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                    query_ids=None, idempotency_key="pg-group-settlement-retry-key",
                    correlation_id="pg-group-settlement-concurrent-duplicate",
                ))

            with ThreadPoolExecutor(max_workers=2) as pool:
                first_future = pool.submit(run_first_retry)
                duplicate_future = pool.submit(run_duplicate_retry)
                self.assertTrue(provider_started.wait(timeout=10))
                duplicate_error = duplicate_future.exception(timeout=10)
                release_provider.set()
                first = first_future.result(timeout=30)

            self.assertIsInstance(duplicate_error, TIAResearchAttemptAlreadyClaimed)
            self.assertTrue(duplicate_error.run_id.startswith("TRUN-"))
            self.assertEqual(first.coverage_persistence_status, "UNAVAILABLE")
            self.assertIsNone(first.run_id)
            self.assertEqual(provider.calls, 1)

            # Lose the original connection after both commits succeeded but their
            # caller acknowledgements were lost. Rebuild every repository and the
            # governed runtime from a fresh connection before replay.
            connection.close()
            connection = psycopg.connect(DSN)
            connection.execute(f'SET search_path TO "{schema}"')
            connection.commit()
            foundation_repository = PostgreSQLFoundationWorkforceRepository(connection)
            foundation_application = FoundationApplication(foundation_repository)
            approval_verifier = FoundationProviderUsageApprovalVerifier(
                foundation_repository, owner_id=foundation_application.access.owner_id,
            )
            repository = PostgreSQLTIAResearchRunCoverageRepository(connection)
            composed = build_postgres_tia_research_search_runtime(
                connection, foundation_repository=foundation_repository,
                registry=registry, provider_id=provider.provider_id,
                provider_version=provider.provider_version, usage_profile=usage_profile,
                receipt_verifier=FakeVerifier(),
                classification_resolver=FakeClassificationResolver(),
                paid_usage_approval_verifier=approval_verifier,
                provider_account_ref=account_ref,
            )
            app.foundation = foundation_application
            app.research_run_coverage_repository = repository
            app.country_desk_search_fallback_runtime = composed.runtime
            reconnected_policy = composed.usage_guard.get_policy(
                policy_id, business_id=current_request.scope.business_id,
            )
            self.assertTrue(approval_verifier(reconnected_policy))

            child_runs = tuple(
                item for item in repository.list_for_business(
                    current_request.request_id, business_id=current_request.scope.business_id, limit=50,
                ) if item.prior_run_id == prior.run_id
            )
            self.assertEqual(len(child_runs), 1)
            child = child_runs[0]
            child_events = repository.list_attempt_events_for_business(
                child.run_id, business_id=current_request.scope.business_id,
            )
            self.assertEqual(tuple(item.event_type for item in child_events), ("STARTED", "FINALIZED"))
            reservation_id = child.provider_attempts[-1].usage_reservation_id
            self.assertTrue(reservation_id)
            self.assertEqual(child_events[-1].usage_reservation_id, reservation_id)
            settled = composed.usage_guard.get_reservation(
                reservation_id, business_id=current_request.scope.business_id,
            )
            self.assertEqual(settled.status.value, "SETTLED")
            settlement_event = composed.usage_guard.get_provider_usage_audit_outbox_event(
                f"provider-usage-settled:{reservation_id}",
                business_id=current_request.scope.business_id,
            )
            self.assertIsNotNone(settlement_event)
            self.assertEqual(settlement_event["provider_id"], provider.provider_id)
            self.assertEqual(settlement_event["service_id"], "search-api")
            self.assertEqual(settlement_event["provider_request_id"], "request-123")
            self.assertEqual(settlement_event["provider_receipt_ref"], "receipt-123")
            self.assertTrue(settlement_event["cost_basis"])
            self.assertEqual(settlement_event["currency"], "USD")

            replay = asyncio.run(app.run_research_desk_retry_as(
                object(), request_id=current_request.request_id,
                business_id=current_request.scope.business_id, prior_run_id=prior.run_id,
                query_ids=None, idempotency_key="pg-group-settlement-retry-key",
                correlation_id="pg-group-settlement-replay",
            ))
            self.assertEqual(replay.run_id, child.run_id)
            self.assertEqual(replay.coverage_persistence_status, "REPLAYED_FROM_DURABLE_COVERAGE")
            self.assertIsNone(replay.execution)
            self.assertEqual(provider.calls, 1)
            self.assertEqual(
                composed.usage_guard.get_reservation(
                    reservation_id, business_id=current_request.scope.business_id,
                ).status.value,
                "SETTLED",
            )
        finally:
            if connection is not None:
                connection.close()
            if "second_connection" in locals() and second_connection is not None:
                second_connection.close()
            with psycopg.connect(DSN) as admin:
                admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')



    def test_postgres_run_coverage_atomicity_business_isolation_concurrency_and_bounds(self):
        from concurrent.futures import ThreadPoolExecutor
        from datetime import timedelta
        from threading import Barrier
        from tia.discovery.research_run_coverage import (
            TIAResearchRunCoverageConflict, TIAResearchRunCoverageNotFound,
            idempotency_digest,
        )

        fixture = TIAApplicationResearchDeskTests(
            "test_application_returns_exploratory_plan_when_product_reference_is_unresolved",
        )
        _app, current_request, prior, _query_ids = fixture._build_retry_case()
        schema = "tia_coverage_contract_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{schema}"')

        connection = None
        try:
            connection = psycopg.connect(DSN)
            connection.execute(f'SET search_path TO "{schema}"')
            connection.commit()
            PostgresSchemaMigrationRunner(connection).apply(
                "tia.research-run-coverage", TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS,
            )
            connection.commit()
            repository = PostgreSQLTIAResearchRunCoverageRepository(connection)
            business_id = current_request.scope.business_id
            provider_attempt = prior.provider_attempts[0]

            rollback_run = replace(
                prior, run_id="TRUN-PG-ROLLBACK", request_id="REQ-PG-ROLLBACK",
                idempotency_key_sha256=idempotency_digest("pg-rollback"),
                created_at="2027-01-01T00:00:00Z",
            )
            rollback_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-PG-ROLLBACK", run_id=rollback_run.run_id,
                scope=rollback_run.scope, request_id=rollback_run.request_id,
                request_version=rollback_run.request_version,
                plan_digest=rollback_run.plan_digest, payload_digest=rollback_run.payload_digest,
                idempotency_key_sha256=rollback_run.idempotency_key_sha256,
                planned_query_ids=rollback_run.planned_query_ids,
                event_type="STARTED", provider_id=provider_attempt.provider_id,
                provider_version=provider_attempt.provider_version,
                service_id=provider_attempt.service_id,
                occurred_at="2027-01-01T00:00:00Z",
            )
            with self.assertRaisesRegex(RuntimeError, "forced coverage transaction rollback"):
                with connection.transaction():
                    repository.add(rollback_run)
                    repository.append_attempt_event(rollback_event)
                    raise RuntimeError("forced coverage transaction rollback")
            with self.assertRaises(TIAResearchRunCoverageNotFound):
                repository.get_for_business(rollback_run.run_id, business_id=business_id)
            self.assertEqual(repository.list_attempt_events_for_request(
                rollback_run.request_id, business_id=business_id,
            ), ())

            other_scope = replace(
                prior.scope, group_id="GROUP-OTHER", company_id="COMPANY-OTHER",
                business_id="BUSINESS-OTHER",
            )
            other_business_run = replace(
                prior, run_id="TRUN-PG-OTHER-BUSINESS", scope=other_scope,
                idempotency_key_sha256=idempotency_digest("pg-other-business"),
                created_at="2027-01-01T00:00:00Z",
            )
            other_business_event = TIAResearchRunAttemptEvent(
                event_id="TRAE-PG-OTHER-BUSINESS", run_id=other_business_run.run_id,
                scope=other_scope, request_id=prior.request_id,
                request_version=prior.request_version, plan_digest=prior.plan_digest,
                payload_digest=prior.payload_digest,
                idempotency_key_sha256=other_business_run.idempotency_key_sha256,
                planned_query_ids=prior.planned_query_ids,
                event_type="FINALIZED", provider_id=provider_attempt.provider_id,
                provider_version=provider_attempt.provider_version,
                service_id=provider_attempt.service_id,
                occurred_at="2027-01-01T00:00:00Z",
            )
            repository.add(prior)
            repository.add(other_business_run)
            repository.append_attempt_event(other_business_event)

            base_time = datetime(2027, 1, 1, tzinfo=timezone.utc)
            for index in range(205):
                history_run = replace(
                    prior, run_id=f"TRUN-PG-HISTORY-{index:03d}",
                    idempotency_key_sha256=idempotency_digest(f"pg-history-{index}"),
                    created_at=(base_time + timedelta(seconds=index)).isoformat().replace("+00:00", "Z"),
                )
                repository.add(history_run)
                repository.append_attempt_event(TIAResearchRunAttemptEvent(
                    event_id=f"TRAE-PG-HISTORY-{index:03d}",
                    run_id=history_run.run_id, scope=prior.scope,
                    request_id=prior.request_id, request_version=prior.request_version,
                    plan_digest=prior.plan_digest, payload_digest=prior.payload_digest,
                    idempotency_key_sha256=history_run.idempotency_key_sha256,
                    planned_query_ids=prior.planned_query_ids,
                    event_type="FINALIZED", provider_id=provider_attempt.provider_id,
                    provider_version=provider_attempt.provider_version,
                    service_id=provider_attempt.service_id,
                    occurred_at=history_run.created_at,
                ))
            connection.commit()

            with self.assertRaises(TIAResearchRunCoverageNotFound):
                repository.get_for_business(other_business_run.run_id, business_id=business_id)
            base_business_runs = repository.list_for_business(
                prior.request_id, business_id=business_id, limit=10,
            )
            self.assertEqual(len(base_business_runs), 10)
            self.assertTrue(all(item.scope.business_id == business_id for item in base_business_runs))
            self.assertNotIn(other_business_run.run_id, {item.run_id for item in base_business_runs})
            with self.assertRaises(TIAResearchRunCoverageNotFound):
                repository.get_for_business(prior.run_id, business_id=other_scope.business_id)
            self.assertEqual(
                repository.list_attempt_events_for_business(
                    other_business_run.run_id, business_id=business_id,
                ),
                (),
            )
            other_business_runs = repository.list_for_business(
                prior.request_id, business_id=other_scope.business_id, limit=10,
            )
            self.assertEqual(tuple(item.run_id for item in other_business_runs), (other_business_run.run_id,))
            self.assertEqual(
                tuple(item.event_id for item in repository.list_attempt_events_for_request(
                    prior.request_id, business_id=other_scope.business_id, limit=10,
                )),
                ("TRAE-PG-OTHER-BUSINESS",),
            )

            bounded_runs = repository.list_for_business(
                prior.request_id, business_id=business_id, limit=200,
            )
            self.assertEqual(len(bounded_runs), 200)
            self.assertEqual(bounded_runs[0].run_id, "TRUN-PG-HISTORY-204")
            self.assertEqual(bounded_runs[-1].run_id, "TRUN-PG-HISTORY-005")
            with self.assertRaises(ValueError):
                repository.list_for_business(prior.request_id, business_id=business_id, limit=201)

            bounded_events = repository.list_attempt_events_for_request(
                prior.request_id, business_id=business_id, limit=200,
            )
            self.assertEqual(len(bounded_events), 200)
            self.assertEqual(bounded_events[0].event_id, "TRAE-PG-HISTORY-005")
            self.assertEqual(bounded_events[-1].event_id, "TRAE-PG-HISTORY-204")
            self.assertTrue(all(event.scope.business_id == business_id for event in bounded_events))
            with self.assertRaises(ValueError):
                repository.list_attempt_events_for_request(
                    prior.request_id, business_id=business_id, limit=201,
                )

            concurrent_item = replace(
                prior, run_id="TRUN-PG-CONCURRENT", request_id="REQ-PG-CONCURRENT",
                idempotency_key_sha256=idempotency_digest("pg-concurrent-duplicate"),
                created_at="2027-01-02T00:00:00Z",
            )
            barrier = Barrier(2)

            def insert_same_idempotency_record():
                with psycopg.connect(DSN) as concurrent_connection:
                    concurrent_connection.execute(f'SET search_path TO "{schema}"')
                    concurrent_connection.commit()
                    concurrent_repository = PostgreSQLTIAResearchRunCoverageRepository(
                        concurrent_connection,
                    )
                    barrier.wait(timeout=10)
                    persisted = concurrent_repository.add(concurrent_item)
                    concurrent_connection.commit()
                    return persisted.run_id

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = tuple(pool.map(lambda _index: insert_same_idempotency_record(), range(2)))
            self.assertEqual(results, (concurrent_item.run_id, concurrent_item.run_id))
            self.assertEqual(len(repository.list_for_business(
                concurrent_item.request_id, business_id=business_id, limit=10,
            )), 1)
            changed_duplicate = replace(
                concurrent_item, payload_digest=hashlib.sha256(b"changed-payload").hexdigest(),
            )
            with self.assertRaises(TIAResearchRunCoverageConflict):
                repository.add(changed_duplicate)
            connection.rollback()
            same_run_id_different_key = replace(
                concurrent_item,
                idempotency_key_sha256=idempotency_digest("different-idempotency-key"),
            )
            with self.assertRaises(TIAResearchRunCoverageConflict):
                repository.add(same_run_id_different_key)
            connection.rollback()
        finally:
            if connection is not None:
                connection.close()
            with psycopg.connect(DSN) as admin:
                admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')




if __name__ == "__main__":
    unittest.main()
