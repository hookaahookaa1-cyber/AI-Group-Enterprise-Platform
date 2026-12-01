"""Local/reference SQLite persistence for finance control records only."""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, CrossBorderReviewStatus, validate_context_transition

from .models import (
    FinanceControlRecord, FinanceRecordType, FinanceStatus, FinanceTransitionRecord,
)


_FINANCE_CONTROL_SCHEMA_COMPONENT = "group_operating_systems.finance_control_records"
_FINANCE_CONTROL_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_finance_control_records",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_finance_control_records (
                record_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                record_type TEXT NOT NULL,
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
               AND SUM(name='record_type' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_finance_control_records')
            """,
            """
            SELECT COUNT(*)=0
            FROM group_finance_control_records
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json) IS NOT 'object' THEN 1
                WHEN json_type(record_json, '$.scope') IS NOT 'object' THEN 1
                WHEN json_type(record_json, '$.jurisdiction_context') IS NOT NULL
                     AND json_type(record_json, '$.jurisdiction_context') IS NOT 'object' THEN 1
                WHEN json_type(record_json, '$.jurisdiction_context')='object'
                     AND (
                         json_type(record_json, '$.jurisdiction_context.cross_border') IS NULL
                         OR json_type(record_json, '$.jurisdiction_context.cross_border') NOT IN ('true', 'false')
                     ) THEN 1
                WHEN json_type(record_json, '$.jurisdiction_context')='object'
                     AND json_type(record_json, '$.jurisdiction_context.country_codes') IS NOT 'array' THEN 1
                WHEN json_type(record_json, '$.jurisdiction_context')='object'
                     AND json_type(record_json, '$.jurisdiction_context.review_status') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.jurisdiction_context.evidence_refs') IS NOT NULL
                     AND json_type(record_json, '$.jurisdiction_context.evidence_refs') IS NOT 'array' THEN 1
                WHEN json_type(record_json, '$.evidence_refs') IS NOT NULL
                     AND json_type(record_json, '$.evidence_refs') IS NOT 'array' THEN 1
                WHEN json_type(record_json, '$.history') IS NOT NULL
                     AND json_type(record_json, '$.history') IS NOT 'array' THEN 1
                WHEN json_type(record_json, '$.record_id') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.record_type') IS NOT 'text' THEN 1
                WHEN json_extract(record_json, '$.record_type') NOT IN ('budget_request', 'commitment_request', 'cost_record') THEN 1
                WHEN json_type(record_json, '$.description') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.amount') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.currency') IS NOT 'text' THEN 1
                WHEN length(json_extract(record_json, '$.currency'))!=3
                     OR upper(json_extract(record_json, '$.currency'))!=json_extract(record_json, '$.currency') THEN 1
                WHEN json_type(record_json, '$.created_by') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.category') IS NOT 'text' THEN 1
                WHEN json_type(record_json, '$.status') IS NOT 'text' THEN 1
                WHEN json_extract(record_json, '$.status') NOT IN ('draft', 'pending_approval', 'approved', 'rejected', 'cancelled', 'recorded') THEN 1
                WHEN json_extract(record_json, '$.record_type')='cost_record'
                     AND json_extract(record_json, '$.status') NOT IN ('draft', 'recorded') THEN 1
                WHEN json_type(record_json, '$.version') IS NOT 'integer' THEN 1
                WHEN json_extract(record_json, '$.version') < 1 THEN 1
                WHEN json_extract(record_json, '$.record_id') IS NOT record_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.record_type') IS NOT record_type THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                WHEN version < 1 THEN 1
                WHEN EXISTS (
                    SELECT 1
                    FROM json_each(record_json, '$.history') AS transition
                    WHERE json_type(transition.value) IS NOT 'object'
                       OR json_type(transition.value, '$.record_id') IS NOT 'text'
                       OR json_type(transition.value, '$.from_status') IS NOT 'text'
                       OR json_type(transition.value, '$.to_status') IS NOT 'text'
                       OR json_type(transition.value, '$.actor_id') IS NOT 'text'
                       OR json_type(transition.value, '$.occurred_at') IS NOT 'text'
                ) THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class FinanceRepositoryError(RuntimeError):
    pass


class FinanceRecordAlreadyExists(FinanceRepositoryError):
    pass


class FinanceRecordNotFound(FinanceRepositoryError):
    pass


class FinanceConcurrencyConflict(FinanceRepositoryError):
    pass


class FinanceOwnershipChangeRejected(FinanceRepositoryError):
    pass


