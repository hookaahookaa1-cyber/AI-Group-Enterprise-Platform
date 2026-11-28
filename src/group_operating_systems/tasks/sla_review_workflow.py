"""Governed human review lifecycle for internally generated SLA review cases.

This module records reviewer assignment and evidence-backed dispositions only.
It deliberately does not mutate TaskSLARecord, open incidents, pause clocks or
send notifications. Those effects require separate governed workflows.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from typing import Callable

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from .sla_escalation import SQLiteSLAReviewCaseRepository, SLAReviewCaseError


class SLAReviewWorkflowError(RuntimeError):
    pass


class SLAReviewWorkflowConflict(SLAReviewWorkflowError):
    pass


@dataclass(frozen=True, slots=True)
class SLAReviewCaseWorkflow:
    case_id: str
    business_id: str
    reviewer_employee_id: str | None
    status: str
    reason: str
    evidence_refs: tuple[str, ...]
    updated_at: str
    version: int
    last_idempotency_key: str | None = None
    request_digest: str | None = None


class SQLiteSLAReviewWorkflowRepository:
    """Optimistic workflow ledger; caller owns the transaction."""
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared sqlite3.Connection is required")
        self.db = connection
        self.db.execute("""CREATE TABLE IF NOT EXISTS operations_sla_review_workflows (
            case_id TEXT PRIMARY KEY, business_id TEXT NOT NULL, version INTEGER NOT NULL,
            record_json TEXT NOT NULL)""")

    @staticmethod
    def _encode(item: SLAReviewCaseWorkflow) -> str:
        return json.dumps({
            "case_id": item.case_id, "business_id": item.business_id,
            "reviewer_employee_id": item.reviewer_employee_id, "status": item.status,
            "reason": item.reason, "evidence_refs": list(item.evidence_refs),
            "updated_at": item.updated_at, "version": item.version,
            "last_idempotency_key": item.last_idempotency_key,
            "request_digest": item.request_digest,
        }, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _decode(raw: str) -> SLAReviewCaseWorkflow:
        data = json.loads(raw)
        data["evidence_refs"] = tuple(data["evidence_refs"])
        return SLAReviewCaseWorkflow(**data)

    def get(self, case_id: str) -> SLAReviewCaseWorkflow | None:
        row = self.db.execute(
            "SELECT record_json FROM operations_sla_review_workflows WHERE case_id=?",
            (case_id,),
        ).fetchone()
        return None if row is None else self._decode(row[0])

    def save(self, item: SLAReviewCaseWorkflow, *, expected_version: int | None) -> SLAReviewCaseWorkflow:
        if expected_version is None:
            if item.version != 1:
                raise ValueError("Initial workflow version must be 1")
            try:
                self.db.execute(
                    "INSERT INTO operations_sla_review_workflows VALUES (?,?,?,?)",
                    (item.case_id, item.business_id, item.version, self._encode(item)),
                )
            except sqlite3.IntegrityError as exc:
                raise SLAReviewWorkflowConflict("Review workflow already exists") from exc
            return item
        if item.version != expected_version + 1:
            raise ValueError("Workflow version must advance exactly once")
        cursor = self.db.execute(
            """UPDATE operations_sla_review_workflows SET version=?, record_json=?
               WHERE case_id=? AND business_id=? AND version=?""",
            (item.version, self._encode(item), item.case_id, item.business_id, expected_version),
        )
        if cursor.rowcount != 1:
            raise SLAReviewWorkflowConflict("Review workflow changed concurrently")
        return item


class FoundationGatedSLAReviewerVerifier:
    """Require an active Foundation identity/role assignment before independence checks."""

    def __init__(self, *, foundation_assignment_verifier, independence_verifier,
                 allowed_role_ids: tuple[str, ...]):
        if foundation_assignment_verifier is None or independence_verifier is None:
            raise ValueError("Foundation assignment and independence verifiers are required")
        if (not isinstance(allowed_role_ids, tuple) or not allowed_role_ids
                or any(not isinstance(role, str) or not role.strip() for role in allowed_role_ids)):
            raise ValueError("Explicit Foundation reviewer role IDs are required")
        self.foundation_assignment_verifier = foundation_assignment_verifier
        self.independence_verifier = independence_verifier
        self.allowed_role_ids = tuple(dict.fromkeys(role.strip() for role in allowed_role_ids))

    def verify_independent_reviewer(self, employee, *, task_id, scope):
        if self.foundation_assignment_verifier.has_active_assignment(
            employee, scope=scope, allowed_role_ids=self.allowed_role_ids,
        ) is not True:
            return False
        return self.independence_verifier.verify_independent_reviewer(
            employee, task_id=task_id, scope=scope,
        ) is True


class SLAReviewCaseWorkflowService:
    """Claim and disposition SLA review cases using trusted identity and exact scope."""
    TERMINAL = {"BREACH_CONFIRMED", "NO_BREACH_CONFIRMED"}
    ALLOWED_DECISIONS = TERMINAL | {"MORE_EVIDENCE_REQUIRED", "OWNER_APPROVAL_REQUIRED"}

    def __init__(self, *, context_verifier, authorizer, reviewer_verifier,
                 evidence_verifier, case_repository: SQLiteSLAReviewCaseRepository,
                 workflow_repository: SQLiteSLAReviewWorkflowRepository, audit_sink,
                 transaction_context: Callable[[], object], permission_refs: dict[str, str],
                 clock: Callable[[], str]):
        required = {"claim": "operations.sla.review.claim",
                    "decide": "operations.sla.review.decide"}
        if permission_refs != required:
            raise ValueError("Exact SLA review permission references are required")
        if getattr(case_repository, "db", None) is not getattr(workflow_repository, "db", None):
            raise ValueError("Case and workflow repositories must share one connection")
        if any(x is None for x in (context_verifier, authorizer, reviewer_verifier,
                                   evidence_verifier, audit_sink)):
            raise ValueError("Identity, authorization, reviewer, evidence and audit ports are mandatory")
        if not callable(transaction_context) or not callable(clock):
            raise TypeError("Transaction context and clock are required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.reviewer_verifier = reviewer_verifier
        self.evidence_verifier = evidence_verifier
        self.case_repository = case_repository
        self.workflow_repository = workflow_repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.permission_refs = dict(permission_refs)
        self.clock = clock

    def _trusted(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise SLAReviewWorkflowError("Trusted request context is required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise SLAReviewWorkflowError("Invalid trusted request context")
        return trusted

    @staticmethod
    def _scope(case):
        return Scope(case.group_id, company_id=case.company_id, business_id=case.business_id)

    def _case(self, case_id):
        case = self.case_repository.get(case_id)
        if case is None:
            raise SLAReviewWorkflowError("SLA review case was not found")
        return case

    def _authorize(self, trusted, action, scope):
        self.authorizer.require_scope(trusted.principal.employee_id,
                                      self.permission_refs[action], scope)

    def _initial(self, case):
        return SLAReviewCaseWorkflow(case.case_id, case.business_id, None,
                                     "REVIEW_REQUIRED", "", (), case.first_seen_at, 1)

    def claim(self, context, case_id: str, *, expected_version: int,
              idempotency_key: str, correlation_id: str):
        trusted = self._trusted(context)
        case = self._case(case_id)
        scope = self._scope(case)
        self._authorize(trusted, "claim", scope)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("A claim idempotency key is required")
        if self.reviewer_verifier.verify_independent_reviewer(
            trusted.principal.employee_id, task_id=case.task_id, scope=scope
        ) is not True:
            raise SLAReviewWorkflowError("Reviewer is not independently eligible for this task")
        with self.transaction_context():
            current = self.workflow_repository.get(case_id)
            if current is None:
                current = self._initial(case)
                self.workflow_repository.save(current, expected_version=None)
            if current.version != expected_version:
                if current.reviewer_employee_id == trusted.principal.employee_id and current.last_idempotency_key == idempotency_key:
                    return current
                raise SLAReviewWorkflowConflict("Review case version is stale")
            if current.status not in {"REVIEW_REQUIRED", "MORE_EVIDENCE_REQUIRED"}:
                raise SLAReviewWorkflowError("Review case is not available to claim")
            if current.reviewer_employee_id not in {None, trusted.principal.employee_id}:
                raise SLAReviewWorkflowError("Review case is assigned to another reviewer")
            updated = SLAReviewCaseWorkflow(
                case_id, case.business_id, trusted.principal.employee_id, "IN_REVIEW",
                current.reason, current.evidence_refs, self.clock(), current.version + 1,
                idempotency_key, hashlib.sha256((case_id + trusted.principal.employee_id + idempotency_key).encode()).hexdigest()
            )
            saved = self.workflow_repository.save(updated, expected_version=current.version)
            self.audit_sink.record_sla_review_case_event(
                principal_id=trusted.principal.principal_id, employee_id=trusted.principal.employee_id,
                scope=scope, case_id=case_id, action="sla.review_case.claimed",
                status=saved.status, version=saved.version, correlation_id=correlation_id)
            return saved

    def decide(self, context, case_id: str, *, expected_version: int, decision: str,
               reason: str, evidence_refs: tuple[str, ...], idempotency_key: str,
               correlation_id: str):
        trusted = self._trusted(context)
        case = self._case(case_id)
        scope = self._scope(case)
        self._authorize(trusted, "decide", scope)
        if decision not in self.ALLOWED_DECISIONS:
            raise ValueError("Unsupported SLA review decision")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("A reason is required for every SLA review disposition")
        if not isinstance(evidence_refs, tuple) or not evidence_refs:
            raise ValueError("Evidence references are required for every SLA review disposition")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("A decision idempotency key is required")
        if self.evidence_verifier.verify_sla_review_evidence(
            evidence_refs, case_id=case_id, task_id=case.task_id, scope=scope
        ) is not True:
            raise SLAReviewWorkflowError("SLA review evidence is unverified or outside the exact scope")
        digest = hashlib.sha256(json.dumps({
            "case_id": case_id, "decision": decision, "reason": reason,
            "evidence_refs": evidence_refs, "employee_id": trusted.principal.employee_id,
        }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        with self.transaction_context():
            current = self.workflow_repository.get(case_id)
            if current is not None and current.last_idempotency_key == idempotency_key and current.request_digest == digest:
                return current
            if current is None or current.status != "IN_REVIEW":
                raise SLAReviewWorkflowError("SLA review case must be claimed before disposition")
            if current.version != expected_version:
                raise SLAReviewWorkflowConflict("Review case version is stale")
            if current.reviewer_employee_id != trusted.principal.employee_id:
                raise SLAReviewWorkflowError("Only the assigned reviewer may disposition this case")
            updated = SLAReviewCaseWorkflow(
                case_id, case.business_id, current.reviewer_employee_id, decision,
                reason.strip(), evidence_refs, self.clock(), current.version + 1,
                idempotency_key, digest,
            )
            saved = self.workflow_repository.save(updated, expected_version=current.version)
            self.audit_sink.record_sla_review_case_event(
                principal_id=trusted.principal.principal_id, employee_id=trusted.principal.employee_id,
                scope=scope, case_id=case_id, action="sla.review_case.dispositioned",
                status=saved.status, version=saved.version, decision=decision,
                evidence_count=len(evidence_refs), correlation_id=correlation_id)
            return saved
