"""Fail-closed host boundary for authenticated TIA Intake task enqueue.

This module deliberately defines ports, not an authentication implementation.
The host obtains its trusted context from the active Foundation-authenticated
request/session; callers cannot pass or construct that context themselves.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from group_foundation.models import Scope
from tia.intake.models import TIAIntakeSignal
from tia.research_integration.contracts import ResearchSourceMetadata
from tia.research_integration.intake_evidence import IntakeSignalProvenancePacket

from .contracts import AgentTaskEnvelope
from .postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
from .task_payload_intake_planner import IntakeTaskPayloadFieldMapping


class AuthenticatedIntakeHostError(RuntimeError):
    """The authenticated Intake-to-task boundary could not safely proceed."""


@dataclass(frozen=True, slots=True)
class IntakeTaskSubmission:
    """Untrusted request selectors; no actor, role, scope or authorization fields."""

    signal_id: str
    request_id: str

    def __post_init__(self) -> None:
        for name in ("signal_id", "request_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")


class FoundationAuthenticatedRequestContext(Protocol):
    """Opaque context returned only by the trusted Foundation context provider."""

    @property
    def actor_ref(self) -> str: ...

    @property
    def scope(self) -> Scope: ...

    @property
    def expires_at(self) -> datetime: ...


class FoundationRequestContextProvider(Protocol):
    """Resolve and revoke authenticated principals from host-managed request state."""

    def resolve_current_context(self) -> FoundationAuthenticatedRequestContext:
        """Return a freshly authenticated context; never accept identity from body."""
        ...

    def close_context(self, context: FoundationAuthenticatedRequestContext) -> None:
        """Revoke/close the short-lived authenticated context and its session."""
        ...


class AuthenticatedIntakeReader(Protocol):
    """Read persisted Intake signal and field mappings under Foundation context."""

    def load_signal(
        self, context: FoundationAuthenticatedRequestContext, signal_id: str
    ) -> TIAIntakeSignal: ...

    def load_payload_field_mappings(
        self, context: FoundationAuthenticatedRequestContext, signal_id: str,
        request_id: str,
    ) -> tuple[IntakeTaskPayloadFieldMapping, ...]: ...


class AuthenticatedD03TaskProvenanceReader(Protocol):
    """Read exact D03 provenance records and verify evidence bytes under context."""

    def load_provenance_packet(
        self, context: FoundationAuthenticatedRequestContext,
        signal: TIAIntakeSignal,
    ) -> IntakeSignalProvenancePacket: ...

    def load_current_approved_sources(
        self, context: FoundationAuthenticatedRequestContext,
        packet: IntakeSignalProvenancePacket,
    ) -> tuple[ResearchSourceMetadata, ...]: ...

    def verify_evidence_readback(
        self, context: FoundationAuthenticatedRequestContext,
        packet: IntakeSignalProvenancePacket,
    ) -> bool:
        """Read exact stored bytes and verify each referenced content hash."""


class AuthenticatedTaskFactory(Protocol):
    """Create a worker-bound task from authenticated request and persisted Intake."""

    def build_task(
        self, context: FoundationAuthenticatedRequestContext,
        signal: TIAIntakeSignal, request_id: str,
    ) -> AgentTaskEnvelope: ...


@dataclass(frozen=True, slots=True)
class AuthenticatedIntakeTaskHost:
    """Orchestrate trusted Intake/D03 reads before atomic PostgreSQL task enqueue.

    Concrete context provider, repositories, task factory and D03 authorizer are
    host-owned dependencies. This adapter does not manufacture trusted identity
    or implement those dependencies. Missing/unconfigured dependencies fail
    closed. The task store and immutable provenance plan store must already be
    composed over the same caller-owned PostgreSQL connection.
    """

    context_provider: FoundationRequestContextProvider
    intake_reader: AuthenticatedIntakeReader
    d03_reader: AuthenticatedD03TaskProvenanceReader
    task_factory: AuthenticatedTaskFactory
    task_composition: PostgreSQLD03TaskProvenanceComposition
    clock: object | None = None

    def __post_init__(self) -> None:
        required = (
            (self.context_provider, "resolve_current_context"),
            (self.context_provider, "close_context"),
            (self.intake_reader, "load_signal"),
            (self.intake_reader, "load_payload_field_mappings"),
            (self.d03_reader, "load_provenance_packet"),
            (self.d03_reader, "load_current_approved_sources"),
            (self.d03_reader, "verify_evidence_readback"),
            (self.task_factory, "build_task"),
        )
        if any(not callable(getattr(owner, method, None)) for owner, method in required):
            raise TypeError("all authenticated Intake host ports must be configured")
        if not isinstance(self.task_composition, PostgreSQLD03TaskProvenanceComposition):
            raise TypeError("PostgreSQLD03TaskProvenanceComposition is required")
        if self.clock is not None and not callable(self.clock):
            raise TypeError("clock must be callable")

    def enqueue(self, submission: IntakeTaskSubmission) -> bool:
        """Resolve identity internally, re-read exact records, then enqueue atomically."""
        if not isinstance(submission, IntakeTaskSubmission):
            raise TypeError("an IntakeTaskSubmission selector is required")

        context = None
        try:
            context = self.context_provider.resolve_current_context()
            now = self.clock() if self.clock is not None else datetime.now(timezone.utc)
            if context is None or not isinstance(context.actor_ref, str) or not context.actor_ref.strip():
                raise AuthenticatedIntakeHostError("Foundation did not provide an authenticated actor")
            if not isinstance(context.scope, Scope):
                raise AuthenticatedIntakeHostError("Foundation did not provide an exact authorized scope")
            if (
                not isinstance(context.expires_at, datetime)
                or context.expires_at.tzinfo is None
                or context.expires_at.utcoffset() is None
                or not isinstance(now, datetime)
                or now.tzinfo is None
                or now.utcoffset() is None
                or not now < context.expires_at
            ):
                raise AuthenticatedIntakeHostError("Foundation request context is expired or has invalid time bounds")

            signal = self.intake_reader.load_signal(context, submission.signal_id)
            if not isinstance(signal, TIAIntakeSignal) or signal.scope != context.scope:
                raise AuthenticatedIntakeHostError("persisted Intake signal is missing or outside authenticated scope")
            mappings = self.intake_reader.load_payload_field_mappings(
                context, submission.signal_id, submission.request_id,
            )
            packet = self.d03_reader.load_provenance_packet(context, signal)
            if (
                not isinstance(packet, IntakeSignalProvenancePacket)
                or packet.signal_id != signal.signal_id
                or not packet.assembled
                or not packet.project_id
            ):
                raise AuthenticatedIntakeHostError("D03 provenance packet is incomplete or mismatched")
            if self.d03_reader.verify_evidence_readback(context, packet) is not True:
                raise AuthenticatedIntakeHostError("D03 evidence byte read-back/integrity verification failed")
            approved_sources = self.d03_reader.load_current_approved_sources(context, packet)
            task = self.task_factory.build_task(context, signal, submission.request_id)
            if (
                not isinstance(task, AgentTaskEnvelope)
                or task.request_id != submission.request_id
                or task.scope != context.scope
            ):
                raise AuthenticatedIntakeHostError("task factory returned a mismatched or untrusted task envelope")

            # The composition revalidates exact leaf/source/evidence bindings and
            # atomically writes task + immutable plan on its shared connection.
            return self.task_composition.enqueue_trusted_intake_task(
                task=task,
                signal=signal,
                provenance_packet=packet,
                field_mappings=mappings,
                approved_sources=approved_sources,
                issued_at=now,
            )
        except AuthenticatedIntakeHostError:
            raise
        except Exception as exc:
            # Do not leak provider/database exception text or sensitive metadata.
            raise AuthenticatedIntakeHostError(
                "authenticated Intake task enqueue failed closed"
            ) from exc
        finally:
            if context is not None:
                try:
                    self.context_provider.close_context(context)
                except Exception as exc:
                    # Never mask the primary failure or return success when revocation
                    # failed. A close failure after enqueue is an UNKNOWN outcome:
                    # caller must reconcile the same task identity, not resubmit anew.
                    raise AuthenticatedIntakeHostError(
                        "Foundation request context revocation failed; enqueue outcome requires reconciliation"
                    ) from exc
