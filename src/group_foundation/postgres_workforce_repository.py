"""Caller-managed PostgreSQL Foundation workforce/authorization write adapter.

This is a bounded repository slice over the canonical tables established by
PostgreSQLFoundationScopedAuthorizationStore. It is not the full
RegistryRepository or FoundationApplication composition.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (
    Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, IdentityStatus,
    JobRole, LegalEntity, PermissionDefinition, PermissionStatus, PrincipalIdentity, ReportingRelationship,
    RolePermissionGrant, Scope,
)
from .repository import (
    AUDIT_EVENT_IMMUTABLE_FIELDS, ApprovalRecord, AuditAppendReceipt, AuditAppendStatus,
    AuditEvent, AuditEventLookupResult, AuditEventLookupStatus, PermissionGrant,
    ScopedPermissionGrant, audit_event_content_sha256,
)
from .postgres_authorization_read_store import PostgreSQLFoundationScopedAuthorizationStore
from .postgres_governance_store import PostgreSQLFoundationGovernanceStore
from .postgres_evidence_governance_store import PostgreSQLFoundationEvidenceGovernanceStore
from .postgres_audit_store import PostgreSQLFoundationAuditStore
from .postgres_provider_usage_overrun_store import PostgreSQLProviderUsageOverrunApprovalStore
from .postgres_identity_stores import PostgreSQLIdentityBindingStore, PostgreSQLIdentitySessionStore


class PostgreSQLFoundationWorkforceRepository:
    """Write participant for canonical organization/workforce/authorization records."""

    # Access checks inside this repository's UoW share the transaction with the
    # protected write; a staged receipt is safe only for allowed paths in that UoW.
    audit_append_staged_is_atomic = True

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        self.authorization_store = PostgreSQLFoundationScopedAuthorizationStore(connection)
        self.governance_store = PostgreSQLFoundationGovernanceStore(connection)
        self.evidence_governance_store = PostgreSQLFoundationEvidenceGovernanceStore(connection)
        self.audit_store = PostgreSQLFoundationAuditStore(connection)
        self.provider_usage_overrun_store = PostgreSQLProviderUsageOverrunApprovalStore(connection)
        self.identity_binding_store = PostgreSQLIdentityBindingStore(connection)
        self.identity_session_store = PostgreSQLIdentitySessionStore(connection)
        self.workload_replay_store = None

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    @contextmanager
    def _read_transaction(self) -> Iterator[None]:
        if self._connection.info.transaction_status == 0:
            with self._connection.transaction():
                yield
        else:
            yield

    def _execute_insert(self, sql: str, values: tuple, identifier: str) -> None:
        try:
            self._connection.execute(sql, values)
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "23505":
                raise DuplicateRecordError(f"Foundation record already exists: {identifier}") from exc
            if state == "23503":
                raise RecordNotFoundError(f"Foundation parent/scope record is missing or inconsistent: {identifier}") from exc
            if state in {"23502", "23514"}:
                raise InvalidRecordError(f"Invalid Foundation record: {identifier}") from exc
            raise

    def _execute_update(self, sql: str, values: tuple, identifier: str) -> None:
        cursor = self._connection.execute(sql, values)
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Foundation record not found: {identifier}")

    def add_group(self, record: Group) -> None:
        if not isinstance(record, Group):
            raise TypeError("record must be a Group")
        self._execute_insert(
            "INSERT INTO groups(group_id,name) VALUES (%s,%s)",
            (record.group_id, record.name), record.group_id,
        )

    def add_company(self, record: Company) -> None:
        if not isinstance(record, Company):
            raise TypeError("record must be a Company")
        self._execute_insert(
            """INSERT INTO companies(company_id,group_id,name,operating_status)
               VALUES (%s,%s,%s,%s)""",
            (record.company_id, record.group_id, record.name, record.operating_status),
            record.company_id,
        )

    def add_business(self, record: Business) -> None:
        if not isinstance(record, Business):
            raise TypeError("record must be a Business")
        self._execute_insert(
            """INSERT INTO businesses(business_id,group_id,company_id,name,operating_status)
               VALUES (%s,%s,%s,%s,%s)""",
            (record.business_id, record.group_id, record.company_id, record.name, record.operating_status),
            record.business_id,
        )

    def add_department(self, record: Department) -> None:
        if not isinstance(record, Department):
            raise TypeError("record must be a Department")
        self._execute_insert(
            "INSERT INTO departments(department_id,name) VALUES (%s,%s)",
            (record.department_id, record.name), record.department_id,
        )

    def add_employee(self, record: Employee) -> None:
        if not isinstance(record, Employee):
            raise TypeError("record must be an Employee")
        self._execute_insert(
            "INSERT INTO employees(employee_id,name,workforce_type) VALUES (%s,%s,%s)",
            (record.employee_id, record.name, record.workforce_type), record.employee_id,
        )

    def add_role(self, record: JobRole) -> None:
        if not isinstance(record, JobRole):
            raise TypeError("record must be a JobRole")
        self._execute_insert(
            "INSERT INTO job_roles(role_id,title,department_id) VALUES (%s,%s,%s)",
            (record.role_id, record.title, record.department_id), record.role_id,
        )

    def add_assignment(self, record: Assignment) -> None:
        if not isinstance(record, Assignment):
            raise TypeError("record must be an Assignment")
        self._execute_insert(
            """INSERT INTO assignments
               (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (record.assignment_id, record.employee_id, record.role_id,
             record.scope.group_id, record.scope.company_id, record.scope.business_id,
             record.status.value),
            record.assignment_id,
        )

    def add_identity(self, record: PrincipalIdentity) -> None:
        if not isinstance(record, PrincipalIdentity):
            raise TypeError("record must be a PrincipalIdentity")
        status = record.status.value if isinstance(record.status, IdentityStatus) else str(record.status)
        self._execute_insert(
            """INSERT INTO principal_identities
               (identity_id,employee_id,principal_type,status) VALUES (%s,%s,%s,%s)""",
            (record.identity_id, record.employee_id, record.principal_type, status),
            record.identity_id,
        )

    def update_identity(self, record: PrincipalIdentity) -> None:
        if not isinstance(record, PrincipalIdentity):
            raise TypeError("record must be a PrincipalIdentity")
        status = record.status.value if isinstance(record.status, IdentityStatus) else str(record.status)
        self._execute_update(
            "UPDATE principal_identities SET status=%s WHERE identity_id=%s",
            (status, record.identity_id), record.identity_id,
        )

    def add_permission_definition(self, definition: PermissionDefinition) -> None:
        if not isinstance(definition, PermissionDefinition):
            raise TypeError("definition must be a PermissionDefinition")
        status = definition.status.value if isinstance(definition.status, PermissionStatus) else str(definition.status)
        self._execute_insert(
            """INSERT INTO permission_catalog
               (permission_id,description,owner_reserved,status,approved_by)
               VALUES (%s,%s,%s,%s,%s)""",
            (definition.permission_id, definition.description, definition.owner_reserved,
             status, definition.approved_by),
            definition.permission_id,
        )

    def add_role_permission(self, mapping: RolePermissionGrant) -> None:
        if not isinstance(mapping, RolePermissionGrant):
            raise TypeError("mapping must be a RolePermissionGrant")
        self._execute_insert(
            """INSERT INTO role_permission_grants
               (mapping_id,role_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (mapping.mapping_id, mapping.role_id, mapping.permission,
             mapping.scope.group_id, mapping.scope.company_id, mapping.scope.business_id,
             mapping.approved_by, mapping.active),
            mapping.mapping_id,
        )

    def revoke_role_permission(self, mapping_id: str) -> None:
        self._execute_update(
            "UPDATE role_permission_grants SET active=FALSE WHERE mapping_id=%s",
            (mapping_id,), mapping_id,
        )

    def add_grant(self, grant: PermissionGrant) -> None:
        if not isinstance(grant, PermissionGrant):
            raise TypeError("grant must be a PermissionGrant")
        self._execute_insert(
            """INSERT INTO permission_grants
               (grant_id,subject_id,permission,business_id,approved_by,active)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (grant.grant_id, grant.subject_id, grant.permission, grant.business_id,
             grant.approved_by, grant.active),
            grant.grant_id,
        )

    def revoke_grant(self, grant_id: str) -> None:
        self._execute_update(
            "UPDATE permission_grants SET active=FALSE WHERE grant_id=%s",
            (grant_id,), grant_id,
        )

    def add_scoped_grant(self, grant: ScopedPermissionGrant) -> None:
        if not isinstance(grant, ScopedPermissionGrant):
            raise TypeError("grant must be a ScopedPermissionGrant")
        self._execute_insert(
            """INSERT INTO scoped_permission_grants
               (grant_id,subject_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (grant.grant_id, grant.subject_id, grant.permission, grant.scope.group_id,
             grant.scope.company_id, grant.scope.business_id, grant.approved_by, grant.active),
            grant.grant_id,
        )

    def revoke_scoped_grant(self, grant_id: str) -> None:
        self._execute_update(
            "UPDATE scoped_permission_grants SET active=FALSE WHERE grant_id=%s",
            (grant_id,), grant_id,
        )

    def add_approval(self, approval: ApprovalRecord) -> None:
        if not isinstance(approval, ApprovalRecord):
            raise TypeError("approval must be an ApprovalRecord")
        try:
            scope_type, resource_id = approval.scope_key.split(":", 1)
        except ValueError as exc:
            raise InvalidRecordError("Approval scope key must be Group, Company or Business scoped") from exc
        if scope_type == "business":
            self._execute_insert(
                """INSERT INTO approvals
                   (approval_id,action,scope_key,business_id,approver_id,approved,preparer_id,reviewer_id)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (approval.approval_id, approval.action, approval.scope_key, resource_id,
                 approval.approver_id, approval.approved, approval.preparer_id, approval.reviewer_id),
                approval.approval_id,
            )
            return
        if scope_type == "group":
            group_id, company_id = resource_id, None
        elif scope_type == "company":
            row = self._connection.execute(
                "SELECT group_id FROM companies WHERE company_id=%s", (resource_id,),
            ).fetchone()
            if row is None:
                raise RecordNotFoundError(f"Company not found for approval scope: {resource_id}")
            group_id, company_id = row[0], resource_id
        else:
            raise InvalidRecordError("Approval scope key must be Group, Company or Business scoped")
        self._execute_insert(
            """INSERT INTO scoped_approvals
               (approval_id,action,scope_key,group_id,company_id,approver_id,approved,preparer_id,reviewer_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (approval.approval_id, approval.action, approval.scope_key, group_id,
             company_id, approval.approver_id, approval.approved, approval.preparer_id,
             approval.reviewer_id),
            approval.approval_id,
        )

    def get_group(self, group_id: str) -> Group | None:
        with self._read_transaction():
            row = self._connection.execute(
                "SELECT group_id,name FROM groups WHERE group_id=%s FOR KEY SHARE", (group_id,),
            ).fetchone()
        return Group(*row) if row is not None else None

    def get_company(self, company_id: str) -> Company | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT company_id,group_id,name,operating_status
                   FROM companies WHERE company_id=%s FOR KEY SHARE""",
                (company_id,),
            ).fetchone()
        return Company(*row) if row is not None else None

    def get_business(self, business_id: str) -> Business | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT business_id,group_id,company_id,name,operating_status
                   FROM businesses WHERE business_id=%s FOR KEY SHARE""",
                (business_id,),
            ).fetchone()
        return Business(*row) if row is not None else None

    def get_employee(self, employee_id: str) -> Employee | None:
        with self._read_transaction():
            row = self._connection.execute(
                "SELECT employee_id,name,workforce_type FROM employees WHERE employee_id=%s FOR KEY SHARE",
                (employee_id,),
            ).fetchone()
        return Employee(*row) if row is not None else None

    def get_permission_definition(self, permission_id: str) -> PermissionDefinition | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT permission_id,description,owner_reserved,status,approved_by
                   FROM permission_catalog WHERE permission_id=%s FOR SHARE""",
                (permission_id,),
            ).fetchone()
        if row is None:
            return None
        return PermissionDefinition(
            row[0], row[1], bool(row[2]), PermissionStatus(row[3]), row[4],
        )

    def get_scoped_grant(self, grant_id: str) -> ScopedPermissionGrant | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT grant_id,subject_id,permission,group_id,company_id,business_id,
                          approved_by,active
                   FROM scoped_permission_grants WHERE grant_id=%s FOR UPDATE""",
                (grant_id,),
            ).fetchone()
        if row is None:
            return None
        return ScopedPermissionGrant(
            row[0], row[1], row[2], Scope(row[3], row[4], row[5]), row[6], bool(row[7]),
        )

    def get_scope_authorization_snapshot(self, actor_id: str, permission: str, scope: Scope, *, owner_id: str):
        return self.authorization_store.get_scope_authorization_snapshot(
            actor_id, permission, scope, owner_id=owner_id,
        )

    def append_audit(self, event) -> None:
        self.audit_store.append_audit(event)

    def _lookup_audit_event_in_current_transaction(
        self, expected: AuditEvent,
    ) -> AuditEventLookupResult:
        if not isinstance(expected, AuditEvent) or not expected.event_id:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE,
                getattr(expected, "event_id", ""),
                result_code="INVALID_LOOKUP_REQUEST",
            )
        try:
            if self._connection.execute("SELECT pg_is_in_recovery()").fetchone()[0]:
                return AuditEventLookupResult(
                    AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                    result_code="READ_REPLICA_NOT_AUTHORITATIVE",
                )
            row = self._connection.execute(
                """SELECT event_id,actor_id,action,resource_type,resource_id,scope_key,
                          outcome,reason,occurred_at,correlation_id
                   FROM audit_events WHERE event_id=%s""",
                (expected.event_id,),
            ).fetchone()
        except Exception:
            return AuditEventLookupResult(
                AuditEventLookupStatus.UNKNOWN_INCOMPLETE, expected.event_id,
                result_code="LOOKUP_UNAVAILABLE",
            )
        if row is None:
            return AuditEventLookupResult(
                AuditEventLookupStatus.NOT_FOUND_COMPLETE, expected.event_id,
                result_code="PRIMARY_UNIQUE_INDEX_NOT_FOUND",
            )
        existing = AuditEvent(
            row[0], row[1], row[2], row[3], row[4], row[5], row[6],
            row[7], row[8] or "", row[9],
        )
        if any(
            getattr(existing, key) != getattr(expected, key)
            for key in AUDIT_EVENT_IMMUTABLE_FIELDS
        ):
            return AuditEventLookupResult(
                AuditEventLookupStatus.FOUND_CONFLICT, expected.event_id,
                event=existing, result_code="EVENT_ID_CONTENT_CONFLICT",
            )
        return AuditEventLookupResult(
            AuditEventLookupStatus.FOUND_EXACT, expected.event_id,
            event=existing, result_code="EXACT_MATCH",
        )

    def lookup_audit_event(self, expected: AuditEvent) -> AuditEventLookupResult:
        if self._connection.info.transaction_status == 0:
            return self.audit_store.lookup_audit_event(expected)
        return self._lookup_audit_event_in_current_transaction(expected)

    def append_audit_once(self, event: AuditEvent) -> AuditAppendReceipt:
        fingerprint = audit_event_content_sha256(event) if isinstance(event, AuditEvent) else ""
        event_id = getattr(event, "event_id", "")
        if not isinstance(event, AuditEvent) or not isinstance(event_id, str) or not event_id.strip():
            return AuditAppendReceipt(
                AuditAppendStatus.REJECTED, event_id, fingerprint,
                "PREWRITE_VALIDATION_REJECTED",
            )

        if self._connection.info.transaction_status != 0:
            try:
                transaction_ref = str(
                    self._connection.execute("SELECT pg_current_xact_id()::text").fetchone()[0]
                )
            except Exception:
                return AuditAppendReceipt(
                    AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                    "COMMIT_OUTCOME_UNKNOWN",
                )
            lookup = self._lookup_audit_event_in_current_transaction(event)
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(
                    AuditAppendStatus.CONFLICT, event_id, fingerprint,
                    "EVENT_ID_CONTENT_CONFLICT",
                )
            if lookup.status is AuditEventLookupStatus.UNKNOWN_INCOMPLETE:
                return AuditAppendReceipt(
                    AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                    lookup.result_code,
                )
            if lookup.status is AuditEventLookupStatus.NOT_FOUND_COMPLETE:
                try:
                    self.audit_store.append_audit(event)
                except Exception:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        "COMMIT_OUTCOME_UNKNOWN",
                    )
                verified = self._lookup_audit_event_in_current_transaction(event)
                if verified.status is AuditEventLookupStatus.FOUND_CONFLICT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.CONFLICT, event_id, fingerprint,
                        "EVENT_ID_CONTENT_CONFLICT",
                    )
                if verified.status is not AuditEventLookupStatus.FOUND_EXACT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        verified.result_code or "LOOKUP_UNAVAILABLE",
                    )
            return AuditAppendReceipt(
                AuditAppendStatus.STAGED, event_id, fingerprint,
                "STAGED_IN_CALLER_UNIT_OF_WORK", transaction_ref=transaction_ref,
            )

        try:
            with self._connection.transaction():
                if self._connection.execute("SELECT pg_is_in_recovery()").fetchone()[0]:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        "NOT_AUTHORITATIVE_PRIMARY",
                    )
                lookup = self._lookup_audit_event_in_current_transaction(event)
                if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                    return AuditAppendReceipt(
                        AuditAppendStatus.CONFLICT, event_id, fingerprint,
                        "EVENT_ID_CONTENT_CONFLICT",
                    )
                if lookup.status is AuditEventLookupStatus.UNKNOWN_INCOMPLETE:
                    return AuditAppendReceipt(
                        AuditAppendStatus.UNKNOWN, event_id, fingerprint,
                        lookup.result_code,
                    )
                if lookup.status is AuditEventLookupStatus.NOT_FOUND_COMPLETE:
                    self.audit_store.append_audit(event)
                    verified = self._lookup_audit_event_in_current_transaction(event)
                    if verified.status is not AuditEventLookupStatus.FOUND_EXACT:
                        raise RuntimeError("Foundation audit append read-back was not exact")
            return AuditAppendReceipt(
                AuditAppendStatus.COMMITTED, event_id, fingerprint,
                "ALREADY_COMMITTED" if lookup.status is AuditEventLookupStatus.FOUND_EXACT else "COMMITTED_INSERTED",
            )
        except DuplicateRecordError:
            lookup = self.audit_store.lookup_audit_event(event)
            if lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ALREADY_COMMITTED")
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "LOOKUP_UNAVAILABLE")
        except Exception:
            lookup = self.audit_store.lookup_audit_event(event)
            if lookup.status is AuditEventLookupStatus.FOUND_EXACT:
                return AuditAppendReceipt(AuditAppendStatus.COMMITTED, event_id, fingerprint, "ACK_LOSS_CONFIRMED")
            if lookup.status is AuditEventLookupStatus.FOUND_CONFLICT:
                return AuditAppendReceipt(AuditAppendStatus.CONFLICT, event_id, fingerprint, "EVENT_ID_CONTENT_CONFLICT")
            return AuditAppendReceipt(AuditAppendStatus.UNKNOWN, event_id, fingerprint, "COMMIT_OUTCOME_UNKNOWN")

    def list_audit_events(self, *, correlation_id=None, resource_type=None, resource_id=None):
        return self.audit_store.list_audit_events(
            correlation_id=correlation_id, resource_type=resource_type, resource_id=resource_id,
        )

    def add_legal_entity(self, record) -> None:
        self.governance_store.add_legal_entity(record)

    def add_reporting_relationship(self, record) -> None:
        self.governance_store.add_reporting_relationship(record)

    def add_authority_rule(self, rule) -> None:
        self.governance_store.add_authority_rule(rule)

    def update_authority_rule(self, rule) -> None:
        self.governance_store.update_authority_rule(rule)

    def add_approval_request(self, request) -> None:
        self.governance_store.add_approval_request(request)

    def update_approval_request(self, request) -> None:
        self.governance_store.update_approval_request(request)

    def get_approval_verification_snapshot(
        self, request_id: str, *, action: str, scope_key: str, owner_id: str,
    ):
        return self.governance_store.get_approval_verification_snapshot(
            request_id, action=action, scope_key=scope_key, owner_id=owner_id,
        )


    def add_evidence_record(self, record) -> None:
        self.evidence_governance_store.add_evidence_record(record)

    def get_evidence_record(self, evidence_id: str):
        return self.evidence_governance_store.get_evidence_record(evidence_id)

    def update_evidence_record(self, record) -> None:
        self.evidence_governance_store.update_evidence_record(record)

    def add_decision(self, record) -> None:
        self.evidence_governance_store.add_decision(record)

    def get_decision(self, decision_id: str):
        return self.evidence_governance_store.get_decision(decision_id)

    def update_decision(self, record) -> None:
        self.evidence_governance_store.update_decision(record)

    def add_policy(self, record) -> None:
        self.evidence_governance_store.add_policy(record)

    def get_policy(self, policy_id: str):
        return self.evidence_governance_store.get_policy(policy_id)

    def update_policy(self, record) -> None:
        self.evidence_governance_store.update_policy(record)

    def list_owner_employee_ids(self, owner_identity_id: str) -> frozenset[str]:
        rows = self._connection.execute(
            "SELECT employee_id FROM principal_identities WHERE identity_id=%s ORDER BY employee_id",
            (owner_identity_id,),
        ).fetchall()
        return frozenset(row[0] for row in rows)


    def update_permission_definition(self, definition: PermissionDefinition) -> None:
        if not isinstance(definition, PermissionDefinition):
            raise TypeError("definition must be a PermissionDefinition")
        status = definition.status.value if isinstance(definition.status, PermissionStatus) else str(definition.status)
        self._execute_update(
            """UPDATE permission_catalog
               SET description=%s,owner_reserved=%s,status=%s,approved_by=%s
               WHERE permission_id=%s""",
            (definition.description,definition.owner_reserved,status,
             definition.approved_by,definition.permission_id),
            definition.permission_id,
        )

    def add_provider_usage_overrun_approval(self, artifact) -> None:
        self.provider_usage_overrun_store.add(artifact)

    def get_provider_usage_overrun_approval(self, artifact_id: str):
        return self.provider_usage_overrun_store.get(artifact_id)

    def update_provider_usage_overrun_approval(self, artifact) -> None:
        self.provider_usage_overrun_store.update(artifact)


    def get_legal_entity(self, legal_entity_id: str) -> LegalEntity | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT legal_entity_id,company_id,registered_name,jurisdiction,registration_evidence_ref
                   FROM legal_entities WHERE legal_entity_id=%s""",
                (legal_entity_id,),
            ).fetchone()
        return LegalEntity(*row) if row is not None else None

    def get_department(self, department_id: str) -> Department | None:
        with self._read_transaction():
            row = self._connection.execute(
                "SELECT department_id,name FROM departments WHERE department_id=%s",
                (department_id,),
            ).fetchone()
        return Department(*row) if row is not None else None

    def get_role(self, role_id: str) -> JobRole | None:
        with self._read_transaction():
            row = self._connection.execute(
                "SELECT role_id,title,department_id FROM job_roles WHERE role_id=%s",
                (role_id,),
            ).fetchone()
        return JobRole(*row) if row is not None else None

    def get_assignment(self, assignment_id: str) -> Assignment | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT assignment_id,employee_id,role_id,group_id,company_id,business_id,status
                   FROM assignments WHERE assignment_id=%s""",
                (assignment_id,),
            ).fetchone()
        if row is None:
            return None
        return Assignment(
            row[0],row[1],row[2],Scope(row[3],row[4],row[5]),AssignmentStatus(row[6]),
        )

    def get_identity(self, identity_id: str) -> PrincipalIdentity | None:
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT identity_id,employee_id,principal_type,status
                   FROM principal_identities WHERE identity_id=%s""",
                (identity_id,),
            ).fetchone()
        if row is None:
            return None
        return PrincipalIdentity(row[0],row[1],row[2],IdentityStatus(row[3]))

    def list_identities(self, *, employee_id: str | None = None) -> tuple[PrincipalIdentity, ...]:
        query = """SELECT identity_id,employee_id,principal_type,status
                   FROM principal_identities"""
        params: tuple = ()
        if employee_id is not None:
            query += " WHERE employee_id=%s"
            params = (employee_id,)
        query += " ORDER BY identity_id"
        with self._read_transaction():
            rows = self._connection.execute(query,params).fetchall()
        return tuple(
            PrincipalIdentity(row[0],row[1],row[2],IdentityStatus(row[3])) for row in rows
        )


    def get_approval_request(self, request_id: str):
        return self.governance_store.get_approval_request(request_id)

    def list_evidence_records(self, *, resource_type=None, resource_id=None):
        return self.evidence_governance_store.list_evidence_records(
            resource_type=resource_type, resource_id=resource_id,
        )


    def get_authority_rule(self, rule_id: str):
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT rule_id,action,scope_key,approver_type,independent_review_required,status,approved_by
                   FROM approval_authority_rules WHERE rule_id=%s""",
                (rule_id,),
            ).fetchone()
        if row is None:
            return None
        from .models import AuthorityRuleStatus
        from .models import ApprovalAuthorityRule
        return ApprovalAuthorityRule(
            row[0],row[1],row[2],row[3],bool(row[4]),AuthorityRuleStatus(row[5]),row[6],
        )

    def list_authority_rules(
        self, *, action: str | None = None, scope_key: str | None = None,
    ):
        clauses = []
        values = []
        if action is not None:
            clauses.append("action=%s")
            values.append(action)
        if scope_key is not None:
            clauses.append("scope_key=%s")
            values.append(scope_key)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT rule_id,action,scope_key,approver_type,independent_review_required,status,approved_by
                   FROM approval_authority_rules""" + where + " ORDER BY rule_id",
                tuple(values),
            ).fetchall()
        from .models import AuthorityRuleStatus, ApprovalAuthorityRule
        return tuple(ApprovalAuthorityRule(
            row[0],row[1],row[2],row[3],bool(row[4]),AuthorityRuleStatus(row[5]),row[6],
        ) for row in rows)

    def get_role_permission(self, mapping_id: str):
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT mapping_id,role_id,permission,group_id,company_id,business_id,approved_by,active
                   FROM role_permission_grants WHERE mapping_id=%s""",
                (mapping_id,),
            ).fetchone()
        if row is None:
            return None
        return RolePermissionGrant(
            row[0],row[1],row[2],Scope(row[3],row[4],row[5]),row[6],bool(row[7]),
        )

    def list_assignments(
        self, *, employee_id: str | None = None, role_id: str | None = None,
    ) -> tuple[Assignment, ...]:
        clauses = []
        values = []
        if employee_id is not None:
            clauses.append("employee_id=%s")
            values.append(employee_id)
        if role_id is not None:
            clauses.append("role_id=%s")
            values.append(role_id)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT assignment_id,employee_id,role_id,group_id,company_id,business_id,status
                   FROM assignments""" + where + " ORDER BY assignment_id",
                tuple(values),
            ).fetchall()
        return tuple(Assignment(
            row[0],row[1],row[2],Scope(row[3],row[4],row[5]),AssignmentStatus(row[6]),
        ) for row in rows)

    def get_permission_grant(self, grant_id: str):
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT grant_id,subject_id,permission,business_id,approved_by,active
                   FROM permission_grants WHERE grant_id=%s""", (grant_id,),
            ).fetchone()
        return None if row is None else PermissionGrant(
            row[0],row[1],row[2],row[3],row[4],bool(row[5]),
        )

    def list_permission_grants(
        self, *, subject_id: str | None = None, permission: str | None = None,
        business_id: str | None = None,
    ) -> tuple[PermissionGrant, ...]:
        clauses = []
        values = []
        for column, value in (("subject_id",subject_id),("permission",permission),("business_id",business_id)):
            if value is not None:
                clauses.append(f"{column}=%s")
                values.append(value)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT grant_id,subject_id,permission,business_id,approved_by,active
                   FROM permission_grants""" + where + " ORDER BY grant_id",
                tuple(values),
            ).fetchall()
        return tuple(PermissionGrant(
            row[0],row[1],row[2],row[3],row[4],bool(row[5]),
        ) for row in rows)

    def list_approvals(self, *, scope_key: str | None = None) -> tuple[ApprovalRecord, ...]:
        clauses = []
        values = []
        if scope_key is not None:
            clauses.append("scope_key=%s")
            values.append(scope_key)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT approval_id,action,scope_key,approver_id,approved,preparer_id,reviewer_id
                   FROM approvals""" + where + """
                   UNION ALL
                   SELECT approval_id,action,scope_key,approver_id,approved,preparer_id,reviewer_id
                   FROM scoped_approvals""" + where + """
                   ORDER BY approval_id""",
                tuple(values + values),
            ).fetchall()
        return tuple(ApprovalRecord(
            row[0],row[1],row[2],row[3],bool(row[4]),row[5],row[6],
        ) for row in rows)

    def get_evidence_record_by_ref(self, evidence_ref: str):
        with self._read_transaction():
            row = self._connection.execute(
                """SELECT evidence_id,evidence_ref,resource_type,resource_id,filename,
                          declared_media_type,size_bytes,sha256,storage_key,uploaded_by,
                          status,created_at,verified_at,verification_note
                   FROM evidence_records WHERE evidence_ref=%s""",
                (evidence_ref,),
            ).fetchone()
        if row is None:
            return None
        from .models import EvidenceStatus
        from .models import EvidenceRecord
        return EvidenceRecord(
            row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],
            row[8],row[9],EvidenceStatus(row[10]),row[11],row[12],row[13],
        )

    def get_provider_usage_overrun_approval_by_request(self, request_id: str):
        row = self._connection.execute(
            """SELECT payload_json FROM provider_usage_overrun_approvals
               WHERE approval_request_id=%s""",
            (request_id,),
        ).fetchone()
        return None if row is None else self.provider_usage_overrun_store._decode(row[0])


    def list_scoped_grants(
        self, *, subject_id: str | None = None, permission: str | None = None,
    ) -> tuple[ScopedPermissionGrant, ...]:
        clauses = []
        values = []
        if subject_id is not None:
            clauses.append("subject_id=%s")
            values.append(subject_id)
        if permission is not None:
            clauses.append("permission=%s")
            values.append(permission)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT grant_id,subject_id,permission,group_id,company_id,business_id,approved_by,active
                   FROM scoped_permission_grants""" + where + " ORDER BY grant_id",
                tuple(values),
            ).fetchall()
        return tuple(ScopedPermissionGrant(
            row[0],row[1],row[2],Scope(row[3],row[4],row[5]),row[6],bool(row[7]),
        ) for row in rows)

    def list_role_permissions(
        self, *, role_id: str | None = None, permission: str | None = None,
    ) -> tuple[RolePermissionGrant, ...]:
        clauses = []
        values = []
        if role_id is not None:
            clauses.append("role_id=%s")
            values.append(role_id)
        if permission is not None:
            clauses.append("permission=%s")
            values.append(permission)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT mapping_id,role_id,permission,group_id,company_id,business_id,approved_by,active
                   FROM role_permission_grants""" + where + " ORDER BY mapping_id",
                tuple(values),
            ).fetchall()
        return tuple(RolePermissionGrant(
            row[0],row[1],row[2],Scope(row[3],row[4],row[5]),row[6],bool(row[7]),
        ) for row in rows)


    def list_companies(self, group_id: str) -> tuple[Company, ...]:
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT company_id,group_id,name,operating_status
                   FROM companies WHERE group_id=%s ORDER BY company_id""",
                (group_id,),
            ).fetchall()
        return tuple(Company(*row) for row in rows)

    def list_businesses(
        self, *, group_id: str | None = None, company_id: str | None = None,
    ) -> tuple[Business, ...]:
        clauses = []
        values = []
        if group_id is not None:
            clauses.append("group_id=%s")
            values.append(group_id)
        if company_id is not None:
            clauses.append("company_id=%s")
            values.append(company_id)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self._read_transaction():
            rows = self._connection.execute(
                """SELECT business_id,group_id,company_id,name,operating_status
                   FROM businesses""" + where + " ORDER BY business_id",
                tuple(values),
            ).fetchall()
        return tuple(Business(*row) for row in rows)


    def list_roles(self, *, title: str | None = None) -> tuple[JobRole, ...]:
        query = "SELECT role_id,title,department_id FROM job_roles"
        params: tuple = ()
        if title is not None:
            query += " WHERE lower(title)=lower(%s)"
            params = (title,)
        query += " ORDER BY role_id"
        with self._read_transaction():
            rows = self._connection.execute(query,params).fetchall()
        return tuple(JobRole(*row) for row in rows)
