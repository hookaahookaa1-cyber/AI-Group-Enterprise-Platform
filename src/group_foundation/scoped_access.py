"""Group/Company/Business scoped authorization shared by Group Operating Systems."""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import datetime, timezone
from uuid import uuid4

from .errors import AccessDeniedError, AuditAppendNotConfirmedError, InvalidRecordError, RecordNotFoundError
from .models import AssignmentStatus, IdentityStatus, PermissionStatus, Scope
from .repository import (
    AuditAppendReceipt, AuditAppendStatus, AuditEvent, ScopedPermissionGrant,
    audit_event_content_sha256,
)
from .permission_ids import is_valid_permission_id


_logger = logging.getLogger(__name__)

_AUDIT_APPEND_RESULT_CODES = frozenset({
    "PREWRITE_VALIDATION_REJECTED",
    "CALLER_TRANSACTION_ACTIVE",
    "NOT_AUTHORITATIVE_PRIMARY",
    "COMMITTED_INSERTED",
    "ALREADY_COMMITTED",
    "EVENT_ID_CONTENT_CONFLICT",
    "LOOKUP_UNAVAILABLE",
    "ACK_LOSS_CONFIRMED",
    "COMMIT_OUTCOME_UNKNOWN",
    "STAGED_IN_CALLER_UNIT_OF_WORK",
})
_COMMITTED_AUDIT_APPEND_RESULT_CODES = frozenset({
    "COMMITTED_INSERTED", "ALREADY_COMMITTED", "ACK_LOSS_CONFIRMED",
})

_AUTHORIZATION_EVENT_ID = re.compile(
    r"(?:authz-denied(?::(?:business-not-found|permission-catalogue|unknown-employee|assignment|role-permission))?"
    r"|identity-denied|owner-approval-denied|authz-allowed"
    r"|scope-authz-(?:allowed|denied)):[0-9a-f]{32}"
)
_AUTHORIZATION_RESOURCE_TYPES = frozenset({"business", "company", "group"})
_AUTHORIZATION_DENIAL_REASONS = frozenset({
    "Target business does not exist",
    "Permission is missing from or inactive in the permission catalogue",
    "Actor is not a registered employee",
    "No active role assignment covers this business scope",
    "No active Owner-approved role-permission mapping covers this action",
    "No active permission grant",
    "Explicit Owner approval is missing",
    "Requested Group/Company/Business scope does not exist or is inconsistent",
    "No active role assignment covers the requested scope",
    "No Owner-approved role-permission mapping covers this action and scope",
    "No active subject permission grant covers this scope",
    "Workforce identity is not Active",
    "Identity status is planned",
    "Identity status is provisioned",
    "Identity status is suspended",
    "Identity status is revoked",
})


def _bounded_authorization_text(
    value: object, maximum_utf8_bytes: int, *, allow_empty: bool = False,
) -> bool:
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        encoded = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    if (not encoded and not allow_empty) or len(encoded) > maximum_utf8_bytes:
        return False
    return all(unicodedata.category(character) != "Cc" for character in value)


