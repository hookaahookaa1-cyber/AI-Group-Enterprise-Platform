"""Pure state machine for virtual department catalog approval.

This policy is intentionally independent of authentication, Foundation grants,
persistence, task creation and runtime activation. Those controls belong in a
separately composed application service.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from enum import StrEnum

from group_foundation.models import Scope


class CatalogApprovalError(ValueError):
    """Raised when a catalog approval transition violates the approved policy."""


class CatalogApprovalStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    AWAITING_APPROVALS = "awaiting_approvals"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True, slots=True)
class CatalogApprovalCase:
    """Approval record bound to one immutable package version and content digest."""

    case_id: str
    package_ref: str
    package_fingerprint: str
    department_id: str
    scope: Scope
    preparer_principal_id: str
    status: CatalogApprovalStatus
    created_at: str
    updated_at: str
    submitted_at: str | None = None
    reviewer_principal_id: str | None = None
    reviewer_outcome: str | None = None
    reviewer_reason: str = ""
    ceo_principal_id: str | None = None
    ceo_outcome: str | None = None
    ceo_reason: str = ""
    department_director_principal_id: str | None = None
    department_director_outcome: str | None = None
    department_director_reason: str = ""
    rejected_by_principal_id: str | None = None
    rejection_reason: str = ""
    withdrawn_by_principal_id: str | None = None
    withdrawal_reason: str = ""

    def __post_init__(self) -> None:
        for name in (
            "case_id", "package_ref", "department_id", "preparer_principal_id",
            "created_at", "updated_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise CatalogApprovalError(f"{name} is required")
            object.__setattr__(self, name, value.strip())
        if not isinstance(self.scope, Scope):
            raise CatalogApprovalError("A Foundation scope is required")
        if not isinstance(self.package_fingerprint, str) or not re.fullmatch(
            r"[0-9a-f]{64}", self.package_fingerprint
        ):
            raise CatalogApprovalError("package_fingerprint must be a lowercase SHA-256 hex digest")
        object.__setattr__(self, "status", CatalogApprovalStatus(self.status))
        for name in (
            "reviewer_principal_id", "ceo_principal_id",
            "department_director_principal_id", "rejected_by_principal_id",
            "withdrawn_by_principal_id",
        ):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise CatalogApprovalError(f"{name} must be non-empty when supplied")
        for name in ("reviewer_outcome", "ceo_outcome", "department_director_outcome"):
            value = getattr(self, name)
            if value not in (None, "approved", "rejected"):
                raise CatalogApprovalError(f"{name} must be approved or rejected")
        if self.status == CatalogApprovalStatus.DRAFT and self.submitted_at is not None:
            raise CatalogApprovalError("Draft cases cannot have a submission timestamp")
        if self.status != CatalogApprovalStatus.DRAFT and self.status != CatalogApprovalStatus.WITHDRAWN:
            if self.submitted_at is None:
                raise CatalogApprovalError("Submitted cases require submitted_at")
        if self.status in {
            CatalogApprovalStatus.AWAITING_APPROVALS, CatalogApprovalStatus.APPROVED
        } and self.reviewer_outcome != "approved":
            raise CatalogApprovalError("CEO and Department Director approvals require an approved independent review")
        if self.status == CatalogApprovalStatus.APPROVED:
            if self.ceo_outcome != "approved" or self.department_director_outcome != "approved":
                raise CatalogApprovalError("Approved cases require both CEO and Department Director approvals")
        if self.status == CatalogApprovalStatus.REJECTED:
            if not self.rejected_by_principal_id or not self.rejection_reason.strip():
                raise CatalogApprovalError("Rejected cases require an actor and reason")
        if self.status == CatalogApprovalStatus.WITHDRAWN:
            if not self.withdrawn_by_principal_id or not self.withdrawal_reason.strip():
                raise CatalogApprovalError("Withdrawn cases require an actor and reason")
        if self.reviewer_principal_id == self.preparer_principal_id:
            raise CatalogApprovalError("The independent reviewer must be distinct from the preparer")
        if self.ceo_principal_id is not None and self.ceo_principal_id in {
            self.preparer_principal_id, self.reviewer_principal_id,
        }:
            raise CatalogApprovalError("The CEO must be distinct from the preparer and independent reviewer")
        if self.department_director_principal_id is not None and self.department_director_principal_id in {
            self.reviewer_principal_id, self.ceo_principal_id,
        }:
            raise CatalogApprovalError(
                "The Department Director must be distinct from the independent reviewer and CEO"
            )


def _actor(actor_principal_id: str) -> str:
    if not isinstance(actor_principal_id, str) or not actor_principal_id.strip():
        raise CatalogApprovalError("A trusted actor principal ID is required")
    return actor_principal_id.strip()


def submit_catalog_approval(
    case: CatalogApprovalCase, *, actor_principal_id: str, occurred_at: str,
) -> CatalogApprovalCase:
    actor = _actor(actor_principal_id)
    if case.status != CatalogApprovalStatus.DRAFT:
        raise CatalogApprovalError("Only Draft catalog approval cases may be submitted")
    if actor != case.preparer_principal_id:
        raise CatalogApprovalError("Only the registered preparer may submit this case")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise CatalogApprovalError("A submission timestamp is required")
    return replace(
        case, status=CatalogApprovalStatus.IN_REVIEW,
        submitted_at=occurred_at, updated_at=occurred_at,
    )


def record_independent_catalog_review(
    case: CatalogApprovalCase, *, reviewer_principal_id: str,
    approved: bool, reason: str, occurred_at: str,
) -> CatalogApprovalCase:
    reviewer = _actor(reviewer_principal_id)
    if case.status != CatalogApprovalStatus.IN_REVIEW:
        raise CatalogApprovalError("Only submitted cases awaiting review may be reviewed")
    if reviewer == case.preparer_principal_id:
        raise CatalogApprovalError("The preparer cannot independently review their own package")
    if not isinstance(approved, bool):
        raise CatalogApprovalError("Review outcome must be an explicit boolean")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise CatalogApprovalError("A review timestamp is required")
    if not approved:
        if not isinstance(reason, str) or not reason.strip():
            raise CatalogApprovalError("A review rejection requires a reason")
        return replace(
            case, status=CatalogApprovalStatus.REJECTED,
            reviewer_principal_id=reviewer, reviewer_outcome="rejected",
            reviewer_reason=reason.strip(), rejected_by_principal_id=reviewer,
            rejection_reason=reason.strip(), updated_at=occurred_at,
        )
    return replace(
        case, status=CatalogApprovalStatus.AWAITING_APPROVALS,
        reviewer_principal_id=reviewer, reviewer_outcome="approved",
        reviewer_reason=reason.strip() if isinstance(reason, str) else "",
        updated_at=occurred_at,
    )


def record_ceo_catalog_approval(
    case: CatalogApprovalCase, *, ceo_principal_id: str,
    approved: bool, reason: str, occurred_at: str,
) -> CatalogApprovalCase:
    ceo = _actor(ceo_principal_id)
    if case.status != CatalogApprovalStatus.AWAITING_APPROVALS:
        raise CatalogApprovalError("CEO approval requires an approved independent review")
    if case.ceo_outcome is not None:
        raise CatalogApprovalError("CEO decision has already been recorded")
    if not isinstance(approved, bool):
        raise CatalogApprovalError("CEO outcome must be an explicit boolean")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise CatalogApprovalError("CEO decision timestamp is required")
    if not approved and (not isinstance(reason, str) or not reason.strip()):
        raise CatalogApprovalError("CEO rejection requires a reason")
    if ceo in {
        case.preparer_principal_id, case.reviewer_principal_id,
        case.department_director_principal_id,
    }:
        raise CatalogApprovalError("CEO must be a distinct active principal")
    if not approved:
        return replace(
            case, status=CatalogApprovalStatus.REJECTED,
            ceo_principal_id=ceo, ceo_outcome="rejected",
            ceo_reason=reason.strip(), rejected_by_principal_id=ceo,
            rejection_reason=reason.strip(), updated_at=occurred_at,
        )
    status = (
        CatalogApprovalStatus.APPROVED
        if case.department_director_outcome == "approved"
        else CatalogApprovalStatus.AWAITING_APPROVALS
    )
    return replace(
        case, status=status, ceo_principal_id=ceo, ceo_outcome="approved",
        ceo_reason=reason.strip() if isinstance(reason, str) else "",
        updated_at=occurred_at,
    )


def record_department_director_catalog_approval(
    case: CatalogApprovalCase, *, department_director_principal_id: str,
    approved: bool, reason: str, occurred_at: str,
) -> CatalogApprovalCase:
    director = _actor(department_director_principal_id)
    if case.status != CatalogApprovalStatus.AWAITING_APPROVALS:
        raise CatalogApprovalError("Department Director approval requires an approved independent review")
    if case.department_director_outcome is not None:
        raise CatalogApprovalError("Department Director decision has already been recorded")
    if not isinstance(approved, bool):
        raise CatalogApprovalError("Department Director outcome must be an explicit boolean")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise CatalogApprovalError("Department Director decision timestamp is required")
    if not approved and (not isinstance(reason, str) or not reason.strip()):
        raise CatalogApprovalError("Department Director rejection requires a reason")
    if director in {case.reviewer_principal_id, case.ceo_principal_id}:
        raise CatalogApprovalError(
            "Department Director must be distinct from the independent reviewer and CEO"
        )
    if not approved:
        return replace(
            case, status=CatalogApprovalStatus.REJECTED,
            department_director_principal_id=director,
            department_director_outcome="rejected",
            department_director_reason=reason.strip(),
            rejected_by_principal_id=director, rejection_reason=reason.strip(),
            updated_at=occurred_at,
        )
    status = (
        CatalogApprovalStatus.APPROVED
        if case.ceo_outcome == "approved"
        else CatalogApprovalStatus.AWAITING_APPROVALS
    )
    return replace(
        case, status=status, department_director_principal_id=director,
        department_director_outcome="approved",
        department_director_reason=reason.strip() if isinstance(reason, str) else "",
        updated_at=occurred_at,
    )


def withdraw_catalog_approval(
    case: CatalogApprovalCase, *, actor_principal_id: str,
    reason: str, occurred_at: str,
) -> CatalogApprovalCase:
    actor = _actor(actor_principal_id)
    if case.status not in {
        CatalogApprovalStatus.DRAFT, CatalogApprovalStatus.IN_REVIEW,
        CatalogApprovalStatus.AWAITING_APPROVALS,
    }:
        raise CatalogApprovalError("Only non-terminal catalog approval cases may be withdrawn")
    if actor != case.preparer_principal_id:
        raise CatalogApprovalError("Only the preparer may withdraw the catalog approval case")
    if not isinstance(reason, str) or not reason.strip():
        raise CatalogApprovalError("Withdrawal requires a reason")
    if not isinstance(occurred_at, str) or not occurred_at.strip():
        raise CatalogApprovalError("Withdrawal timestamp is required")
    return replace(
        case, status=CatalogApprovalStatus.WITHDRAWN,
        withdrawn_by_principal_id=actor, withdrawal_reason=reason.strip(),
        updated_at=occurred_at,
    )
