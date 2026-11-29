"""Synthetic acceptance tests for scoped venture evaluation plan persistence."""
import sqlite3
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import VentureIntakeBrief, VentureIntakeStatus
from group_operating_systems.strategy.venture_evaluation import (
    SQLiteVentureEvaluationPlanRepository,
    VentureEvaluationApplicationService,
    VentureEvaluationConflict,
    VentureEvaluationNotFound,
    VentureProfile,
    build_venture_evaluation_plan,
)


def actor(employee="EMP-STRATEGY", principal="principal-strategy"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal, employee_id=employee,
            issuer="https://synthetic.invalid", subject=principal,
        ),
        authenticated_at="2026-11-29T09:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795950000,
        session_id="session:" + employee,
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


class VentureEvaluationPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        self.repository = SQLiteVentureEvaluationPlanRepository(self.db)
        self.authorizer = Authorizer()
        self.audit = Audit()
        self.service = VentureEvaluationApplicationService(
            context_verifier=ContextVerifier(),
            authorizer=self.authorizer,
            repository=self.repository,
            audit_sink=self.audit,
            transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_evaluation.create",
                "read": "strategy.venture_evaluation.read",
            },
        )
        self.plan = build_venture_evaluation_plan(
            self.ready_brief(), VentureProfile("digital service", ("software", "b2b_sales")),
            plan_id="VEP-001",
        )

    def tearDown(self):
        self.db.close()

    def ready_brief(self):
        return VentureIntakeBrief(
            brief_id="VBI-001", scope=self.scope, title="Example venture",
            initial_description="Synthetic venture for persistence tests.",
            created_by="EMP-STRATEGY", created_at="2026-11-29T09:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-29T09:00:00Z",
            problem_hypothesis="Problem", target_customer_hypothesis="Customer",
            proposed_solution_hypothesis="Solution", geography_hypothesis="Geography",
            revenue_hypothesis="Revenue", status=VentureIntakeStatus.READY_FOR_DISCOVERY,
        )

    def test_create_read_and_audit_are_foundation_authorized(self):
        saved = self.service.create(actor(), self.plan, correlation_id="plan-create")
        loaded = self.service.get(actor(), "VEP-001", correlation_id="plan-read")
        self.assertEqual(saved, self.plan)
        self.assertEqual(loaded, self.plan)
        self.assertEqual(self.authorizer.calls[0][1], "strategy.venture_evaluation.create")
        self.assertEqual(self.authorizer.calls[1][1], "strategy.venture_evaluation.read")
        self.assertEqual(self.audit.events[0]["action"], "venture_evaluation_plan.created")
        self.assertEqual(self.audit.reads[0]["record_id"], "VEP-001")

    def test_duplicate_plan_id_is_rejected(self):
        self.service.create(actor(), self.plan, correlation_id="c1")
        with self.assertRaises(VentureEvaluationConflict):
            self.service.create(actor(), self.plan, correlation_id="c2")

    def test_scope_listing_is_exact_and_persisted_after_reopen(self):
        self.service.create(actor(), self.plan, correlation_id="c1")
        other = Scope("GRP-001", company_id="CO-002", business_id="BUS-OTHER")
        self.assertEqual(self.service.list_for_scope(
            actor(), other, correlation_id="c2"
        ), ())
        self.db.commit()
        reopened = sqlite3.connect(":memory:")
        self.db.backup(reopened)
        restored_repo = SQLiteVentureEvaluationPlanRepository(reopened)
        self.assertEqual(restored_repo.get("VEP-001"), self.plan)
        reopened.close()

    def test_authorization_denial_prevents_creation_and_read(self):
        self.authorizer.deny = True
        with self.assertRaises(PermissionError):
            self.service.create(actor(), self.plan, correlation_id="c1")
        self.authorizer.deny = False
        self.service.create(actor(), self.plan, correlation_id="c2")
        self.authorizer.deny = True
        with self.assertRaises(PermissionError):
            self.service.get(actor(), "VEP-001", correlation_id="c3")

    def test_missing_plan_is_not_found(self):
        with self.assertRaises(VentureEvaluationNotFound):
            self.service.get(actor(), "VEP-MISSING", correlation_id="c1")

    def test_plan_service_has_no_dispatch_or_commitment_authority(self):
        self.assertFalse(self.plan.dispatch_authorized)
        self.assertTrue(self.plan.owner_approval_required_for_commitments)
        self.assertFalse(hasattr(self.service, "dispatch"))
        self.assertFalse(hasattr(self.service, "approve_commitment"))

    def test_exact_permission_references_are_required(self):
        with self.assertRaises(ValueError):
            VentureEvaluationApplicationService(
                context_verifier=ContextVerifier(), authorizer=Authorizer(),
                repository=self.repository, audit_sink=self.audit,
                transaction_context=lambda: self.db,
                permission_refs={"create": "only.create"},
            )


if __name__ == "__main__":
    unittest.main()
