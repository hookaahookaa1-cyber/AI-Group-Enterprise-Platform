"""Caller-managed PostgreSQL storage for immutable Intake payload provenance mappings."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from group_foundation.trusted_identity import TrustedRequestContext
from ai_group_platform.schema_migrations import SchemaMigration

from .task_payload_intake_planner import IntakeTaskPayloadFieldMapping


class IntakePayloadMappingError(RuntimeError):
    """Persisted Intake payload mappings are missing, conflicting or malformed."""


class PostgreSQLIntakePayloadMappingRepository:
    """Persists exact field mappings; D03 masters remain outside TIA storage.

    The caller owns the connection and transaction. Reads are filtered through
    the parent signal's persisted Business scope. Mapping rows are immutable.
    """

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _validate(signal_id: str, request_id: str, business_id: str,
                  mappings: tuple[IntakeTaskPayloadFieldMapping, ...]) -> None:
        for name, value in (("signal_id", signal_id), ("request_id", request_id),
                            ("business_id", business_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(mappings, tuple) or not mappings:
            raise ValueError("a non-empty immutable mapping tuple is required")
        if any(not isinstance(item, IntakeTaskPayloadFieldMapping) for item in mappings):
            raise TypeError("all mappings must be IntakeTaskPayloadFieldMapping values")
        paths = tuple(item.payload_path for item in mappings)
        if len(set(paths)) != len(paths):
            raise ValueError("payload paths must be unique within a request")

    def save_for_request(
        self, *, signal_id: str, request_id: str, business_id: str,
        mappings: tuple[IntakeTaskPayloadFieldMapping, ...],
        created_at: str,
    ) -> tuple[IntakeTaskPayloadFieldMapping, ...]:
        """Insert an immutable mapping set; identical retries are idempotent."""
        self._validate(signal_id, request_id, business_id, mappings)
        try:
            timestamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except (AttributeError, TypeError, ValueError) as exc:
            raise ValueError("created_at must be an ISO-8601 timestamp") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("created_at must include an explicit UTC offset")

        with self._connection.cursor() as cur:
            cur.execute(
                "SELECT business_id FROM tia_intake_signals WHERE signal_id = %s",
                (signal_id,),
            )
            parent = cur.fetchone()
            if parent is None or parent[0] != business_id:
                raise IntakePayloadMappingError("mapping parent signal is missing or outside the exact Business")

            for item in mappings:
                values = (
                    signal_id, request_id, item.payload_path, item.hypothesis_id,
                    json.dumps(item.tia_evidence_ids, separators=(",", ":")),
                    json.dumps(item.d03_evidence_ids, separators=(",", ":")),
                    item.classification.value, business_id, created_at,
                )
                cur.execute(
                    """INSERT INTO tia_intake_payload_field_mappings
                       (signal_id, request_id, payload_path, hypothesis_id,
                        tia_evidence_ids_json, d03_evidence_ids_json, classification,
                        business_id, created_at)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                       ON CONFLICT (signal_id, request_id, payload_path) DO NOTHING
                       RETURNING payload_path""",
                    values,
                )
                if cur.fetchone() is not None:
                    continue
                cur.execute(
                    """SELECT hypothesis_id, tia_evidence_ids_json, d03_evidence_ids_json,
                              classification, business_id
                         FROM tia_intake_payload_field_mappings
                        WHERE signal_id=%s AND request_id=%s AND payload_path=%s""",
                    (signal_id, request_id, item.payload_path),
                )
                existing = cur.fetchone()
                expected = (item.hypothesis_id, values[4], values[5],
                            item.classification.value, business_id)
                if existing != expected:
                    raise IntakePayloadMappingError("immutable payload mapping identity conflicts with stored content")
        return mappings

    def load_payload_field_mappings(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> tuple[IntakeTaskPayloadFieldMapping, ...]:
        """Read mappings only through the exact persisted parent Business."""
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")
        for name, value in (("signal_id", signal_id), ("request_id", request_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT m.payload_path, m.hypothesis_id, m.tia_evidence_ids_json,
                          m.d03_evidence_ids_json, m.classification
                     FROM tia_intake_payload_field_mappings AS m
                     JOIN tia_intake_signals AS s
                       ON s.signal_id = m.signal_id AND s.business_id = m.business_id
                    WHERE m.signal_id = %s AND m.request_id = %s
                    ORDER BY m.payload_path""",
                (signal_id, request_id),
            )
            rows = cur.fetchall()
        from .model_routing import DataClassification

        def decode_reference_ids(raw: object) -> tuple[str, ...]:
            decoded = json.loads(raw) if isinstance(raw, str) else raw
            if (
                not isinstance(decoded, list)
                or not decoded
                or any(not isinstance(item, str) or not item.strip() for item in decoded)
                or len(set(decoded)) != len(decoded)
            ):
                raise ValueError("persisted evidence references must be a non-empty unique JSON string array")
            return tuple(decoded)

        try:
            return tuple(
                IntakeTaskPayloadFieldMapping(
                    payload_path=row[0],
                    hypothesis_id=row[1],
                    tia_evidence_ids=decode_reference_ids(row[2]),
                    d03_evidence_ids=decode_reference_ids(row[3]),
                    classification=DataClassification(row[4]),
                )
                for row in rows
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise IntakePayloadMappingError("persisted payload mapping record is malformed") from exc


POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_intake_payload_field_mappings",
        statements=(
            """CREATE TABLE tia_intake_payload_field_mappings (
                signal_id TEXT NOT NULL REFERENCES tia_intake_signals(signal_id),
                request_id TEXT NOT NULL,
                payload_path TEXT NOT NULL,
                hypothesis_id TEXT NOT NULL,
                tia_evidence_ids_json TEXT NOT NULL,
                d03_evidence_ids_json TEXT NOT NULL,
                classification TEXT NOT NULL CHECK (
                    classification IN ('public', 'internal', 'business_confidential', 'restricted')
                ),
                business_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (signal_id, request_id, payload_path)
            )""",
            """CREATE INDEX tia_intake_payload_mappings_business_request_idx
                ON tia_intake_payload_field_mappings (business_id, signal_id, request_id)""",
            """CREATE FUNCTION tia_intake_payload_mappings_immutable_guard()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    RAISE EXCEPTION 'TIA_INTAKE_PAYLOAD_MAPPING_IMMUTABLE';
                END;
                $$""",
            """CREATE TRIGGER tia_intake_payload_mappings_no_update
                BEFORE UPDATE OR DELETE ON tia_intake_payload_field_mappings
                FOR EACH ROW EXECUTE FUNCTION tia_intake_payload_mappings_immutable_guard()""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 9 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_intake_payload_field_mappings'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='tia_intake_payload_mappings_business_request_idx'""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
                WHERE tgname='tia_intake_payload_mappings_no_update' AND NOT tgisinternal""",
        ),
    ),
)
