"""Trusted authorization and audit tests for the TIA application facade."""

import asyncio
import sqlite3
import time
from dataclasses import replace
import unittest
from types import SimpleNamespace
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import (
    ExternalIdentityBinding, VerifiedIdentityClaims,
)
from tia.application import TIAApplication, TIAAuthorizationError
from tia.companies import SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import SQLiteTIAEvidenceRepository
from tia.requests import (
    BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest,
    TradeRequestStatus,
)
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class TIAApplicationAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.foundation_repo = InMemoryRegistryRepository()
        self.foundation_repo.add_group(Group("GRP-001", "AI Group"))
        self.foundation_repo.add_company(Company("CO-001", "GRP-001", "TIA Company"))
        self.foundation_repo.add_business(Business("BUS-TIA", "GRP-001", "CO-001", "TIA"))
        self.foundation_repo.add_employee(Employee("EMP-001", "Operator"))
        self.foundation_repo.add_role(JobRole("ROLE-001", "TIA Operator", None))
        self.foundation_repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-001", "EMP-001", status=IdentityStatus.ACTIVE,
        ))
        self.foundation_repo.add_assignment(Assignment(
            "ASG-001", "EMP-001", "ROLE-001",
            Scope("GRP-001", "CO-001", "BUS-TIA"),
            AssignmentStatus.ASSIGNED,
        ))
        self.permissions = ["tia.request.create","tia.request.read","tia.request.transition","tia.counterparty.create","tia.counterparty.read","tia.evidence.add","tia.discovery.run","tia.website.inspect","tia.verification.record","tia.rfq.create","tia.rfq.read","tia.rfq.submit","tia.offer.receive","tia.offer.read","tia.analysis.run","tia.risk.review","tia.report.generate"]
        for permission in self.permissions:
            self.foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA test permission", False, PermissionStatus.ACTIVE, "OWNER",
            ))
            self.foundation_repo.add_role_permission(RolePermissionGrant(
                f"MAP-{permission}", "ROLE-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
            self.foundation_repo.add_scoped_grant(ScopedPermissionGrant(
                f"GRANT-{permission}", "EMP-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
        now = int(time.time())
        verifier = StubVerifier(VerifiedIdentityClaims(
            "https://issuer.example", "subject-001", "tia-api",
            now - 60, now + 3600, now - 30,
        ))
        self.foundation = FoundationApplication(
            self.foundation_repo, credential_verifier=verifier,
            expected_issuer="https://issuer.example", expected_audience="tia-api",
        )
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-001", "PRINCIPAL-001", "EMP-001",
        ))
        self.context = self.foundation.authenticate("opaque-test-credential")

        requests = SQLiteTradeRequestRepository(self.connection)
        counterparties = SQLiteCounterpartyRepository(self.connection)
        evidence = SQLiteTIAEvidenceRepository(self.connection)
        discovery_repo = SQLiteDiscoveryRepository(self.connection)
        verification_repo = SQLiteVerificationRepository(self.connection)
        self.tia = TIAApplication(
            self.foundation,
            trade_requests=requests,
            counterparties=counterparties,
            evidence=evidence,
            discovery=DiscoveryIngestionService(discovery_repo),
            verification=CounterpartyVerificationService(evidence, verification_repo),
            website_inspection=WebsiteInspectionService(evidence),
        )

    def tearDown(self):
        self.connection.close()

    def request(self):
        return TradeRequest(
            request_id="REQ-AUTH-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            title="Find crude fish oil suppliers",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",),
            annual_quantity_tonnes=Decimal("30000"),
            created_by="CALLER-SUPPLIED-FORGED-ACTOR",
            created_at="2026-11-27T09:00:00Z",
        )

    def test_authenticated_country_desk_uses_governed_runtime_and_audits(self):
        from tests.test_research_search_provider_runtime import make_runtime
        from tests.test_tia_country_desk_search_execution import handoff

        request = replace(
            self.request(),
            request_id="REQ-EXEC-1",
            status=TradeRequestStatus.IN_DISCOVERY,
        )
        self.tia.create_trade_request_as(self.context, request)
        runtime, adapter, verifier, guard = make_runtime()
        planned_handoff = handoff()
        planned_handoff = replace(
            planned_handoff,
            query_plan=replace(planned_handoff.query_plan, request_version=1),
        )

        result = asyncio.run(self.tia.run_country_desk_search_as(
            self.context,
            request_id="REQ-EXEC-1",
            business_id="BUS-TIA",
            handoff=planned_handoff,
            runtime=runtime,
            provider_id=adapter.provider_id,
            provider_version=adapter.provider_version,
            correlation_id="country-desk-correlation-1",
            idempotency_key="country-desk-attempt-1",
        ))

        self.assertEqual(result.usage_status, "SETTLED")
        self.assertEqual(result.coverage.planned_query_count, 2)
        self.assertTrue(result.coverage.partial)
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(guard.reserve_calls, 1)
        self.assertEqual(guard.settle_calls, 1)
        self.assertEqual(
            verifier.calls[0][1]["request_id"],
            result.search_result.request_id,
        )
        actions = [event.action for event in self.foundation_repo.audit_events]
        self.assertIn("tia.discovery.run", actions)

    def test_authenticated_country_desk_rejects_stale_handoff_before_provider_call(self):
        from tests.test_research_search_provider_runtime import make_runtime
        from tests.test_tia_country_desk_search_execution import handoff

        request = replace(
            self.request(),
            request_id="REQ-EXEC-1",
            status=TradeRequestStatus.IN_DISCOVERY,
        )
        self.tia.create_trade_request_as(self.context, request)
        runtime, adapter, _, guard = make_runtime()

        with self.assertRaisesRegex(ValueError, "stale"):
            asyncio.run(self.tia.run_country_desk_search_as(
                self.context,
                request_id="REQ-EXEC-1",
                business_id="BUS-TIA",
                handoff=handoff(),
                runtime=runtime,
                provider_id=adapter.provider_id,
                provider_version=adapter.provider_version,
                correlation_id="country-desk-correlation-2",
                idempotency_key="country-desk-attempt-2",
            ))
        self.assertEqual(adapter.calls, 0)
        self.assertEqual(guard.reserve_calls, 0)

    def test_actor_is_derived_from_trusted_context_and_audited(self):
        created = self.tia.create_trade_request_as(self.context, self.request())
        self.assertEqual(created.created_by, "EMP-001")
        stored = self.tia.get_trade_request_as(
            self.context, request_id=created.request_id, business_id="BUS-TIA",
        )
        self.assertEqual(stored.created_by, "EMP-001")
        actions = [event.action for event in self.foundation_repo.audit_events]
        self.assertIn("tia.request.create", actions)
        self.assertIn("tia.request.read", actions)

    def test_business_scope_lookup_uses_repository_port_not_concrete_mapping(self):
        class RepositoryWithoutLegacyMapping:
            def __init__(self, delegate):
                self.delegate = delegate

            def __getattr__(self, name):
                if name == "businesses":
                    raise AttributeError(name)
                return getattr(self.delegate, name)

        original_repository = self.foundation.repository
        self.foundation.repository = RepositoryWithoutLegacyMapping(original_repository)
        try:
            actor = self.tia._authorize_business(
                self.context, "tia.request.read", "BUS-TIA",
            )
        finally:
            self.foundation.repository = original_repository
        self.assertEqual(actor, "EMP-001")

    def test_request_write_rejects_split_foundation_connection_before_authorization(self):
        foundation_connection = object()
        tia_connection = object()
        self.foundation_repo.connection = foundation_connection
        original_requests = self.tia.trade_requests
        self.tia.trade_requests = SimpleNamespace(connection=tia_connection)
        try:
            with self.assertRaisesRegex(
                TIAAuthorizationError, "exact database connection",
            ):
                self.tia.create_trade_request_as(self.context, self.request())
        finally:
            self.tia.trade_requests = original_requests
            del self.foundation_repo.connection

    def test_forged_context_is_rejected_before_tia_write(self):
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        forged = TrustedRequestContext(
            TrustedPrincipal(
                "PRINCIPAL-001", "EMP-001",
                "https://issuer.example", "subject-001",
            ),
            "2026-11-27T09:00:00Z",
            "forged-session",
        )
        with self.assertRaises(AccessDeniedError):
            self.tia.create_trade_request_as(forged, self.request())
        self.assertEqual(
            self.tia.trade_requests.list_for_business("BUS-TIA"),
            (),
        )

    def test_tia_permission_subset_emits_exact_scoped_foundation_event_tuples(self):
        for permission in self.permissions:
            with self.subTest(permission=permission):
                self.tia._authorize_business(self.context, permission, "BUS-TIA")

        events = [
            event for event in self.foundation_repo.audit_events
            if event.event_id.startswith("scope-authz-allowed:")
        ]
        self.assertEqual(len(events), len(self.permissions))
        by_action = {event.action: event for event in events}
        self.assertEqual(set(by_action), set(self.permissions))
        for permission in self.permissions:
            event = by_action[permission]
            self.assertEqual(event.actor_id, "EMP-001")
            self.assertEqual(event.action, permission)
            self.assertEqual(event.resource_type, "business")
            self.assertEqual(event.resource_id, "BUS-TIA")
            self.assertEqual(event.scope_key, "business:BUS-TIA")
            self.assertEqual(event.outcome, "allowed")

    def test_missing_business_is_rejected_before_foundation_authorization(self):
        before = tuple(self.foundation_repo.audit_events)

        def unexpected_foundation_business_check(*args, **kwargs):
            self.fail("missing Business must not invoke Foundation AccessController.require")

        self.foundation.check_business_access_as = unexpected_foundation_business_check
        with self.assertRaisesRegex(TIAAuthorizationError, "Business scope is not available"):
            self.tia._authorize_business(
                self.context, "tia.request.read", "BUS-MISSING",
            )

        self.assertEqual(tuple(self.foundation_repo.audit_events), before)

    def test_cross_business_read_is_denied_at_tia_scope_boundary(self):
        self.tia.create_trade_request_as(self.context, self.request())
        with self.assertRaises(TIAAuthorizationError):
            self.tia.get_trade_request_as(
                self.context, request_id="REQ-AUTH-001", business_id="BUS-OTHER",
            )


class PostgreSQLTIACompositionTests(unittest.TestCase):
    def test_composition_wires_all_tia_repositories_and_http_routes_to_foundation_connection(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=connection),
        )
        composition = build_postgres_tia_composition(
            connection, foundation_application=foundation,
        )

        self.assertEqual(
            {
                "trade_requests", "counterparties", "evidence", "discovery",
                "verifications", "offers", "rfqs", "commercial_analyses",
                "risk_reviews", "operational_assessments", "reports",
                "offer_fact_evidence_links", "analysis_input_evidence_links",
                "d03_receipt_bindings",
            },
            set(composition.repositories),
        )
        for repository in composition.repositories.values():
            self.assertIs(repository.connection, connection)
        self.assertIs(composition.tia_application.foundation, foundation)
        self.assertIs(composition.api_app.state.foundation_application, foundation)
        self.assertTrue(any(
            route.path.startswith("/api/v1/tia/")
            for route in composition.api_app.routes
        ))

    def test_postgres_composition_keeps_automated_website_retrieval_disabled_by_default(self):
        from tia.postgres_runtime import build_postgres_tia_composition
        from tia.website_intelligence.postgres_retrieval_limiter import (
            InMemoryRetrievalReservationLimiter,
        )

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(repository=SimpleNamespace(connection=connection))
        composition = build_postgres_tia_composition(
            connection, foundation_application=foundation,
        )
        fetcher = composition.tia_application.website_inspection.fetcher
        self.assertFalse(fetcher.automated_retrieval_enabled)
        self.assertEqual(fetcher.activated_source_ids, frozenset())

        with self.assertRaisesRegex(TypeError, "shared PostgreSQL limiter"):
            build_postgres_tia_composition(
                connection,
                foundation_application=foundation,
                website_automated_retrieval_enabled=True,
                website_activated_source_ids=("SRC-NOT-ACTIVATED",),
                website_retrieval_limiter=InMemoryRetrievalReservationLimiter(),
            )

    def test_composition_wraps_the_exact_d03_application_service(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=connection),
        )
        d03_service = SimpleNamespace(
            list_approved_sources=lambda *args, **kwargs: None,
            read_approved_source=lambda *args, **kwargs: None,
            read_active_project=lambda *args, **kwargs: None,
            list_project_evidence=lambda *args, **kwargs: None,
            read_source_retrieval_grant=lambda *args, **kwargs: None,
        )
        composition = build_postgres_tia_composition(
            connection,
            foundation_application=foundation,
            d03_research_application_service=d03_service,
        )

        adapter = composition.tia_application.research_read_port
        self.assertEqual(
            type(adapter).__name__,
            "D03ResearchApplicationServiceAdapter",
        )
        self.assertIs(adapter._service, d03_service)

    def test_composition_rejects_d03_service_and_explicit_read_port_together(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=connection),
        )
        d03_service = SimpleNamespace(
            list_approved_sources=lambda *args, **kwargs: None,
            read_active_project=lambda *args, **kwargs: None,
            list_project_evidence=lambda *args, **kwargs: None,
            read_source_retrieval_grant=lambda *args, **kwargs: None,
        )
        with self.assertRaisesRegex(ValueError, "either the D03 application service"):
            build_postgres_tia_composition(
                connection,
                foundation_application=foundation,
                research_read_port=object(),
                d03_research_application_service=d03_service,
            )

    def test_composition_rejects_d03_service_without_grant_read_surface(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=connection),
        )
        incomplete_service = SimpleNamespace(
            list_approved_sources=lambda *args, **kwargs: None,
            read_active_project=lambda *args, **kwargs: None,
            list_project_evidence=lambda *args, **kwargs: None,
        )
        with self.assertRaisesRegex(TypeError, "retrieval-grant read operation"):
            build_postgres_tia_composition(
                connection,
                foundation_application=foundation,
                d03_research_application_service=incomplete_service,
            )

    def test_composition_rejects_a_foundation_connection_mismatch(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=Connection()),
        )
        with self.assertRaisesRegex(ValueError, "exact PostgreSQL connection"):
            build_postgres_tia_composition(
                connection, foundation_application=foundation,
            )

    def test_composition_rejects_non_database_connection(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        foundation = SimpleNamespace(repository=SimpleNamespace(connection=None))
        with self.assertRaisesRegex(TypeError, "PostgreSQL connection"):
            build_postgres_tia_composition(
                object(), foundation_application=foundation,
            )

    def test_composition_rejects_research_links_on_a_separate_connection(self):
        from tia.postgres_runtime import build_postgres_tia_composition

        class Connection:
            def cursor(self):
                return None

        connection = Connection()
        foundation = SimpleNamespace(
            repository=SimpleNamespace(connection=connection),
        )
        separate_links = SimpleNamespace(connection=Connection())
        with self.assertRaisesRegex(ValueError, "research project links"):
            build_postgres_tia_composition(
                connection,
                foundation_application=foundation,
                research_project_links=separate_links,
            )


if __name__ == "__main__":
    unittest.main()
