"""Caller-managed PostgreSQL persistence for TIA Intake Signals.

The adapter stores immutable signal snapshots and append-only lifecycle intents.
It never owns the caller's transaction and exposes a scope-only lookup so an
authenticated host can authorize before reading signal details.
"""
from __future__ import annotations

import json
from typing import Any

from ai_group_platform.schema_migrations import SchemaMigration
from group_foundation.models import Scope
from tia.capabilities.models import GeographyPrecision

from .lifecycle import IntakeTransitionIntent
from .models import (
    HypothesisKind, IntakeGeography, IntakeOriginKind, IntakeSignalKind,
    IntakeSignalStatus, SignalHypothesis, TIAIntakeSignal,
)


class IntakeSignalRepositoryError(RuntimeError):
    """Base error for durable Intake persistence."""


class IntakeSignalAlreadyExists(IntakeSignalRepositoryError):
    """An immutable signal identifier already exists."""


class IntakeSignalNotFound(IntakeSignalRepositoryError):
    """No signal exists in the requested exact Business scope."""


class IntakeSignalConcurrencyConflict(IntakeSignalRepositoryError):
    """The expected signal version did not match the persisted version."""


def _dump_signal(signal: TIAIntakeSignal) -> str:
    scope = signal.scope
    geography = None if signal.geography is None else {
        "value": signal.geography.value, "precision": signal.geography.precision.value,
    }
    data = {
        "signal_id": signal.signal_id,
        "scope": {"group_id": scope.group_id, "company_id": scope.company_id, "business_id": scope.business_id},
        "kind": signal.kind.value, "origin_kind": signal.origin_kind.value,
        "origin_reference": signal.origin_reference, "title": signal.title,
        "statement": signal.statement, "captured_by": signal.captured_by,
        "captured_at": signal.captured_at, "source_evidence_ids": list(signal.source_evidence_ids),
        "counterparty_ids": list(signal.counterparty_ids),
        "capability_assertion_ids": list(signal.capability_assertion_ids),
        "product_service_refs": list(signal.product_service_refs), "geography": geography,
        "hypotheses": [{
            "hypothesis_id": h.hypothesis_id, "kind": h.kind.value,
            "statement": h.statement, "evidence_ids": list(h.evidence_ids),
        } for h in signal.hypotheses],
        "status": signal.status.value, "version": signal.version,
    }
    return json.dumps(data, separators=(",", ":"), sort_keys=True)


def _load_signal(raw: str) -> TIAIntakeSignal:
    data = json.loads(raw)
    scope = data["scope"]
    geography = data.get("geography")
    return TIAIntakeSignal(
        signal_id=data["signal_id"],
        scope=Scope(scope["group_id"], company_id=scope.get("company_id"), business_id=scope["business_id"]),
        kind=IntakeSignalKind(data["kind"]),
        origin_kind=IntakeOriginKind(data["origin_kind"]),
        origin_reference=data["origin_reference"], title=data["title"],
        statement=data["statement"], captured_by=data["captured_by"],
        captured_at=data["captured_at"],
        source_evidence_ids=tuple(data.get("source_evidence_ids", ())),
        counterparty_ids=tuple(data.get("counterparty_ids", ())),
        capability_assertion_ids=tuple(data.get("capability_assertion_ids", ())),
        product_service_refs=tuple(data.get("product_service_refs", ())),
        geography=None if geography is None else IntakeGeography(
            geography["value"], GeographyPrecision(geography["precision"]),
        ),
        hypotheses=tuple(SignalHypothesis(
            hypothesis_id=item["hypothesis_id"], kind=HypothesisKind(item["kind"]),
            statement=item["statement"], evidence_ids=tuple(item.get("evidence_ids", ())),
        ) for item in data.get("hypotheses", ())),
        status=IntakeSignalStatus(data["status"]), version=data["version"],
    )


def _dump_intent(intent: IntakeTransitionIntent) -> str:
    return json.dumps({
        "signal_id": intent.signal_id, "prior_version": intent.prior_version,
        "next_version": intent.next_version, "from_status": intent.from_status.value,
        "to_status": intent.to_status.value, "changed_by": intent.changed_by,
        "occurred_at": intent.occurred_at, "reason": intent.reason,
        "evidence_ids": list(intent.evidence_ids),
        "handoff_reference": intent.handoff_reference,
    }, separators=(",", ":"), sort_keys=True)


class PostgreSQLIntakeSignalRepository:
    """PostgreSQL adapter using a psycopg connection owned by the caller."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self) -> Any:
        return self._connection

    def create(self, signal: TIAIntakeSignal) -> TIAIntakeSignal:
        if not isinstance(signal, TIAIntakeSignal):
            raise TypeError("signal must be a TIAIntakeSignal")
        try:
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_intake_signals
                       (signal_id, group_id, company_id, business_id, status, version, record_json)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (signal.signal_id, signal.scope.group_id, signal.scope.company_id,
                     signal.scope.business_id, signal.status.value, signal.version, _dump_signal(signal)),
                )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise IntakeSignalAlreadyExists(signal.signal_id) from exc
            raise
        return signal

    def get_scope_for_signal(self, signal_id: str) -> Scope:
        """Return only persisted scope metadata; do not expose signal details."""
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT group_id, company_id, business_id
                     FROM tia_intake_signals WHERE signal_id = %s""", (signal_id,),
            )
            row = cur.fetchone()
        if row is None:
            raise IntakeSignalNotFound(signal_id)
        return Scope(row[0], company_id=row[1], business_id=row[2])

    def get_for_business(self, signal_id: str, *, business_id: str) -> TIAIntakeSignal:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_intake_signals
                    WHERE signal_id = %s AND business_id = %s""", (signal_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise IntakeSignalNotFound(signal_id)
        return _load_signal(row[0])

    def get_for_business_for_update(self, signal_id: str, *, business_id: str) -> TIAIntakeSignal:
        """Lock and read the exact signal version inside the caller-owned TIA transaction."""
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT record_json FROM tia_intake_signals
                    WHERE signal_id = %s AND business_id = %s FOR UPDATE""",
                (signal_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise IntakeSignalNotFound(signal_id)
        return _load_signal(row[0])

    def save_transition(
        self, signal: TIAIntakeSignal, *, expected_version: int,
        intent: IntakeTransitionIntent,
    ) -> TIAIntakeSignal:
        if not isinstance(signal, TIAIntakeSignal) or not isinstance(intent, IntakeTransitionIntent):
            raise TypeError("signal and intent must be typed Intake domain records")
        if signal.signal_id != intent.signal_id or signal.version != intent.next_version:
            raise ValueError("signal and transition intent identities/versions must match")
        if signal.status != intent.to_status:
            raise ValueError("signal status must match transition intent")
        if expected_version != intent.prior_version:
            raise ValueError("expected_version must match transition prior_version")
        with self._connection.cursor() as cur:
            cur.execute(
                """UPDATE tia_intake_signals
                      SET status = %s, version = %s, record_json = %s
                    WHERE signal_id = %s AND business_id = %s AND version = %s""",
                (signal.status.value, signal.version, _dump_signal(signal),
                 signal.signal_id, signal.scope.business_id, expected_version),
            )
            if cur.rowcount != 1:
                raise IntakeSignalConcurrencyConflict(signal.signal_id)
            cur.execute(
                """INSERT INTO tia_intake_signal_transitions
                   (signal_id, prior_version, next_version, business_id, transition_json)
                   VALUES (%s, %s, %s, %s, %s)""",
                (intent.signal_id, intent.prior_version, intent.next_version,
                 signal.scope.business_id, _dump_intent(intent)),
            )
        return signal

    def list_transitions(self, signal_id: str, *, business_id: str) -> tuple[dict[str, Any], ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT transition_json FROM tia_intake_signal_transitions
                    WHERE signal_id = %s AND business_id = %s
                    ORDER BY next_version""",
                (signal_id, business_id),
            )
            rows = cur.fetchall()
        return tuple(json.loads(row[0]) for row in rows)


POSTGRES_INTAKE_SIGNAL_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_intake_signal_persistence",
        statements=(
            """CREATE TABLE tia_intake_signals (
                signal_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX tia_intake_signals_business_signal_idx
                ON tia_intake_signals (business_id, signal_id)""",
            """CREATE TABLE tia_intake_signal_transitions (
                signal_id TEXT NOT NULL REFERENCES tia_intake_signals(signal_id),
                prior_version INTEGER NOT NULL CHECK (prior_version >= 1),
                next_version INTEGER NOT NULL CHECK (next_version = prior_version + 1),
                business_id TEXT NOT NULL,
                transition_json TEXT NOT NULL,
                PRIMARY KEY (signal_id, next_version)
            )""",
            """CREATE INDEX tia_intake_signal_transitions_business_idx
                ON tia_intake_signal_transitions (business_id, signal_id, next_version)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 7 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = 'tia_intake_signals'""",
            """SELECT COUNT(*) = 5 FROM information_schema.columns
                WHERE table_schema = current_schema() AND table_name = 'tia_intake_signal_transitions'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname = current_schema()
                AND tablename = 'tia_intake_signals' AND indexname = 'tia_intake_signals_business_signal_idx'""",
        ),
    ),
)