def _is_valid_authorization_audit_event(event: AuditEvent) -> bool:
    """Validate the exact EC-02 envelope before any repository adapter is called."""
    if not isinstance(event, AuditEvent):
        return False
    if not _bounded_authorization_text(event.actor_id, 128):
        return False
    if not _bounded_authorization_text(event.resource_id, 128):
        return False
    if not _bounded_authorization_text(event.event_id, 128):
        return False
    if not _AUTHORIZATION_EVENT_ID.fullmatch(event.event_id):
        return False
    if not is_valid_permission_id(event.action):
        return False
    if (
        not isinstance(event.resource_type, str)
        or event.resource_type not in _AUTHORIZATION_RESOURCE_TYPES
    ):
        return False
    if event.scope_key != f"{event.resource_type}:{event.resource_id}":
        return False
    if not _bounded_authorization_text(event.scope_key, 137):
        return False
    if not isinstance(event.outcome, str) or event.outcome not in {"allowed", "denied"}:
        return False
    if event.outcome == "allowed":
        if event.reason != "":
            return False
    elif (
        not _bounded_authorization_text(event.reason, 128)
        or event.reason not in _AUTHORIZATION_DENIAL_REASONS
    ):
        return False
    if not _bounded_authorization_text(event.occurred_at, 64):
        return False
    try:
        occurred_at = datetime.fromisoformat(event.occurred_at.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    if occurred_at.tzinfo is None or occurred_at.utcoffset() != timezone.utc.utcoffset(occurred_at):
        return False
    if not _bounded_authorization_text(event.correlation_id, 128):
        return False
    return True


class ScopedAccessMixin:
    """Adds explicit scope-aware authorization without changing legacy business checks."""

    @staticmethod
    def scope_key_for(scope: Scope) -> str:
        if scope.business_id is not None:
            return f"business:{scope.business_id}"
        if scope.company_id is not None:
            return f"company:{scope.company_id}"
        return f"group:{scope.group_id}"

    @staticmethod
    def _scope_covers(grant_scope: Scope, requested_scope: Scope) -> bool:
        if grant_scope.group_id != requested_scope.group_id:
            return False
        if requested_scope.company_id is None:
            return grant_scope.company_id is None and grant_scope.business_id is None
        if requested_scope.business_id is None:
            return (
                grant_scope.business_id is None
                and grant_scope.company_id in (None, requested_scope.company_id)
            )
        return (
            grant_scope.company_id in (None, requested_scope.company_id)
            and grant_scope.business_id in (None, requested_scope.business_id)
        )

    def _scope_exists(self, scope: Scope) -> bool:
        group = self.repository.get_group(scope.group_id)
        if group is None:
            return False
        if scope.company_id is None:
            return scope.business_id is None
        company = self.repository.get_company(scope.company_id)
        if company is None or company.group_id != scope.group_id:
            return False
        if scope.business_id is None:
            return True
        business = self.repository.get_business(scope.business_id)
        return (
            business is not None
            and business.group_id == scope.group_id
            and business.company_id == scope.company_id
        )

    def _active_assignment_covers_scope(self, actor_id: str, scope: Scope) -> bool:
        active_statuses = {
            AssignmentStatus.ASSIGNED,
            AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }
        for assignment in self.repository.list_assignments():
            if assignment.employee_id != actor_id:
                continue
            if AssignmentStatus(assignment.status) not in active_statuses:
                continue
            role = self.repository.get_role(assignment.role_id)
            if role is None:
                continue
            if role.department_id is not None and self.repository.get_department(role.department_id) is None:
                continue
            if self._scope_covers(assignment.scope, scope):
                return True
        return False

    def _role_permission_covers_scope(self, actor_id: str, permission: str, scope: Scope) -> bool:
        assigned_roles = {
            assignment.role_id
            for assignment in self.repository.list_assignments()
            if assignment.employee_id == actor_id
            and AssignmentStatus(assignment.status) in {
                AssignmentStatus.ASSIGNED, AssignmentStatus.ACCEPTED,
                AssignmentStatus.IN_PROGRESS, AssignmentStatus.PENDING_REVIEW,
                AssignmentStatus.PENDING_APPROVAL,
            }
            and self.repository.get_role(assignment.role_id) is not None
            and self._scope_covers(assignment.scope, scope)
        }
        return any(
            mapping.active
            and mapping.role_id in assigned_roles
            and mapping.permission == permission
            and self._scope_covers(mapping.scope, scope)
            for mapping in self.repository.list_role_permissions()
        )

    def _permission_grant_covers_scope(self, actor_id: str, permission: str, scope: Scope) -> bool:
        scoped = any(
            grant.active
            and grant.subject_id == actor_id
            and grant.permission == permission
            and self._scope_covers(grant.scope, scope)
            for grant in self.repository.list_scoped_grants()
        )
        legacy_business = (
            scope.business_id is not None
            and any(
                grant.active
                and grant.subject_id == actor_id
                and grant.permission == permission
                and grant.business_id == scope.business_id
                for grant in self.repository.list_permission_grants()
            )
        )
        return scoped or legacy_business

    def _append_audit_in_transaction(self, event: AuditEvent) -> None:
        """Append mutation audit inside the existing repository transaction."""
        with self.repository.transaction():
            self.repository.append_audit(event)

    def _append_authorization_audit(
        self, event: AuditEvent, *, allow_staged: bool = False,
    ) -> tuple[bool, str]:
        """Validate the EC-02 envelope and Foundation receipt before accepting an audit append."""
        try:
            valid_event = _is_valid_authorization_audit_event(event)
        except Exception:
            valid_event = False
        if not valid_event:
            return False, "InvalidEvent"
        try:
            if (
                allow_staged
                and getattr(self.repository, "audit_append_staged_is_atomic", False) is True
            ):
                append_staged = getattr(self.repository, "append_audit_once_staged", None)
                if not callable(append_staged):
                    return False, "StagedAppendUnsupported"
                receipt = append_staged(event)
            else:
                receipt = self.repository.append_audit_once(event)
        except Exception as exc:
            return False, type(exc).__name__

        expected_fingerprint = audit_event_content_sha256(event)
        if (
            not isinstance(receipt, AuditAppendReceipt)
            or receipt.schema != "tia.foundation.audit-append.v1"
            or receipt.event_id != event.event_id
            or receipt.content_sha256 != expected_fingerprint
            or not isinstance(receipt.status, AuditAppendStatus)
            or not isinstance(receipt.result_code, str)
            or receipt.result_code not in _AUDIT_APPEND_RESULT_CODES
            or (
                receipt.transaction_ref is not None
                and (
                    not isinstance(receipt.transaction_ref, str)
                    or not receipt.transaction_ref.strip()
                )
            )
        ):
            return False, "InvalidReceipt"

        if receipt.status is AuditAppendStatus.COMMITTED:
            if (
                receipt.result_code in _COMMITTED_AUDIT_APPEND_RESULT_CODES
                and receipt.transaction_ref is None
            ):
                return True, ""
            return False, "InvalidReceipt"

        if (
            allow_staged
            and getattr(self.repository, "audit_append_staged_is_atomic", False) is True
            and receipt.status is AuditAppendStatus.STAGED
            and receipt.result_code == "STAGED_IN_CALLER_UNIT_OF_WORK"
            and isinstance(receipt.transaction_ref, str)
            and bool(receipt.transaction_ref.strip())
        ):
            return True, ""
        return False, "UnconfirmedReceipt"

    def _append_denial_audit(self, event: AuditEvent) -> None:
        """Best-effort typed append; the original denial remains the primary result."""
        confirmed, failure_type = self._append_authorization_audit(event)
        if confirmed:
            return
        # Payload-free diagnostic only; no durable incident or alert delivery is claimed.
        try:
            _logger.error(
                "Authorization denial audit append was not confirmed; denial remains in force",
                extra={
                    "failure_code": "authorization_denial_audit_append_failed",
                    "failure_type": failure_type,
                },
            )
        except Exception:
            # A failing logging handler must not replace the primary denial.
            pass

    def _audit_scope_denial(self, actor_id: str, permission: str, scope: Scope, reason: str) -> None:
        resource_type = "business" if scope.business_id else "company" if scope.company_id else "group"
        resource_id = scope.business_id or scope.company_id or scope.group_id
        self._append_denial_audit(AuditEvent(
            event_id=f"scope-authz-denied:{uuid4().hex}",
            actor_id=actor_id, action=permission, resource_type=resource_type,
            resource_id=resource_id, scope_key=self.scope_key_for(scope),
            outcome="denied", reason=reason,
        ))

    def require_scope(
        self, actor_id: str, permission: str, scope: Scope, *, allow_staged: bool = False,
    ) -> None:
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if not is_valid_permission_id(permission):
            raise InvalidRecordError("Permission identifier is invalid")

        snapshot = self.repository.get_scope_authorization_snapshot(
            actor_id, permission, scope, owner_id=self.owner_id,
        )
        if not snapshot.scope_exists:
            self._audit_scope_denial(actor_id, permission, scope, "Requested Group/Company/Business scope does not exist or is inconsistent")
            raise RecordNotFoundError("Requested scope was not found")

        definition = snapshot.permission_definition
        if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
            self._audit_scope_denial(actor_id, permission, scope, "Permission is missing from or inactive in the permission catalogue")
            raise AccessDeniedError("Permission is missing from the active permission catalogue")
        if not snapshot.employee_exists:
            self._audit_scope_denial(actor_id, permission, scope, "Actor is not a registered employee")
            raise AccessDeniedError("Access denied: actor is not a registered employee")

        active_statuses = {
            AssignmentStatus.ASSIGNED,
            AssignmentStatus.ACCEPTED,
            AssignmentStatus.IN_PROGRESS,
            AssignmentStatus.PENDING_REVIEW,
            AssignmentStatus.PENDING_APPROVAL,
        }
        role_by_id = {role.role_id: role for role in snapshot.roles}
        active_assignments = tuple(
            assignment for assignment in snapshot.assignments
            if AssignmentStatus(assignment.status) in active_statuses
            and assignment.role_id in role_by_id
            and (
                role_by_id[assignment.role_id].department_id is None
                or role_by_id[assignment.role_id].department_id in snapshot.department_ids
            )
            and self._scope_covers(assignment.scope, scope)
        )
        if not active_assignments:
            self._audit_scope_denial(actor_id, permission, scope, "No active role assignment covers the requested scope")
            raise AccessDeniedError("Access denied: no active assignment for this scope")

        assigned_roles = {assignment.role_id for assignment in active_assignments}
        if not any(
            mapping.active
            and mapping.role_id in assigned_roles
            and mapping.permission == permission
            and self._scope_covers(mapping.scope, scope)
            for mapping in snapshot.role_permissions
        ):
            self._audit_scope_denial(actor_id, permission, scope, "No Owner-approved role-permission mapping covers this action and scope")
            raise AccessDeniedError("Access denied: assigned role is not authorized for this permission")

        scoped_grant = any(
            grant.active
            and grant.subject_id == actor_id
            and grant.permission == permission
            and self._scope_covers(grant.scope, scope)
            for grant in snapshot.scoped_grants
        )
        legacy_business_grant = (
            scope.business_id is not None
            and any(
                grant.active
                and grant.subject_id == actor_id
                and grant.permission == permission
                and grant.business_id == scope.business_id
                for grant in snapshot.legacy_grants
            )
        )
        if not (scoped_grant or legacy_business_grant):
            self._audit_scope_denial(actor_id, permission, scope, "No active subject permission grant covers this scope")
            raise AccessDeniedError("Access denied: no active permission grant for this scope")

        identity = snapshot.identity
        if identity is not None and IdentityStatus(identity.status) != IdentityStatus.ACTIVE:
            self._audit_scope_denial(actor_id, permission, scope, "Workforce identity is not Active")
            raise AccessDeniedError("Workforce identity must be Active to access scoped resources")

        if definition.owner_reserved and not snapshot.owner_approval_exists:
            self._audit_scope_denial(actor_id, permission, scope, "Explicit Owner approval is missing")
            raise AccessDeniedError("Owner-reserved action requires explicit Owner approval")

        resource_type = "business" if scope.business_id else "company" if scope.company_id else "group"
        resource_id = scope.business_id or scope.company_id or scope.group_id
        event = AuditEvent(
            event_id=f"scope-authz-allowed:{uuid4().hex}",
            actor_id=actor_id, action=permission, resource_type=resource_type,
            resource_id=resource_id, scope_key=self.scope_key_for(scope),
            outcome="allowed",
        )
        confirmed, _failure_type = self._append_authorization_audit(event, allow_staged=allow_staged)
        if not confirmed:
            raise AuditAppendNotConfirmedError(
                "Authorization audit append was not confirmed"
            )

    def grant_scoped_permission(
        self, *, grant_id: str, subject_id: str, permission: str,
        scope: Scope, approved_by: str,
    ) -> ScopedPermissionGrant:
        if not is_valid_permission_id(permission):
            raise InvalidRecordError("Permission identifier is invalid")
        if approved_by != self.owner_id:
            raise AccessDeniedError("Scoped permission grants require the enrolled Owner")
        with self.repository.transaction():
            if not self._scope_exists(scope):
                raise RecordNotFoundError("Requested Group/Company/Business scope does not exist")
            if self.repository.get_employee(subject_id) is None:
                raise RecordNotFoundError(f"Employee not found: {subject_id}")
            definition = self.repository.get_permission_definition(permission)
            if definition is None or PermissionStatus(definition.status) != PermissionStatus.ACTIVE:
                raise AccessDeniedError("Permission must be active before it can be granted")
            grant = ScopedPermissionGrant(
                grant_id=grant_id, subject_id=subject_id, permission=permission,
                scope=scope, approved_by=approved_by, active=True,
            )
            resource_type = "business" if scope.business_id else "company" if scope.company_id else "group"
            resource_id = scope.business_id or scope.company_id or scope.group_id
            self.repository.add_scoped_grant(grant)
            self.repository.append_audit(AuditEvent(
                event_id=f"scoped-grant-created:{uuid4().hex}",
                actor_id=approved_by, action="permission.grant",
                resource_type=resource_type, resource_id=resource_id,
                scope_key=self.scope_key_for(scope), outcome="allowed",
                reason=f"Owner-approved scoped permission grant created: {grant_id}",
            ))
        return grant

    def revoke_scoped_permission(self, grant_id: str, *, revoked_by: str) -> None:
        if revoked_by != self.owner_id:
            raise AccessDeniedError("Scoped permission revocation requires the enrolled Owner")
        with self.repository.transaction():
            grant = self.repository.get_scoped_grant(grant_id)
            if grant is None:
                raise RecordNotFoundError(f"Scoped permission grant not found: {grant_id}")
            resource_type = "business" if grant.scope.business_id else "company" if grant.scope.company_id else "group"
            resource_id = grant.scope.business_id or grant.scope.company_id or grant.scope.group_id
            self.repository.revoke_scoped_grant(grant_id)
            self.repository.append_audit(AuditEvent(
                event_id=f"scoped-grant-revoked:{uuid4().hex}",
                actor_id=revoked_by, action="permission.revoke",
                resource_type=resource_type, resource_id=resource_id,
                scope_key=self.scope_key_for(grant.scope), outcome="allowed",
                reason=f"Owner revoked scoped permission grant: {grant_id}",
            ))
