"""Local/reference SQLite adapter for Group meeting records."""

from __future__ import annotations

import json
import sqlite3

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope

from .models import MeetingRecord, MeetingStatus, MeetingTransitionRecord


_MEETING_SCHEMA_COMPONENT = "group_operating_systems.meetings"
_MEETING_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_group_meeting_records",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS group_meeting_records (
                meeting_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NULL,
                scheduled_at TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=8
               AND SUM(name='meeting_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='scheduled_at' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='status' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='version' AND type='INTEGER' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('group_meeting_records')
            """,
            """
            SELECT COUNT(*)=0
            FROM group_meeting_records
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_type(record_json, '$.scope')!='object' THEN 1
                WHEN json_extract(record_json, '$.meeting_id') IS NOT meeting_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.scheduled_at') IS NOT scheduled_at THEN 1
                WHEN json_extract(record_json, '$.status') IS NOT status THEN 1
                WHEN json_extract(record_json, '$.version') IS NOT version THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)


class MeetingRepositoryError(RuntimeError):
    pass


class MeetingAlreadyExists(MeetingRepositoryError):
    pass


class MeetingNotFound(MeetingRepositoryError):
    pass


class MeetingConcurrencyConflict(MeetingRepositoryError):
    pass


class MeetingScopeChangeRejected(MeetingRepositoryError):
    pass


class SQLiteMeetingRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Existing meeting schema may only be checked inside a caller-owned UoW.
            migration_runner.verify(_MEETING_SCHEMA_COMPONENT, _MEETING_SCHEMA_MIGRATIONS)
        else:
            migration_runner.apply(_MEETING_SCHEMA_COMPONENT, _MEETING_SCHEMA_MIGRATIONS)

    @staticmethod
    def _serialize(meeting: MeetingRecord) -> str:
        data = {
            "meeting_id": meeting.meeting_id,
            "scope": {
                "group_id": meeting.scope.group_id,
                "company_id": meeting.scope.company_id,
                "business_id": meeting.scope.business_id,
            },
            "title": meeting.title,
            "organizer_id": meeting.organizer_id,
            "scheduled_at": meeting.scheduled_at,
            "participants": list(meeting.participants),
            "agenda": list(meeting.agenda),
            "status": MeetingStatus(meeting.status).value,
            "started_at": meeting.started_at,
            "completed_at": meeting.completed_at,
            "minutes": meeting.minutes,
            "task_refs": list(meeting.task_refs),
            "decision_refs": list(meeting.decision_refs),
            "version": meeting.version,
            "history": [
                {
                    "meeting_id": item.meeting_id,
                    "from_status": MeetingStatus(item.from_status).value,
                    "to_status": MeetingStatus(item.to_status).value,
                    "actor_id": item.actor_id,
                    "occurred_at": item.occurred_at,
                    "reason": item.reason,
                }
                for item in meeting.history
            ],
        }
        return json.dumps(data, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _deserialize(raw: str) -> MeetingRecord:
        data = json.loads(raw)
        scope = data["scope"]
        history = tuple(
            MeetingTransitionRecord(
                meeting_id=item["meeting_id"],
                from_status=MeetingStatus(item["from_status"]),
                to_status=MeetingStatus(item["to_status"]),
                actor_id=item["actor_id"],
                occurred_at=item["occurred_at"],
                reason=item.get("reason", ""),
            )
            for item in data.get("history", [])
        )
        return MeetingRecord(
            meeting_id=data["meeting_id"],
            scope=Scope(
                scope["group_id"],
                company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            title=data["title"],
            organizer_id=data["organizer_id"],
            scheduled_at=data["scheduled_at"],
            participants=tuple(data.get("participants", [])),
            agenda=tuple(data.get("agenda", [])),
            status=MeetingStatus(data["status"]),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            minutes=data.get("minutes", ""),
            task_refs=tuple(data.get("task_refs", [])),
            decision_refs=tuple(data.get("decision_refs", [])),
            version=data["version"],
            history=history,
        )

    def create(self, meeting: MeetingRecord) -> MeetingRecord:
        if not isinstance(meeting, MeetingRecord):
            raise TypeError("meeting must be a MeetingRecord")
        if meeting.version != 1 or meeting.history:
            raise ValueError("New meetings must start at version 1 with empty history")
        try:
            self._connection.execute(
                """
                INSERT INTO group_meeting_records
                    (meeting_id, group_id, company_id, business_id, scheduled_at, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    meeting.meeting_id, meeting.scope.group_id, meeting.scope.company_id,
                    meeting.scope.business_id, meeting.scheduled_at,
                    MeetingStatus(meeting.status).value, meeting.version, self._serialize(meeting),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise MeetingAlreadyExists(meeting.meeting_id) from exc
        return meeting

    def get(self, meeting_id: str) -> MeetingRecord:
        row = self._connection.execute(
            "SELECT record_json FROM group_meeting_records WHERE meeting_id = ?",
            (meeting_id,),
        ).fetchone()
        if row is None:
            raise MeetingNotFound(meeting_id)
        return self._deserialize(row[0])

    def save(self, meeting: MeetingRecord, *, expected_version: int) -> MeetingRecord:
        existing = self.get(meeting.meeting_id)
        if existing.scope != meeting.scope or existing.organizer_id != meeting.organizer_id:
            raise MeetingScopeChangeRejected("Meeting scope and organizer are immutable")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if meeting.version != expected_version + 1:
            raise ValueError("Updated meeting version must be exactly expected_version + 1")
        cursor = self._connection.execute(
            """
            UPDATE group_meeting_records
               SET status = ?, version = ?, record_json = ?
             WHERE meeting_id = ? AND version = ?
            """,
            (
                MeetingStatus(meeting.status).value, meeting.version,
                self._serialize(meeting), meeting.meeting_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise MeetingConcurrencyConflict(meeting.meeting_id)
        return meeting

    def list_for_scope(self, scope: Scope, *, limit: int = 100) -> tuple[MeetingRecord, ...]:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM group_meeting_records
             WHERE group_id = ? AND company_id IS ? AND business_id IS ?
             ORDER BY scheduled_at, meeting_id LIMIT ?
            """,
            (scope.group_id, scope.company_id, scope.business_id, limit),
        ).fetchall()
        return tuple(self._deserialize(row[0]) for row in rows)
