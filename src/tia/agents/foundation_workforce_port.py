"""Provider-neutral, read-only Foundation workforce boundary for TIA.

TIA consumes immutable workforce facts through this port; it does not depend on
Foundation repository dictionaries. The repository adapter is a reference
implementation only. A future Foundation PostgreSQL adapter must preserve exact
scope semantics and participate in the same transaction composition before it
can be used for atomic task claims.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from group_foundation.models import AssignmentStatus, IdentityStatus, Scope


@dataclass(frozen=True, slots=True)
class FoundationWorkerIdentity:
    identity_id: str
    employee_id: str
    principal_type: str
    status: IdentityStatus


@dataclass(frozen=True, slots=True)
class FoundationWorkerDirectoryRecord:
    employee_id: str
    workforce_type: str
    identities: tuple[FoundationWorkerIdentity, ...]


class FoundationWorkforcePort(Protocol):
    """Read-only Foundation workforce facts required by governed TIA claims."""

    @property
    def connection(self): ...

    def get_worker_directory_record(
        self, employee_id: str,
    ) -> FoundationWorkerDirectoryRecord | None:
        """Return the employee and every registered identity for that employee."""
        ...

    def resolve_principal_ref(self, worker_id: str) -> str:
        """Return the stable principal reference, rejecting missing/ambiguous identity."""
        ...

    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        """Require exactly one active assignment at the exact Group/Company/Business scope."""
        ...

    def list_active_business_scopes(
        self, employee_id: str, *, role_id: str,
    ) -> tuple[Scope, ...]:
        """Enumerate exact Business scopes with one active assignment for this employee/role."""
        ...

    def refresh_read_model(self) -> None:
        """Refresh cached Foundation facts inside the caller-owned transaction."""
        ...



class RepositoryFoundationWorkforceAdapter:
    """Read-only adapter over a Foundation RegistryRepository implementation.

    This adapter deliberately contains all repository-dictionary knowledge.
    It is not a cross-store coordinator and does not make a TIA claim atomic
    with a separately connected Foundation database.
    """

    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(self, repository) -> None:
        required = ("employees", "identities")
        if repository is None or not all(hasattr(repository, name) for name in required):
            raise TypeError("A Foundation workforce repository is required")
        self._repository = repository

    @property
    def connection(self):
        return getattr(self._repository, "connection", None)

    def refresh_read_model(self) -> None:
        """Refresh the reference repository only when its caller owns a transaction."""
        connection = self.connection
        if connection is None or not getattr(connection, "in_transaction", False):
            return
        refresh = getattr(self._repository, "refresh_read_model", None)
        if not callable(refresh):
            raise RuntimeError(
                "Transactional Foundation workforce adapter requires a read-model refresh"
            )
        refresh()

    def get_worker_directory_record(
        self, employee_id: str,
    ) -> FoundationWorkerDirectoryRecord | None:
        employee = self._repository.employees.get(employee_id)
        if employee is None:
            return None
        identities = tuple(
            FoundationWorkerIdentity(
                identity_id=getattr(item, "identity_id", ""),
                employee_id=item.employee_id,
                principal_type=item.principal_type,
                status=IdentityStatus(item.status),
            )
            for item in self._repository.identities.values()
            if item.employee_id == employee_id
        )
        return FoundationWorkerDirectoryRecord(
            employee_id=employee_id,
            workforce_type=getattr(employee, "workforce_type", ""),
            identities=identities,
        )

    def resolve_principal_ref(self, worker_id: str) -> str:
        record = self.get_worker_directory_record(worker_id)
        if record is None or len(record.identities) != 1:
            raise LookupError("Foundation principal identity is missing or ambiguous")
        return f"principal:{record.identities[0].identity_id}"

    def has_active_assignment(
        self, employee_id: str, *, scope: Scope, allowed_role_ids: tuple[str, ...],
    ) -> bool:
        repository = self._repository
        required = ("assignments", "roles", "groups", "companies", "businesses")
        if not all(hasattr(repository, name) for name in required):
            return False
        if employee_id not in repository.employees or scope.group_id not in repository.groups:
            return False
        company = repository.companies.get(scope.company_id)
        business = repository.businesses.get(scope.business_id)
        if (
            company is None or business is None
            or company.group_id != scope.group_id
            or business.group_id != scope.group_id
            or business.company_id != scope.company_id
        ):
            return False
        matches = tuple(
            assignment for assignment in repository.assignments.values()
            if assignment.employee_id == employee_id
            and assignment.role_id in allowed_role_ids
            and assignment.role_id in repository.roles
            and AssignmentStatus(assignment.status) in self.ACTIVE_ASSIGNMENT_STATUSES
            and assignment.scope == scope
        )
        return len(matches) == 1


    def list_active_business_scopes(
        self, employee_id: str, *, role_id: str,
    ) -> tuple[Scope, ...]:
        """Return unique, exact Business scopes assigned to this employee and role."""
        repository = self._repository
        required = ("assignments", "roles", "groups", "companies", "businesses", "employees")
        if not all(hasattr(repository, name) for name in required):
            return ()
        if employee_id not in repository.employees or role_id not in repository.roles:
            return ()
        counts: dict[Scope, int] = {}
        for assignment in repository.assignments.values():
            if (
                assignment.employee_id != employee_id
                or assignment.role_id != role_id
                or AssignmentStatus(assignment.status) not in self.ACTIVE_ASSIGNMENT_STATUSES
            ):
                continue
            scope = assignment.scope
            if not isinstance(scope, Scope) or not all((scope.group_id, scope.company_id, scope.business_id)):
                continue
            company = repository.companies.get(scope.company_id)
            business = repository.businesses.get(scope.business_id)
            if (
                scope.group_id not in repository.groups or company is None or business is None
                or company.group_id != scope.group_id
                or business.group_id != scope.group_id
                or business.company_id != scope.company_id
            ):
                continue
            counts[scope] = counts.get(scope, 0) + 1
        return tuple(sorted(
            (scope for scope, count in counts.items() if count == 1),
            key=lambda item: (item.group_id, item.company_id, item.business_id),
        ))
