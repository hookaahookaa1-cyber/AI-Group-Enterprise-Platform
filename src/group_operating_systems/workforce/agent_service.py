"""Owner/Technology-governed access to AI-agent capability profiles."""
from __future__ import annotations

from contextlib import AbstractContextManager
from typing import Callable, Protocol

from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.tasks.application import (
    ScopedTaskAuthorizer,
    TrustedRequestContextVerifier,
)

from .agent_models import AgentCapabilityProfile
from .agent_repository import SQLiteAgentCapabilityRepository


class AgentEmployeeDirectoryVerifier(Protocol):
    def employee_principal_matches(
        self, employee_id: str, principal_ref: str, *, group_id: str,
    ) -> bool:
        """Confirm the virtual workforce employee and stable principal binding in Foundation."""
        ...


class AgentCapabilityProfileAuditSink(Protocol):
    def record_agent_profile_event(
        self,
        *,
        actor_principal_id: str,
        actor_employee_id: str,
        employee_id: str,
        group_id: str,
        action: str,
        profile_version: int,
        purpose: str,
    ) -> None:
        """Record metadata only; never duplicate capability evidence or secrets."""
        ...


class AgentCapabilityProfileServiceError(RuntimeError):
    pass


class AgentCapabilityProfileService:
    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        employee_directory: AgentEmployeeDirectoryVerifier,
        repository: SQLiteAgentCapabilityRepository,
        audit_sink: AgentCapabilityProfileAuditSink,
        transaction_context: Callable[[], AbstractContextManager],
        read_permission_ref: str,
        write_permission_ref: str,
    ) -> None:
        if (
            not isinstance(read_permission_ref, str) or not read_permission_ref.strip()
            or not isinstance(write_permission_ref, str) or not write_permission_ref.strip()
        ):
            raise ValueError("Agent capability read and write permissions are mandatory")
        if not callable(transaction_context):
            raise TypeError("A shared transaction context factory is required")
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.employee_directory = employee_directory
        self.repository = repository
        self.audit_sink = audit_sink
        self.transaction_context = transaction_context
        self.read_permission_ref = read_permission_ref.strip()
        self.write_permission_ref = write_permission_ref.strip()

    def _trusted(self, context: TrustedRequestContext):
        if not isinstance(context, TrustedRequestContext):
            raise AgentCapabilityProfileServiceError("A verified trusted request context is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise AgentCapabilityProfileServiceError("Agent profile request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise AgentCapabilityProfileServiceError("Context verifier returned an invalid trusted context")
        return trusted

    def _authorize(self, trusted, permission: str, scope) -> None:
        try:
            self.authorizer.require_scope(trusted.principal.employee_id, permission, scope)
        except Exception as exc:
            raise AgentCapabilityProfileServiceError("Foundation denied agent capability profile access") from exc

    def create_profile(
        self,
        context: TrustedRequestContext,
        profile: AgentCapabilityProfile,
        *,
        purpose: str,
    ) -> AgentCapabilityProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented purpose is required")
        if not self.employee_directory.employee_principal_matches(
            profile.employee_id, profile.principal_ref, group_id=profile.scope.group_id,
        ):
            raise AgentCapabilityProfileServiceError("Agent employee and principal binding is not verified")
        self._authorize(trusted, self.write_permission_ref, profile.scope)
        with self.transaction_context():
            created = self.repository.create(profile)
            self.audit_sink.record_agent_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=profile.employee_id,
                group_id=profile.scope.group_id,
                action="agent_capability_profile_created",
                profile_version=profile.version,
                purpose=purpose,
            )
        return created

    def update_profile(
        self,
        context: TrustedRequestContext,
        profile: AgentCapabilityProfile,
        *,
        expected_version: int,
        purpose: str,
    ) -> AgentCapabilityProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented purpose is required")
        if not self.employee_directory.employee_principal_matches(
            profile.employee_id, profile.principal_ref, group_id=profile.scope.group_id,
        ):
            raise AgentCapabilityProfileServiceError("Agent employee and principal binding is not verified")
        self._authorize(trusted, self.write_permission_ref, profile.scope)
        with self.transaction_context():
            updated = self.repository.save(profile, expected_version=expected_version)
            self.audit_sink.record_agent_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=profile.employee_id,
                group_id=profile.scope.group_id,
                action="agent_capability_profile_updated",
                profile_version=profile.version,
                purpose=purpose,
            )
        return updated

    def get_profile(
        self,
        context: TrustedRequestContext,
        employee_id: str,
        *,
        purpose: str,
    ) -> AgentCapabilityProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented purpose is required")
        scope = self.repository.get_scope(employee_id)
        self._authorize(trusted, self.read_permission_ref, scope)
        with self.transaction_context():
            profile = self.repository.get(employee_id)
            self.audit_sink.record_agent_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=employee_id,
                group_id=scope.group_id,
                action="agent_capability_profile_read",
                profile_version=profile.version,
                purpose=purpose,
            )
        return profile
