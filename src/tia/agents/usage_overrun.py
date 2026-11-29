"""Owner-approved resolution of provider usage above the original reservation.

The verifier is responsible for validating a live, explicit Owner financial
approval in Foundation. This module never creates, infers or widens that
approval. SQLite adapters remain deterministic reference implementations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Protocol

from group_foundation.models import Scope


class UsageOverrunError(RuntimeError):
    pass


class UsageOverrunDenied(UsageOverrunError):
    pass


class UsageOverrunConflict(UsageOverrunError):
    pass


@dataclass(frozen=True, slots=True)
class ProviderUsageOverrunCase:
    case_id: str
    scope: Scope
    task_id: str
    executor_role_id: str
    provider_id: str
    provider_contract_version: str
    service_id: str
    tool_id: str
    tool_contract_ref: str
    invocation_idempotency_key: str
    payload_digest: str
    reservation_id: str
    policy_id: str
    reserved_units: int
    reserved_cost: Decimal
    actual_units: int
    actual_cost: Decimal
    currency: str
    provider_request_id: str
    provider_receipt_ref: str
    evidence_digest: str
    status: str = "OPEN"

    def __post_init__(self):
        for name in (
            "case_id", "task_id", "executor_role_id", "provider_id",
            "provider_contract_version", "service_id", "tool_id", "tool_contract_ref",
            "invocation_idempotency_key", "payload_digest", "reservation_id",
            "policy_id", "currency", "provider_request_id", "provider_receipt_ref",
            "evidence_digest",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not all((
            self.scope.group_id, self.scope.company_id, self.scope.business_id,
        )):
            raise ValueError("exact Group, Company and Business scope is required")
        for name in ("reserved_units", "actual_units"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        for name in ("reserved_cost", "actual_cost"):
            value = Decimal(str(getattr(self, name)))
            if not value.is_finite() or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
            object.__setattr__(self, name, value)
        if self.reserved_units < 1:
            raise ValueError("reserved_units must be positive")
        if self.actual_units <= self.reserved_units and self.actual_cost <= self.reserved_cost:
            raise ValueError("overrun case must exceed at least one original reservation ceiling")
        if len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if self.status not in {"OPEN", "RESOLVED_SETTLED"}:
            raise ValueError("unsupported overrun case status")


@dataclass(frozen=True, slots=True)
class VerifiedOwnerFinancialApproval:
    """Verifier-issued proof of a distinct Owner approval for this exact overrun."""
    approval_ref: str
    authority: str
    owner_subject_id: str
    business_id: str
    reservation_id: str
    provider_id: str
    service_id: str
    approved_units: int
    approved_cost: Decimal
    currency: str
    expires_at: datetime
    evidence_digest: str


class ProviderUsageOverrunRepository(Protocol):
    async def get(self, case_id: str, *, scope: Scope) -> ProviderUsageOverrunCase: ...


class ProviderUsageOverrunAuthorizer(Protocol):
    async def authorize(self, *, actor_role_id: str, scope: Scope, capability: str) -> None: ...


class OwnerFinancialApprovalVerifier(Protocol):
    async def verify(
        self, *, approval_ref: str, case: ProviderUsageOverrunCase,
    ) -> VerifiedOwnerFinancialApproval:
        """Verify an explicit, live Owner approval in Foundation; fail closed."""


class ProviderUsageOverrunTransactionPort(Protocol):
    async def settle_overrun(
        self, case: ProviderUsageOverrunCase,
        approval: VerifiedOwnerFinancialApproval, *, actor_role_id: str,
    ) -> str: ...


class TIAProviderUsageOverrunService:
    APPROVE_CAPABILITY = "tia.provider_usage_overrun.resolve"

    def __init__(
        self, *, cases: ProviderUsageOverrunRepository,
        authorizer: ProviderUsageOverrunAuthorizer,
        approval_verifier: OwnerFinancialApprovalVerifier,
        transaction_port: ProviderUsageOverrunTransactionPort,
        audit_sink,
    ):
        self.cases = cases
        self.authorizer = authorizer
        self.approval_verifier = approval_verifier
        self.transaction_port = transaction_port
        self.audit_sink = audit_sink

    async def resolve(
        self, *, case_id: str, scope: Scope, actor_role_id: str,
        approval_ref: str, correlation_id: str,
    ) -> str:
        if not isinstance(scope, Scope) or not all((
            scope.group_id, scope.company_id, scope.business_id,
        )):
            raise UsageOverrunDenied("exact Group, Company and Business scope is required")
        if not all((actor_role_id, approval_ref, correlation_id)):
            raise UsageOverrunDenied("authenticated actor, Owner approval reference and correlation ID are required")
        await self.authorizer.authorize(
            actor_role_id=actor_role_id, scope=scope, capability=self.APPROVE_CAPABILITY,
        )
        case = await self.cases.get(case_id, scope=scope)
        if case.scope != scope:
            raise UsageOverrunDenied("case scope mismatch")
        if actor_role_id == case.executor_role_id:
            raise UsageOverrunDenied("the original provider executor cannot approve its own overrun")
        approval = await self.approval_verifier.verify(approval_ref=approval_ref, case=case)
        if not isinstance(approval, VerifiedOwnerFinancialApproval):
            raise UsageOverrunDenied("Foundation did not return verified Owner financial approval")
        try:
            approved_cost = Decimal(str(approval.approved_cost))
        except Exception as exc:
            raise UsageOverrunDenied("Owner approval cost ceiling is invalid") from exc
        if (
            approval.authority != "OWNER"
            or not approval.owner_subject_id
            or approval.approval_ref != approval_ref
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
            or not approval.evidence_digest
            or not isinstance(approval.expires_at, datetime)
            or approval.expires_at.tzinfo is None
            or approval.expires_at.astimezone(timezone.utc) <= datetime.now(timezone.utc)
        ):
            raise UsageOverrunDenied("Owner approval does not cover this exact live overrun")
        await self.audit_sink.record(
            actor_role_id=actor_role_id, scope=scope, case_id=case.case_id,
            action="OWNER_APPROVED_USAGE_OVERRUN", outcome="approval_verified",
            correlation_id=correlation_id, evidence_digest=approval.evidence_digest,
        )
        try:
            result = await self.transaction_port.settle_overrun(
                case, approval, actor_role_id=actor_role_id,
            )
        except Exception as exc:
            await self.audit_sink.record(
                actor_role_id=actor_role_id, scope=scope, case_id=case.case_id,
                action="OWNER_APPROVED_USAGE_OVERRUN", outcome="transaction_failed_or_ambiguous",
                correlation_id=correlation_id, evidence_digest=approval.evidence_digest,
            )
            raise UsageOverrunConflict("overrun remains unresolved; inspect ledgers before retrying") from exc
        try:
            await self.audit_sink.record(
                actor_role_id=actor_role_id, scope=scope, case_id=case.case_id,
                action="OWNER_APPROVED_USAGE_OVERRUN", outcome="RESOLVED_SETTLED",
                correlation_id=correlation_id, evidence_digest=approval.evidence_digest,
            )
        except Exception as exc:
            raise UsageOverrunConflict(
                "overrun is committed but final audit confirmation failed; inspect before retrying"
            ) from exc
        return result
