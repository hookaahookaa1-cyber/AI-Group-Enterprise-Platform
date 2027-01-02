"""Minimal payload-free durable ledger for TIA Research Desk run coverage."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
from typing import Any

from group_foundation.models import Scope
from ai_group_platform.schema_migrations import SchemaMigration


class TIAResearchRunCoverageError(RuntimeError):
    """Bounded run-coverage persistence failure."""


class TIAResearchRunCoverageConflict(TIAResearchRunCoverageError):
    """One idempotency identity was reused for different run metadata."""


class TIAResearchRunCoverageNotFound(TIAResearchRunCoverageError):
    """A run is not visible in the requested Business scope."""


@dataclass(frozen=True, slots=True)
class TIAResearchProviderAttempt:
    provider_id: str
    provider_version: str
    service_id: str
    usage_reservation_id: str | None
    attempted_query_ids: tuple[str, ...]
    completed_query_ids: tuple[str, ...]
    incomplete_query_ids: tuple[str, ...]
    not_started_query_ids: tuple[str, ...]
    retryable_query_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("attempted_query_ids", "completed_query_ids", "incomplete_query_ids", "not_started_query_ids", "retryable_query_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{name} must be a tuple of non-empty query IDs")
            if len(values) != len(set(values)):
                raise ValueError(f"{name} must not contain duplicate query IDs")
        if not set(self.retryable_query_ids) <= set(self.incomplete_query_ids):
            raise ValueError("retryable query IDs must be a subset of incomplete query IDs")


@dataclass(frozen=True, slots=True)
class TIAResearchRunAttemptEvent:
    """Append-only, payload-free lifecycle event for one provider attempt."""

    event_id: str
    run_id: str
    scope: Scope
    request_id: str
    request_version: int
    plan_digest: str
    payload_digest: str
    idempotency_key_sha256: str
    planned_query_ids: tuple[str, ...]
    event_type: str
    provider_id: str
    provider_version: str
    service_id: str
    occurred_at: str
    reason_code: str | None = None
    prior_run_id: str | None = None
    usage_reservation_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "event_id", "run_id", "request_id", "plan_digest", "payload_digest",
            "idempotency_key_sha256", "event_type", "provider_id",
            "provider_version", "service_id", "occurred_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.planned_query_ids, tuple) or any(
            not isinstance(value, str) or not value.strip() for value in self.planned_query_ids
        ):
            raise ValueError("planned_query_ids must be a tuple of non-empty query IDs")
        if len(self.planned_query_ids) != len(set(self.planned_query_ids)):
            raise ValueError("planned_query_ids must not contain duplicates")
        if self.event_type not in {"STARTED", "FINALIZED", "UNKNOWN", "NOT_STARTED"}:
            raise ValueError("event_type must be STARTED, FINALIZED, UNKNOWN or NOT_STARTED")
        if self.usage_reservation_id is not None and (
            not isinstance(self.usage_reservation_id, str) or not self.usage_reservation_id.strip()
        ):
            raise ValueError("usage_reservation_id must be non-empty text when supplied")
        if self.reason_code is not None and (
            not isinstance(self.reason_code, str) or not self.reason_code.strip()
            or len(self.reason_code) > 128
        ):
            raise ValueError("reason_code must be a bounded non-empty code")
        if self.prior_run_id is not None and (
            not isinstance(self.prior_run_id, str) or not self.prior_run_id.strip()
            or self.prior_run_id == self.run_id
        ):
            raise ValueError("prior_run_id must be a non-empty parent run distinct from run_id")
        if not isinstance(self.scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")


@dataclass(frozen=True, slots=True)
class TIAResearchRunCoverage:
    run_id: str
    scope: Scope
    request_id: str
    request_version: int
    plan_digest: str
    payload_digest: str
    idempotency_key_sha256: str
    planned_query_ids: tuple[str, ...]
    attempted_query_ids: tuple[str, ...]
    completed_query_ids: tuple[str, ...]
    incomplete_query_ids: tuple[str, ...]
    not_started_query_ids: tuple[str, ...]
    provider_attempts: tuple[TIAResearchProviderAttempt, ...]
    run_status: str
    created_at: str
    prior_run_id: str | None = None
    retryable_query_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("run_id", "request_id", "plan_digest", "payload_digest",
                     "idempotency_key_sha256", "run_status", "created_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if isinstance(self.request_version, bool) or not isinstance(self.request_version, int) or self.request_version < 1:
            raise ValueError("request_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        sets = {}
        for name in ("planned_query_ids", "attempted_query_ids", "completed_query_ids",
                     "incomplete_query_ids", "not_started_query_ids", "retryable_query_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError(f"{name} must be a tuple of non-empty query IDs")
            if len(values) != len(set(values)):
                raise ValueError(f"{name} must not contain duplicate query IDs")
            sets[name] = set(values)
        planned = sets["planned_query_ids"]
        if not sets["attempted_query_ids"] <= planned or not sets["completed_query_ids"] <= planned:
            raise ValueError("attempted/completed query IDs must belong to the planned set")
        if not sets["incomplete_query_ids"] <= planned or not sets["not_started_query_ids"] <= planned:
            raise ValueError("incomplete/not-started query IDs must belong to the planned set")
        if sets["completed_query_ids"] & sets["incomplete_query_ids"]:
            raise ValueError("completed and incomplete query IDs must be disjoint")
        if not sets["retryable_query_ids"] <= sets["incomplete_query_ids"]:
            raise ValueError("retryable query IDs must be a subset of incomplete query IDs")
        if sets["attempted_query_ids"] & sets["not_started_query_ids"]:
            raise ValueError("attempted and not-started query IDs must be disjoint")
        if not isinstance(self.provider_attempts, tuple) or any(
            not isinstance(item, TIAResearchProviderAttempt) for item in self.provider_attempts
        ):
            raise TypeError("provider_attempts must contain TIAResearchProviderAttempt records")


def _attempt_event_from_payload(payload: dict[str, Any]) -> TIAResearchRunAttemptEvent:
    return TIAResearchRunAttemptEvent(
        event_id=payload["event_id"], run_id=payload["run_id"],
        scope=Scope(group_id=payload["group_id"], company_id=payload["company_id"],
                    business_id=payload["business_id"]),
        request_id=payload["request_id"], request_version=payload["request_version"],
        plan_digest=payload["plan_digest"], payload_digest=payload["payload_digest"],
        idempotency_key_sha256=payload["idempotency_key_sha256"],
        planned_query_ids=tuple(payload["planned_query_ids"]),
        event_type=payload["event_type"], provider_id=payload["provider_id"],
        provider_version=payload["provider_version"], service_id=payload["service_id"],
        occurred_at=payload["occurred_at"], reason_code=payload.get("reason_code"),
        prior_run_id=payload.get("prior_run_id"),
        usage_reservation_id=payload.get("usage_reservation_id"),
    )


def idempotency_digest(value: str) -> str:
    if not isinstance(value, str) or not value or any(not 0x21 <= ord(c) <= 0x7e for c in value):
        raise ValueError("idempotency key must be visible ASCII")
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def _to_payload(item: TIAResearchRunCoverage) -> dict[str, Any]:
    return {
        "run_id": item.run_id,
        "scope": {
            "group_id": item.scope.group_id,
            "company_id": item.scope.company_id,
            "business_id": item.scope.business_id,
        },
        "request_id": item.request_id,
        "request_version": item.request_version,
        "plan_digest": item.plan_digest,
        "payload_digest": item.payload_digest,
        "idempotency_key_sha256": item.idempotency_key_sha256,
        "planned_query_ids": list(item.planned_query_ids),
        "attempted_query_ids": list(item.attempted_query_ids),
        "completed_query_ids": list(item.completed_query_ids),
        "incomplete_query_ids": list(item.incomplete_query_ids),
        "not_started_query_ids": list(item.not_started_query_ids),
        "retryable_query_ids": list(item.retryable_query_ids),
        "provider_attempts": [{
            "provider_id": p.provider_id,
            "provider_version": p.provider_version,
            "service_id": p.service_id,
            "usage_reservation_id": p.usage_reservation_id,
            "attempted_query_ids": list(p.attempted_query_ids),
            "completed_query_ids": list(p.completed_query_ids),
            "incomplete_query_ids": list(p.incomplete_query_ids),
            "not_started_query_ids": list(p.not_started_query_ids),
            "retryable_query_ids": list(p.retryable_query_ids),
        } for p in item.provider_attempts],
        "run_status": item.run_status,
        "created_at": item.created_at,
        "prior_run_id": item.prior_run_id,
    }


def _from_payload(payload: dict[str, Any]) -> TIAResearchRunCoverage:
    scope_data = payload["scope"]
    attempts = tuple(TIAResearchProviderAttempt(
        provider_id=item["provider_id"],
        provider_version=item["provider_version"],
        service_id=item["service_id"],
        usage_reservation_id=item.get("usage_reservation_id"),
        attempted_query_ids=tuple(item["attempted_query_ids"]),
        completed_query_ids=tuple(item["completed_query_ids"]),
        incomplete_query_ids=tuple(item["incomplete_query_ids"]),
        not_started_query_ids=tuple(item["not_started_query_ids"]),
        retryable_query_ids=tuple(item.get("retryable_query_ids", ())),
    ) for item in payload["provider_attempts"])
    return TIAResearchRunCoverage(
        run_id=payload["run_id"],
        scope=Scope(scope_data["group_id"], scope_data["company_id"], scope_data["business_id"]),
        request_id=payload["request_id"],
        request_version=payload["request_version"],
        plan_digest=payload["plan_digest"],
        payload_digest=payload["payload_digest"],
        idempotency_key_sha256=payload["idempotency_key_sha256"],
        planned_query_ids=tuple(payload["planned_query_ids"]),
        attempted_query_ids=tuple(payload["attempted_query_ids"]),
        completed_query_ids=tuple(payload["completed_query_ids"]),
        incomplete_query_ids=tuple(payload["incomplete_query_ids"]),
        not_started_query_ids=tuple(payload["not_started_query_ids"]),
        provider_attempts=attempts,
        run_status=payload["run_status"],
        created_at=payload["created_at"],
        prior_run_id=payload.get("prior_run_id"),
        retryable_query_ids=tuple(payload.get("retryable_query_ids", ())),
    )


def _same_idempotent_run(existing: TIAResearchRunCoverage, candidate: TIAResearchRunCoverage) -> bool:
    left, right = _to_payload(existing), _to_payload(candidate)
    for payload in (left, right):
        payload.pop("run_id", None)
        payload.pop("created_at", None)
    return left == right


class SQLiteTIAResearchRunCoverageRepository:
    """SQLite reference adapter for deterministic tests; caller owns transactions."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS tia_research_run_coverage (
                run_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL,
                idempotency_key_sha256 TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                record_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE (business_id, request_id, idempotency_key_sha256)
            )
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_research_run_coverage_request
            ON tia_research_run_coverage (business_id, request_id, created_at DESC, run_id)
        """)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS tia_research_run_attempt_events (
                event_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                run_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL,
                event_type TEXT NOT NULL CHECK (event_type IN ('STARTED', 'FINALIZED', 'UNKNOWN', 'NOT_STARTED')),
                provider_id TEXT NOT NULL,
                provider_version TEXT NOT NULL,
                service_id TEXT NOT NULL,
                record_json TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            )
        """)
        # Add the definitive pre-invocation terminal state to existing SQLite stores.
        # Rebuild only when the old CHECK constraint is present; preserve all immutable rows.
        schema_row = self._connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='tia_research_run_attempt_events'"
        ).fetchone()
        if schema_row is not None and "'NOT_STARTED'" not in (schema_row[0] or ""):
            self._connection.execute("DROP TRIGGER IF EXISTS trg_tia_research_run_attempt_events_no_update")
            self._connection.execute("DROP TRIGGER IF EXISTS trg_tia_research_run_attempt_events_no_delete")
            self._connection.execute(
                "ALTER TABLE tia_research_run_attempt_events RENAME TO tia_research_run_attempt_events_legacy"
            )
            self._connection.execute("""
                CREATE TABLE tia_research_run_attempt_events (
                    event_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    run_id TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    business_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    request_version INTEGER NOT NULL,
                    event_type TEXT NOT NULL CHECK (event_type IN ('STARTED', 'FINALIZED', 'UNKNOWN', 'NOT_STARTED')),
                    provider_id TEXT NOT NULL,
                    provider_version TEXT NOT NULL,
                    service_id TEXT NOT NULL,
                    record_json TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                )
            """)
            self._connection.execute("""
                INSERT INTO tia_research_run_attempt_events
                    (event_sequence, event_id, run_id, group_id, company_id, business_id,
                     request_id, request_version, event_type, provider_id, provider_version,
                     service_id, record_json, occurred_at)
                SELECT event_sequence, event_id, run_id, group_id, company_id, business_id,
                       request_id, request_version, event_type, provider_id, provider_version,
                       service_id, record_json, occurred_at
                  FROM tia_research_run_attempt_events_legacy
            """)
            self._connection.execute("DROP TABLE tia_research_run_attempt_events_legacy")
        # A deterministic retry run may claim STARTED only once. This is the
        # database-level single-flight guard across independent TIAApplication instances.
        self._connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS ux_tia_research_run_attempt_started_once
            ON tia_research_run_attempt_events (run_id, provider_id, service_id)
            WHERE event_type = 'STARTED'
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_research_run_attempt_events_scope
            ON tia_research_run_attempt_events (business_id, run_id, event_sequence)
        """)
        self._connection.execute("""
            CREATE INDEX IF NOT EXISTS ix_tia_research_run_attempt_events_request
            ON tia_research_run_attempt_events (business_id, request_id, event_sequence)
        """)
        self._connection.execute("""
            CREATE TRIGGER IF NOT EXISTS trg_tia_research_run_attempt_events_no_update
            BEFORE UPDATE ON tia_research_run_attempt_events
            BEGIN
                SELECT RAISE(ABORT, 'TIA research run attempt events are append-only');
            END
        """)
        self._connection.execute("""
            CREATE TRIGGER IF NOT EXISTS trg_tia_research_run_attempt_events_no_delete
            BEFORE DELETE ON tia_research_run_attempt_events
            BEGIN
                SELECT RAISE(ABORT, 'TIA research run attempt events are append-only');
            END
        """)

    @property
    def connection(self):
        return self._connection

    def append_attempt_event(self, item: TIAResearchRunAttemptEvent) -> TIAResearchRunAttemptEvent:
        if not isinstance(item, TIAResearchRunAttemptEvent):
            raise TypeError("item must be a TIAResearchRunAttemptEvent")
        payload = json.dumps({
            "event_id": item.event_id, "run_id": item.run_id,
            "group_id": item.scope.group_id, "company_id": item.scope.company_id,
            "business_id": item.scope.business_id, "request_id": item.request_id,
            "request_version": item.request_version, "plan_digest": item.plan_digest,
            "payload_digest": item.payload_digest,
            "idempotency_key_sha256": item.idempotency_key_sha256,
            "planned_query_ids": list(item.planned_query_ids),
            "event_type": item.event_type, "provider_id": item.provider_id,
            "provider_version": item.provider_version, "service_id": item.service_id,
            "occurred_at": item.occurred_at, "reason_code": item.reason_code,
            "prior_run_id": item.prior_run_id,
            "usage_reservation_id": item.usage_reservation_id,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self._connection.execute("""
            INSERT INTO tia_research_run_attempt_events
                (event_id, run_id, group_id, company_id, business_id, request_id,
                 request_version, event_type, provider_id, provider_version,
                 service_id, record_json, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (item.event_id, item.run_id, item.scope.group_id, item.scope.company_id,
              item.scope.business_id, item.request_id, item.request_version,
              item.event_type, item.provider_id, item.provider_version,
              item.service_id, payload, item.occurred_at))
        return item

    def list_attempt_events_for_business(
        self, run_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[TIAResearchRunAttemptEvent, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        rows = self._connection.execute("""
            SELECT record_json FROM tia_research_run_attempt_events
            WHERE run_id=? AND business_id=? ORDER BY event_sequence LIMIT ?
        """, (run_id, business_id, limit)).fetchall()
        return tuple(_attempt_event_from_payload(json.loads(row[0])) for row in rows)

    def list_attempt_events_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[TIAResearchRunAttemptEvent, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        rows = self._connection.execute("""
            SELECT record_json FROM tia_research_run_attempt_events
            WHERE request_id=? AND business_id=? ORDER BY event_sequence DESC LIMIT ?
        """, (request_id, business_id, limit)).fetchall()
        return tuple(_attempt_event_from_payload(json.loads(row[0])) for row in reversed(rows))

    def add(self, item: TIAResearchRunCoverage) -> TIAResearchRunCoverage:
        if not isinstance(item, TIAResearchRunCoverage):
            raise TypeError("item must be a TIAResearchRunCoverage")
        payload = json.dumps(_to_payload(item), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        cursor = self._connection.execute("""
            INSERT INTO tia_research_run_coverage
                (run_id, group_id, company_id, business_id, request_id, request_version,
                 idempotency_key_sha256, payload_digest, record_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (business_id, request_id, idempotency_key_sha256) DO NOTHING
        """, (item.run_id, item.scope.group_id, item.scope.company_id, item.scope.business_id,
              item.request_id, item.request_version, item.idempotency_key_sha256,
              item.payload_digest, payload, item.created_at))
        if cursor.rowcount == 1:
            return item
        existing = self.get_by_idempotency(
            request_id=item.request_id, business_id=item.scope.business_id,
            idempotency_key_sha256=item.idempotency_key_sha256,
        )
        if not _same_idempotent_run(existing, item):
            raise TIAResearchRunCoverageConflict("Research run idempotency key is bound to different metadata")
        return existing

    def get_for_business(self, run_id: str, *, business_id: str) -> TIAResearchRunCoverage:
        row = self._connection.execute(
            "SELECT record_json FROM tia_research_run_coverage WHERE run_id=? AND business_id=?",
            (run_id, business_id),
        ).fetchone()
        if row is None:
            raise TIAResearchRunCoverageNotFound(run_id)
        return _from_payload(json.loads(row[0]))

    def list_for_business(self, request_id: str, *, business_id: str, limit: int = 50) -> tuple[TIAResearchRunCoverage, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        rows = self._connection.execute(
            """SELECT record_json FROM tia_research_run_coverage
               WHERE request_id=? AND business_id=?
               ORDER BY created_at DESC, run_id DESC LIMIT ?""",
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(_from_payload(json.loads(row[0])) for row in rows)

    def get_by_idempotency(self, *, request_id: str, business_id: str,
                           idempotency_key_sha256: str) -> TIAResearchRunCoverage:
        row = self._connection.execute(
            """SELECT record_json FROM tia_research_run_coverage
               WHERE request_id=? AND business_id=? AND idempotency_key_sha256=?""",
            (request_id, business_id, idempotency_key_sha256),
        ).fetchone()
        if row is None:
            raise TIAResearchRunCoverageNotFound(request_id)
        return _from_payload(json.loads(row[0]))


TIA_RESEARCH_RUN_COVERAGE_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_research_run_coverage",
        statements=(
            """CREATE TABLE tia_research_run_coverage (
                run_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL CHECK (request_version > 0),
                idempotency_key_sha256 TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                record_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                CONSTRAINT tia_research_run_coverage_idempotency_key
                    UNIQUE (business_id, request_id, idempotency_key_sha256)
            )""",
            """CREATE INDEX ix_tia_research_run_coverage_request
                ON tia_research_run_coverage (business_id, request_id, created_at DESC, run_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 10 FROM information_schema.columns
               WHERE table_schema=current_schema() AND table_name='tia_research_run_coverage'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
               AND indexname='ix_tia_research_run_coverage_request'""",
        ),
    ),
    SchemaMigration(
        version=2,
        name="create_tia_research_run_attempt_events",
        statements=(
            """CREATE TABLE tia_research_run_attempt_events (
                event_sequence BIGSERIAL PRIMARY KEY,
                event_id TEXT NOT NULL UNIQUE,
                run_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                request_version INTEGER NOT NULL CHECK (request_version > 0),
                event_type TEXT NOT NULL CHECK (event_type IN ('STARTED', 'FINALIZED', 'UNKNOWN')),
                provider_id TEXT NOT NULL,
                provider_version TEXT NOT NULL,
                service_id TEXT NOT NULL,
                record_json TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_research_run_attempt_events_scope
                ON tia_research_run_attempt_events (business_id, run_id, event_sequence)""",
            """CREATE OR REPLACE FUNCTION tia_research_run_attempt_events_reject_mutation()
                RETURNS trigger LANGUAGE plpgsql
                AS 'BEGIN RAISE EXCEPTION ''TIA research run attempt events are append-only''; END;'""",
            """CREATE TRIGGER trg_tia_research_run_attempt_events_no_mutation
                BEFORE UPDATE OR DELETE ON tia_research_run_attempt_events
                FOR EACH ROW EXECUTE FUNCTION tia_research_run_attempt_events_reject_mutation()""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 14 FROM information_schema.columns
               WHERE table_schema=current_schema() AND table_name='tia_research_run_attempt_events'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
               AND indexname='ix_tia_research_run_attempt_events_scope'""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
               WHERE tgname='trg_tia_research_run_attempt_events_no_mutation'
                 AND tgrelid=to_regclass(current_schema() || '.tia_research_run_attempt_events')
                 AND NOT tgisinternal""",
        ),
    ),
    SchemaMigration(
        version=3,
        name="index_tia_research_run_attempt_events_by_request",
        statements=(
            """CREATE INDEX ix_tia_research_run_attempt_events_request
                ON tia_research_run_attempt_events (business_id, request_id, event_sequence)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
               AND indexname='ix_tia_research_run_attempt_events_request'""",
        ),
    ),
    SchemaMigration(
        version=4,
        name="allow_definitive_not_started_research_attempt_events",
        statements=(
            "ALTER TABLE tia_research_run_attempt_events DROP CONSTRAINT tia_research_run_attempt_events_event_type_check",
            """ALTER TABLE tia_research_run_attempt_events
                ADD CONSTRAINT tia_research_run_attempt_events_event_type_check
                CHECK (event_type IN ('STARTED', 'FINALIZED', 'UNKNOWN', 'NOT_STARTED'))""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 1 FROM information_schema.check_constraints
               WHERE constraint_schema=current_schema()
                 AND constraint_name='tia_research_run_attempt_events_event_type_check'
                 AND check_clause LIKE '%NOT_STARTED%'""",
        ),
    ),
    SchemaMigration(
        version=5,
        name="enforce_single_started_event_per_research_attempt",
        statements=(
            """CREATE UNIQUE INDEX ux_tia_research_run_attempt_started_once
                ON tia_research_run_attempt_events (run_id, provider_id, service_id)
                WHERE event_type = 'STARTED'""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 1 FROM pg_indexes
               WHERE schemaname=current_schema()
                 AND indexname='ux_tia_research_run_attempt_started_once'
                 AND indexdef LIKE '%UNIQUE%'
                 AND indexdef LIKE '%event_type%'
                 AND indexdef LIKE '%STARTED%'""",
        ),
    ),
)


class PostgreSQLTIAResearchRunCoverageRepository:
    """Caller-managed PostgreSQL adapter; exact Business lookup and no transaction ownership."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def append_attempt_event(self, item: TIAResearchRunAttemptEvent) -> TIAResearchRunAttemptEvent:
        if not isinstance(item, TIAResearchRunAttemptEvent):
            raise TypeError("item must be a TIAResearchRunAttemptEvent")
        payload = json.dumps({
            "event_id": item.event_id, "run_id": item.run_id,
            "group_id": item.scope.group_id, "company_id": item.scope.company_id,
            "business_id": item.scope.business_id, "request_id": item.request_id,
            "request_version": item.request_version, "plan_digest": item.plan_digest,
            "payload_digest": item.payload_digest,
            "idempotency_key_sha256": item.idempotency_key_sha256,
            "planned_query_ids": list(item.planned_query_ids),
            "event_type": item.event_type, "provider_id": item.provider_id,
            "provider_version": item.provider_version, "service_id": item.service_id,
            "occurred_at": item.occurred_at, "reason_code": item.reason_code,
            "prior_run_id": item.prior_run_id,
            "usage_reservation_id": item.usage_reservation_id,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with self._connection.cursor() as cur:
            cur.execute("""
                INSERT INTO tia_research_run_attempt_events
                    (event_id, run_id, group_id, company_id, business_id, request_id,
                     request_version, event_type, provider_id, provider_version,
                     service_id, record_json, occurred_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (item.event_id, item.run_id, item.scope.group_id, item.scope.company_id,
                  item.scope.business_id, item.request_id, item.request_version,
                  item.event_type, item.provider_id, item.provider_version,
                  item.service_id, payload, item.occurred_at))
        return item

    def list_attempt_events_for_business(
        self, run_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[TIAResearchRunAttemptEvent, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self._connection.cursor() as cur:
            cur.execute("""
                SELECT record_json FROM tia_research_run_attempt_events
                WHERE run_id=%s AND business_id=%s ORDER BY event_sequence LIMIT %s
            """, (run_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(_attempt_event_from_payload(json.loads(row[0])) for row in rows)

    def list_attempt_events_for_request(
        self, request_id: str, *, business_id: str, limit: int = 200,
    ) -> tuple[TIAResearchRunAttemptEvent, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self._connection.cursor() as cur:
            cur.execute("""
                SELECT record_json FROM tia_research_run_attempt_events
                WHERE request_id=%s AND business_id=%s ORDER BY event_sequence DESC LIMIT %s
            """, (request_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(_attempt_event_from_payload(json.loads(row[0])) for row in reversed(rows))

    def add(self, item: TIAResearchRunCoverage) -> TIAResearchRunCoverage:
        if not isinstance(item, TIAResearchRunCoverage):
            raise TypeError("item must be a TIAResearchRunCoverage")
        payload = json.dumps(_to_payload(item), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with self._connection.cursor() as cur:
            cur.execute("""
                INSERT INTO tia_research_run_coverage
                    (run_id, group_id, company_id, business_id, request_id, request_version,
                     idempotency_key_sha256, payload_digest, record_json, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING run_id
            """, (item.run_id, item.scope.group_id, item.scope.company_id, item.scope.business_id,
                  item.request_id, item.request_version, item.idempotency_key_sha256,
                  item.payload_digest, payload, item.created_at))
            inserted = cur.fetchone()
        if inserted is not None:
            return item
        try:
            existing = self.get_by_idempotency(
                request_id=item.request_id, business_id=item.scope.business_id,
                idempotency_key_sha256=item.idempotency_key_sha256,
            )
        except TIAResearchRunCoverageNotFound:
            raise TIAResearchRunCoverageConflict(
                "Research run ID is already bound to different metadata",
            ) from None
        if not _same_idempotent_run(existing, item):
            raise TIAResearchRunCoverageConflict("Research run idempotency key is bound to different metadata")
        return existing

    def get_for_business(self, run_id: str, *, business_id: str) -> TIAResearchRunCoverage:
        with self._connection.cursor() as cur:
            cur.execute(
                "SELECT record_json FROM tia_research_run_coverage WHERE run_id=%s AND business_id=%s",
                (run_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise TIAResearchRunCoverageNotFound(run_id)
        return _from_payload(json.loads(row[0]))

    def list_for_business(self, request_id: str, *, business_id: str, limit: int = 50) -> tuple[TIAResearchRunCoverage, ...]:
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit must be an integer between 1 and 200")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_research_run_coverage
                   WHERE request_id=%s AND business_id=%s
                   ORDER BY created_at DESC, run_id DESC LIMIT %s""",
                (request_id, business_id, limit),
            )
            rows = cur.fetchall()
        return tuple(_from_payload(json.loads(row[0])) for row in rows)

    def get_by_idempotency(self, *, request_id: str, business_id: str,
                           idempotency_key_sha256: str) -> TIAResearchRunCoverage:
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_research_run_coverage
                   WHERE request_id=%s AND business_id=%s AND idempotency_key_sha256=%s""",
                (request_id, business_id, idempotency_key_sha256),
            )
            row = cur.fetchone()
        if row is None:
            raise TIAResearchRunCoverageNotFound(request_id)
        return _from_payload(json.loads(row[0]))
