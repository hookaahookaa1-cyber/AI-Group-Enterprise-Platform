"""PostgreSQL transaction adapter for TIA provider reconciliation and overruns.

The standard reconciliation case, exact tool-effect record, Group provider
usage reservation and TIA audit outbox share one caller-managed psycopg
connection and transaction. Owner-approved overruns additionally require a
live Foundation approval revalidator on that exact connection; absent proof
fails closed. This module does not compose or activate a runtime.
"""
from __future__ import annotations

import hashlib
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from group_foundation.models import Scope
from .reconciliation import (
    CoordinatedResolution, ReconciliationAction, ReconciliationCase,
    ReconciliationNotFound, ReconciliationPartialFailure, ReconciliationStatus,
    VerifiedEvidence,
)
from .sqlite_reconciliation import ReconciliationStoreConflict
from .usage_overrun import (
    ProviderUsageOverrunCase, UsageOverrunConflict, VerifiedOwnerFinancialApproval,
)


class PostgreSQLTIAUsageOverrunStore:
    _COLUMNS = (
        "case_id,group_id,company_id,business_id,task_id,executor_role_id,provider_id,"
        "provider_contract_version,service_id,tool_id,tool_contract_ref,invocation_idempotency_key,"
        "payload_digest,reservation_id,policy_id,reserved_units,reserved_cost,actual_units,actual_cost,"
        "currency,provider_request_id,provider_receipt_ref,evidence_digest,status,approval_digest,resolved_by,resolved_at"
    )

    def __init__(self, connection: Any, *, invocation_ledger, usage_guard,
                 foundation_approval_revalidator=None) -> None:
        if getattr(invocation_ledger, "connection", None) is not connection:
            raise ValueError("invocation ledger must use the exact overrun connection")
        if getattr(usage_guard, "_connection", None) is not connection:
            raise ValueError("provider usage guard must use the exact overrun connection")
        if foundation_approval_revalidator is not None and getattr(
            foundation_approval_revalidator, "connection", None
        ) is not connection:
            raise ValueError("Foundation approval participant must use the exact TIA settlement connection")
        self.connection = connection
        self.usage_guard = usage_guard
        self.foundation_approval_revalidator = foundation_approval_revalidator

    @staticmethod
    def _from_row(row) -> ProviderUsageOverrunCase:
        return ProviderUsageOverrunCase(
            case_id=row[0], scope=Scope(row[1], row[2], row[3]), task_id=row[4],
            executor_role_id=row[5], provider_id=row[6], provider_contract_version=row[7],
            service_id=row[8], tool_id=row[9], tool_contract_ref=row[10],
            invocation_idempotency_key=row[11], payload_digest=row[12], reservation_id=row[13],
            policy_id=row[14], reserved_units=row[15], reserved_cost=Decimal(row[16]),
            actual_units=row[17], actual_cost=Decimal(row[18]), currency=row[19],
            provider_request_id=row[20], provider_receipt_ref=row[21], evidence_digest=row[22],
            status=row[23],
        )

    def create_open(self, case: ProviderUsageOverrunCase):
        if not isinstance(case, ProviderUsageOverrunCase) or case.status != "OPEN":
            raise ValueError("an OPEN provider usage overrun case is required")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT group_id,company_id,business_id,payload_digest,status
                    FROM tia_tool_invocations
                    WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s FOR UPDATE""",
                    (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                invocation = cur.fetchone()
                if invocation is None or tuple(invocation) != (
                    case.scope.group_id, case.scope.company_id, case.scope.business_id,
                    case.payload_digest, "outcome_unknown",
                ):
                    raise UsageOverrunConflict("invocation ledger does not match the unknown provider attempt")
                cur.execute(
                    """SELECT r.policy_id,r.business_id,r.units,r.reserved_cost,r.currency,r.status,
                              r.actual_units,r.actual_cost,p.provider_id,p.service_id
                    FROM provider_usage_reservations r
                    JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                    WHERE r.reservation_id=%s AND r.business_id=%s FOR UPDATE OF r""",
                    (case.reservation_id, case.scope.business_id),
                )
                usage = cur.fetchone()
                if usage is None or tuple(usage) != (
                    case.policy_id, case.scope.business_id, case.reserved_units, case.reserved_cost,
                    case.currency, "RECONCILIATION_REQUIRED", case.actual_units, case.actual_cost,
                    case.provider_id, case.service_id,
                ):
                    raise UsageOverrunConflict("usage ledger does not match the exact overrun receipt")
                cur.execute(
                    f"INSERT INTO tia_provider_usage_overruns ({self._COLUMNS}) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'OPEN',NULL,NULL,NULL)",
                    (case.case_id, case.scope.group_id, case.scope.company_id, case.scope.business_id,
                     case.task_id, case.executor_role_id, case.provider_id, case.provider_contract_version,
                     case.service_id, case.tool_id, case.tool_contract_ref, case.invocation_idempotency_key,
                     case.payload_digest, case.reservation_id, case.policy_id, case.reserved_units,
                     case.reserved_cost, case.actual_units, case.actual_cost, case.currency,
                     case.provider_request_id, case.provider_receipt_ref, case.evidence_digest),
                )
                now = datetime.now(timezone.utc)
                event_id = hashlib.sha256(
                    f"{case.case_id}|OVERRUN_RECORDED|{case.evidence_digest}".encode()
                ).hexdigest()
                cur.execute(
                    """INSERT INTO tia_reconciliation_audit_outbox
                    (event_id,case_id,group_id,company_id,business_id,actor_role_id,action,outcome,evidence_digest,created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,'PROVIDER_USAGE_OVERRUN','RECONCILIATION_REQUIRED',%s,%s)""",
                    (event_id, case.case_id, case.scope.group_id, case.scope.company_id,
                     case.scope.business_id, case.executor_role_id, case.evidence_digest, now),
                )
        return case

    async def get(self, case_id: str, *, scope: Scope) -> ProviderUsageOverrunCase:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS} FROM tia_provider_usage_overruns "
                    "WHERE case_id=%s AND group_id=%s AND company_id=%s AND business_id=%s",
                    (case_id, scope.group_id, scope.company_id, scope.business_id),
                )
                row = cur.fetchone()
        if row is None:
            raise UsageOverrunConflict("overrun case not found in exact scope")
        return self._from_row(row)

    async def list_open(self, *, scope: Scope) -> tuple[ProviderUsageOverrunCase, ...]:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS} FROM tia_provider_usage_overruns "
                    "WHERE group_id=%s AND company_id=%s AND business_id=%s AND status='OPEN' ORDER BY case_id",
                    (scope.group_id, scope.company_id, scope.business_id),
                )
                rows = cur.fetchall()
        return tuple(self._from_row(row) for row in rows)

    async def settle_overrun(
        self, case: ProviderUsageOverrunCase, approval: VerifiedOwnerFinancialApproval,
        *, actor_role_id: str,
    ) -> str:
        now = datetime.now(timezone.utc)
        approval_digest = approval.evidence_digest
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._COLUMNS} FROM tia_provider_usage_overruns WHERE case_id=%s FOR UPDATE",
                    (case.case_id,),
                )
                stored = cur.fetchone()
                if stored is None or tuple(stored[1:4]) != (
                    case.scope.group_id, case.scope.company_id, case.scope.business_id,
                ):
                    raise UsageOverrunConflict("overrun case scope mismatch")
                stored_case = self._from_row(stored)
                if replace(case, status=stored_case.status) != stored_case:
                    raise UsageOverrunConflict("overrun case immutable binding changed")
                if stored[23] == "RESOLVED_SETTLED":
                    if stored[24] == approval_digest and stored[25] == actor_role_id:
                        return "reconciled_result"
                    raise UsageOverrunConflict("overrun case already resolved with different approval")
                if stored[23] != "OPEN":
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
                    approval.authority != "OWNER" or not approval.owner_subject_id
                    or not approval.approval_ref or not approval.evidence_digest
                    or approval.business_id != case.scope.business_id
                    or approval.reservation_id != case.reservation_id
                    or approval.provider_id != case.provider_id or approval.service_id != case.service_id
                    or approval.currency != case.currency
                    or isinstance(approval.approved_units, bool) or not isinstance(approval.approved_units, int)
                    or approval.approved_units < case.actual_units
                    or not approved_cost.is_finite() or approved_cost < case.actual_cost
                    or approval.expires_at.tzinfo is None
                    or approval.expires_at.astimezone(timezone.utc) <= now
                    or approval.artifact_id != approval.approval_ref
                    or approval.case_id != case.case_id or approval.group_id != case.scope.group_id
                    or approval.company_id != case.scope.company_id or approval.task_id != case.task_id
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
                cur.execute(
                    "SELECT status,payload_digest,group_id,company_id,business_id FROM tia_tool_invocations "
                    "WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s FOR UPDATE",
                    (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                invocation = cur.fetchone()
                if invocation is None or tuple(invocation) != (
                    "outcome_unknown", case.payload_digest, case.scope.group_id,
                    case.scope.company_id, case.scope.business_id,
                ):
                    raise UsageOverrunConflict("invocation ledger is not the exact unresolved attempt")
                cur.execute(
                    """SELECT policy_id,business_id,provider_id,service_id,active,unit_limit,spend_limit,
                              currency FROM provider_usage_policies WHERE policy_id=%s AND business_id=%s FOR UPDATE""",
                    (case.policy_id, case.scope.business_id),
                )
                policy = cur.fetchone()
                if policy is None or (
                    policy[0] != case.policy_id or policy[1] != case.scope.business_id
                    or policy[2] != case.provider_id or policy[3] != case.service_id
                    or policy[4] is not True or policy[7] != case.currency
                ):
                    raise UsageOverrunConflict("provider usage policy is missing, inactive or changed")
                cur.execute(
                    """SELECT units,reserved_cost,status,actual_units,actual_cost
                    FROM provider_usage_reservations WHERE reservation_id=%s AND business_id=%s FOR UPDATE""",
                    (case.reservation_id, case.scope.business_id),
                )
                usage = cur.fetchone()
                if usage is None or tuple(usage) != (
                    case.reserved_units, case.reserved_cost, "RECONCILIATION_REQUIRED",
                    case.actual_units, case.actual_cost,
                ):
                    raise UsageOverrunConflict("usage reservation or exact overrun receipt changed")
                if case.actual_cost > 0:
                    usage_policy = self.usage_guard.get_policy(case.policy_id, business_id=case.scope.business_id)
                    verifier = getattr(self.usage_guard, "_approval_verifier", None)
                    if not usage_policy.paid_usage_approved or verifier is None or verifier(usage_policy) is not True:
                        raise UsageOverrunConflict("live Foundation paid-usage policy approval is not valid")
                cur.execute(
                    """SELECT status,units,reserved_cost,actual_units,actual_cost
                    FROM provider_usage_reservations WHERE policy_id=%s AND reservation_id<>%s FOR UPDATE""",
                    (case.policy_id, case.reservation_id),
                )
                others = cur.fetchall()
                used_units, used_cost = 0, Decimal("0")
                for row in others:
                    if row[0] in ("SETTLED","RECONCILIATION_REQUIRED"):
                        used_units += int(row[3] or 0)
                        used_cost += Decimal(row[4] or 0)
                    elif row[0] == "RESERVED":
                        used_units += int(row[1])
                        used_cost += Decimal(row[2])
                if used_units + case.actual_units > int(policy[5]):
                    raise UsageOverrunConflict("actual units exceed remaining Business policy quota")
                if used_cost + case.actual_cost > Decimal(policy[6]):
                    raise UsageOverrunConflict("actual cost exceeds remaining Business policy budget")
                cur.execute(
                    """UPDATE provider_usage_reservations SET status='SETTLED',settled_at=%s
                    WHERE reservation_id=%s AND business_id=%s AND status='RECONCILIATION_REQUIRED'""",
                    (now, case.reservation_id, case.scope.business_id),
                )
                if cur.rowcount != 1:
                    raise UsageOverrunConflict("usage settlement compare-and-set failed")
                cur.execute(
                    """UPDATE tia_tool_invocations SET status='reconciled_result'
                    WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s AND status='outcome_unknown'""",
                    (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                if cur.rowcount != 1:
                    raise UsageOverrunConflict("invocation settlement compare-and-set failed")
                cur.execute(
                    """UPDATE tia_provider_usage_overruns
                    SET status='RESOLVED_SETTLED',approval_digest=%s,resolved_by=%s,resolved_at=%s
                    WHERE case_id=%s AND status='OPEN'""",
                    (approval_digest, actor_role_id, now, case.case_id),
                )
                if cur.rowcount != 1:
                    raise UsageOverrunConflict("overrun case compare-and-set failed")
                event_id = hashlib.sha256(
                    f"{case.case_id}|OWNER_APPROVED_SETTLEMENT|{approval_digest}".encode()
                ).hexdigest()
                cur.execute(
                    """INSERT INTO tia_reconciliation_audit_outbox
                    (event_id,case_id,group_id,company_id,business_id,actor_role_id,action,outcome,evidence_digest,created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,'OWNER_APPROVED_USAGE_OVERRUN','RESOLVED_SETTLED',%s,%s)""",
                    (event_id, case.case_id, case.scope.group_id, case.scope.company_id,
                     case.scope.business_id, actor_role_id, approval_digest, now),
                )
        return "reconciled_result"


class PostgreSQLTIAReconciliationStore:
    _CASE_COLUMNS = (
        "case_id,group_id,company_id,business_id,task_id,executor_role_id,provider_id,"
        "provider_contract_version,service_id,tool_id,tool_contract_ref,invocation_idempotency_key,"
        "usage_reservation_id,usage_policy_id,payload_digest,reserved_units,reserved_cost,currency,"
        "status,resolution_action,evidence_digest,resolved_by,resolved_at,"
        "executor_worker_id,executor_attempt_id"
    )
    _OUTBOX_COLUMNS = (
        "event_id,case_id,group_id,company_id,business_id,actor_role_id,action,outcome,evidence_digest,created_at,delivered_at"
    )

    def __init__(self, connection: Any, *, invocation_ledger, usage_guard,
                 foundation_approval_revalidator=None) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("a caller-managed psycopg connection is required")
        if getattr(invocation_ledger, "connection", None) is not connection:
            raise ValueError("invocation ledger must use the exact reconciliation connection")
        if getattr(usage_guard, "_connection", None) is not connection:
            raise ValueError("provider usage guard must use the exact reconciliation connection")
        if foundation_approval_revalidator is not None and getattr(
            foundation_approval_revalidator, "connection", None
        ) is not connection:
            raise ValueError("Foundation approval participant must use the exact TIA settlement connection")
        self.connection = connection
        self.invocation_ledger = invocation_ledger
        self.usage_guard = usage_guard
        self._overrun_store = PostgreSQLTIAUsageOverrunStore(
            connection, invocation_ledger=invocation_ledger, usage_guard=usage_guard,
            foundation_approval_revalidator=foundation_approval_revalidator,
        )

    @staticmethod
    def _case_from_row(row) -> ReconciliationCase:
        return ReconciliationCase(
            case_id=row[0], scope=Scope(row[1], row[2], row[3]), task_id=row[4],
            executor_role_id=row[5], provider_id=row[6], provider_contract_version=row[7],
            service_id=row[8], tool_id=row[9], tool_contract_ref=row[10],
            invocation_idempotency_key=row[11], usage_reservation_id=row[12],
            usage_policy_id=row[13], payload_digest=row[14], reserved_units=row[15],
            reserved_cost=Decimal(row[16]), currency=row[17], status=ReconciliationStatus(row[18]),
            executor_worker_id=row[23], executor_attempt_id=row[24],
        )

    def create_open(self, case):
        if isinstance(case, ProviderUsageOverrunCase):
            return self._overrun_store.create_open(case)
        if not isinstance(case, ReconciliationCase) or case.status != ReconciliationStatus.OPEN:
            raise ValueError("only an OPEN ReconciliationCase can be registered")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT group_id,company_id,business_id,payload_digest,status
                    FROM tia_tool_invocations WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s FOR UPDATE""",
                    (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                invocation = cur.fetchone()
                if invocation is None or tuple(invocation) != (
                    case.scope.group_id, case.scope.company_id, case.scope.business_id,
                    case.payload_digest, "outcome_unknown",
                ):
                    raise ReconciliationStoreConflict("invocation identity or outcome does not match the case")
                cur.execute(
                    """SELECT r.policy_id,r.business_id,r.units,r.reserved_cost,r.currency,r.status,
                              p.provider_id,p.service_id
                    FROM provider_usage_reservations r
                    JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                    WHERE r.reservation_id=%s FOR UPDATE OF r""",
                    (case.usage_reservation_id,),
                )
                usage = cur.fetchone()
                if usage is None or tuple(usage) != (
                    case.usage_policy_id, case.scope.business_id, case.reserved_units,
                    case.reserved_cost, case.currency, "RESERVED", case.provider_id, case.service_id,
                ):
                    raise ReconciliationStoreConflict("usage reservation does not match immutable case binding")
                cur.execute(
                    f"INSERT INTO tia_reconciliation_cases ({self._CASE_COLUMNS}) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'OPEN',NULL,NULL,NULL,NULL,%s,%s)",
                    (case.case_id, case.scope.group_id, case.scope.company_id, case.scope.business_id,
                     case.task_id, case.executor_role_id, case.provider_id, case.provider_contract_version,
                     case.service_id, case.tool_id, case.tool_contract_ref, case.invocation_idempotency_key,
                     case.usage_reservation_id, case.usage_policy_id, case.payload_digest,
                     case.reserved_units, case.reserved_cost, case.currency,
                     case.executor_worker_id, case.executor_attempt_id),
                )
        return case

    async def get(self, case_id: str, *, scope: Scope):
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._CASE_COLUMNS} FROM tia_reconciliation_cases "
                    "WHERE case_id=%s AND group_id=%s AND company_id=%s AND business_id=%s",
                    (case_id, scope.group_id, scope.company_id, scope.business_id),
                )
                row = cur.fetchone()
        if row is not None:
            return self._case_from_row(row)
        try:
            return await self._overrun_store.get(case_id, scope=scope)
        except UsageOverrunConflict as exc:
            raise ReconciliationNotFound(case_id) from exc

    async def list_open(self, *, scope: Scope):
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._CASE_COLUMNS} FROM tia_reconciliation_cases "
                    "WHERE group_id=%s AND company_id=%s AND business_id=%s AND status='OPEN' ORDER BY case_id",
                    (scope.group_id, scope.company_id, scope.business_id),
                )
                rows = cur.fetchall()
        standard = tuple(self._case_from_row(row) for row in rows)
        overruns = await self._overrun_store.list_open(scope=scope)
        return standard + overruns

    def _resolve(self, case: ReconciliationCase, evidence: VerifiedEvidence, *,
                 actor_role_id: str, action: ReconciliationAction) -> CoordinatedResolution:
        now = datetime.now(timezone.utc)
        if evidence.action != action:
            raise ReconciliationStoreConflict("verified evidence action does not match transaction action")
        if (
            evidence.provider_id != case.provider_id or evidence.contract_version != case.provider_contract_version
            or evidence.service_id != case.service_id or evidence.currency != case.currency
            or not evidence.evidence_digest or not evidence.submitted_by or not evidence.request_or_attempt_ref
        ):
            raise ReconciliationStoreConflict("verified evidence does not match immutable case identity")
        if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
            if isinstance(evidence.units, bool) or not isinstance(evidence.units, int) or evidence.units < 0 or evidence.actual_cost is None:
                raise ReconciliationStoreConflict("settlement evidence has invalid metering")
            cost = Decimal(str(evidence.actual_cost))
            if not cost.is_finite() or cost < 0:
                raise ReconciliationStoreConflict("settlement evidence has invalid cost")
        elif evidence.units is not None or evidence.actual_cost is not None:
            raise ReconciliationStoreConflict("no-execution evidence must not contain metered usage")
        target_case = ReconciliationStatus.RESOLVED_SETTLED if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT else ReconciliationStatus.RESOLVED_NOT_EXECUTED
        target_invocation = "reconciled_result" if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT else "not_executed"
        target_usage = "SETTLED" if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT else "RELEASED"
        event_id = hashlib.sha256(f"{case.case_id}|{action.value}|{evidence.evidence_digest}".encode()).hexdigest()
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(f"SELECT {self._CASE_COLUMNS} FROM tia_reconciliation_cases WHERE case_id=%s FOR UPDATE", (case.case_id,))
                stored = cur.fetchone()
                if stored is None or tuple(stored[1:4]) != (case.scope.group_id, case.scope.company_id, case.scope.business_id):
                    raise ReconciliationNotFound(case.case_id)
                stored_case = self._case_from_row(stored)
                if replace(case, status=stored_case.status) != stored_case:
                    raise ReconciliationStoreConflict("caller case differs from immutable stored attempt binding")
                if stored[18] != "OPEN":
                    if stored[18] == target_case.value and stored[19] == action.value and stored[20] == evidence.evidence_digest and stored[21] == actor_role_id:
                        return CoordinatedResolution(target_invocation, target_usage, case.usage_reservation_id, target_case.value)
                    raise ReconciliationStoreConflict("case already resolved with a different decision or evidence")
                cur.execute(
                    """SELECT group_id,company_id,business_id,payload_digest,status FROM tia_tool_invocations
                    WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s FOR UPDATE""",
                    (case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                invocation = cur.fetchone()
                if invocation is None or tuple(invocation) != (
                    case.scope.group_id, case.scope.company_id, case.scope.business_id,
                    case.payload_digest, "outcome_unknown",
                ):
                    raise ReconciliationStoreConflict("invocation ledger no longer matches the OPEN case")
                cur.execute(
                    """SELECT r.policy_id,r.business_id,r.units,r.reserved_cost,r.currency,r.status,
                              p.provider_id,p.service_id
                    FROM provider_usage_reservations r JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                    WHERE r.reservation_id=%s AND r.business_id=%s FOR UPDATE OF r""",
                    (case.usage_reservation_id, case.scope.business_id),
                )
                usage = cur.fetchone()
                if usage is None or tuple(usage) != (
                    case.usage_policy_id, case.scope.business_id, case.reserved_units,
                    case.reserved_cost, case.currency, "RESERVED", case.provider_id, case.service_id,
                ):
                    raise ReconciliationStoreConflict("usage reservation no longer matches the OPEN case")
                if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
                    if evidence.units > case.reserved_units or cost > case.reserved_cost:
                        raise ReconciliationStoreConflict("verified usage exceeds the original reservation")
                    cur.execute(
                        """UPDATE provider_usage_reservations SET status='SETTLED',actual_units=%s,actual_cost=%s,settled_at=%s
                        WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'""",
                        (evidence.units, cost, now, case.usage_reservation_id, case.scope.business_id),
                    )
                else:
                    cur.execute(
                        """UPDATE provider_usage_reservations SET status='RELEASED'
                        WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'""",
                        (case.usage_reservation_id, case.scope.business_id),
                    )
                if cur.rowcount != 1:
                    raise ReconciliationPartialFailure("usage reservation compare-and-set failed")
                cur.execute(
                    """UPDATE tia_tool_invocations SET status=%s
                    WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s AND status='outcome_unknown'""",
                    (target_invocation, case.task_id, case.tool_contract_ref, case.invocation_idempotency_key),
                )
                if cur.rowcount != 1:
                    raise ReconciliationPartialFailure("invocation ledger compare-and-set failed")
                cur.execute(
                    """UPDATE tia_reconciliation_cases SET status=%s,resolution_action=%s,evidence_digest=%s,resolved_by=%s,resolved_at=%s
                    WHERE case_id=%s AND status='OPEN'""",
                    (target_case.value, action.value, evidence.evidence_digest, actor_role_id, now, case.case_id),
                )
                if cur.rowcount != 1:
                    raise ReconciliationPartialFailure("reconciliation case compare-and-set failed")
                cur.execute(
                    """INSERT INTO tia_reconciliation_audit_outbox
                    (event_id,case_id,group_id,company_id,business_id,actor_role_id,action,outcome,evidence_digest,created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (event_id, case.case_id, case.scope.group_id, case.scope.company_id, case.scope.business_id,
                     actor_role_id, action.value, target_case.value, evidence.evidence_digest, now),
                )
        return CoordinatedResolution(target_invocation, target_usage, case.usage_reservation_id, target_case.value)

    async def settle_both(self, case: ReconciliationCase, evidence: VerifiedEvidence, *, actor_role_id: str):
        return self._resolve(case, evidence, actor_role_id=actor_role_id, action=ReconciliationAction.SETTLE_CONFIRMED_RESULT)

    async def release_both(self, case: ReconciliationCase, evidence: VerifiedEvidence, *, actor_role_id: str):
        return self._resolve(case, evidence, actor_role_id=actor_role_id, action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED)

    async def settle_overrun(self, case, approval, *, actor_role_id: str):
        return await self._overrun_store.settle_overrun(case, approval, actor_role_id=actor_role_id)

    def pending_audit_outbox(self, *, limit: int = 100) -> tuple[dict[str, object], ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._OUTBOX_COLUMNS} FROM tia_reconciliation_audit_outbox "
                    "WHERE delivered_at IS NULL ORDER BY created_at,event_id LIMIT %s",
                    (limit,),
                )
                rows = cur.fetchall()
        names = self._OUTBOX_COLUMNS.split(",")
        return tuple(dict(zip(names, row)) for row in rows)

    def audit_outbox_health(self) -> tuple[int, int, datetime | None]:
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    """SELECT COUNT(*) FILTER (WHERE delivered_at IS NULL),
                              COUNT(*) FILTER (WHERE delivered_at IS NOT NULL),
                              MIN(created_at) FILTER (WHERE delivered_at IS NULL)
                    FROM tia_reconciliation_audit_outbox"""
                )
                pending, delivered, oldest = cur.fetchone()
        return int(pending or 0), int(delivered or 0), oldest

    def acknowledge_audit_outbox(self, event_id: str, *, delivered_at: datetime | None = None) -> None:
        if self.connection.info.transaction_status != 0:
            raise RuntimeError("TIA reconciliation audit outbox acknowledgement cannot run inside an active transaction")
        instant = delivered_at or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("delivered_at must be timezone-aware")
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute(
                    "UPDATE tia_reconciliation_audit_outbox SET delivered_at=%s "
                    "WHERE event_id=%s AND delivered_at IS NULL",
                    (instant.astimezone(timezone.utc), event_id),
                )
                if cur.rowcount not in (0, 1):
                    raise ReconciliationPartialFailure("audit outbox acknowledgement was not unique")
