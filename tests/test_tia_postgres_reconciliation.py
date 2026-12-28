"""PostgreSQL 17 conformance for shared TIA reconciliation/overrun transactions."""
import asyncio
import hashlib
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from ai_group_platform.usage import (
    ProviderUsagePolicy, UsageSettlementExceeded, UsageReservationStatus,
)
from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from ai_group_platform.incidents import IncidentSeverity
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_reconciliation import (
    PostgreSQLTIAReconciliationStore, PostgreSQLTIAUsageOverrunStore,
)
from tia.agents.reconciliation import (
    ReconciliationAction, ReconciliationNotFound, ReconciliationStatus, ReconciliationCase, VerifiedEvidence,
)
from tia.agents.incident_projection_recovery import TIAIncidentProjectionRecoveryWorker
from tia.agents.usage_overrun import (
    ProviderUsageOverrunCase, UsageOverrunConflict, VerifiedOwnerFinancialApproval,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")


class CommitAckLossTransaction:
    """Commit the transaction, then simulate loss of its acknowledgement."""

    def __init__(self, connection, owner):
        self.connection = connection
        self.owner = owner
        self.transaction = None

    def __enter__(self):
        self.transaction = self.connection.transaction()
        return self.transaction.__enter__()

    def __exit__(self, exc_type, exc, traceback):
        result = self.transaction.__exit__(exc_type, exc, traceback)
        if exc_type is None and self.owner.drop_next_commit_ack:
            self.owner.drop_next_commit_ack = False
            raise ConnectionError("injected loss of PostgreSQL COMMIT acknowledgement")
        return result


class CommitAckLossConnection:
    """Narrow test proxy for post-COMMIT acknowledgement loss."""

    def __init__(self, connection):
        self.connection = connection
        self.drop_next_commit_ack = True

    def cursor(self, *args, **kwargs):
        return self.connection.cursor(*args, **kwargs)

    def transaction(self):
        return CommitAckLossTransaction(self.connection, self)

    def __getattr__(self, name):
        return getattr(self.connection, name)


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLTIAReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS platform_internal_notification_actions CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_internal_notifications CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_incident_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_incidents CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_reconciliation_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_provider_usage_overruns CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_reconciliation_cases CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_policies CASCADE")
            cur.execute(Path("db/migrations/tia/0012_create_tia_tool_invocations.sql").read_text())
            cur.execute(Path("db/migrations/platform/0001_create_provider_usage.sql").read_text())
            cur.execute(Path("db/migrations/platform/0004_add_provider_usage_cost_basis.sql").read_text())
            cur.execute(Path("db/migrations/tia/0016_create_tia_reconciliation.sql").read_text())
            cur.execute(Path("db/migrations/tia/0019_add_reconciliation_execution_identity.sql").read_text())
            cur.execute(Path("db/migrations/platform/0002_create_incident_notification_stores.sql").read_text())
        cls.connection.commit()
        cls.ledger = PostgreSQLTIAToolInvocationLedger(cls.connection)
        cls.guard = PostgreSQLProviderUsageGuard(cls.connection)

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS platform_internal_notification_actions CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_internal_notifications CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_incident_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS platform_incidents CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_reconciliation_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_provider_usage_overruns CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_reconciliation_cases CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_reservations CASCADE")
            cur.execute("DROP TABLE IF EXISTS provider_usage_policies CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE platform_internal_notification_actions,platform_internal_notifications,"
                        "platform_incident_events,platform_incidents,tia_reconciliation_audit_outbox,tia_provider_usage_overruns,"
                        "tia_reconciliation_cases,tia_tool_invocations,provider_usage_audit_outbox,"
                        "provider_usage_reservations,provider_usage_policies CASCADE")
        self.connection.commit()
        self.scope = Scope("GROUP-A", "COMPANY-A", "BUS-A")
        self.now = datetime.now(timezone.utc)
        self.guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-A", business_id="BUS-A", provider_id="PROVIDER-A",
            service_id="search", window_start=self.now-timedelta(minutes=1),
            window_end=self.now+timedelta(hours=1), unit_limit=10, spend_limit=Decimal("0"),
        ))
        self.store = PostgreSQLTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
        )

    def seed_invocation(self, *, task="TASK-A", tool="tool-contract-v1", key="attempt-A", digest="payload-digest"):
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_tool_invocations
                    (task_id,tool_ref,idempotency_key,group_id,company_id,business_id,payload_digest,status,result_json)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,'outcome_unknown',NULL)""",
                    (task, tool, key, self.scope.group_id, self.scope.company_id, self.scope.business_id, digest),
                )

    def seed_reservation(self, *, reservation="RSV-A", key="usage-A", units=2):
        return self.guard.reserve(
            policy_id="POLICY-A", business_id="BUS-A", idempotency_key=key,
            units=units, reserved_cost=Decimal("0"), currency="USD",
            occurred_at=self.now, reservation_id=reservation,
        )

    def standard_case(self, reservation):
        return ReconciliationCase(
            case_id="CASE-A", scope=self.scope, task_id="TASK-A",
            executor_role_id="tia.agent.research", provider_id="PROVIDER-A",
            provider_contract_version="provider-v1", service_id="search",
            tool_id="search-tool", tool_contract_ref="tool-contract-v1",
            invocation_idempotency_key="attempt-A", usage_reservation_id=reservation.reservation_id,
            usage_policy_id="POLICY-A", payload_digest="payload-digest",
            reserved_units=reservation.units, reserved_cost=reservation.reserved_cost,
            currency=reservation.currency,
        )


    def test_execution_identity_provenance_survives_postgres_case_round_trip(self):
        reservation = self.seed_reservation(reservation="RSV-IDENTITY", key="usage-identity")
        base = self.standard_case(reservation)
        from dataclasses import replace
        case = replace(base, executor_worker_id="worker-identity", executor_attempt_id="attempt-identity")
        self.seed_invocation(task=case.task_id, tool=case.tool_contract_ref,
                             key=case.invocation_idempotency_key, digest=case.payload_digest)
        self.store.create_open(case)
        loaded = asyncio.run(self.store.get(case.case_id, scope=self.scope))
        self.assertEqual(loaded.executor_worker_id, "worker-identity")
        self.assertEqual(loaded.executor_attempt_id, "attempt-identity")

    def evidence(self, action):
        if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
            units, cost = 1, Decimal("0")
        else:
            units, cost = None, None
        return VerifiedEvidence(
            action=action, provider_id="PROVIDER-A", contract_version="provider-v1",
            service_id="search", request_or_attempt_ref="provider-request-A",
            units=units, actual_cost=cost, currency="USD",
            evidence_digest=f"evidence-{action.value}", submitted_by="reviewer-1",
        )

    def test_standard_confirmed_result_atomically_settles_all_three_records(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        result = asyncio.run(self.store.settle_both(
            case, self.evidence(ReconciliationAction.SETTLE_CONFIRMED_RESULT),
            actor_role_id="tia.agent.research",
        ))
        self.assertEqual(result.invocation_status, "reconciled_result")
        self.assertEqual(result.usage_status, "SETTLED")
        stored = asyncio.run(self.store.get("CASE-A", scope=self.scope))
        self.assertEqual(stored.status, ReconciliationStatus.RESOLVED_SETTLED)
        self.assertEqual(self.guard.get_reservation("RSV-A", business_id="BUS-A").status, UsageReservationStatus.SETTLED)
        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "reconciled_result")
        self.assertEqual(self.store.pending_audit_outbox().__len__(), 1)
        retry = asyncio.run(self.store.settle_both(
            case, self.evidence(ReconciliationAction.SETTLE_CONFIRMED_RESULT),
            actor_role_id="tia.agent.research",
        ))
        self.assertEqual(retry, result)


    def test_resolution_commit_ack_loss_preserves_all_three_records_and_one_outbox_event(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        evidence = self.evidence(ReconciliationAction.SETTLE_CONFIRMED_RESULT)
        uncertain_connection = CommitAckLossConnection(self.connection)
        uncertain_store = PostgreSQLTIAReconciliationStore(
            uncertain_connection,
            invocation_ledger=PostgreSQLTIAToolInvocationLedger(uncertain_connection),
            usage_guard=PostgreSQLProviderUsageGuard(uncertain_connection),
        )

        with self.assertRaisesRegex(ConnectionError, "COMMIT acknowledgement"):
            asyncio.run(uncertain_store.settle_both(
                case, evidence, actor_role_id="tia.agent.research",
            ))

        # The one PostgreSQL transaction committed even though its ACK was lost.
        stored_case = asyncio.run(self.store.get("CASE-A", scope=self.scope))
        self.assertEqual(stored_case.status, ReconciliationStatus.RESOLVED_SETTLED)
        self.assertEqual(
            self.guard.get_reservation("RSV-A", business_id="BUS-A").status,
            UsageReservationStatus.SETTLED,
        )
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT status FROM tia_tool_invocations WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s",
                ("TASK-A", "tool-contract-v1", "attempt-A"),
            )
            self.assertEqual(cur.fetchone()[0], "reconciled_result")
            cur.execute(
                "SELECT event_id,action,outcome,evidence_digest FROM tia_reconciliation_audit_outbox WHERE case_id=%s",
                ("CASE-A",),
            )
            outbox = cur.fetchall()
        expected_event_id = hashlib.sha256(
            f"CASE-A|{ReconciliationAction.SETTLE_CONFIRMED_RESULT.value}|{evidence.evidence_digest}".encode()
        ).hexdigest()
        self.assertEqual(
            outbox,
            [(expected_event_id, ReconciliationAction.SETTLE_CONFIRMED_RESULT.value,
              ReconciliationStatus.RESOLVED_SETTLED.value, evidence.evidence_digest)],
        )

        # Exact same decision/evidence is idempotently confirmed; no second event.
        retry = asyncio.run(self.store.settle_both(
            case, evidence, actor_role_id="tia.agent.research",
        ))
        self.assertEqual(retry.invocation_status, "reconciled_result")
        self.assertEqual(retry.usage_status, "SETTLED")
        with self.connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM tia_reconciliation_audit_outbox WHERE case_id=%s", ("CASE-A",))
            self.assertEqual(cur.fetchone()[0], 1)


    def test_audit_outbox_ack_commit_loss_is_confirmed_without_redelivery(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        asyncio.run(self.store.settle_both(
            case, self.evidence(ReconciliationAction.SETTLE_CONFIRMED_RESULT),
            actor_role_id="tia.agent.research",
        ))
        pending = self.store.pending_audit_outbox()
        self.assertEqual(len(pending), 1)
        event_id = pending[0]["event_id"]
        delivered_at = datetime.now(timezone.utc)

        uncertain_connection = CommitAckLossConnection(self.connection)
        uncertain_store = PostgreSQLTIAReconciliationStore(
            uncertain_connection,
            invocation_ledger=PostgreSQLTIAToolInvocationLedger(uncertain_connection),
            usage_guard=PostgreSQLProviderUsageGuard(uncertain_connection),
        )
        with self.assertRaisesRegex(ConnectionError, "COMMIT acknowledgement"):
            uncertain_store.acknowledge_audit_outbox(event_id, delivered_at=delivered_at)

        # The source ACK committed despite the lost response; it is no longer pending.
        self.assertEqual(self.store.pending_audit_outbox(), ())
        self.assertEqual(self.store.audit_outbox_health(), (0, 1, None))

        # Repeating the exact source ACK is a harmless no-op, not a second delivery.
        uncertain_store.acknowledge_audit_outbox(event_id, delivered_at=delivered_at)
        self.assertEqual(self.store.audit_outbox_health(), (0, 1, None))

    def test_confirmed_non_execution_releases_usage_and_sets_explicit_invocation_state(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        result = asyncio.run(self.store.release_both(
            case, self.evidence(ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED),
            actor_role_id="tia.agent.research",
        ))
        self.assertEqual(result.invocation_status, "not_executed")
        self.assertEqual(result.usage_status, "RELEASED")
        self.assertEqual(self.guard.get_reservation("RSV-A", business_id="BUS-A").status, UsageReservationStatus.RELEASED)
        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "not_executed")

    def test_exact_scope_read_and_case_creation_are_enforced(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        with self.assertRaises(ReconciliationNotFound):
            asyncio.run(self.store.get("CASE-A", scope=Scope("GROUP-X","COMPANY-A","BUS-A")))
        with self.assertRaises(ReconciliationNotFound):
            asyncio.run(self.store.get("missing", scope=self.scope))

    def test_outbox_failure_rolls_back_case_usage_and_invocation_together(self):
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)
        with self.connection.cursor() as cur:
            cur.execute("""
                CREATE OR REPLACE FUNCTION reject_tia_reconciliation_outbox()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'reconciliation outbox unavailable'; END;
                $$
            """)
            cur.execute("""
                CREATE TRIGGER reject_reconciliation_outbox
                BEFORE INSERT ON tia_reconciliation_audit_outbox
                FOR EACH ROW EXECUTE FUNCTION reject_tia_reconciliation_outbox()
            """)
        self.connection.commit()
        with self.assertRaises(psycopg.errors.RaiseException):
            asyncio.run(self.store.settle_both(
                case, self.evidence(ReconciliationAction.SETTLE_CONFIRMED_RESULT),
                actor_role_id="tia.agent.research",
            ))
        with self.connection.cursor() as cur:
            cur.execute("DROP TRIGGER reject_reconciliation_outbox ON tia_reconciliation_audit_outbox")
            cur.execute("DROP FUNCTION reject_tia_reconciliation_outbox()")
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "outcome_unknown")
            cur.execute("SELECT status FROM provider_usage_reservations WHERE reservation_id='RSV-A'")
            self.assertEqual(cur.fetchone()[0], "RESERVED")
            cur.execute("SELECT status FROM tia_reconciliation_cases WHERE case_id='CASE-A'")
            self.assertEqual(cur.fetchone()[0], "OPEN")
        self.connection.commit()

    def test_overrun_case_is_recorded_but_cannot_settle_without_foundation_participant(self):
        self.seed_invocation()
        reservation = self.seed_reservation(units=1)
        with self.assertRaises(UsageSettlementExceeded):
            self.guard.settle(
                reservation.reservation_id, business_id="BUS-A", actual_units=2,
                actual_cost=Decimal("0"), settled_at=self.now,
            )
        case = ProviderUsageOverrunCase(
            case_id="OVR-A", scope=self.scope, task_id="TASK-A",
            executor_role_id="tia.agent.finance", provider_id="PROVIDER-A",
            provider_contract_version="provider-v1", service_id="search",
            tool_id="search-tool", tool_contract_ref="tool-contract-v1",
            invocation_idempotency_key="attempt-A", payload_digest="payload-digest",
            reservation_id="RSV-A", policy_id="POLICY-A", reserved_units=1,
            reserved_cost=Decimal("0"), actual_units=2, actual_cost=Decimal("0"),
            currency="USD", provider_request_id="request-A", provider_receipt_ref="receipt-A",
            evidence_digest="receipt-digest",
        )
        self.store.create_open(case)
        self.assertEqual(asyncio.run(self.store.get("OVR-A", scope=self.scope)).case_id, "OVR-A")
        approval = VerifiedOwnerFinancialApproval(
            approval_ref="approval-A", authority="OWNER", owner_subject_id="owner-A",
            business_id="BUS-A", reservation_id="RSV-A", provider_id="PROVIDER-A",
            service_id="search", approved_units=2, approved_cost=Decimal("0"),
            currency="USD", expires_at=self.now+timedelta(hours=1), evidence_digest="approval-digest",
        )
        with self.assertRaises(UsageOverrunConflict):
            asyncio.run(self.store.settle_overrun(case, approval, actor_role_id="tia.agent.finance"))
        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM provider_usage_reservations WHERE reservation_id='RSV-A'")
            self.assertEqual(cur.fetchone()[0], "RECONCILIATION_REQUIRED")
            cur.execute("SELECT status FROM tia_provider_usage_overruns WHERE case_id='OVR-A'")
            self.assertEqual(cur.fetchone()[0], "OPEN")

    def _seed_overrun_case_and_approval(self):
        self.seed_invocation()
        reservation = self.seed_reservation(units=1)
        with self.assertRaises(UsageSettlementExceeded):
            self.guard.settle(
                reservation.reservation_id, business_id="BUS-A", actual_units=2,
                actual_cost=Decimal("0"), settled_at=self.now,
            )
        case = ProviderUsageOverrunCase(
            case_id="OVR-POSITIVE", scope=self.scope, task_id="TASK-A",
            executor_role_id="tia.agent.finance", provider_id="PROVIDER-A",
            provider_contract_version="provider-v1", service_id="search",
            tool_id="search-tool", tool_contract_ref="tool-contract-v1",
            invocation_idempotency_key="attempt-A", payload_digest="payload-digest",
            reservation_id="RSV-A", policy_id="POLICY-A", reserved_units=1,
            reserved_cost=Decimal("0"), actual_units=2, actual_cost=Decimal("0"),
            currency="USD", provider_request_id="request-A", provider_receipt_ref="receipt-A",
            evidence_digest="receipt-digest",
        )
        self.store.create_open(case)
        approval = VerifiedOwnerFinancialApproval(
            approval_ref="approval-OVR-POSITIVE", authority="OWNER", owner_subject_id="owner-A",
            business_id="BUS-A", reservation_id="RSV-A", provider_id="PROVIDER-A",
            service_id="search", approved_units=2, approved_cost=Decimal("0"),
            currency="USD", expires_at=self.now+timedelta(hours=1), evidence_digest="approval-digest",
            artifact_id="approval-OVR-POSITIVE", case_id=case.case_id,
            group_id="GROUP-A", company_id="COMPANY-A", task_id="TASK-A",
            executor_role_id="tia.agent.finance", provider_contract_version="provider-v1",
            tool_id="search-tool", tool_contract_version="provider-v1",
            tool_contract_ref="tool-contract-v1", idempotency_key="attempt-A",
            payload_digest="payload-digest", receipt_digest="receipt-digest",
            reserved_units=1, reserved_cost=Decimal("0"), actual_units=2,
            actual_cost=Decimal("0"), approved_max_units=2, approved_max_cost=Decimal("0"),
        )
        return case, approval

    def test_overrun_settlement_revalidates_exact_owner_approval_and_is_idempotent(self):
        case, approval = self._seed_overrun_case_and_approval()

        class Revalidator:
            def __init__(self, connection):
                self.connection = connection
                self.calls = 0

            def revalidate(self, candidate, candidate_case):
                self.calls += 1
                return candidate == approval and candidate_case == case

        revalidator = Revalidator(self.connection)
        store = PostgreSQLTIAUsageOverrunStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=revalidator,
        )

        result = asyncio.run(store.settle_overrun(case, approval, actor_role_id="tia.agent.finance"))
        self.assertEqual(result, "reconciled_result")
        self.assertEqual(revalidator.calls, 1)

        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM provider_usage_reservations WHERE reservation_id='RSV-A'")
            self.assertEqual(cur.fetchone()[0], "SETTLED")
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "reconciled_result")
            cur.execute("SELECT status,approval_digest,resolved_by FROM tia_provider_usage_overruns WHERE case_id='OVR-POSITIVE'")
            self.assertEqual(cur.fetchone(), ("RESOLVED_SETTLED", "approval-digest", "tia.agent.finance"))
            cur.execute(
                "SELECT COUNT(*) FROM tia_reconciliation_audit_outbox "
                "WHERE case_id='OVR-POSITIVE' AND action='OWNER_APPROVED_USAGE_OVERRUN'"
            )
            self.assertEqual(cur.fetchone()[0], 1)

        # Exact same approval/actor retry is a read-only idempotent confirmation.
        self.assertEqual(
            asyncio.run(store.settle_overrun(case, approval, actor_role_id="tia.agent.finance")),
            "reconciled_result",
        )
        self.assertEqual(revalidator.calls, 1)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM tia_reconciliation_audit_outbox "
                "WHERE case_id='OVR-POSITIVE' AND action='OWNER_APPROVED_USAGE_OVERRUN'"
            )
            self.assertEqual(cur.fetchone()[0], 1)

    def test_overrun_settlement_commit_ack_loss_is_confirmed_without_duplicate_event(self):
        case, approval = self._seed_overrun_case_and_approval()

        class Revalidator:
            def __init__(self, connection):
                self.connection = connection
                self.calls = 0

            def revalidate(self, candidate, candidate_case):
                self.calls += 1
                return candidate == approval and candidate_case == case

        uncertain_connection = CommitAckLossConnection(self.connection)
        uncertain_revalidator = Revalidator(uncertain_connection)
        uncertain_store = PostgreSQLTIAUsageOverrunStore(
            uncertain_connection,
            invocation_ledger=PostgreSQLTIAToolInvocationLedger(uncertain_connection),
            usage_guard=PostgreSQLProviderUsageGuard(uncertain_connection),
            foundation_approval_revalidator=uncertain_revalidator,
        )

        with self.assertRaisesRegex(ConnectionError, "COMMIT acknowledgement"):
            asyncio.run(uncertain_store.settle_overrun(
                case, approval, actor_role_id="tia.agent.finance",
            ))

        # The atomic transaction committed although its acknowledgement was lost.
        self.assertEqual(uncertain_revalidator.calls, 1)
        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM provider_usage_reservations WHERE reservation_id='RSV-A'")
            self.assertEqual(cur.fetchone()[0], "SETTLED")
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "reconciled_result")
            cur.execute("SELECT status,approval_digest,resolved_by FROM tia_provider_usage_overruns WHERE case_id='OVR-POSITIVE'")
            self.assertEqual(cur.fetchone(), ("RESOLVED_SETTLED", "approval-digest", "tia.agent.finance"))
            cur.execute(
                "SELECT COUNT(*) FROM tia_reconciliation_audit_outbox "
                "WHERE case_id='OVR-POSITIVE' AND action='OWNER_APPROVED_USAGE_OVERRUN'"
            )
            self.assertEqual(cur.fetchone()[0], 1)

        # Retry against the real connection confirms the committed result without a second event.
        retry_revalidator = Revalidator(self.connection)
        retry_store = PostgreSQLTIAUsageOverrunStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=retry_revalidator,
        )
        self.assertEqual(
            asyncio.run(retry_store.settle_overrun(case, approval, actor_role_id="tia.agent.finance")),
            "reconciled_result",
        )
        self.assertEqual(retry_revalidator.calls, 0)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM tia_reconciliation_audit_outbox "
                "WHERE case_id='OVR-POSITIVE' AND action='OWNER_APPROVED_USAGE_OVERRUN'"
            )
            self.assertEqual(cur.fetchone()[0], 1)


    def test_overrun_settlement_fails_closed_when_live_approval_revalidation_rejects(self):
        case, approval = self._seed_overrun_case_and_approval()

        class RejectingRevalidator:
            def __init__(self, connection):
                self.connection = connection

            def revalidate(self, _candidate, _candidate_case):
                return False

        store = PostgreSQLTIAUsageOverrunStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=RejectingRevalidator(self.connection),
        )
        with self.assertRaisesRegex(UsageOverrunConflict, "could not be revalidated"):
            asyncio.run(store.settle_overrun(case, approval, actor_role_id="tia.agent.finance"))

        with self.connection.cursor() as cur:
            cur.execute("SELECT status FROM provider_usage_reservations WHERE reservation_id='RSV-A'")
            self.assertEqual(cur.fetchone()[0], "RECONCILIATION_REQUIRED")
            cur.execute("SELECT status FROM tia_tool_invocations WHERE task_id='TASK-A'")
            self.assertEqual(cur.fetchone()[0], "outcome_unknown")
            cur.execute("SELECT status FROM tia_provider_usage_overruns WHERE case_id='OVR-POSITIVE'")
            self.assertEqual(cur.fetchone()[0], "OPEN")
            cur.execute(
                "SELECT COUNT(*) FROM tia_reconciliation_audit_outbox "
                "WHERE case_id='OVR-POSITIVE' AND action='OWNER_APPROVED_USAGE_OVERRUN'"
            )
            self.assertEqual(cur.fetchone()[0], 0)


    def test_open_reconciliation_projection_recovers_after_worker_recreation(self):
        """A committed incident survives interruption; a new worker completes its inbox event."""
        self.seed_invocation()
        reservation = self.seed_reservation()
        case = self.standard_case(reservation)
        self.store.create_open(case)

        incidents = PostgreSQLIncidentRegistry(self.connection)
        inbox = PostgreSQLInternalNotificationInbox(self.connection)
        source_event_id = "TIA-RECON-CASE-A"
        projection_time = self.now

        class Resolver:
            async def resolve(self, candidate):
                if candidate.case_id != "CASE-A":
                    raise AssertionError("unexpected reconciliation case")
                return {"case_id": candidate.case_id, "scope": candidate.scope}

        class InterruptAfterIncident:
            def __init__(self, incident_registry, notification_inbox):
                self.incidents = incident_registry
                self.inbox = notification_inbox
                self.interrupt = True

            def project(self, _context, candidate):
                incident, _created = self.incidents.open_or_get(
                    business_id=candidate.scope.business_id,
                    service_id="TIA-OPERATIONAL",
                    fingerprint="tia-source:CASE-A",
                    severity=IncidentSeverity.HIGH,
                    reason_code="TIA_RECONCILIATION_OPEN",
                    incident_id="INC-CASE-A",
                    occurred_at=projection_time,
                    actor_id="SYSTEM",
                )
                if self.interrupt:
                    self.interrupt = False
                    raise RuntimeError("injected interruption before notification persistence")
                with self.inbox.transaction():
                    self.inbox.create_incident_notification(
                        source_event_id=source_event_id,
                        business_id=candidate.scope.business_id,
                        group_id=candidate.scope.group_id,
                        company_id=candidate.scope.company_id,
                        incident_id=incident.incident_id,
                        created_at=projection_time.isoformat(),
                        recipient_role="D01_OPERATIONS_REVIEW",
                        notification_type="TIA_OPERATIONAL_INCIDENT_OPENED",
                    )

        first_worker = TIAIncidentProjectionRecoveryWorker(
            cases=self.store, context_resolver=Resolver(),
            invoker=InterruptAfterIncident(incidents, inbox),
        )
        first_report = asyncio.run(first_worker.run_once(scope=self.scope))
        self.assertEqual(first_report.failed_case_ids, ("CASE-A",))
        self.assertEqual(first_report.projected_case_ids, ())
        self.assertEqual(len(incidents.list_active(business_id="BUS-A")), 1)
        self.assertEqual(
            inbox.list_inbox(
                business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
                recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
            ),
            (),
        )

        # Recreate persistence adapters and the recovery worker as a new process would.
        restarted_incidents = PostgreSQLIncidentRegistry(self.connection)
        restarted_inbox = PostgreSQLInternalNotificationInbox(self.connection)
        restarted_cases = PostgreSQLTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
        )
        restarted_invoker = InterruptAfterIncident(restarted_incidents, restarted_inbox)
        restarted_invoker.interrupt = False
        restarted_worker = TIAIncidentProjectionRecoveryWorker(
            cases=restarted_cases, context_resolver=Resolver(), invoker=restarted_invoker,
        )
        second_report = asyncio.run(restarted_worker.run_once(scope=self.scope))

        self.assertEqual(second_report.projected_case_ids, ("CASE-A",))
        self.assertEqual(second_report.failed_case_ids, ())
        self.assertEqual(len(restarted_incidents.list_active(business_id="BUS-A")), 1)
        notifications = restarted_inbox.list_inbox(
            business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        )
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].source_event_id, source_event_id)
        self.assertEqual(notifications[0].incident_id, "INC-CASE-A")
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT status,COUNT(*) FROM tia_tool_invocations "
                "WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s GROUP BY status",
                ("TASK-A", "tool-contract-v1", "attempt-A"),
            )
            self.assertEqual(cur.fetchone(), ("outcome_unknown", 1))
        # psycopg starts an implicit read transaction for the SELECT above.
        # Close it before the inbox adapter opens its own transaction on replay.
        self.connection.commit()

        # OPEN reconciliation cases remain eligible for recovery scans. Once the
        # incident and inbox event exist, repeating projection is intentionally
        # idempotent rather than being represented as a skipped/no-op case.
        third_report = asyncio.run(restarted_worker.run_once(scope=self.scope))
        self.assertEqual(third_report.projected_case_ids, ("CASE-A",))
        self.assertEqual(third_report.failed_case_ids, ())
        self.assertEqual(len(restarted_incidents.list_active(business_id="BUS-A")), 1)
        self.assertEqual(len(restarted_inbox.list_inbox(
            business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        )), 1)



    def test_postgres_open_case_survives_foundation_assignment_revocation_before_projection(self):
        """A revoked originating executor cannot project; the durable PG case stays OPEN."""
        from group_foundation.errors import AccessDeniedError
        from group_foundation.models import IdentityStatus
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from tia.agents.execution import AgentExecutionContext
        from tia.agents.foundation_authorizer import FoundationTIAIncidentProjectionInvoker
        from tia.agents.foundation_workforce_port import (
            FoundationWorkerDirectoryRecord, FoundationWorkerIdentity,
        )
        from tia.agents.incident_projection_scope import (
            TIAFoundationIncidentProjectionScopeProvider, TIAIncidentProjectionRecoveryRunner,
        )

        self.seed_invocation()
        reservation = self.seed_reservation()
        reconciliation_case = self.standard_case(reservation)
        self.store.create_open(reconciliation_case)

        incidents = PostgreSQLIncidentRegistry(self.connection)
        inbox = PostgreSQLInternalNotificationInbox(self.connection)

        class FoundationPort:
            def __init__(self):
                self.executor_assignment_revoked = False
                self.calls = []
                self.context = TrustedRequestContext(
                    TrustedPrincipal("principal-1", "EXECUTOR-1", "https://id.example", "subject-1"),
                    "2026-12-22T00:00:00+00:00", "workload", session_id="session-recovery",
                )

            def authenticate_virtual_agent(self, credential, *, role_id, scope):
                self.calls.append(("authenticate", credential, role_id, scope))
                return self.context

            def check_scope_access_as(self, context, *, permission, scope):
                self.calls.append(("authorize", permission, scope))
                if self.executor_assignment_revoked:
                    raise AccessDeniedError("originating executor assignment revoked")

            def revoke_current_session_as(self, context, *, reason):
                self.calls.append(("revoke", reason))

        foundation = FoundationPort()

        class WorkforcePort:
            def get_worker_directory_record(self, worker_id):
                return FoundationWorkerDirectoryRecord(
                    employee_id=worker_id,
                    workforce_type="virtual",
                    identities=(FoundationWorkerIdentity(
                        "RECOVERY-IDENTITY", worker_id, "virtual_agent", IdentityStatus.ACTIVE,
                    ),),
                )

            def list_active_business_scopes(self, worker_id, *, role_id):
                self.asserted_role_id = role_id
                return (self_scope,)

            def has_active_assignment(self, worker_id, *, scope, allowed_role_ids):
                # The recovery worker remains assigned to this scope. The
                # originating task executor is revoked after scope enumeration.
                foundation.executor_assignment_revoked = True
                return True

        self_scope = self.scope
        workforce = WorkforcePort()

        task = type("Task", (), {
            "task_id": reconciliation_case.task_id,
            "role_id": reconciliation_case.executor_role_id,
            "scope": reconciliation_case.scope,
            "execution_policy": None,
        })()
        role = type("Role", (), {"role_id": reconciliation_case.executor_role_id})()
        execution = AgentExecutionContext(
            task=task, role=role, authorized_capabilities=frozenset(),
        )

        class Resolver:
            def __init__(self):
                self.calls = []

            async def resolve(self, candidate):
                self.calls.append(candidate.case_id)
                return execution

        class Credentials:
            def __init__(self):
                self.calls = []

            def get_credential(self, role_id):
                self.calls.append(role_id)
                return "originating-executor-token"

        class Projector:
            def __init__(self):
                self.calls = []

            def project(self, context, candidate, *, scope):
                self.calls.append(candidate.case_id)
                incident, _created = incidents.open_or_get(
                    business_id=scope.business_id,
                    service_id="TIA-OPERATIONAL",
                    fingerprint="tia-source:CASE-A",
                    severity=IncidentSeverity.HIGH,
                    reason_code="TIA_RECONCILIATION_OPEN",
                    incident_id="INC-CASE-A",
                    occurred_at=self.now,
                    actor_id="SYSTEM",
                )
                with inbox.transaction():
                    inbox.create_incident_notification(
                        source_event_id="TIA-RECON-CASE-A",
                        business_id=scope.business_id,
                        group_id=scope.group_id,
                        company_id=scope.company_id,
                        incident_id=incident.incident_id,
                        created_at=self.now.isoformat(),
                        recipient_role="D01_OPERATIONS_REVIEW",
                        notification_type="TIA_OPERATIONAL_INCIDENT_OPENED",
                    )

        resolver = Resolver()
        credentials = Credentials()
        projector = Projector()
        invoker = FoundationTIAIncidentProjectionInvoker(
            foundation, credential_provider=credentials, projector=projector,
        )
        recovery = TIAIncidentProjectionRecoveryWorker(
            cases=self.store, context_resolver=resolver, invoker=invoker,
        )
        scope_provider = TIAFoundationIncidentProjectionScopeProvider(
            workforce, worker_role_id="tia.agent.orchestrator",
        )
        runner = TIAIncidentProjectionRecoveryRunner(
            scope_provider=scope_provider, recovery_worker=recovery,
        )

        report = asyncio.run(runner.run_once(worker_id="RECOVERY-WORKER"))

        self.assertEqual(report.scope_count, 1)
        self.assertEqual(report.denied_scopes, 0)
        self.assertEqual(report.failed, 1)
        self.assertEqual(report.projected, 0)
        self.assertEqual(resolver.calls, ["CASE-A"])
        self.assertEqual(credentials.calls, ["tia.agent.research"])
        self.assertEqual(
            [call[0] for call in foundation.calls],
            ["authenticate", "authorize", "revoke"],
        )
        self.assertEqual(projector.calls, [])
        self.assertEqual(asyncio.run(self.store.get("CASE-A", scope=self.scope)).status, ReconciliationStatus.OPEN)
        self.assertEqual(incidents.list_active(business_id="BUS-A"), ())
        self.assertEqual(
            inbox.list_inbox(
                business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
                recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
            ),
            (),
        )
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT status,COUNT(*) FROM tia_tool_invocations "
                "WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s GROUP BY status",
                ("TASK-A", "tool-contract-v1", "attempt-A"),
            )
            self.assertEqual(cur.fetchone(), ("outcome_unknown", 1))


    def test_postgres_real_incident_projector_recovers_notification_failure_idempotently(self):
        """Exercise trusted services and PostgreSQL adapters across the split commit boundary."""
        from group_foundation.errors import AccessDeniedError
        from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
        from tia.agents.execution import AgentExecutionContext
        from tia.agents.foundation_authorizer import FoundationTIAIncidentProjectionInvoker
        from tia.agents.operational_incidents import TIAReconciliationIncidentProjector
        from ai_group_platform.incident_workflow import IncidentApplicationService
        from ai_group_platform.internal_notifications import InternalNotificationService

        self.seed_invocation()
        reservation = self.seed_reservation()
        reconciliation_case = self.standard_case(reservation)
        self.store.create_open(reconciliation_case)

        incidents = PostgreSQLIncidentRegistry(self.connection)
        inbox = PostgreSQLInternalNotificationInbox(self.connection)
        context = TrustedRequestContext(
            TrustedPrincipal("principal-ops", "EMP-OPS", "https://id.example", "ops-subject"),
            "2026-12-22T00:00:00+00:00", "test-fixture",
            session_id="session-ops",
        )

        class FoundationPort:
            def __init__(self):
                self.calls = []

            def authenticate_virtual_agent(self, credential, *, role_id, scope):
                self.calls.append(("authenticate", role_id, scope))
                return context

            def check_scope_access_as(self, trusted, *, permission, scope):
                self.calls.append(("foundation_permission", permission, scope))

            def revoke_current_session_as(self, trusted, *, reason):
                self.calls.append(("revoke", reason))

        class Credentials:
            def get_credential(self, role_id):
                return "originating-executor-token"

        class Verifier:
            def verify(self, trusted):
                return trusted

        class Authorizer:
            def __init__(self):
                self.calls = []

            def require_scope(self, employee_id, permission, scope):
                self.calls.append((employee_id, permission, scope))
                if employee_id != "EMP-OPS" or scope != self_scope:
                    raise AccessDeniedError("exact Business scope denied")

        class Membership:
            def is_configured_queue(self, role):
                return role == "D01_OPERATIONS_REVIEW"

            def is_member(self, employee_id, role, scope):
                return False

        class FailOnceInbox:
            def __init__(self, delegate):
                self.delegate = delegate
                self.failed = False

            def transaction(self):
                return self.delegate.transaction()

            def create_incident_notification(self, **kwargs):
                if not self.failed:
                    self.failed = True
                    raise RuntimeError("injected PostgreSQL notification transaction failure")
                return self.delegate.create_incident_notification(**kwargs)

            def __getattr__(self, name):
                return getattr(self.delegate, name)

        self_scope = self.scope
        authorizer = Authorizer()
        incident_service = IncidentApplicationService(
            registry=incidents, context_verifier=Verifier(),
            authorizer=authorizer, clock=lambda: self.now.isoformat(),
        )
        failing_inbox = FailOnceInbox(inbox)
        notification_service = InternalNotificationService(
            inbox=failing_inbox, context_verifier=Verifier(),
            authorizer=authorizer, role_membership_verifier=Membership(),
            clock=lambda: self.now.isoformat(),
        )
        projector = TIAReconciliationIncidentProjector(
            incident_service=incident_service,
            notification_service=notification_service,
            severity=IncidentSeverity.HIGH,
            recipient_role="D01_OPERATIONS_REVIEW",
            clock=lambda: self.now,
        )
        foundation = FoundationPort()
        invoker = FoundationTIAIncidentProjectionInvoker(
            foundation, credential_provider=Credentials(), projector=projector,
        )
        task = type("Task", (), {
            "task_id": reconciliation_case.task_id,
            "role_id": reconciliation_case.executor_role_id,
            "scope": reconciliation_case.scope,
            "execution_policy": None,
        })()
        role = type("Role", (), {"role_id": reconciliation_case.executor_role_id})()
        execution = AgentExecutionContext(
            task=task, role=role, authorized_capabilities=frozenset(),
        )

        class Resolver:
            async def resolve(self, candidate):
                if candidate.case_id != reconciliation_case.case_id:
                    raise AssertionError("unexpected reconciliation case")
                return execution

        worker = TIAIncidentProjectionRecoveryWorker(
            cases=self.store, context_resolver=Resolver(), invoker=invoker,
        )

        first = asyncio.run(worker.run_once(scope=self.scope))
        self.assertEqual(first.failed_case_ids, ("CASE-A",))
        self.assertEqual(first.projected_case_ids, ())
        self.assertEqual(len(incidents.list_active(business_id="BUS-A")), 1)
        self.assertEqual(inbox.list_inbox(
            business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        ), ())
        self.assertEqual(asyncio.run(self.store.get("CASE-A", scope=self.scope)).status, ReconciliationStatus.OPEN)

        second = asyncio.run(worker.run_once(scope=self.scope))
        self.assertEqual(second.projected_case_ids, ("CASE-A",))
        self.assertEqual(second.failed_case_ids, ())
        active = incidents.list_active(business_id="BUS-A")
        notifications = inbox.list_inbox(
            business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        )
        self.assertEqual(len(active), 1)
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].incident_id, active[0].incident_id)
        self.assertEqual(asyncio.run(self.store.get("CASE-A", scope=self.scope)).status, ReconciliationStatus.OPEN)

        third = asyncio.run(worker.run_once(scope=self.scope))
        self.assertEqual(third.projected_case_ids, ("CASE-A",))
        self.assertEqual(len(incidents.list_active(business_id="BUS-A")), 1)
        self.assertEqual(len(inbox.list_inbox(
            business_id="BUS-A", group_id="GROUP-A", company_id="COMPANY-A",
            recipient_kind="ROLE_QUEUE", recipient_ref="D01_OPERATIONS_REVIEW",
        )), 1)
        self.assertEqual(
            [call[0] for call in foundation.calls],
            ["authenticate", "foundation_permission", "foundation_permission",
             "foundation_permission", "revoke"] * 3,
        )
        self.assertEqual(
            [call[1] for call in authorizer.calls],
            ["operations.incident.read", "operations.incident.create",
             "operations.notification.create"] * 3,
        )
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT status,COUNT(*) FROM tia_tool_invocations "
                "WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s GROUP BY status",
                ("TASK-A", "tool-contract-v1", "attempt-A"),
            )
            self.assertEqual(cur.fetchone(), ("outcome_unknown", 1))


    def test_constructor_requires_exact_connection_participants(self):
        other = psycopg.connect(DSN)
        try:
            other_guard = PostgreSQLProviderUsageGuard(other)
            with self.assertRaises(ValueError):
                PostgreSQLTIAReconciliationStore(
                    self.connection, invocation_ledger=self.ledger, usage_guard=other_guard,
                )
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
