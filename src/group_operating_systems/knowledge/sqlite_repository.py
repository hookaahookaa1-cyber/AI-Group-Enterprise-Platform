"""Local/reference SQLite persistence for knowledge metadata only."""

from __future__ import annotations

import json
import sqlite3

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope

from .models import (
    KnowledgeRecord, KnowledgeStatus, KnowledgeTransitionRecord, KnowledgeClassification,
)


_KNOWLEDGE_SCHEMA_COMPONENT = "group_operating_systems.knowledge"
_KNOWLEDGE_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_knowledge_records",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_knowledge_records (
                record_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=8
               AND SUM(name='record_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='category' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_knowledge_records')
            """,
            """
            SELECT COUNT(*)=0
            FROM group_knowledge_records
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_type(record_json, '$.scope')!='object' THEN 1
                WHEN json_type(record_json, '$.title')!='text' OR length(trim(json_extract(record_json, '$.title')))=0 THEN 1
                WHEN json_type(record_json, '$.owner_id')!='text' OR length(trim(json_extract(record_json, '$.owner_id')))=0 THEN 1
                WHEN status NOT IN ('draft', 'reviewed', 'published', 'superseded', 'archived') THEN 1
                WHEN json_type(record_json, '$.classification') IS NOT NULL
                     AND json_extract(record_json, '$.classification') NOT IN ('public', 'internal', 'confidential', 'restricted') THEN 1
                WHEN json_type(record_json, '$.source_refs') IS NOT NULL AND json_type(record_json, '$.source_refs')!='array' THEN 1
                WHEN json_type(record_json, '$.evidence_refs') IS NOT NULL AND json_type(record_json, '$.evidence_refs')!='array' THEN 1
                WHEN json_type(record_json, '$.tags') IS NOT NULL AND json_type(record_json, '$.tags')!='array' THEN 1
                WHEN json_type(record_json, '$.audience_refs') IS NOT NULL AND json_type(record_json, '$.audience_refs')!='array' THEN 1
                WHEN json_type(record_json, '$.document_refs') IS NOT NULL AND json_type(record_json, '$.document_refs')!='array' THEN 1
                WHEN json_type(record_json, '$.history') IS NOT NULL AND json_type(record_json, '$.history')!='array' THEN 1
                WHEN json_extract(record_json, '$.record_id') IS NOT record_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.category') IS NOT category THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class KnowledgeRepositoryError(RuntimeError):
    pass


class KnowledgeAlreadyExists(KnowledgeRepositoryError):
    pass


class KnowledgeNotFound(KnowledgeRepositoryError):
    pass


class KnowledgeConcurrencyConflict(KnowledgeRepositoryError):
    pass


class KnowledgeOwnershipChangeRejected(KnowledgeRepositoryError):
    pass


