"""PostgreSQL persistence for exact, Owner-governed provider usage-overrun artifacts."""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Iterator

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .usage_overrun_approval import (
    ProviderUsageOverrunApproval, UsageOverrunApprovalState, USAGE_OVERRUN_APPROVAL_ACTION,
)
from .models import ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus


def _overrun_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (SchemaMigration(
        version=1,
        name="baseline_provider_usage_overrun_approval_artifacts",
        statements=(
            """CREATE TABLE IF NOT EXISTS provider_usage_overrun_approvals (
                artifact_id TEXT PRIMARY KEY,
                approval_request_id TEXT NOT NULL UNIQUE,
                state TEXT NOT NULL CHECK(state IN ('pending','approved','revoked')),
                payload_json TEXT NOT NULL CHECK(jsonb_typeof(payload_json::jsonb)='object'),
                FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
            )""",
        ),
        verification_queries=(
            """SELECT COUNT(*)=4
                AND COUNT(*) FILTER (WHERE ordinal_position=1 AND column_name='artifact_id' AND data_type='text' AND is_nullable='NO')=1
                AND COUNT(*) FILTER (WHERE ordinal_position=2 AND column_name='approval_request_id' AND data_type='text' AND is_nullable='NO')=1
                AND COUNT(*) FILTER (WHERE ordinal_position=3 AND column_name='state' AND data_type='text' AND is_nullable='NO')=1
                AND COUNT(*) FILTER (WHERE ordinal_position=4 AND column_name='payload_json' AND data_type='text' AND is_nullable='NO')=1
               FROM information_schema.columns
               WHERE table_schema=current_schema() AND table_name='provider_usage_overrun_approvals'""",
            """SELECT COUNT(*)=5
                AND COUNT(*) FILTER (WHERE contype='p')=1
                AND COUNT(*) FILTER (WHERE contype='u')=1
                AND COUNT(*) FILTER (WHERE contype='c')=2
                AND COUNT(*) FILTER (WHERE contype='f')=1
               FROM pg_constraint WHERE conrelid=to_regclass('provider_usage_overrun_approvals')""",
            """SELECT COUNT(*)=2 FROM pg_index WHERE indrelid=to_regclass('provider_usage_overrun_approvals')""",
            """SELECT NOT EXISTS (
                SELECT 1 FROM pg_trigger
                WHERE tgrelid=to_regclass('provider_usage_overrun_approvals') AND NOT tgisinternal
            )""",
        ),
    ),)


