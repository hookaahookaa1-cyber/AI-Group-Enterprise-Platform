"""Foundation-governed reconciliation for ambiguous TIA provider attempts.

This module defines the policy boundary and transaction port. A production
composition must provide a durable case repository, live Foundation authorizer,
provider-specific evidence verifier, audit anchor, and a transaction adapter
that atomically coordinates the invocation ledger with the usage reservation.
No automatic replay or reservation release is provided.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from group_foundation.models import Scope
from ai_group_platform.provider_execution import ProviderUsageReceipt


class ReconciliationError(RuntimeError):
    """Base error for governed reconciliation."""


class ReconciliationNotFound(ReconciliationError):
    """No case exists in the exact requested scope."""


class ReconciliationDenied(ReconciliationError):
    """Foundation or separation-of-duties policy denied an action."""


class ReconciliationEvidenceRejected(ReconciliationError):
    """Evidence is missing, ambiguous, contradictory or mismatched."""


class ReconciliationPartialFailure(ReconciliationError):
    """The transaction adapter could not prove both ledgers moved together."""


class ReconciliationStatus(StrEnum):
    OPEN = "OPEN"
    RESOLVED_SETTLED = "RESOLVED_SETTLED"
    RESOLVED_NOT_EXECUTED = "RESOLVED_NOT_EXECUTED"


class ReconciliationAction(StrEnum):
    SETTLE_CONFIRMED_RESULT = "SETTLE_CONFIRMED_RESULT"
    RELEASE_CONFIRMED_NOT_EXECUTED = "RELEASE_CONFIRMED_NOT_EXECUTED"


@dataclass(frozen=True, slots=True)
class ReconciliationCase:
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
    usage_reservation_id: str
    usage_policy_id: str
    payload_digest: str
    reserved_units: int
    reserved_cost: Decimal
    currency: str
    status: ReconciliationStatus = ReconciliationStatus.OPEN
    executor_worker_id: str | None = None
    executor_attempt_id: str | None = None

    def __post_init__(self) -> None:
        required = (
            "case_id", "task_id", "executor_role_id", "provider_id",
            "provider_contract_version", "service_id", "tool_id",
            "tool_contract_ref", "invocation_idempotency_key",
            "usage_reservation_id", "usage_policy_id", "payload_digest",
            "currency",
        )
        for name in required:
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if (
            not isinstance(self.scope, Scope)
            or not self.scope.group_id
            or not self.scope.company_id
            or not self.scope.business_id
        ):
            raise ValueError("reconciliation requires exact Group, Company and Business scope")
        if isinstance(self.reserved_units, bool) or not isinstance(self.reserved_units, int) or self.reserved_units < 1:
            raise ValueError("reserved_units must be a positive integer")
        cost = self.reserved_cost if isinstance(self.reserved_cost, Decimal) else Decimal(str(self.reserved_cost))
        if not cost.is_finite() or cost < 0:
            raise ValueError("reserved_cost must be finite and non-negative")
        if len(self.currency) != 3 or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if (self.executor_worker_id is None) != (self.executor_attempt_id is None):
            raise ValueError("executor worker and attempt provenance must be supplied together")
        for name, maximum in (("executor_worker_id", 160), ("executor_attempt_id", 160)):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, str) or not value.strip() or len(value) > maximum
            ):
                raise ValueError(f"{name} must be non-empty text <= {maximum} characters")
        object.__setattr__(self, "reserved_cost", cost)
        object.__setattr__(self, "status", ReconciliationStatus(self.status))


@dataclass(frozen=True, slots=True)
class ProviderResultEvidence:
    """Adapter-specific evidence envelope; raw provider payloads are not retained."""
    provider_id: str
    contract_version: str
    service_id: str
    provider_request_id: str
    provider_receipt_ref: str
    receipt: ProviderUsageReceipt
    evidence_ref: str
    evidence_digest: str
    submitted_by: str


@dataclass(frozen=True, slots=True)
class NoExecutionEvidence:
    """Typed provider proof that the exact idempotency key was never executed."""
    provider_id: str
    contract_version: str
    service_id: str
    idempotency_key: str
    authoritative_proof_ref: str
    evidence_digest: str
    submitted_by: str


@dataclass(frozen=True, slots=True)
class VerifiedEvidence:
    """Verifier-issued evidence decision; callers must not construct this directly."""
    action: ReconciliationAction
    provider_id: str
    contract_version: str
    service_id: str
    request_or_attempt_ref: str
    units: int | None
    actual_cost: Decimal | None
    currency: str
    evidence_digest: str
    submitted_by: str


@dataclass(frozen=True, slots=True)
class CoordinatedResolution:
    invocation_status: str
    usage_status: str
    reservation_id: str
    case_status: str


class ReconciliationCaseRepository(Protocol):
    async def get(self, case_id: str, *, scope: Scope) -> ReconciliationCase: ...
    async def list_open(self, *, scope: Scope) -> tuple[ReconciliationCase, ...]: ...


class ReconciliationAuthorizer(Protocol):
    async def authorize(self, *, actor_role_id: str, scope: Scope, capability: str) -> None:
        """Perform a fresh Foundation authorization check for this exact call."""


class ProviderEvidenceVerifier(Protocol):
    async def verify_result(
        self, case: ReconciliationCase, evidence: ProviderResultEvidence,
    ) -> VerifiedEvidence: ...
    async def verify_no_execution(
        self, case: ReconciliationCase, evidence: NoExecutionEvidence,
    ) -> VerifiedEvidence: ...


class ReconciliationAuditSink(Protocol):
    async def record(
        self, *, actor_role_id: str, reviewer_role_id: str | None,
        scope: Scope, case_id: str, action: str, outcome: str,
        correlation_id: str, evidence_digest: str | None,
    ) -> None:
        """Append payload-free audit metadata to the Foundation audit anchor."""


class ReconciliationTransactionPort(Protocol):
    async def settle_both(
        self, case: ReconciliationCase, evidence: VerifiedEvidence,
        *, actor_role_id: str,
    ) -> CoordinatedResolution:
        """Atomically compare-and-set OPEN and settle usage + invocation exactly once.

        Implementations must use one transaction boundary or a durable
        transactional outbox/saga with explicit recovery. Repeated calls for
        the same case/action/evidence digest must return the committed outcome;
        conflicting digests must fail closed.
        """
    async def release_both(
        self, case: ReconciliationCase, evidence: VerifiedEvidence,
        *, actor_role_id: str,
    ) -> CoordinatedResolution:
        """Atomically compare-and-set OPEN and release usage + invocation exactly once.

        Implementations must use one transaction boundary or a durable
        transactional outbox/saga with explicit recovery. Repeated calls for
        the same case/action/evidence digest must return the committed outcome;
        conflicting digests must fail closed.
        """


class TIAReconciliationService:
    """Read and resolve unknown provider attempts under Foundation controls."""

    INSPECT_CAPABILITY = "tia.provider_reconciliation.inspect"
    RESOLVE_CAPABILITY = "tia.provider_reconciliation.resolve"

    def __init__(
        self, *, cases: ReconciliationCaseRepository,
        authorizer: ReconciliationAuthorizer,
        evidence_verifier: ProviderEvidenceVerifier,
        transaction_port: ReconciliationTransactionPort,
        audit_sink: ReconciliationAuditSink,
    ) -> None:
        self.cases = cases
        self.authorizer = authorizer
        self.evidence_verifier = evidence_verifier
        self.transaction_port = transaction_port
        self.audit_sink = audit_sink

    async def inspect(self, *, actor_role_id: str, scope: Scope, correlation_id: str):
        if (
            not isinstance(scope, Scope)
            or not scope.group_id
            or not scope.company_id
            or not scope.business_id
        ):
            raise ReconciliationDenied("Exact Group, Company and Business scope is required")
        await self.authorizer.authorize(
            actor_role_id=actor_role_id, scope=scope, capability=self.INSPECT_CAPABILITY,
        )
        cases = await self.cases.list_open(scope=scope)
        await self.audit_sink.record(
            actor_role_id=actor_role_id, reviewer_role_id=None, scope=scope,
            case_id="scope-open-cases", action="inspect", outcome="completed",
            correlation_id=correlation_id, evidence_digest=None,
        )
        # Case records contain identifiers and digests only, never raw provider payloads.
        return cases

    async def resolve(
        self, *, actor_role_id: str, scope: Scope, case_id: str,
        action: ReconciliationAction, evidence: ProviderResultEvidence | NoExecutionEvidence,
        correlation_id: str,
    ) -> CoordinatedResolution:
        if (
            not isinstance(scope, Scope)
            or not scope.group_id
            or not scope.company_id
            or not scope.business_id
        ):
            raise ReconciliationDenied("Exact Group, Company and Business scope is required")
        if not isinstance(actor_role_id, str) or not actor_role_id.strip():
            raise ReconciliationDenied("An authenticated actor role is required")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ReconciliationDenied("A correlation ID is required")
        action = ReconciliationAction(action)
        await self.authorizer.authorize(
            actor_role_id=actor_role_id, scope=scope, capability=self.RESOLVE_CAPABILITY,
        )
        case = await self.cases.get(case_id, scope=scope)
        if case.scope != scope:
            raise ReconciliationNotFound(case_id)
        # The transaction port owns the compare-and-set and exact-repeat
        # idempotency decision. Do not reject a closed case before it can
        # distinguish an identical prior resolution from a conflicting one.
        if actor_role_id == case.executor_role_id:
            raise ReconciliationDenied("The original provider executor cannot approve its own reconciliation")
        if not isinstance(evidence, (ProviderResultEvidence, NoExecutionEvidence)):
            raise ReconciliationEvidenceRejected("A typed provider evidence envelope is required")
        if evidence.submitted_by == actor_role_id:
            raise ReconciliationDenied("Evidence submitter and reconciliation reviewer must be different roles")

        if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
            if not isinstance(evidence, ProviderResultEvidence):
                raise ReconciliationEvidenceRejected("Settlement requires typed provider result evidence")
            verified = await self.evidence_verifier.verify_result(case, evidence)
        else:
            if not isinstance(evidence, NoExecutionEvidence):
                raise ReconciliationEvidenceRejected("Release requires authoritative no-execution evidence")
            verified = await self.evidence_verifier.verify_no_execution(case, evidence)

        self._validate_verified(case, action, verified)
        if verified.submitted_by != evidence.submitted_by:
            raise ReconciliationEvidenceRejected(
                "Verified evidence submitter does not match the submitted evidence envelope"
            )
        digest = verified.evidence_digest
        await self.audit_sink.record(
            actor_role_id=actor_role_id, reviewer_role_id=actor_role_id,
            scope=scope, case_id=case.case_id, action=action.value,
            outcome="decision_authorized", correlation_id=correlation_id,
            evidence_digest=digest,
        )
        try:
            if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
                outcome = await self.transaction_port.settle_both(case, verified, actor_role_id=actor_role_id)
                expected_invocation_statuses = {"completed", "reconciled_result"}
                expected = ("SETTLED", ReconciliationStatus.RESOLVED_SETTLED.value)
                final_action = ReconciliationStatus.RESOLVED_SETTLED
            else:
                outcome = await self.transaction_port.release_both(case, verified, actor_role_id=actor_role_id)
                expected_invocation_statuses = {"not_executed", "reconciled_not_executed"}
                expected = ("RELEASED", ReconciliationStatus.RESOLVED_NOT_EXECUTED.value)
                final_action = ReconciliationStatus.RESOLVED_NOT_EXECUTED
        except Exception as exc:
            await self.audit_sink.record(
                actor_role_id=actor_role_id, reviewer_role_id=actor_role_id,
                scope=scope, case_id=case.case_id, action=action.value,
                outcome="transaction_failed_or_ambiguous", correlation_id=correlation_id,
                evidence_digest=digest,
            )
            raise ReconciliationPartialFailure("Both ledgers remain subject to operator reconciliation") from exc

        if (
            outcome.case_status != expected[1]
            or outcome.invocation_status not in expected_invocation_statuses
            or outcome.usage_status != expected[0]
            or outcome.reservation_id != case.usage_reservation_id
        ):
            await self.audit_sink.record(
                actor_role_id=actor_role_id, reviewer_role_id=actor_role_id,
                scope=scope, case_id=case.case_id, action=action.value,
                outcome="partial_or_mismatched_state", correlation_id=correlation_id,
                evidence_digest=digest,
            )
            raise ReconciliationPartialFailure("Invocation and usage states were not proven consistent")

        try:
            await self.audit_sink.record(
                actor_role_id=actor_role_id, reviewer_role_id=actor_role_id,
                scope=scope, case_id=case.case_id, action=action.value,
                outcome=final_action.value, correlation_id=correlation_id,
                evidence_digest=digest,
            )
        except Exception as exc:
            # The transaction may already be committed. Never invite a retry
            # that could perform a second settlement/release.
            raise ReconciliationPartialFailure(
                "Ledgers report a resolved state but final audit confirmation failed; inspect before retrying"
            ) from exc
        return outcome

    @staticmethod
    def _validate_verified(
        case: ReconciliationCase, action: ReconciliationAction, evidence: VerifiedEvidence,
    ) -> None:
        if not isinstance(evidence, VerifiedEvidence) or evidence.action != action:
            raise ReconciliationEvidenceRejected("Evidence verifier did not authorize this exact action")
        if (
            evidence.provider_id != case.provider_id
            or evidence.contract_version != case.provider_contract_version
            or evidence.service_id != case.service_id
            or evidence.currency != case.currency
            or not evidence.evidence_digest
            or not evidence.submitted_by
        ):
            raise ReconciliationEvidenceRejected("Verified evidence does not match the original provider attempt")
        if not isinstance(evidence.request_or_attempt_ref, str) or not evidence.request_or_attempt_ref.strip():
            raise ReconciliationEvidenceRejected("Verified evidence must bind a provider request or attempt reference")
        if action == ReconciliationAction.SETTLE_CONFIRMED_RESULT:
            if (
                isinstance(evidence.units, bool)
                or not isinstance(evidence.units, int)
                or evidence.units < 0
                or evidence.actual_cost is None
            ):
                raise ReconciliationEvidenceRejected("Verified result must include valid metered units and cost")
            try:
                cost = evidence.actual_cost if isinstance(evidence.actual_cost, Decimal) else Decimal(str(evidence.actual_cost))
            except Exception as exc:
                raise ReconciliationEvidenceRejected("Verified metering cost is invalid") from exc
            if not cost.is_finite() or cost < 0:
                raise ReconciliationEvidenceRejected("Verified metering is invalid")
            if evidence.units > case.reserved_units or cost > case.reserved_cost:
                raise ReconciliationEvidenceRejected("Verified usage exceeds the original reservation ceiling")
        else:
            # A no-execution proof must be bound to the original exact attempt key.
            expected_ref = hashlib.sha256(case.invocation_idempotency_key.encode()).hexdigest()
            if evidence.request_or_attempt_ref != expected_ref:
                raise ReconciliationEvidenceRejected("No-execution proof is not bound to the original attempt")
