"""PostgreSQL read-only implementation of the Foundation workforce port.

The canonical organization/workforce/identity tables are created by
PostgreSQLFoundationScopedAuthorizationStore. Reads own a short transaction
only when the connection is idle; an existing caller Unit-of-Work is never
committed or rolled back here.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from group_foundation.models import AssignmentStatus, IdentityStatus, Scope

from .foundation_workforce_port import (
    FoundationWorkerDirectoryRecord,
    FoundationWorkerIdentity,
)


class PostgreSQLFoundationWorkforcePort:
    ACTIVE_ASSIGNMENT_STATUSES = frozenset({
        AssignmentStatus.ASSIGNED,
        AssignmentStatus.ACCEPTED,
        AssignmentStatus.IN_PROGRESS,
        AssignmentStatus.PENDING_REVIEW,
        AssignmentStatus.PENDING_APPROVAL,
    })

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        with self._read_transaction():
            missing = self._connection.execute("""
                SELECT required.table_name
                FROM (VALUES
                    ('groups'),('companies'),('businesses'),('employees'),
                    ('job_roles'),('assignments'),('principal_identities')
                ) AS required(table_name)
                WHERE to_regclass(required.table_name) IS NULL
                ORDER BY required.table_name
            """).fetchall()
        if missing:
            raise RuntimeError(
                "PostgreSQL Foundation workforce schema is incomplete: "
                + ", ".join(row[0] for row in missing)
            )

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def _read_transaction(self) -> Iterator[None]:
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                yield
        else:
            yield

    def refresh_read_model(self) -> None:
        """PostgreSQL reads are direct; there is no cached read model to refresh."""
        return None

    def get_worker_directory_record(
        self, employee_id: str,
    ) -> FoundationWorkerDirectoryRecord | None:
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT e.employee_id,e.workforce_type,
                          i.identity_id,i.employee_id,i.principal_type,i.status
                   FROM employees e
                   LEFT JOIN principal_identities i ON i.employee_id=e.employee_id
                   WHERE e.employee_id=%s
                   ORDER BY i.identity_id""",
                (employee_id,),
            ).fetchall()
        if not rows:
            return None
        identities = tuple(
            FoundationWorkerIdentity(
                identity_id=row[2],
                employee_id=row[3],
                principal_type=row[4],
                status=IdentityStatus(row[5]),
            )
            for row in rows if row[2] is not None
        )
        return FoundationWorkerDirectoryRecord(
            employee_id=rows[0][0],
            workforce_type=rows[0][1],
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
        if not isinstance(scope, Scope):
            raise TypeError("scope must be a Foundation Scope")
        if not scope.company_id or not scope.business_id or not allowed_role_ids:
            return False
        role_ids = list(dict.fromkeys(allowed_role_ids))
        statuses = [status.value for status in self.ACTIVE_ASSIGNMENT_STATUSES]
        with self._read_transaction():
            count = self._connection.execute(
                """SELECT COUNT(*)
                   FROM assignments a
                   JOIN employees e ON e.employee_id=a.employee_id
                   JOIN groups g ON g.group_id=a.group_id
                   JOIN companies c
                     ON c.company_id=a.company_id AND c.group_id=a.group_id
                   JOIN businesses b
                     ON b.business_id=a.business_id
                    AND b.company_id=a.company_id
                    AND b.group_id=a.group_id
                   JOIN job_roles r ON r.role_id=a.role_id
                   WHERE a.employee_id=%s
                     AND a.group_id=%s
                     AND a.company_id=%s
                     AND a.business_id=%s
                     AND a.role_id = ANY(%s)
                     AND a.status = ANY(%s)""",
                (employee_id, scope.group_id, scope.company_id, scope.business_id,
                 role_ids, statuses),
            ).fetchone()[0]
        return int(count) == 1


    def list_active_business_scopes(
        self, employee_id: str, *, role_id: str,
    ) -> tuple[Scope, ...]:
        """Enumerate exact Business scopes with one active assignment for this employee/role."""
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise ValueError("employee_id must be non-empty text")
        if not isinstance(role_id, str) or not role_id.strip():
            raise ValueError("role_id must be non-empty text")
        statuses = [status.value for status in self.ACTIVE_ASSIGNMENT_STATUSES]
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT a.group_id,a.company_id,a.business_id
                   FROM assignments a
                   JOIN employees e ON e.employee_id=a.employee_id
                   JOIN groups g ON g.group_id=a.group_id
                   JOIN companies c
                     ON c.company_id=a.company_id AND c.group_id=a.group_id
                   JOIN businesses b
                     ON b.business_id=a.business_id
                    AND b.company_id=a.company_id
                    AND b.group_id=a.group_id
                   JOIN job_roles r ON r.role_id=a.role_id
                   WHERE a.employee_id=%s AND a.role_id=%s AND a.status=ANY(%s)
                   GROUP BY a.group_id,a.company_id,a.business_id
                   HAVING COUNT(*)=1
                   ORDER BY a.group_id,a.company_id,a.business_id""",
                (employee_id, role_id, statuses),
            ).fetchall()
        return tuple(Scope(row[0], row[1], row[2]) for row in rows)
