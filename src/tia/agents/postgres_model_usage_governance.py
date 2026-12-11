"""PostgreSQL implementation of the Business-scoped LOCAL/FREE model usage guard.

The caller owns the connection. Each public state transition uses one short
transaction so quota locking, reservation, lifecycle event and audit outbox
commit atomically. This adapter does not deliver Foundation audit events.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
from uuid import uuid4

from .model_usage_governance import (
    ModelUsageControlError, ModelUsageDuplicateAttempt, ModelUsagePolicy,
    ModelUsagePolicyNotFound, ModelUsageQuotaExceeded, ModelUsageReservation,
    ModelUsageReservationNotFound, ModelUsageReservationStatus, ModelUsageSnapshot,
    _aware, _required,
)


class PostgreSQLModelUsageGuard:
    """Atomic per-Business invocation reservations for LOCAL/FREE model tiers."""

    _ACTIVE = ("RESERVED", "COUNTED", "OUTCOME_UNCERTAIN")

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self.connection = connection

    @staticmethod
    def _policy(row) -> ModelUsagePolicy:
        return ModelUsagePolicy(
            policy_id=row[0], group_id=row[1], company_id=row[2], business_id=row[3],
            provider_id=row[4], model_id=row[5], window_start=row[6], window_end=row[7],
            invocation_limit=row[8], active=row[9],
        )

    @staticmethod
    def _reservation(row) -> ModelUsageReservation:
        return ModelUsageReservation(
            reservation_id=row[0], policy_id=row[1], group_id=row[2], company_id=row[3],
            business_id=row[4], provider_id=row[5], model_id=row[6], task_id=row[7],
            correlation_id=row[8], idempotency_key=row[9],
            status=ModelUsageReservationStatus(row[10]), created_at=row[11],
            provider_request_id=row[12], failure_code=row[13], actor_role_id=row[14],
            target_id=row[15], contract_version=row[16], worker_id=row[17],
            task_attempt_id=row[18],
        )

    @staticmethod
    def _policy_columns() -> str:
        return "policy_id,group_id,company_id,business_id,provider_id,model_id,window_start,window_end,invocation_limit,active"

    @staticmethod
    def _reservation_columns() -> str:
        return ("reservation_id,policy_id,group_id,company_id,business_id,provider_id,model_id,"
                "task_id,correlation_id,idempotency_key,status,created_at,provider_request_id,"
                "failure_code,actor_role_id,target_id,contract_version,worker_id,task_attempt_id")

    def _event(self, reservation_id: str, event_type: str, details: dict[str, object] | None = None) -> None:
        event_id = str(uuid4())
        instant = datetime.now(timezone.utc)
        payload = json.dumps(details or {}, sort_keys=True, separators=(",", ":"), allow_nan=False)
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO tia_model_usage_events(event_id,reservation_id,event_type,event_time,details_json) "
                "VALUES (%s,%s,%s,%s,%s::jsonb)",
                (event_id, reservation_id, event_type, instant, payload),
            )
            cur.execute(
                f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations WHERE reservation_id=%s",
                (reservation_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise ModelUsageReservationNotFound(reservation_id)
            item = self._reservation(row)
            cur.execute(
                """INSERT INTO tia_model_usage_audit_outbox
                (outbox_id,source_event_id,reservation_id,event_type,event_time,group_id,company_id,
                 business_id,provider_id,model_id,task_id,correlation_id,idempotency_key,
                 actor_role_id,target_id,contract_version,worker_id,task_attempt_id,lifecycle_status,failure_code)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (f"tia-model-usage:{event_id}", event_id, reservation_id, event_type, instant,
                 item.group_id, item.company_id, item.business_id, item.provider_id, item.model_id,
                 item.task_id, item.correlation_id, item.idempotency_key, item.actor_role_id,
                 item.target_id, item.contract_version, item.worker_id, item.task_attempt_id,
                 item.status.value, item.failure_code),
            )

    def add_policy(self, policy: ModelUsagePolicy) -> ModelUsagePolicy:
        if not isinstance(policy, ModelUsagePolicy):
            raise TypeError("policy must be a ModelUsagePolicy")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"INSERT INTO tia_model_usage_policies ({self._policy_columns()}) VALUES "
                    "(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (policy.policy_id, policy.group_id, policy.company_id, policy.business_id,
                     policy.provider_id, policy.model_id, policy.window_start, policy.window_end,
                     policy.invocation_limit, policy.active),
                )
        return policy

    def get_policy(self, policy_id: str, *, business_id: str) -> ModelUsagePolicy:
        with self.connection.cursor() as cur:
            cur.execute(
                f"SELECT {self._policy_columns()} FROM tia_model_usage_policies WHERE policy_id=%s AND business_id=%s",
                (policy_id, business_id),
            )
            row = cur.fetchone()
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
        identity = (group_id, company_id, business_id, provider_id, model_id, task_id,
                    correlation_id, idempotency_key, reservation_id)
        for name, value in zip(("group_id", "company_id", "business_id", "provider_id", "model_id",
                                "task_id", "correlation_id", "idempotency_key", "reservation_id"), identity):
            _required(value, name, 256 if name == "idempotency_key" else 128)
        instant = _aware(occurred_at, "occurred_at")
        actor_role_id = _required(actor_role_id, "actor_role_id")
        target_id = _required(target_id, "target_id")
        contract_version = _required(contract_version, "contract_version")
        if (worker_id is None) != (task_attempt_id is None):
            raise ValueError("worker_id and task_attempt_id must be supplied together")
        if worker_id is not None:
            worker_id = _required(worker_id, "worker_id")
            task_attempt_id = _required(task_attempt_id, "task_attempt_id")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._policy_columns()} FROM tia_model_usage_policies "
                    "WHERE policy_id=%s AND business_id=%s FOR UPDATE",
                    (policy_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise ModelUsagePolicyNotFound(policy_id)
                policy = self._policy(row)
                if not policy.active:
                    raise ModelUsageControlError("model usage policy is inactive")
                if (policy.group_id, policy.company_id, policy.business_id, policy.provider_id, policy.model_id) != (
                    group_id, company_id, business_id, provider_id, model_id
                ):
                    raise ModelUsageControlError("model target or exact Group/Company/Business scope differs from policy")
                if not policy.window_start <= instant < policy.window_end:
                    raise ModelUsageControlError("model invocation is outside the usage policy window")
                cur.execute(
                    "SELECT 1 FROM tia_model_usage_reservations WHERE business_id=%s AND idempotency_key=%s",
                    (business_id, idempotency_key),
                )
                if cur.fetchone() is not None:
                    raise ModelUsageDuplicateAttempt("model attempt already has a usage reservation")
                cur.execute(
                    "SELECT COUNT(*) FROM tia_model_usage_reservations "
                    "WHERE policy_id=%s AND status IN ('RESERVED','COUNTED','OUTCOME_UNCERTAIN')",
                    (policy_id,),
                )
                if int(cur.fetchone()[0]) >= policy.invocation_limit:
                    raise ModelUsageQuotaExceeded("Business model invocation quota is exhausted")
                cur.execute(
                    f"INSERT INTO tia_model_usage_reservations ({self._reservation_columns()}) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'RESERVED',%s,NULL,NULL,%s,%s,%s,%s,%s) "
                    f"RETURNING {self._reservation_columns()}",
                    (reservation_id, policy_id, group_id, company_id, business_id, provider_id, model_id,
                     task_id, correlation_id, idempotency_key, instant, actor_role_id, target_id,
                     contract_version, worker_id, task_attempt_id),
                )
                created = self._reservation(cur.fetchone())
            self._event(reservation_id, "reservation_created", {"target_tier": target_tier})
            return created

    def _finish(self, reservation_id: str, *, business_id: str,
                status: ModelUsageReservationStatus, event_type: str,
                failure_code: str | None = None, provider_request_id: str | None = None) -> ModelUsageReservation:
        if provider_request_id is not None:
            _required(provider_request_id, "provider_request_id")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations "
                    "WHERE reservation_id=%s AND business_id=%s FOR UPDATE",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise ModelUsageReservationNotFound(reservation_id)
                item = self._reservation(row)
                if item.status != ModelUsageReservationStatus.RESERVED:
                    raise ModelUsageControlError("only RESERVED model usage can be finalized")
                cur.execute(
                    """UPDATE tia_model_usage_reservations
                    SET status=%s,provider_request_id=%s,failure_code=%s
                    WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'""",
                    (status.value, provider_request_id, failure_code, reservation_id, business_id),
                )
                if cur.rowcount != 1:
                    raise ModelUsageControlError("model usage settlement compare-and-set failed")
            self._event(reservation_id, event_type, {
                "failure_code": failure_code, "provider_request_id": provider_request_id,
            })
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations WHERE reservation_id=%s",
                    (reservation_id,),
                )
                return self._reservation(cur.fetchone())

    def count_invocation(self, reservation_id: str, *, business_id: str,
                         provider_request_id: str | None = None) -> ModelUsageReservation:
        return self._finish(reservation_id, business_id=business_id,
                            status=ModelUsageReservationStatus.COUNTED,
                            event_type="invocation_counted", provider_request_id=provider_request_id)

    def mark_outcome_uncertain(self, reservation_id: str, *, business_id: str,
                               failure_code: str, provider_request_id: str | None = None) -> ModelUsageReservation:
        return self._finish(reservation_id, business_id=business_id,
                            status=ModelUsageReservationStatus.OUTCOME_UNCERTAIN,
                            event_type="invocation_outcome_uncertain",
                            failure_code=_required(failure_code, "failure_code"),
                            provider_request_id=provider_request_id)

    def release_before_invocation(self, reservation_id: str, *, group_id: str, company_id: str,
                                  business_id: str, provider_id: str, model_id: str, task_id: str,
                                  correlation_id: str, idempotency_key: str,
                                  reason_code: str) -> ModelUsageReservation:
        reason = _required(reason_code, "reason_code")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations "
                    "WHERE reservation_id=%s AND business_id=%s FOR UPDATE",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise ModelUsageReservationNotFound(reservation_id)
                item = self._reservation(row)
                expected = (item.group_id, item.company_id, item.business_id, item.provider_id,
                            item.model_id, item.task_id, item.correlation_id, item.idempotency_key)
                supplied = (group_id, company_id, business_id, provider_id, model_id, task_id,
                            correlation_id, idempotency_key)
                if expected != supplied:
                    raise ModelUsageControlError("release identity does not match the exact reservation")
                if item.status != ModelUsageReservationStatus.RESERVED:
                    raise ModelUsageControlError("only an unstarted RESERVED model invocation can be released")
                cur.execute(
                    "UPDATE tia_model_usage_reservations SET status='RELEASED',failure_code=%s "
                    "WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'",
                    (reason, reservation_id, business_id),
                )
                if cur.rowcount != 1:
                    raise ModelUsageControlError("model usage release compare-and-set failed")
            self._event(reservation_id, "released_before_invocation", {"reason_code": reason})
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations WHERE reservation_id=%s",
                    (reservation_id,),
                )
                return self._reservation(cur.fetchone())

    def get_reservation(self, reservation_id: str, *, business_id: str) -> ModelUsageReservation:
        with self.connection.cursor() as cur:
            cur.execute(
                f"SELECT {self._reservation_columns()} FROM tia_model_usage_reservations "
                "WHERE reservation_id=%s AND business_id=%s",
                (reservation_id, business_id),
            )
            row = cur.fetchone()
        if row is None:
            raise ModelUsageReservationNotFound(reservation_id)
        return self._reservation(row)

    def snapshot(self, policy_id: str, *, business_id: str) -> ModelUsageSnapshot:
        policy = self.get_policy(policy_id, business_id=business_id)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM tia_model_usage_reservations "
                "WHERE policy_id=%s AND status IN ('RESERVED','COUNTED','OUTCOME_UNCERTAIN')",
                (policy_id,),
            )
            used = int(cur.fetchone()[0])
        return ModelUsageSnapshot(
            policy_id=policy.policy_id, business_id=policy.business_id,
            invocation_limit=policy.invocation_limit, invocations_committed=used,
            invocations_remaining=max(0, policy.invocation_limit-used),
        )

    def list_events(self, reservation_id: str) -> tuple[dict[str, object], ...]:
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT event_type,event_time,details_json FROM tia_model_usage_events "
                "WHERE reservation_id=%s ORDER BY event_time,event_id",
                (reservation_id,),
            )
            rows = cur.fetchall()
        return tuple({
            "event_type": row[0], "event_time": row[1],
            "details": row[2] if isinstance(row[2], dict) else json.loads(row[2]),
        } for row in rows)
