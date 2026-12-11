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
from tia.agents.invocation_ledger import (
    ToolIdempotencyConflict,
    ToolInvocationLeaseFenceRejected,
    ToolReconciliationRequired,
    UnknownTransitionResult,
)
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.tool_broker import ToolCallResult


DSN = os.environ.get("TIA_POSTGRES_DSN")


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
        migration = Path(
            "db/migrations/tia/0012_create_tia_tool_invocations.sql"
        ).read_text()
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations")
            cur.execute(migration)
        cls.connection.commit()
        cls.ledger = PostgreSQLTIAToolInvocationLedger(cls.connection)

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_tool_invocations")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE TABLE tia_tool_invocations")
        self.connection.commit()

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


if __name__ == "__main__":
    unittest.main()
