"""Atomic SQLite reference adapter for Owner-approved TIA usage overruns."""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

from group_foundation.models import Scope
from .usage_overrun import (
    ProviderUsageOverrunCase, UsageOverrunConflict, VerifiedOwnerFinancialApproval,
)


class SQLiteTIAUsageOverrunStore:
    """Overrun case repository and transaction port over the shared TIA connection."""

    def __init__(
        self, connection: sqlite3.Connection, *, invocation_ledger, usage_guard,
        foundation_approval_revalidator=None,
    ):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("SQLiteTIAUsageOverrunStore cannot initialize schema inside an active transaction")
        if getattr(invocation_ledger, "connection", None) is not connection:
            raise ValueError("invocation ledger must use the exact overrun connection")
        if getattr(usage_guard, "_connection", None) is not connection:
            raise ValueError("usage guard must use the exact overrun connection")
        self.connection = connection
        self.usage_guard = usage_guard
        self.foundation_approval_revalidator = foundation_approval_revalidator
        if foundation_approval_revalidator is not None:
            approval_connection = getattr(foundation_approval_revalidator, "connection", None)
            if approval_connection is None:
                foundation_repository = getattr(foundation_approval_revalidator, "repository", None)
                approval_connection = getattr(foundation_repository, "connection", None)
            if approval_connection is not connection:
                raise ValueError(
                    "Foundation approval participant must use the exact TIA settlement connection"
                )
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tia_provider_usage_overruns (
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
                payload_digest TEXT NOT NULL,
                reservation_id TEXT NOT NULL UNIQUE,
                policy_id TEXT NOT NULL,
                reserved_units INTEGER NOT NULL,
                reserved_cost TEXT NOT NULL,
                actual_units INTEGER NOT NULL,
                actual_cost TEXT NOT NULL,
                currency TEXT NOT NULL,
                provider_request_id TEXT NOT NULL,
                provider_receipt_ref TEXT NOT NULL,
                evidence_digest TEXT NOT NULL,
                status TEXT NOT NULL,
                approval_digest TEXT,
                resolved_by TEXT,
                resolved_at TEXT,
                UNIQUE(task_id, tool_contract_ref, invocation_idempotency_key)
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

    @staticmethod
    def _from_row(row):
        return ProviderUsageOverrunCase(
            case_id=row["case_id"],
            scope=Scope(row["group_id"], row["company_id"], row["business_id"]),
            task_id=row["task_id"], executor_role_id=row["executor_role_id"],
            provider_id=row["provider_id"], provider_contract_version=row["provider_contract_version"],
            service_id=row["service_id"], tool_id=row["tool_id"],
            tool_contract_ref=row["tool_contract_ref"],
            invocation_idempotency_key=row["invocation_idempotency_key"],
            payload_digest=row["payload_digest"], reservation_id=row["reservation_id"],
            policy_id=row["policy_id"], reserved_units=row["reserved_units"],
            reserved_cost=Decimal(row["reserved_cost"]), actual_units=row["actual_units"],
            actual_cost=Decimal(row["actual_cost"]), currency=row["currency"],
            provider_request_id=row["provider_request_id"],
            provider_receipt_ref=row["provider_receipt_ref"],
            evidence_digest=row["evidence_digest"], status=row["status"],
        )

    def create_open(self, case: ProviderUsageOverrunCase):
        if not isinstance(case, ProviderUsageOverrunCase) or case.status != "OPEN":
            raise ValueError("an OPEN provider usage overrun case is required")
        if self.connection.in_transaction:
            raise RuntimeError("overrun case creation cannot nest in another transaction")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            invocation = self.connection.execute(
                """SELECT group_id,company_id,business_id,payload_digest,status
                   FROM tia_tool_invocations
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=?""",
                (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).fetchone()
            if invocation is None or (
                invocation["group_id"], invocation["company_id"], invocation["business_id"],
                invocation["payload_digest"], invocation["status"],
            ) != (
                case.scope.group_id, case.scope.company_id, case.scope.business_id,
                case.payload_digest, "outcome_unknown",
            ):
                raise UsageOverrunConflict("invocation ledger does not match the unknown provider attempt")
            usage = self.connection.execute(
                """SELECT r.*,p.provider_id,p.service_id
                   FROM provider_usage_reservations r
                   JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                   WHERE r.reservation_id=? AND r.business_id=?""",
                (case.reservation_id, case.scope.business_id),
            ).fetchone()
            if usage is None or (
                usage["policy_id"] != case.policy_id
                or usage["provider_id"] != case.provider_id
                or usage["service_id"] != case.service_id
                or usage["currency"] != case.currency
                or usage["units"] != case.reserved_units
                or Decimal(usage["reserved_cost"]) != case.reserved_cost
                or usage["status"] != "RECONCILIATION_REQUIRED"
                or usage["actual_units"] != case.actual_units
                or Decimal(usage["actual_cost"]) != case.actual_cost
            ):
                raise UsageOverrunConflict("usage ledger does not match the exact overrun receipt")
            self.connection.execute(
                """INSERT INTO tia_provider_usage_overruns
                   (case_id,group_id,company_id,business_id,task_id,executor_role_id,
                    provider_id,provider_contract_version,service_id,tool_id,tool_contract_ref,
                    invocation_idempotency_key,payload_digest,reservation_id,policy_id,
                    reserved_units,reserved_cost,actual_units,actual_cost,currency,
                    provider_request_id,provider_receipt_ref,evidence_digest,status)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    case.case_id, case.scope.group_id, case.scope.company_id, case.scope.business_id,
                    case.task_id, case.executor_role_id, case.provider_id,
                    case.provider_contract_version, case.service_id, case.tool_id,
                    case.tool_contract_ref, case.invocation_idempotency_key, case.payload_digest,
                    case.reservation_id, case.policy_id, case.reserved_units,
                    str(case.reserved_cost), case.actual_units, str(case.actual_cost), case.currency,
                    case.provider_request_id, case.provider_receipt_ref, case.evidence_digest, "OPEN",
                ),
            )
            now = datetime.now(timezone.utc).isoformat()
            event_id = hashlib.sha256(f"{case.case_id}|OVERRUN_RECORDED|{case.evidence_digest}".encode()).hexdigest()
            self.connection.execute(
                """INSERT INTO tia_reconciliation_audit_outbox
                   (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                    action,outcome,evidence_digest,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    event_id, case.case_id, case.scope.group_id, case.scope.company_id,
                    case.scope.business_id, case.executor_role_id, "PROVIDER_USAGE_OVERRUN",
                    "RECONCILIATION_REQUIRED", case.evidence_digest, now,
                ),
            )
            self.connection.commit()
            return case
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    async def get(self, case_id: str, *, scope: Scope) -> ProviderUsageOverrunCase:
        row = self.connection.execute(
            """SELECT * FROM tia_provider_usage_overruns
               WHERE case_id=? AND group_id=? AND company_id=? AND business_id=?""",
            (case_id, scope.group_id, scope.company_id, scope.business_id),
        ).fetchone()
        if row is None:
            raise UsageOverrunConflict("overrun case not found in exact scope")
        return self._from_row(row)

    async def list_open(self, *, scope: Scope) -> tuple[ProviderUsageOverrunCase, ...]:
        rows = self.connection.execute(
            """SELECT * FROM tia_provider_usage_overruns
               WHERE group_id=? AND company_id=? AND business_id=? AND status='OPEN'
               ORDER BY case_id""",
            (scope.group_id, scope.company_id, scope.business_id),
        ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    async def settle_overrun(
        self, case: ProviderUsageOverrunCase, approval: VerifiedOwnerFinancialApproval,
        *, actor_role_id: str,
    ) -> str:
        if self.connection.in_transaction:
            raise RuntimeError("overrun settlement cannot nest in another transaction")
        now = datetime.now(timezone.utc)
        approval_digest = approval.evidence_digest
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            stored = self.connection.execute(
                "SELECT * FROM tia_provider_usage_overruns WHERE case_id=?",
                (case.case_id,),
            ).fetchone()
            if stored is None or (
                stored["group_id"], stored["company_id"], stored["business_id"],
            ) != (case.scope.group_id, case.scope.company_id, case.scope.business_id):
                raise UsageOverrunConflict("overrun case scope mismatch")
            stored_case = self._from_row(stored)
            if replace(case, status=stored_case.status) != stored_case:
                raise UsageOverrunConflict("overrun case immutable binding changed")
            if stored["status"] == "RESOLVED_SETTLED":
                if stored["approval_digest"] == approval_digest and stored["resolved_by"] == actor_role_id:
                    self.connection.commit()
                    return "reconciled_result"
                raise UsageOverrunConflict("overrun case already resolved with different approval")
            if stored["status"] != "OPEN":
                raise UsageOverrunConflict("overrun case is not OPEN")
            if (
                self.foundation_approval_revalidator is None
                or self.foundation_approval_revalidator.revalidate(approval, case) is not True
            ):
                raise UsageOverrunConflict(
                    "live Foundation Owner approval could not be revalidated inside the settlement transaction"
                )
            approved_cost = Decimal(str(approval.approved_cost))
            if (
                approval.authority != "OWNER"
                or not approval.owner_subject_id
                or not approval.approval_ref
                or not approval.evidence_digest
                or approval.business_id != case.scope.business_id
                or approval.reservation_id != case.reservation_id
                or approval.provider_id != case.provider_id
                or approval.service_id != case.service_id
                or approval.currency != case.currency
                or isinstance(approval.approved_units, bool)
                or not isinstance(approval.approved_units, int)
                or approval.approved_units < case.actual_units
                or not approved_cost.is_finite()
                or approved_cost < case.actual_cost
                or approval.expires_at.tzinfo is None
                or approval.expires_at.astimezone(timezone.utc) <= now
                or approval.artifact_id != approval.approval_ref
                or approval.case_id != case.case_id
                or approval.group_id != case.scope.group_id
                or approval.company_id != case.scope.company_id
                or approval.task_id != case.task_id
                or approval.executor_role_id != case.executor_role_id
                or approval.provider_contract_version != case.provider_contract_version
                or approval.tool_id != case.tool_id
                or approval.tool_contract_version != case.provider_contract_version
                or approval.tool_contract_ref != case.tool_contract_ref
                or approval.idempotency_key != case.invocation_idempotency_key
                or approval.payload_digest != case.payload_digest
                or approval.receipt_digest != case.evidence_digest
                or approval.reserved_units != case.reserved_units
                or Decimal(str(approval.reserved_cost)) != case.reserved_cost
                or approval.actual_units != case.actual_units
                or Decimal(str(approval.actual_cost)) != case.actual_cost
                or approval.approved_max_units != approval.approved_units
                or Decimal(str(approval.approved_max_cost)) != approved_cost
            ):
                raise UsageOverrunConflict("Owner approval does not cover this exact live overrun")
            invocation = self.connection.execute(
                """SELECT status,payload_digest,group_id,company_id,business_id
                   FROM tia_tool_invocations
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=?""",
                (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).fetchone()
            if invocation is None or (
                invocation["status"] != "outcome_unknown"
                or invocation["payload_digest"] != case.payload_digest
                or invocation["group_id"] != case.scope.group_id
                or invocation["company_id"] != case.scope.company_id
                or invocation["business_id"] != case.scope.business_id
            ):
                raise UsageOverrunConflict("invocation ledger is not the exact unresolved attempt")
            usage = self.connection.execute(
                """SELECT r.*,p.provider_id,p.service_id,p.active,p.unit_limit,p.spend_limit,
                          p.paid_usage_approved,p.currency AS policy_currency
                   FROM provider_usage_reservations r
                   JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                   WHERE r.reservation_id=? AND r.business_id=?""",
                (case.reservation_id, case.scope.business_id),
            ).fetchone()
            if usage is None or (
                usage["status"] != "RECONCILIATION_REQUIRED"
                or usage["policy_id"] != case.policy_id
                or usage["provider_id"] != case.provider_id
                or usage["service_id"] != case.service_id
                or usage["actual_units"] != case.actual_units
                or Decimal(usage["actual_cost"]) != case.actual_cost
                or usage["currency"] != case.currency
                or not usage["active"]
                or usage["policy_currency"] != case.currency
            ):
                raise UsageOverrunConflict("usage reservation or active policy changed")
            if case.actual_cost > 0:
                verifier = getattr(self.usage_guard, "_approval_verifier", None)
                policy = self.usage_guard.get_policy(case.policy_id, business_id=case.scope.business_id)
                if not policy.paid_usage_approved or verifier is None or verifier(policy) is not True:
                    raise UsageOverrunConflict("live Foundation paid-usage policy approval is not valid")
            other = self.connection.execute(
                """SELECT status,units,reserved_cost,actual_units,actual_cost
                   FROM provider_usage_reservations
                   WHERE policy_id=? AND reservation_id<>?""",
                (case.policy_id, case.reservation_id),
            ).fetchall()
            used_units = 0
            used_cost = Decimal("0")
            for row in other:
                if row["status"] in {"SETTLED", "RECONCILIATION_REQUIRED"}:
                    used_units += int(row["actual_units"] or 0)
                    used_cost += Decimal(row["actual_cost"] or "0")
                elif row["status"] == "RESERVED":
                    used_units += int(row["units"])
                    used_cost += Decimal(row["reserved_cost"])
            if used_units + case.actual_units > int(usage["unit_limit"]):
                raise UsageOverrunConflict("actual units exceed remaining Business policy quota")
            if used_cost + case.actual_cost > Decimal(usage["spend_limit"]):
                raise UsageOverrunConflict("actual cost exceeds remaining Business policy budget")
            changed = self.connection.execute(
                """UPDATE provider_usage_reservations
                   SET status='SETTLED',settled_at=?
                   WHERE reservation_id=? AND business_id=? AND status='RECONCILIATION_REQUIRED'""",
                (now.isoformat(), case.reservation_id, case.scope.business_id),
            ).rowcount
            if changed != 1:
                raise UsageOverrunConflict("usage settlement compare-and-set failed")
            changed = self.connection.execute(
                """UPDATE tia_tool_invocations SET status='reconciled_result'
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=? AND status='outcome_unknown'""",
                (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
            ).rowcount
            if changed != 1:
                raise UsageOverrunConflict("invocation settlement compare-and-set failed")
            changed = self.connection.execute(
                """UPDATE tia_provider_usage_overruns
                   SET status='RESOLVED_SETTLED',approval_digest=?,resolved_by=?,resolved_at=?
                   WHERE case_id=? AND status='OPEN'""",
                (approval_digest, actor_role_id, now.isoformat(), case.case_id),
            ).rowcount
            if changed != 1:
                raise UsageOverrunConflict("overrun case compare-and-set failed")
            event_id = hashlib.sha256(
                f"{case.case_id}|OWNER_APPROVED_SETTLEMENT|{approval_digest}".encode()
            ).hexdigest()
            self.connection.execute(
                """INSERT INTO tia_reconciliation_audit_outbox
                   (event_id,case_id,group_id,company_id,business_id,actor_role_id,
                    action,outcome,evidence_digest,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (
                    event_id, case.case_id, case.scope.group_id, case.scope.company_id,
                    case.scope.business_id, actor_role_id, "OWNER_APPROVED_USAGE_OVERRUN",
                    "RESOLVED_SETTLED", approval_digest, now.isoformat(),
                ),
            )
            self.connection.commit()
            return "reconciled_result"
        except BaseException:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise
