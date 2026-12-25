"""Disposable PostgreSQL TIA request-to-report business-domain vertical slice.

The test exercises the composed PostgreSQL repositories and services. It does
not claim HTTP/Foundation authentication or production RLS acceptance.
"""
from __future__ import annotations
import os
import unittest
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from tia.analysis import CostComponent, LandedCostScenario, RiskDisposition, RiskFlag, RiskSeverity
from tia.analysis.operational import (
    OperationalAnalysisStatus, OperationalInput, OperationalInputOrigin,
    OperationalInputVerificationState,
)
from tia.requests import OperationalModule
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.discovery import CandidateSeed
from tia.evidence import EvidenceItem, EvidencePolarity
from tia.offers import Offer
from tia.outreach import RFQDraft
from tia.requests import BuyerMode, ProductRequirements, TradeRequest, TradeRequestLifecycle, TradeRequestStatus
from tia.verification import VerificationOutcome
from tia.postgres_migrations import apply_tia_business_postgres_migrations

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires disposable PostgreSQL 17 and AI_GROUP_POSTGRES_DSN")
class TIARequestToReportPostgreSQLVerticalSliceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = "tia_request_report_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{cls.schema}"')
        cls.connection = psycopg.connect(DSN)
        cls.connection.execute(f'SET search_path TO "{cls.schema}"')
        cls.connection.commit()
        apply_tia_business_postgres_migrations(cls.connection)
        cls.connection.commit()
        # This minimal fixture proves connection-bound business composition only.
        # It deliberately does not impersonate Foundation authentication.
        foundation = SimpleNamespace(repository=SimpleNamespace(connection=cls.connection))
        from tia.postgres_runtime import build_postgres_tia_composition
        cls.composition = build_postgres_tia_composition(
            cls.connection, foundation_application=foundation,
        )

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{cls.schema}" CASCADE')

    def test_real_foundation_postgres_session_authorization_and_audit_compose_with_tia_api(self):
        import hashlib
        from datetime import datetime, timedelta, timezone
        from fastapi.testclient import TestClient
        from group_foundation.application import FoundationApplication
        from group_foundation.models import (
            Assignment, AssignmentStatus, Business, Company, Department, Employee,
            Group, IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
            PrincipalIdentity, RolePermissionGrant,
        )
        from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
        from group_foundation.repository import ScopedPermissionGrant
        from group_foundation.trusted_identity import ExternalIdentityBinding, IdentitySession
        from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
        from tia.postgres_runtime import build_postgres_tia_composition

        self.connection.commit()
        foundation_repository = PostgreSQLFoundationWorkforceRepository(self.connection)
        scope = Scope(
            "GRP-PG-REAL-FOUNDATION", company_id="CO-PG-REAL-FOUNDATION",
            business_id="BUS-PG-REAL-FOUNDATION",
        )
        employee_id = "EMP-PG-REAL-FOUNDATION"
        principal_id = "IDENT-PG-REAL-FOUNDATION"
        issuer = "https://tia-foundation-test.example"
        subject = "subject:owner:postgres-integration"
        owner_id = "OWNER"
        permissions = (
            "tia.request.create", "tia.analysis.run", "tia.report.generate",
        )
        with foundation_repository.transaction():
            foundation_repository.add_group(Group(scope.group_id, "TIA Foundation Test Group"))
            foundation_repository.add_company(Company(
                scope.company_id, scope.group_id, "TIA Foundation Test Company", "active",
            ))
            foundation_repository.add_business(Business(
                scope.business_id, scope.group_id, scope.company_id,
                "TIA Foundation Test Business", "active",
            ))
            foundation_repository.add_department(Department("DEP-PG-REAL-FOUNDATION", "Trade"))
            foundation_repository.add_employee(Employee(
                employee_id, "TIA PostgreSQL Owner", "human",
            ))
            foundation_repository.add_role(JobRole(
                "ROLE-PG-REAL-FOUNDATION", "TIA Owner", "DEP-PG-REAL-FOUNDATION",
            ))
            foundation_repository.add_assignment(Assignment(
                "ASN-PG-REAL-FOUNDATION", employee_id, "ROLE-PG-REAL-FOUNDATION",
                scope, AssignmentStatus.ACCEPTED,
            ))
            foundation_repository.add_identity(PrincipalIdentity(
                principal_id, employee_id, "human", IdentityStatus.ACTIVE,
            ))
            for index, permission in enumerate(permissions, start=1):
                foundation_repository.add_permission_definition(PermissionDefinition(
                    permission, f"TIA integration permission {permission}",
                    False, PermissionStatus.ACTIVE, owner_id,
                ))
                foundation_repository.add_role_permission(RolePermissionGrant(
                    f"RPM-PG-REAL-{index}", "ROLE-PG-REAL-FOUNDATION", permission,
                    scope, owner_id, True,
                ))
                foundation_repository.add_scoped_grant(ScopedPermissionGrant(
                    f"SGR-PG-REAL-{index}", employee_id, permission,
                    scope, owner_id, True,
                ))
            foundation_repository.identity_binding_store.add(ExternalIdentityBinding(
                issuer, subject, principal_id, employee_id, True,
            ))
            csrf_token = "csrf-pg-real-foundation-" + uuid4().hex
            session_id = uuid4().hex
            foundation_repository.identity_session_store.create(IdentitySession(
                session_id, principal_id, employee_id, issuer, subject,
                datetime.now(timezone.utc).isoformat(),
                int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
                csrf_token_digest=hashlib.sha256(csrf_token.encode("utf-8")).hexdigest(),
            ))

        foundation = FoundationApplication(foundation_repository)
        composition = build_postgres_tia_composition(
            self.connection, foundation_application=foundation,
        )
        client = TestClient(composition.api_app)
        client.cookies.set(SESSION_COOKIE_NAME, session_id)
        client.cookies.set(CSRF_COOKIE_NAME, csrf_token)
        headers = {"x-csrf-token": csrf_token, "Idempotency-Key": "pg-real-foundation-request-001"}
        try:
            # Inject failure at the real Foundation PostgreSQL audit boundary.
            # The request row and action audit must share one actual transaction.
            original_append_audit = foundation_repository.append_audit

            def fail_request_action_audit(event):
                if event.action == "tia.request.create":
                    raise RuntimeError("injected TIA action-audit append failure")
                return original_append_audit(event)

            foundation_repository.append_audit = fail_request_action_audit
            try:
                with self.assertRaisesRegex(
                    RuntimeError, "injected TIA action-audit append failure",
                ):
                    client.post(
                        "/api/v1/tia/requests",
                        headers={**headers, "Idempotency-Key": "pg-real-audit-failure-rollback-001"},
                        json={
                            "scope": {
                                "group_id": scope.group_id,
                                "company_id": scope.company_id,
                                "business_id": scope.business_id,
                            },
                            "title": "Must roll back when Foundation audit append fails",
                            "trade_type": "cross_trade",
                            "product": {"product_name": "Crude Fish Oil"},
                            "selected_operational_modules": ["shipping_feasibility", "tax"],
                        },
                    )
            finally:
                foundation_repository.append_audit = original_append_audit

            self.assertEqual(
                composition.repositories["trade_requests"].list_for_business(
                    scope.business_id, limit=100,
                ),
                (),
                "request row must not survive a failed real Foundation audit append",
            )
            # The repository read above opens a fresh psycopg transaction.
            # End that test-owned read transaction before the next standalone
            # Foundation scope authorization, which correctly requires idle.
            self.connection.commit()

            created = client.post(
                "/api/v1/tia/requests", headers=headers,
                json={
                    "scope": {
                        "group_id": scope.group_id, "company_id": scope.company_id,
                        "business_id": scope.business_id,
                    },
                    "title": "Real Foundation PostgreSQL authenticated TIA journey",
                    "trade_type": "cross_trade",
                    "product": {"product_name": "Crude Fish Oil"},
                    "selected_operational_modules": ["shipping_feasibility", "tax"],
                },
            )
            self.assertEqual(created.status_code, 201, created.text)
            request_id = created.json()["request_id"]

            endpoint = f"/api/v1/tia/requests/{request_id}/operational-assessments"
            assessment_payload = {"inputs": [
                {"key": "origin_port", "value": "Callao"},
                {"key": "destination_port", "value": "Shanghai"},
                {"key": "cargo_description", "value": "Crude fish oil"},
                {
                    "key": "cargo_quantity", "value": "500 MT",
                    "source_reference": "SRC-PG-REAL-FOUNDATION",
                    "origin": "source_stated", "verification_state": "unverified",
                    "source_evidence_ids": ["EVD-PG-REAL-FOUNDATION"],
                    "source_published_at": "2026-12-20T08:00:00Z",
                    "observed_at": "2026-12-24T09:00:00Z",
                    "collected_at": "2026-12-24T09:05:00Z",
                    "confidence_note": "Synthetic evidence fixture; corroboration remains open.",
                },
                {"key": "ready_date", "value": "2027-01-15"},
                {"key": "transport_mode", "value": "ocean"},
            ]}
            assessed = client.post(
                endpoint, params={"business_id": scope.business_id}, headers=headers,
                json=assessment_payload,
            )
            self.assertEqual(assessed.status_code, 200, assessed.text)
            assessment = assessed.json()
            self.assertEqual(assessment["version"], 1)

            # An identical retry must reuse the immutable v1 row and create no history.
            repeated = client.post(
                endpoint, params={"business_id": scope.business_id}, headers=headers,
                json=assessment_payload,
            )
            self.assertEqual(repeated.status_code, 200, repeated.text)
            self.assertTrue(repeated.json()["reused"])
            self.assertEqual(repeated.json()["assessment_id"], assessment["assessment_id"])
            self.assertEqual(repeated.json()["version"], 1)
            self.assertEqual(repeated.json()["changed_modules"], [])

            # Changing cargo quantity affects shipping only; tax result carries forward.
            changed_payload = {"inputs": [
                {**item, "value": "750 MT"} if item["key"] == "cargo_quantity" else item
                for item in assessment_payload["inputs"]
            ]}
            changed = client.post(
                endpoint, params={"business_id": scope.business_id}, headers=headers,
                json=changed_payload,
            )
            self.assertEqual(changed.status_code, 200, changed.text)
            changed_assessment = changed.json()
            self.assertEqual(changed_assessment["version"], 2)
            self.assertFalse(changed_assessment["reused"])
            self.assertEqual(changed_assessment["changed_modules"], ["shipping_feasibility"])
            self.assertEqual(
                next(item for item in changed_assessment["results"] if item["module"] == "tax"),
                next(item for item in assessment["results"] if item["module"] == "tax"),
            )

            # Completing only the TAX module inputs must advance the next
            # immutable assessment without changing the already assessed shipping output.
            tax_inputs = [
                {"key": "transaction_structure", "value": "synthetic cross-trade fixture"},
                {"key": "legal_entities", "value": "synthetic seller; synthetic buyer"},
                {"key": "relevant_jurisdictions", "value": "synthetic origin; synthetic destination"},
                {"key": "title_transfer", "value": "not established in synthetic fixture"},
                {"key": "tax_base", "value": "1250"},
                {"key": "tax_base_currency", "value": "USD"},
                {"key": "official_tax_evidence_ref", "value": "SYNTHETIC-TAX-EVIDENCE"},
                {"key": "qualified_tax_review_ref", "value": "SYNTHETIC-TAX-REVIEW"},
            ]
            tax_completed_payload = {
                "inputs": [*changed_payload["inputs"], *tax_inputs],
            }
            tax_completed = client.post(
                endpoint, params={"business_id": scope.business_id}, headers=headers,
                json=tax_completed_payload,
            )
            self.assertEqual(tax_completed.status_code, 200, tax_completed.text)
            tax_assessment = tax_completed.json()
            self.assertEqual(tax_assessment["version"], 3)
            self.assertFalse(tax_assessment["reused"])
            self.assertEqual(tax_assessment["changed_modules"], ["tax"])
            self.assertEqual(
                next(item for item in tax_assessment["results"] if item["module"] == "shipping_feasibility"),
                next(item for item in changed_assessment["results"] if item["module"] == "shipping_feasibility"),
            )
            self.assertEqual(
                next(item for item in tax_assessment["results"] if item["module"] == "tax")["status"],
                "review_required",
            )

            denied = client.post(
                endpoint, params={"business_id": "BUS-OTHER"}, headers=headers,
                json={"inputs": []},
            )
            self.assertEqual(denied.status_code, 403, denied.text)

            generated = client.post(
                "/api/v1/tia/reports", params={"business_id": scope.business_id},
                headers=headers, json={"request_id": request_id},
            )
            self.assertEqual(generated.status_code, 201, generated.text)
            report = generated.json()
            self.assertIn("shipping_feasibility: ready_for_analyst", report["markdown"])
            self.assertIn("tax: review_required", report["markdown"])
            # Historical v1/v2 snapshots intentionally retain their original
            # incomplete state; only the latest open-items section must be current.
            latest_open_items = report["markdown"].split("## 10. Open Items & Limitations", 1)[1]
            self.assertNotIn("Operational module tax is incomplete", latest_open_items)
            self.assertIn("Operational module tax is ready for qualified review", latest_open_items)
            self.assertIn("EVD-PG-REAL-FOUNDATION", report["markdown"])
            self.assertIn(f"Assessment {assessment['assessment_id']} v1", report["markdown"])
            self.assertIn(f"Assessment {changed_assessment['assessment_id']} v2", report["markdown"])
            self.assertIn(f"Assessment {tax_assessment['assessment_id']} v3", report["markdown"])
            self.assertEqual(report["markdown"].count("Input cargo_quantity"), 3)

            self.connection.commit()
            stored_assessment = composition.repositories["operational_assessments"].latest_for_request(
                request_id, business_id=scope.business_id,
            )
            self.assertEqual(stored_assessment.assessment_id, tax_assessment["assessment_id"])
            self.assertEqual(stored_assessment.version, 3)
            stored_report = composition.repositories["reports"].get_for_business(
                report["report_id"], business_id=scope.business_id,
            )
            self.assertEqual(stored_report.markdown, report["markdown"])
            actions = {
                row[0] for row in self.connection.execute(
                    "SELECT action FROM audit_events WHERE resource_id IN (%s,%s,%s)",
                    (request_id, stored_assessment.assessment_id, report["report_id"]),
                ).fetchall()
            }
            self.assertTrue({"tia.request.create", "tia.operational_analysis.run", "tia.report.generate"}.issubset(actions))
            self.assertTrue(all(
                repository.connection is self.connection
                for repository in composition.repositories.values()
            ))
            self.assertIs(foundation.repository.connection, self.connection)
            self.assertEqual(foundation.repository.identity_session_store.get(session_id).session_id, session_id)
        finally:
            client.close()
            self.connection.rollback()

    def test_authenticated_postgres_api_request_assessment_report_and_business_isolation(self):
        from contextlib import contextmanager
        from fastapi.testclient import TestClient
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from ai_group_api.dependencies import require_csrf
        from tia.postgres_runtime import build_postgres_tia_composition

        class FoundationRepository:
            def __init__(self, connection):
                self.connection = connection
                self.audit_events = []

            @contextmanager
            def transaction(self):
                # Caller owns the shared PostgreSQL transaction; test commits
                # only after the complete HTTP journey has been exercised.
                yield

            def get_business(self, business_id):
                if business_id != "BUS-PG-AUTH-001":
                    return None
                return SimpleNamespace(
                    group_id="GRP-PG-AUTH", company_id="CO-PG-AUTH",
                    business_id=business_id,
                )

            def append_audit(self, event):
                self.audit_events.append(event)

        class FoundationApplication:
            def __init__(self, connection):
                self.repository = FoundationRepository(connection)
                self.authorization_checks = []

            def check_scope_access_as(self, context, *, permission, scope):
                self.authorization_checks.append((context, permission, scope))
                if (
                    context.principal.employee_id != "EMP-PG-AUTH"
                    or scope.business_id != "BUS-PG-AUTH-001"
                ):
                    raise PermissionError("synthetic exact-scope denial")

        foundation = FoundationApplication(self.connection)
        composition = build_postgres_tia_composition(
            self.connection, foundation_application=foundation,
        )
        context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="P-PG-AUTH", employee_id="EMP-PG-AUTH",
                issuer="https://synthetic.invalid", subject="P-PG-AUTH",
            ),
            authenticated_at="2026-12-24T10:00:00+00:00",
            authentication_method="synthetic_postgres_api_test",
            expires_at=1795860000, session_id="session:EMP-PG-AUTH",
        )
        composition.api_app.dependency_overrides[require_csrf] = lambda: context
        client = TestClient(composition.api_app)
        try:
            created = client.post(
                "/api/v1/tia/requests",
                headers={"Idempotency-Key": "pg-authenticated-journey-001"},
                json={
                    "scope": {
                        "group_id": "GRP-PG-AUTH", "company_id": "CO-PG-AUTH",
                        "business_id": "BUS-PG-AUTH-001",
                    },
                    "title": "PostgreSQL authenticated operational acceptance",
                    "trade_type": "cross_trade",
                    "product": {"product_name": "Crude Fish Oil"},
                    "selected_operational_modules": ["shipping_feasibility", "tax"],
                },
            )
            self.assertEqual(created.status_code, 201, created.text)
            request_id = created.json()["request_id"]

            endpoint = f"/api/v1/tia/requests/{request_id}/operational-assessments"
            assessed = client.post(
                endpoint, params={"business_id": "BUS-PG-AUTH-001"},
                json={"inputs": [
                    {"key": "origin_port", "value": "Callao"},
                    {"key": "destination_port", "value": "Shanghai"},
                    {"key": "cargo_description", "value": "Crude fish oil"},
                    {
                        "key": "cargo_quantity", "value": "500 MT",
                        "source_reference": "SRC-PG-AUTH-01",
                        "origin": "source_stated", "verification_state": "unverified",
                        "source_evidence_ids": ["EVD-PG-AUTH-01"],
                        "source_published_at": "2026-12-20T08:00:00Z",
                        "observed_at": "2026-12-24T09:00:00Z",
                        "collected_at": "2026-12-24T09:05:00Z",
                        "confidence_note": "Synthetic fixture; no independent corroboration.",
                    },
                    {"key": "ready_date", "value": "2027-01-15"},
                    {"key": "transport_mode", "value": "ocean"},
                ]},
            )
            self.assertEqual(assessed.status_code, 200, assessed.text)
            assessment = assessed.json()
            self.assertEqual(assessment["version"], 1)
            cargo = next(item for item in assessment["inputs"] if item["key"] == "cargo_quantity")
            self.assertEqual(cargo["source_evidence_ids"], ["EVD-PG-AUTH-01"])

            denied = client.post(
                endpoint, params={"business_id": "BUS-OTHER"},
                json={"inputs": []},
            )
            self.assertEqual(denied.status_code, 403, denied.text)

            report_response = client.post(
                "/api/v1/tia/reports", params={"business_id": "BUS-PG-AUTH-001"},
                json={"request_id": request_id},
            )
            self.assertEqual(report_response.status_code, 201, report_response.text)
            report = report_response.json()
            self.assertIn("shipping_feasibility: ready_for_analyst", report["markdown"])
            self.assertIn("tax: incomplete", report["markdown"])
            self.assertIn("EVD-PG-AUTH-01", report["markdown"])

            self.connection.commit()
            persisted = composition.repositories["operational_assessments"].latest_for_request(
                request_id, business_id="BUS-PG-AUTH-001",
            )
            self.assertEqual(persisted.assessment_id, assessment["assessment_id"])
            self.assertEqual(
                next(item.source_evidence_ids for item in persisted.inputs if item.key == "cargo_quantity"),
                ("EVD-PG-AUTH-01",),
            )
            stored_report = composition.repositories["reports"].get_for_business(
                report["report_id"], business_id="BUS-PG-AUTH-001",
            )
            self.assertEqual(stored_report.markdown, report["markdown"])
            self.assertEqual(len(foundation.repository.audit_events), 3)
            self.assertEqual(
                {event.action for event in foundation.repository.audit_events},
                {"tia.request.create", "tia.operational_analysis.run", "tia.report.generate"},
            )
            self.assertTrue(all(
                repository.connection is self.connection
                for repository in composition.repositories.values()
            ))
        finally:
            client.close()
            composition.api_app.dependency_overrides.clear()
            self.connection.rollback()

    def test_single_selected_module_partial_completion_and_report_refresh(self):
        app = self.composition.tia_application
        scope = Scope(
            "GRP-PG-SELECTED-ONLY", "CO-PG-SELECTED-ONLY", "BUS-PG-SELECTED-ONLY",
        )
        request = TradeRequest(
            request_id="REQ-PG-SELECTED-ONLY-" + uuid4().hex[:8],
            scope=scope,
            title="Single-module operational readiness",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=(),
            selected_operational_modules=(OperationalModule.SHIPPING_FEASIBILITY,),
            created_by="TEST-OWNER",
            created_at="2026-12-24T10:00:00Z",
        )
        self.composition.repositories["trade_requests"].create(request)

        partial_inputs = (
            OperationalInput("origin_port", "Callao"),
            OperationalInput("cargo_quantity", "500 MT"),
        )
        first = app.operational_assessment.assess(
            request_id=request.request_id,
            business_id=scope.business_id,
            inputs=partial_inputs,
            assessed_at="2026-12-24T10:10:00Z",
        )
        self.assertEqual(first.record.version, 1)
        statuses = {item.module: item.status for item in first.record.results}
        self.assertEqual(
            statuses[OperationalModule.SHIPPING_FEASIBILITY],
            OperationalAnalysisStatus.INCOMPLETE,
        )
        self.assertEqual(
            {module for module, status in statuses.items()
             if status is OperationalAnalysisStatus.NOT_SELECTED},
            set(OperationalModule) - {OperationalModule.SHIPPING_FEASIBILITY},
        )
        first_report = app.reporting.generate(
            request_id=request.request_id,
            business_id=scope.business_id,
            generated_by="TEST-OWNER",
            generated_at="2026-12-24T10:11:00Z",
        )
        self.assertTrue(any(
            "shipping_feasibility is incomplete" in item
            for item in first_report.open_items
        ))

        completed_inputs = (
            *partial_inputs,
            OperationalInput("destination_port", "Shanghai"),
            OperationalInput("cargo_description", "Crude fish oil"),
            OperationalInput("ready_date", "2027-01-15"),
            OperationalInput("transport_mode", "ocean"),
        )
        second = app.operational_assessment.assess(
            request_id=request.request_id,
            business_id=scope.business_id,
            inputs=completed_inputs,
            assessed_at="2026-12-24T10:20:00Z",
        )
        self.assertEqual(second.record.version, 2)
        self.assertEqual(
            second.changed_modules,
            (OperationalModule.SHIPPING_FEASIBILITY,),
        )
        second_statuses = {item.module: item.status for item in second.record.results}
        self.assertEqual(
            second_statuses[OperationalModule.SHIPPING_FEASIBILITY],
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertTrue(all(
            second_statuses[module] is OperationalAnalysisStatus.NOT_SELECTED
            for module in set(OperationalModule) - {OperationalModule.SHIPPING_FEASIBILITY}
        ))

        latest_report = app.reporting.generate(
            request_id=request.request_id,
            business_id=scope.business_id,
            generated_by="TEST-OWNER",
            generated_at="2026-12-24T10:21:00Z",
        )
        self.assertFalse(any(
            "shipping_feasibility is incomplete" in item
            for item in latest_report.open_items
        ))
        self.assertIn("shipping_feasibility: incomplete", latest_report.markdown)
        self.assertIn("shipping_feasibility: ready_for_analyst", latest_report.markdown)
        self.assertIn(f"Assessment {first.record.assessment_id} v1", latest_report.markdown)
        self.assertIn(f"Assessment {second.record.assessment_id} v2", latest_report.markdown)
        self.connection.commit()
        stored = self.composition.repositories["operational_assessments"].list_for_request(
            request.request_id, business_id=scope.business_id,
        )
        self.assertEqual(tuple(item.version for item in stored), (2, 1))
        self.assertEqual(stored[0], second.record)
        self.assertEqual(stored[1], first.record)

    def test_postgres_landed_cost_profitability_and_report_use_same_persisted_analysis(self):
        app = self.composition.tia_application
        scope = Scope(
            "GRP-PG-CALC-" + uuid4().hex[:8],
            "CO-PG-CALC-" + uuid4().hex[:8],
            "BUS-PG-CALC-" + uuid4().hex[:8],
        )
        request = TradeRequest(
            request_id="REQ-PG-CALC-" + uuid4().hex[:8],
            scope=scope,
            title="Persisted landed cost and profitability",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=(),
            selected_operational_modules=(
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            ),
            created_by="TEST-OWNER",
            created_at="2026-12-25T04:00:00Z",
        )
        self.composition.repositories["trade_requests"].create(request)
        counterparty = CounterpartyProfile(
            counterparty_id="CP-PG-CALC-" + uuid4().hex[:8],
            scope=scope,
            legal_name="Calculation Acceptance Supplier Ltd",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("SYNTHETIC-OFFER-SOURCE",),
        )
        self.composition.repositories["counterparties"].create(counterparty)
        offer = Offer(
            offer_id="OFF-PG-CALC-" + uuid4().hex[:8],
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            source_reference="SYNTHETIC-OFFER-SOURCE",
            quoted_at="2026-12-25T04:01:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(),
            source_evidence_ids=(),
            created_by="TEST-OWNER",
            created_at="2026-12-25T04:01:00Z",
        )
        self.composition.repositories["offers"].create(offer)
        analysis = app.commercial_analysis.analyze(
            (LandedCostScenario(
                offer=offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="TEST-OWNER",
                analyzed_at="2026-12-25T04:02:00Z",
                selling_price_per_tonne=Decimal("1600"),
                selling_price_currency="USD",
                selling_price_fx_rate_to_base=Decimal("1"),
            ),),
            analyst_id="TEST-OWNER",
            analyzed_at="2026-12-25T04:02:00Z",
        )
        persisted_analysis = self.composition.repositories["commercial_analyses"].get_for_business(
            analysis.analysis_id, business_id=scope.business_id,
        )
        self.assertEqual(persisted_analysis, analysis)
        inputs = (
            OperationalInput("offer_price", "1250"),
            OperationalInput("offer_currency", "USD"),
            OperationalInput("offer_fx_rate", "1"),
            OperationalInput("required_cost_components", "freight,insurance"),
            OperationalInput("landed_cost_analysis_ref", analysis.analysis_id),
            OperationalInput("selling_price", "1600"),
            OperationalInput("selling_currency", "USD"),
            OperationalInput("selling_fx_rate", "1"),
            OperationalInput("saleable_quantity", "500"),
        )
        assessed = app.operational_assessment.assess(
            request_id=request.request_id,
            business_id=scope.business_id,
            inputs=inputs,
            assessed_at="2026-12-25T04:03:00Z",
        )
        self.assertEqual(
            next(item.status for item in assessed.record.results
                 if item.module is OperationalModule.PROFITABILITY),
            OperationalAnalysisStatus.READY_FOR_ANALYST,
        )
        self.assertEqual(
            next(item.calculation_status.value for item in assessed.record.results
                 if item.module is OperationalModule.PROFITABILITY),
            "complete",
        )
        report = app.reporting.generate(
            request_id=request.request_id,
            business_id=scope.business_id,
            generated_by="TEST-OWNER",
            generated_at="2026-12-25T04:04:00Z",
        )
        section = next(
            item for item in report.sections
            if item.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(analysis.analysis_id, section.body)
        self.assertIn("1370 USD/tonne", section.body)
        self.assertIn("230 USD/tonne", section.body)
        self.assertIn("14.375", section.body)
        self.connection.commit()
        stored_assessment = self.composition.repositories["operational_assessments"].latest_for_request(
            request.request_id, business_id=scope.business_id,
        )
        self.assertEqual(stored_assessment, assessed.record)
        stored_report = self.composition.repositories["reports"].get_for_business(
            report.report_id, business_id=scope.business_id,
        )
        self.assertEqual(stored_report.markdown, report.markdown)

    def test_all_seven_operational_modules_resume_independently_in_postgres(self):
        app = self.composition.tia_application
        # This scenario isolates readiness/fingerprint resumption with synthetic
        # placeholders. Cross-service landed-cost reference enforcement is covered
        # separately; do not treat this readiness-only fixture as a persisted
        # commercial calculation acceptance journey.
        original_commercial_analyses = app.operational_assessment.commercial_analyses
        self.addCleanup(
            setattr, app.operational_assessment,
            "commercial_analyses", original_commercial_analyses,
        )
        app.operational_assessment.commercial_analyses = None
        scope = Scope(
            "GRP-PG-SEVEN-MODULES", "CO-PG-SEVEN-MODULES", "BUS-PG-SEVEN-MODULES",
        )
        selected = tuple(OperationalModule)
        request = TradeRequest(
            request_id="REQ-PG-SEVEN-MODULES-" + uuid4().hex[:8],
            scope=scope,
            title="Seven independently resumable operational analyses",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil"),
            target_countries=(),
            selected_operational_modules=selected,
            created_by="TEST-OWNER",
            created_at="2026-12-24T10:00:00Z",
        )
        self.composition.repositories["trade_requests"].create(request)

        values = {
            "origin_port": "SYNTHETIC-ORIGIN",
            "destination_port": "SYNTHETIC-DESTINATION",
            "cargo_description": "SYNTHETIC-CARGO",
            "cargo_quantity": "SYNTHETIC-QUANTITY",
            "ready_date": "SYNTHETIC-READY-DATE",
            "transport_mode": "SYNTHETIC-MODE",
            "offer_price": "SYNTHETIC-OFFER-PRICE",
            "offer_currency": "SYNTHETIC-OFFER-CURRENCY",
            "offer_fx_rate": "SYNTHETIC-OFFER-FX",
            "required_cost_components": "SYNTHETIC-COST-COMPONENTS",
            "landed_cost_analysis_ref": "SYNTHETIC-LANDED-COST-REF",
            "selling_price": "SYNTHETIC-SELLING-PRICE",
            "selling_currency": "SYNTHETIC-SELLING-CURRENCY",
            "selling_fx_rate": "SYNTHETIC-SELLING-FX",
            "saleable_quantity": "SYNTHETIC-SALEABLE-QUANTITY",
            "product_classification": "SYNTHETIC-PRODUCT-CLASS",
            "origin_country": "SYNTHETIC-ORIGIN-COUNTRY",
            "destination_country": "SYNTHETIC-DESTINATION-COUNTRY",
            "end_use": "SYNTHETIC-END-USE",
            "parties_screening_status": "SYNTHETIC-SCREENING-STATUS",
            "official_rule_evidence_ref": "SYNTHETIC-RULE-EVIDENCE",
            "qualified_review_ref": "SYNTHETIC-QUALIFIED-REVIEW",
            "hs_code": "SYNTHETIC-HS-CODE",
            "customs_regime": "SYNTHETIC-CUSTOMS-REGIME",
            "customs_value": "SYNTHETIC-CUSTOMS-VALUE",
            "customs_value_currency": "SYNTHETIC-CUSTOMS-CURRENCY",
            "incoterm": "SYNTHETIC-INCOTERM",
            "official_tariff_evidence_ref": "SYNTHETIC-TARIFF-EVIDENCE",
            "cargo_weight_or_volume": "SYNTHETIC-CARGO-WEIGHT-VOLUME",
            "cargo_value": "SYNTHETIC-CARGO-VALUE",
            "cargo_currency": "SYNTHETIC-CARGO-CURRENCY",
            "insurance_coverage": "SYNTHETIC-INSURANCE-COVERAGE",
            "transaction_structure": "SYNTHETIC-TRANSACTION-STRUCTURE",
            "legal_entities": "SYNTHETIC-LEGAL-ENTITIES",
            "relevant_jurisdictions": "SYNTHETIC-JURISDICTIONS",
            "title_transfer": "SYNTHETIC-TITLE-TRANSFER",
            "tax_base": "SYNTHETIC-TAX-BASE",
            "tax_base_currency": "SYNTHETIC-TAX-CURRENCY",
            "official_tax_evidence_ref": "SYNTHETIC-TAX-EVIDENCE",
            "qualified_tax_review_ref": "SYNTHETIC-TAX-REVIEW",
        }
        inputs = tuple(OperationalInput(key, value) for key, value in values.items())
        first = app.operational_assessment.assess(
            request_id=request.request_id,
            business_id=scope.business_id,
            inputs=inputs,
            assessed_at="2026-12-24T10:10:00Z",
        )
        self.assertEqual(set(first.changed_modules), set(selected))
        first_results = {item.module: item for item in first.record.results}
        for module in selected:
            expected = (
                OperationalAnalysisStatus.REVIEW_REQUIRED
                if module in {
                    OperationalModule.LICENSING_COMPLIANCE,
                    OperationalModule.CUSTOMS_TRADE,
                    OperationalModule.TAX,
                }
                else OperationalAnalysisStatus.READY_FOR_ANALYST
            )
            self.assertEqual(first_results[module].status, expected)

        independent_changes = (
            (OperationalModule.SHIPPING_FEASIBILITY, "cargo_description"),
            (OperationalModule.LANDED_COST, "offer_price"),
            (OperationalModule.PROFITABILITY, "selling_price"),
            (OperationalModule.LICENSING_COMPLIANCE, "product_classification"),
            (OperationalModule.CUSTOMS_TRADE, "hs_code"),
            (OperationalModule.FREIGHT_INSURANCE, "cargo_weight_or_volume"),
            (OperationalModule.TAX, "transaction_structure"),
        )
        previous = first
        for index, (module, changed_key) in enumerate(independent_changes, start=1):
            updated_values = dict(values)
            updated_values[changed_key] = f"SYNTHETIC-UPDATED-{index}"
            updated_inputs = tuple(
                OperationalInput(key, value)
                for key, value in updated_values.items()
            )
            current = app.operational_assessment.assess(
                request_id=request.request_id,
                business_id=scope.business_id,
                inputs=updated_inputs,
                assessed_at=f"2026-12-24T10:{10 + index:02d}:00Z",
            )
            self.assertFalse(current.reused)
            self.assertEqual(current.record.version, index + 1)
            expected_changed = (
                (OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY)
                if module is OperationalModule.LANDED_COST else (module,)
            )
            self.assertEqual(current.changed_modules, expected_changed)
            old_results = {item.module: item for item in previous.record.results}
            new_results = {item.module: item for item in current.record.results}
            for other_module in selected:
                if other_module not in expected_changed:
                    self.assertEqual(new_results[other_module], old_results[other_module])
            previous = current
            values = updated_values

        self.connection.commit()
        history = self.composition.repositories["operational_assessments"].list_for_request(
            request.request_id, business_id=scope.business_id,
        )
        self.assertEqual(tuple(item.version for item in history), tuple(range(8, 0, -1)))
        self.assertEqual(history[0], previous.record)

        report = app.reporting.generate(
            request_id=request.request_id,
            business_id=scope.business_id,
            generated_by="TEST-OWNER",
            generated_at="2026-12-24T11:00:00Z",
        )
        persisted_report = self.composition.repositories["reports"].get_for_business(
            report.report_id, business_id=scope.business_id,
        )
        self.assertEqual(persisted_report, report)
        self.assertIn("shipping_feasibility: ready_for_analyst", report.markdown)
        self.assertIn("landed_cost: ready_for_analyst", report.markdown)
        self.assertIn("profitability: ready_for_analyst", report.markdown)
        self.assertIn("licensing_compliance: review_required", report.markdown)
        self.assertIn("customs_trade: review_required", report.markdown)
        self.assertIn("freight_insurance: ready_for_analyst", report.markdown)
        self.assertIn("tax: review_required", report.markdown)
        self.assertIn("no legal/customs/tax clearance is implied", report.markdown.lower())

    def test_request_discovery_evidence_verification_rfq_offer_analysis_risk_report(self):
        app = self.composition.tia_application
        repos = self.composition.repositories
        scope = Scope("GRP-PG-E2E", "CO-PG-E2E", "BUS-PG-E2E")
        now = "2026-12-22T10:00:00Z"

        request = TradeRequest(
            request_id="REQ-PG-E2E-001", scope=scope,
            title="Crude fish oil supplier qualification",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",), annual_quantity_tonnes=Decimal("12000"),
            open_questions=("Confirm buyer TOTOX requirement.",),
            selected_operational_modules=tuple(OperationalModule),
            created_by="TEST-OWNER", created_at=now,
        )
        repos["trade_requests"].create(request)
        ready = TradeRequestLifecycle.transition(
            request, target=TradeRequestStatus.READY_FOR_DISCOVERY,
            actor_id="TEST-OWNER", occurred_at=now,
        )
        repos["trade_requests"].save(ready, expected_version=request.version)
        discovering = TradeRequestLifecycle.transition(
            ready, target=TradeRequestStatus.IN_DISCOVERY,
            actor_id="TEST-OWNER", occurred_at=now,
        )
        repos["trade_requests"].save(discovering, expected_version=ready.version)

        class DiscoveryFixture:
            def discover(self, _request):
                return (CandidateSeed(
                    legal_name="Pacific Marine Oils S.A.", country="Peru",
                    roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
                    source_url="https://directory.example.test/pacific",
                    source_name="Synthetic acceptance directory",
                    discovered_at=now, website_url="https://supplier.example.test",
                ),)

        discovery_result = app.discovery.run(discovering, DiscoveryFixture())
        self.assertEqual(discovery_result.accepted_count, 1)
        candidate = repos["discovery"].list_for_request(
            request.request_id, business_id=scope.business_id,
        )[0]
        counterparty = CounterpartyProfile(
            counterparty_id="CP-PG-E2E-001", scope=scope,
            legal_name=candidate.legal_name, country=candidate.country,
            roles=candidate.roles, source_refs=(candidate.source_url,),
            website_url=candidate.website_url,
        )
        repos["counterparties"].create(counterparty)

        evidence = EvidenceItem(
            evidence_id="EV-PG-E2E-001", scope=scope,
            subject_type="counterparty", subject_id=counterparty.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example.test/exports",
            source_name="Synthetic supplier page fixture", collected_at=now,
            observation="Fixture statement: supplier website lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        repos["evidence"].add_evidence(evidence)
        check = app.verification.record(
            business_id=scope.business_id, group_id=scope.group_id,
            counterparty_id=counterparty.counterparty_id,
            criterion_key="export_activity", outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=(evidence.evidence_id,),
            rationale="Synthetic fixture only; independent corroboration remains open.",
            reviewed_by="TEST-OWNER", reviewed_at=now, scope=scope,
        )

        rfq = RFQDraft(
            rfq_id="RFQ-PG-E2E-001", request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id, scope=scope,
            subject="Request for quotation — crude fish oil",
            body="Please provide formal price, available quantity, lead time and supporting documents.",
            requested_quantity_tonnes=Decimal("500"),
            requested_delivery_terms="CIF", destination_port="Shanghai",
            requested_documents=("COA", "Certificate of Origin"),
            open_questions=("Confirm offer validity and payment terms.",),
            created_by="TEST-OWNER", created_at=now,
        )
        repos["rfqs"].create(rfq)

        offer = Offer(
            offer_id="OFF-PG-E2E-001", request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id, scope=scope,
            source_reference="SYNTHETIC-INBOUND-001", quoted_at=now,
            price_per_tonne=Decimal("1250"), currency="USD",
            quantity_min_tonnes=Decimal("500"), quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF", delivery_port="Shanghai", quality_specs=(),
            source_evidence_ids=(evidence.evidence_id,),
            created_by="TEST-OWNER", created_at=now,
            open_questions=("Confirm payment terms and quote validity.",),
        )
        stored_offer = app.offer_intake.receive(offer)
        analysis = app.commercial_analysis.analyze(
            (LandedCostScenario(
                offer=stored_offer, base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance", "customs", "inland_delivery"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="TEST-OWNER", analyzed_at=now,
                assumptions=("Synthetic test inputs; not a market quote.",),
                excluded_costs=("Customs, tax and inland delivery not supplied.",),
            ),),
            analyst_id="TEST-OWNER", analyzed_at=now,
        )
        self.assertFalse(analysis.ranking_complete)

        risk = app.risk_reviews.record(
            offer_id=offer.offer_id, business_id=scope.business_id,
            reviewer_id="TEST-OWNER", reviewed_at=now,
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Synthetic evidence is not independent supplier corroboration.",
            flags=(RiskFlag(
                risk_key="export_activity", severity=RiskSeverity.MEDIUM,
                rationale="Supplier statement requires independent corroboration.",
                evidence_ids=(evidence.evidence_id,),
                mitigation="Obtain independent registry or shipment evidence.",
            ),),
        )
        operational_inputs = (
            # Shipping feasibility is ready for analyst assessment.
            OperationalInput(
                "origin_port", "Callao", "SYNTHETIC-PORTS", now,
                origin=OperationalInputOrigin.SOURCE_STATED,
                verification_state=OperationalInputVerificationState.UNVERIFIED,
                source_evidence_ids=("EV-PG-E2E-001",),
                source_published_at=now, collected_at=now,
                confidence_note="Synthetic fixture only; source statement is not independently verified.",
            ),
            OperationalInput("destination_port", "Shanghai", "SYNTHETIC-PORTS", now),
            OperationalInput("cargo_description", "Crude fish oil", "SYNTHETIC-REQUEST", now),
            OperationalInput("cargo_quantity", "500", "SYNTHETIC-REQUEST", now),
            OperationalInput("ready_date", "2027-01-15", "SYNTHETIC-REQUEST", now),
            OperationalInput("transport_mode", "ocean", "SYNTHETIC-REQUEST", now),
            # Licensing, customs and tax have complete *input presence* only;
            # each remains qualified-review-required, not cleared/approved.
            OperationalInput("product_classification", "Synthetic classification pending validation", "SYNTHETIC-CLASS", now),
            OperationalInput("origin_country", "Peru", "SYNTHETIC-REQUEST", now),
            OperationalInput("destination_country", "China", "SYNTHETIC-REQUEST", now),
            OperationalInput("end_use", "Industrial processing", "SYNTHETIC-REQUEST", now),
            OperationalInput("parties_screening_status", "not independently screened", "SYNTHETIC-STATUS", now),
            OperationalInput("official_rule_evidence_ref", "SYNTHETIC-RULE-REF", now),
            OperationalInput("qualified_review_ref", "SYNTHETIC-REVIEW-REF", now),
            OperationalInput("hs_code", "UNCONFIRMED-SYNTHETIC-HS", "SYNTHETIC-CLASS", now),
            OperationalInput("customs_regime", "unknown-pending-review", "SYNTHETIC-STATUS", now),
            OperationalInput("customs_value", "1250", "SYNTHETIC-OFFER", now),
            OperationalInput("customs_value_currency", "USD", "SYNTHETIC-OFFER", now),
            OperationalInput("incoterm", "CIF", "SYNTHETIC-OFFER", now),
            OperationalInput("official_tariff_evidence_ref", "SYNTHETIC-TARIFF-REF", now),
            OperationalInput("transaction_structure", "pending-legal-review", "SYNTHETIC-STATUS", now),
            OperationalInput("legal_entities", "synthetic buyer and supplier", "SYNTHETIC-REQUEST", now),
            OperationalInput("relevant_jurisdictions", "Peru; China", "SYNTHETIC-REQUEST", now),
            OperationalInput("title_transfer", "not established", "SYNTHETIC-STATUS", now),
            OperationalInput("tax_base", "1250", "SYNTHETIC-OFFER", now),
            OperationalInput("tax_base_currency", "USD", "SYNTHETIC-OFFER", now),
            OperationalInput("official_tax_evidence_ref", "SYNTHETIC-TAX-REF", now),
            OperationalInput("qualified_tax_review_ref", "SYNTHETIC-TAX-REVIEW-REF", now),
            # Landed cost deliberately lacks required cost components;
            # profitability and freight/insurance remain independently incomplete.
            OperationalInput("offer_price", "1250", "SYNTHETIC-OFFER", now),
            OperationalInput("offer_currency", "USD", "SYNTHETIC-OFFER", now),
            OperationalInput("offer_fx_rate", "1", "SYNTHETIC-FX", now),
        )
        operational_run = app.operational_assessment.assess(
            request_id=request.request_id, business_id=scope.business_id,
            inputs=operational_inputs, assessed_at=now,
        )
        self.assertFalse(operational_run.reused)
        self.assertEqual(operational_run.record.version, 1)
        statuses = {item.module: item.status for item in operational_run.record.results}
        self.assertEqual(len(statuses), 7)
        self.assertEqual(statuses[OperationalModule.SHIPPING_FEASIBILITY], OperationalAnalysisStatus.READY_FOR_ANALYST)
        self.assertEqual(statuses[OperationalModule.LANDED_COST], OperationalAnalysisStatus.INCOMPLETE)
        self.assertEqual(statuses[OperationalModule.PROFITABILITY], OperationalAnalysisStatus.INCOMPLETE)
        self.assertEqual(statuses[OperationalModule.LICENSING_COMPLIANCE], OperationalAnalysisStatus.REVIEW_REQUIRED)
        self.assertEqual(statuses[OperationalModule.CUSTOMS_TRADE], OperationalAnalysisStatus.REVIEW_REQUIRED)
        self.assertEqual(statuses[OperationalModule.FREIGHT_INSURANCE], OperationalAnalysisStatus.INCOMPLETE)
        self.assertEqual(statuses[OperationalModule.TAX], OperationalAnalysisStatus.REVIEW_REQUIRED)

        # Verify provenance in the durable PostgreSQL assessment record, not
        # in the human-facing report rendering (which summarizes readiness).
        persisted_assessment = app.operational_assessment.assessments.latest_for_request(
            request.request_id, business_id=scope.business_id,
        )
        self.assertEqual(persisted_assessment, operational_run.record)
        persisted_input_values = {
            item.key: item.value for item in persisted_assessment.inputs
        }
        self.assertEqual(
            persisted_input_values["official_rule_evidence_ref"],
            "SYNTHETIC-RULE-REF",
        )
        self.assertEqual(
            persisted_input_values["official_tariff_evidence_ref"],
            "SYNTHETIC-TARIFF-REF",
        )
        self.assertEqual(
            persisted_input_values["official_tax_evidence_ref"],
            "SYNTHETIC-TAX-REF",
        )

        report = app.reporting.generate(
            request_id=request.request_id, business_id=scope.business_id,
            generated_by="TEST-OWNER", generated_at=now,
        )
        persisted = repos["reports"].get_for_business(
            report.report_id, business_id=scope.business_id,
        )
        self.assertEqual(persisted, report)
        self.assertEqual(report.discovery_candidate_ids, (candidate.candidate_id,))
        self.assertEqual(report.counterparty_ids, (counterparty.counterparty_id,))
        self.assertEqual(report.verification_check_ids, (check.check_id,))
        self.assertEqual(report.rfq_ids, (rfq.rfq_id,))
        self.assertEqual(report.offer_ids, (offer.offer_id,))
        self.assertEqual(report.analysis_ids, (analysis.analysis_id,))
        self.assertEqual(report.risk_review_ids, (risk.review_id,))
        self.assertEqual(report.evidence_ids, (evidence.evidence_id,))
        self.assertIn("Confirm buyer TOTOX requirement.", report.open_items)
        self.assertIn("Confirm offer validity and payment terms.", report.open_items)
        self.assertIn("No offer is accepted", report.markdown)
        self.assertIn("Synthetic acceptance directory", report.markdown)
        self.assertIn("Synthetic fixture only", report.markdown)
        self.assertIn("ranking complete: False", report.markdown)
        self.assertIn("missing: customs, inland_delivery", report.markdown)
        self.assertIn("7A. Operational Analysis Readiness & History", report.markdown)
        self.assertIn("shipping_feasibility: ready_for_analyst", report.markdown)
        self.assertIn("origin: source_stated; verification: unverified", report.markdown)
        self.assertIn("evidence refs: EV-PG-E2E-001", report.markdown)
        self.assertIn("confidence note: Synthetic fixture only", report.markdown)
        self.assertIn("landed_cost: incomplete", report.markdown)
        self.assertIn("profitability: incomplete", report.markdown)
        self.assertIn("licensing_compliance: review_required", report.markdown)
        self.assertIn("customs_trade: review_required", report.markdown)
        self.assertIn("freight_insurance: incomplete", report.markdown)
        self.assertIn("tax: review_required", report.markdown)
        self.assertIn("no legal/customs/tax clearance is implied", report.markdown.lower())


if __name__ == "__main__":
    unittest.main()
