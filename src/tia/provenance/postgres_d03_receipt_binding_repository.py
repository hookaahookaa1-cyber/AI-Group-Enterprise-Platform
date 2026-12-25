"""Caller-managed PostgreSQL adapter for immutable TIA↔D03 receipt bindings."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from .d03_receipt_binding_codec import (
    dump_tia_evidence_d03_receipt_binding,
    load_tia_evidence_d03_receipt_binding,
)
from .d03_receipt_binding_repository import TIAEvidenceD03ReceiptBindingAlreadyExists


TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_d03_receipt_bindings",
        statements=(
            """CREATE TABLE tia_d03_receipt_bindings (
                binding_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                tia_evidence_id TEXT NOT NULL,
                d03_evidence_id TEXT NOT NULL,
                d03_evidence_version INTEGER NOT NULL CHECK (d03_evidence_version > 0),
                d03_source_record_version INTEGER NOT NULL CHECK (d03_source_record_version > 0),
                verified_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_d03_receipt_bindings_tia_evidence
               ON tia_d03_receipt_bindings
                   (business_id, tia_evidence_id, verified_at DESC, binding_id)""",
            """CREATE INDEX ix_tia_d03_receipt_bindings_d03_evidence
               ON tia_d03_receipt_bindings
                   (business_id, d03_evidence_id, d03_evidence_version, verified_at DESC)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) >= 10
                 AND COUNT(*) FILTER (WHERE column_name='binding_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='company_id' AND data_type='text' AND is_nullable='YES') = 1
                 AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='tia_evidence_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='d03_evidence_id' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='d03_evidence_version' AND data_type='integer' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='d03_source_record_version' AND data_type='integer' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='verified_at' AND data_type='text' AND is_nullable='NO') = 1
                 AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
               FROM information_schema.columns
               WHERE table_schema=current_schema()
                 AND table_name='tia_d03_receipt_bindings'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ix_tia_d03_receipt_bindings_tia_evidence'
                 AND indexdef LIKE '%(business_id, tia_evidence_id, verified_at DESC, binding_id)%'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ix_tia_d03_receipt_bindings_d03_evidence'
                 AND indexdef LIKE '%(business_id, d03_evidence_id, d03_evidence_version, verified_at DESC)%'""",
        ),
    ),
    SchemaMigration(
        version=2,
        name="add_exact_d03_project_version_to_receipt_bindings",
        statements=(
            """ALTER TABLE tia_d03_receipt_bindings
               ADD COLUMN d03_project_version INTEGER
               CHECK (d03_project_version IS NULL OR d03_project_version > 0)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 1
                 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_d03_receipt_bindings'
                  AND column_name='d03_project_version'
                  AND data_type='integer'
                  AND is_nullable='YES'""",
        ),
    ),
    SchemaMigration(
        version=3,
        name="add_exact_tia_request_and_project_link_identity_to_d03_bindings",
        statements=(
            "ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_request_id TEXT",
            "ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_request_version INTEGER CHECK (tia_request_version IS NULL OR tia_request_version > 0)",
            "ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_project_link_id TEXT",
            """ALTER TABLE tia_d03_receipt_bindings
               ADD CONSTRAINT ck_tia_d03_binding_request_link_identity
               CHECK (
                   (tia_request_id IS NULL AND tia_request_version IS NULL AND tia_project_link_id IS NULL)
                   OR
                   (tia_request_id IS NOT NULL AND tia_request_version IS NOT NULL AND tia_project_link_id IS NOT NULL)
               )""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 3
                 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_d03_receipt_bindings'
                  AND (
                    (column_name='tia_request_id' AND data_type='text' AND is_nullable='YES')
                    OR (column_name='tia_request_version' AND data_type='integer' AND is_nullable='YES')
                    OR (column_name='tia_project_link_id' AND data_type='text' AND is_nullable='YES')
                  )""",
            """SELECT COUNT(*) = 1
                 FROM pg_constraint
                WHERE connamespace = current_schema()::regnamespace
                  AND conname = 'ck_tia_d03_binding_request_link_identity'""",
        ),
    ),
)


class PostgreSQLTIAEvidenceD03ReceiptBindingRepository:
    """Append-only PostgreSQL adapter; transaction ownership remains with caller."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: TIAEvidenceD03ReceiptBinding) -> TIAEvidenceD03ReceiptBinding:
        if not isinstance(item, TIAEvidenceD03ReceiptBinding):
            raise TypeError("item must be a TIAEvidenceD03ReceiptBinding")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_d03_receipt_bindings
                   (binding_id, group_id, company_id, business_id, tia_evidence_id,
                    d03_evidence_id, d03_evidence_version, d03_source_record_version,
                    verified_at, record_json, d03_project_version,
                    tia_request_id, tia_request_version, tia_project_link_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING binding_id""",
                (
                    item.binding_id, item.scope.group_id, item.scope.company_id,
                    item.scope.business_id, item.tia_evidence_id, item.d03_evidence_id,
                    item.d03_evidence_version, item.d03_source_record_version,
                    item.verified_at.isoformat(),
                    dump_tia_evidence_d03_receipt_binding(item),
                    item.d03_project_version,
                    item.tia_request_id,
                    item.tia_request_version,
                    item.tia_project_link_id,
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise TIAEvidenceD03ReceiptBindingAlreadyExists(item.binding_id)
        return item

    def list_for_tia_evidence(
        self, tia_evidence_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]:
        if not isinstance(tia_evidence_id, str) or not tia_evidence_id.strip():
            raise ValueError("tia_evidence_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_d03_receipt_bindings
                   WHERE tia_evidence_id=%s AND business_id=%s
                   ORDER BY verified_at DESC, binding_id LIMIT %s""",
                (tia_evidence_id, business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_tia_evidence_d03_receipt_binding(row[0]) for row in rows)

    def list_for_business(
        self, *, business_id: str, limit: int = 500,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_d03_receipt_bindings
                   WHERE business_id=%s
                   ORDER BY verified_at DESC, binding_id LIMIT %s""",
                (business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_tia_evidence_d03_receipt_binding(row[0]) for row in rows)
