"""HTTP tests for the authenticated, Owner-gated Company Blueprint API."""
import sqlite3
import unittest

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import (
    SQLiteVentureIntakeRepository, VentureIntakeApplicationService,
)
from group_operating_systems.strategy.venture_classification import (
    SQLiteVentureClassificationRepository, VentureClassificationApplicationService,
)
from group_operating_systems.strategy.venture_classification import VentureClassificationAssessment
from group_operating_systems.strategy.venture_owner_decision import (
    OwnerVentureDecision, VentureOwnerDecisionRecord,
)
from group_operating_systems.strategy.company_blueprint import (
    SQLiteCompanyBlueprintRepository, CompanyBlueprintApplicationService,
)


class FakeFoundation:
    def __init__(self):
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="principal-strategy", employee_id="EMP-STRATEGY",
                issuer="https://synthetic.invalid", subject="strategy",
            ),
            authenticated_at="2026-11-30T09:00:00+00:00",
            authentication_method="synthetic_test_fixture",
            expires_at=1795950000, session_id="s" * 32,
        )

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return self.context

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def require_scope(self, employee, permission, scope):
        if employee != "EMP-STRATEGY" or not permission or not isinstance(scope, Scope):
            raise PermissionError("denied")


class Audit:
    def record_strategy_event(self, **event):
        pass

    def record_strategy_read(self, **event):
        pass


class DecisionRepository:
    def __init__(self, scope):
        self.scope = scope

    def get_for_report(self, report_id):
        return VentureOwnerDecisionRecord(
            decision_id="VOD-API-001", report_id=report_id, plan_id="VEP-API-001",
            venture_brief_id="VBI-API-001", scope=self.scope,
            decision=OwnerVentureDecision.APPROVE_PROCEED,
            rationale="Owner approved the blueprint design stage.",
            classification_id="VCL-API-001",
            decided_by_principal_id="principal-owner",
            decided_by_employee_id="EMP-OWNER", decided_at="2026-11-30T11:00:00Z",
        )


class CompanyBlueprintApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.foundation = FakeFoundation()
        self.audit = Audit()
        self.authorizer = Authorizer()
        self.scope = Scope("GRP-001", company_id="COMP-001", business_id="BUS-001")
        self.intake = VentureIntakeApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            repository=SQLiteVentureIntakeRepository(self.db),
            audit_sink=self.audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_intake.create",
                "read": "strategy.venture_intake.read",
                "update": "strategy.venture_intake.update",
            },
            clock=lambda: "2026-11-30T09:30:00Z",
        )
        from group_operating_systems.strategy.venture_intake import VentureIntakeBrief
        self.intake.create(
            self.foundation.context,
            VentureIntakeBrief(
                brief_id="VBI-API-001", scope=self.scope, title="Recurring API service",
                initial_description="Synthetic business for API acceptance.",
                created_by="EMP-STRATEGY", created_at="2026-11-30T09:00:00Z",
                updated_by="EMP-STRATEGY", updated_at="2026-11-30T09:00:00Z",
            ),
            correlation_id="intake",
        )
        self.classification = VentureClassificationApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            repository=SQLiteVentureClassificationRepository(self.db),
            intake_service=self.intake, audit_sink=self.audit,
            transaction_context=lambda: self.db,
            permission_refs={
                "classify": "strategy.venture_classification.classify",
                "read": "strategy.venture_classification.read",
            },
            clock=lambda: "2026-11-30T10:00:00Z",
        )
        self.classification.classify(
            self.foundation.context, "VBI-API-001",
            VentureClassificationAssessment(recurring_value_delivery=True),
            classification_id="VCL-API-001", correlation_id="classify",
        )
        self.blueprints = CompanyBlueprintApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            repository=SQLiteCompanyBlueprintRepository(self.db),
            intake_service=self.intake, classification_service=self.classification,
            owner_decision_repository=DecisionRepository(self.scope),
            audit_sink=self.audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.company_blueprint.create",
                "read": "strategy.company_blueprint.read",
            },
            clock=lambda: "2026-11-30T10:30:00Z",
        )
        self.app = create_app(
            foundation_application=self.foundation,
            venture_intake_service=self.intake,
            venture_classification_service=self.classification,
            company_blueprint_service=self.blueprints,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()
        self.db.close()

    def payload(self):
        return {
            "report_id": "VER-API-001",
            "scope_mode": "existing_company_scope",
            "business_proposition": "A recurring B2B service.",
            "proposed_business_name": "Managed Service Business",
            "target_customers": ["SME exporters"],
            "products_services": ["Managed subscription service"],
            "value_streams": ["Onboarding", "Delivery", "Renewal"],
            "workflows": ["Lead qualification", "Onboarding", "Delivery", "Support"],
            "functions": ["Operations", "Finance", "Customer success"],
            "workforce_roles": ["Business lead", "Operations agent", "Support agent"],
            "systems": ["CRM", "Task system", "Finance ledger"],
            "interfaces": ["Internal workspace", "Customer portal"],
            "data_domains": ["Customer data", "Service evidence", "Finance"],
            "integrations": ["Approved payment adapter after separate authorization"],
            "risk_controls": ["Least privilege", "Privacy", "Continuity"],
            "dependencies": ["Group Foundation"],
            "budget_assumptions": ["Budget proposal only"],
            "evidence_refs": ["EV-API-001"],
            "assumptions": ["Demand is not yet validated"],
            "unknowns": ["Unit economics require review"],
        }

    def test_blueprint_api_creates_versioned_draft_without_provisioning(self):
        response = self.client.post(
            "/api/v1/strategy/venture-intakes/VBI-API-001/company-blueprints",
            headers=self.headers, json=self.payload(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        record = response.json()
        self.assertEqual(record["status"], "draft")
        self.assertEqual(record["version"], 1)
        self.assertFalse(record["company_record_created"])
        self.assertFalse(record["legal_entity_created"])
        self.assertFalse(record["permissions_granted"])
        self.assertFalse(record["provisioning_authorized"])
        self.assertFalse(record["launch_authorized"])
        fetched = self.client.get(
            "/api/v1/strategy/venture-intakes/VBI-API-001/company-blueprints/latest",
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["blueprint_id"], record["blueprint_id"])

    def test_blueprint_creation_requires_csrf(self):
        response = self.client.post(
            "/api/v1/strategy/venture-intakes/VBI-API-001/company-blueprints",
            json=self.payload(),
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
