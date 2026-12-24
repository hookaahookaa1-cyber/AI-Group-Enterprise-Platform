"""Configurable, deterministic task factory for authenticated TIA Intake requests.

Role, contracts, capabilities and payload mapping are explicit configuration.
The factory never infers product/country/demand fields or selects a worker from
caller-supplied data. It creates a task envelope only; enqueue and provenance
validation remain the host/composition responsibilities.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from typing import Callable
from uuid import uuid4

from group_foundation.trusted_identity import TrustedRequestContext
from tia.intake.models import IntakeSignalStatus, TIAIntakeSignal

from .contracts import AgentTaskEnvelope
from .model_routing import DataClassification


class AuthenticatedIntakeTaskFactoryError(RuntimeError):
    """A trusted Intake signal could not be converted to a valid task envelope."""


class AuthenticatedIntakeAgentTaskFactory:
    """Build a bounded task from explicit role config and a trusted payload builder."""

    def __init__(
        self,
        *,
        role_id: str,
        input_contract: str,
        expected_output_contract: str,
        payload_builder: Callable[[TrustedRequestContext, TIAIntakeSignal, str], Mapping[str, object]],
        requested_capabilities: tuple[str, ...] = (),
        constraints: tuple[str, ...] = (),
        attempt_limit: int = 3,
        deadline_ttl: timedelta = timedelta(minutes=10),
        data_classification: DataClassification = DataClassification.BUSINESS_CONFIDENTIAL,
        execution_policy=None,
        clock: Callable[[], datetime] | None = None,
        correlation_id_factory: Callable[[], str] | None = None,
    ) -> None:
        for name, value in (
            ("role_id", role_id),
            ("input_contract", input_contract),
            ("expected_output_contract", expected_output_contract),
        ):
            if not isinstance(value, str) or not value.strip():
                raise TypeError(f"{name} must be non-empty text")
        if not callable(payload_builder):
            raise TypeError("an explicit trusted Intake payload builder is required")
        if not isinstance(requested_capabilities, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in requested_capabilities
        ):
            raise TypeError("requested_capabilities must be a tuple of non-empty strings")
        if not isinstance(constraints, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in constraints
        ):
            raise TypeError("constraints must be a tuple of non-empty strings")
        if isinstance(attempt_limit, bool) or not isinstance(attempt_limit, int) or not 1 <= attempt_limit <= 10:
            raise ValueError("attempt_limit must be an integer from 1 to 10")
        if not isinstance(deadline_ttl, timedelta) or deadline_ttl <= timedelta(0):
            raise ValueError("deadline_ttl must be positive")
        if not isinstance(data_classification, DataClassification):
            raise TypeError("data_classification must be a trusted DataClassification")
        if clock is not None and not callable(clock):
            raise TypeError("clock must be callable")
        if correlation_id_factory is not None and not callable(correlation_id_factory):
            raise TypeError("correlation_id_factory must be callable")

        self.role_id = role_id
        self.input_contract = input_contract
        self.expected_output_contract = expected_output_contract
        self.payload_builder = payload_builder
        self.requested_capabilities = requested_capabilities
        self.constraints = constraints
        self.attempt_limit = attempt_limit
        self.deadline_ttl = deadline_ttl
        self.data_classification = data_classification
        self.execution_policy = execution_policy
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.correlation_id_factory = correlation_id_factory or (lambda: uuid4().hex)

    def build_task(
        self,
        context: TrustedRequestContext,
        signal: TIAIntakeSignal,
        request_id: str,
    ) -> AgentTaskEnvelope:
        """Build a task from exact persisted signal/request and trusted context."""
        if not isinstance(context, TrustedRequestContext):
            raise AuthenticatedIntakeTaskFactoryError("Foundation TrustedRequestContext is required")
        employee_id = getattr(context.principal, "employee_id", None)
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise AuthenticatedIntakeTaskFactoryError("trusted Foundation employee identity is required")
        if not isinstance(signal, TIAIntakeSignal):
            raise AuthenticatedIntakeTaskFactoryError("persisted TIA Intake signal is required")
        if signal.status not in {IntakeSignalStatus.RESEARCH, IntakeSignalStatus.EVIDENCE_REVIEW}:
            raise AuthenticatedIntakeTaskFactoryError("Intake signal is not ready for research task creation")
        if not isinstance(request_id, str) or not request_id.strip():
            raise AuthenticatedIntakeTaskFactoryError("exact TradeRequest reference is required")
        if not all((signal.scope.group_id, signal.scope.company_id, signal.scope.business_id)):
            raise AuthenticatedIntakeTaskFactoryError("exact Group/Company/Business scope is required")

        now = self.clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise AuthenticatedIntakeTaskFactoryError("task factory clock must return an aware datetime")

        try:
            raw_payload = self.payload_builder(context, signal, request_id)
            if not isinstance(raw_payload, Mapping):
                raise TypeError("payload builder must return a mapping")
            serialized_payload = json.dumps(
                dict(raw_payload), sort_keys=True, separators=(",", ":"), allow_nan=False,
            )
            payload = json.loads(serialized_payload)
            correlation_id = self.correlation_id_factory()
            if not isinstance(correlation_id, str) or not correlation_id.strip():
                raise ValueError("correlation id must be non-empty text")
        except Exception:
            raise AuthenticatedIntakeTaskFactoryError(
                "trusted Intake task payload or correlation could not be constructed"
            ) from None

        identity = json.dumps({
            "signal_id": signal.signal_id,
            "signal_version": signal.version,
            "request_id": request_id,
            "role_id": self.role_id,
            "input_contract": self.input_contract,
        }, sort_keys=True, separators=(",", ":"))
        digest = sha256(identity.encode("utf-8")).hexdigest()

        try:
            return AgentTaskEnvelope(
                task_id=f"tia-intake-{digest[:24]}",
                role_id=self.role_id,
                scope=signal.scope,
                correlation_id=correlation_id,
                request_id=request_id,
                input_contract=self.input_contract,
                input_payload=payload,
                expected_output_contract=self.expected_output_contract,
                idempotency_key=f"tia-intake:{digest}",
                created_at=now,
                deadline_at=now + self.deadline_ttl,
                attempt_limit=self.attempt_limit,
                constraints=self.constraints,
                requested_capabilities=self.requested_capabilities,
                execution_policy=self.execution_policy,
                data_classification=self.data_classification,
            )
        except Exception:
            raise AuthenticatedIntakeTaskFactoryError(
                "task envelope does not satisfy the configured TIA role contract"
            ) from None
