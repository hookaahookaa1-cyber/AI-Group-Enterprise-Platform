"""SQLite development/reference persistence adapter.

This adapter is intentionally not a production database decision. It provides
durable local persistence and relational integrity for Phase 1 verification.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from .errors import DuplicateRecordError
from .models import Business, Company, Group, LegalEntity
from .repository import (
    ApprovalRecord, AuditEvent, InMemoryRegistryRepository, PermissionGrant,
)


class SQLiteRegistryRepository(InMemoryRegistryRepository):
    """Durable SQLite adapter with the same read model as the in-memory adapter."""

    def __init__(self, database_path: str | Path) -> None:
        super().__init__()
        self.database_path = str(database_path)
        self._connection = sqlite3.connect(
            self.database_path, isolation_level=None, check_same_thread=False
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()
        self._load_records()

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
            CREATE TABLE IF NOT EXISTS permission_grants (
                grant_id TEXT PRIMARY KEY,
                subject_id TEXT NOT NULL,
                permission TEXT NOT NULL,
                business_id TEXT NOT NULL,
                approved_by TEXT NOT NULL,
                active INTEGER NOT NULL,
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            );
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                scope_key TEXT NOT NULL,
                business_id TEXT NOT NULL,
                approver_id TEXT NOT NULL,
                approved INTEGER NOT NULL,
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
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
            """
        )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Group related writes atomically; nested calls join the outer transaction."""
        owns_transaction = not self._connection.in_transaction
        if owns_transaction:
            self._connection.execute("BEGIN IMMEDIATE")
        try:
            yield
            if owns_transaction:
                self._connection.execute("COMMIT")
        except Exception:
            if owns_transaction and self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
                self.groups.clear()
                self.companies.clear()
                self.businesses.clear()
                self.legal_entities.clear()
                self.grants.clear()
                self.approvals.clear()
                self.audit_events.clear()
                self._load_records()
            raise

    @staticmethod
    def _raise_integrity(error: sqlite3.IntegrityError, record_id: str) -> None:
        if "UNIQUE constraint failed" in str(error) or "PRIMARY KEY" in str(error):
            raise DuplicateRecordError(f"Record already exists: {record_id}") from error
        raise error

    def _load_records(self) -> None:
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
        for row in self._connection.execute("SELECT * FROM permission_grants"):
            item = PermissionGrant(row["grant_id"], row["subject_id"], row["permission"], row["business_id"], row["approved_by"], bool(row["active"]))
            self.grants[item.grant_id] = item
        for row in self._connection.execute("SELECT * FROM approvals"):
            item = ApprovalRecord(row["approval_id"], row["action"], row["scope_key"], row["approver_id"], bool(row["approved"]))
            self.approvals[item.approval_id] = item
        for row in self._connection.execute("SELECT * FROM audit_events ORDER BY rowid"):
            self.audit_events.append(AuditEvent(
                row["event_id"], row["actor_id"], row["action"], row["resource_type"],
                row["resource_id"], row["scope_key"], row["outcome"], row["reason"],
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

    def add_grant(self, grant: PermissionGrant) -> None:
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

    def add_approval(self, approval: ApprovalRecord) -> None:
        business_id = approval.scope_key.removeprefix("business:")
        try:
            self._connection.execute(
                "INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?)",
                (approval.approval_id, approval.action, approval.scope_key,
                 business_id, approval.approver_id, int(approval.approved)),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, approval.approval_id)
        super().add_approval(approval)

    def append_audit(self, event: AuditEvent) -> None:
        try:
            self._connection.execute(
                "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (event.event_id, event.actor_id, event.action, event.resource_type,
                 event.resource_id, event.scope_key, event.outcome, event.reason),
            )
        except sqlite3.IntegrityError as error:
            self._raise_integrity(error, event.event_id)
        super().append_audit(event)

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "SQLiteRegistryRepository":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
