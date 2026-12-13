"""SQLite development/reference persistence adapter.

This adapter is intentionally not a production database decision. It provides
durable local persistence and relational integrity for Phase 1 verification.
"""

from __future__ import annotations

import sqlite3
import json
from uuid import uuid4
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .governance import DecisionRecord, DecisionStatus, PolicyRecord, PolicyStatus
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, Scope, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceRecord, EvidenceStatus)
from .usage_overrun_approval import ProviderUsageOverrunApproval, UsageOverrunApprovalState
from .permission_ids import is_valid_permission_id
from .repository import (
    AUDIT_EVENT_IMMUTABLE_FIELDS, ApprovalRecord, ApprovalRequest, ApprovalVerificationSnapshot,
    AuditAppendReceipt, AuditAppendStatus, AuditEvent, AuditEventLookupResult,
    AuditEventLookupStatus, InMemoryRegistryRepository, PermissionGrant,
    ScopedPermissionGrant, RolePermissionGrant, audit_event_content_sha256,
)


class SQLiteTransactionCleanupError(RuntimeError):
    """A nested SAVEPOINT cleanup failed; exposes only bounded failure metadata."""

    def __init__(
        self, *, stage: str, operation_error_type: str | None,
        cleanup_error_type: str,
    ) -> None:
        self.stage = stage
        self.operation_error_type = operation_error_type
        self.cleanup_error_type = cleanup_error_type
        super().__init__(f"Nested SAVEPOINT {stage} failed; transaction quarantined.")


class SQLiteTransactionAbortedError(RuntimeError):
    """An outer repository transaction was rolled back after nested cleanup failure."""


class SQLiteRepositoryQuarantinedError(RuntimeError):
    """The repository connection is quarantined after uncertain transaction cleanup."""


