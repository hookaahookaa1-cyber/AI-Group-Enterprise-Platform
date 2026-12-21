"""Business-scoped, zero-cost invocation quota for local/free TIA model targets.

This is a SQLite reference control. It counts model invocations only; it does
not estimate price, trust provider-reported token data, authorize paid usage,
or replace Foundation production audit/persistence.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json
import sqlite3
from typing import Mapping, Protocol
from uuid import uuid4


class ModelUsageControlError(RuntimeError):
    """Base error for local/free model invocation quota controls."""


class ModelUsagePolicyNotFound(ModelUsageControlError):
    pass


class ModelUsageQuotaExceeded(ModelUsageControlError):
    pass


class ModelUsageDuplicateAttempt(ModelUsageControlError):
    pass


class ModelUsageReservationNotFound(ModelUsageControlError):
    pass


class ModelUsageReservationStatus(StrEnum):
    RESERVED = "RESERVED"
    COUNTED = "COUNTED"
    OUTCOME_UNCERTAIN = "OUTCOME_UNCERTAIN"
    RELEASED = "RELEASED"


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _required(value: str, name: str, limit: int = 128) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be non-empty text <= {limit} characters")
    return value


@dataclass(frozen=True, slots=True)
class ModelUsagePolicy:
    policy_id: str
    group_id: str
    company_id: str
    business_id: str
    provider_id: str
    model_id: str
    window_start: datetime
    window_end: datetime
    invocation_limit: int
    active: bool = True

    def __post_init__(self) -> None:
        for name in ("policy_id", "group_id", "company_id", "business_id", "provider_id", "model_id"):
            _required(getattr(self, name), name)
        start = _aware(self.window_start, "window_start")
        end = _aware(self.window_end, "window_end")
        if start >= end:
            raise ValueError("window_start must be earlier than window_end")
        if isinstance(self.invocation_limit, bool) or not isinstance(self.invocation_limit, int) or self.invocation_limit < 1:
            raise ValueError("invocation_limit must be a positive integer")
        if not isinstance(self.active, bool):
            raise ValueError("active must be boolean")
        object.__setattr__(self, "window_start", start)
        object.__setattr__(self, "window_end", end)


@dataclass(frozen=True, slots=True)
class ModelUsageReservation:
    reservation_id: str
    policy_id: str
    group_id: str
    company_id: str
    business_id: str
    provider_id: str
    model_id: str
    task_id: str
    correlation_id: str
    idempotency_key: str
    status: ModelUsageReservationStatus
    created_at: datetime
    provider_request_id: str | None = None
    failure_code: str | None = None
    actor_role_id: str = ""
    target_id: str = ""
    contract_version: str = ""
    worker_id: str | None = None
    task_attempt_id: str | None = None


@dataclass(frozen=True, slots=True)
class ModelUsageSnapshot:
    policy_id: str
    business_id: str
    invocation_limit: int
    invocations_committed: int
    invocations_remaining: int



class ModelUsageGuard(Protocol):
    """Provider-neutral lifecycle port shared by SQLite and PostgreSQL guards.

    Implementations must preserve the exact caller-owned connection boundary
    with the corresponding model invocation ledger. This protocol does not
    imply a production runtime composition or cross-store atomicity.
    """

    @property
    def connection(self) -> object: ...

    def reserve(
        self, *, policy_id: str, group_id: str, company_id: str, business_id: str,
        provider_id: str, model_id: str, target_tier: str, task_id: str,
        correlation_id: str, idempotency_key: str, reservation_id: str,
        occurred_at: datetime, actor_role_id: str, target_id: str, contract_version: str,
        worker_id: str | None = None, task_attempt_id: str | None = None,
    ) -> ModelUsageReservation: ...

    def release_before_invocation(
        self, reservation_id: str, *, group_id: str, company_id: str,
        business_id: str, provider_id: str, model_id: str, task_id: str,
        correlation_id: str, idempotency_key: str, reason_code: str,
    ) -> ModelUsageReservation: ...

    def count_invocation(
        self, reservation_id: str, *, business_id: str,
        provider_request_id: str | None = None,
    ) -> ModelUsageReservation: ...

    def mark_outcome_uncertain(
        self, reservation_id: str, *, business_id: str, failure_code: str,
        provider_request_id: str | None = None,
    ) -> ModelUsageReservation: ...


class SQLiteModelUsageGuard:
    """Atomic per-Business invocation reservations for LOCAL/FREE model tiers."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteModelUsageGuard cannot initialize schema inside an active transaction")
        self.connection = connection
        self.connection.row_factory = sqlite3.Row
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS tia_model_usage_policies (
                policy_id TEXT PRIMARY KEY, group_id TEXT NOT NULL, company_id TEXT NOT NULL,
                business_id TEXT NOT NULL, provider_id TEXT NOT NULL, model_id TEXT NOT NULL,
                window_start TEXT NOT NULL, window_end TEXT NOT NULL,
                invocation_limit INTEGER NOT NULL, active INTEGER NOT NULL
            )"""
        )
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS tia_model_usage_reservations (
                reservation_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL,
                group_id TEXT NOT NULL, company_id TEXT NOT NULL, business_id TEXT NOT NULL,
                provider_id TEXT NOT NULL, model_id TEXT NOT NULL, task_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                status TEXT NOT NULL, created_at TEXT NOT NULL,
                provider_request_id TEXT, failure_code TEXT,
                actor_role_id TEXT NOT NULL DEFAULT '', target_id TEXT NOT NULL DEFAULT '',
                contract_version TEXT NOT NULL DEFAULT '', worker_id TEXT, task_attempt_id TEXT,
                UNIQUE(business_id, idempotency_key),
                FOREIGN KEY(policy_id) REFERENCES tia_model_usage_policies(policy_id)
            )"""
        )
        reservation_columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(tia_model_usage_reservations)").fetchall()}
        for column in ("actor_role_id", "target_id", "contract_version"):
            if column not in reservation_columns:
                self.connection.execute(f"ALTER TABLE tia_model_usage_reservations ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        for column in ("worker_id", "task_attempt_id"):
            if column not in reservation_columns:
                self.connection.execute(f"ALTER TABLE tia_model_usage_reservations ADD COLUMN {column} TEXT")
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS tia_model_usage_audit_outbox (
                outbox_id TEXT PRIMARY KEY, source_event_id TEXT NOT NULL UNIQUE,
                reservation_id TEXT NOT NULL, event_type TEXT NOT NULL, event_time TEXT NOT NULL,
                group_id TEXT NOT NULL, company_id TEXT NOT NULL, business_id TEXT NOT NULL,
                provider_id TEXT NOT NULL, model_id TEXT NOT NULL, task_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                actor_role_id TEXT NOT NULL, target_id TEXT NOT NULL, contract_version TEXT NOT NULL,
                worker_id TEXT, task_attempt_id TEXT,
                lifecycle_status TEXT NOT NULL, failure_code TEXT,
                delivery_state TEXT NOT NULL DEFAULT 'PENDING',
                delivered_at TEXT, foundation_event_id TEXT, foundation_actor_id TEXT,
                FOREIGN KEY(reservation_id) REFERENCES tia_model_usage_reservations(reservation_id)
            )"""
        )
        outbox_columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(tia_model_usage_audit_outbox)").fetchall()}
        for column in ("worker_id", "task_attempt_id", "foundation_actor_id"):
            if column not in outbox_columns:
                self.connection.execute(f"ALTER TABLE tia_model_usage_audit_outbox ADD COLUMN {column} TEXT")
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_tia_model_usage_outbox_pending ON tia_model_usage_audit_outbox(delivery_state,event_time)"
        )
        self.connection.execute(
            """CREATE INDEX IF NOT EXISTS idx_tia_model_usage_policy_status
               ON tia_model_usage_reservations(policy_id, status)"""
        )
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS tia_model_usage_events (
                event_id TEXT PRIMARY KEY, reservation_id TEXT NOT NULL,
                event_type TEXT NOT NULL, event_time TEXT NOT NULL,
                details_json TEXT NOT NULL,
                FOREIGN KEY(reservation_id) REFERENCES tia_model_usage_reservations(reservation_id)
            )"""
        )
        self.connection.commit()

    @staticmethod
    def _policy(row: sqlite3.Row) -> ModelUsagePolicy:
        return ModelUsagePolicy(
            policy_id=row["policy_id"], group_id=row["group_id"], company_id=row["company_id"],
            business_id=row["business_id"], provider_id=row["provider_id"], model_id=row["model_id"],
            window_start=datetime.fromisoformat(row["window_start"]),
            window_end=datetime.fromisoformat(row["window_end"]),
            invocation_limit=row["invocation_limit"], active=bool(row["active"]),
        )

    @staticmethod
    def _reservation(row: sqlite3.Row) -> ModelUsageReservation:
        return ModelUsageReservation(
            reservation_id=row["reservation_id"], policy_id=row["policy_id"],
            group_id=row["group_id"], company_id=row["company_id"], business_id=row["business_id"],
            provider_id=row["provider_id"], model_id=row["model_id"], task_id=row["task_id"],
            correlation_id=row["correlation_id"], idempotency_key=row["idempotency_key"],
            status=ModelUsageReservationStatus(row["status"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            provider_request_id=row["provider_request_id"], failure_code=row["failure_code"],
            actor_role_id=row["actor_role_id"], target_id=row["target_id"], contract_version=row["contract_version"],
            worker_id=row["worker_id"], task_attempt_id=row["task_attempt_id"],
        )

    def _event(self, reservation_id: str, event_type: str, details: Mapping[str, object] | None = None) -> None:
        event_id = str(uuid4())
        event_time = datetime.now(timezone.utc).isoformat()
        self.connection.execute(
            """INSERT INTO tia_model_usage_events
               (event_id,reservation_id,event_type,event_time,details_json) VALUES (?,?,?,?,?)""",
            (event_id, reservation_id, event_type, event_time,
             json.dumps(dict(details or {}), sort_keys=True, separators=(",", ":"), allow_nan=False)),
        )
        row = self.connection.execute(
            "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=?", (reservation_id,)
        ).fetchone()
        if row is None:
            raise ModelUsageReservationNotFound(reservation_id)
        if not all(row[name] for name in ("actor_role_id", "target_id", "contract_version")):
            raise ModelUsageControlError("model usage audit identity is incomplete")
        outbox_id = f"tia-model-usage:{event_id}"
        self.connection.execute(
            """INSERT INTO tia_model_usage_audit_outbox
            (outbox_id,source_event_id,reservation_id,event_type,event_time,group_id,company_id,
             business_id,provider_id,model_id,task_id,correlation_id,idempotency_key,
             actor_role_id,target_id,contract_version,worker_id,task_attempt_id,lifecycle_status,failure_code)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (outbox_id,event_id,reservation_id,event_type,event_time,row["group_id"],row["company_id"],
             row["business_id"],row["provider_id"],row["model_id"],row["task_id"],row["correlation_id"],
             row["idempotency_key"],row["actor_role_id"],row["target_id"],row["contract_version"],
             row["worker_id"],row["task_attempt_id"],row["status"],row["failure_code"]),
        )

    def add_policy(self, policy: ModelUsagePolicy) -> ModelUsagePolicy:
        if not isinstance(policy, ModelUsagePolicy):
            raise TypeError("policy must be a ModelUsagePolicy")
        if self.connection.in_transaction:
            raise RuntimeError("model usage policy registration requires an independent transaction")
        try:
            self.connection.execute(
                """INSERT INTO tia_model_usage_policies
                   (policy_id,group_id,company_id,business_id,provider_id,model_id,
                    window_start,window_end,invocation_limit,active)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (policy.policy_id,policy.group_id,policy.company_id,policy.business_id,
                 policy.provider_id,policy.model_id,policy.window_start.isoformat(),
                 policy.window_end.isoformat(),policy.invocation_limit,int(policy.active)),
            )
            self.connection.commit()
        except sqlite3.IntegrityError as exc:
            self.connection.rollback()
            raise ModelUsageControlError("model usage policy ID already exists") from exc
        return policy

    def get_policy(self, policy_id: str, *, business_id: str) -> ModelUsagePolicy:
        row = self.connection.execute(
            "SELECT * FROM tia_model_usage_policies WHERE policy_id=? AND business_id=?",
            (policy_id,business_id),
        ).fetchone()
        if row is None:
            raise ModelUsagePolicyNotFound(policy_id)
        return self._policy(row)

    def reserve(
        self, *, policy_id: str, group_id: str, company_id: str, business_id: str,
        provider_id: str, model_id: str, target_tier: str, task_id: str,
        correlation_id: str, idempotency_key: str, reservation_id: str,
        occurred_at: datetime, actor_role_id: str, target_id: str, contract_version: str,
        worker_id: str | None = None, task_attempt_id: str | None = None,
    ) -> ModelUsageReservation:
        if target_tier not in {"local", "free"}:
            raise ModelUsageControlError("model invocation quota is restricted to LOCAL/FREE targets")
        identity = (group_id,company_id,business_id,provider_id,model_id,task_id,correlation_id,idempotency_key,reservation_id)
        for name,value in zip(("group_id","company_id","business_id","provider_id","model_id","task_id","correlation_id","idempotency_key","reservation_id"),identity):
            _required(value,name,256 if name=="idempotency_key" else 128)
        instant = _aware(occurred_at,"occurred_at")
        actor_role_id = _required(actor_role_id,"actor_role_id")
        target_id = _required(target_id,"target_id")
        contract_version = _required(contract_version,"contract_version")
        if (worker_id is None) != (task_attempt_id is None):
            raise ValueError("worker_id and task_attempt_id must be supplied together")
        if worker_id is not None:
            worker_id = _required(worker_id, "worker_id")
            task_attempt_id = _required(task_attempt_id, "task_attempt_id")
        if self.connection.in_transaction:
            raise RuntimeError("model usage reservation requires an independent transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute(
                "SELECT * FROM tia_model_usage_policies WHERE policy_id=? AND business_id=?",
                (policy_id,business_id),
            ).fetchone()
            if row is None:
                raise ModelUsagePolicyNotFound(policy_id)
            policy = self._policy(row)
            if not policy.active:
                raise ModelUsageControlError("model usage policy is inactive")
            if (policy.group_id,policy.company_id,policy.business_id,policy.provider_id,policy.model_id) != (
                group_id,company_id,business_id,provider_id,model_id
            ):
                raise ModelUsageControlError("model target or exact Group/Company/Business scope differs from policy")
            if not policy.window_start <= instant < policy.window_end:
                raise ModelUsageControlError("model invocation is outside the usage policy window")
            existing = self.connection.execute(
                "SELECT 1 FROM tia_model_usage_reservations WHERE business_id=? AND idempotency_key=?",
                (business_id,idempotency_key),
            ).fetchone()
            if existing is not None:
                raise ModelUsageDuplicateAttempt("model attempt already has a usage reservation")
            used = self.connection.execute(
                """SELECT COUNT(*) FROM tia_model_usage_reservations
                   WHERE policy_id=? AND status IN ('RESERVED','COUNTED','OUTCOME_UNCERTAIN')""",
                (policy_id,),
            ).fetchone()[0]
            if int(used) >= policy.invocation_limit:
                raise ModelUsageQuotaExceeded("Business model invocation quota is exhausted")
            self.connection.execute(
                """INSERT INTO tia_model_usage_reservations
                   (reservation_id,policy_id,group_id,company_id,business_id,provider_id,model_id,
                    task_id,correlation_id,idempotency_key,status,created_at,actor_role_id,target_id,contract_version,
                    worker_id,task_attempt_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (reservation_id,policy_id,group_id,company_id,business_id,provider_id,model_id,
                 task_id,correlation_id,idempotency_key,ModelUsageReservationStatus.RESERVED.value,
                 instant.isoformat(),actor_role_id,target_id,contract_version,worker_id,task_attempt_id),
            )
            self._event(reservation_id,"reservation_created",{"target_tier":target_tier})
            stored=self.connection.execute(
                "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=?",(reservation_id,)
            ).fetchone()
            self.connection.commit()
            return self._reservation(stored)
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def release_before_invocation(
        self, reservation_id: str, *, group_id: str, company_id: str,
        business_id: str, provider_id: str, model_id: str, task_id: str,
        correlation_id: str, idempotency_key: str, reason_code: str,
    ) -> ModelUsageReservation:
        reason = _required(reason_code,"reason_code")
        if self.connection.in_transaction:
            raise RuntimeError("model usage release requires an independent transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row=self.connection.execute(
                "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=? AND business_id=?",
                (reservation_id,business_id),
            ).fetchone()
            if row is None:
                raise ModelUsageReservationNotFound(reservation_id)
            item=self._reservation(row)
            expected=(item.group_id,item.company_id,item.business_id,item.provider_id,item.model_id,item.task_id,item.correlation_id,item.idempotency_key)
            supplied=(group_id,company_id,business_id,provider_id,model_id,task_id,correlation_id,idempotency_key)
            if expected != supplied:
                raise ModelUsageControlError("release identity does not match the exact reservation")
            if item.status != ModelUsageReservationStatus.RESERVED:
                raise ModelUsageControlError("only an unstarted RESERVED model invocation can be released")
            changed=self.connection.execute(
                """UPDATE tia_model_usage_reservations SET status='RELEASED',failure_code=?
                   WHERE reservation_id=? AND business_id=? AND status='RESERVED'""",
                (reason,reservation_id,business_id),
            ).rowcount
            if changed != 1:
                raise ModelUsageControlError("model usage release compare-and-set failed")
            self._event(reservation_id,"released_before_invocation",{"reason_code":reason})
            stored=self.connection.execute(
                "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=?",(reservation_id,)
            ).fetchone()
            self.connection.commit()
            return self._reservation(stored)
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def count_invocation(
        self, reservation_id: str, *, business_id: str, provider_request_id: str | None = None,
    ) -> ModelUsageReservation:
        return self._finish(reservation_id,business_id=business_id,
                            status=ModelUsageReservationStatus.COUNTED,
                            event_type="invocation_counted",provider_request_id=provider_request_id)

    def mark_outcome_uncertain(
        self, reservation_id: str, *, business_id: str, failure_code: str,
        provider_request_id: str | None = None,
    ) -> ModelUsageReservation:
        return self._finish(reservation_id,business_id=business_id,
                            status=ModelUsageReservationStatus.OUTCOME_UNCERTAIN,
                            event_type="invocation_outcome_uncertain",
                            failure_code=_required(failure_code,"failure_code"),
                            provider_request_id=provider_request_id)

    def _finish(
        self, reservation_id: str, *, business_id: str, status: ModelUsageReservationStatus,
        event_type: str, failure_code: str | None = None, provider_request_id: str | None = None,
    ) -> ModelUsageReservation:
        if provider_request_id is not None:
            _required(provider_request_id,"provider_request_id")
        if self.connection.in_transaction:
            raise RuntimeError("model usage settlement requires an independent transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row=self.connection.execute(
                "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=? AND business_id=?",
                (reservation_id,business_id),
            ).fetchone()
            if row is None:
                raise ModelUsageReservationNotFound(reservation_id)
            if row["status"] != ModelUsageReservationStatus.RESERVED.value:
                raise ModelUsageControlError("only RESERVED model usage can be finalized")
            self.connection.execute(
                """UPDATE tia_model_usage_reservations
                   SET status=?,provider_request_id=?,failure_code=?
                   WHERE reservation_id=? AND business_id=? AND status='RESERVED'""",
                (status.value,provider_request_id,failure_code,reservation_id,business_id),
            )
            self._event(reservation_id,event_type,{"failure_code":failure_code,"provider_request_id":provider_request_id})
            stored=self.connection.execute(
                "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=?",(reservation_id,)
            ).fetchone()
            self.connection.commit()
            return self._reservation(stored)
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def get_reservation(self, reservation_id: str, *, business_id: str) -> ModelUsageReservation:
        row=self.connection.execute(
            "SELECT * FROM tia_model_usage_reservations WHERE reservation_id=? AND business_id=?",
            (reservation_id,business_id),
        ).fetchone()
        if row is None:
            raise ModelUsageReservationNotFound(reservation_id)
        return self._reservation(row)

    def snapshot(self, policy_id: str, *, business_id: str) -> ModelUsageSnapshot:
        policy=self.get_policy(policy_id,business_id=business_id)
        used=int(self.connection.execute(
            """SELECT COUNT(*) FROM tia_model_usage_reservations
               WHERE policy_id=? AND status IN ('RESERVED','COUNTED','OUTCOME_UNCERTAIN')""",
            (policy_id,),
        ).fetchone()[0])
        return ModelUsageSnapshot(
            policy_id=policy.policy_id,business_id=policy.business_id,
            invocation_limit=policy.invocation_limit,invocations_committed=used,
            invocations_remaining=max(0,policy.invocation_limit-used),
        )

    def list_events(self, reservation_id: str) -> tuple[dict[str, object], ...]:
        rows=self.connection.execute(
            """SELECT event_type,event_time,details_json FROM tia_model_usage_events
               WHERE reservation_id=? ORDER BY rowid""",(reservation_id,),
        ).fetchall()
        return tuple({"event_type":row["event_type"],"event_time":datetime.fromisoformat(row["event_time"]),
                      "details":json.loads(row["details_json"])} for row in rows)
