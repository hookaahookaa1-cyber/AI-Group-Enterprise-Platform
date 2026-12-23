from __future__ import annotations

import json
import unittest

from tia.agents.model_routing import DataClassification
from tia.agents.authenticated_intake_task_host import PostgreSQLAuthenticatedIntakeSignalReader
from tia.intake.postgres_repository import PostgreSQLIntakeSignalRepository
from tia.agents.postgres_intake_payload_mapping import (
    IntakePayloadMappingError,
    PostgreSQLIntakePayloadMappingRepository,
    POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
)
from tia.agents.task_payload_intake_planner import IntakeTaskPayloadFieldMapping
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext


class _Cursor:
    def __init__(self, connection):
        self.connection = connection
        self.one = None
        self.all = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        normalized = " ".join(sql.split())
        self.connection.calls.append((normalized, params))
        if normalized.startswith("SELECT business_id FROM tia_intake_signals"):
            self.one = ("BUS-1",)
        elif normalized.startswith("INSERT INTO tia_intake_payload_field_mappings"):
            self.one = (params[2],)
        elif normalized.startswith("SELECT hypothesis_id"):
            self.one = None
        elif normalized.startswith("SELECT m.payload_path"):
            self.all = [self.connection.mapping_row]

    def fetchone(self):
        return self.one

    def fetchall(self):
        return self.all


class _Connection:
    def __init__(self):
        self.calls = []
        self.mapping_row = (
            "/supplier/name", "HYP-1", '["TIA-EV-1"]', '["D03-EV-1"]', "internal",
        )

    def cursor(self):
        return _Cursor(self)


def _mapping():
    return IntakeTaskPayloadFieldMapping(
        payload_path="/supplier/name",
        hypothesis_id="HYP-1",
        tia_evidence_ids=("TIA-EV-1",),
        d03_evidence_ids=("D03-EV-1",),
        classification=DataClassification.INTERNAL,
    )


def _context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="PRINCIPAL-1", employee_id="EMPLOYEE-1",
            issuer="test", subject="test",
        ),
        authenticated_at="2026-12-23T10:00:00+00:00",
        authentication_method="test",
        expires_at=1_800_000_000,
        session_id="b" * 32,
    )



class _MappingReader:
    def __init__(self, connection):
        self.connection = connection

    def load_payload_field_mappings(self, context, signal_id, request_id):
        return ()


class PostgreSQLIntakePayloadMappingTests(unittest.TestCase):
    def test_save_uses_exact_parent_business_and_caller_connection(self):
        connection = _Connection()
        repository = PostgreSQLIntakePayloadMappingRepository(connection)
        result = repository.save_for_request(
            signal_id="SIG-1", request_id="REQ-1", business_id="BUS-1",
            mappings=(_mapping(),), created_at="2026-12-23T10:00:00Z",
        )
        self.assertEqual(result, (_mapping(),))
        self.assertTrue(connection.calls[0][0].startswith("SELECT business_id"))
        self.assertTrue(connection.calls[1][0].startswith("INSERT INTO tia_intake_payload_field_mappings"))
        self.assertIs(repository.connection, connection)
        self.assertFalse(any("COMMIT" in query.upper() for query, _ in connection.calls))

    def test_load_requires_foundation_context_and_restores_typed_mapping(self):
        connection = _Connection()
        repository = PostgreSQLIntakePayloadMappingRepository(connection)
        result = repository.load_payload_field_mappings(_context(), "SIG-1", "REQ-1")
        self.assertEqual(result, (_mapping(),))
        self.assertIn("JOIN tia_intake_signals", connection.calls[0][0])
        self.assertIn("m.business_id", connection.calls[0][0])

    def test_load_rejects_untrusted_context(self):
        repository = PostgreSQLIntakePayloadMappingRepository(_Connection())
        with self.assertRaises(TypeError):
            repository.load_payload_field_mappings(object(), "SIG-1", "REQ-1")

    def test_load_rejects_non_array_or_malformed_evidence_reference_json(self):
        malformed = (
            '"TIA-EV-1"',
            '{"id":"TIA-EV-1"}',
            '[]',
            '["TIA-EV-1", "TIA-EV-1"]',
            '[1]',
            '[" "]',
        )
        for raw in malformed:
            with self.subTest(raw=raw):
                connection = _Connection()
                connection.mapping_row = (
                    "/supplier/name", "HYP-1", raw, '["D03-EV-1"]', "internal",
                )
                repository = PostgreSQLIntakePayloadMappingRepository(connection)
                with self.assertRaises(IntakePayloadMappingError):
                    repository.load_payload_field_mappings(_context(), "SIG-1", "REQ-1")

    def test_load_rejects_non_array_d03_reference_json(self):
        connection = _Connection()
        connection.mapping_row = (
            "/supplier/name", "HYP-1", '["TIA-EV-1"]', '{"id":"D03-EV-1"}', "internal",
        )
        repository = PostgreSQLIntakePayloadMappingRepository(connection)
        with self.assertRaises(IntakePayloadMappingError):
            repository.load_payload_field_mappings(_context(), "SIG-1", "REQ-1")

    def test_authenticated_signal_reader_rejects_split_mapping_connection(self):
        signal_connection = _Connection()
        mapping_connection = _Connection()
        repository = PostgreSQLIntakeSignalRepository(signal_connection)
        with self.assertRaises(ValueError):
            PostgreSQLAuthenticatedIntakeSignalReader(
                repository=repository,
                mapping_reader=_MappingReader(mapping_connection),
            )
        reader = PostgreSQLAuthenticatedIntakeSignalReader(
            repository=repository,
            mapping_reader=_MappingReader(signal_connection),
        )
        self.assertIs(reader.connection, signal_connection)

    def test_mapping_identity_is_unique_and_migration_is_append_only(self):
        migration = POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS[0]
        sql = " ".join(migration.statements)
        self.assertIn("PRIMARY KEY (signal_id, request_id, payload_path)", sql)
        self.assertIn("BEFORE UPDATE OR DELETE", sql)
        self.assertEqual(len(migration.verification_queries), 3)


if __name__ == "__main__":
    unittest.main()
