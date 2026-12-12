"""PostgreSQL Foundation legal-entity, reporting and approval-governance store."""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Iterator

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus,
    LegalEntity, PermissionDefinition, PermissionStatus, ReportingRelationship,
)
from .repository import (
    ApprovalRecord, ApprovalRequest, ApprovalVerificationSnapshot,
)


def _governance_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    statements = (
        """CREATE TABLE IF NOT EXISTS legal_entities (
            legal_entity_id TEXT PRIMARY KEY, company_id TEXT NOT NULL,
            registered_name TEXT NOT NULL, jurisdiction TEXT NOT NULL,
            registration_evidence_ref TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        )""",
        """CREATE TABLE IF NOT EXISTS reporting_relationships (
            relationship_id TEXT PRIMARY KEY,
            manager_employee_id TEXT NOT NULL,
            report_employee_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            relationship_type TEXT NOT NULL,
            active BOOLEAN NOT NULL,
            CHECK(manager_employee_id <> report_employee_id),
            FOREIGN KEY(manager_employee_id) REFERENCES employees(employee_id),
            FOREIGN KEY(report_employee_id) REFERENCES employees(employee_id),
            FOREIGN KEY(group_id) REFERENCES groups(group_id)
        )""",
        """CREATE TABLE IF NOT EXISTS approval_authority_rules (
            rule_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
            approver_type TEXT NOT NULL, independent_review_required BOOLEAN NOT NULL,
            status TEXT NOT NULL, approved_by TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS approval_requests (
            request_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
            business_id TEXT NOT NULL, requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
            status TEXT NOT NULL, reviewer_id TEXT, reviewer_outcome TEXT, approver_id TEXT,
            decision_reason TEXT NOT NULL, evidence_refs TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(business_id) REFERENCES businesses(business_id)
        )""",
        """CREATE TABLE IF NOT EXISTS scoped_approval_requests (
            request_id TEXT PRIMARY KEY, action TEXT NOT NULL, scope_key TEXT NOT NULL,
            group_id TEXT NOT NULL, company_id TEXT, requester_id TEXT NOT NULL,
            preparer_id TEXT NOT NULL, status TEXT NOT NULL, reviewer_id TEXT,
            reviewer_outcome TEXT, approver_id TEXT, decision_reason TEXT NOT NULL,
            evidence_refs TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            FOREIGN KEY(group_id) REFERENCES groups(group_id),
            FOREIGN KEY(company_id,group_id) REFERENCES companies(company_id,group_id)
        )""",
    )
    verification = (
        """SELECT COUNT(*)=5
            AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='legal_entity_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='company_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='registered_name' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='jurisdiction' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=5 AND column_name='registration_evidence_ref' AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='legal_entities'""",
        """SELECT COUNT(*)=2
            AND COUNT(*) FILTER (WHERE contype='p')=1
            AND COUNT(*) FILTER (WHERE contype='f')=1
           FROM pg_constraint WHERE conrelid=to_regclass('legal_entities')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('legal_entities')""",
        """SELECT COUNT(*)=6
            AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='relationship_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='manager_employee_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='report_employee_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='group_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=5 AND column_name='relationship_type' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=6 AND column_name='active' AND data_type='boolean' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='reporting_relationships'""",
        """SELECT COUNT(*)=5
            AND COUNT(*) FILTER (WHERE contype='p')=1
            AND COUNT(*) FILTER (WHERE contype='c')=1
            AND COUNT(*) FILTER (WHERE contype='f')=3
           FROM pg_constraint WHERE conrelid=to_regclass('reporting_relationships')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('reporting_relationships')""",
        """SELECT COUNT(*)=7
            AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='rule_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='action' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='scope_key' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='approver_type' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=5 AND column_name='independent_review_required' AND data_type='boolean' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=6 AND column_name='status' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=7 AND column_name='approved_by' AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='approval_authority_rules'""",
        """SELECT COUNT(*)=1 AND COUNT(*) FILTER (WHERE contype='p')=1
           FROM pg_constraint WHERE conrelid=to_regclass('approval_authority_rules')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('approval_authority_rules')""",
        """SELECT COUNT(*)=14
            AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='request_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='action' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='scope_key' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='business_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=5 AND column_name='requester_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=6 AND column_name='preparer_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=7 AND column_name='status' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=8 AND column_name='reviewer_id' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=9 AND column_name='reviewer_outcome' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=10 AND column_name='approver_id' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=11 AND column_name='decision_reason' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=12 AND column_name='evidence_refs' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=13 AND column_name='created_at' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=14 AND column_name='updated_at' AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='approval_requests'""",
        """SELECT COUNT(*)=2 AND COUNT(*) FILTER (WHERE contype='p')=1 AND COUNT(*) FILTER (WHERE contype='f')=1
           FROM pg_constraint WHERE conrelid=to_regclass('approval_requests')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('approval_requests')""",
        """SELECT COUNT(*)=15
            AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='request_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='action' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='scope_key' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='group_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=5 AND column_name='company_id' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=6 AND column_name='requester_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=7 AND column_name='preparer_id' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=8 AND column_name='status' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=9 AND column_name='reviewer_id' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=10 AND column_name='reviewer_outcome' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=11 AND column_name='approver_id' AND data_type='text' AND is_nullable='YES')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=12 AND column_name='decision_reason' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=13 AND column_name='evidence_refs' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=14 AND column_name='created_at' AND data_type='text' AND is_nullable='NO')=1
            AND COUNT(*) FILTER (WHERE ordinal_position=15 AND column_name='updated_at' AND data_type='text' AND is_nullable='NO')=1
           FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='scoped_approval_requests'""",
        """SELECT COUNT(*)=3 AND COUNT(*) FILTER (WHERE contype='p')=1 AND COUNT(*) FILTER (WHERE contype='f')=2
           FROM pg_constraint WHERE conrelid=to_regclass('scoped_approval_requests')""",
        """SELECT COUNT(*)=1 FROM pg_index WHERE indrelid=to_regclass('scoped_approval_requests')""",
        """SELECT NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid IN (
                to_regclass('legal_entities'), to_regclass('reporting_relationships'),
                to_regclass('approval_authority_rules'), to_regclass('approval_requests'),
                to_regclass('scoped_approval_requests')
            ) AND NOT tgisinternal
        )""",
    )
    return (
        SchemaMigration(
            version=1,
            name="baseline_foundation_legal_reporting_and_approval_records",
            statements=statements,
            verification_queries=verification,
        ),
    )


