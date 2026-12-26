"""Fail-closed authenticated TIA Intake task enqueue boundary.

The request envelope is issued by Foundation's RequestAuthenticationGuard.
The host binds/revalidates it for the operation and authorizes the exact
persisted Business scope before loading Intake or D03 detail. It never revokes
the user's authenticated session at the end of an ordinary request.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from group_foundation.models import Scope
from group_foundation.request_boundary import AuthenticatedRequest, RequestAuthenticationGuard
from group_foundation.trusted_identity import TrustedRequestContext
from tia.intake.models import TIAIntakeSignal
from tia.intake.permission_governance import TIA_INTAKE_TASK_ENQUEUE_PERMISSION
from tia.intake.postgres_repository import PostgreSQLIntakeSignalRepository
from tia.research_integration.contracts import ResearchSourceMetadata
from tia.research_integration.intake_evidence import IntakeSignalProvenancePacket

from .contracts import AgentTaskEnvelope
from .postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
from .task_payload_intake_planner import VerifiedIntakePayloadMappingSet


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


class AuthenticatedRequestProvider(Protocol):
    """Transport adapter returning a Foundation-issued request envelope."""

    def resolve_current_request(self) -> AuthenticatedRequest:
        """Authenticate/resume the host request; never accept actor or scope claims."""
        ...


class AuthenticatedIntakeScopeReader(Protocol):
    """Resolve only the persisted scope for a signal selector, not its details."""

    def resolve_signal_scope(
        self, context: TrustedRequestContext, signal_id: str,
    ) -> Scope:
        ...


class AuthenticatedIntakeReader(Protocol):
    """Read persisted Intake signal and field mappings after scope authorization."""

    def load_signal(
        self, context: TrustedRequestContext, signal_id: str,
    ) -> TIAIntakeSignal: ...

    def load_verified_payload_mapping_set(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> VerifiedIntakePayloadMappingSet: ...



class AuthenticatedIntakePayloadMappingReader(Protocol):
    """Load exact persisted payload mappings under the already-authorized context."""

    def load_verified_payload_mapping_set(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> VerifiedIntakePayloadMappingSet:
        ...


@dataclass(frozen=True, slots=True)
class PostgreSQLAuthenticatedIntakeSignalReader:
    """Bridge the Intake host to the caller-managed PostgreSQL signal repository.

    Scope lookup returns only scope metadata. Signal detail lookup is separate
    and Business-filtered; the host must perform Foundation authorization
    between these two calls. Payload mappings remain a separate trusted port.
    """

    repository: PostgreSQLIntakeSignalRepository
    mapping_reader: AuthenticatedIntakePayloadMappingReader

    def __post_init__(self) -> None:
        if not isinstance(self.repository, PostgreSQLIntakeSignalRepository):
            raise TypeError("PostgreSQLIntakeSignalRepository is required")
        if not callable(getattr(self.mapping_reader, "load_verified_payload_mapping_set", None)):
            raise TypeError("verified DELIVERED mapping-set reader is required")
        mapping_connection = getattr(self.mapping_reader, "connection", None)
        if mapping_connection is not None and mapping_connection is not self.repository.connection:
            raise ValueError("Intake signal and payload mapping readers must share the exact PostgreSQL connection")

    @property
    def connection(self):
        return self.repository.connection

    def resolve_signal_scope(
        self, context: TrustedRequestContext, signal_id: str,
    ) -> Scope:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")
        return self.repository.get_scope_for_signal(signal_id)

    def load_signal(
        self, context: TrustedRequestContext, signal_id: str,
    ) -> TIAIntakeSignal:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")
        scope = self.repository.get_scope_for_signal(signal_id)
        if not scope.business_id:
            raise AuthenticatedIntakeHostError("Intake signal has no Business scope")
        return self.repository.get_for_business(
            signal_id, business_id=scope.business_id,
        )

    def load_verified_payload_mapping_set(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> VerifiedIntakePayloadMappingSet:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")
        return self.mapping_reader.load_verified_payload_mapping_set(
            context, signal_id, request_id,
        )

class AuthenticatedD03TaskProvenanceReader(Protocol):
    """Read exact D03 provenance records and verify evidence bytes under context."""

    def load_provenance_packet(
        self, context: TrustedRequestContext, signal: TIAIntakeSignal, request_id: str,
    ) -> IntakeSignalProvenancePacket: ...

    def load_current_approved_sources(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
    ) -> tuple[ResearchSourceMetadata, ...]: ...

    def verify_evidence_readback(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
        approved_sources: tuple[ResearchSourceMetadata, ...],
    ) -> bool:
        """Read exact stored bytes and verify each referenced content hash."""


class AuthenticatedTaskFactory(Protocol):
    """Create a worker-bound task from authenticated request and persisted Intake."""

    def build_task(
        self, context: TrustedRequestContext, signal: TIAIntakeSignal, request_id: str,
    ) -> AgentTaskEnvelope: ...


@dataclass(frozen=True, slots=True)
class AuthenticatedIntakeTaskHost:
    """Authorize exact Business scope, verify provenance, then enqueue atomically.

    The host is bound to the dedicated Owner-approved Intake enqueue permission.
    Foundation must still find an active exact-scope role mapping or Business
    grant; this code does not create one and never infers a beneficiary or scope.
    """

    request_provider: AuthenticatedRequestProvider
    request_guard: RequestAuthenticationGuard
    foundation: object
    scope_reader: AuthenticatedIntakeScopeReader
    scope_permission: str
    intake_reader: AuthenticatedIntakeReader
    d03_reader: AuthenticatedD03TaskProvenanceReader
    task_factory: AuthenticatedTaskFactory
    task_composition: PostgreSQLD03TaskProvenanceComposition
    runtime: object
    clock: object | None = None

    def __post_init__(self) -> None:
        required = (
            (self.request_provider, "resolve_current_request"),
            (self.request_guard, "bind"),
            (self.foundation, "check_scope_access_as"),
            (self.scope_reader, "resolve_signal_scope"),
            (self.intake_reader, "load_signal"),
            (self.intake_reader, "load_verified_payload_mapping_set"),
            (self.d03_reader, "load_provenance_packet"),
            (self.d03_reader, "load_current_approved_sources"),
            (self.d03_reader, "verify_evidence_readback"),
            (self.task_factory, "build_task"),
        )
        if any(not callable(getattr(owner, method, None)) for owner, method in required):
            raise TypeError("all authenticated Intake host ports must be configured")
        if not isinstance(self.scope_permission, str) or not self.scope_permission.strip():
            raise TypeError("an explicit Foundation scope permission is required")
        if self.scope_permission != TIA_INTAKE_TASK_ENQUEUE_PERMISSION:
            raise ValueError("Authenticated Intake host must use the dedicated TIA task-enqueue permission")
        if not isinstance(self.task_composition, PostgreSQLD03TaskProvenanceComposition):
            raise TypeError("PostgreSQLD03TaskProvenanceComposition is required")
        if self.runtime is None or getattr(self.runtime, "task_provenance_composition", None) is not self.task_composition:
            raise ValueError(
                "Authenticated Intake host and routed runtime must share the exact D03 provenance composition"
            )
        intake_connection = getattr(self.intake_reader, "connection", None)
        task_connection = self.task_composition.task_store.connection
        if intake_connection is not None and intake_connection is not task_connection:
            raise ValueError(
                "PostgreSQL Intake reader and task/provenance stores must share the exact connection"
            )
        if self.clock is not None and not callable(self.clock):
            raise TypeError("clock must be callable")

    def enqueue(self, submission: IntakeTaskSubmission) -> bool:
        """Revalidate request, authorize exact scope, then enqueue task + plan."""
        if not isinstance(submission, IntakeTaskSubmission):
            raise TypeError("an IntakeTaskSubmission selector is required")

        try:
            request = self.request_provider.resolve_current_request()
            if not isinstance(request, AuthenticatedRequest):
                raise AuthenticatedIntakeHostError(
                    "Foundation did not provide an authenticated request envelope"
                )

            # bind() revalidates the Foundation-issued context/session and binds
            # correlation for every downstream operation. It does not revoke the
            # user's long-lived session when the request completes.
            with self.request_guard.bind(request) as context:
                if not isinstance(context, TrustedRequestContext):
                    raise AuthenticatedIntakeHostError(
                        "Foundation request boundary returned an invalid trusted context"
                    )
                now = self.clock() if self.clock is not None else datetime.now(timezone.utc)
                if (
                    not isinstance(now, datetime)
                    or now.tzinfo is None
                    or now.utcoffset() is None
                ):
                    raise AuthenticatedIntakeHostError("host clock returned invalid time bounds")

                # This first read returns only the persisted scope for the opaque
                # selector. No signal details, payload mappings or D03 evidence
                # may be loaded until Foundation accepts this exact scope.
                exact_scope = self.scope_reader.resolve_signal_scope(
                    context, submission.signal_id,
                )
                if not isinstance(exact_scope, Scope) or not exact_scope.business_id:
                    raise AuthenticatedIntakeHostError(
                        "persisted Intake signal has no exact Business scope"
                    )
                self.foundation.check_scope_access_as(
                    context,
                    permission=self.scope_permission,
                    scope=exact_scope,
                )

                signal = self.intake_reader.load_signal(context, submission.signal_id)
                if not isinstance(signal, TIAIntakeSignal) or signal.scope != exact_scope:
                    raise AuthenticatedIntakeHostError(
                        "persisted Intake signal is missing or its scope changed"
                    )
                mapping_set = self.intake_reader.load_verified_payload_mapping_set(
                    context, submission.signal_id, submission.request_id,
                )
                if (
                    not isinstance(mapping_set, VerifiedIntakePayloadMappingSet)
                    or mapping_set.metadata.audit_delivery_state != "DELIVERED"
                    or mapping_set.metadata.signal_id != submission.signal_id
                    or mapping_set.metadata.request_id != submission.request_id
                    or mapping_set.metadata.scope != exact_scope
                    or mapping_set.metadata.parent_signal_version != signal.version
                ):
                    raise AuthenticatedIntakeHostError(
                        "latest immutable Intake mapping set is not DELIVERED or is stale/mismatched"
                    )
                packet = self.d03_reader.load_provenance_packet(
                    context, signal, submission.request_id,
                )
                if (
                    not isinstance(packet, IntakeSignalProvenancePacket)
                    or packet.signal_id != signal.signal_id
                    or not packet.assembled
                    or not packet.project_id
                ):
                    raise AuthenticatedIntakeHostError(
                        "D03 provenance packet is incomplete or mismatched"
                    )
                approved_sources = self.d03_reader.load_current_approved_sources(
                    context, packet,
                )
                if self.d03_reader.verify_evidence_readback(
                    context, packet, approved_sources,
                ) is not True:
                    raise AuthenticatedIntakeHostError(
                        "D03 evidence byte read-back/integrity verification failed"
                    )
                task = self.task_factory.build_task(
                    context, signal, submission.request_id,
                )
                if (
                    not isinstance(task, AgentTaskEnvelope)
                    or task.request_id != submission.request_id
                    or task.scope != exact_scope
                ):
                    raise AuthenticatedIntakeHostError(
                        "task factory returned a mismatched or untrusted task envelope"
                    )

                # Revalidates exact leaf/source/evidence bindings and atomically
                # persists task + immutable plan on the shared PostgreSQL connection.
                return self.task_composition.enqueue_trusted_intake_task(
                    task=task,
                    signal=signal,
                    provenance_packet=packet,
                    mapping_set=mapping_set,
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
