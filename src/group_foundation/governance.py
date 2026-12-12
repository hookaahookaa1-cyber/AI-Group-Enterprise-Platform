"""Decision and policy governance use cases for the Holding Foundation.

Decision lifecycle is deliberately separate from ApprovalRecord: an approval is
an authorization event; a decision is a versioned governed business record.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .repository import AuditEvent


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DecisionStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEFERRED = "deferred"
    SUPERSEDED = "superseded"
    WITHDRAWN = "withdrawn"


class PolicyStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"
    RETIRED = "retired"


@dataclass(frozen=True, slots=True)
class DecisionRecord:
    decision_id: str
    version: int
    decision_type: str
    status: DecisionStatus
    scope_key: str
    requester_id: str
    preparer_id: str
    content: str
    rationale: str
    reviewer_id: str | None = None
    approver_id: str | None = None
    evidence_refs: tuple[str, ...] = ()
    linked_requirement_ids: tuple[str, ...] = ()
    effective_at: str | None = None
    expires_at: str | None = None
    review_at: str | None = None
    supersedes_decision_id: str | None = None
    created_at: str = ""
    updated_at: str = ""


@dataclass(frozen=True, slots=True)
class PolicyRecord:
    policy_id: str
    version: int
    title: str
    status: PolicyStatus
    scope_key: str
    owner_id: str
    statement: str
    rationale: str
    effective_at: str | None = None
    expires_at: str | None = None
    review_at: str | None = None
    supersedes_policy_id: str | None = None
    created_at: str = ""
    updated_at: str = ""


_DECISION_TRANSITIONS = {
    DecisionStatus.DRAFT: {DecisionStatus.SUBMITTED, DecisionStatus.WITHDRAWN},
    DecisionStatus.SUBMITTED: {DecisionStatus.UNDER_REVIEW, DecisionStatus.WITHDRAWN},
    DecisionStatus.UNDER_REVIEW: {DecisionStatus.APPROVED, DecisionStatus.REJECTED, DecisionStatus.DEFERRED, DecisionStatus.WITHDRAWN},
    DecisionStatus.APPROVED: {DecisionStatus.SUPERSEDED},
    DecisionStatus.REJECTED: set(),
    DecisionStatus.DEFERRED: {DecisionStatus.SUBMITTED, DecisionStatus.WITHDRAWN},
    DecisionStatus.SUPERSEDED: set(),
    DecisionStatus.WITHDRAWN: set(),
}


class DecisionPolicyService:
    def __init__(self, repository, owner_id: str = "OWNER") -> None:
        self.repository = repository
        self.owner_id = owner_id
        # Compatibility for the in-memory reference adapter.
        if not hasattr(repository, "decisions"):
            repository.decisions = {}
        if not hasattr(repository, "policies"):
            repository.policies = {}

    def _validate_scope(self, scope_key: str) -> None:
        try:
            kind, record_id = scope_key.split(":", 1)
        except ValueError as exc:
            raise InvalidRecordError("Scope must be group:<id>, company:<id>, or business:<id>") from exc
        if not record_id or kind not in {"group", "company", "business"}:
            raise RecordNotFoundError(f"Governance scope does not exist: {scope_key}")
        getter = getattr(self.repository, f"get_{kind}", None)
        if callable(getter):
            exists = getter(record_id) is not None
        else:
            registries = {"group": self.repository.groups, "company": self.repository.companies,
                          "business": self.repository.businesses}
            exists = record_id in registries[kind]
        if not exists:
            raise RecordNotFoundError(f"Governance scope does not exist: {scope_key}")

    def create_decision(self, *, decision_id: str, decision_type: str, scope_key: str,
                        requester_id: str, preparer_id: str, content: str, rationale: str,
                        evidence_refs=(), linked_requirement_ids=(), effective_at=None,
                        expires_at=None, review_at=None, supersedes_decision_id=None) -> DecisionRecord:
        self._validate_scope(scope_key)
        required = (decision_id, decision_type, requester_id, preparer_id, content, rationale)
        if any(not str(value).strip() for value in required):
            raise InvalidRecordError("Decision ID, type, requester, preparer, content and rationale are required")
        if self._get_decision(decision_id) is not None:
            raise DuplicateRecordError(f"Decision already exists: {decision_id}")
        version = 1
        if supersedes_decision_id:
            previous = self._get_decision(supersedes_decision_id)
            if previous is None:
                raise RecordNotFoundError(f"Superseded decision not found: {supersedes_decision_id}")
            if previous.status != DecisionStatus.APPROVED or previous.scope_key != scope_key:
                raise InvalidRecordError("Only an approved decision in the same scope can be superseded")
            version = previous.version + 1
        now = utc_now()
        record = DecisionRecord(decision_id, version, decision_type, DecisionStatus.DRAFT, scope_key,
            requester_id, preparer_id, content, rationale, evidence_refs=tuple(evidence_refs),
            linked_requirement_ids=tuple(linked_requirement_ids), effective_at=effective_at,
            expires_at=expires_at, review_at=review_at, supersedes_decision_id=supersedes_decision_id, created_at=now, updated_at=now)
        with self.repository.transaction():
            self.repository.add_decision(record)
            self._audit("decision.create", "decision", decision_id, scope_key, requester_id, "created")
        return record

    def _owner_employee_ids(self) -> set[str]:
        """Resolve workforce employees linked to the reserved Owner principal."""
        resolver = getattr(self.repository, "list_owner_employee_ids", None)
        if callable(resolver):
            return set(resolver(self.owner_id))
        return {
            identity.employee_id
            for identity in self.repository.identities.values()
            if identity.identity_id == self.owner_id
        }

    def _get_decision(self, decision_id: str):
        getter = getattr(self.repository, "get_decision", None)
        return getter(decision_id) if callable(getter) else self.repository.decisions.get(decision_id)

    def _get_policy(self, policy_id: str):
        getter = getattr(self.repository, "get_policy", None)
        return getter(policy_id) if callable(getter) else self.repository.policies.get(policy_id)

    def transition_decision(self, decision_id: str, *, target: DecisionStatus | str,
                            actor_id: str, rationale: str = "", reviewer_id: str | None = None) -> DecisionRecord:
        record = self._get_decision(decision_id)
        if record is None:
            raise RecordNotFoundError(f"Decision not found: {decision_id}")
        target = DecisionStatus(target)
        if target not in _DECISION_TRANSITIONS[record.status]:
            raise InvalidRecordError(f"Invalid decision transition: {record.status.value} -> {target.value}")
        if target in {DecisionStatus.APPROVED, DecisionStatus.REJECTED}:
            if actor_id != self.owner_id:
                raise AccessDeniedError("Final decision approval/rejection requires explicit Owner authority")
            owner_employee_ids = self._owner_employee_ids()
            if record.preparer_id in owner_employee_ids or record.reviewer_id in owner_employee_ids:
                raise AccessDeniedError(
                    "The Owner-linked workforce employee cannot prepare or review a decision finalized by the Owner"
                )
        if target == DecisionStatus.UNDER_REVIEW:
            if not actor_id.strip():
                raise InvalidRecordError("A reviewer must be identified before review")
            if reviewer_id is not None and reviewer_id != actor_id:
                raise AccessDeniedError("Reviewer identity must match the authenticated acting principal")
            if actor_id == record.preparer_id:
                raise AccessDeniedError("The decision preparer cannot review the same decision")
        if target == DecisionStatus.APPROVED:
            if actor_id in {record.preparer_id, record.reviewer_id}:
                raise AccessDeniedError("The decision approver must be independent from preparer and reviewer")
            if not record.reviewer_id:
                raise InvalidRecordError("A decision must complete independent review before Owner approval")
        if target in {DecisionStatus.REJECTED, DecisionStatus.DEFERRED, DecisionStatus.WITHDRAWN} and not rationale.strip():
            raise InvalidRecordError("A reason is required for rejection, deferral or withdrawal")
        from dataclasses import replace
        now = utc_now()
        updated = replace(record, status=target, updated_at=now,
            reviewer_id=(reviewer_id or actor_id) if target == DecisionStatus.UNDER_REVIEW else record.reviewer_id,
            approver_id=actor_id if target == DecisionStatus.APPROVED else record.approver_id,
            rationale=(rationale if rationale else record.rationale))
        with self.repository.transaction():
            self.repository.update_decision(updated)
            self._audit("decision.transition", "decision", decision_id, record.scope_key,
                        actor_id, target.value, rationale)
        return updated

    def create_policy(self, *, policy_id: str, title: str, scope_key: str, owner_id: str,
                      statement: str, rationale: str, effective_at=None, expires_at=None,
                      review_at=None, supersedes_policy_id=None) -> PolicyRecord:
        self._validate_scope(scope_key)
        if not all(str(v).strip() for v in (policy_id, title, owner_id, statement, rationale)):
            raise InvalidRecordError("Policy ID, title, owner, statement and rationale are required")
        if self._get_policy(policy_id) is not None:
            raise DuplicateRecordError(f"Policy already exists: {policy_id}")
        version = 1
        if supersedes_policy_id:
            previous = self._get_policy(supersedes_policy_id)
            if previous is None:
                raise RecordNotFoundError(f"Superseded policy not found: {supersedes_policy_id}")
            if previous.status != PolicyStatus.RETIRED or previous.scope_key != scope_key:
                raise InvalidRecordError("Only a retired policy in the same scope can be superseded")
            version = previous.version + 1
        now = utc_now()
        record = PolicyRecord(policy_id, version, title, PolicyStatus.DRAFT, scope_key, owner_id,
            statement, rationale, effective_at, expires_at, review_at, supersedes_policy_id, created_at=now, updated_at=now)
        with self.repository.transaction():
            self.repository.add_policy(record)
            self._audit("policy.create", "policy", policy_id, scope_key, owner_id, "created")
        return record

    def transition_policy(self, policy_id: str, *, target: PolicyStatus | str,
                          actor_id: str, rationale: str = "") -> PolicyRecord:
        record = self._get_policy(policy_id)
        if record is None:
            raise RecordNotFoundError(f"Policy not found: {policy_id}")
        target = PolicyStatus(target)
        allowed = {PolicyStatus.DRAFT: {PolicyStatus.ACTIVE, PolicyStatus.RETIRED},
                   PolicyStatus.ACTIVE: {PolicyStatus.INACTIVE, PolicyStatus.RETIRED},
                   PolicyStatus.INACTIVE: {PolicyStatus.ACTIVE, PolicyStatus.RETIRED},
                   PolicyStatus.RETIRED: set()}
        if target not in allowed[record.status]:
            raise InvalidRecordError(f"Invalid policy transition: {record.status.value} -> {target.value}")
        if actor_id != self.owner_id:
            raise AccessDeniedError("Policy activation and lifecycle changes require explicit Owner authority")
        if target in {PolicyStatus.INACTIVE, PolicyStatus.RETIRED} and not rationale.strip():
            raise InvalidRecordError("A reason is required to deactivate or retire a policy")
        from dataclasses import replace
        updated = replace(record, status=target, updated_at=utc_now(),
                          rationale=rationale if rationale else record.rationale)
        with self.repository.transaction():
            self.repository.update_policy(updated)
            self._audit("policy.transition", "policy", policy_id, record.scope_key,
                        actor_id, target.value, rationale)
        return updated

    def _audit(self, action, resource_type, resource_id, scope_key, actor_id, outcome, reason=""):
        self.repository.append_audit(AuditEvent(
            event_id=f"audit:{uuid4().hex}", actor_id=actor_id, action=action,
            resource_type=resource_type, resource_id=resource_id, scope_key=scope_key,
            outcome=outcome, reason=reason,
        ))
