"""SQLite reference store for atomic TIA provider reconciliation.

All three control records (case, invocation, usage reservation) must share one
caller-managed sqlite3.Connection. This is a deterministic test/reference
adapter only; it does not select production persistence.
"""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

from group_foundation.models import Scope
from .reconciliation import (
    CoordinatedResolution, ReconciliationAction, ReconciliationCase,
    ReconciliationNotFound, ReconciliationPartialFailure, ReconciliationStatus,
    VerifiedEvidence,
)


class ReconciliationStoreConflict(RuntimeError):
    """A case or terminal resolution conflicts with immutable attempt identity."""


class SQLiteTIAReconciliationStore:
    """Case repository + atomic transaction port over a shared SQLite connection."""

    def __init__(
        self, connection: sqlite3.Connection, *, invocation_ledger, usage_guard,
        foundation_approval_revalidator=None,
    ):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteTIAReconciliationStore cannot initialize schema inside an active transaction")
        if getattr(invocation_ledger, "connection", None) is not connection:
            raise ValueError("invocation ledger must use the exact reconciliation connection")
        if getattr(usage_guard, "_connection", None) is not connection:
            raise ValueError("usage guard must use the exact reconciliation connection")
        if foundation_approval_revalidator is not None:
            approval_connection = getattr(foundation_approval_revalidator, "connection", None)
            if approval_connection is None:
                foundation_repository = getattr(foundation_approval_revalidator, "repository", None)
                approval_connection = getattr(foundation_repository, "connection", None)
            if approval_connection is not connection:
                raise ValueError(
                    "Foundation approval participant must use the exact TIA settlement connection"
                )
        self.connection = connection
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tia_reconciliation_cases (
                case_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                executor_role_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                provider_contract_version TEXT NOT NULL,
                service_id TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                tool_contract_ref TEXT NOT NULL,
                invocation_idempotency_key TEXT NOT NULL,
                usage_reservation_id TEXT NOT NULL,
                usage_policy_id TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                reserved_units INTEGER NOT NULL,
                reserved_cost TEXT NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                resolution_action TEXT,
                evidence_digest TEXT,
                resolved_by TEXT,
                resolved_at TEXT,
                executor_worker_id TEXT,
                executor_attempt_id TEXT,
                UNIQUE(task_id, tool_contract_ref, invocation_idempotency_key),
                UNIQUE(usage_reservation_id)
            );
            CREATE TABLE IF NOT EXISTS tia_reconciliation_audit_outbox (
                event_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                actor_role_id TEXT NOT NULL,
                action TEXT NOT NULL,
                outcome TEXT NOT NULL,
                evidence_digest TEXT NOT NULL,
                created_at TEXT NOT NULL,
                delivered_at TEXT
            );
            """
        )
        # Upgrade databases created before execution-identity provenance was added.
        existing_columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(tia_reconciliation_cases)"
            ).fetchall()
        }
        if "executor_worker_id" not in existing_columns:
            self.connection.execute(
                "ALTER TABLE tia_reconciliation_cases ADD COLUMN executor_worker_id TEXT"
            )
        if "executor_attempt_id" not in existing_columns:
            self.connection.execute(
                "ALTER TABLE tia_reconciliation_cases ADD COLUMN executor_attempt_id TEXT"
            )
        self.connection.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS tia_reconciliation_identity_insert_check
            BEFORE INSERT ON tia_reconciliation_cases
            WHEN NOT (
                (NEW.executor_worker_id IS NULL AND NEW.executor_attempt_id IS NULL)
                OR (
                    NEW.executor_worker_id IS NOT NULL AND length(trim(NEW.executor_worker_id)) BETWEEN 1 AND 160
                    AND NEW.executor_attempt_id IS NOT NULL AND length(trim(NEW.executor_attempt_id)) BETWEEN 1 AND 160
                )
            )
            BEGIN SELECT RAISE(ABORT, 'invalid reconciliation execution identity pair'); END;
            CREATE TRIGGER IF NOT EXISTS tia_reconciliation_identity_update_check
            BEFORE UPDATE OF executor_worker_id,executor_attempt_id ON tia_reconciliation_cases
            WHEN NOT (
                (NEW.executor_worker_id IS NULL AND NEW.executor_attempt_id IS NULL)
                OR (
                    NEW.executor_worker_id IS NOT NULL AND length(trim(NEW.executor_worker_id)) BETWEEN 1 AND 160
                    AND NEW.executor_attempt_id IS NOT NULL AND length(trim(NEW.executor_attempt_id)) BETWEEN 1 AND 160
                )
            )
            BEGIN SELECT RAISE(ABORT, 'invalid reconciliation execution identity pair'); END;
            """
        )
        from .sqlite_usage_overrun import SQLiteTIAUsageOverrunStore
        self._overrun_store = SQLiteTIAUsageOverrunStore(
            connection, invocation_ledger=invocation_ledger, usage_guard=usage_guard,
            foundation_approval_revalidator=foundation_approval_revalidator,
        )

    @staticmethod
    def _case_from_row(row: sqlite3.Row) -> ReconciliationCase:
        return ReconciliationCase(
            case_id=row["case_id"],
            scope=Scope(row["group_id"], row["company_id"], row["business_id"]),
            task_id=row["task_id"],
            executor_role_id=row["executor_role_id"],
            provider_id=row["provider_id"],
            provider_contract_version=row["provider_contract_version"],
            service_id=row["service_id"],
            tool_id=row["tool_id"],
            tool_contract_ref=row["tool_contract_ref"],
            invocation_idempotency_key=row["invocation_idempotency_key"],
            usage_reservation_id=row["usage_reservation_id"],
            usage_policy_id=row["usage_policy_id"],
            payload_digest=row["payload_digest"],
            reserved_units=row["reserved_units"],
            reserved_cost=Decimal(row["reserved_cost"]),
            currency=row["currency"],
            status=ReconciliationStatus(row["status"]),
            executor_worker_id=row["executor_worker_id"],
            executor_attempt_id=row["executor_attempt_id"],
        )

    def create_open(self, case: ReconciliationCase):
        from .usage_overrun import ProviderUsageOverrunCase
        if isinstance(case, ProviderUsageOverrunCase):
            return self._overrun_store.create_open(case)
        if not isinstance(case, ReconciliationCase) or case.status != ReconciliationStatus.OPEN:
            raise ValueError("only an OPEN ReconciliationCase can be registered")
        if case.scope.company_id is None:
            raise ValueError("exact Company scope is required")
        if self.connection.in_transaction:
            raise RuntimeError("case creation cannot start inside an active transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            invocation = self.connection.execute(
                """SELECT group_id,company_id,business_id,payload_digest,status
                   FROM tia_tool_invocations
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=?""",
                (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).fetchone()
            if invocation is None:
                raise ReconciliationNotFound("matching invocation ledger record was not found")
            if (
                invocation["group_id"] != case.scope.group_id
                or invocation["company_id"] != case.scope.company_id
                or invocation["business_id"] != case.scope.business_id
                or invocation["payload_digest"] != case.payload_digest
                or invocation["status"] != "outcome_unknown"
            ):
                raise ReconciliationStoreConflict("invocation identity or outcome does not match the case")
            usage = self.connection.execute(
                """SELECT r.policy_id,r.business_id,r.units,r.reserved_cost,r.currency,r.status,
                          p.provider_id,p.service_id
                   FROM provider_usage_reservations r
                   JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                   WHERE r.reservation_id=?""",
                (case.usage_reservation_id,),
            ).fetchone()
            if usage is None or (
                usage["policy_id"] != case.usage_policy_id
                or usage["business_id"] != case.scope.business_id
                or usage["units"] != case.reserved_units
                or Decimal(usage["reserved_cost"]) != case.reserved_cost
                or usage["currency"] != case.currency
                or usage["status"] != "RESERVED"
                or usage["provider_id"] != case.provider_id
                or usage["service_id"] != case.service_id
            ):
                raise ReconciliationStoreConflict("usage reservation does not match immutable case binding")
            self.connection.execute(
                """INSERT INTO tia_reconciliation_cases
                   (case_id,group_id,company_id,business_id,task_id,executor_role_id,
                    provider_id,provider_contract_version,service_id,tool_id,tool_contract_ref,
                    invocation_idempotency_key,usage_reservation_id,usage_policy_id,payload_digest,
                    reserved_units,reserved_cost,currency,status,executor_worker_id,executor_attempt_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    case.case_id, case.scope.group_id, case.scope.company_id, case.scope.business_id,
                    case.task_id, case.executor_role_id, case.provider_id,
                    case.provider_contract_version, case.service_id, case.tool_id,
                    case.tool_contract_ref, case.invocation_idempotency_key,
                    case.usage_reservation_id, case.usage_policy_id, case.payload_digest,
                    case.reserved_units, str(case.reserved_cost), case.currency, "OPEN",
                    case.executor_worker_id, case.executor_attempt_id,
                ),
            )
            self.connection.commit()
            return case
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    async def get(self, case_id: str, *, scope: Scope):
        row = self.connection.execute(
            """SELECT * FROM tia_reconciliation_cases
               WHERE case_id=? AND group_id=? AND company_id=? AND business_id=?""",
            (case_id, scope.group_id, scope.company_id, scope.business_id),
        ).fetchone()
        if row is None:
            from .usage_overrun import UsageOverrunConflict
            try:
                return await self._overrun_store.get(case_id, scope=scope)
            except UsageOverrunConflict as exc:
                raise ReconciliationNotFound(case_id) from exc
        return self._case_from_row(row)

    async def list_open(self, *, scope: Scope) -> tuple[ReconciliationCase, ...]:
        rows = self.connection.execute(
            """SELECT * FROM tia_reconciliation_cases
               WHERE group_id=? AND company_id=? AND business_id=? AND status='OPEN'
               ORDER BY case_id""",
            (scope.group_id, scope.company_id, scope.business_id),
        ).fetchall()
        standard = tuple(self._case_from_row(row) for row in rows)
        overruns = await self._overrun_store.list_open(scope=scope)
        return standard + overruns

    def _resolve(
        self, case: ReconciliationCase, evidence: VerifiedEvidence, *,
        actor_role_id: str, action: ReconciliationAction,
    ) -> CoordinatedResolution:
        if self.connection.in_transaction:
            raise RuntimeError("reconciliation transaction cannot nest inside another transaction")
        now = datetime.now(timezone.utc).isoformat()
        if evidence.action != action:
            raise ReconciliationStoreConflict("verified evidence action does not match transaction action")
        if (
            evidence.provider_id != case.provider_id
            or evidence.contract_version != case.provider_contract_version
            or evidence.service_id != case.service_id
            or evidence.currency != case.currency
            or not evidence.evidence_digest
            or not evidence.submitted_by
            or not evidence.request_or_attempt_ref
        ):
            raise ReconciliationStoreConflict("verified evidence does not match immutable case identity")
        if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
            if (
                isinstance(evidence.units, bool)
                or not isinstance(evidence.units, int)
                or evidence.units < 0
                or evidence.actual_cost is None
            ):
                raise ReconciliationStoreConflict("settlement evidence has invalid metering")
            verified_cost = Decimal(str(evidence.actual_cost))
            if not verified_cost.is_finite() or verified_cost < 0:
                raise ReconciliationStoreConflict("settlement evidence has invalid cost")
        elif evidence.units is not None or evidence.actual_cost is not None:
            raise ReconciliationStoreConflict("no-execution evidence must not contain metered usage")
        target_case = (
            ReconciliationStatus.RESOLVED_SETTLED
            if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT
            else ReconciliationStatus.RESOLVED_NOT_EXECUTED
        )
        target_invocation = (
            "completed"
            if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT
            else "not_executed"
        )
        target_usage = "SETTLED" if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT else "RELEASED"
        event_id = hashlib.sha256(
            f"{case.case_id}|{action.value}|{evidence.evidence_digest}".encode()
        ).hexdigest()
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            stored = self.connection.execute(
                "SELECT * FROM tia_reconciliation_cases WHERE case_id=?",
                (case.case_id,),
            ).fetchone()
            if stored is None or (
                stored["group_id"], stored["company_id"], stored["business_id"]
            ) != (case.scope.group_id, case.scope.company_id, case.scope.business_id):
                raise ReconciliationNotFound(case.case_id)
            stored_case = self._case_from_row(stored)
            if replace(case, status=stored_case.status) != stored_case:
                raise ReconciliationStoreConflict("caller case differs from immutable stored attempt binding")
            if stored["status"] != "OPEN":
                if (
                    stored["status"] == target_case.value
                    and stored["resolution_action"] == action.value
                    and stored["evidence_digest"] == evidence.evidence_digest
                    and stored["resolved_by"] == actor_role_id
                ):
                    self.connection.commit()
                    return CoordinatedResolution(
                        target_invocation,
                        target_usage, case.usage_reservation_id, target_case.value,
                    )
                raise ReconciliationStoreConflict("case already resolved with a different decision or evidence")
            invocation = self.connection.execute(
                """SELECT group_id,company_id,business_id,payload_digest,status
                   FROM tia_tool_invocations
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=?""",
                (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).fetchone()
            if invocation is None or (
                invocation["group_id"] != case.scope.group_id
                or invocation["company_id"] != case.scope.company_id
                or invocation["business_id"] != case.scope.business_id
                or invocation["payload_digest"] != case.payload_digest
                or invocation["status"] != "outcome_unknown"
            ):
                raise ReconciliationStoreConflict("invocation ledger no longer matches the OPEN case")
            usage = self.connection.execute(
                """SELECT r.*,p.provider_id,p.service_id
                   FROM provider_usage_reservations r
                   JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                   WHERE r.reservation_id=? AND r.business_id=?""",
                (case.usage_reservation_id, case.scope.business_id),
            ).fetchone()
            if usage is None or (
                usage["policy_id"] != case.usage_policy_id
                or usage["provider_id"] != case.provider_id
                or usage["service_id"] != case.service_id
                or usage["currency"] != case.currency
                or usage["units"] != case.reserved_units
                or Decimal(usage["reserved_cost"]) != case.reserved_cost
                or usage["status"] != "RESERVED"
            ):
                raise ReconciliationStoreConflict("usage reservation no longer matches the OPEN case")
            if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
                if evidence.units is None or evidence.actual_cost is None:
                    raise ReconciliationStoreConflict("settlement evidence is missing metering")
                cost = Decimal(str(evidence.actual_cost))
                if evidence.units > case.reserved_units or cost > case.reserved_cost:
                    raise ReconciliationStoreConflict("verified usage exceeds the original reservation")
                updated = self.connection.execute(
                    """UPDATE provider_usage_reservations
                       SET status='SETTLED',actual_units=?,actual_cost=?,settled_at=?
                       WHERE reservation_id=? AND business_id=? AND status='RESERVED'""",
                    (evidence.units, str(cost), now, case.usage_reservation_id, case.scope.business_id),
                ).rowcount
            else:
                updated = self.connection.execute(
                    """UPDATE provider_usage_reservations SET status='RELEASED'
                       WHERE reservation_id=? AND business_id=? AND status='RESERVED'""",
                    (case.usage_reservation_id, case.scope.business_id),
                ).rowcount
            if updated != 1:
                raise ReconciliationPartialFailure("usage reservation compare-and-set failed")
            invocation_updated = self.connection.execute(
                """UPDATE tia_tool_invocations SET status=?
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=? AND status='outcome_unknown'""",
                (target_invocation, case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).rowcount
            if invocation_updated != 1:
                raise ReconciliationPartialFailure("invocation ledger compare-and-set failed")
            case_updated = self.connection.execute(
                """UPDATE tia_reconciliation_cases
                   SET status=?,resolution_action=?,evidence_digest=?,resolved_by=?,resolved_at=?
                   WHERE case_id=? AND status='OPEN'""",
                (target_case.value, action.value, evidence.evidence_digest, actor_role_id, now, case.case_id),
            ).rowcount
            if case_updated != 1:
                raise ReconciliationPartialFailure("reconciliation case compare-and-set failed")
            self.connection.execute(
                """INSERT INTO tia_reconciliation_audit_outbox
                   (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                    action,outcome,evidence_digest,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    event_id, case.case_id, case.scope.group_id, case.scope.company_id,
                    case.scope.business_id, actor_role_id, action.value, target_case.value,
                    evidence.evidence_digest, now,
                ),
            )
            self.connection.commit()
            return CoordinatedResolution(target_invocation, target_usage, case.usage_reservation_id, target_case.value)
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    async def settle_both(
        self, case: ReconciliationCase, evidence: VerifiedEvidence, *, actor_role_id: str,
    ) -> CoordinatedResolution:
        return self._resolve(
            case, evidence, actor_role_id=actor_role_id,
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
        )

    async def release_both(
        self, case: ReconciliationCase, evidence: VerifiedEvidence, *, actor_role_id: str,
    ) -> CoordinatedResolution:
        return self._resolve(
            case, evidence, actor_role_id=actor_role_id,
            action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED,
        )

    async def settle_overrun(self, case, approval, *, actor_role_id: str) -> str:
        return await self._overrun_store.settle_overrun(
            case, approval, actor_role_id=actor_role_id,
        )

    def pending_audit_outbox(self, *, limit: int = 100) -> tuple[dict[str, str], ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.connection.execute(
            """SELECT * FROM tia_reconciliation_audit_outbox
               WHERE delivered_at IS NULL ORDER BY created_at,event_id LIMIT ?""",
            (limit,),
        ).fetchall()
        return tuple(dict(row) for row in rows)

    def audit_outbox_health(self) -> tuple[int, int, datetime | None]:
        """Return payload-free pending/delivered counts and oldest pending time."""
        row = self.connection.execute(
            """SELECT
                SUM(CASE WHEN delivered_at IS NULL THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN delivered_at IS NOT NULL THEN 1 ELSE 0 END) AS delivered_count,
                MIN(CASE WHEN delivered_at IS NULL THEN created_at END) AS oldest_pending_at
            FROM tia_reconciliation_audit_outbox"""
        ).fetchone()
        oldest = row["oldest_pending_at"]
        return (
            int(row["pending_count"] or 0),
            int(row["delivered_count"] or 0),
            datetime.fromisoformat(oldest) if oldest else None,
        )

    def acknowledge_audit_outbox(self, event_id: str, *, delivered_at: datetime | None = None) -> None:
        instant = delivered_at or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("delivered_at must be timezone-aware")
        if self.connection.in_transaction:
            raise RuntimeError("TIA reconciliation audit outbox acknowledgement cannot run inside an active transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            cursor = self.connection.execute(
                """UPDATE tia_reconciliation_audit_outbox SET delivered_at=?
                   WHERE event_id=? AND delivered_at IS NULL""",
                (instant.astimezone(timezone.utc).isoformat(), event_id),
            )
            if cursor.rowcount not in (0, 1):
                raise ReconciliationPartialFailure("audit outbox acknowledgement was not unique")
            self.connection.commit()
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise
