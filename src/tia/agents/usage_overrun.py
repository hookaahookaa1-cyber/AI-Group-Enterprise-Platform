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
import hashlib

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
    artifact_id: str = ""
    approval_request_id: str = ""
    case_id: str = ""
    group_id: str = ""
    company_id: str = ""
    task_id: str = ""
    executor_role_id: str = ""
    provider_contract_version: str = ""
    tool_id: str = ""
    tool_contract_version: str = ""
    tool_contract_ref: str = ""
    idempotency_key: str = ""
    payload_digest: str = ""
    receipt_digest: str = ""
    reserved_units: int = 0
    reserved_cost: Decimal = Decimal("0")
    actual_units: int = 0
    actual_cost: Decimal = Decimal("0")
    approved_max_units: int = 0
    approved_max_cost: Decimal = Decimal("0")


class FoundationProviderUsageOverrunApprovalPort(Protocol):
    """Foundation approval participant used by TIA settlement on the caller's transaction."""

    @property
    def connection(self): ...

    def get_artifact(self, approval_ref: str): ...

    def verify_artifact(self, approval_ref: str, *, expected) -> bool: ...


class RepositoryFoundationProviderUsageOverrunApprovalAdapter:
    """Reference adapter for the Foundation approval registry and verifier."""

    def __init__(self, repository, verifier) -> None:
        if repository is None or verifier is None:
            raise ValueError("Foundation approval repository and verifier are required")
        if not hasattr(repository, "provider_usage_overrun_approvals"):
            raise TypeError("Foundation approval registry is required")
        if not callable(getattr(verifier, "verify", None)):
            raise TypeError("Foundation approval verifier is required")
        if getattr(verifier, "_repository", None) is not repository:
            raise ValueError("Foundation approval verifier must use the exact approval repository")
        self._repository = repository
        self._verifier = verifier

    @property
    def connection(self):
        return getattr(self._repository, "connection", None)

    def get_artifact(self, approval_ref: str):
        try:
            refresh = getattr(self._repository, "refresh", None)
            if not callable(refresh):
                raise PermissionError("Foundation approval registry cannot refresh its current read model")
            refresh()
            return self._repository.provider_usage_overrun_approvals.get(approval_ref)
        except Exception as exc:
            raise PermissionError("Foundation approval artifact is unavailable") from exc

    def verify_artifact(self, approval_ref: str, *, expected) -> bool:
        return self._verifier.verify(approval_ref, expected=expected) is True