class SQLiteFinanceRepository:
    """Stores budgets, cost records and commitment requests; never moves money."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Preserve budget reporting and caller-owned finance UoW boundaries.
            migration_runner.verify(_FINANCE_CONTROL_SCHEMA_COMPONENT, _FINANCE_CONTROL_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_FINANCE_CONTROL_SCHEMA_COMPONENT, _FINANCE_CONTROL_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(record: FinanceControlRecord) -> str:
        data = {
            "record_id": record.record_id,
            "scope": {
                "group_id": record.scope.group_id,
                "company_id": record.scope.company_id,
                "business_id": record.scope.business_id,
            },
            "record_type": FinanceRecordType(record.record_type).value,
            "description": record.description,
            "amount": str(record.amount),
            "currency": record.currency,
            "created_by": record.created_by,
            "category": record.category,
            "status": FinanceStatus(record.status).value,
            "vendor_ref": record.vendor_ref,
            "period_start": record.period_start,
            "period_end": record.period_end,
            "approval_request_id": record.approval_request_id,
            "evidence_refs": list(record.evidence_refs),
            "created_at": record.created_at,
            "version": record.version,
            "cost_center_ref": record.cost_center_ref,
            "jurisdiction_context": {
                "cross_border": record.jurisdiction_context.cross_border,
                "country_codes": list(record.jurisdiction_context.country_codes),
                "connection_type": record.jurisdiction_context.connection_type,
                "evidence_refs": list(record.jurisdiction_context.evidence_refs),
                "review_status": record.jurisdiction_context.review_status.value,
                "reviewed_by": record.jurisdiction_context.reviewed_by,
                "determination_ref": record.jurisdiction_context.determination_ref,
                "owner_approval_ref": record.jurisdiction_context.owner_approval_ref,
            },
            "history": [
                {
                    "record_id": item.record_id,
                    "from_status": FinanceStatus(item.from_status).value,
                    "to_status": FinanceStatus(item.to_status).value,
                    "actor_id": item.actor_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                    "approval_request_id": item.approval_request_id,
                }
                for item in record.history
            ],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> FinanceControlRecord:
        data = json.loads(raw)
        scope = data["scope"]
        history = tuple(
            FinanceTransitionRecord(
                record_id=item["record_id"],
                from_status=FinanceStatus(item["from_status"]),
                to_status=FinanceStatus(item["to_status"]),
                actor_id=item["actor_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
                approval_request_id=item.get("approval_request_id"),
            )
            for item in data.get("history", [])
        )
        jc = data.get("jurisdiction_context")
        jurisdiction_context = ActivityJurisdictionContext() if jc is None else ActivityJurisdictionContext(
            cross_border=jc["cross_border"], country_codes=tuple(jc["country_codes"]),
            connection_type=jc.get("connection_type"), evidence_refs=tuple(jc.get("evidence_refs", ())),
            review_status=CrossBorderReviewStatus(jc["review_status"]), reviewed_by=jc.get("reviewed_by"),
            determination_ref=jc.get("determination_ref"), owner_approval_ref=jc.get("owner_approval_ref"),
        )
        return FinanceControlRecord(
            record_id=data["record_id"],
            scope=Scope(
                scope["group_id"],
                company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            record_type=FinanceRecordType(data["record_type"]),
            description=data["description"],
            amount=Decimal(data["amount"]),
            currency=data["currency"],
            created_by=data["created_by"],
            category=data["category"],
            status=FinanceStatus(data["status"]),
            vendor_ref=data.get("vendor_ref"),
            period_start=data.get("period_start"),
            period_end=data.get("period_end"),
            approval_request_id=data.get("approval_request_id"),
            evidence_refs=tuple(data.get("evidence_refs", [])),
            created_at=data.get("created_at", ""),
            version=data["version"],
            history=history,
            cost_center_ref=data.get("cost_center_ref"),
            jurisdiction_context=jurisdiction_context,
        )

    def create(self, record: FinanceControlRecord) -> FinanceControlRecord:
        if not isinstance(record, FinanceControlRecord):
            raise TypeError("record must be a FinanceControlRecord")
        if record.version != 1 or record.history:
            raise ValueError("New finance records must start at version 1 with empty history")
        try:
            self._connection.execute(
                """
                INSERT INTO group_finance_control_records
                    (record_id, group_id, company_id, business_id, record_type, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.record_id, record.scope.group_id, record.scope.company_id,
                    record.scope.business_id, FinanceRecordType(record.record_type).value,
                    FinanceStatus(record.status).value, record.version,
                    self._serialize(record),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise FinanceRecordAlreadyExists(record.record_id) from exc
        return record

    def get(self, record_id: str) -> FinanceControlRecord:
        row = self._connection.execute(
            "SELECT record_json FROM group_finance_control_records WHERE record_id = ?",
            (record_id,),
        ).fetchone()
        if row is None:
            raise FinanceRecordNotFound(record_id)
        return self._deserialize(row[0])

    def save(self, record: FinanceControlRecord, *, expected_version: int) -> FinanceControlRecord:
        existing = self.get(record.record_id)
        immutable = (
            existing.scope == record.scope
            and existing.record_type == record.record_type
            and existing.amount == record.amount
            and existing.currency == record.currency
            and existing.created_by == record.created_by
            and existing.category == record.category
            and existing.cost_center_ref == record.cost_center_ref
        )
        if not immutable:
            raise FinanceOwnershipChangeRejected("Finance scope and original financial terms are immutable")
        try:
            validate_context_transition(existing.jurisdiction_context, record.jurisdiction_context)
        except ValueError as exc:
            raise FinanceOwnershipChangeRejected("Finance activity jurisdiction context transition is invalid") from exc
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if record.version != expected_version + 1:
            raise ValueError("Updated finance record version must be exactly expected_version + 1")
        cursor = self._connection.execute(
            """
            UPDATE group_finance_control_records
               SET status = ?, version = ?, record_json = ?
             WHERE record_id = ? AND version = ?
            """,
            (
                FinanceStatus(record.status).value, record.version,
                self._serialize(record), record.record_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise FinanceConcurrencyConflict(record.record_id)
        return record

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[FinanceControlRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_finance_control_records
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY record_type, record_id LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)