class PostgreSQLProviderUsageOverrunApprovalStore:
    """Caller-owned exact-artifact store; all approval checks share the caller's connection."""

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "execute", None)) or not hasattr(connection, "info"):
            raise TypeError("a caller-managed psycopg connection is required")
        self._connection = connection
        from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
        runner = PostgresSchemaMigrationRunner(connection)
        migrations = _overrun_migrations()
        if connection.info.transaction_status == 0:
            runner.apply("group_foundation.provider_usage_overrun_approvals", migrations)
        else:
            runner.verify("group_foundation.provider_usage_overrun_approvals", migrations)

    @property
    def connection(self):
        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connection.transaction():
            yield

    @staticmethod
    def _payload(artifact: ProviderUsageOverrunApproval) -> str:
        values = {
            field: (getattr(artifact, field).value if field == "state" else getattr(artifact, field))
            for field in artifact.__dataclass_fields__
        }
        return json.dumps(values, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _decode(payload: str) -> ProviderUsageOverrunApproval:
        values = json.loads(payload)
        values["state"] = UsageOverrunApprovalState(values["state"])
        return ProviderUsageOverrunApproval(**values)

    def get(self, artifact_id: str) -> ProviderUsageOverrunApproval | None:
        row = self._connection.execute(
            "SELECT payload_json FROM provider_usage_overrun_approvals WHERE artifact_id=%s",
            (artifact_id,),
        ).fetchone()
        return None if row is None else self._decode(row[0])

    def _insert(self, artifact: ProviderUsageOverrunApproval) -> None:
        try:
            self._connection.execute(
                """INSERT INTO provider_usage_overrun_approvals
                   (artifact_id,approval_request_id,state,payload_json)
                   VALUES (%s,%s,%s,%s)""",
                (artifact.artifact_id, artifact.approval_request_id,
                 artifact.state.value, self._payload(artifact)),
            )
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "23505":
                raise DuplicateRecordError(f"Usage-overrun approval already exists: {artifact.artifact_id}") from exc
            if state == "23503":
                raise RecordNotFoundError("Bound approval request does not exist") from exc
            if state in {"23502", "23514", "22P02"}:
                raise InvalidRecordError(f"Invalid usage-overrun approval: {artifact.artifact_id}") from exc
            raise

    def add(self, artifact: ProviderUsageOverrunApproval) -> None:
        if not isinstance(artifact, ProviderUsageOverrunApproval):
            raise TypeError("artifact must be a ProviderUsageOverrunApproval")
        request = self._connection.execute(
            """SELECT action,scope_key,status FROM approval_requests
               WHERE request_id=%s FOR KEY SHARE""",
            (artifact.approval_request_id,),
        ).fetchone()
        if request is None:
            raise RecordNotFoundError("Bound approval request does not exist")
        if request[0] != USAGE_OVERRUN_APPROVAL_ACTION:
            raise InvalidRecordError("Artifact must bind the exact provider usage-overrun approval action")
        if ApprovalRequestStatus(request[2]) != ApprovalRequestStatus.DRAFT:
            raise InvalidRecordError("Usage-overrun artifact must be attached to a Draft approval request")
        if request[1] != f"business:{artifact.business_id}":
            raise InvalidRecordError("Usage-overrun artifact Business scope differs from approval request")
        business = self._connection.execute(
            "SELECT group_id,company_id FROM businesses WHERE business_id=%s FOR KEY SHARE",
            (artifact.business_id,),
        ).fetchone()
        if business is None:
            raise RecordNotFoundError("Usage-overrun artifact Business does not exist")
        if business[0] != artifact.group_id or business[1] != artifact.company_id:
            raise InvalidRecordError("Usage-overrun artifact Group/Company hierarchy does not match Business")
        if artifact.state != UsageOverrunApprovalState.PENDING:
            raise InvalidRecordError("New usage-overrun artifacts must start Pending")
        self._insert(artifact)

    def _validate_approval(self, artifact: ProviderUsageOverrunApproval) -> None:
        request = self._connection.execute(
            """SELECT action,scope_key,requester_id,preparer_id,status,reviewer_id,
                      reviewer_outcome,approver_id
               FROM approval_requests WHERE request_id=%s FOR KEY SHARE""",
            (artifact.approval_request_id,),
        ).fetchone()
        if request is None:
            raise InvalidRecordError("Bound approval request is missing")
        approval = self._connection.execute(
            """SELECT action,scope_key,approver_id,approved,preparer_id,reviewer_id
               FROM approvals WHERE approval_id=%s FOR KEY SHARE""",
            (f"approval:{artifact.approval_request_id}",),
        ).fetchone()
        permission = self._connection.execute(
            "SELECT status,owner_reserved FROM permission_catalog WHERE permission_id=%s FOR SHARE",
            (USAGE_OVERRUN_APPROVAL_ACTION,),
        ).fetchone()
        rule = self._connection.execute(
            """SELECT approver_type,independent_review_required,status
               FROM approval_authority_rules
               WHERE action=%s AND scope_key=%s AND status=%s
               ORDER BY rule_id LIMIT 1 FOR SHARE""",
            (USAGE_OVERRUN_APPROVAL_ACTION, f"business:{artifact.business_id}",
             AuthorityRuleStatus.ACTIVE.value),
        ).fetchone()
        if (
            request[0] != USAGE_OVERRUN_APPROVAL_ACTION
            or request[1] != f"business:{artifact.business_id}"
            or request[4] != ApprovalRequestStatus.APPROVED.value
            or not request[7]
            or request[6] != "approved"
            or not request[5]
            or request[5] in {request[2], request[3], request[7]}
            or approval is None
            or approval[0] != request[0]
            or approval[1] != request[1]
            or approval[2] != request[7]
            or not bool(approval[3])
            or approval[4] != request[3]
            or approval[5] != request[5]
            or permission is None
            or PermissionStatus(permission[0]) != PermissionStatus.ACTIVE
            or not bool(permission[1])
            or rule is None
            or rule[0] != "OWNER_ONLY"
            or not bool(rule[1])
        ):
            raise InvalidRecordError(
                "Artifact can only activate after a valid Foundation Owner approval"
            )

    def update(self, artifact: ProviderUsageOverrunApproval) -> None:
        if not isinstance(artifact, ProviderUsageOverrunApproval):
            raise TypeError("artifact must be a ProviderUsageOverrunApproval")
        row = self._connection.execute(
            """SELECT state,payload_json FROM provider_usage_overrun_approvals
               WHERE artifact_id=%s FOR UPDATE""",
            (artifact.artifact_id,),
        ).fetchone()
        if row is None:
            raise RecordNotFoundError(f"Usage-overrun approval not found: {artifact.artifact_id}")
        current = self._decode(row[1])
        immutable = tuple(
            field for field in current.__dataclass_fields__
            if field not in {"state", "revoked_at", "revocation_reason"}
        )
        if any(getattr(current, field) != getattr(artifact, field) for field in immutable):
            raise InvalidRecordError("Usage-overrun approval binding and financial terms are immutable")
        allowed = (
            current.state == UsageOverrunApprovalState.PENDING
            and artifact.state == UsageOverrunApprovalState.APPROVED
        ) or (
            current.state == UsageOverrunApprovalState.APPROVED
            and artifact.state == UsageOverrunApprovalState.REVOKED
        )
        if not allowed or row[0] != current.state.value:
            raise InvalidRecordError("Invalid usage-overrun approval state transition")
        if current.state == UsageOverrunApprovalState.PENDING:
            self._validate_approval(artifact)
        cursor = self._connection.execute(
            """UPDATE provider_usage_overrun_approvals
               SET state=%s,payload_json=%s
               WHERE artifact_id=%s AND state=%s AND payload_json=%s""",
            (artifact.state.value, self._payload(artifact), artifact.artifact_id,
             current.state.value, row[1]),
        )
        if cursor.rowcount != 1:
            raise InvalidRecordError("Concurrent usage-overrun approval transition was rejected")
