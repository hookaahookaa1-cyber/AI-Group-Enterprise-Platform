import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError
from group_foundation.errors import DuplicateRecordError
from group_foundation.repository import AuditEvent
from group_foundation.sqlite_repository import SQLiteRegistryRepository


LEGACY_EIGHT_COLUMNS = """
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL
)
"""
OCCURRED_AT_ONLY = """
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL,
    occurred_at TEXT NOT NULL DEFAULT ''
)
"""
CORRELATION_ONLY = """
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL,
    correlation_id TEXT
)
"""
FULL_CORRELATION_FIRST = """
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL,
    correlation_id TEXT,
    occurred_at TEXT NOT NULL DEFAULT ''
)
"""


class AuditEventSchemaBaselineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "foundation.sqlite3"

    def tearDown(self):
        self.temp.cleanup()

    def _legacy_db(self, ddl, rows=()):
        connection = sqlite3.connect(self.path)
        connection.execute(ddl)
        for row in rows:
            connection.execute(
                "INSERT INTO audit_events "
                "(event_id, actor_id, action, resource_type, resource_id, scope_key, outcome, reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                row,
            )
        connection.commit()
        connection.close()

    def _history(self, repository):
        return repository.connection.execute(
            "SELECT component, version, name FROM ai_group_schema_migrations "
            "WHERE component='group_foundation.audit_events'"
        ).fetchall()

    def test_fresh_repository_records_checksummed_baseline_without_trigger_or_extra_index(self):
        repository = SQLiteRegistryRepository(self.path)
        try:
            self.assertEqual(len(self._history(repository)), 1)
            columns = repository.connection.execute("PRAGMA table_info(audit_events)").fetchall()
            self.assertEqual(
                [row["name"] for row in columns],
                [
                    "event_id", "actor_id", "action", "resource_type", "resource_id",
                    "scope_key", "outcome", "reason", "occurred_at", "correlation_id",
                ],
            )
            self.assertEqual(len(repository.connection.execute("PRAGMA index_list(audit_events)").fetchall()), 1)
            self.assertEqual(repository.connection.execute("PRAGMA foreign_key_list(audit_events)").fetchall(), [])
            self.assertEqual(
                repository.connection.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
                ).fetchone()[0],
                0,
            )
        finally:
            repository.close()

    def test_legacy_eight_column_table_preserves_event_and_uses_existing_backfill(self):
        row = ("legacy-1", "OWNER", "legacy.action", "test", "resource-1", "group:G-1", "ok", "")
        self._legacy_db(LEGACY_EIGHT_COLUMNS, (row,))

        repository = SQLiteRegistryRepository(self.path)
        try:
            event = next(item for item in repository.audit_events if item.event_id == "legacy-1")
            self.assertTrue(event.occurred_at)
            self.assertIsNone(event.correlation_id)
            self.assertEqual(
                tuple(repository.connection.execute(
                    "SELECT event_id, actor_id, action, resource_id, outcome, reason FROM audit_events"
                ).fetchone()),
                ("legacy-1", "OWNER", "legacy.action", "resource-1", "ok", ""),
            )
            self.assertEqual(len(self._history(repository)), 1)
        finally:
            repository.close()

    def test_occurred_at_only_legacy_shape_preserves_existing_timestamp(self):
        connection = sqlite3.connect(self.path)
        connection.execute(OCCURRED_AT_ONLY)
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("legacy-time", "OWNER", "action", "test", "r1", "group:G-1", "ok", "", "2026-11-01T10:00:00Z"),
        )
        connection.commit()
        connection.close()

        repository = SQLiteRegistryRepository(self.path)
        try:
            event = next(item for item in repository.audit_events if item.event_id == "legacy-time")
            self.assertEqual(event.occurred_at, "2026-11-01T10:00:00Z")
            self.assertIsNone(event.correlation_id)
            self.assertEqual(len(self._history(repository)), 1)
        finally:
            repository.close()

    def test_correlation_only_legacy_shape_preserves_correlation_and_backfills_time(self):
        connection = sqlite3.connect(self.path)
        connection.execute(CORRELATION_ONLY)
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("legacy-correlation", "OWNER", "action", "test", "r1", "group:G-1", "ok", "", "corr-legacy"),
        )
        connection.commit()
        connection.close()

        repository = SQLiteRegistryRepository(self.path)
        try:
            event = next(item for item in repository.audit_events if item.event_id == "legacy-correlation")
            self.assertTrue(event.occurred_at)
            self.assertEqual(event.correlation_id, "corr-legacy")
            self.assertEqual(len(self._history(repository)), 1)
        finally:
            repository.close()

    def test_full_schema_with_reversed_optional_column_order_is_adopted(self):
        connection = sqlite3.connect(self.path)
        connection.execute(FULL_CORRELATION_FIRST)
        connection.execute(
            """
            INSERT INTO audit_events
                (event_id, actor_id, action, resource_type, resource_id, scope_key,
                 outcome, reason, correlation_id, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("legacy-full", "OWNER", "action", "test", "r1", "group:G-1", "ok", "", "corr-full", "2026-11-02T10:00:00Z"),
        )
        connection.commit()
        connection.close()

        repository = SQLiteRegistryRepository(self.path)
        try:
            event = next(item for item in repository.audit_events if item.event_id == "legacy-full")
            self.assertEqual(event.occurred_at, "2026-11-02T10:00:00Z")
            self.assertEqual(event.correlation_id, "corr-full")
            self.assertEqual(len(self._history(repository)), 1)
        finally:
            repository.close()

    def test_full_schema_blank_timestamp_keeps_existing_backfill_behavior(self):
        connection = sqlite3.connect(self.path)
        connection.execute(OCCURRED_AT_ONLY.replace(
            "occurred_at TEXT NOT NULL DEFAULT ''",
            "occurred_at TEXT NOT NULL DEFAULT '', correlation_id TEXT",
        ))
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("blank-time", "OWNER", "action", "test", "r1", "group:G-1", "ok", "", "", None),
        )
        connection.commit()
        connection.close()

        repository = SQLiteRegistryRepository(self.path)
        try:
            event = next(item for item in repository.audit_events if item.event_id == "blank-time")
            self.assertTrue(event.occurred_at)
            self.assertIsNone(event.correlation_id)
            self.assertEqual(len(self._history(repository)), 1)
        finally:
            repository.close()

    def test_schema_drift_extra_column_index_trigger_or_wrong_optional_type_fails(self):
        variants = (
            LEGACY_EIGHT_COLUMNS.replace(
                "reason TEXT NOT NULL",
                "reason TEXT NOT NULL, unexpected TEXT",
            ),
            OCCURRED_AT_ONLY.replace(
                "occurred_at TEXT NOT NULL DEFAULT ''",
                "occurred_at INTEGER NOT NULL DEFAULT 0",
            ),
            CORRELATION_ONLY.replace(
                "correlation_id TEXT",
                "correlation_id BLOB",
            ),
        )
        for ddl in variants:
            with self.subTest(ddl=ddl):
                if self.path.exists():
                    self.path.unlink()
                connection = sqlite3.connect(self.path)
                connection.execute(ddl)
                if "unexpected" in ddl:
                    connection.execute(
                        "CREATE TABLE IF NOT EXISTS unrelated(id TEXT PRIMARY KEY)"
                    )
                connection.commit()
                connection.close()
                with self.assertRaises(SchemaMigrationPreconditionError):
                    SQLiteRegistryRepository(self.path)

        for extra in (
            "CREATE INDEX audit_resource_idx ON audit_events(resource_id)",
            "CREATE TRIGGER audit_guard BEFORE INSERT ON audit_events BEGIN SELECT 1; END",
        ):
            if self.path.exists():
                self.path.unlink()
            connection = sqlite3.connect(self.path)
            connection.execute(LEGACY_EIGHT_COLUMNS)
            connection.execute(extra)
            connection.commit()
            connection.close()
            with self.assertRaises(SchemaMigrationPreconditionError):
                SQLiteRegistryRepository(self.path)

    def test_rowid_order_and_filtered_chronological_order_are_preserved(self):
        repository = SQLiteRegistryRepository(self.path)
        try:
            repository.append_audit(AuditEvent(
                "EV-LATE", "OWNER", "late", "test", "R-1", "group:G-1", "ok", "",
                "2026-12-02T03:00:00+00:00", "corr-1",
            ))
            repository.append_audit(AuditEvent(
                "EV-EARLY", "OWNER", "early", "test", "R-1", "group:G-1", "ok", "",
                "2026-12-02T01:00:00+00:00", "corr-1",
            ))
            self.assertEqual(
                [event.event_id for event in repository.audit_events],
                ["EV-LATE", "EV-EARLY"],
            )
            self.assertEqual(
                [event.event_id for event in repository.list_audit_events(
                    correlation_id="corr-1", resource_type="test", resource_id="R-1"
                )],
                ["EV-EARLY", "EV-LATE"],
            )
        finally:
            repository.close()

    def test_duplicate_event_id_and_outer_transaction_rollback_remain_unchanged(self):
        repository = SQLiteRegistryRepository(self.path)
        try:
            event = AuditEvent(
                "EV-ONE", "OWNER", "action", "test", "R-1", "group:G-1", "ok", "",
                "2026-12-02T00:00:00+00:00", "corr-1",
            )
            repository.append_audit(event)
            with self.assertRaises(DuplicateRecordError):
                repository.append_audit(event)

            with self.assertRaises(RuntimeError):
                with repository.transaction():
                    repository.append_audit(AuditEvent(
                        "EV-ROLLBACK", "OWNER", "rollback", "test", "R-2", "group:G-1", "ok", "",
                        "2026-12-02T00:01:00+00:00", "corr-1",
                    ))
                    raise RuntimeError("force rollback")
            self.assertFalse(any(item.event_id == "EV-ROLLBACK" for item in repository.audit_events))
            self.assertEqual(
                repository.connection.execute(
                    "SELECT COUNT(*) FROM audit_events WHERE event_id='EV-ROLLBACK'"
                ).fetchone()[0],
                0,
            )
        finally:
            repository.close()


if __name__ == "__main__":
    unittest.main()
