"""Atomic shared-connection SQLite reference tests for TIA reconciliation."""
import hashlib
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from group_foundation.models import Scope
from ai_group_platform.usage import (
    ProviderUsagePolicy, SQLiteProviderUsageGuard, UsageReservationStatus,
)
from tia.agents.invocation_ledger import (
    SQLiteTIAToolInvocationLedger, ToolReconciliationRequired,
)
from tia.agents.reconciliation import (
    ProviderResultEvidence, ReconciliationAction, ReconciliationCase,
    ReconciliationNotFound, ReconciliationStatus, TIAReconciliationService,
    VerifiedEvidence,
)
from tia.agents.sqlite_reconciliation import (
    ReconciliationStoreConflict, SQLiteTIAReconciliationStore,
)
from ai_group_platform.provider_execution import ProviderUsageReceipt


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")
TOOL_REF = "tia.provider.discovery:SEARCH-01@1.2|input-v1|output-v1"
IDEMPOTENCY = "task-1:provider-call-1"
PAYLOAD_DIGEST = "sha256:payload"


class CancellationConnection(sqlite3.Connection):
    fail_sql = None

    def execute(self, sql, parameters=()):
        if self.fail_sql is not None and sql.lstrip().startswith(self.fail_sql):
            self.fail_sql = None
            raise SimulatedCancellation("injected cancellation during reconciliation transaction")
        return super().execute(sql, parameters)


class SimulatedCancellation(BaseException):
    pass


class SQLiteReconciliationStoreTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", factory=CancellationConnection)
        self.ledger = SQLiteTIAToolInvocationLedger(self.connection)
        self.usage = SQLiteProviderUsageGuard(self.connection)
        now = datetime.now(timezone.utc)
        self.usage.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-1", business_id=SCOPE.business_id,
            provider_id="SEARCH-01", service_id="company-search",
            window_start=now - timedelta(days=1),
            window_end=now + timedelta(days=1),
            unit_limit=10, spend_limit=Decimal("2.00"), currency="USD",
        ))
        self.usage.reserve(
            policy_id="POLICY-1", business_id=SCOPE.business_id,
            idempotency_key="usage:" + IDEMPOTENCY, units=3,
            reserved_cost=Decimal("0.00"), currency="USD",
            occurred_at=now, reservation_id="RSV-1",
        )
        self.ledger.claim(
            task_id="TASK-1", scope=SCOPE, tool_ref=TOOL_REF,
            idempotency_key=IDEMPOTENCY, payload_digest=PAYLOAD_DIGEST,
            allow_completed_replay=False,
        )
        self.ledger.mark_unknown(
            task_id="TASK-1", tool_ref=TOOL_REF, idempotency_key=IDEMPOTENCY,
        )
        self.store = SQLiteTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.usage,
        )
        self.case = ReconciliationCase(
            case_id="CASE-1", scope=SCOPE, task_id="TASK-1",
            executor_role_id="tia.agent.discovery", provider_id="SEARCH-01",
            provider_contract_version="1.2", service_id="company-search",
            tool_id="tia.provider.discovery:SEARCH-01@1.2",
            tool_contract_ref=TOOL_REF, invocation_idempotency_key=IDEMPOTENCY,
            usage_reservation_id="RSV-1", usage_policy_id="POLICY-1",
            payload_digest=PAYLOAD_DIGEST, reserved_units=3,
            reserved_cost=Decimal("0.00"), currency="USD",
            executor_worker_id="worker-sqlite", executor_attempt_id="attempt-sqlite",
        )
        self.store.create_open(self.case)
        self.result = VerifiedEvidence(
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", request_or_attempt_ref="REQ-1",
            units=2, actual_cost=Decimal("0.00"), currency="USD",
            evidence_digest="sha256:verified-result", submitted_by="tia.agent.audit",
        )

    def tearDown(self):
        self.connection.close()

    async def test_execution_identity_provenance_survives_sqlite_case_round_trip(self):
        loaded = await self.store.get("CASE-1", scope=SCOPE)
        self.assertEqual(loaded.executor_worker_id, "worker-sqlite")
        self.assertEqual(loaded.executor_attempt_id, "attempt-sqlite")

    async def test_settlement_updates_case_usage_and_invocation_together(self):
        result = await self.store.settle_both(
            self.case, self.result, actor_role_id="tia.agent.compliance",
        )
        self.assertEqual(result.invocation_status, "completed")
        self.assertEqual(result.usage_status, "SETTLED")
        self.assertEqual(result.case_status, ReconciliationStatus.RESOLVED_SETTLED.value)
        self.assertEqual(
            self.usage.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.SETTLED,
        )
        row = self.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id='TASK-1'"
        ).fetchone()
        self.assertEqual(row["status"], "completed")
        self.assertEqual(len(self.store.pending_audit_outbox()), 1)

    async def test_reconciliation_service_accepts_store_transition_states(self):
        verified_result = self.result

        class Authorizer:
            async def authorize(self, **_kwargs):
                return None

        class EvidenceVerifier:
            async def verify_result(self, _case, _evidence):
                return verified_result

            async def verify_no_execution(self, _case, _evidence):
                raise AssertionError("unexpected no-execution verification")

        class AuditSink:
            async def record(self, **_event):
                return None

        service = TIAReconciliationService(
            cases=self.store, authorizer=Authorizer(),
            evidence_verifier=EvidenceVerifier(), transaction_port=self.store,
            audit_sink=AuditSink(),
        )
        evidence = ProviderResultEvidence(
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", provider_request_id="REQ-1",
            provider_receipt_ref="receipt:1",
            receipt=ProviderUsageReceipt(
                provider_id="SEARCH-01", service_id="company-search",
                attempt_id=IDEMPOTENCY, provider_request_id="REQ-1",
                units=2, actual_cost=Decimal("0.00"), currency="USD",
                provider_receipt_ref="receipt:1",
            ),
            evidence_ref="provider-console:1", evidence_digest="sha256:verified-result",
            submitted_by="tia.agent.audit",
        )
        result = await service.resolve(
            actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
            evidence=evidence, correlation_id="corr-1",
        )
        self.assertEqual(result.invocation_status, "completed")
        self.assertEqual(result.usage_status, "SETTLED")

    async def test_identical_resolution_is_idempotent_and_conflict_is_denied(self):
        await self.store.settle_both(self.case, self.result, actor_role_id="tia.agent.compliance")
        closed_case = await self.store.get("CASE-1", scope=SCOPE)
        repeated = await self.store.settle_both(
            closed_case, self.result, actor_role_id="tia.agent.compliance",
        )
        self.assertEqual(repeated.usage_status, "SETTLED")
        self.assertEqual(len(self.store.pending_audit_outbox()), 1)
        conflicting = VerifiedEvidence(
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", request_or_attempt_ref="REQ-2",
            units=2, actual_cost=Decimal("0.00"), currency="USD",
            evidence_digest="sha256:different-result", submitted_by="tia.agent.audit",
        )
        with self.assertRaises(ReconciliationStoreConflict):
            await self.store.settle_both(
                closed_case, conflicting, actor_role_id="tia.agent.compliance",
            )

    async def test_baseexception_during_case_creation_rolls_back_transaction(self):
        duplicate = self.case
        self.connection.fail_sql = "INSERT INTO tia_reconciliation_cases"
        with self.assertRaises(SimulatedCancellation):
            self.store.create_open(duplicate)
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            (await self.store.get("CASE-1", scope=SCOPE)).status,
            ReconciliationStatus.OPEN,
        )
        self.assertEqual(self.store.pending_audit_outbox(), ())

    async def test_baseexception_during_resolution_rolls_back_all_state_changes(self):
        self.connection.fail_sql = "UPDATE tia_tool_invocations SET status"
        with self.assertRaises(SimulatedCancellation):
            await self.store.settle_both(
                self.case, self.result, actor_role_id="tia.agent.compliance",
            )
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            self.usage.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RESERVED,
        )
        self.assertEqual(
            (await self.store.get("CASE-1", scope=SCOPE)).status,
            ReconciliationStatus.OPEN,
        )
        row = self.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id='TASK-1'"
        ).fetchone()
        self.assertEqual(row["status"], "outcome_unknown")
        self.assertEqual(self.store.pending_audit_outbox(), ())

    async def test_sql_failure_rolls_back_all_three_state_changes(self):
        self.connection.execute(
            """CREATE TRIGGER fail_invocation_resolution
               BEFORE UPDATE OF status ON tia_tool_invocations
               WHEN NEW.status='completed'
               BEGIN SELECT RAISE(ABORT, 'injected failure'); END"""
        )
        with self.assertRaises(sqlite3.IntegrityError):
            await self.store.settle_both(
                self.case, self.result, actor_role_id="tia.agent.compliance",
            )
        self.assertEqual(
            self.usage.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RESERVED,
        )
        self.assertEqual((await self.store.get("CASE-1", scope=SCOPE)).status, ReconciliationStatus.OPEN)
        row = self.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id='TASK-1'"
        ).fetchone()
        self.assertEqual(row["status"], "outcome_unknown")
        self.assertEqual(self.store.pending_audit_outbox(), ())

    async def test_authoritative_no_execution_resolution_is_terminal_and_non_replayable(self):
        proof = VerifiedEvidence(
            action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED,
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search",
            request_or_attempt_ref=hashlib.sha256(IDEMPOTENCY.encode()).hexdigest(),
            units=None, actual_cost=None, currency="USD",
            evidence_digest="sha256:no-execution", submitted_by="tia.agent.audit",
        )
        result = await self.store.release_both(
            self.case, proof, actor_role_id="tia.agent.compliance",
        )
        self.assertEqual(result.invocation_status, "not_executed")
        self.assertEqual(result.usage_status, "RELEASED")
        self.assertEqual(
            self.usage.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RELEASED,
        )
        with self.assertRaises(ToolReconciliationRequired):
            self.ledger.claim(
                task_id="TASK-1", scope=SCOPE, tool_ref=TOOL_REF,
                idempotency_key=IDEMPOTENCY, payload_digest=PAYLOAD_DIGEST,
                allow_completed_replay=False,
            )

    async def test_store_rejects_split_connections(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaises(ValueError):
                SQLiteTIAReconciliationStore(
                    other, invocation_ledger=self.ledger, usage_guard=self.usage,
                )
        finally:
            other.close()

    async def test_wrong_scope_cannot_read_case(self):
        with self.assertRaises(ReconciliationNotFound):
            await self.store.get("CASE-1", scope=Scope("GROUP-1", "COMPANY-OTHER", "BUSINESS-TIA"))


    async def test_audit_outbox_acknowledgement_owns_and_commits_transaction(self):
        self.connection.execute(
            """INSERT INTO tia_reconciliation_audit_outbox
               (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                action,outcome,evidence_digest,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("ack-case-1","CASE-ACK","GROUP-1","COMPANY-1",SCOPE.business_id,
             "tia.agent.reviewer","SETTLE_CONFIRMED_RESULT","RESOLVED_SETTLED",
             "a"*64,datetime.now(timezone.utc).isoformat()),
        )
        self.connection.commit()
        self.store.acknowledge_audit_outbox("ack-case-1")
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(self.store.pending_audit_outbox(), ())
        delivered = self.connection.execute(
            "SELECT delivered_at FROM tia_reconciliation_audit_outbox WHERE event_id=?",
            ("ack-case-1",),
        ).fetchone()["delivered_at"]
        self.assertIsNotNone(delivered)

    async def test_audit_outbox_acknowledgement_rejects_caller_transaction(self):
        self.connection.execute(
            """INSERT INTO tia_reconciliation_audit_outbox
               (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                action,outcome,evidence_digest,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("ack-case-2","CASE-ACK","GROUP-1","COMPANY-1",SCOPE.business_id,
             "tia.agent.reviewer","SETTLE_CONFIRMED_RESULT","RESOLVED_SETTLED",
             "b"*64,datetime.now(timezone.utc).isoformat()),
        )
        self.connection.commit()
        self.connection.execute("BEGIN")
        with self.assertRaisesRegex(RuntimeError, "active transaction"):
            self.store.acknowledge_audit_outbox("ack-case-2")
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
        self.assertIsNone(self.connection.execute(
            "SELECT delivered_at FROM tia_reconciliation_audit_outbox WHERE event_id=?",
            ("ack-case-2",),
        ).fetchone()["delivered_at"])

    async def test_audit_outbox_acknowledgement_rolls_back_on_update_failure(self):
        self.connection.execute(
            """INSERT INTO tia_reconciliation_audit_outbox
               (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                action,outcome,evidence_digest,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            ("ack-case-3","CASE-ACK","GROUP-1","COMPANY-1",SCOPE.business_id,
             "tia.agent.reviewer","SETTLE_CONFIRMED_RESULT","RESOLVED_SETTLED",
             "c"*64,datetime.now(timezone.utc).isoformat()),
        )
        self.connection.execute(
            """CREATE TRIGGER reject_reconciliation_ack BEFORE UPDATE OF delivered_at
               ON tia_reconciliation_audit_outbox
               BEGIN SELECT RAISE(ABORT, 'simulated acknowledgement failure'); END"""
        )
        self.connection.commit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "simulated acknowledgement failure"):
            self.store.acknowledge_audit_outbox("ack-case-3")
        self.assertFalse(self.connection.in_transaction)
        self.assertIsNone(self.connection.execute(
            "SELECT delivered_at FROM tia_reconciliation_audit_outbox WHERE event_id=?",
            ("ack-case-3",),
        ).fetchone()["delivered_at"])

    async def test_audit_outbox_health_reports_pending_and_delivered_without_payload(self):
        pending, delivered, oldest = self.store.audit_outbox_health()
        self.assertEqual((pending, delivered, oldest), (0, 0, None))

        await self.store.settle_both(
            self.case, self.result, actor_role_id="tia.agent.reconciliation_reviewer",
        )
        pending, delivered, oldest = self.store.audit_outbox_health()
        self.assertEqual((pending, delivered), (1, 0))
        self.assertIsNotNone(oldest)

        event_id = self.store.pending_audit_outbox()[0]["event_id"]
        self.store.acknowledge_audit_outbox(event_id)
        pending, delivered, oldest = self.store.audit_outbox_health()
        self.assertEqual((pending, delivered, oldest), (0, 1, None))

if __name__ == "__main__":
    unittest.main()
