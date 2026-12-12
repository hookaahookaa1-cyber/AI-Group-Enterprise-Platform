"""PostgreSQL Foundation evidence, decision and policy persistence."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import EvidenceRecord, EvidenceStatus
from .governance import DecisionRecord, DecisionStatus, PolicyRecord, PolicyStatus


def _evidence_governance_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    statements = (
        """CREATE TABLE IF NOT EXISTS evidence_records (
            evidence_id TEXT PRIMARY KEY, evidence_ref TEXT NOT NULL UNIQUE,
            resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
            filename TEXT NOT NULL, declared_media_type TEXT NOT NULL,
            size_bytes BIGINT NOT NULL CHECK(size_bytes > 0),
            sha256 TEXT NOT NULL, storage_key TEXT NOT NULL UNIQUE,
            uploaded_by TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL, verified_at TEXT,
            verification_note TEXT NOT NULL,
            FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
        )""",
        """CREATE TABLE IF NOT EXISTS decisions (
            decision_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
            decision_type TEXT NOT NULL, status TEXT NOT NULL, scope_key TEXT NOT NULL,
            requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
            reviewer_id TEXT, approver_id TEXT, content TEXT NOT NULL, rationale TEXT NOT NULL,
            evidence_refs TEXT NOT NULL, linked_requirement_ids TEXT NOT NULL,
            effective_at TEXT, expires_at TEXT, review_at TEXT,
            supersedes_decision_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS policies (
            policy_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL,
            status TEXT NOT NULL, scope_key TEXT NOT NULL, owner_id TEXT NOT NULL,
            statement TEXT NOT NULL, rationale TEXT NOT NULL,
            effective_at TEXT, expires_at TEXT, review_at TEXT,
            supersedes_policy_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )""",
    )
    verification = (
        """SELECT COUNT(*)=14
            AND COUNT(*) FILTER (WHERE column_name='evidence_id' AND ordinal_position=1 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='evidence_ref' AND ordinal_position=2 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='size_bytes' AND ordinal_position=7 AND data_type='bigint' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='verified_at' AND ordinal_position=13 AND data_type='text' AND is_nullable='YES')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='evidence_records'""",
        """SELECT COUNT(*)=5
            AND COUNT(*) FILTER (WHERE contype='p')=1
            AND COUNT(*) FILTER (WHERE contype='u')=2
            AND COUNT(*) FILTER (WHERE contype='c')=1
            AND COUNT(*) FILTER (WHERE contype='f')=1
           FROM pg_constraint WHERE conrelid=to_regclass('evidence_records')""",
        """SELECT COUNT(*)=3 FROM pg_index WHERE indrelid=to_regclass('evidence_records')""",
        """SELECT COUNT(*)=19
            AND COUNT(*) FILTER (WHERE column_name='decision_id' AND ordinal_position=1 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='version' AND ordinal_position=2 AND data_type='integer' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='status' AND ordinal_position=4 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='evidence_refs' AND ordinal_position=12 AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='decisions'""",
        """SELECT COUNT(*)=1 AND COUNT(*) FILTER (WHERE contype='p')=1
           FROM pg_constraint WHERE conrelid=to_regclass('decisions')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('decisions')""",
        """SELECT COUNT(*)=14
            AND COUNT(*) FILTER (WHERE column_name='policy_id' AND ordinal_position=1 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='version' AND ordinal_position=2 AND data_type='integer' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='status' AND ordinal_position=4 AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE column_name='statement' AND ordinal_position=7 AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='policies'""",
        """SELECT COUNT(*)=1 AND COUNT(*) FILTER (WHERE contype='p')=1
           FROM pg_constraint WHERE conrelid=to_regclass('policies')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('policies')""",
        """SELECT NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid IN (to_regclass('evidence_records'),to_regclass('decisions'),to_regclass('policies'))
              AND NOT tgisinternal
        )""",
    )
    return (SchemaMigration(
        version=1,
        name="baseline_evidence_decision_and_policy_records",
        statements=statements,
        verification_queries=verification,
    ),)


class PostgreSQLFoundationEvidenceGovernanceStore:
    """Caller-owned evidence/decision/policy persistence; no content bytes are stored here."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
        runner = PostgresSchemaMigrationRunner(connection)
        migrations = _evidence_governance_migrations()
        if connection.info.transaction_status == 0:
            runner.apply("group_foundation.evidence_governance", migrations)
        else:
            runner.verify("group_foundation.evidence_governance", migrations)

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    def _insert(self, sql: str, values: tuple, identifier: str) -> None:
        try:
            self._connection.execute(sql, values)
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "23505":
                raise DuplicateRecordError(f"Foundation record already exists: {identifier}") from exc
            if state == "23503":
                raise RecordNotFoundError(f"Foundation parent record is missing: {identifier}") from exc
            if state in {"23502", "23514"}:
                raise InvalidRecordError(f"Invalid Foundation record: {identifier}") from exc
            raise

    def add_evidence_record(self, record: EvidenceRecord) -> None:
        if not isinstance(record, EvidenceRecord):
            raise TypeError("record must be an EvidenceRecord")
        self._insert(
            """INSERT INTO evidence_records
               (evidence_id,evidence_ref,resource_type,resource_id,filename,declared_media_type,
                size_bytes,sha256,storage_key,uploaded_by,status,created_at,verified_at,verification_note)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (record.evidence_id,record.evidence_ref,record.resource_type,record.resource_id,
             record.filename,record.declared_media_type,record.size_bytes,record.sha256,
             record.storage_key,record.uploaded_by,record.status.value,record.created_at,
             record.verified_at,record.verification_note),
            record.evidence_id,
        )

    def get_evidence_record(self, evidence_id: str) -> EvidenceRecord | None:
        row = self._connection.execute(
            "SELECT * FROM evidence_records WHERE evidence_id=%s", (evidence_id,)
        ).fetchone()
        if row is None:
            return None
        return EvidenceRecord(
            row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],
            row[8],row[9],EvidenceStatus(row[10]),row[11],row[12],row[13],
        )

    def update_evidence_record(self, record: EvidenceRecord) -> None:
        if not isinstance(record, EvidenceRecord):
            raise TypeError("record must be an EvidenceRecord")
        current = self.get_evidence_record(record.evidence_id)
        if current is None:
            raise RecordNotFoundError(f"Evidence record not found: {record.evidence_id}")
        immutable = (
            "evidence_id","evidence_ref","resource_type","resource_id","filename",
            "declared_media_type","size_bytes","sha256","storage_key","uploaded_by","created_at",
        )
        if any(getattr(current, field) != getattr(record, field) for field in immutable):
            raise InvalidRecordError(
                "Evidence identity, source, uploader and content digest metadata are immutable"
            )
        cursor = self._connection.execute(
            """UPDATE evidence_records SET status=%s,verified_at=%s,verification_note=%s
               WHERE evidence_id=%s""",
            (record.status.value,record.verified_at,record.verification_note,record.evidence_id),
        )
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Evidence record not found: {record.evidence_id}")

    def add_decision(self, record: DecisionRecord) -> None:
        if not isinstance(record, DecisionRecord):
            raise TypeError("record must be a DecisionRecord")
        self._insert(
            """INSERT INTO decisions
               (decision_id,version,decision_type,status,scope_key,requester_id,preparer_id,
                reviewer_id,approver_id,content,rationale,evidence_refs,linked_requirement_ids,
                effective_at,expires_at,review_at,supersedes_decision_id,created_at,updated_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (record.decision_id,record.version,record.decision_type,record.status.value,
             record.scope_key,record.requester_id,record.preparer_id,record.reviewer_id,
             record.approver_id,record.content,record.rationale,"\n".join(record.evidence_refs),
             "\n".join(record.linked_requirement_ids),record.effective_at,record.expires_at,
             record.review_at,record.supersedes_decision_id,record.created_at,record.updated_at),
            record.decision_id,
        )

    def get_decision(self, decision_id: str) -> DecisionRecord | None:
        row = self._connection.execute("SELECT * FROM decisions WHERE decision_id=%s",(decision_id,)).fetchone()
        if row is None:
            return None
        return DecisionRecord(
            row[0],row[1],row[2],DecisionStatus(row[3]),row[4],row[5],row[6],row[9],row[10],
            reviewer_id=row[7],approver_id=row[8],
            evidence_refs=tuple(x for x in row[11].split("\n") if x),
            linked_requirement_ids=tuple(x for x in row[12].split("\n") if x),
            effective_at=row[13],expires_at=row[14],review_at=row[15],
            supersedes_decision_id=row[16],created_at=row[17],updated_at=row[18],
        )

    def update_decision(self, record: DecisionRecord) -> None:
        cursor = self._connection.execute(
            """UPDATE decisions SET status=%s,reviewer_id=%s,approver_id=%s,rationale=%s,updated_at=%s
               WHERE decision_id=%s""",
            (record.status.value,record.reviewer_id,record.approver_id,record.rationale,
             record.updated_at,record.decision_id),
        )
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Decision not found: {record.decision_id}")

    def add_policy(self, record: PolicyRecord) -> None:
        if not isinstance(record, PolicyRecord):
            raise TypeError("record must be a PolicyRecord")
        self._insert(
            """INSERT INTO policies
               (policy_id,version,title,status,scope_key,owner_id,statement,rationale,
                effective_at,expires_at,review_at,supersedes_policy_id,created_at,updated_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (record.policy_id,record.version,record.title,record.status.value,record.scope_key,
             record.owner_id,record.statement,record.rationale,record.effective_at,record.expires_at,
             record.review_at,record.supersedes_policy_id,record.created_at,record.updated_at),
            record.policy_id,
        )

    def get_policy(self, policy_id: str) -> PolicyRecord | None:
        row = self._connection.execute("SELECT * FROM policies WHERE policy_id=%s",(policy_id,)).fetchone()
        if row is None:
            return None
        return PolicyRecord(
            row[0],row[1],row[2],PolicyStatus(row[3]),row[4],row[5],row[6],row[7],
            effective_at=row[8],expires_at=row[9],review_at=row[10],
            supersedes_policy_id=row[11],created_at=row[12],updated_at=row[13],
        )

    def update_policy(self, record: PolicyRecord) -> None:
        cursor = self._connection.execute(
            "UPDATE policies SET status=%s,rationale=%s,updated_at=%s WHERE policy_id=%s",
            (record.status.value,record.rationale,record.updated_at,record.policy_id),
        )
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Policy not found: {record.policy_id}")


    def list_evidence_records(
        self, *, resource_type: str | None = None, resource_id: str | None = None,
    ) -> tuple[EvidenceRecord, ...]:
        clauses = []
        values = []
        if resource_type is not None:
            clauses.append("resource_type=%s")
            values.append(resource_type)
        if resource_id is not None:
            clauses.append("resource_id=%s")
            values.append(resource_id)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = self._connection.execute(
            """SELECT evidence_id,evidence_ref,resource_type,resource_id,filename,
                      declared_media_type,size_bytes,sha256,storage_key,uploaded_by,
                      status,created_at,verified_at,verification_note
               FROM evidence_records""" + where + " ORDER BY evidence_id",
            tuple(values),
        ).fetchall()
        return tuple(EvidenceRecord(
            row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],
            row[8],row[9],EvidenceStatus(row[10]),row[11],row[12],row[13],
        ) for row in rows)
