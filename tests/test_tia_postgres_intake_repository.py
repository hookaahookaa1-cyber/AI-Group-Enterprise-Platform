"""Tests for PostgreSQL Intake persistence contracts and SQL composition."""
import json
import unittest
from contextlib import contextmanager

from group_foundation.models import Scope
from tia.intake import (
    IntakeSignalStatus, PostgreSQLIntakeSignalRepository,
    POSTGRES_INTAKE_SIGNAL_MIGRATIONS, transition_signal,
)
from tia.intake.models import (
    HypothesisKind, IntakeOriginKind, IntakeSignalKind, SignalHypothesis,
    TIAIntakeSignal,
)


def sample_signal():
    return TIAIntakeSignal(
        signal_id="SIG-PG-001", scope=Scope("GRP-001", business_id="BUS-001"),
        kind=IntakeSignalKind.CAPABILITY, origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://example.org/source", title="Port capability",
        statement="Source states a port capability.", captured_by="owner",
        captured_at="2026-12-23T10:00:00Z", source_evidence_ids=("EV-001",),
        hypotheses=(SignalHypothesis("HYP-001", HypothesisKind.DEMAND, "Unverified demand."),),
    )


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.rowcount = 1
        self._one = None
        self._all = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=()):
        self.connection.calls.append((" ".join(sql.split()), params))
        normalized = " ".join(sql.split())
        if normalized.startswith("SELECT group_id"):
            self._one = ("GRP-001", None, "BUS-001")
        elif normalized.startswith("SELECT record_json"):
            self._one = (self.connection.record_json,)
        elif normalized.startswith("SELECT transition_json"):
            self._all = [(json.dumps({"next_version": 2}),)]

    def fetchone(self):
        return self._one

    def fetchall(self):
        return self._all


class FakeConnection:
    def __init__(self):
        self.calls = []
        self.record_json = None

    def cursor(self):
        return FakeCursor(self)


class PostgreSQLIntakeRepositoryTests(unittest.TestCase):
    def test_scope_only_lookup_precedes_detail_lookup_and_round_trip(self):
        item = sample_signal()
        connection = FakeConnection()
        connection.record_json = __import__(
            "tia.intake.postgres_repository", fromlist=["_dump_signal"]
        )._dump_signal(item)
        repository = PostgreSQLIntakeSignalRepository(connection)
        scope = repository.get_scope_for_signal(item.signal_id)
        self.assertEqual(scope.business_id, "BUS-001")
        restored = repository.get_for_business(item.signal_id, business_id="BUS-001")
        self.assertEqual(restored, item)
        self.assertTrue(connection.calls[0][0].startswith("SELECT group_id"))
        self.assertIn("AND business_id = %s", connection.calls[1][0])
        self.assertIs(repository.connection, connection)

    def test_transition_update_and_append_use_one_caller_connection(self):
        initial = sample_signal()
        updated, intent = transition_signal(
            initial, IntakeSignalStatus.TRIAGE, changed_by="owner",
            occurred_at="2026-12-23T10:10:00Z", reason="Initial triage.",
        )
        connection = FakeConnection()
        repository = PostgreSQLIntakeSignalRepository(connection)
        repository.save_transition(updated, expected_version=1, intent=intent)
        self.assertEqual(len(connection.calls), 2)
        self.assertTrue(connection.calls[0][0].startswith("UPDATE tia_intake_signals"))
        self.assertIn("AND version = %s", connection.calls[0][0])
        self.assertTrue(connection.calls[1][0].startswith("INSERT INTO tia_intake_signal_transitions"))
        self.assertIn("business_id", connection.calls[1][0])
        self.assertNotIn("COMMIT", " ".join(call[0] for call in connection.calls).upper())

    def test_migration_defines_scope_index_and_append_only_transition_identity(self):
        migration = POSTGRES_INTAKE_SIGNAL_MIGRATIONS[0]
        sql = " ".join(migration.statements)
        self.assertIn("PRIMARY KEY (signal_id, next_version)", sql)
        self.assertIn("business_id TEXT NOT NULL", sql)
        self.assertIn("tia_intake_signals_business_signal_idx", sql)
        self.assertEqual(len(migration.verification_queries), 3)


if __name__ == "__main__":
    unittest.main()
