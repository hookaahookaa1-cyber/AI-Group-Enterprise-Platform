"""Governed HR profile read/write service with purpose-limited audit."""
from __future__ import annotations

from contextlib import AbstractContextManager
from typing import Callable, Protocol

from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.tasks.application import (
    ScopedTaskAuthorizer,
    TrustedRequestContextVerifier,
)

from .models import HumanTalentProfile
from .repository import (
    SQLiteHumanTalentProfileRepository,
)


class EmployeeDirectoryVerifier(Protocol):
    def employee_exists(self, employee_id: str, *, group_id: str) -> bool:
        """Confirm the stable employee record exists in Foundation."""
        ...


class TalentProfileAuditSink(Protocol):
    def record_profile_event(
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
        """Record HR access/change metadata without duplicating profile content."""
        ...


class TalentProfileServiceError(RuntimeError):
    pass


class HumanTalentProfileService:
    """HR-authorized access to human talent profiles; no general-agent exposure."""

    def __init__(
        self,
        *,
        context_verifier: TrustedRequestContextVerifier,
        authorizer: ScopedTaskAuthorizer,
        employee_directory: EmployeeDirectoryVerifier,
        repository: SQLiteHumanTalentProfileRepository,
        audit_sink: TalentProfileAuditSink,
        transaction_context: Callable[[], AbstractContextManager],
        read_permission_ref: str,
        write_permission_ref: str,
    ) -> None:
        if (
            not isinstance(read_permission_ref, str) or not read_permission_ref.strip()
            or not isinstance(write_permission_ref, str) or not write_permission_ref.strip()
        ):
            raise ValueError("HR read and write permission references are mandatory")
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
            raise TalentProfileServiceError("A verified trusted request context is required")
        try:
            trusted = self.context_verifier.verify(context)
        except Exception as exc:
            raise TalentProfileServiceError("Trusted HR request context is invalid or inactive") from exc
        if not isinstance(trusted, TrustedRequestContext):
            raise TalentProfileServiceError("Context verifier returned an invalid trusted context")
        return trusted

    def _authorize(self, trusted, permission: str, profile: HumanTalentProfile | None = None, *, scope=None):
        target_scope = profile.scope if profile is not None else scope
        try:
            self.authorizer.require_scope(
                trusted.principal.employee_id,
                permission,
                target_scope,
            )
        except Exception as exc:
            raise TalentProfileServiceError("Foundation denied HR profile access for this actor or scope") from exc

    def create_profile(
        self,
        context: TrustedRequestContext,
        profile: HumanTalentProfile,
        *,
        purpose: str = "initial_hr_record",
    ) -> HumanTalentProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented HR purpose is required")
        if not isinstance(profile, HumanTalentProfile):
            raise TypeError("profile must be a HumanTalentProfile")
        if not self.employee_directory.employee_exists(
            profile.employee_id, group_id=profile.scope.group_id,
        ):
            raise TalentProfileServiceError("Target employee does not exist in Foundation")
        self._authorize(trusted, self.write_permission_ref, profile)
        with self.transaction_context():
            created = self.repository.create(profile)
            self.audit_sink.record_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=profile.employee_id,
                group_id=profile.scope.group_id,
                action="profile_created",
                profile_version=profile.version,
                purpose=purpose,
            )
        return created

    def update_profile(
        self,
        context: TrustedRequestContext,
        profile: HumanTalentProfile,
        *,
        expected_version: int,
        purpose: str,
    ) -> HumanTalentProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented HR purpose is required")
        if not isinstance(profile, HumanTalentProfile):
            raise TypeError("profile must be a HumanTalentProfile")
        if not self.employee_directory.employee_exists(
            profile.employee_id, group_id=profile.scope.group_id,
        ):
            raise TalentProfileServiceError("Target employee does not exist in Foundation")
        self._authorize(trusted, self.write_permission_ref, profile)
        with self.transaction_context():
            updated = self.repository.save(profile, expected_version=expected_version)
            self.audit_sink.record_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=profile.employee_id,
                group_id=profile.scope.group_id,
                action="profile_updated",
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
    ) -> HumanTalentProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented HR purpose is required")
        scope = self.repository.get_scope(employee_id)
        self._authorize(trusted, self.read_permission_ref, scope=scope)
        with self.transaction_context():
            profile = self.repository.get(employee_id)
            self.audit_sink.record_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=employee_id,
                group_id=scope.group_id,
                action="profile_read",
                profile_version=profile.version,
                purpose=purpose,
            )
        return profile

    def get_profile_version(
        self,
        context: TrustedRequestContext,
        employee_id: str,
        version: int,
        *,
        purpose: str,
    ) -> HumanTalentProfile:
        trusted = self._trusted(context)
        if not isinstance(purpose, str) or not purpose.strip():
            raise ValueError("A documented HR purpose is required")
        scope = self.repository.get_scope(employee_id)
        self._authorize(trusted, self.read_permission_ref, scope=scope)
        with self.transaction_context():
            profile = self.repository.get_version(employee_id, version)
            self.audit_sink.record_profile_event(
                actor_principal_id=trusted.principal.principal_id,
                actor_employee_id=trusted.principal.employee_id,
                employee_id=employee_id,
                group_id=scope.group_id,
                action="profile_version_read",
                profile_version=version,
                purpose=purpose,
            )
        return profile
