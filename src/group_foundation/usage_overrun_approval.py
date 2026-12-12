"""Typed, immutable identity contract for Owner-approved provider usage overruns.

Persistence and workflow transitions are composed by the Foundation repository and
ApprovalWorkflow. This module deliberately grants no authority by itself.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import StrEnum
import re


USAGE_OVERRUN_APPROVAL_ACTION = "provider.usage.overrun"


class UsageOverrunApprovalState(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REVOKED = "revoked"


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ValueError(f"{field} must be a non-empty string of at most 256 characters")
    return value.strip()


def _units(value: int, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field} must be a positive integer")
    return value


def _money(value: str, field: str) -> str:
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError(f"{field} must be a decimal string")
    try:
        amount = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} must be a valid decimal string") from None
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{field} must be finite and non-negative")
    # Canonical, non-exponent decimal representation.
    return format(amount, "f")


def _timestamp(value: str, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def _digest(value: str, field: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError(f"{field} must be a lowercase SHA-256 hex digest")
    return value


@dataclass(frozen=True, slots=True)
class ProviderUsageOverrunApproval:
    """Immutable exact-case approval envelope; it is not an approval decision."""

    artifact_id: str
    approval_request_id: str
    group_id: str
    company_id: str
    business_id: str
    case_id: str
    reservation_id: str
    task_id: str
    executor_role_id: str
    provider_id: str
    provider_contract_version: str
    service_id: str
    tool_id: str
    tool_contract_version: str
    tool_contract_ref: str
    idempotency_key: str
    payload_digest: str
    receipt_digest: str
    reserved_units: int
    reserved_cost: str
    actual_units: int
    actual_cost: str
    approved_max_units: int
    approved_max_cost: str
    currency: str
    created_at: str
    expires_at: str
    state: UsageOverrunApprovalState = UsageOverrunApprovalState.PENDING
    revoked_at: str | None = None
    revocation_reason: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.state, UsageOverrunApprovalState):
            raise ValueError("state must be a supported UsageOverrunApprovalState")
        string_fields = (
            "artifact_id", "approval_request_id", "group_id", "company_id",
            "business_id", "case_id", "reservation_id", "task_id",
            "executor_role_id", "provider_id", "provider_contract_version",
            "service_id", "tool_id", "tool_contract_version", "tool_contract_ref", "idempotency_key",
        )
        for field in string_fields:
            object.__setattr__(self, field, _required(getattr(self, field), field))
        for field in ("payload_digest", "receipt_digest"):
            object.__setattr__(self, field, _digest(getattr(self, field), field))
        for field in ("reserved_units", "actual_units", "approved_max_units"):
            object.__setattr__(self, field, _units(getattr(self, field), field))
        for field in ("reserved_cost", "actual_cost", "approved_max_cost"):
            object.__setattr__(self, field, _money(getattr(self, field), field))
        if not isinstance(self.currency, str) or re.fullmatch(r"[A-Z]{3}", self.currency) is None:
            raise ValueError("currency must be a three-letter uppercase code")
        for field in ("created_at", "expires_at"):
            object.__setattr__(self, field, _timestamp(getattr(self, field), field))
        if self.revoked_at is not None:
            object.__setattr__(self, "revoked_at", _timestamp(self.revoked_at, "revoked_at"))
        if self.revoked_at is not None and self.state != UsageOverrunApprovalState.REVOKED:
            raise ValueError("revoked_at requires REVOKED state")
        if self.state == UsageOverrunApprovalState.REVOKED and (
            self.revoked_at is None or not self.revocation_reason.strip()
        ):
            raise ValueError("revocation requires timestamp and reason")
        if self.approved_max_units < self.actual_units:
            raise ValueError("approved_max_units cannot be below actual usage")
        if Decimal(self.approved_max_cost) < Decimal(self.actual_cost):
            raise ValueError("approved_max_cost cannot be below actual cost")
        if self.currency != self.currency.strip():
            raise ValueError("currency must be canonical")

    def is_usable(self, *, now: datetime | None = None) -> bool:
        """True only for an approved, unrevoked artifact before its expiry."""
        if self.state != UsageOverrunApprovalState.APPROVED or self.revoked_at is not None:
            return False
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None or current.utcoffset() is None:
            return False
        expiry = datetime.fromisoformat(self.expires_at)
        return current.astimezone(timezone.utc) < expiry

    def assert_exact_binding(self, expected: dict[str, object]) -> None:
        """Fail closed when any caller-supplied trusted identity differs."""
        for field, value in expected.items():
            if not hasattr(self, field) or getattr(self, field) != value:
                raise ValueError(f"usage-overrun approval binding mismatch: {field}")


class FoundationProviderUsageOverrunApprovalVerifier:
    """Re-read and verify the exact Owner-approved overrun artifact at use time.

    TIA must supply the expected artifact reconstructed from its trusted
    reconciliation, invocation, reservation and provider-receipt records.
    Any missing, stale, mismatched or unreadable Foundation state denies use.
    """

    def __init__(self, repository, *, owner_id: str) -> None:
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self._repository = repository
        self._owner_id = owner_id

    def verify(
        self, artifact_id: str, *, expected: ProviderUsageOverrunApproval,
        now: datetime | None = None,
    ) -> bool:
        connection = getattr(self._repository, "connection", None)
        owns_transaction = False
        try:
            if connection is not None:
                info = getattr(connection, "info", None)
                if info is not None and hasattr(info, "transaction_status"):
                    owns_transaction = info.transaction_status == 0
                else:
                    owns_transaction = not bool(connection.in_transaction)
            if owns_transaction:
                connection.execute("BEGIN")
            valid = self._verify_snapshot(artifact_id, expected=expected, now=now)
            if owns_transaction:
                connection.execute("COMMIT")
            return valid
        except Exception:
            if owns_transaction:
                info = getattr(connection, "info", None)
                active = (
                    info.transaction_status != 0
                    if info is not None and hasattr(info, "transaction_status")
                    else bool(getattr(connection, "in_transaction", False))
                )
                if active:
                    connection.execute("ROLLBACK")
            return False

    def _verify_snapshot(
        self, artifact_id: str, *, expected: ProviderUsageOverrunApproval,
        now: datetime | None,
    ) -> bool:
        try:
            from decimal import Decimal
            from .models import ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus

            if not isinstance(expected, ProviderUsageOverrunApproval):
                return False
            refresh = getattr(self._repository, "refresh", None)
            if callable(refresh):
                refresh()
            getter = getattr(self._repository, "get_provider_usage_overrun_approval", None)
            artifact = (
                getter(artifact_id) if callable(getter)
                else self._repository.provider_usage_overrun_approvals.get(artifact_id)
            )
            if artifact is None or artifact != expected:
                return False
            if not artifact.is_usable(now=now):
                return False

            snapshot = self._repository.get_approval_verification_snapshot(
                artifact.approval_request_id,
                action=USAGE_OVERRUN_APPROVAL_ACTION,
                scope_key=f"business:{artifact.business_id}",
                owner_id=self._owner_id,
            )
            request = snapshot.request
            if request is None:
                return False
            approval = snapshot.approval
            if approval is None:
                return False
            permission = snapshot.permission
            authority_rule = next((
                rule for rule in snapshot.authority_rules
                if AuthorityRuleStatus(rule.status) == AuthorityRuleStatus.ACTIVE
            ), None)
            business_getter = getattr(self._repository, "get_business", None)
            business = (
                business_getter(artifact.business_id) if callable(business_getter)
                else self._repository.businesses.get(artifact.business_id)
            )
            owner_employee_ids = snapshot.owner_employee_ids
            if business is None:
                return False

            return (
                request.action == USAGE_OVERRUN_APPROVAL_ACTION
                and ApprovalRequestStatus(request.status) == ApprovalRequestStatus.APPROVED
                and request.scope_key == f"business:{artifact.business_id}"
                and request.approver_id == self._owner_id
                and request.reviewer_outcome == "approved"
                and bool(request.reviewer_id)
                and request.reviewer_id not in {
                    request.requester_id, request.preparer_id, self._owner_id,
                }
                and request.preparer_id != self._owner_id
                and request.reviewer_id not in owner_employee_ids
                and request.preparer_id not in owner_employee_ids
                and approval.action == USAGE_OVERRUN_APPROVAL_ACTION
                and approval.scope_key == request.scope_key
                and approval.approver_id == self._owner_id
                and approval.approved is True
                and approval.preparer_id == request.preparer_id
                and approval.reviewer_id == request.reviewer_id
                and permission is not None
                and PermissionStatus(permission.status) == PermissionStatus.ACTIVE
                and permission.owner_reserved is True
                and authority_rule is not None
                and authority_rule.approver_type == "OWNER_ONLY"
                and authority_rule.independent_review_required is True
                and business.group_id == artifact.group_id
                and business.company_id == artifact.company_id
                and artifact.actual_units <= artifact.approved_max_units
                and Decimal(artifact.actual_cost) <= Decimal(artifact.approved_max_cost)
            )
        except Exception:
            # Repository errors, malformed state and unsupported records all deny.
            return False

    def __call__(self, artifact_id: str, *, expected: ProviderUsageOverrunApproval) -> bool:
        return self.verify(artifact_id, expected=expected)
