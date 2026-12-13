"""PostgreSQL Foundation scoped-authorization read adapter.

This adapter reads the canonical Foundation authorization tables in one SQL
statement and delegates audit appends to the same caller-managed connection.
It is not a full RegistryRepository or a FoundationApplication runtime.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Iterator

from .authorization_read_port import ScopeAuthorizationSnapshot
from .models import (
    Assignment, AssignmentStatus, IdentityStatus, JobRole, PermissionDefinition,
    PermissionStatus, PrincipalIdentity, RolePermissionGrant, Scope,
)
from .repository import PermissionGrant, ScopedPermissionGrant
from .postgres_audit_store import PostgreSQLFoundationAuditStore


def _authorization_table_specs():
    return (
        ("groups", (
            ("group_id", "text", "NO"), ("name", "text", "NO"),
        ), (
            "PRIMARY KEY (group_id)",
        )),
        ("companies", (
            ("company_id", "text", "NO"), ("group_id", "text", "NO"),
            ("name", "text", "NO"), ("operating_status", "text", "NO"),
        ), (
            "PRIMARY KEY (company_id)",
            "UNIQUE (company_id, group_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
        )),
        ("businesses", (
            ("business_id", "text", "NO"), ("group_id", "text", "NO"),
            ("company_id", "text", "NO"), ("name", "text", "NO"),
            ("operating_status", "text", "NO"),
        ), (
            "PRIMARY KEY (business_id)",
            "UNIQUE (business_id, group_id)",
            "UNIQUE (business_id, company_id, group_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
            "FOREIGN KEY (company_id, group_id) REFERENCES companies(company_id, group_id)",
        )),
        ("departments", (
            ("department_id", "text", "NO"), ("name", "text", "NO"),
        ), (
            "PRIMARY KEY (department_id)",
        )),
        ("employees", (
            ("employee_id", "text", "NO"), ("name", "text", "NO"),
            ("workforce_type", "text", "NO"),
        ), (
            "PRIMARY KEY (employee_id)",
        )),
        ("job_roles", (
            ("role_id", "text", "NO"), ("title", "text", "NO"),
            ("department_id", "text", "YES"),
        ), (
            "PRIMARY KEY (role_id)",
            "FOREIGN KEY (department_id) REFERENCES departments(department_id)",
        )),
        ("assignments", (
            ("assignment_id", "text", "NO"), ("employee_id", "text", "NO"),
            ("role_id", "text", "NO"), ("group_id", "text", "NO"),
            ("company_id", "text", "YES"), ("business_id", "text", "YES"),
            ("status", "text", "NO"),
        ), (
            "PRIMARY KEY (assignment_id)",
            "FOREIGN KEY (employee_id) REFERENCES employees(employee_id)",
            "FOREIGN KEY (role_id) REFERENCES job_roles(role_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
            "FOREIGN KEY (company_id, group_id) REFERENCES companies(company_id, group_id)",
            "FOREIGN KEY (business_id, group_id) REFERENCES businesses(business_id, group_id)",
            "FOREIGN KEY (business_id, company_id, group_id) REFERENCES businesses(business_id, company_id, group_id)",
        )),
        ("principal_identities", (
            ("identity_id", "text", "NO"), ("employee_id", "text", "NO"),
            ("principal_type", "text", "NO"), ("status", "text", "NO"),
        ), (
            "PRIMARY KEY (identity_id)",
            "UNIQUE (employee_id)",
            "FOREIGN KEY (employee_id) REFERENCES employees(employee_id)",
        )),
        ("permission_catalog", (
            ("permission_id", "text", "NO"), ("description", "text", "NO"),
            ("owner_reserved", "boolean", "NO"), ("status", "text", "NO"),
            ("approved_by", "text", "NO"),
        ), (
            "PRIMARY KEY (permission_id)",
        )),
        ("role_permission_grants", (
            ("mapping_id", "text", "NO"), ("role_id", "text", "NO"),
            ("permission", "text", "NO"), ("group_id", "text", "NO"),
            ("company_id", "text", "YES"), ("business_id", "text", "YES"),
            ("approved_by", "text", "NO"), ("active", "boolean", "NO"),
        ), (
            "PRIMARY KEY (mapping_id)",
            "FOREIGN KEY (role_id) REFERENCES job_roles(role_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
            "FOREIGN KEY (company_id, group_id) REFERENCES companies(company_id, group_id)",
            "FOREIGN KEY (business_id, group_id) REFERENCES businesses(business_id, group_id)",
            "FOREIGN KEY (business_id, company_id, group_id) REFERENCES businesses(business_id, company_id, group_id)",
        )),
        ("permission_grants", (
            ("grant_id", "text", "NO"), ("subject_id", "text", "NO"),
            ("permission", "text", "NO"), ("business_id", "text", "NO"),
            ("approved_by", "text", "NO"), ("active", "boolean", "NO"),
        ), (
            "PRIMARY KEY (grant_id)",
            "FOREIGN KEY (business_id) REFERENCES businesses(business_id)",
        )),
        ("scoped_permission_grants", (
            ("grant_id", "text", "NO"), ("subject_id", "text", "NO"),
            ("permission", "text", "NO"), ("group_id", "text", "NO"),
            ("company_id", "text", "YES"), ("business_id", "text", "YES"),
            ("approved_by", "text", "NO"), ("active", "boolean", "NO"),
        ), (
            "PRIMARY KEY (grant_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
            "FOREIGN KEY (company_id, group_id) REFERENCES companies(company_id, group_id)",
            "FOREIGN KEY (business_id, group_id) REFERENCES businesses(business_id, group_id)",
            "FOREIGN KEY (business_id, company_id, group_id) REFERENCES businesses(business_id, company_id, group_id)",
        )),
        ("approvals", (
            ("approval_id", "text", "NO"), ("action", "text", "NO"),
            ("scope_key", "text", "NO"), ("business_id", "text", "NO"),
            ("approver_id", "text", "NO"), ("approved", "boolean", "NO"),
            ("preparer_id", "text", "YES"), ("reviewer_id", "text", "YES"),
        ), (
            "PRIMARY KEY (approval_id)",
            "FOREIGN KEY (business_id) REFERENCES businesses(business_id)",
        )),
        ("scoped_approvals", (
            ("approval_id", "text", "NO"), ("action", "text", "NO"),
            ("scope_key", "text", "NO"), ("group_id", "text", "NO"),
            ("company_id", "text", "YES"), ("approver_id", "text", "NO"),
            ("approved", "boolean", "NO"), ("preparer_id", "text", "YES"),
            ("reviewer_id", "text", "YES"),
        ), (
            "PRIMARY KEY (approval_id)",
            "FOREIGN KEY (group_id) REFERENCES groups(group_id)",
            "FOREIGN KEY (company_id, group_id) REFERENCES companies(company_id, group_id)",
        )),
    )


def _authorization_schema_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    statements = (
        """CREATE TABLE IF NOT EXISTS groups (
            group_id TEXT PRIMARY KEY, name TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS companies (
            company_id TEXT PRIMARY KEY, group_id TEXT NOT NULL,
            name TEXT NOT NULL, operating_status TEXT NOT NULL,
            UNIQUE(company_id, group_id),
            FOREIGN KEY(group_id) REFERENCES groups(group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS businesses (
            business_id TEXT PRIMARY KEY, group_id TEXT NOT NULL,
            company_id TEXT NOT NULL, name TEXT NOT NULL,
            operating_status TEXT NOT NULL,
            UNIQUE(business_id, group_id),
            UNIQUE(business_id, company_id, group_id),
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id, group_id) REFERENCES companies(company_id, group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS departments (
            department_id TEXT PRIMARY KEY, name TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS employees (
            employee_id TEXT PRIMARY KEY, name TEXT NOT NULL,
            workforce_type TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS job_roles (
            role_id TEXT PRIMARY KEY, title TEXT NOT NULL, department_id TEXT,
            FOREIGN KEY(department_id) REFERENCES departments(department_id)
        )""",
        """CREATE TABLE IF NOT EXISTS assignments (
            assignment_id TEXT PRIMARY KEY, employee_id TEXT NOT NULL,
            role_id TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, status TEXT NOT NULL,
            FOREIGN KEY(employee_id) REFERENCES employees(employee_id),
            FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id, group_id) REFERENCES companies(company_id, group_id),
            FOREIGN KEY(business_id, group_id) REFERENCES businesses(business_id, group_id),
            FOREIGN KEY(business_id, company_id, group_id)
                REFERENCES businesses(business_id, company_id, group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS principal_identities (
            identity_id TEXT PRIMARY KEY, employee_id TEXT NOT NULL UNIQUE,
            principal_type TEXT NOT NULL, status TEXT NOT NULL,
            FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
        )""",
        """CREATE TABLE IF NOT EXISTS permission_catalog (
            permission_id TEXT PRIMARY KEY, description TEXT NOT NULL,
            owner_reserved BOOLEAN NOT NULL, status TEXT NOT NULL,
            approved_by TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS role_permission_grants (
            mapping_id TEXT PRIMARY KEY, role_id TEXT NOT NULL,
            permission TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, approved_by TEXT NOT NULL,
            active BOOLEAN NOT NULL,
            FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id, group_id) REFERENCES companies(company_id, group_id),
            FOREIGN KEY(business_id, group_id) REFERENCES businesses(business_id, group_id),
            FOREIGN KEY(business_id, company_id, group_id)
                REFERENCES businesses(business_id, company_id, group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS permission_grants (
            grant_id TEXT PRIMARY KEY, subject_id TEXT NOT NULL,
            permission TEXT NOT NULL, business_id TEXT NOT NULL,
            approved_by TEXT NOT NULL, active BOOLEAN NOT NULL,
            FOREIGN KEY(business_id) REFERENCES businesses(business_id)
        )""",
        """CREATE TABLE IF NOT EXISTS scoped_permission_grants (
            grant_id TEXT PRIMARY KEY, subject_id TEXT NOT NULL,
            permission TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, business_id TEXT, approved_by TEXT NOT NULL,
            active BOOLEAN NOT NULL,
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id, group_id) REFERENCES companies(company_id, group_id),
            FOREIGN KEY(business_id, group_id) REFERENCES businesses(business_id, group_id),
            FOREIGN KEY(business_id, company_id, group_id)
                REFERENCES businesses(business_id, company_id, group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS approvals (
            approval_id TEXT PRIMARY KEY, action TEXT NOT NULL,
            scope_key TEXT NOT NULL, business_id TEXT NOT NULL,
            approver_id TEXT NOT NULL, approved BOOLEAN NOT NULL,
            preparer_id TEXT, reviewer_id TEXT,
            FOREIGN KEY(business_id) REFERENCES businesses(business_id)
        )""",
        """CREATE TABLE IF NOT EXISTS scoped_approvals (
            approval_id TEXT PRIMARY KEY, action TEXT NOT NULL,
            scope_key TEXT NOT NULL, group_id TEXT NOT NULL,
            company_id TEXT, approver_id TEXT NOT NULL,
            approved BOOLEAN NOT NULL, preparer_id TEXT, reviewer_id TEXT,
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id, group_id) REFERENCES companies(company_id, group_id)
        )""",
    )
    verification_queries = []
    for table, columns, constraints in _authorization_table_specs():
        column_checks = " AND ".join(
            "COUNT(*) FILTER (WHERE ordinal_position=" + str(index)
            + " AND column_name='" + name + "' AND data_type='" + data_type
            + "' AND is_nullable='" + nullable + "')=1"
            for index, (name, data_type, nullable) in enumerate(columns, start=1)
        )
        verification_queries.append(
            "SELECT COUNT(*)=" + str(len(columns)) + " AND " + column_checks
            + " FROM information_schema.columns WHERE table_schema=current_schema()"
            + " AND table_name='" + table + "'"
        )
        constraint_values = ", ".join("'" + value.replace("'", "''") + "'" for value in sorted(constraints))
        verification_queries.append(
            "SELECT COALESCE(array_agg(pg_get_constraintdef(oid) ORDER BY pg_get_constraintdef(oid)),"
            " ARRAY[]::text[]) = ARRAY[" + constraint_values + "]::text[]"
            + " FROM pg_constraint WHERE conrelid=to_regclass('" + table + "')"
        )
        expected_indexes = sum(1 for value in constraints if value.startswith("PRIMARY KEY") or value.startswith("UNIQUE"))
        verification_queries.append(
            "SELECT COUNT(*)=" + str(expected_indexes)
            + " FROM pg_index WHERE indrelid=to_regclass('" + table + "')"
        )
        verification_queries.append(
            "SELECT NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid=to_regclass('"
            + table + "') AND NOT tgisinternal)"
        )

    return (
        SchemaMigration(
            version=1,
            name="baseline_scoped_authorization_registry",
            statements=statements,
            verification_queries=tuple(verification_queries),
        ),
    )


def _decode_json(value, default):
    if value is None:
        return default
    if isinstance(value, str):
        return json.loads(value)
    return value


class PostgreSQLFoundationScopedAuthorizationStore:
    """Read-only scoped authorization port plus same-connection audit participant."""

    # This adapter may stage allowed authorization audit only on the same
    # PostgreSQL connection as the caller's protected operation.
    audit_append_staged_is_atomic = True

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

        runner = PostgresSchemaMigrationRunner(connection)
        migrations = _authorization_schema_migrations()
        if connection.info.transaction_status == 0:
            runner.apply("group_foundation.scoped_authorization_registry", migrations)
        else:
            runner.verify("group_foundation.scoped_authorization_registry", migrations)
        self._audit = PostgreSQLFoundationAuditStore(connection)

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    def append_audit(self, event) -> None:
        self._audit.append_audit(event)

    def lookup_audit_event(self, expected):
        """Use the caller's transaction for exact read-back when it is active."""
        if self._connection.info.transaction_status != 0:
            return self._audit._lookup_audit_event_in_current_transaction(expected)
        return self._audit.lookup_audit_event(expected)

    def append_audit_once(self, event):
        """Use the normal confirmed-append contract; caller-owned transactions stay UNKNOWN."""
        return self._audit.append_audit_once(event)

    def append_audit_once_staged(self, event):
        """Explicit opt-in for a proven protected write in this exact-connection UoW."""
        return self._audit.append_audit_once(event, allow_staged=True)

    def get_scope_authorization_snapshot(
        self, actor_id: str, permission: str, scope: Scope, *, owner_id: str,
    ) -> ScopeAuthorizationSnapshot:
        scope_key = (
            f"business:{scope.business_id}" if scope.business_id is not None
            else f"company:{scope.company_id}" if scope.company_id is not None
            else f"group:{scope.group_id}"
        )
        query = """
            WITH p AS (
                SELECT %s::text AS group_id, %s::text AS company_id,
                       %s::text AS business_id, %s::text AS permission,
                       %s::text AS actor_id, %s::text AS owner_id,
                       %s::text AS scope_key
            )
            SELECT
                EXISTS (
                    SELECT 1 FROM groups g, p
                    WHERE g.group_id=p.group_id
                      AND (
                        (p.company_id IS NULL AND p.business_id IS NULL)
                        OR (
                            p.company_id IS NOT NULL AND p.business_id IS NULL
                            AND EXISTS (SELECT 1 FROM companies c
                                        WHERE c.company_id=p.company_id AND c.group_id=p.group_id)
                        )
                        OR (
                            p.company_id IS NOT NULL AND p.business_id IS NOT NULL
                            AND EXISTS (SELECT 1 FROM businesses b
                                        WHERE b.business_id=p.business_id
                                          AND b.group_id=p.group_id
                                          AND b.company_id=p.company_id)
                        )
                      )
                ) AS scope_exists,
                (
                    SELECT jsonb_build_object(
                        'permission_id', c.permission_id, 'description', c.description,
                        'owner_reserved', c.owner_reserved, 'status', c.status,
                        'approved_by', c.approved_by
                    )::text
                    FROM permission_catalog c, p WHERE c.permission_id=p.permission
                ) AS permission_json,
                EXISTS (
                    SELECT 1 FROM employees e, p WHERE e.employee_id=p.actor_id
                ) AS employee_exists,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'assignment_id', a.assignment_id, 'employee_id', a.employee_id,
                        'role_id', a.role_id, 'group_id', a.group_id,
                        'company_id', a.company_id, 'business_id', a.business_id,
                        'status', a.status
                    ) ORDER BY a.assignment_id)
                    FROM assignments a, p WHERE a.employee_id=p.actor_id
                ), '[]'::jsonb)::text AS assignments_json,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'role_id', r.role_id, 'title', r.title,
                        'department_id', r.department_id
                    ) ORDER BY r.role_id)
                    FROM job_roles r
                    WHERE r.role_id IN (SELECT a.role_id FROM assignments a, p WHERE a.employee_id=p.actor_id)
                ), '[]'::jsonb)::text AS roles_json,
                COALESCE((
                    SELECT jsonb_agg(d.department_id ORDER BY d.department_id)
                    FROM departments d
                ), '[]'::jsonb)::text AS departments_json,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'mapping_id', m.mapping_id, 'role_id', m.role_id,
                        'permission', m.permission, 'group_id', m.group_id,
                        'company_id', m.company_id, 'business_id', m.business_id,
                        'approved_by', m.approved_by, 'active', m.active
                    ) ORDER BY m.mapping_id)
                    FROM role_permission_grants m, p
                    WHERE m.permission=p.permission
                      AND m.role_id IN (SELECT a.role_id FROM assignments a WHERE a.employee_id=p.actor_id)
                ), '[]'::jsonb)::text AS role_permissions_json,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'grant_id', g.grant_id, 'subject_id', g.subject_id,
                        'permission', g.permission, 'group_id', g.group_id,
                        'company_id', g.company_id, 'business_id', g.business_id,
                        'approved_by', g.approved_by, 'active', g.active
                    ) ORDER BY g.grant_id)
                    FROM scoped_permission_grants g, p
                    WHERE g.subject_id=p.actor_id AND g.permission=p.permission
                ), '[]'::jsonb)::text AS scoped_grants_json,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'grant_id', g.grant_id, 'subject_id', g.subject_id,
                        'permission', g.permission, 'business_id', g.business_id,
                        'approved_by', g.approved_by, 'active', g.active
                    ) ORDER BY g.grant_id)
                    FROM permission_grants g, p
                    WHERE p.business_id IS NOT NULL
                      AND g.subject_id=p.actor_id AND g.permission=p.permission
                      AND g.business_id=p.business_id
                ), '[]'::jsonb)::text AS legacy_grants_json,
                (
                    SELECT jsonb_build_object(
                        'identity_id', i.identity_id, 'employee_id', i.employee_id,
                        'principal_type', i.principal_type, 'status', i.status
                    )::text
                    FROM principal_identities i, p WHERE i.employee_id=p.actor_id
                ) AS identity_json,
                (
                    SELECT CASE WHEN p.business_id IS NOT NULL THEN EXISTS (
                        SELECT 1 FROM approvals a
                        WHERE a.action=p.permission AND a.scope_key=p.scope_key
                          AND a.approver_id=p.owner_id AND a.approved
                    ) ELSE EXISTS (
                        SELECT 1 FROM scoped_approvals a
                        WHERE a.action=p.permission AND a.scope_key=p.scope_key
                          AND a.approver_id=p.owner_id AND a.approved
                    ) END
                    FROM p
                ) AS owner_approval_exists
        """
        params = (
            scope.group_id, scope.company_id, scope.business_id,
            permission, actor_id, owner_id, scope_key,
        )

        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                row = self._connection.execute(query, params).fetchone()
        else:
            row = self._connection.execute(query, params).fetchone()

        permission_data = _decode_json(row[1], None)
        permission_definition = None if permission_data is None else PermissionDefinition(
            permission_data["permission_id"], permission_data["description"],
            bool(permission_data["owner_reserved"]), PermissionStatus(permission_data["status"]),
            permission_data["approved_by"],
        )
        assignments = tuple(
            Assignment(
                item["assignment_id"], item["employee_id"], item["role_id"],
                Scope(item["group_id"], item["company_id"], item["business_id"]),
                AssignmentStatus(item["status"]),
            )
            for item in _decode_json(row[3], [])
        )
        roles = tuple(
            JobRole(item["role_id"], item["title"], item["department_id"])
            for item in _decode_json(row[4], [])
        )
        department_ids = frozenset(_decode_json(row[5], []))
        role_permissions = tuple(
            RolePermissionGrant(
                item["mapping_id"], item["role_id"], item["permission"],
                Scope(item["group_id"], item["company_id"], item["business_id"]),
                item["approved_by"], bool(item["active"]),
            )
            for item in _decode_json(row[6], [])
        )
        scoped_grants = tuple(
            ScopedPermissionGrant(
                item["grant_id"], item["subject_id"], item["permission"],
                Scope(item["group_id"], item["company_id"], item["business_id"]),
                item["approved_by"], bool(item["active"]),
            )
            for item in _decode_json(row[7], [])
        )
        legacy_grants = tuple(
            PermissionGrant(
                item["grant_id"], item["subject_id"], item["permission"],
                item["business_id"], item["approved_by"], bool(item["active"]),
            )
            for item in _decode_json(row[8], [])
        )
        identity_data = _decode_json(row[9], None)
        identity = None if identity_data is None else PrincipalIdentity(
            identity_data["identity_id"], identity_data["employee_id"],
            identity_data["principal_type"], IdentityStatus(identity_data["status"]),
        )
        return ScopeAuthorizationSnapshot(
            scope_exists=bool(row[0]),
            permission_definition=permission_definition,
            employee_exists=bool(row[2]),
            assignments=assignments,
            roles=roles,
            department_ids=department_ids,
            role_permissions=role_permissions,
            scoped_grants=scoped_grants,
            legacy_grants=legacy_grants,
            identity=identity,
            owner_approval_exists=bool(row[10]),
        )
