"""Caller-managed PostgreSQL adapter for TIA evidence associations (psycopg 3)."""
from __future__ import annotations

from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration

from .codec import dump_assessment, dump_evidence, load_assessment, load_evidence
from .models import ClaimAssessment, EvidenceItem
from .repository import EvidenceAlreadyExists, EvidenceNotFound


TIA_EVIDENCE_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_evidence_associations",
        statements=(
            """
            CREATE TABLE tia_source_evidence (
                evidence_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                subject_type TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                claim_key TEXT NOT NULL,
                collected_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
            """
            CREATE INDEX ix_tia_source_evidence_subject_order
                ON tia_source_evidence
                    (business_id, subject_type, subject_id, collected_at DESC, evidence_id)
            """,
            """
            CREATE TABLE tia_claim_assessments (
                assessment_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                subject_type TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                claim_key TEXT NOT NULL,
                assessed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
            """
            CREATE INDEX ix_tia_claim_assessments_claim_order
                ON tia_claim_assessments
                    (business_id, subject_type, subject_id, claim_key, assessed_at DESC, assessment_id)
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 8
              AND COUNT(*) FILTER (WHERE column_name='evidence_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='subject_type' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='subject_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='claim_key' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='collected_at' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema=current_schema() AND table_name='tia_source_evidence'
            """,
            """
            SELECT COUNT(*) = 8
              AND COUNT(*) FILTER (WHERE column_name='assessment_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='group_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='business_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='subject_type' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='subject_id' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='claim_key' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='assessed_at' AND data_type='text' AND is_nullable='NO') = 1
              AND COUNT(*) FILTER (WHERE column_name='record_json' AND data_type='text' AND is_nullable='NO') = 1
              FROM information_schema.columns
             WHERE table_schema=current_schema() AND table_name='tia_claim_assessments'
            """,
            """
            SELECT COUNT(*) = 1 FROM pg_indexes
             WHERE schemaname=current_schema()
               AND indexname='ix_tia_source_evidence_subject_order'
               AND indexdef LIKE '%(business_id, subject_type, subject_id, collected_at DESC, evidence_id)%'
            """,
            """
            SELECT COUNT(*) = 1 FROM pg_indexes
             WHERE schemaname=current_schema()
               AND indexname='ix_tia_claim_assessments_claim_order'
               AND indexdef LIKE '%(business_id, subject_type, subject_id, claim_key, assessed_at DESC, assessment_id)%'
            """,
        ),
    ),
)


class PostgreSQLTIAEvidenceRepository:
    """PostgreSQL implementation; D03 research/evidence masters remain elsewhere."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        """Expose exact connection identity for transaction composition checks."""
        return self._connection

    def add_evidence(self, item: EvidenceItem) -> EvidenceItem:
        if not isinstance(item, EvidenceItem):
            raise TypeError("item must be an EvidenceItem")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tia_source_evidence
                    (evidence_id, group_id, business_id, subject_type,
                     subject_id, claim_key, collected_at, record_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (evidence_id) DO NOTHING
                RETURNING evidence_id
                """,
                (
                    item.evidence_id, item.scope.group_id, item.scope.business_id,
                    item.subject_type, item.subject_id, item.claim_key,
                    item.collected_at, dump_evidence(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise EvidenceAlreadyExists(item.evidence_id)
        return item

    def add_assessment(self, item: ClaimAssessment) -> ClaimAssessment:
        if not isinstance(item, ClaimAssessment):
            raise TypeError("item must be a ClaimAssessment")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT evidence_id FROM tia_source_evidence
                 WHERE group_id=%s AND business_id=%s
                   AND subject_type=%s AND subject_id=%s AND claim_key=%s
                """,
                (
                    item.scope.group_id, item.scope.business_id,
                    item.subject_type, item.subject_id, item.claim_key,
                ),
            )
            available = {row[0] for row in cur.fetchall()}
        if not set(item.evidence_ids).issubset(available):
            raise EvidenceNotFound(
                "Assessment must reference evidence for the same business and claim"
            )
        with self._connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO tia_claim_assessments
                    (assessment_id, group_id, business_id, subject_type,
                     subject_id, claim_key, assessed_at, record_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (assessment_id) DO NOTHING
                RETURNING assessment_id
                """,
                (
                    item.assessment_id, item.scope.group_id, item.scope.business_id,
                    item.subject_type, item.subject_id, item.claim_key,
                    item.assessed_at, dump_assessment(item),
                ),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise EvidenceAlreadyExists(item.assessment_id)
        return item

    def get_evidence(self, evidence_id: str, *, business_id: str) -> EvidenceItem:
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_source_evidence
                 WHERE evidence_id=%s AND business_id=%s
                """,
                (evidence_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise EvidenceNotFound(evidence_id)
        return load_evidence(row[0])

    def list_for_subject(
        self, subject_id: str, *, business_id: str,
        subject_type: str = "counterparty", limit: int = 200,
    ) -> tuple[EvidenceItem, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (subject_id, business_id, subject_type)):
            raise ValueError("Subject, Business and subject type are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_source_evidence
                 WHERE business_id=%s AND subject_type=%s AND subject_id=%s
                 ORDER BY collected_at DESC, evidence_id
                 LIMIT %s
                """,
                (business_id, subject_type, subject_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_evidence(row[0]) for row in rows)

    def get_assessment(self, assessment_id: str, *, business_id: str) -> ClaimAssessment:
        if not isinstance(assessment_id, str) or not assessment_id.strip() or not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("Assessment and Business identifiers are required")
        with self._connection.cursor() as cur:
            cur.execute(
                "SELECT record_json FROM tia_claim_assessments WHERE assessment_id=%s AND business_id=%s",
                (assessment_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise EvidenceNotFound(assessment_id)
        return load_assessment(row[0])

    def list_assessments_for_subject(
        self, *, business_id: str, subject_type: str, subject_id: str,
        limit: int = 100,
    ) -> tuple[ClaimAssessment, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (business_id, subject_type, subject_id)):
            raise ValueError("Business and subject identifiers are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_claim_assessments
                 WHERE business_id=%s AND subject_type=%s AND subject_id=%s
                 ORDER BY assessed_at DESC, assessment_id
                 LIMIT %s
                """,
                (business_id, subject_type, subject_id, limit),
            )
            rows = cur.fetchall()
        return tuple(load_assessment(row[0]) for row in rows)

    def list_assessments(
        self, *, business_id: str, subject_type: str, subject_id: str,
        claim_key: str, limit: int = 100,
    ) -> tuple[ClaimAssessment, ...]:
        if not all(isinstance(value, str) and value.strip() for value in (business_id, subject_type, subject_id, claim_key)):
            raise ValueError("Business, subject and claim identifiers are required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute(
                """
                SELECT record_json FROM tia_claim_assessments
                 WHERE business_id=%s AND subject_type=%s AND subject_id=%s AND claim_key=%s
                 ORDER BY assessed_at DESC, assessment_id
                 LIMIT %s
                """,
                (business_id, subject_type, subject_id, claim_key, limit),
            )
            rows = cur.fetchall()
        return tuple(load_assessment(row[0]) for row in rows)