class SQLiteKnowledgeRepository:
    """Stores metadata and references only; it does not store document bytes."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Knowledge metadata schema is composed before caller-owned write UoWs.
            migration_runner.verify(_KNOWLEDGE_SCHEMA_COMPONENT, _KNOWLEDGE_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_KNOWLEDGE_SCHEMA_COMPONENT, _KNOWLEDGE_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(record: KnowledgeRecord) -> str:
        data = {
            "record_id": record.record_id,
            "scope": {
                "group_id": record.scope.group_id,
                "company_id": record.scope.company_id,
                "business_id": record.scope.business_id,
            },
            "title": record.title,
            "category": record.category,
            "owner_id": record.owner_id,
            "summary": record.summary,
            "source_refs": list(record.source_refs),
            "evidence_refs": list(record.evidence_refs),
            "tags": list(record.tags),
            "status": KnowledgeStatus(record.status).value,
            "version": record.version,
            "created_at": record.created_at,
            "reviewed_by": record.reviewed_by,
            "reviewed_at": record.reviewed_at,
            "replacement_record_id": record.replacement_record_id,
            "classification": KnowledgeClassification(record.classification).value,
            "audience_refs": list(record.audience_refs),
            "document_refs": list(record.document_refs),
            "retention_until": record.retention_until,
            "approval_ref": record.approval_ref,
            "published_at": record.published_at,
            "history": [
                {
                    "record_id": item.record_id,
                    "from_status": KnowledgeStatus(item.from_status).value,
                    "to_status": KnowledgeStatus(item.to_status).value,
                    "actor_id": item.actor_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                    "evidence_refs": list(item.evidence_refs),
                }
                for item in record.history
            ],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> KnowledgeRecord:
        data = json.loads(raw)
        scope = data["scope"]
        history = tuple(
            KnowledgeTransitionRecord(
                record_id=item["record_id"],
                from_status=KnowledgeStatus(item["from_status"]),
                to_status=KnowledgeStatus(item["to_status"]),
                actor_id=item["actor_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
                evidence_refs=tuple(item.get("evidence_refs", [])),
            )
            for item in data.get("history", [])
        )
        return KnowledgeRecord(
            record_id=data["record_id"],
            scope=Scope(
                scope["group_id"],
                company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            title=data["title"],
            category=data["category"],
            owner_id=data["owner_id"],
            summary=data.get("summary", ""),
            source_refs=tuple(data.get("source_refs", [])),
            evidence_refs=tuple(data.get("evidence_refs", [])),
            tags=tuple(data.get("tags", [])),
            status=KnowledgeStatus(data["status"]),
            version=data["version"],
            created_at=data.get("created_at", ""),
            reviewed_by=data.get("reviewed_by"),
            reviewed_at=data.get("reviewed_at"),
            replacement_record_id=data.get("replacement_record_id"),
            classification=KnowledgeClassification(data.get("classification","internal")),
            audience_refs=tuple(data.get("audience_refs",[])),
            document_refs=tuple(data.get("document_refs",[])),
            retention_until=data.get("retention_until"),
            approval_ref=data.get("approval_ref"),
            published_at=data.get("published_at"),
            history=history,
        )

    def create(self, record: KnowledgeRecord) -> KnowledgeRecord:
        if not isinstance(record, KnowledgeRecord):
            raise TypeError("record must be a KnowledgeRecord")
        if record.version != 1 or record.history:
            raise ValueError("New knowledge records must start at version 1 with empty history")
        try:
            self._connection.execute(
                """
                INSERT INTO group_knowledge_records
                    (record_id, group_id, company_id, business_id, category, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.record_id, record.scope.group_id, record.scope.company_id,
                    record.scope.business_id, record.category,
                    KnowledgeStatus(record.status).value, record.version,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise KnowledgeAlreadyExists(record.record_id) from exc
        return record

    def get(self, record_id: str) -> KnowledgeRecord:
        row = self._connection.execute(
            "SELECT record_json FROM group_knowledge_records WHERE record_id = ?",
            (record_id,),
        ).fetchone()
        if row is None:
            raise KnowledgeNotFound(record_id)
        return self._deserialize(row[0])

    def save(self, record: KnowledgeRecord, *, expected_version: int) -> KnowledgeRecord:
        existing = self.get(record.record_id)
        immutable=("scope","owner_id","title","category","summary","source_refs","evidence_refs",
            "tags","classification","audience_refs","document_refs","retention_until","created_at")
        if any(getattr(existing,name)!=getattr(record,name) for name in immutable):
            raise KnowledgeOwnershipChangeRejected("Knowledge scope, owner, content, source and classification are immutable; create a new record for revisions")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if record.version != expected_version + 1:
            raise ValueError("Updated knowledge version must be exactly expected_version + 1")
        cursor = self._connection.execute(
            """
            UPDATE group_knowledge_records
               SET status = ?, version = ?, record_json = ?
             WHERE record_id = ? AND version = ?
            """,
            (
                KnowledgeStatus(record.status).value, record.version,
                self._serialize(record), record.record_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise KnowledgeConcurrencyConflict(record.record_id)
        return record

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[KnowledgeRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_knowledge_records
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY category, record_id LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)
