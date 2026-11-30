"""Acceptance tests for the explainable Company Factory classification increment."""
import sqlite3
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import (
    SQLiteVentureIntakeRepository, VentureIntakeApplicationService, VentureIntakeBrief,
)
from group_operating_systems.strategy.venture_classification import (
    SQLiteVentureClassificationRepository, VentureClassificationApplicationService,
    VentureClassificationAssessment, VentureClassificationConfidence,
    VentureClassificationKind, VentureClassificationNotFound,
    recommend_venture_classification,
)


def actor(employee="EMP-STRATEGY", principal="principal-strategy"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal, employee_id=employee,
            issuer="https://synthetic.invalid", subject=principal,
        ),
        authenticated_at="2026-11-30T09:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795950000, session_id="session:" + employee,
    )


class ContextVerifier:
    def verify(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise PermissionError("trusted context required")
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


class VentureClassificationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        self.intake_audit = Audit()
        self.audit = Audit()
        self.authorizer = Authorizer()
        self.intake = VentureIntakeApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.authorizer,
            repository=SQLiteVentureIntakeRepository(self.db),
            audit_sink=self.intake_audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_intake.create",
                "read": "strategy.venture_intake.read",
                "update": "strategy.venture_intake.update",
            },
            clock=lambda: "2026-11-30T09:30:00Z",
        )
        self.service = VentureClassificationApplicationService(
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
        self.brief = VentureIntakeBrief(
            brief_id="VBI-001", scope=self.scope, title="Recurring service",
            initial_description="A synthetic venture intake.",
            created_by="EMP-STRATEGY", created_at="2026-11-30T09:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-30T09:00:00Z",
        )
        self.intake.create(actor(), self.brief, correlation_id="create")

    def tearDown(self):
        self.db.close()

    def test_bounded_project_does_not_create_company_or_legal_entity(self):
        record = recommend_venture_classification(
            self.brief,
            VentureClassificationAssessment(
                finite_objective=True, defined_deliverables=True,
                closure_or_handoff_criteria=True,
            ),
            classification_id="VCL-PROJECT", created_by="EMP-STRATEGY",
            created_at="2026-11-30T10:00:00Z",
        )
        self.assertEqual(record.recommendation, VentureClassificationKind.BOUNDED_PROJECT)
        self.assertEqual(record.legal_entity_status, "not_determined")
        self.assertFalse(record.source_refs_independently_verified)

    def test_continuing_business_can_remain_in_existing_company_scope(self):
        record = recommend_venture_classification(
            self.brief,
            VentureClassificationAssessment(recurring_value_delivery=True),
            classification_id="VCL-BUSINESS", created_by="EMP-STRATEGY",
            created_at="2026-11-30T10:00:00Z",
        )
        self.assertEqual(record.recommendation, VentureClassificationKind.CONTINUING_OPERATING_BUSINESS)
        self.assertEqual(record.separate_company_reasons, ())

    def test_platform_company_is_only_a_proposal_when_separate_scope_is_justified(self):
        record = recommend_venture_classification(
            self.brief,
            VentureClassificationAssessment(
                recurring_value_delivery=True,
                independent_data_or_permission_isolation_required=True,
                separate_budget_or_kpi_ownership_required=True,
            ),
            classification_id="VCL-COMPANY", created_by="EMP-STRATEGY",
            created_at="2026-11-30T10:00:00Z",
        )
        self.assertEqual(record.recommendation, VentureClassificationKind.PLATFORM_COMPANY_PROPOSAL)
        self.assertEqual(len(record.separate_company_reasons), 2)
        self.assertIn("not authorization", " ".join(record.rationale))

    def test_ambiguous_opportunity_remains_an_idea(self):
        record = recommend_venture_classification(
            self.brief, VentureClassificationAssessment(),
            classification_id="VCL-IDEA", created_by="EMP-STRATEGY",
            created_at="2026-11-30T10:00:00Z",
        )
        self.assertEqual(record.recommendation, VentureClassificationKind.IDEA)
        self.assertEqual(record.confidence, VentureClassificationConfidence.LOW)

    def test_classification_is_foundation_authorized_audited_and_versioned(self):
        assessment = VentureClassificationAssessment(
            recurring_value_delivery=True,
            source_refs=("SRC-001", "SRC-002"),
            unknowns=("Customer retention remains unvalidated.",),
        )
        first = self.service.classify(
            actor(), "VBI-001", assessment, classification_id="VCL-001",
            correlation_id="classify-1",
        )
        second = self.service.classify(
            actor(), "VBI-001", assessment, classification_id="VCL-002",
            correlation_id="classify-2",
        )
        self.assertEqual((first.version, second.version), (1, 2))
        self.assertEqual(
            self.service.get_latest(actor(), "VBI-001", correlation_id="read").classification_id,
            "VCL-002",
        )
        self.assertEqual(second.source_refs_independently_verified, False)
        self.assertEqual(len(self.audit.events), 2)
        self.assertEqual(len(self.audit.reads), 1)

    def test_classification_authorization_denial_prevents_record_creation(self):
        self.authorizer.deny = True
        with self.assertRaises(PermissionError):
            self.service.classify(
                actor(), "VBI-001", VentureClassificationAssessment(),
                classification_id="VCL-DENIED", correlation_id="denied",
            )
        self.authorizer.deny = False
        with self.assertRaises(VentureClassificationNotFound):
            self.service.get_latest(actor(), "VBI-001", correlation_id="read")

    def test_exact_scope_is_inherited_from_intake(self):
        record = self.service.classify(
            actor(), "VBI-001", VentureClassificationAssessment(),
            classification_id="VCL-SCOPE", correlation_id="scope",
        )
        self.assertEqual(record.scope, self.scope)
        self.assertEqual(self.authorizer.calls[-1][2], self.scope)


if __name__ == "__main__":
    unittest.main()