class PostgreSQLFoundationGovernanceStore:
    """Caller-managed legal-entity, reporting and approval-governance persistence."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

        runner = PostgresSchemaMigrationRunner(connection)
        migrations = _governance_migrations()
        if connection.info.transaction_status == 0:
            runner.apply("group_foundation.governance_records", migrations)
        else:
            runner.verify("group_foundation.governance_records", migrations)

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

    def _insert(self, sql: str, values: tuple, identifier: str) -> None:
        try:
            self._connection.execute(sql, values)
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "23505":
                raise DuplicateRecordError(f"Foundation record already exists: {identifier}") from exc
            if state == "23503":
                raise RecordNotFoundError(f"Foundation parent/scope record is missing: {identifier}") from exc
            if state in {"23502", "23514"}:
                raise InvalidRecordError(f"Invalid Foundation record: {identifier}") from exc
            raise

    def add_legal_entity(self, record: LegalEntity) -> None:
        if not isinstance(record, LegalEntity):
            raise TypeError("record must be a LegalEntity")
        self._insert(
            """INSERT INTO legal_entities
               (legal_entity_id,company_id,registered_name,jurisdiction,registration_evidence_ref)
               VALUES (%s,%s,%s,%s,%s)""",
            (record.legal_entity_id, record.company_id, record.registered_name,
             record.jurisdiction, record.registration_evidence_ref),
            record.legal_entity_id,
        )

    def add_reporting_relationship(self, record: ReportingRelationship) -> None:
        if not isinstance(record, ReportingRelationship):
            raise TypeError("record must be a ReportingRelationship")
        self._insert(
            """INSERT INTO reporting_relationships
               (relationship_id,manager_employee_id,report_employee_id,group_id,relationship_type,active)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (record.relationship_id, record.manager_employee_id, record.report_employee_id,
             record.group_id, record.relationship_type, record.active),
            record.relationship_id,
        )

    def add_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        if not isinstance(rule, ApprovalAuthorityRule):
            raise TypeError("rule must be an ApprovalAuthorityRule")
        self._insert(
            """INSERT INTO approval_authority_rules
               (rule_id,action,scope_key,approver_type,independent_review_required,status,approved_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (rule.rule_id, rule.action, rule.scope_key, rule.approver_type,
             rule.independent_review_required, rule.status.value, rule.approved_by),
            rule.rule_id,
        )

    def update_authority_rule(self, rule: ApprovalAuthorityRule) -> None:
        cursor = self._connection.execute(
            """UPDATE approval_authority_rules
               SET action=%s,scope_key=%s,approver_type=%s,independent_review_required=%s,
                   status=%s,approved_by=%s WHERE rule_id=%s""",
            (rule.action, rule.scope_key, rule.approver_type,
             rule.independent_review_required, rule.status.value, rule.approved_by, rule.rule_id),
        )
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Authority rule not found: {rule.rule_id}")

    def add_approval_request(self, request: ApprovalRequest) -> None:
        if not isinstance(request, ApprovalRequest):
            raise TypeError("request must be an ApprovalRequest")
        evidence_refs = "\n".join(request.evidence_refs)
        if request.scope_key.startswith("business:"):
            business_id = request.scope_key.removeprefix("business:")
            self._insert(
                """INSERT INTO approval_requests
                   (request_id,action,scope_key,business_id,requester_id,preparer_id,status,
                    reviewer_id,reviewer_outcome,approver_id,decision_reason,evidence_refs,created_at,updated_at)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (request.request_id, request.action, request.scope_key, business_id,
                 request.requester_id, request.preparer_id, request.status.value,
                 request.reviewer_id, request.reviewer_outcome, request.approver_id,
                 request.decision_reason, evidence_refs, request.created_at, request.updated_at),
                request.request_id,
            )
            return
        if request.scope_key.startswith("group:"):
            group_id = request.scope_key.removeprefix("group:")
            company_id = None
        elif request.scope_key.startswith("company:"):
            company_id = request.scope_key.removeprefix("company:")
            row = self._connection.execute(
                "SELECT group_id FROM companies WHERE company_id=%s FOR KEY SHARE",
                (company_id,),
            ).fetchone()
            if row is None:
                raise RecordNotFoundError("Approval request Company scope does not exist")
            group_id = row[0]
        else:
            raise InvalidRecordError("Unsupported scoped approval request key")
        self._insert(
            """INSERT INTO scoped_approval_requests
               (request_id,action,scope_key,group_id,company_id,requester_id,preparer_id,status,
                reviewer_id,reviewer_outcome,approver_id,decision_reason,evidence_refs,created_at,updated_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (request.request_id, request.action, request.scope_key, group_id, company_id,
             request.requester_id, request.preparer_id, request.status.value,
             request.reviewer_id, request.reviewer_outcome, request.approver_id,
             request.decision_reason, evidence_refs, request.created_at, request.updated_at),
            request.request_id,
        )

    def update_approval_request(self, request: ApprovalRequest) -> None:
        table = "approval_requests" if request.scope_key.startswith("business:") else "scoped_approval_requests"
        cursor = self._connection.execute(
            f"""UPDATE {table} SET status=%s,reviewer_id=%s,reviewer_outcome=%s,
                approver_id=%s,decision_reason=%s,evidence_refs=%s,updated_at=%s
                WHERE request_id=%s""",
            (request.status.value, request.reviewer_id, request.reviewer_outcome,
             request.approver_id, request.decision_reason, "\n".join(request.evidence_refs),
             request.updated_at, request.request_id),
        )
        if cursor.rowcount != 1:
            raise RecordNotFoundError(f"Approval request not found: {request.request_id}")

    def get_approval_verification_snapshot(
        self, request_id: str, *, action: str, scope_key: str, owner_id: str,
    ) -> ApprovalVerificationSnapshot:
        query = """
            WITH p AS (
                SELECT %s::text AS request_id, %s::text AS action,
                       %s::text AS scope_key, %s::text AS owner_id
            )
            SELECT
                (
                    SELECT jsonb_build_object(
                        'request_id', r.request_id, 'action', r.action, 'scope_key', r.scope_key,
                        'requester_id', r.requester_id, 'preparer_id', r.preparer_id,
                        'status', r.status, 'reviewer_id', r.reviewer_id,
                        'reviewer_outcome', r.reviewer_outcome, 'approver_id', r.approver_id,
                        'decision_reason', r.decision_reason, 'evidence_refs', r.evidence_refs,
                        'created_at', r.created_at, 'updated_at', r.updated_at
                    )::text
                    FROM (
                        SELECT request_id,action,scope_key,requester_id,preparer_id,status,
                               reviewer_id,reviewer_outcome,approver_id,decision_reason,
                               evidence_refs,created_at,updated_at
                        FROM approval_requests WHERE request_id=(SELECT request_id FROM p)
                        UNION ALL
                        SELECT request_id,action,scope_key,requester_id,preparer_id,status,
                               reviewer_id,reviewer_outcome,approver_id,decision_reason,
                               evidence_refs,created_at,updated_at
                        FROM scoped_approval_requests WHERE request_id=(SELECT request_id FROM p)
                    ) r
                ) AS request_json,
                (
                    SELECT jsonb_build_object(
                        'approval_id', a.approval_id, 'action', a.action, 'scope_key', a.scope_key,
                        'approver_id', a.approver_id, 'approved', a.approved,
                        'preparer_id', a.preparer_id, 'reviewer_id', a.reviewer_id
                    )::text
                    FROM (
                        SELECT approval_id,action,scope_key,approver_id,approved,preparer_id,reviewer_id
                        FROM approvals WHERE approval_id='approval:'||(SELECT request_id FROM p)
                        UNION ALL
                        SELECT approval_id,action,scope_key,approver_id,approved,preparer_id,reviewer_id
                        FROM scoped_approvals WHERE approval_id='approval:'||(SELECT request_id FROM p)
                    ) a
                ) AS approval_json,
                (
                    SELECT jsonb_build_object(
                        'permission_id', c.permission_id, 'description', c.description,
                        'owner_reserved', c.owner_reserved, 'status', c.status,
                        'approved_by', c.approved_by
                    )::text
                    FROM permission_catalog c,p WHERE c.permission_id=p.action
                ) AS permission_json,
                COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'rule_id', r.rule_id, 'action', r.action, 'scope_key', r.scope_key,
                        'approver_type', r.approver_type,
                        'independent_review_required', r.independent_review_required,
                        'status', r.status, 'approved_by', r.approved_by
                    ) ORDER BY r.rule_id)
                    FROM approval_authority_rules r,p
                    WHERE r.action=p.action AND r.scope_key=p.scope_key
                ), '[]'::jsonb)::text AS authority_rules_json,
                COALESCE((
                    SELECT jsonb_agg(i.employee_id ORDER BY i.employee_id)
                    FROM principal_identities i,p WHERE i.identity_id=p.owner_id
                ), '[]'::jsonb)::text AS owner_employee_ids_json
        """
        params = (request_id, action, scope_key, owner_id)
        with self._read_transaction():
            row = self._connection.execute(query, params).fetchone()

        request_data = json.loads(row[0]) if row[0] is not None else None
        request = None if request_data is None else ApprovalRequest(
            request_id=request_data["request_id"], action=request_data["action"],
            scope_key=request_data["scope_key"], requester_id=request_data["requester_id"],
            preparer_id=request_data["preparer_id"], status=ApprovalRequestStatus(request_data["status"]),
            reviewer_id=request_data["reviewer_id"], reviewer_outcome=request_data["reviewer_outcome"],
            approver_id=request_data["approver_id"], decision_reason=request_data["decision_reason"],
            evidence_refs=tuple(item for item in request_data["evidence_refs"].split("\n") if item),
            created_at=request_data["created_at"], updated_at=request_data["updated_at"],
        )
        approval_data = json.loads(row[1]) if row[1] is not None else None
        approval = None if approval_data is None else ApprovalRecord(
            approval_id=approval_data["approval_id"], action=approval_data["action"],
            scope_key=approval_data["scope_key"], approver_id=approval_data["approver_id"],
            approved=bool(approval_data["approved"]), preparer_id=approval_data["preparer_id"],
            reviewer_id=approval_data["reviewer_id"],
        )
        permission_data = json.loads(row[2]) if row[2] is not None else None
        permission = None if permission_data is None else PermissionDefinition(
            permission_id=permission_data["permission_id"], description=permission_data["description"],
            owner_reserved=bool(permission_data["owner_reserved"]),
            status=PermissionStatus(permission_data["status"]), approved_by=permission_data["approved_by"],
        )
        rules = tuple(
            ApprovalAuthorityRule(
                rule_id=item["rule_id"], action=item["action"], scope_key=item["scope_key"],
                approver_type=item["approver_type"],
                independent_review_required=bool(item["independent_review_required"]),
                status=AuthorityRuleStatus(item["status"]), approved_by=item["approved_by"],
            )
            for item in json.loads(row[3])
        )
        owner_employee_ids = frozenset(json.loads(row[4]))
        return ApprovalVerificationSnapshot(
            request=request, approval=approval, permission=permission,
            authority_rules=rules, owner_employee_ids=owner_employee_ids,
        )


    def get_approval_request(self, request_id: str) -> ApprovalRequest | None:
        row = self._connection.execute(
            """SELECT request_id,action,scope_key,requester_id,preparer_id,status,
                      reviewer_id,reviewer_outcome,approver_id,decision_reason,evidence_refs,
                      created_at,updated_at
               FROM approval_requests WHERE request_id=%s
               UNION ALL
               SELECT request_id,action,scope_key,requester_id,preparer_id,status,
                      reviewer_id,reviewer_outcome,approver_id,decision_reason,evidence_refs,
                      created_at,updated_at
               FROM scoped_approval_requests WHERE request_id=%s
               LIMIT 1""",
            (request_id,request_id),
        ).fetchone()
        if row is None:
            return None
        return ApprovalRequest(
            row[0],row[1],row[2],row[3],row[4],ApprovalRequestStatus(row[5]),
            reviewer_id=row[6],reviewer_outcome=row[7],approver_id=row[8],
            decision_reason=row[9],
            evidence_refs=tuple(item for item in row[10].split("\\n") if item),
            created_at=row[11],updated_at=row[12],
        )