class FoundationOwnerFinancialApprovalVerifier:
    """Verify and revalidate the exact immutable Foundation approval artifact."""

    def __init__(
        self, *, owner_id: str,
        foundation_approval_port: FoundationProviderUsageOverrunApprovalPort | None = None,
        foundation_repository=None, foundation_verifier=None,
    ):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("configured Foundation Owner ID is required")
        if foundation_approval_port is not None and (
            foundation_repository is not None or foundation_verifier is not None
        ):
            raise ValueError("Provide the Foundation approval port or repository/verifier inputs, not both")
        if foundation_approval_port is None:
            if foundation_repository is None or foundation_verifier is None:
                raise ValueError("Foundation approval port is required")
            foundation_approval_port = RepositoryFoundationProviderUsageOverrunApprovalAdapter(
                foundation_repository, foundation_verifier,
            )
        if any(not callable(getattr(foundation_approval_port, name, None)) for name in (
            "get_artifact", "verify_artifact",
        )):
            raise TypeError("Foundation approval port does not implement the required contract")
        if not hasattr(foundation_approval_port, "connection"):
            raise TypeError("Foundation approval port must expose its transaction connection")
        self.foundation_approval_port = foundation_approval_port
        self.owner_id = owner_id

    @property
    def connection(self):
        return self.foundation_approval_port.connection

    @staticmethod
    def _case_binding(case: ProviderUsageOverrunCase) -> dict[str, object]:
        return {
            "group_id": case.scope.group_id,
            "company_id": case.scope.company_id,
            "business_id": case.scope.business_id,
            "case_id": case.case_id,
            "reservation_id": case.reservation_id,
            "task_id": case.task_id,
            "executor_role_id": case.executor_role_id,
            "provider_id": case.provider_id,
            "provider_contract_version": case.provider_contract_version,
            "service_id": case.service_id,
            "tool_id": case.tool_id,
            "tool_contract_version": case.provider_contract_version,
            "tool_contract_ref": case.tool_contract_ref,
            "idempotency_key": case.invocation_idempotency_key,
            "payload_digest": case.payload_digest,
            "receipt_digest": case.evidence_digest,
            "reserved_units": case.reserved_units,
            "reserved_cost": format(case.reserved_cost, "f"),
            "actual_units": case.actual_units,
            "actual_cost": format(case.actual_cost, "f"),
        }

    def _artifact(self, approval_ref: str, case: ProviderUsageOverrunCase):
        artifact = self.foundation_approval_port.get_artifact(approval_ref)
        if artifact is None:
            raise PermissionError("Foundation usage-overrun approval artifact does not exist")
        try:
            artifact.assert_exact_binding(self._case_binding(case))
        except (AttributeError, TypeError, ValueError) as exc:
            raise PermissionError("Foundation approval does not bind this exact TIA overrun") from exc
        return artifact

    @staticmethod
    def _proof_digest(artifact) -> str:
        fields = tuple(
            (
                name,
                getattr(artifact, name).value
                if hasattr(getattr(artifact, name), "value")
                else getattr(artifact, name),
            )
            for name in artifact.__dataclass_fields__
        )
        return hashlib.sha256(repr(fields).encode("utf-8")).hexdigest()

    def _proof(self, artifact) -> VerifiedOwnerFinancialApproval:
        return VerifiedOwnerFinancialApproval(
            approval_ref=artifact.artifact_id,
            authority="OWNER",
            owner_subject_id=self.owner_id,
            business_id=artifact.business_id,
            reservation_id=artifact.reservation_id,
            provider_id=artifact.provider_id,
            service_id=artifact.service_id,
            approved_units=artifact.approved_max_units,
            approved_cost=Decimal(artifact.approved_max_cost),
            currency=artifact.currency,
            expires_at=datetime.fromisoformat(artifact.expires_at),
            evidence_digest=self._proof_digest(artifact),
            artifact_id=artifact.artifact_id,
            approval_request_id=artifact.approval_request_id,
            case_id=artifact.case_id,
            group_id=artifact.group_id,
            company_id=artifact.company_id,
            task_id=artifact.task_id,
            executor_role_id=artifact.executor_role_id,
            provider_contract_version=artifact.provider_contract_version,
            tool_id=artifact.tool_id,
            tool_contract_version=artifact.tool_contract_version,
            tool_contract_ref=artifact.tool_contract_ref,
            idempotency_key=artifact.idempotency_key,
            payload_digest=artifact.payload_digest,
            receipt_digest=artifact.receipt_digest,
            reserved_units=artifact.reserved_units,
            reserved_cost=Decimal(artifact.reserved_cost),
            actual_units=artifact.actual_units,
            actual_cost=Decimal(artifact.actual_cost),
            approved_max_units=artifact.approved_max_units,
            approved_max_cost=Decimal(artifact.approved_max_cost),
        )

    async def verify(self, *, approval_ref: str, case: ProviderUsageOverrunCase):
        artifact = self._artifact(approval_ref, case)
        if self.foundation_approval_port.verify_artifact(approval_ref, expected=artifact) is not True:
            raise PermissionError("Foundation did not confirm a live Owner-approved exact-case artifact")
        return self._proof(artifact)

    def revalidate(
        self, approval: VerifiedOwnerFinancialApproval, case: ProviderUsageOverrunCase,
    ) -> bool:
        try:
            if approval.artifact_id != approval.approval_ref:
                return False
            artifact = self._artifact(approval.artifact_id, case)
            if self._proof(artifact) != approval:
                return False
            return self.foundation_approval_port.verify_artifact(
                approval.artifact_id, expected=artifact,
            ) is True
        except (AttributeError, PermissionError, TypeError, ValueError):
            return False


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
            or approval.artifact_id != approval_ref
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
        # The terminal resolution event is already in the same SQLite
        # transaction as usage, invocation and case state. Foundation delivery
        # is performed by the durable reconciliation outbox relay.
        return result
