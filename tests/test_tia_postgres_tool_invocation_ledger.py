"""PostgreSQL conformance tests for the TIA tool invocation ledger.

Uses only a disposable TIA_POSTGRES_DSN. No provider or production calls occur.
"""
import os
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from group_foundation.audit_contract import FoundationAuditEnvelopeV1
from tia.agents.invocation_ledger import (
    ToolIdempotencyConflict,
    ToolInvocationLeaseFenceRejected,
    ToolReconciliationRequired,
    UnknownTransitionResult,
)
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_tool_audit_outbox import (
    PostgreSQLTIAToolAuditOutbox,
    TIAAuditIntent,
    source_event_id_for_transition_key,
)
from tia.agents.tool_broker import ToolCallResult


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
    """Narrow connection proxy used only to inject a post-commit acknowledgement loss."""

    def __init__(self, connection):
        self.connection = connection
        self.drop_next_commit_ack = True

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def cursor(self, *args, **kwargs):
        return self.connection.cursor(*args, **kwargs)

    def transaction(self):
        return CommitAckLossTransaction(self.connection, self)


class _LeaseValidator:
    def __init__(self, connection, current=True):
        self.connection = connection
        self.current = current

    def is_attempt_current(self, task_id, worker_id, attempt_id, fencing_generation):
        return self.current


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLToolInvocationLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        invocation_migration = Path(
            "db/migrations/tia/0012_create_tia_tool_invocations.sql"
        ).read_text()
        outbox_migration = Path(
            "db/migrations/tia/0020_create_tia_tool_audit_outbox.sql"
        ).read_text()
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_tool_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations CASCADE")
            cur.execute(invocation_migration)
            cur.execute(outbox_migration)
        cls.connection.commit()
        cls.outbox = PostgreSQLTIAToolAuditOutbox(cls.connection)
        cls.ledger = PostgreSQLTIAToolInvocationLedger(
            cls.connection, audit_outbox=cls.outbox,
        )

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_tool_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_guard_tool_audit_outbox_insert() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_guard_tool_audit_outbox_update() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_tool_audit_outbox_delete() CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE TABLE tia_tool_audit_outbox")
            cur.execute("TRUNCATE TABLE tia_tool_invocations")
        self.connection.commit()

    def _audit_intent(
        self, outcome, *, task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
        idempotency_key="KEY-1", observation_id=None, correlation_id="attempt:ATTEMPT-1",
    ):
        transition_key = "|".join((
            outcome, task_id, tool_ref, idempotency_key,
            observation_id or "single-transition",
        ))
        envelope = FoundationAuditEnvelopeV1(
            source_system="tia.tool_broker",
            source_event_id=source_event_id_for_transition_key(transition_key),
            producer_event_name="tia.tool.invoke",
            actor_ref="worker:WORKER-1",
            actor_kind="worker",
            scope_ref="business:BUS-1",
            resource_type="tia_tool_invocation",
            resource_id="tia-invocation:v1:TEST-1",
            outcome=outcome,
            occurred_at="2026-12-22T02:00:00+00:00",
            correlation_id=correlation_id,
            policy_class_ref="D05:READ_ONLY",
            provenance_refs=(
                f"task:{task_id}", f"tool:{tool_ref}", "worker:WORKER-1",
                "role:ROLE-1", "business:BUS-1",
            ),
        )
        return TIAAuditIntent(envelope=envelope, transition_key=transition_key)

    def _claim(self, *, scope=None, allow_completed_replay=False):
        return self.ledger.claim(
            task_id="TASK-1",
            scope=scope or Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
            tool_ref="tool.v1|input.v1|output.v1",
            idempotency_key="KEY-1",
            payload_digest="a" * 64,
            allow_completed_replay=allow_completed_replay,
        )

    def test_first_claim_and_existing_started_invocation_fail_closed(self):
        self.assertIsNone(self._claim())
        with self.assertRaises(ToolReconciliationRequired):
            self._claim()

    def test_scope_or_payload_rebinding_is_rejected(self):
        self._claim()
        with self.assertRaises(ToolIdempotencyConflict):
            self._claim(scope=Scope("GROUP-1", company_id="COMP-2", business_id="BUS-2"))

    def test_completed_result_replay_is_explicit(self):
        self._claim()
        result = ToolCallResult(
            tool_id="tool", output_contract="output.v1",
            payload={"candidate_id": "C-1"}, evidence_ids=("E-1",), warnings=(),
        )
        self.ledger.complete(
            task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
            idempotency_key="KEY-1", result=result,
        )
        self.assertEqual(self._claim(allow_completed_replay=True), result)
        with self.assertRaises(ToolReconciliationRequired):
            self._claim(allow_completed_replay=False)

    def test_fenced_claim_requires_exact_connection_and_current_attempt(self):
        validator = _LeaseValidator(self.connection, current=True)
        self.assertIsNone(self.ledger.claim_fenced(
            task_id="TASK-1",
            scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
            tool_ref="tool", idempotency_key="KEY-1", payload_digest="b" * 64,
            allow_completed_replay=False, lease_validator=validator,
            fencing_generation=3, worker_id="WORKER-1", attempt_id="ATTEMPT-1",
        ))
        other = psycopg.connect(DSN)
        try:
            with self.assertRaises(ToolInvocationLeaseFenceRejected):
                self.ledger.claim_fenced(
                    task_id="TASK-2",
                    scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
                    tool_ref="tool", idempotency_key="KEY-2", payload_digest="b" * 64,
                    allow_completed_replay=False,
                    lease_validator=_LeaseValidator(other),
                    fencing_generation=3, worker_id="WORKER-1", attempt_id="ATTEMPT-2",
                )
        finally:
            other.close()
        with self.assertRaises(ToolInvocationLeaseFenceRejected):
            self.ledger.claim_fenced(
                task_id="TASK-3",
                scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
                tool_ref="tool", idempotency_key="KEY-3", payload_digest="b" * 64,
                allow_completed_replay=False,
                lease_validator=_LeaseValidator(self.connection, current=False),
                fencing_generation=3, worker_id="WORKER-1", attempt_id="ATTEMPT-3",
            )

    def test_unknown_is_terminal_and_never_replayed(self):
        self._claim()
        self.assertEqual(
            self.ledger.mark_unknown(
                task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
                idempotency_key="KEY-1",
            ),
            UnknownTransitionResult.TRANSITIONED,
        )
        self.assertEqual(
            self.ledger.mark_unknown(
                task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
                idempotency_key="KEY-1",
            ),
            UnknownTransitionResult.ALREADY_UNKNOWN,
        )
        with self.assertRaises(ToolReconciliationRequired):
            self._claim()

    def test_not_executed_and_release_are_exact_state_transitions(self):
        self._claim()
        self.ledger.mark_not_executed(
            task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
            idempotency_key="KEY-1",
        )
        with self.assertRaises(ToolReconciliationRequired):
            self._claim()
        self.assertIsNone(self.ledger.claim(
            task_id="TASK-2",
            scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
            tool_ref="tool", idempotency_key="KEY-2", payload_digest="c" * 64,
            allow_completed_replay=False,
        ))
        self.ledger.release_unstarted(task_id="TASK-2", tool_ref="tool", idempotency_key="KEY-2")
        self.assertIsNone(self.ledger.claim(
            task_id="TASK-2",
            scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
            tool_ref="tool", idempotency_key="KEY-2", payload_digest="c" * 64,
            allow_completed_replay=False,
        ))

    def test_claim_commit_ack_loss_leaves_one_started_invocation_and_blocks_retry(self):
        uncertain_ledger = PostgreSQLTIAToolInvocationLedger(
            CommitAckLossConnection(self.connection)
        )
        with self.assertRaisesRegex(ConnectionError, "COMMIT acknowledgement"):
            uncertain_ledger.claim(
                task_id="TASK-1",
                scope=Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1"),
                tool_ref="tool.v1|input.v1|output.v1",
                idempotency_key="KEY-1",
                payload_digest="a" * 64,
                allow_completed_replay=False,
            )

        # The database committed although the caller did not receive its ACK.
        with self.connection.cursor() as cur:
            cur.execute(
                """SELECT status,group_id,company_id,business_id,payload_digest
                   FROM tia_tool_invocations
                   WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s""",
                ("TASK-1", "tool.v1|input.v1|output.v1", "KEY-1"),
            )
            rows = cur.fetchall()
        self.assertEqual(rows, [("started", "GROUP-1", "COMP-1", "BUS-1", "a" * 64)])
        with self.assertRaises(ToolReconciliationRequired):
            self._claim()

    def test_complete_commit_ack_loss_preserves_result_for_explicit_replay(self):
        self._claim()
        result = ToolCallResult(
            tool_id="tool", output_contract="output.v1",
            payload={"candidate_id": "C-1"}, evidence_ids=("E-1",), warnings=(),
        )
        uncertain_ledger = PostgreSQLTIAToolInvocationLedger(
            CommitAckLossConnection(self.connection)
        )
        with self.assertRaisesRegex(ConnectionError, "COMMIT acknowledgement"):
            uncertain_ledger.complete(
                task_id="TASK-1", tool_ref="tool.v1|input.v1|output.v1",
                idempotency_key="KEY-1", result=result,
            )

        # The completion and cached result are durable; explicit replay returns
        # the stored result without a second tool execution.
        self.assertEqual(self._claim(allow_completed_replay=True), result)
        with self.assertRaises(ToolReconciliationRequired):
            self._claim(allow_completed_replay=False)


if __name__ == "__main__":
    unittest.main()