class SQLiteRegistryRepository(InMemoryRegistryRepository):
    """Durable SQLite adapter; one instance is bound to one Foundation connection."""

    def __getattribute__(self, name):
        if not name.startswith("_") and name not in {"transaction", "close"}:
            try:
                quarantined = object.__getattribute__(self, "_transaction_poisoned")
            except AttributeError:
                quarantined = False
            if quarantined:
                raise SQLiteRepositoryQuarantinedError(
                    "Foundation SQLite repository is quarantined; discard this repository/connection"
                )
        return super().__getattribute__(name)

    def __init__(
        self, database_path: str | Path | None = None, *,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        super().__init__()
        self._transaction_poisoned = False
        if connection is not None and database_path is not None:
            raise ValueError("provide either database_path or an existing connection, not both")
        self._owns_connection = connection is None
        if connection is not None:
            if not isinstance(connection, sqlite3.Connection):
                raise TypeError("connection must be sqlite3.Connection")
            if connection.in_transaction:
                raise RuntimeError("Foundation repository cannot initialize inside an active transaction")
            self.database_path = ":shared-connection:"
            self._connection = connection
        else:
            if database_path is None:
                raise ValueError("database_path or connection is required")
            self.database_path = str(database_path)
            self._connection = sqlite3.connect(
                self.database_path, isolation_level=None, check_same_thread=False
            )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        # Prepare trusted identity schemas before callers can enter a Foundation
        # Unit-of-Work; application facades may be composed inside that UoW.
        from .trusted_identity import SQLiteIdentityBindingStore, SQLiteIdentitySessionStore

        SQLiteIdentityBindingStore(self._connection)
        SQLiteIdentitySessionStore(self._connection)
        from .organization_schema_migrations import prepare_organization_registry_schema
        from .workforce_schema_migrations import prepare_workforce_catalog_schema
        from .principal_identity_schema_migrations import prepare_principal_identity_schema
        from .assignment_schema_migrations import prepare_assignment_schema
        from .reporting_relationship_schema_migrations import prepare_reporting_relationship_schema
        from .permission_catalog_schema_migrations import prepare_permission_catalog_schema
        from .authorization_grants_schema_migrations import prepare_authorization_grants_schema
        from .approval_authority_rule_schema_migrations import prepare_approval_authority_rule_schema
        from .approval_workflow_record_schema_migrations import prepare_approval_workflow_record_schema
        from .provider_usage_overrun_schema_migrations import prepare_provider_usage_overrun_schema
        from .evidence_record_schema_migrations import prepare_evidence_record_schema
        from .governance_record_schema_migrations import prepare_governance_record_schema

        prepare_organization_registry_schema(self._connection)
        prepare_workforce_catalog_schema(self._connection)
        prepare_principal_identity_schema(self._connection)
        prepare_assignment_schema(self._connection)
        prepare_reporting_relationship_schema(self._connection)
        prepare_permission_catalog_schema(self._connection)
        prepare_authorization_grants_schema(self._connection)
        prepare_approval_authority_rule_schema(self._connection)
        prepare_approval_workflow_record_schema(self._connection)
        prepare_provider_usage_overrun_schema(self._connection)
        prepare_evidence_record_schema(self._connection)
        prepare_governance_record_schema(self._connection)
        self._create_schema()
        self._load_records()

    @property
    def connection(self) -> sqlite3.Connection:
        """Shared connection for repository-owned reference stores."""
        return self._connection

    def _create_schema(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS groups (
                group_id TEXT PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS companies (
                company_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                name TEXT NOT NULL,
                operating_status TEXT NOT NULL,
                UNIQUE(company_id, group_id),
                FOREIGN KEY(group_id) REFERENCES groups(group_id)
            );
            CREATE TABLE IF NOT EXISTS businesses (
                business_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                name TEXT NOT NULL,
                operating_status TEXT NOT NULL,
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id, group_id)
                    REFERENCES companies(company_id, group_id)
            );
            CREATE TABLE IF NOT EXISTS legal_entities (
                legal_entity_id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                registered_name TEXT NOT NULL,
                jurisdiction TEXT NOT NULL,
                registration_evidence_ref TEXT NOT NULL,
                FOREIGN KEY(company_id) REFERENCES companies(company_id)
            );
            CREATE TABLE IF NOT EXISTS approval_authority_rules (
                rule_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                approver_type TEXT NOT NULL,
                independent_review_required INTEGER NOT NULL,
                status TEXT NOT NULL,
                approved_by TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS permission_catalog (
                permission_id TEXT PRIMARY KEY,
                description TEXT NOT NULL,
                owner_reserved INTEGER NOT NULL,
                status TEXT NOT NULL,
                approved_by TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS role_permission_grants (
                mapping_id TEXT PRIMARY KEY,
                role_id TEXT NOT NULL,
                permission TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                approved_by TEXT NOT NULL,
                active INTEGER NOT NULL,
                FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id),
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS permission_grants (
                grant_id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL,
                permission TEXT NOT NULL,
                business_id TEXT NOT NULL,
                approved_by TEXT NOT NULL,
                active INTEGER NOT NULL,
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS scoped_permission_grants (
                grant_id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL,
                permission TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                approved_by TEXT NOT NULL,
                active INTEGER NOT NULL,
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id),
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS approval_requests (
                request_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                business_id TEXT NOT NULL,
                requester_id TEXT NOT NULL,
                preparer_id TEXT NOT NULL,
                status TEXT NOT NULL,
                reviewer_id TEXT,
                reviewer_outcome TEXT,
                approver_id TEXT,
                decision_reason TEXT NOT NULL,
                evidence_refs TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS scoped_approval_requests (
                request_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                requester_id TEXT NOT NULL,
                preparer_id TEXT NOT NULL,
                status TEXT NOT NULL,
                reviewer_id TEXT,
                reviewer_outcome TEXT,
                approver_id TEXT,
                decision_reason TEXT NOT NULL,
                evidence_refs TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id)
            );
            CREATE TABLE IF NOT EXISTS provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'revoked')),
                payload_json TEXT NOT NULL,
                FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
            );
            CREATE TABLE IF NOT EXISTS evidence_records (
                evidence_id TEXT PRIMARY KEY,
                evidence_ref TEXT NOT NULL UNIQUE,
                resource_type TEXT NOT NULL,
                resource_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                declared_media_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
                sha256 TEXT NOT NULL,
                storage_key TEXT NOT NULL UNIQUE,
                uploaded_by TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                verified_at TEXT,
                verification_note TEXT NOT NULL,
                FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
            );
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                business_id TEXT NOT NULL,
                approver_id TEXT NOT NULL,
                approved INTEGER NOT NULL,
                preparer_id TEXT,
                reviewer_id TEXT,
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS scoped_approvals (
                approval_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                approver_id TEXT NOT NULL,
                approved INTEGER NOT NULL,
                preparer_id TEXT,
                reviewer_id TEXT,
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id)
            );
            CREATE TABLE IF NOT EXISTS audit_events (
                event_id TEXT PRIMARY KEY,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                resource_id TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                outcome TEXT NOT NULL,
                reason TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS decisions (
                decision_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
                decision_type TEXT NOT NULL, status TEXT NOT NULL, scope_key TEXT NOT NULL,
                requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
                reviewer_id TEXT, approver_id TEXT, content TEXT NOT NULL, rationale TEXT NOT NULL,
                evidence_refs TEXT NOT NULL, linked_requirement_ids TEXT NOT NULL,
                effective_at TEXT, expires_at TEXT, review_at TEXT,
                supersedes_decision_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS policies (
                policy_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL,
                status TEXT NOT NULL, scope_key TEXT NOT NULL, owner_id TEXT NOT NULL,
                statement TEXT NOT NULL, rationale TEXT NOT NULL,
                effective_at TEXT, expires_at TEXT, review_at TEXT,
                supersedes_policy_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS departments (
                department_id TEXT PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS employees (
                employee_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                workforce_type TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS job_roles (
                role_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                department_id TEXT,
                FOREIGN KEY(department_id) REFERENCES departments(department_id)
            );
            CREATE TABLE IF NOT EXISTS assignments (
                assignment_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL,
                role_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT,
                status TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id),
                FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id),
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS principal_identities (
                identity_id TEXT PRIMARY KEY,
                employee_id TEXT NOT NULL UNIQUE,
                principal_type TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
            );
            CREATE TABLE IF NOT EXISTS reporting_relationships (
                relationship_id TEXT PRIMARY KEY,
                manager_employee_id TEXT NOT NULL,
                report_employee_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                relationship_type TEXT NOT NULL,
                active INTEGER NOT NULL,
                CHECK(manager_employee_id <> report_employee_id),
                UNIQUE(manager_employee_id, report_employee_id, relationship_type),
                FOREIGN KEY(manager_employee_id) REFERENCES employees(employee_id),
                FOREIGN KEY(report_employee_id) REFERENCES employees(employee_id),
                FOREIGN KEY(group_id) REFERENCES groups(group_id)
            );
            CREATE TRIGGER IF NOT EXISTS assignments_scope_insert
            BEFORE INSERT ON assignments
            BEGIN
                SELECT CASE WHEN NEW.company_id IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM companies c WHERE c.company_id=NEW.company_id AND c.group_id=NEW.group_id
                ) THEN RAISE(ABORT, 'assignment company/group scope mismatch') END;
                SELECT CASE WHEN NEW.business_id IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM businesses b WHERE b.business_id=NEW.business_id AND b.group_id=NEW.group_id
                      AND (NEW.company_id IS NULL OR b.company_id=NEW.company_id)
                ) THEN RAISE(ABORT, 'assignment business scope mismatch') END;
            END;
            CREATE TRIGGER IF NOT EXISTS assignments_scope_update
            BEFORE UPDATE ON assignments
            BEGIN
                SELECT CASE WHEN NEW.company_id IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM companies c WHERE c.company_id=NEW.company_id AND c.group_id=NEW.group_id
                ) THEN RAISE(ABORT, 'assignment company/group scope mismatch') END;
                SELECT CASE WHEN NEW.business_id IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM businesses b WHERE b.business_id=NEW.business_id AND b.group_id=NEW.group_id
                      AND (NEW.company_id IS NULL OR b.company_id=NEW.company_id)
                ) THEN RAISE(ABORT, 'assignment business scope mismatch') END;
            END;
            """
        )
        approval_columns = {row["name"] for row in self._connection.execute("PRAGMA table_info(approvals)")}
        if "preparer_id" not in approval_columns:
            self._connection.execute("ALTER TABLE approvals ADD COLUMN preparer_id TEXT")
        if "reviewer_id" not in approval_columns:
            self._connection.execute("ALTER TABLE approvals ADD COLUMN reviewer_id TEXT")
        # Additive migration: existing Phase 1 databases gain audit metadata in place.
        audit_columns = {row["name"] for row in self._connection.execute("PRAGMA table_info(audit_events)")}
        if "occurred_at" not in audit_columns:
            self._connection.execute("ALTER TABLE audit_events ADD COLUMN occurred_at TEXT NOT NULL DEFAULT ''")
        if "correlation_id" not in audit_columns:
            self._connection.execute("ALTER TABLE audit_events ADD COLUMN correlation_id TEXT")
        from .audit_event_schema_migrations import prepare_audit_event_schema
        prepare_audit_event_schema(self._connection)
        self._connection.execute("UPDATE audit_events SET occurred_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE occurred_at = ''")

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Use an owned transaction or an isolating savepoint for nested work.

        Any uncertain nested SAVEPOINT cleanup quarantines the repository. A
        repository-owned outer transaction is rolled back before returning. If
        the outer transaction belongs to a caller, the caller must roll it back
        and discard this repository/connection.
        """
        if self._transaction_poisoned:
            raise SQLiteRepositoryQuarantinedError(
                "Foundation SQLite repository is quarantined after uncertain SAVEPOINT cleanup"
            )

        owns_transaction = not self._connection.in_transaction
        savepoint = None
        if owns_transaction:
            self._connection.execute("BEGIN IMMEDIATE")
        else:
            savepoint = f"foundation_nested_{uuid4().hex}"
            self._connection.execute(f"SAVEPOINT {savepoint}")
        try:
            yield
            if savepoint is not None:
                try:
                    self._connection.execute(f"RELEASE SAVEPOINT {savepoint}")
                except BaseException as cleanup_error:
                    self._transaction_poisoned = True
                    raise SQLiteTransactionCleanupError(
                        stage="release",
                        operation_error_type=None,
                        cleanup_error_type=type(cleanup_error).__name__[:64],
                    ) from None
            elif owns_transaction and not self._transaction_poisoned:
                self._connection.execute("COMMIT")
        except BaseException as operation_error:
            if savepoint is not None:
                if self._transaction_poisoned:
                    raise
                stage = "rollback_to"
                try:
                    if self._connection.in_transaction:
                        self._connection.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                        stage = "release"
                        self._connection.execute(f"RELEASE SAVEPOINT {savepoint}")
                    stage = "read_model_refresh"
                    self._load_records()
                except BaseException as cleanup_error:
                    self._transaction_poisoned = True
                    raise SQLiteTransactionCleanupError(
                        stage=stage,
                        operation_error_type=type(operation_error).__name__[:64],
                        cleanup_error_type=type(cleanup_error).__name__[:64],
                    ) from None
            elif owns_transaction:
                if self._transaction_poisoned:
                    self._rollback_poisoned_outer_transaction()
                elif self._connection.in_transaction:
                    self._connection.execute("ROLLBACK")
                    self._load_records()
            raise
        else:
            if owns_transaction and self._transaction_poisoned:
                self._rollback_poisoned_outer_transaction()
                raise SQLiteTransactionAbortedError(
                    "Outer Foundation transaction was rolled back because nested SAVEPOINT cleanup failed"
                )

    def _rollback_poisoned_outer_transaction(self) -> None:
        """Confirm full rollback before restoring read-model availability."""
        try:
            if self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
            self._transaction_poisoned = False
            self._load_records()
        except BaseException:
            self._transaction_poisoned = True
            if self._owns_connection:
                try:
                    self._connection.close()
                except BaseException:
                    pass
            raise SQLiteRepositoryQuarantinedError(
                "Foundation SQLite rollback recovery failed; discard the connection"
            ) from None
        self._transaction_poisoned = False

    @staticmethod
    def _raise_integrity(error: sqlite3.IntegrityError, record_id: str) -> None:
        if "UNIQUE constraint failed" in str(error) or "PRIMARY KEY" in str(error):
            raise DuplicateRecordError(f"Record already exists: {record_id}") from error
        raise error

    def refresh_read_model(self) -> None:
        """Refresh cached Foundation records from the current SQLite transaction.

        Callers that need a current workforce decision must first acquire their
        transaction/lock on this same connection. This method is read-only and
        deliberately never commits or starts a transaction.
        """
        if not self._connection.in_transaction:
            raise RuntimeError("Foundation read-model refresh requires an active caller-owned transaction")
        self._load_records()

    def refresh_after_unit_of_work_rollback(self) -> None:
        """Restore cached records after a shared outer Unit-of-Work rollback.

        The shared Unit-of-Work owns the connection rollback. This callback
        only refreshes this repository's in-memory read model after that
        rollback has completed; it never commits, rolls back, or starts a
        transaction itself.
        """
        if self._transaction_poisoned:
            raise SQLiteRepositoryQuarantinedError(
                "Foundation repository is quarantined after transaction cleanup failure"
            )
        if self._connection.in_transaction:
            raise RuntimeError(
                "read-model refresh after shared rollback requires an idle connection"
            )
        self._load_records()

    def _load_records(self) -> None:
        for name in (
            "groups", "companies", "businesses", "legal_entities", "departments",
            "employees", "roles", "assignments", "identities", "reporting_relationships",
            "grants", "scoped_grants", "role_permissions", "permission_catalog",
            "authority_rules", "approvals", "approval_requests",
            "provider_usage_overrun_approvals", "evidence_records", "decisions", "policies",
        ):
            getattr(self, name).clear()
        self.audit_events.clear()
        for row in self._connection.execute("SELECT * FROM groups"):
            self.groups[row["group_id"]] = Group(row["group_id"], row["name"])
        for row in self._connection.execute("SELECT * FROM companies"):
            item = Company(row["company_id"], row["group_id"], row["name"], row["operating_status"])
            self.companies[item.company_id] = item
        for row in self._connection.execute("SELECT * FROM businesses"):
            item = Business(row["business_id"], row["group_id"], row["company_id"], row["name"], row["operating_status"])
            self.businesses[item.business_id] = item
        for row in self._connection.execute("SELECT * FROM legal_entities"):
            item = LegalEntity(row["legal_entity_id"], row["company_id"], row["registered_name"], row["jurisdiction"], row["registration_evidence_ref"])
            self.legal_entities[item.legal_entity_id] = item
        for row in self._connection.execute("SELECT * FROM departments"):
            item = Department(row["department_id"], row["name"])
            self.departments[item.department_id] = item
        for row in self._connection.execute("SELECT * FROM employees"):
            item = Employee(row["employee_id"], row["name"], row["workforce_type"])
            self.employees[item.employee_id] = item
        for row in self._connection.execute("SELECT * FROM job_roles"):
            item = JobRole(row["role_id"], row["title"], row["department_id"])
            self.roles[item.role_id] = item
        for row in self._connection.execute("SELECT * FROM assignments"):
            item = Assignment(
                row["assignment_id"], row["employee_id"], row["role_id"],
                Scope(row["group_id"], row["company_id"], row["business_id"]),
                AssignmentStatus(row["status"]),
            )
            self.assignments[item.assignment_id] = item
        for row in self._connection.execute("SELECT * FROM principal_identities"):
            item = PrincipalIdentity(row["identity_id"], row["employee_id"], row["principal_type"], IdentityStatus(row["status"]))
            self.identities[item.identity_id] = item
        for row in self._connection.execute("SELECT * FROM reporting_relationships"):
            item = ReportingRelationship(
                row["relationship_id"], row["manager_employee_id"], row["report_employee_id"],
                row["group_id"], row["relationship_type"], bool(row["active"]),
            )
            self.reporting_relationships[item.relationship_id] = item
        for row in self._connection.execute("SELECT * FROM approval_authority_rules"):
            item = ApprovalAuthorityRule(
                row["rule_id"], row["action"], row["scope_key"], row["approver_type"],
                bool(row["independent_review_required"]), AuthorityRuleStatus(row["status"]),
                row["approved_by"],
            )
            self.authority_rules[item.rule_id] = item
        for row in self._connection.execute("SELECT * FROM permission_catalog"):
            item = PermissionDefinition(
                row["permission_id"], row["description"], bool(row["owner_reserved"]),
                PermissionStatus(row["status"]), row["approved_by"],
            )
            self.permission_catalog[item.permission_id] = item
        for row in self._connection.execute("SELECT * FROM role_permission_grants"):
            item = RolePermissionGrant(
                row["mapping_id"], row["role_id"], row["permission"],
                Scope(row["group_id"], row["company_id"], row["business_id"]),
                row["approved_by"], bool(row["active"]),
            )
            self.role_permissions[item.mapping_id] = item
        for row in self._connection.execute("SELECT * FROM permission_grants"):
            item = PermissionGrant(row["grant_id"], row["subject_id"], row["permission"], row["business_id"], row["approved_by"], bool(row["active"]))
            self.grants[item.grant_id] = item
        for row in self._connection.execute("SELECT * FROM scoped_permission_grants"):
            item = ScopedPermissionGrant(
                row["grant_id"], row["subject_id"], row["permission"],
                Scope(row["group_id"], row["company_id"], row["business_id"]),
                row["approved_by"], bool(row["active"]),
            )
            self.scoped_grants[item.grant_id] = item
        for row in self._connection.execute("SELECT * FROM approval_requests"):
            item = ApprovalRequest(
                row["request_id"], row["action"], row["scope_key"],
                row["requester_id"], row["preparer_id"],
                ApprovalRequestStatus(row["status"]), row["reviewer_id"],
                row["reviewer_outcome"], row["approver_id"], row["decision_reason"],
                tuple(filter(None, row["evidence_refs"].split(chr(10)))),
                row["created_at"], row["updated_at"],
            )
            self.approval_requests[item.request_id] = item
        for row in self._connection.execute("SELECT * FROM scoped_approval_requests"):
            item = ApprovalRequest(
                row["request_id"], row["action"], row["scope_key"],
                row["requester_id"], row["preparer_id"],
                ApprovalRequestStatus(row["status"]), row["reviewer_id"],
                row["reviewer_outcome"], row["approver_id"], row["decision_reason"],
                tuple(filter(None, row["evidence_refs"].split(chr(10)))),
                row["created_at"], row["updated_at"],
            )
            if item.request_id in self.approval_requests:
                raise ValueError("Approval request identifier is duplicated across scoped stores")
            self.approval_requests[item.request_id] = item
        for row in self._connection.execute("SELECT * FROM provider_usage_overrun_approvals"):
            payload = json.loads(row["payload_json"])
            payload["state"] = UsageOverrunApprovalState(payload["state"])
            item = ProviderUsageOverrunApproval(**payload)
            if item.state.value != row["state"]:
                raise ValueError("Persisted usage-overrun approval state index is inconsistent")
            self.provider_usage_overrun_approvals[item.artifact_id] = item
        for row in self._connection.execute("SELECT * FROM evidence_records"):
            item = EvidenceRecord(
                row["evidence_id"], row["evidence_ref"], row["resource_type"],
                row["resource_id"], row["filename"], row["declared_media_type"],
                row["size_bytes"], row["sha256"], row["storage_key"],
                row["uploaded_by"], EvidenceStatus(row["status"]),
                row["created_at"], row["verified_at"], row["verification_note"],
            )
            self.evidence_records[item.evidence_id] = item
        for row in self._connection.execute("SELECT * FROM approvals"):
            item = ApprovalRecord(row["approval_id"], row["action"], row["scope_key"], row["approver_id"], bool(row["approved"]), row["preparer_id"], row["reviewer_id"])
            self.approvals[item.approval_id] = item
        for row in self._connection.execute("SELECT * FROM scoped_approvals"):
            item = ApprovalRecord(
                row["approval_id"], row["action"], row["scope_key"],
                row["approver_id"], bool(row["approved"]),
                row["preparer_id"], row["reviewer_id"],
            )
            if item.approval_id in self.approvals:
                raise ValueError("Approval identifier is duplicated across scoped stores")
            self.approvals[item.approval_id] = item
        for row in self._connection.execute("SELECT * FROM decisions"):
            item = DecisionRecord(
                row["decision_id"], row["version"], row["decision_type"], DecisionStatus(row["status"]),
                row["scope_key"], row["requester_id"], row["preparer_id"], row["content"], row["rationale"],
                row["reviewer_id"], row["approver_id"], tuple(filter(None, row["evidence_refs"].split(chr(10)))),
                tuple(filter(None, row["linked_requirement_ids"].split(chr(10)))), row["effective_at"],
                row["expires_at"], row["review_at"], row["supersedes_decision_id"], row["created_at"], row["updated_at"])
            self.decisions[item.decision_id] = item
        for row in self._connection.execute("SELECT * FROM policies"):
            item = PolicyRecord(
                row["policy_id"], row["version"], row["title"], PolicyStatus(row["status"]),
                row["scope_key"], row["owner_id"], row["statement"], row["rationale"],
                row["effective_at"], row["expires_at"], row["review_at"],
                row["supersedes_policy_id"], row["created_at"], row["updated_at"])
            self.policies[item.policy_id] = item
        for row in self._connection.execute("SELECT * FROM audit_events ORDER BY rowid"):
            self.audit_events.append(AuditEvent(
                row["event_id"], row["actor_id"], row["action"], row["resource_type"],
                row["resource_id"], row["scope_key"], row["outcome"], row["reason"],
                row["occurred_at"] or "", row["correlation_id"],
            ))

    def add_group(self, record: Group) -> None:
        try:
            self._connection.execute("INSERT INTO groups VALUES (?, ?)", (record.group_id, record.name))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.group_id)
        super().add_group(record)

    def add_company(self, record: Company) -> None:
        try:
            self._connection.execute(
                "INSERT INTO companies VALUES (?, ?, ?, ?)",
                (record.company_id, record.group_id, record.name, record.operating_status),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.company_id)
        super().add_company(record)

    def add_business(self, record: Business) -> None:
        try:
            self._connection.execute(
                "INSERT INTO businesses VALUES (?, ?, ?, ?, ?)",
                (record.business_id, record.group_id, record.company_id, record.name, record.operating_status),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.business_id)
        super().add_business(record)

    def add_legal_entity(self, record: LegalEntity) -> None:
        try:
            self._connection.execute(
                "INSERT INTO legal_entities VALUES (?, ?, ?, ?, ?)",
                (record.legal_entity_id, record.company_id, record.registered_name,
                 record.jurisdiction, record.registration_evidence_ref),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.legal_entity_id)
        super().add_legal_entity(record)

    def add_department(self, record: Department) -> None:
        try:
            self._connection.execute("INSERT INTO departments VALUES (?, ?)", (record.department_id, record.name))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.department_id)
        super().add_department(record)

    def add_employee(self, record: Employee) -> None:
        try:
            self._connection.execute("INSERT INTO employees VALUES (?, ?, ?)", (record.employee_id, record.name, record.workforce_type))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.employee_id)
        super().add_employee(record)

    def add_role(self, record: JobRole) -> None:
        try:
            self._connection.execute("INSERT INTO job_roles VALUES (?, ?, ?)", (record.role_id, record.title, record.department_id))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.role_id)
        super().add_role(record)

    def add_assignment(self, record: Assignment) -> None:
        try:
            self._connection.execute(
                "INSERT INTO assignments VALUES (?, ?, ?, ?, ?, ?, ?)",
                (record.assignment_id, record.employee_id, record.role_id,
                 record.scope.group_id, record.scope.company_id, record.scope.business_id,
                 record.status.value),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.assignment_id)
        super().add_assignment(record)

    def add_identity(self, record: PrincipalIdentity) -> None:
        try:
            self._connection.execute(
                "INSERT INTO principal_identities VALUES (?, ?, ?, ?)",
                (record.identity_id, record.employee_id, record.principal_type, record.status),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.identity_id)
        super().add_identity(record)

    def update_identity(self, record: PrincipalIdentity) -> None:
        cursor = self._connection.execute(
            "UPDATE principal_identities SET status = ? WHERE identity_id = ?",
            (record.status.value, record.identity_id),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Identity not found: {record.identity_id}")
        super().update_identity(record)

    def add_reporting_relationship(self, record: ReportingRelationship) -> None:
        try:
            self._connection.execute(
                "INSERT INTO reporting_relationships VALUES (?, ?, ?, ?, ?, ?)",
                (record.relationship_id, record.manager_employee_id, record.report_employee_id,
                 record.group_id, record.relationship_type, int(record.active)),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.relationship_id)
        super().add_reporting_relationship(record)

    def get_approval_verification_snapshot(
        self, request_id: str, *, action: str, scope_key: str, owner_id: str,
    ) -> ApprovalVerificationSnapshot:
        """Read current approval facts from SQLite in one consistent snapshot.

        When called from a usage reservation, the guard already owns BEGIN
        IMMEDIATE on this exact connection. Otherwise, this method opens a
        read transaction so all records come from one database snapshot.
        """
        owns_transaction = not self._connection.in_transaction
        if owns_transaction:
            self._connection.execute("BEGIN")
        try:
            request_row = self._connection.execute(
                "SELECT * FROM approval_requests WHERE request_id = ?",
                (request_id,),
            ).fetchone()
            if request_row is None:
                request_row = self._connection.execute(
                    "SELECT * FROM scoped_approval_requests WHERE request_id = ?",
                    (request_id,),
                ).fetchone()
            request = None
            if request_row is not None:
                request = ApprovalRequest(
                    request_id=request_row["request_id"],
                    action=request_row["action"],
                    scope_key=request_row["scope_key"],
                    requester_id=request_row["requester_id"],
                    preparer_id=request_row["preparer_id"],
                    status=ApprovalRequestStatus(request_row["status"]),
                    reviewer_id=request_row["reviewer_id"],
                    reviewer_outcome=request_row["reviewer_outcome"],
                    approver_id=request_row["approver_id"],
                    decision_reason=request_row["decision_reason"],
                    evidence_refs=tuple(
                        item for item in request_row["evidence_refs"].split("\n") if item
                    ),
                    created_at=request_row["created_at"],
                    updated_at=request_row["updated_at"],
                )

            approval_row = self._connection.execute(
                "SELECT * FROM approvals WHERE approval_id = ?",
                (f"approval:{request_id}",),
            ).fetchone()
            if approval_row is None:
                approval_row = self._connection.execute(
                    "SELECT * FROM scoped_approvals WHERE approval_id = ?",
                    (f"approval:{request_id}",),
                ).fetchone()
            approval = None if approval_row is None else ApprovalRecord(
                approval_id=approval_row["approval_id"],
                action=approval_row["action"],
                scope_key=approval_row["scope_key"],
                approver_id=approval_row["approver_id"],
                approved=bool(approval_row["approved"]),
                preparer_id=approval_row["preparer_id"],
                reviewer_id=approval_row["reviewer_id"],
            )

            permission_row = self._connection.execute(
                "SELECT * FROM permission_catalog WHERE permission_id = ?",
                (action,),
            ).fetchone()
            permission = None if permission_row is None else PermissionDefinition(
                permission_id=permission_row["permission_id"],
                description=permission_row["description"],
                owner_reserved=bool(permission_row["owner_reserved"]),
                status=PermissionStatus(permission_row["status"]),
                approved_by=permission_row["approved_by"],
            )

            authority_rules = tuple(
                ApprovalAuthorityRule(
                    rule_id=row["rule_id"],
                    action=row["action"],
                    scope_key=row["scope_key"],
                    approver_type=row["approver_type"],
                    independent_review_required=bool(row["independent_review_required"]),
                    status=AuthorityRuleStatus(row["status"]),
                    approved_by=row["approved_by"],
                )
                for row in self._connection.execute(
                    "SELECT * FROM approval_authority_rules WHERE action = ? AND scope_key = ?",
                    (action, scope_key),
                ).fetchall()
            )
            owner_employee_ids = frozenset(
                row["employee_id"]
                for row in self._connection.execute(
                    "SELECT employee_id FROM principal_identities WHERE identity_id = ?",
                    (owner_id,),
                ).fetchall()
            )
            snapshot = ApprovalVerificationSnapshot(
                request=request,
                approval=approval,
                permission=permission,
                authority_rules=authority_rules,
                owner_employee_ids=owner_employee_ids,
            )
            if owns_transaction:
                self._connection.execute("COMMIT")
            return snapshot
        except Exception:
            if owns_transaction and self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
            raise

    def add_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        try:
            self._connection.execute(
                "INSERT INTO approval_authority_rules VALUES (?, ?, ?, ?, ?, ?, ?)",
                (rule.rule_id, rule.action, rule.scope_key, rule.approver_type,
                 int(rule.independent_review_required), rule.status.value, rule.approved_by),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, rule.rule_id)
        super().add_authority_rule(rule)

    def update_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        cursor = self._connection.execute(
            """UPDATE approval_authority_rules
               SET action = ?, scope_key = ?, approver_type = ?,
                   independent_review_required = ?, status = ?, approved_by = ?
               WHERE rule_id = ?""",
            (rule.action, rule.scope_key, rule.approver_type,
             int(rule.independent_review_required), rule.status.value,
             rule.approved_by, rule.rule_id),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Authority rule not found: {rule.rule_id}")
        super().update_authority_rule(rule)

    def add_permission_definition(self, definition: PermissionDefinition) -> None:
        if not is_valid_permission_id(definition.permission_id):
            raise InvalidRecordError("Permission identifier is invalid")
        try:
            self._connection.execute(
                "INSERT INTO permission_catalog VALUES (?, ?, ?, ?, ?)",
                (definition.permission_id, definition.description,
                 int(definition.owner_reserved), definition.status.value, definition.approved_by),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, definition.permission_id)
        super().add_permission_definition(definition)

    def update_permission_definition(self, definition: PermissionDefinition) -> None:
        if not is_valid_permission_id(definition.permission_id):
            raise InvalidRecordError("Permission identifier is invalid")
        cursor = self._connection.execute(
            "UPDATE permission_catalog SET description = ?, owner_reserved = ?, status = ?, approved_by = ? WHERE permission_id = ?",
            (definition.description, int(definition.owner_reserved), definition.status.value,
             definition.approved_by, definition.permission_id),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Permission not found: {definition.permission_id}")
        super().update_permission_definition(definition)

    def add_role_permission(self, mapping: RolePermissionGrant) -> None:
        if not is_valid_permission_id(mapping.permission):
            raise InvalidRecordError("Permission identifier is invalid")
        try:
            self._connection.execute(
                "INSERT INTO role_permission_grants VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (mapping.mapping_id, mapping.role_id, mapping.permission,
                 mapping.scope.group_id, mapping.scope.company_id,
                 mapping.scope.business_id, mapping.approved_by, int(mapping.active)),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, mapping.mapping_id)
        super().add_role_permission(mapping)

    def revoke_role_permission(self, mapping_id: str) -> None:
        cursor = self._connection.execute(
            "UPDATE role_permission_grants SET active = 0 WHERE mapping_id = ?",
            (mapping_id,),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Role permission mapping not found: {mapping_id}")
        super().revoke_role_permission(mapping_id)

    def add_grant(self, grant: PermissionGrant) -> None:
        if not is_valid_permission_id(grant.permission):
            raise InvalidRecordError("Permission identifier is invalid")
        try:
            self._connection.execute(
                "INSERT INTO permission_grants VALUES (?, ?, ?, ?, ?, ?)",
                (grant.grant_id, grant.subject_id, grant.permission, grant.business_id,
                 grant.approved_by, int(grant.active)),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, grant.grant_id)
        super().add_grant(grant)

    def revoke_grant(self, grant_id: str) -> None:
        from .errors import RecordNotFoundError
        cursor = self._connection.execute(
            "UPDATE permission_grants SET active = 0 WHERE grant_id = ?", (grant_id,)
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Grant not found: {grant_id}")
        super().revoke_grant(grant_id)

    def add_scoped_grant(self, grant: ScopedPermissionGrant) -> None:
        if not is_valid_permission_id(grant.permission):
            raise InvalidRecordError("Permission identifier is invalid")
        try:
            self._connection.execute(
                "INSERT INTO scoped_permission_grants VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (grant.grant_id, grant.subject_id, grant.permission,
                 grant.scope.group_id, grant.scope.company_id, grant.scope.business_id,
                 grant.approved_by, int(grant.active)),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, grant.grant_id)
        super().add_scoped_grant(grant)

    def revoke_scoped_grant(self, grant_id: str) -> None:
        cursor = self._connection.execute(
            "UPDATE scoped_permission_grants SET active = 0 WHERE grant_id = ?",
            (grant_id,),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Scoped permission grant not found: {grant_id}")
        super().revoke_scoped_grant(grant_id)

    def add_approval_request(self, request: ApprovalRequest) -> None:
        if request.request_id in self.approval_requests:
            raise DuplicateRecordError(f"Approval request already exists: {request.request_id}")
        try:
            if request.scope_key.startswith("business:"):
                business_id = request.scope_key.removeprefix("business:")
                self._connection.execute(
                    """INSERT INTO approval_requests
                       (request_id, action, scope_key, business_id, requester_id, preparer_id,
                        status, reviewer_id, reviewer_outcome, approver_id, decision_reason,
                        evidence_refs, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (request.request_id, request.action, request.scope_key, business_id,
                     request.requester_id, request.preparer_id, request.status.value,
                     request.reviewer_id, request.reviewer_outcome, request.approver_id,
                     request.decision_reason, chr(10).join(request.evidence_refs),
                     request.created_at, request.updated_at),
                )
            else:
                if request.scope_key.startswith("group:"):
                    group_id = request.scope_key.removeprefix("group:")
                    company_id = None
                elif request.scope_key.startswith("company:"):
                    company_id = request.scope_key.removeprefix("company:")
                    company = self.companies.get(company_id)
                    if company is None:
                        raise RecordNotFoundError("Approval request Company scope does not exist")
                    group_id = company.group_id
                else:
                    raise InvalidRecordError("Unsupported scoped approval request key")
                self._connection.execute(
                    """INSERT INTO scoped_approval_requests
                       (request_id, action, scope_key, group_id, company_id,
                        requester_id, preparer_id, status, reviewer_id, reviewer_outcome,
                        approver_id, decision_reason, evidence_refs, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (request.request_id, request.action, request.scope_key, group_id,
                     company_id, request.requester_id, request.preparer_id,
                     request.status.value, request.reviewer_id, request.reviewer_outcome,
                     request.approver_id, request.decision_reason,
                     chr(10).join(request.evidence_refs), request.created_at, request.updated_at),
                )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, request.request_id)
        super().add_approval_request(request)

    def update_approval_request(self, request: ApprovalRequest) -> None:
        table = "approval_requests" if request.scope_key.startswith("business:") else "scoped_approval_requests"
        cursor = self._connection.execute(
            f"""UPDATE {table} SET status = ?, reviewer_id = ?,
               reviewer_outcome = ?, approver_id = ?, decision_reason = ?,
               evidence_refs = ?, updated_at = ? WHERE request_id = ?""",
            (request.status.value, request.reviewer_id, request.reviewer_outcome,
             request.approver_id, request.decision_reason,
             chr(10).join(request.evidence_refs), request.updated_at, request.request_id),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Approval request not found: {request.request_id}")
        super().update_approval_request(request)

    @staticmethod
    def _usage_overrun_payload(artifact: ProviderUsageOverrunApproval) -> str:
        payload = {
            field: (getattr(artifact, field).value if field == "state" else getattr(artifact, field))
            for field in artifact.__dataclass_fields__
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    def add_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None:
        with self.transaction():
            super().add_provider_usage_overrun_approval(artifact)
            try:
                self._connection.execute(
                    """INSERT INTO provider_usage_overrun_approvals
                       (artifact_id, approval_request_id, state, payload_json)
                       VALUES (?, ?, ?, ?)""",
                    (artifact.artifact_id, artifact.approval_request_id,
                     artifact.state.value, self._usage_overrun_payload(artifact)),
                )
            except sqlite3.IntegrityError as error:
                self._raise_integrity(error, artifact.artifact_id)

    def update_provider_usage_overrun_approval(self, artifact: ProviderUsageOverrunApproval) -> None:
        with self.transaction():
            current = self.provider_usage_overrun_approvals.get(artifact.artifact_id)
            if current is None:
                raise RecordNotFoundError(f"Usage-overrun approval not found: {artifact.artifact_id}")
            row = self._connection.execute(
                "SELECT state, payload_json FROM provider_usage_overrun_approvals WHERE artifact_id = ?",
                (artifact.artifact_id,),
            ).fetchone()
            if row is None:
                raise RecordNotFoundError(f"Usage-overrun approval not found: {artifact.artifact_id}")
            if row["state"] != current.state.value or row["payload_json"] != self._usage_overrun_payload(current):
                raise InvalidRecordError("Stale usage-overrun approval state; refresh before transition")
            super().update_provider_usage_overrun_approval(artifact)
            cursor = self._connection.execute(
                """UPDATE provider_usage_overrun_approvals
                   SET state = ?, payload_json = ? WHERE artifact_id = ? AND state = ?""",
                (artifact.state.value, self._usage_overrun_payload(artifact),
                 artifact.artifact_id, current.state.value),
            )
            if cursor.rowcount != 1:
                raise InvalidRecordError("Concurrent usage-overrun approval transition was rejected")

    def add_evidence_record(self, record: EvidenceRecord) -> None:
        try:
            self._connection.execute(
                """INSERT INTO evidence_records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record.evidence_id, record.evidence_ref, record.resource_type,
                 record.resource_id, record.filename, record.declared_media_type,
                 record.size_bytes, record.sha256, record.storage_key, record.uploaded_by,
                 record.status.value, record.created_at, record.verified_at,
                 record.verification_note),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.evidence_id)
        super().add_evidence_record(record)

    def update_evidence_record(self, record: EvidenceRecord) -> None:
        current = self.evidence_records.get(record.evidence_id)
        if current is None:
            raise RecordNotFoundError(f"Evidence record not found: {record.evidence_id}")
        self._validate_evidence_record_update(current, record)
        cursor = self._connection.execute(
            """UPDATE evidence_records SET status = ?, verified_at = ?,
               verification_note = ? WHERE evidence_id = ?""",
            (record.status.value, record.verified_at, record.verification_note, record.evidence_id),
        )
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Evidence record not found: {record.evidence_id}")
        super().update_evidence_record(record)

    def add_approval(self, approval: ApprovalRecord) -> None:
        if approval.approval_id in self.approvals:
            raise DuplicateRecordError(f"Approval already exists: {approval.approval_id}")
        try:
            if approval.scope_key.startswith("business:"):
                business_id = approval.scope_key.removeprefix("business:")
                self._connection.execute(
                    """INSERT INTO approvals
                       (approval_id, action, scope_key, business_id, approver_id, approved, preparer_id, reviewer_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (approval.approval_id, approval.action, approval.scope_key,
                     business_id, approval.approver_id, int(approval.approved),
                     approval.preparer_id, approval.reviewer_id),
                )
            else:
                if approval.scope_key.startswith("group:"):
                    group_id = approval.scope_key.removeprefix("group:")
                    company_id = None
                elif approval.scope_key.startswith("company:"):
                    company_id = approval.scope_key.removeprefix("company:")
                    company = self.companies.get(company_id)
                    if company is None:
                        raise RecordNotFoundError("Approval Company scope does not exist")
                    group_id = company.group_id
                else:
                    raise InvalidRecordError("Unsupported scoped approval key")
                self._connection.execute(
                    """INSERT INTO scoped_approvals
                       (approval_id, action, scope_key, group_id, company_id,
                        approver_id, approved, preparer_id, reviewer_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (approval.approval_id, approval.action, approval.scope_key,
                     group_id, company_id, approval.approver_id, int(approval.approved),
                     approval.preparer_id, approval.reviewer_id),
                )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, approval.approval_id)
        super().add_approval(approval)

    def append_audit(self, event: AuditEvent) -> None:
        try:
            self._connection.execute(
                """INSERT INTO audit_events
                   (event_id, actor_id, action, resource_type, resource_id, scope_key, outcome, reason, occurred_at, correlation_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (event.event_id, event.actor_id, event.action, event.resource_type,
                 event.resource_id, event.scope_key, event.outcome, event.reason,
                 event.occurred_at, event.correlation_id),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, event.event_id)
        super().append_audit(event)


    def lookup_audit_event(self, expected: AuditEvent) -> AuditEventLookupResult:
        if not isinstance(expected, AuditEvent) or not expected.event_id:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE,
                getattr(expected, "event_id", ""),
                result_code="INVALID_LOOKUP_REQUEST",
            )
        if self._connection.in_transaction:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="CALLER_TRANSACTION_ACTIVE",
            )
        try:
            row = self._connection.execute(
                "SELECT * FROM audit_events WHERE event_id = ?", (expected.event_id,),
            ).fetchone()
        except Exception:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="LOOKUP_UNAVAILABLE",
            )
        if row is None:
            return AuditEventLookupResult(
                AuditEventLookupStatus.NOT_FOUND_COMPLETE, expected.event_id,
                result_code="UNIQUE_INDEX_NOT_FOUND",
            )
        existing = AuditEvent(
            row["event_id"], row["actor_id"], row["action"], row["resource_type"],
            row["resource_id"], row["scope_key"], row["outcome"], row["reason"],
            row["occurred_at"] or "", row["correlation_id"],
        )
        if any(getattr(existing, key) != getattr(expected, key) for key in AUDIT_EVENT_IMMUTABLE_FIELDS):
            return AuditEventLookupResult(
                AuditEventLookupStatus.FOUND_CONFLICT, expected.event_id,
                event=existing, result_code="EVENT_ID_CONTENT_CONFLICT",
            )
        return AuditEventLookupResult(
            AuditEventLookupStatus.FOUND_EXACT, expected.event_id,
            event=existing, result_code="EXACT_MATCH",
        )

    def append_audit_once(self, event: AuditEvent) -> AuditAppendReceipt:
        fingerprint = audit_event_content_sha256(event) if isinstance(event, AuditEvent) else ""
        event_id = getattr(event, "event_id", "")
        if not isinstance(event, AuditEvent) or not isinstance(event_id, str) or not event_id.strip():
            return AuditAppendReceipt(
                AuditAppendStatus.REJECTED, event_id, fingerprint,
                "PREWRITE_VALIDATION_REJECTED",
            )
        if self._connection.in_transaction:
            return AuditAppendReceipt(
                AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                "CALLER_TRANSACTION_ACTIVE",
            )
        try:
            with self.transaction():
                self.append_audit(event)
            return AuditAppendReceipt(
                AuditAppendStatus.COMMITTED, event_id, fingerprint,
                "COMMITTED_INSERTED",
            )
        except DuplicateRecordError:
            try:
                lookup = self.lookup_audit_event(event)
            except Exception:
                lookup = None
            if lookup is not None and lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ALREADY_COMMITTED")
            if lookup is not None and lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "LOOKUP_UNAVAILABLE")
        except Exception:
            try:
                lookup = self.lookup_audit_event(event)
            except Exception:
                lookup = None
            if lookup is not None and lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ACK_LOSS_CONFIRMED")
            if lookup is not None and lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "COMMIT_OUTCOME_UNKNOWN")
    def list_audit_events(
        self, *, correlation_id: str | None = None,
        resource_type: str | None = None, resource_id: str | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Query persisted audit history using parameterized, composable filters."""
        clauses = []
        values = []
        for column, value in (("correlation_id", correlation_id),
                              ("resource_type", resource_type),
                              ("resource_id", resource_id)):
            if value is not None:
                clauses.append(f"{column} = ?")
                values.append(value)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = self._connection.execute(
            "SELECT * FROM audit_events" + where + " ORDER BY occurred_at, rowid",
            values,
        )
        return tuple(AuditEvent(
            row["event_id"], row["actor_id"], row["action"], row["resource_type"],
            row["resource_id"], row["scope_key"], row["outcome"], row["reason"],
            row["occurred_at"] or "", row["correlation_id"],
        ) for row in rows)

    def refresh(self) -> None:
        """Reload the in-memory read model from the latest committed SQLite state."""
        self._load_records()

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose the shared transaction connection to composed domain repositories."""
        return self._connection

    def close(self) -> None:
        if self._owns_connection:
            self._connection.close()

    def __enter__(self) -> "SQLiteRegistryRepository":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


    def add_decision(self, record: DecisionRecord) -> None:
        try:
            self._connection.execute(
                """INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record.decision_id, record.version, record.decision_type, record.status.value,
                 record.scope_key, record.requester_id, record.preparer_id, record.reviewer_id,
                 record.approver_id, record.content, record.rationale, "\n".join(record.evidence_refs),
                 "\n".join(record.linked_requirement_ids), record.effective_at, record.expires_at,
                 record.review_at, record.supersedes_decision_id, record.created_at, record.updated_at))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.decision_id)
        super().add_decision(record)

    def update_decision(self, record: DecisionRecord) -> None:
        cursor = self._connection.execute(
            """UPDATE decisions SET status=?, reviewer_id=?, approver_id=?, rationale=?, updated_at=?
               WHERE decision_id=?""",
            (record.status.value, record.reviewer_id, record.approver_id, record.rationale,
             record.updated_at, record.decision_id))
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Decision not found: {record.decision_id}")
        super().update_decision(record)

    def add_policy(self, record: PolicyRecord) -> None:
        try:
            self._connection.execute(
                """INSERT INTO policies VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record.policy_id, record.version, record.title, record.status.value, record.scope_key,
                 record.owner_id, record.statement, record.rationale, record.effective_at,
                 record.expires_at, record.review_at, record.supersedes_policy_id,
                 record.created_at, record.updated_at))
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, record.policy_id)
        super().add_policy(record)

    def update_policy(self, record: PolicyRecord) -> None:
        cursor = self._connection.execute(
            "UPDATE policies SET status=?, rationale=?, updated_at=? WHERE policy_id=?",
            (record.status.value, record.rationale, record.updated_at, record.policy_id))
        if cursor.rowcount == 0:
            raise RecordNotFoundError(f"Policy not found: {record.policy_id}")
        super().update_policy(record)
