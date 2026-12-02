"""Governed inspection and bounded operator replay for SLA incident dead letters."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext

ALLOWED_EVENT_TYPE = "operations.sla.breach.confirmed"
ALLOWED_SCHEMA_VERSION = 1
MAX_OPERATOR_REPLAYS = 2


class DeadLetterGovernanceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class GovernedDeadLetter:
    event_id: str
    business_id: str
    attempts: int
    last_error: str | None
    created_at: str
    replay_count: int


class SQLiteDeadLetterGovernanceRepository:
    """Operator action ledger; shares the outbox transaction connection."""
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection is required")
        self.db = connection
        self.db.execute("""CREATE TABLE IF NOT EXISTS platform_dead_letter_operator_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL, business_id TEXT NOT NULL,
            actor_employee_id TEXT NOT NULL, action TEXT NOT NULL,
            reason TEXT NOT NULL, occurred_at TEXT NOT NULL,
            replay_count INTEGER NOT NULL)""")
        self.db.execute("""CREATE INDEX IF NOT EXISTS idx_dead_letter_actions_event
            ON platform_dead_letter_operator_actions(event_id, action_id)""")

    def replay_count(self, event_id: str) -> int:
        row = self.db.execute(
            "SELECT COUNT(*) FROM platform_dead_letter_operator_actions WHERE event_id=? AND action='REPLAY'",
            (event_id,),
        ).fetchone()
        return int(row[0])

    def record(self, *, event_id: str, business_id: str, actor_employee_id: str,
               reason: str, occurred_at: str, replay_count: int) -> None:
        self.db.execute(
            """INSERT INTO platform_dead_letter_operator_actions
            (event_id,business_id,actor_employee_id,action,reason,occurred_at,replay_count)
            VALUES (?,?,?,'REPLAY',?,?,?)""",
            (event_id, business_id, actor_employee_id, reason, occurred_at, replay_count),
        )


class SLAIncidentDeadLetterGovernanceService:
    PERMISSIONS = {
        "read": "operations.outbox.dead_letter.read",
        "replay": "operations.outbox.dead_letter.replay",
    }

    def __init__(self, *, connection: sqlite3.Connection, context_verifier,
                 authorizer, repository: SQLiteDeadLetterGovernanceRepository,
                 clock: Callable[[], str]):
        if repository.db is not connection:
            raise ValueError("Outbox and governance repository must share one connection")
        if context_verifier is None or authorizer is None:
            raise ValueError("Trusted identity and authorizer ports are mandatory")
        self.db = connection
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.repository = repository
        self.clock = clock

    def _trusted(self, context):
        if not isinstance(context, TrustedRequestContext):
            raise DeadLetterGovernanceError("Trusted request context is required")
        trusted = self.context_verifier.verify(context)
        if not isinstance(trusted, TrustedRequestContext):
            raise DeadLetterGovernanceError("Invalid trusted request context")
        return trusted

    def _authorize(self, trusted, action: str, scope: Scope):
        self.authorizer.require_scope(
            trusted.principal.employee_id, self.PERMISSIONS[action], scope
        )

    def list_dead_letters(self, context, *, scope: Scope, limit: int = 100):
        trusted = self._trusted(context)
        if not isinstance(scope, Scope) or not scope.business_id:
            raise DeadLetterGovernanceError("An exact Business scope is required")
        self._authorize(trusted, "read", scope)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("Dead-letter list limit must be between 1 and 100")
        rows = self.db.execute(
            """SELECT event_id,business_id,attempts,last_error,created_at,envelope_json
            FROM platform_event_outbox WHERE status='DEAD_LETTER' AND business_id=?
            ORDER BY created_at,event_id LIMIT ?""", (scope.business_id, limit)
        ).fetchall()
        result = []
        for row in rows:
            payload = json.loads(row["envelope_json"]).get("payload", {})
            if (payload.get("group_id"), payload.get("company_id")) != (scope.group_id, scope.company_id):
                continue
            result.append(GovernedDeadLetter(
                row["event_id"], row["business_id"], row["attempts"], row["last_error"],
                row["created_at"], self.repository.replay_count(row["event_id"])
            ))
        return tuple(result)

    def replay(self, context, event_id: str, *, scope: Scope, reason: str,
               correlation_id: str):
        trusted = self._trusted(context)
        if not isinstance(scope, Scope) or not scope.business_id:
            raise DeadLetterGovernanceError("An exact Business scope is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("A reason is required for operator replay")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError("A correlation ID is required")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("An event ID is required")
        self._authorize(trusted, "replay", scope)
        instant = datetime.fromisoformat(self.clock().replace("Z", "+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("Operator replay clock must be timezone-aware")
        if self.db.in_transaction:
            raise RuntimeError("Dead-letter replay owns its transaction")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                """SELECT envelope_json,status FROM platform_event_outbox
                WHERE event_id=? AND business_id=?""",
                (event_id, scope.business_id),
            ).fetchone()
            if row is None or row["status"] != "DEAD_LETTER":
                raise DeadLetterGovernanceError(
                    "Only a dead letter in the exact Business scope may be replayed"
                )
            envelope = json.loads(row["envelope_json"])
            payload = envelope.get("payload", {})
            if (
                envelope.get("event_type") != ALLOWED_EVENT_TYPE
                or envelope.get("schema_version") != ALLOWED_SCHEMA_VERSION
                or envelope.get("business_id") != scope.business_id
                or not isinstance(payload, dict)
                or payload.get("business_id") != scope.business_id
                or not isinstance(payload.get("evidence_refs"), list)
                or not payload["evidence_refs"]
                or any(not isinstance(ref, str) or not ref.strip() for ref in payload["evidence_refs"])
                or (payload.get("group_id"), payload.get("company_id")) != (scope.group_id, scope.company_id)
            ):
                raise DeadLetterGovernanceError(
                    "Only a valid, evidence-bearing SLA incident event in the exact scope may be replayed"
                )
            replay_count = self.repository.replay_count(event_id)
            if replay_count >= MAX_OPERATOR_REPLAYS:
                raise DeadLetterGovernanceError("Operator replay limit has been reached")
            cursor = self.db.execute(
                """UPDATE platform_event_outbox SET status='PENDING',attempts=0,
                available_at=?,last_error=NULL,claim_token=NULL,lease_expires_at=NULL
                WHERE event_id=? AND business_id=? AND status='DEAD_LETTER'""",
                (instant.astimezone(timezone.utc).isoformat(timespec="microseconds"),
                 event_id, scope.business_id),
            )
            if cursor.rowcount != 1:
                raise DeadLetterGovernanceError("Dead letter changed concurrently")
            self.repository.record(
                event_id=event_id, business_id=scope.business_id,
                actor_employee_id=trusted.principal.employee_id,
                reason=reason.strip(), occurred_at=instant.astimezone(timezone.utc).isoformat(),
                replay_count=replay_count + 1,
            )
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return GovernedDeadLetter(event_id, scope.business_id, 0, None,
                                  envelope.get("occurred_at", ""), replay_count + 1)
