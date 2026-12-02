"""Caller-transaction safety for service-owned SQLite schema initializers."""
import sqlite3
import unittest

from ai_group_platform.usage import SQLiteProviderUsageGuard
from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.model_invocation_ledger import SQLiteModelInvocationLedger
from tia.agents.model_usage_governance import SQLiteModelUsageGuard
from tia.agents.sqlite_reconciliation import SQLiteTIAReconciliationStore
from tia.agents.sqlite_usage_overrun import SQLiteTIAUsageOverrunStore
from tia.agents.task_store import SQLiteAgentTaskStore


class SQLiteInitializerTransactionGuardTests(unittest.TestCase):
    def _schema_objects(self, connection):
        rows = connection.execute(
            """
            SELECT type, name, tbl_name, sql
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
            """
        ).fetchall()
        return [tuple(row) for row in rows]

    def _assert_rejected_without_mutation(self, connection, initialize):
        connection.execute(
            "CREATE TABLE initializer_guard_sentinel (value TEXT NOT NULL)"
        )
        connection.commit()
        schema_before = self._schema_objects(connection)

        connection.execute("BEGIN")
        connection.execute(
            "INSERT INTO initializer_guard_sentinel(value) VALUES ('caller-owned')"
        )

        with self.assertRaisesRegex(RuntimeError, "active transaction"):
            initialize()

        self.assertTrue(connection.in_transaction)
        self.assertEqual(
            connection.execute(
                "SELECT value FROM initializer_guard_sentinel"
            ).fetchone()[0],
            "caller-owned",
        )
        self.assertEqual(self._schema_objects(connection), schema_before)

        connection.rollback()
        self.assertFalse(connection.in_transaction)
        self.assertIsNone(
            connection.execute(
                "SELECT value FROM initializer_guard_sentinel"
            ).fetchone()
        )

    def test_group_tool_audit_sink_rejects_before_schema_changes(self):
        connection = sqlite3.connect(":memory:")
        try:
            self._assert_rejected_without_mutation(
                connection, lambda: SQLiteGroupToolAuditSink(connection),
            )
        finally:
            connection.close()

    def test_model_usage_guard_rejects_before_schema_changes(self):
        connection = sqlite3.connect(":memory:")
        try:
            self._assert_rejected_without_mutation(
                connection, lambda: SQLiteModelUsageGuard(connection),
            )
        finally:
            connection.close()

    def test_model_invocation_ledger_rejects_before_schema_changes(self):
        connection = sqlite3.connect(":memory:")
        try:
            self._assert_rejected_without_mutation(
                connection, lambda: SQLiteModelInvocationLedger(connection),
            )
        finally:
            connection.close()

    def test_agent_task_store_rejects_before_schema_changes(self):
        connection = sqlite3.connect(":memory:")
        try:
            self._assert_rejected_without_mutation(
                connection, lambda: SQLiteAgentTaskStore(connection),
            )
        finally:
            connection.close()

    def test_reconciliation_store_rejects_before_executescript(self):
        connection = sqlite3.connect(":memory:")
        try:
            ledger = SQLiteTIAToolInvocationLedger(connection)
            usage = SQLiteProviderUsageGuard(connection)
            self._assert_rejected_without_mutation(
                connection,
                lambda: SQLiteTIAReconciliationStore(
                    connection, invocation_ledger=ledger, usage_guard=usage,
                ),
            )
        finally:
            connection.close()

    def test_usage_overrun_store_rejects_before_executescript(self):
        connection = sqlite3.connect(":memory:")
        try:
            ledger = SQLiteTIAToolInvocationLedger(connection)
            usage = SQLiteProviderUsageGuard(connection)
            self._assert_rejected_without_mutation(
                connection,
                lambda: SQLiteTIAUsageOverrunStore(
                    connection, invocation_ledger=ledger, usage_guard=usage,
                ),
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
