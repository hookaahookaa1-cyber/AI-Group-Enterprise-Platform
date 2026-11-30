"""Acceptance tests for Owner-gated, versioned Company Blueprint records."""
import sqlite3
import unittest
from dataclasses import replace
from dataclasses import replace

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import VentureIntakeBrief
from group_operating_systems.strategy.venture_classification import (
    VentureClassificationKind, VentureClassificationConfidence, VentureClassificationRecord,
)
from group_operating_systems.strategy.venture_owner_decision import (
    OwnerVentureDecision, VentureOwnerDecisionRecord,
)
from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintApplicationService, CompanyBlueprintInput,
    CompanyBlueprintScopeMode, CompanyBlueprintError,
    SQLiteCompanyBlueprintRepository,
)


def actor():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal-strategy", employee_id="EMP-STRATEGY",
            issuer="https://synthetic.invalid", subject="strategy",
        ),
        authenticated_at="2026-11-30T09:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795950000, session_id="session-strategy",
    )


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def __init__(self):
        self.calls = []
        self.deny = False

    def require_scope(self, employee, permission, scope):
        self.calls.append((employee, permission, scope))
        if self.deny:
            raise PermissionError("denied")


class Audit:
    def __init__(self):
        self.events = []
        self.reads = []

    def record_strategy_event(self, **event):
        self.events.append(event)

    def record_strategy_read(self, **event):
        self.reads.append(event)


class Intake:
    def __init__(self, brief):
        self.brief = brief

    def get(self, context, brief_id, *, correlation_id):
        if brief_id != self.brief.brief_id:
            raise LookupError(brief_id)
        return self.brief


class Classification:
    def __init__(self, record):
        self.record = record

    def get_latest(self, context, brief_id, *, correlation_id):
        return self.record


class DecisionRepository:
    def __init__(self, record):
        self.record = record

    def get_for_report(self, report_id):
        if report_id != self.record.report_id:
            raise LookupError(report_id)
        return self.record


class CompanyBlueprintAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", company_id="COMP-001", business_id="BUS-001")
        self.brief = VentureIntakeBrief(
            brief_id="VBI-001", scope=self.scope, title="Recurring B2B service",
            initial_description="Synthetic business proposal.",
            created_by="EMP-STRATEGY", created_at="2026-11-30T08:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-30T08:00:00Z",
        )
        self.classification = VentureClassificationRecord(
            classification_id="VCL-001", brief_id="VBI-001", scope=self.scope,
            recommendation=VentureClassificationKind.CONTINUING_OPERATING_BUSINESS,
            confidence=VentureClassificationConfidence.MEDIUM,
            confidence_rationale="Synthetic test assessment.",
            rationale=("Ongoing service delivery is expected.",),
            source_refs=("SRC-001",), source_refs_independently_verified=False,
            assumptions=("Recurring demand is a hypothesis.",),
            unknowns=("Retention is not validated.",), separate_company_reasons=(),
            legal_entity_status="not_determined", created_by="EMP-STRATEGY",
            created_at="2026-11-30T08:30:00Z",
        )
        self.decision = VentureOwnerDecisionRecord(
            decision_id="VOD-001", report_id="VER-001", plan_id="VEP-001",
            venture_brief_id="VBI-001", scope=self.scope,
            decision=OwnerVentureDecision.APPROVE_PROCEED,
            rationale="Owner approved the next design stage.", classification_id="VCL-001",
            decided_by_principal_id="principal-owner",
            decided_by_employee_id="EMP-OWNER", decided_at="2026-11-30T09:00:00Z",
        )
        self.authorizer = Authorizer()
        self.audit = Audit()
        self.repository = SQLiteCompanyBlueprintRepository(self.db)
        self.service = CompanyBlueprintApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            repository=self.repository, intake_service=Intake(self.brief),
            classification_service=Classification(self.classification),
            owner_decision_repository=DecisionRepository(self.decision),
            audit_sink=self.audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.company_blueprint.create",
                "read": "strategy.company_blueprint.read",
            },
            clock=lambda: "2026-11-30T10:00:00Z",
        )

    def tearDown(self):
        self.db.close()

    def payload(self, **overrides):
        values = dict(
            scope_mode=CompanyBlueprintScopeMode.EXISTING_COMPANY,
            business_proposition="Provide a managed recurring B2B service.",
            proposed_business_name="Managed Service Business",
            target_customers=("SME exporters",),
            products_services=("Managed service subscription",),
            value_streams=("Customer onboarding", "Service delivery", "Renewal"),
            workflows=("Lead qualification", "Customer onboarding", "Service delivery", "Support"),
            functions=("Operations", "Customer success", "Finance", "Legal review"),
            workforce_roles=("Business lead", "Operations agent", "Customer support agent"),
            systems=("CRM", "Task management", "Finance ledger", "Knowledge base"),
            interfaces=("Internal management workspace", "Customer service portal"),
            data_domains=("Customer records", "Service evidence", "Financial records"),
            integrations=("Approved payment adapter, when separately authorized",),
            risk_controls=("Least-privilege access", "Customer data protection", "Service continuity"),
            dependencies=("Central Foundation identity and approval services",),
            budget_assumptions=("Budget is a proposal and requires separate approval.",),
            evidence_refs=("EV-001",),
            assumptions=("Initial demand is not yet validated.",),
            unknowns=("Unit economics require Finance review.",),
        )
        values.update(overrides)
        return CompanyBlueprintInput(**values)

    def test_blueprint_requires_owner_decision_and_creates_no_company_or_legal_entity(self):
        record = self.service.create(
            actor(), "VBI-001", self.payload(), report_id="VER-001",
            blueprint_id="CBP-001", correlation_id="create-1",
        )
        self.assertEqual(record.version, 1)
        self.assertEqual(record.owner_decision_id, "VOD-001")
        self.assertFalse(record.company_record_created)
        self.assertFalse(record.legal_entity_created)
        self.assertFalse(record.permissions_granted)
        self.assertFalse(record.provisioning_authorized)
        self.assertFalse(record.launch_authorized)
        self.assertFalse(record.source_refs_independently_verified)

    def test_blueprints_are_append_only_versioned_and_latest_is_scoped(self):
        first = self.service.create(
            actor(), "VBI-001", self.payload(), report_id="VER-001",
            blueprint_id="CBP-001", correlation_id="create-1",
        )
        second = self.service.create(
            actor(), "VBI-001", self.payload(
                business_proposition="Revised business proposition with updated scope.",
            ), report_id="VER-001", blueprint_id="CBP-002", correlation_id="create-2",
        )
        self.assertEqual((first.version, second.version), (1, 2))
        latest = self.service.get_latest(actor(), "VBI-001", correlation_id="read")
        self.assertEqual(latest.blueprint_id, "CBP-002")
        self.assertEqual(len(self.audit.events), 2)
        self.assertEqual(len(self.audit.reads), 1)

    def test_platform_company_proposal_requires_proposed_scope_and_name(self):
        self.service.owner_decision_repository.record = replace(
            self.decision, classification_id="VCL-002",
        )
        self.service.classification_service.record = VentureClassificationRecord(
            classification_id="VCL-002", brief_id="VBI-001", scope=self.scope,
            recommendation=VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL,
            confidence=VentureClassificationConfidence.MEDIUM,
            confidence_rationale="Synthetic assessment.",
            rationale=("Independent data isolation is required.",),
            source_refs=(), source_refs_independently_verified=False,
            assumptions=(), unknowns=("Demand remains uncertain.",),
            separate_company_reasons=("Independent data isolation is required.",),
            legal_entity_status="not_determined", created_by="EMP-STRATEGY",
            created_at="2026-11-30T08:30:00Z",
        )
        record = self.service.create(
            actor(), "VBI-001",
            self.payload(
                scope_mode=CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY,
                proposed_company_name="Proposed Platform Company",
            ),
            report_id="VER-001", blueprint_id="CBP-PLATFORM",
            correlation_id="platform",
        )
        self.assertEqual(record.scope_mode, CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY)
        self.assertFalse(record.company_record_created)

    def test_rejects_owner_decision_for_a_different_classification_version(self):
        self.service.classification_service.record = replace(
            self.classification, classification_id="VCL-REVISED",
        )
        with self.assertRaises(CompanyBlueprintError):
            self.service.create(
                actor(), "VBI-001", self.payload(), report_id="VER-001",
                blueprint_id="CBP-MISMATCH", correlation_id="mismatch",
            )

    def test_rejects_classification_created_after_owner_decision(self):
        self.service.classification_service.record = replace(
            self.classification, created_at="2026-11-30T09:30:00Z",
        )
        with self.assertRaises(CompanyBlueprintError):
            self.service.create(
                actor(), "VBI-001", self.payload(), report_id="VER-001",
                blueprint_id="CBP-STALE", correlation_id="stale",
            )

    def test_rejects_missing_or_non_approved_owner_decision(self):
        self.service.owner_decision_repository.record = VentureOwnerDecisionRecord(
            decision_id="VOD-002", report_id="VER-001", plan_id="VEP-001",
            venture_brief_id="VBI-001", scope=self.scope,
            decision=OwnerVentureDecision.REQUEST_MORE_INFORMATION,
            rationale="More evidence required.", classification_id="VCL-001",
            decided_by_principal_id="principal-owner",
            decided_by_employee_id="EMP-OWNER", decided_at="2026-11-30T09:00:00Z",
        )
        with self.assertRaises(CompanyBlueprintError):
            self.service.create(
                actor(), "VBI-001", self.payload(), report_id="VER-001",
                blueprint_id="CBP-DENIED", correlation_id="denied",
            )

    def test_limited_pilot_requires_bounded_scope_and_success_stop_criteria(self):
        self.service.owner_decision_repository.record = VentureOwnerDecisionRecord(
            decision_id="VOD-PILOT", report_id="VER-001", plan_id="VEP-001",
            venture_brief_id="VBI-001", scope=self.scope,
            decision=OwnerVentureDecision.APPROVE_LIMITED_PILOT,
            rationale="Owner approved a limited pilot.", classification_id="VCL-001",
            decided_by_principal_id="principal-owner",
            decided_by_employee_id="EMP-OWNER", decided_at="2026-11-30T09:00:00Z",
        )
        with self.assertRaises(CompanyBlueprintError):
            self.service.create(
                actor(), "VBI-001", self.payload(), report_id="VER-001",
                blueprint_id="CBP-PILOT-BAD", correlation_id="pilot-bad",
            )
        record = self.service.create(
            actor(), "VBI-001",
            self.payload(
                pilot_scope="One synthetic customer segment and one service workflow.",
                pilot_success_criteria=("At least 90% task completion.", "Stop if critical control fails."),
            ),
            report_id="VER-001", blueprint_id="CBP-PILOT", correlation_id="pilot",
        )
        self.assertTrue(record.pilot_scope)
        self.assertEqual(len(record.pilot_success_criteria), 2)

    def test_authorization_denial_prevents_blueprint_creation(self):
        self.authorizer.deny = True
        with self.assertRaises(PermissionError):
            self.service.create(
                actor(), "VBI-001", self.payload(), report_id="VER-001",
                blueprint_id="CBP-DENIED", correlation_id="denied",
            )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM group_company_blueprints").fetchone()[0],
            0,
        )


if __name__ == "__main__":
    unittest.main()
