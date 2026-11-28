"""Finance control lifecycle and repository tests; no payment execution."""

import sqlite3
import unittest
from decimal import Decimal
from group_operating_systems.jurisdiction import ActivityJurisdictionContext

from group_foundation.models import Scope
from group_operating_systems.finance import (
    FinanceControlPolicy,
    FinanceControlRecord,
    FinanceRecordType,
    FinanceStatus,
    FinanceTransitionError,
    SQLiteFinanceRepository,
    FinanceConcurrencyConflict,
    FinanceOwnershipChangeRejected,
)


class FinanceControlTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteFinanceRepository(self.connection)
        self.scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.request = FinanceControlRecord(
            record_id="FIN-001",
            scope=self.scope,
            record_type=FinanceRecordType.COMMITMENT_REQUEST,
            description="Proposed supplier onboarding service",
            amount=Decimal("1500.00"),
            currency="USD",
            created_by="EMP-003",
            category="professional_services",
            vendor_ref="SUP-001",
            created_at="2026-11-27T08:00:00Z",
        )

    def tearDown(self):
        self.connection.close()

    def test_commitment_request_requires_governed_approval_reference(self):
        pending = FinanceControlPolicy.submit_for_approval(
            self.request,
            actor_id="EMP-003",
            occurred_at="2026-11-27T08:05:00Z",
            approval_request_id="APR-001",
            evidence_refs=("EVD-001",),
        )
        self.assertEqual(pending.status, FinanceStatus.PENDING_APPROVAL)
        with self.assertRaises(FinanceTransitionError):
            FinanceControlPolicy.record_approval(
                pending, actor_id="EMP-001", occurred_at="2026-11-27T09:00:00Z",
                approval_request_id="APR-001", approval_verified=False,
            )
        approved = FinanceControlPolicy.record_approval(
            pending, actor_id="EMP-001", occurred_at="2026-11-27T09:00:00Z",
            approval_request_id="APR-001", approval_verified=True,
        )
        self.assertEqual(approved.status, FinanceStatus.APPROVED)
        self.assertFalse(hasattr(FinanceControlPolicy, "execute_payment"))
        self.assertFalse(hasattr(FinanceControlPolicy, "settle_commitment"))

    def test_rejection_requires_reason(self):
        pending = FinanceControlPolicy.submit_for_approval(
            self.request, actor_id="EMP-003",
            occurred_at="2026-11-27T08:05:00Z",
            approval_request_id="APR-002", evidence_refs=("EVD-002",),
        )
        with self.assertRaises(FinanceTransitionError):
            FinanceControlPolicy.reject(
                pending, actor_id="EMP-001",
                occurred_at="2026-11-27T09:00:00Z", reason="",
            )
        rejected = FinanceControlPolicy.reject(
            pending, actor_id="EMP-001",
            occurred_at="2026-11-27T09:00:00Z", reason="Budget not approved",
        )
        self.assertEqual(rejected.status, FinanceStatus.REJECTED)

    def test_historical_cost_record_requires_evidence(self):
        cost = FinanceControlRecord(
            record_id="COST-001",
            scope=self.scope,
            record_type=FinanceRecordType.COST_RECORD,
            description="Recorded historical hosting cost",
            amount=Decimal("25.00"),
            currency="USD",
            created_by="EMP-003",
            category="hosting",
        )
        with self.assertRaises(FinanceTransitionError):
            FinanceControlPolicy.record_historical_cost(
                cost, actor_id="EMP-003",
                occurred_at="2026-11-27T10:00:00Z", evidence_refs=(),
            )
        recorded = FinanceControlPolicy.record_historical_cost(
            cost, actor_id="EMP-003",
            occurred_at="2026-11-27T10:00:00Z", evidence_refs=("EVD-COST-001",),
        )
        self.assertEqual(recorded.status, FinanceStatus.RECORDED)

    def test_decimal_only_and_positive_amounts_are_enforced(self):
        with self.assertRaises(ValueError):
            FinanceControlRecord(
                record_id="FIN-BAD", scope=self.scope,
                record_type=FinanceRecordType.BUDGET_REQUEST,
                description="Bad amount", amount=1500.0, currency="USD",
                created_by="EMP-003", category="budget",
            )
        with self.assertRaises(ValueError):
            FinanceControlRecord(
                record_id="FIN-BAD2", scope=self.scope,
                record_type=FinanceRecordType.BUDGET_REQUEST,
                description="Bad amount", amount=Decimal("-1"), currency="USD",
                created_by="EMP-003", category="budget",
            )

    def test_scoped_repository_roundtrip_and_original_terms_are_immutable(self):
        self.repository.create(self.request)
        pending = FinanceControlPolicy.submit_for_approval(
            self.request, actor_id="EMP-003",
            occurred_at="2026-11-27T08:05:00Z",
            approval_request_id="APR-003", evidence_refs=("EVD-003",),
        )
        self.repository.save(pending, expected_version=1)
        self.assertEqual(self.repository.get("FIN-001"), pending)
        self.assertEqual(self.repository.list_for_scope(self.scope), (pending,))
        with self.assertRaises(FinanceConcurrencyConflict):
            self.repository.save(pending, expected_version=1)

        changed_amount = FinanceControlRecord(
            record_id="FIN-001", scope=self.scope,
            record_type=FinanceRecordType.COMMITMENT_REQUEST,
            description=self.request.description,
            amount=Decimal("2000.00"), currency="USD",
            created_by="EMP-003", category=self.request.category,
            status=FinanceStatus.PENDING_APPROVAL,
            approval_request_id="APR-003", evidence_refs=("EVD-003",),
            version=2,
        )
        with self.assertRaises(FinanceOwnershipChangeRejected):
            self.repository.save(changed_amount, expected_version=1)

    def test_pending_cross_border_commitment_cannot_be_approved_and_context_is_persisted(self):
        pending_context = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "AE"),
            connection_type="cross-border supplier commitment",
            evidence_refs=("supplier-contract:CTR-XB",),
        )
        record = FinanceControlRecord(
            record_id="FIN-XB", scope=self.scope,
            record_type=FinanceRecordType.COMMITMENT_REQUEST,
            description="Cross-border supplier commitment",
            amount=Decimal("100"), currency="AED", created_by="EMP-003",
            category="professional_services", jurisdiction_context=pending_context,
        )
        self.repository.create(record)
        restored = self.repository.get("FIN-XB")
        self.assertEqual(restored.jurisdiction_context, pending_context)
        pending = FinanceControlPolicy.submit_for_approval(
            restored, actor_id="EMP-003", occurred_at="2026-11-28T10:00:00Z",
            approval_request_id="APR-XB", evidence_refs=("EVD-XB",),
        )
        with self.assertRaisesRegex(FinanceTransitionError, "Cross-border jurisdiction review"):
            FinanceControlPolicy.record_approval(
                pending, actor_id="EMP-001", occurred_at="2026-11-28T11:00:00Z",
                approval_request_id="APR-XB", approval_verified=True,
            )


if __name__ == "__main__":
    unittest.main()
