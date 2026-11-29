"""Acceptance tests for the pre-evidence D07 venture intake increment.

All identities, permissions and evidence are synthetic; no external action is performed.
"""
import sqlite3
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import (
    SQLiteVentureIntakeRepository, VentureIntakeApplicationService,
    VentureIntakeBrief, VentureIntakeConflict, VentureIntakeError,
    VentureIntakeStatus,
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


class VentureIntakeAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
        self.repo = SQLiteVentureIntakeRepository(self.db)
        self.auth = Authorizer()
        self.audit = Audit()
        self.service = VentureIntakeApplicationService(
            context_verifier=ContextVerifier(), authorizer=self.auth,
            repository=self.repo, audit_sink=self.audit,
            transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_intake.create",
                "read": "strategy.venture_intake.read",
                "update": "strategy.venture_intake.update",
            },
            clock=lambda: "2026-11-29T10:00:00Z",
        )

    def tearDown(self):
        self.db.close()

    def brief(self, brief_id="VBI-001"):
        return VentureIntakeBrief(
            brief_id=brief_id, scope=self.scope, title="Regional cold-chain service",
            initial_description="Explore a managed cold-chain service for food exporters.",
            created_by="EMP-STRATEGY", created_at="2026-11-29T09:00:00Z",
            updated_by="EMP-STRATEGY", updated_at="2026-11-29T09:00:00Z",
        )

    def test_incomplete_idea_can_be_captured_without_fabricated_evidence(self):
        saved = self.service.create(actor(), self.brief(), correlation_id="c1")
        self.assertEqual(saved.status, VentureIntakeStatus.DRAFT)
        self.assertEqual(saved.source_refs, ())
        self.assertEqual(saved.evidence_refs, ())
        self.assertEqual(len(self.audit.events), 1)

    def test_clarifying_update_is_versioned_and_survives_reopen(self):
        self.service.create(actor(), self.brief(), correlation_id="c1")
        updated = self.service.update(
            actor(), "VBI-001", expected_version=1,
            changes={
                "status": VentureIntakeStatus.CLARIFYING,
                "problem_hypothesis": "Exporters struggle to maintain temperature integrity.",
                "assumptions": ("Initial target is small and mid-sized exporters.",),
                "unknowns": ("Willingness to pay is not validated.",),
            },
            correlation_id="c2",
        )
        self.assertEqual(updated.version, 2)
        self.assertEqual(updated.status, VentureIntakeStatus.CLARIFYING)
        self.db.commit()
        reopened = sqlite3.connect(":memory:")
        # A repository bound to the original connection can be reconstructed after close/reopen;
        # this test uses a backup to verify serialized persistence without sharing the connection.
        self.db.backup(reopened)
        restored = SQLiteVentureIntakeRepository(reopened).get("VBI-001")
        self.assertEqual(restored, updated)
        reopened.close()

    def test_ready_for_discovery_requires_complete_core_hypotheses(self):
        self.service.create(actor(), self.brief(), correlation_id="c1")
        with self.assertRaises(VentureIntakeError):
            self.service.update(
                actor(), "VBI-001", expected_version=1,
                changes={"status": VentureIntakeStatus.READY_FOR_DISCOVERY},
                correlation_id="c2",
            )
        ready = self.service.update(
            actor(), "VBI-001", expected_version=1,
            changes={
                "status": VentureIntakeStatus.READY_FOR_DISCOVERY,
                "problem_hypothesis": "Temperature loss during transit.",
                "target_customer_hypothesis": "Food exporters.",
                "proposed_solution_hypothesis": "Managed cold-chain monitoring.",
                "geography_hypothesis": "Egypt to Gulf markets.",
                "revenue_hypothesis": "Per-shipment service fee.",
            },
            correlation_id="c3",
        )
        self.assertEqual(ready.status, VentureIntakeStatus.READY_FOR_DISCOVERY)

    def test_closed_brief_requires_reason_and_is_immutable(self):
        self.service.create(actor(), self.brief(), correlation_id="c1")
        with self.assertRaises(VentureIntakeError):
            self.service.update(
                actor(), "VBI-001", expected_version=1,
                changes={"status": VentureIntakeStatus.CLOSED},
                correlation_id="c2",
            )
        closed = self.service.update(
            actor(), "VBI-001", expected_version=1,
            changes={"status": VentureIntakeStatus.CLOSED, "closure_reason": "No strategic fit."},
            correlation_id="c3",
        )
        with self.assertRaises(VentureIntakeError):
            self.service.update(
                actor(), "VBI-001", expected_version=2,
                changes={"title": "Changed"}, correlation_id="c4",
            )
        self.assertEqual(closed.status, VentureIntakeStatus.CLOSED)

    def test_exact_scope_list_and_authorization_denial(self):
        self.service.create(actor(), self.brief(), correlation_id="c1")
        other_scope = Scope("GRP-001", company_id="CO-002", business_id="BUS-OTHER")
        self.assertEqual(self.service.list_for_scope(
            actor(), self.scope, correlation_id="c2"
        )[0].brief_id, "VBI-001")
        self.assertEqual(self.repo.list_for_scope(other_scope), ())
        self.auth.deny = True
        with self.assertRaises(PermissionError):
            self.service.get(actor(), "VBI-001", correlation_id="c3")

    def test_creator_must_match_authenticated_identity_and_versions_are_optimistic(self):
        bad = VentureIntakeBrief(
            brief_id="VBI-002", scope=self.scope, title="Idea",
            initial_description="Initial idea", created_by="EMP-OTHER",
            created_at="2026-11-29T09:00:00Z", updated_by="EMP-OTHER",
            updated_at="2026-11-29T09:00:00Z",
        )
        with self.assertRaises(VentureIntakeError):
            self.service.create(actor(), bad, correlation_id="c1")
        self.service.create(actor(), self.brief(), correlation_id="c2")
        with self.assertRaises(VentureIntakeConflict):
            self.service.update(
                actor(), "VBI-001", expected_version=9,
                changes={"title": "Stale update"}, correlation_id="c3",
            )


if __name__ == "__main__":
    unittest.main()
