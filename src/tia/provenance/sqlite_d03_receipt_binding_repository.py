"""SQLite reference adapter for immutable TIA↔D03 receipt bindings."""
from __future__ import annotations

import sqlite3

from .d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from .d03_receipt_binding_codec import (
    dump_tia_evidence_d03_receipt_binding,
    load_tia_evidence_d03_receipt_binding,
)
from .d03_receipt_binding_repository import TIAEvidenceD03ReceiptBindingAlreadyExists


class SQLiteTIAEvidenceD03ReceiptBindingRepository:
    """SQLite reference adapter; no production durability claim."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS tia_d03_receipt_bindings (
                binding_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                tia_evidence_id TEXT NOT NULL,
                d03_evidence_id TEXT NOT NULL,
                d03_evidence_version INTEGER NOT NULL CHECK (d03_evidence_version > 0),
                d03_source_record_version INTEGER NOT NULL CHECK (d03_source_record_version > 0),
                verified_at TEXT NOT NULL,
                record_json TEXT NOT NULL,
                d03_project_version INTEGER
                    CHECK (d03_project_version IS NULL OR d03_project_version > 0),
                tia_request_id TEXT,
                tia_request_version INTEGER
                    CHECK (tia_request_version IS NULL OR tia_request_version > 0),
                tia_project_link_id TEXT,
                CHECK (
                    (tia_request_id IS NULL AND tia_request_version IS NULL AND tia_project_link_id IS NULL)
                    OR
                    (tia_request_id IS NOT NULL AND tia_request_version IS NOT NULL AND tia_project_link_id IS NOT NULL)
                )
            )
        """)
        columns = {
            row[1] for row in self._connection.execute(
                "PRAGMA table_info(tia_d03_receipt_bindings)"
            ).fetchall()
        }
        if "d03_project_version" not in columns:
            self._connection.execute(
                """ALTER TABLE tia_d03_receipt_bindings
                   ADD COLUMN d03_project_version INTEGER
                   CHECK (d03_project_version IS NULL OR d03_project_version > 0)"""
            )
        if "tia_request_id" not in columns:
            self._connection.execute("ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_request_id TEXT")
        if "tia_request_version" not in columns:
            self._connection.execute(
                """ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_request_version INTEGER
                   CHECK (tia_request_version IS NULL OR tia_request_version > 0)"""
            )
        if "tia_project_link_id" not in columns:
            self._connection.execute("ALTER TABLE tia_d03_receipt_bindings ADD COLUMN tia_project_link_id TEXT")
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_d03_receipt_bindings_tia_evidence
            ON tia_d03_receipt_bindings
                (business_id, tia_evidence_id, verified_at DESC, binding_id)
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_d03_receipt_bindings_d03_evidence
            ON tia_d03_receipt_bindings
                (business_id, d03_evidence_id, d03_evidence_version, verified_at DESC)
        """)

    @property
    def connection(self):
        return self._connection

    def add(self, item: TIAEvidenceD03ReceiptBinding) -> TIAEvidenceD03ReceiptBinding:
        if not isinstance(item, TIAEvidenceD03ReceiptBinding):
            raise TypeError("item must be a TIAEvidenceD03ReceiptBinding")
        try:
            self._connection.execute(
                """INSERT INTO tia_d03_receipt_bindings
                   (binding_id, group_id, company_id, business_id, tia_evidence_id,
                    d03_evidence_id, d03_evidence_version, d03_source_record_version,
                    verified_at, record_json, d03_project_version,
                    tia_request_id, tia_request_version, tia_project_link_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
        except sqlite3.IntegrityError as exc:
            raise TIAEvidenceD03ReceiptBindingAlreadyExists(item.binding_id) from exc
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
        rows = self._connection.execute(
            """SELECT record_json FROM tia_d03_receipt_bindings
               WHERE tia_evidence_id=? AND business_id=?
               ORDER BY verified_at DESC, binding_id LIMIT ?""",
            (tia_evidence_id, business_id, limit),
        ).fetchall()
        return tuple(load_tia_evidence_d03_receipt_binding(row[0]) for row in rows)

    def list_for_business(
        self, *, business_id: str, limit: int = 500,
    ) -> tuple[TIAEvidenceD03ReceiptBinding, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self._connection.execute(
            """SELECT record_json FROM tia_d03_receipt_bindings
               WHERE business_id=?
               ORDER BY verified_at DESC, binding_id LIMIT ?""",
            (business_id, limit),
        ).fetchall()
        return tuple(load_tia_evidence_d03_receipt_binding(row[0]) for row in rows)
