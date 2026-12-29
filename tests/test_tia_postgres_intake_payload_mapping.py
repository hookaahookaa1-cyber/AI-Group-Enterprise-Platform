from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.model_routing import DataClassification
from tia.agents.authenticated_intake_task_host import PostgreSQLAuthenticatedIntakeSignalReader
from tia.intake.postgres_repository import PostgreSQLIntakeSignalRepository
from tia.agents.postgres_intake_payload_mapping import (
    IntakePayloadMappingError,
    PostgreSQLIntakePayloadMappingRepository,
    POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
)
from tia.agents.task_payload_intake_planner import IntakeTaskPayloadFieldMapping


class _Connection:
    def __init__(self):
        self.calls = []

    @contextmanager
    def transaction(self):
        yield self

    def cursor(self):
        raise AssertionError("unexpected database cursor use in this unit test")


def _mapping():
    return IntakeTaskPayloadFieldMapping(
        payload_path="/supplier/name",
        hypothesis_id="HYP-1",
        tia_evidence_ids=("TIA-EV-1",),
        d03_evidence_ids=("D03-EV-1",),
        classification=DataClassification.BUSINESS_CONFIDENTIAL,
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

    def load_verified_payload_mapping_set(self, context, signal_id, request_id):
        return SimpleNamespace(field_mappings=(_mapping(),))


class PostgreSQLIntakePayloadMappingTests(unittest.TestCase):
    def test_unauthenticated_legacy_mapping_write_is_disabled(self):
        repository = PostgreSQLIntakePayloadMappingRepository(_Connection())
        with self.assertRaises(IntakePayloadMappingError):
            repository.save_for_request(
                signal_id="SIG-1",
                request_id="REQ-1",
                business_id="BUS-1",
                mappings=(_mapping(),),
                created_at="2026-12-23T10:00:00Z",
            )

    def test_compatibility_read_projects_only_verified_mapping_set(self):
        connection = _Connection()

        class StubRepository(PostgreSQLIntakePayloadMappingRepository):
            def load_verified_payload_mapping_set(self, context, signal_id, request_id):
                self.seen = (context, signal_id, request_id)
                return SimpleNamespace(field_mappings=(_mapping(),))

        repository = StubRepository(connection)
        context = _context()
        self.assertEqual(
            repository.load_payload_field_mappings(context, "SIG-1", "REQ-1"),
            (_mapping(),),
        )
        self.assertEqual(repository.seen, (context, "SIG-1", "REQ-1"))

    def test_load_rejects_untrusted_context(self):
        repository = PostgreSQLIntakePayloadMappingRepository(_Connection())
        with self.assertRaises(TypeError):
            repository.load_payload_field_mappings(object(), "SIG-1", "REQ-1")

    def test_field_decoder_rejects_non_array_or_malformed_evidence_references(self):
        malformed = (
            '"TIA-EV-1"',
            '{"id":"TIA-EV-1"}',
            '[]',
            '["TIA-EV-1", "TIA-EV-1"]',
            '[1]',
            '[" "]',
        )
        repository = PostgreSQLIntakePayloadMappingRepository(_Connection())
        for raw in malformed:
            with self.subTest(raw=raw):
                with self.assertRaises(IntakePayloadMappingError):
                    repository._decode_fields((
                        ("/supplier/name", "HYP-1", raw, '["D03-EV-1"]', "business_confidential"),
                    ))

    def test_field_decoder_rejects_classification_downgrade(self):
        repository = PostgreSQLIntakePayloadMappingRepository(_Connection())
        with self.assertRaises(IntakePayloadMappingError):
            repository._decode_fields((
                ("/supplier/name", "HYP-1", '["TIA-EV-1"]', '["D03-EV-1"]', "internal"),
            ))

    def test_authenticated_signal_reader_requires_exact_mapping_connection_and_verified_reader(self):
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

    def test_mapping_set_migration_is_append_only_and_has_explicit_outbox_states(self):
        self.assertEqual(len(POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS), 2)
        migration = POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS[1]
        sql = " ".join(migration.statements)
        self.assertIn("CREATE TABLE tia_intake_payload_mapping_sets", sql)
        self.assertIn("CREATE TABLE tia_intake_payload_mapping_set_fields", sql)
        self.assertIn("CREATE TABLE tia_intake_payload_mapping_audit_outbox", sql)
        self.assertIn("UNIQUE (signal_id, request_id, mapping_set_version)", sql)
        self.assertIn("PENDING','DELIVERED','UNKNOWN','QUARANTINED", sql)
        self.assertIn("BEFORE UPDATE OR DELETE", sql)
        self.assertIn("BEFORE UPDATE ON tia_intake_payload_mapping_audit_outbox", sql)
        self.assertEqual(len(migration.verification_queries), 6)


if __name__ == "__main__":
    unittest.main()
