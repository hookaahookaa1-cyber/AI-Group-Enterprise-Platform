"""Internal, Business-scoped notification inbox and governed acknowledgement."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Callable


class NotificationStatus(StrEnum):
    NEW = "NEW"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class NotificationError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class InternalNotification:
    notification_id: str
    source_event_id: str
    business_id: str
    group_id: str
    company_id: str
    recipient_kind: str
    recipient_ref: str
    incident_id: str
    notification_type: str
    status: NotificationStatus
    created_at: str
    updated_at: str
    acknowledged_by: str | None
    resolved_by: str | None
    resolution_code: str | None
    version: int




class InternalNotificationInboxPort:
    """Repository contract shared by SQLite reference and PostgreSQL inbox stores."""
    def transaction(self): ...
    def create_incident_notification(self, **kwargs) -> InternalNotification: ...
    def get(self, notification_id: str, *, business_id: str) -> InternalNotification: ...
    def list_inbox(self, *, business_id: str, group_id: str, company_id: str,
                   recipient_kind: str, recipient_ref: str, limit: int = 100): ...
    def transition(self, notification_id: str, **kwargs) -> InternalNotification: ...


class SQLiteInternalNotificationInbox:
    """SQLite reference inbox. All writes can participate in a caller transaction."""
    def __init__(self, connection: sqlite3.Connection):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A shared SQLite connection is required")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS platform_internal_notifications (
            notification_id TEXT PRIMARY KEY,
            source_event_id TEXT NOT NULL,
            business_id TEXT NOT NULL,
            group_id TEXT NOT NULL,
            company_id TEXT NOT NULL,
            recipient_kind TEXT NOT NULL CHECK(recipient_kind IN ('ROLE_QUEUE','EMPLOYEE')),
            recipient_ref TEXT NOT NULL,
            incident_id TEXT NOT NULL,
            notification_type TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('NEW','ACKNOWLEDGED','RESOLVED')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            acknowledged_by TEXT,
            resolved_by TEXT,
            resolution_code TEXT,
            version INTEGER NOT NULL DEFAULT 1,
            UNIQUE(source_event_id, recipient_kind, recipient_ref)
        )""")
        self.db.execute("""CREATE INDEX IF NOT EXISTS idx_internal_notification_inbox
            ON platform_internal_notifications(business_id,recipient_kind,recipient_ref,status,created_at)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS platform_internal_notification_actions (
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            notification_id TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            actor_employee_id TEXT NOT NULL,
            action TEXT NOT NULL,
            reason_code TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            resulting_version INTEGER NOT NULL,
            request_digest TEXT,
            UNIQUE(notification_id,idempotency_key)
        )""")
        action_columns = {row[1] for row in self.db.execute(
            "PRAGMA table_info(platform_internal_notification_actions)"
        ).fetchall()}
        if "request_digest" not in action_columns:
            self.db.execute(
                "ALTER TABLE platform_internal_notification_actions ADD COLUMN request_digest TEXT"
            )

    @staticmethod
    def _from_row(row):
        return InternalNotification(
            row["notification_id"], row["source_event_id"], row["business_id"],
            row["group_id"], row["company_id"], row["recipient_kind"],
            row["recipient_ref"], row["incident_id"], row["notification_type"],
            NotificationStatus(row["status"]), row["created_at"], row["updated_at"],
            row["acknowledged_by"], row["resolved_by"], row["resolution_code"],
            row["version"],
        )

    def create_incident_notification(self, *, source_event_id: str, business_id: str,
            group_id: str, company_id: str, incident_id: str, created_at: str,
            recipient_role: str = "D01_OPERATIONS_REVIEW",
            notification_type: str = "SLA_INCIDENT_OPENED") -> InternalNotification:
        for name, value in (("source_event_id",source_event_id),("business_id",business_id),
                            ("group_id",group_id),("company_id",company_id),
                            ("incident_id",incident_id),("recipient_role",recipient_role)):
            if not isinstance(value,str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(notification_type, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", notification_type):
            raise ValueError("notification_type must be a bounded uppercase code")
        instant = datetime.fromisoformat(created_at.replace("Z","+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("Notification timestamp must be timezone-aware")
        identifier = "NTF-"+source_event_id
        self.db.execute("""INSERT OR IGNORE INTO platform_internal_notifications
            (notification_id,source_event_id,business_id,group_id,company_id,
             recipient_kind,recipient_ref,incident_id,notification_type,status,
             created_at,updated_at,version)
            VALUES (?,?,?,?,?,'ROLE_QUEUE',?,?,?,'NEW',?,?,1)""",
            (identifier,source_event_id,business_id,group_id,company_id,
             recipient_role,incident_id,notification_type,instant.astimezone(timezone.utc).isoformat(),
             instant.astimezone(timezone.utc).isoformat()))
        row=self.db.execute("SELECT * FROM platform_internal_notifications WHERE source_event_id=? AND recipient_kind='ROLE_QUEUE' AND recipient_ref=?",
            (source_event_id,recipient_role)).fetchone()
        return self._from_row(row)

    def get(self, notification_id: str, *, business_id: str) -> InternalNotification:
        row=self.db.execute("SELECT * FROM platform_internal_notifications WHERE notification_id=? AND business_id=?",
            (notification_id,business_id)).fetchone()
        if row is None: raise NotificationError("Notification not found in exact Business scope")
        return self._from_row(row)

    @contextmanager
    def transaction(self):
        if self.db.in_transaction:
            raise RuntimeError("Notification transaction cannot start inside an active transaction")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def list_inbox(self, *, business_id: str, group_id: str, company_id: str,
                   recipient_kind: str, recipient_ref: str, limit: int = 100):
        rows = self.db.execute(
            """SELECT * FROM platform_internal_notifications
               WHERE business_id=? AND group_id=? AND company_id=? AND recipient_kind=?
               AND recipient_ref=? ORDER BY created_at,notification_id LIMIT ?""",
            (business_id,group_id,company_id,recipient_kind,recipient_ref,limit),
        ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def transition(self, notification_id: str, *, business_id: str, group_id: str,
                   company_id: str, target: NotificationStatus, expected_version: int,
                   actor_employee_id: str, reason_code: str, idempotency_key: str,
                   request_digest: str, occurred_at: datetime) -> InternalNotification:
        if self.db.in_transaction:
            raise RuntimeError("Notification transition owns its transaction")
        if target not in {NotificationStatus.ACKNOWLEDGED, NotificationStatus.RESOLVED}:
            raise ValueError("Only acknowledgement or resolution is supported")
        instant = occurred_at.astimezone(timezone.utc).isoformat()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = self.get(notification_id, business_id=business_id)
            if (current.group_id,current.company_id) != (group_id,company_id):
                raise NotificationError("Notification scope mismatch")
            if current.recipient_kind == "EMPLOYEE" and current.recipient_ref != actor_employee_id:
                raise NotificationError("Actor is not an eligible recipient")
            prior = self.db.execute(
                """SELECT actor_employee_id,action,reason_code,resulting_version,request_digest
                   FROM platform_internal_notification_actions
                   WHERE notification_id=? AND idempotency_key=?""",
                (notification_id,idempotency_key),
            ).fetchone()
            if prior is not None:
                same_legacy_request = (
                    prior[4] is None and prior[0] == actor_employee_id
                    and prior[1] == target.value and prior[2] == reason_code
                    and prior[3] == expected_version + 1
                )
                if prior[4] != request_digest and not same_legacy_request:
                    raise NotificationError("Idempotency key was reused with a different request")
                result = self.get(notification_id,business_id=business_id)
                if result.version != prior[3]:
                    raise NotificationError("Idempotent result has since advanced")
                self.db.commit()
                return result
            if current.version != expected_version:
                raise NotificationError("Stale notification version")
            if target == NotificationStatus.ACKNOWLEDGED and current.status != NotificationStatus.NEW:
                raise NotificationError("Only NEW notifications can be acknowledged")
            if target == NotificationStatus.RESOLVED and current.status != NotificationStatus.ACKNOWLEDGED:
                raise NotificationError("Notification must be acknowledged before resolution")
            acknowledged = actor_employee_id if target == NotificationStatus.ACKNOWLEDGED else current.acknowledged_by
            resolved = actor_employee_id if target == NotificationStatus.RESOLVED else current.resolved_by
            resolution = reason_code if target == NotificationStatus.RESOLVED else current.resolution_code
            updated_version = current.version + 1
            cursor = self.db.execute(
                """UPDATE platform_internal_notifications SET status=?,updated_at=?,
                   acknowledged_by=?,resolved_by=?,resolution_code=?,version=?
                   WHERE notification_id=? AND version=?""",
                (target.value,instant,acknowledged,resolved,resolution,updated_version,notification_id,current.version),
            )
            if cursor.rowcount != 1:
                raise NotificationError("Stale notification version")
            self.db.execute(
                """INSERT INTO platform_internal_notification_actions
                   (notification_id,idempotency_key,actor_employee_id,action,reason_code,occurred_at,
                    resulting_version,request_digest) VALUES (?,?,?,?,?,?,?,?)""",
                (notification_id,idempotency_key,actor_employee_id,target.value,reason_code,
                 instant,updated_version,request_digest),
            )
            result = self.get(notification_id,business_id=business_id)
            self.db.commit()
            return result
        except Exception:
            self.db.rollback()
            raise


class FoundationRoleQueueMembershipAdapter:
    """Resolve notification queue membership from active Foundation assignments.

    Queue identifiers are mapped explicitly to Foundation role IDs. Unknown queues
    fail closed; this adapter does not create assignments or infer staffing.
    """

    def __init__(self, *, assignment_verifier, queue_role_ids: dict[str, str]):
        if assignment_verifier is None:
            raise ValueError("An active Foundation assignment verifier is required")
        if not isinstance(queue_role_ids, dict) or not queue_role_ids:
            raise ValueError("Explicit queue-to-role mappings are required")
        normalized = {}
        for queue, role_id in queue_role_ids.items():
            if not isinstance(queue, str) or not queue.strip():
                raise ValueError("Queue identifiers must be non-empty text")
            if not isinstance(role_id, str) or not role_id.strip():
                raise ValueError("Foundation role identifiers must be non-empty text")
            normalized[queue.strip()] = role_id.strip()
        self.assignment_verifier = assignment_verifier
        self.queue_role_ids = normalized

    def is_configured_queue(self, role_queue: str) -> bool:
        return isinstance(role_queue, str) and role_queue in self.queue_role_ids

    def is_member(self, employee_id: str, role_queue: str, scope) -> bool:
        if not isinstance(employee_id, str) or not employee_id.strip():
            return False
        if not isinstance(role_queue, str) or role_queue not in self.queue_role_ids:
            return False
        from group_foundation.models import Scope
        if not isinstance(scope, Scope) or not scope.business_id:
            return False
        role_id = self.queue_role_ids[role_queue]
        return bool(self.assignment_verifier.has_active_assignment(
            employee_id, scope=scope, allowed_role_ids=(role_id,),
        ))


class InternalNotificationService:
    PERMISSIONS={"read":"operations.notification.read",
                 "create":"operations.notification.create",
                 "acknowledge":"operations.notification.acknowledge",
                 "resolve":"operations.notification.resolve"}

    def __init__(self, *, inbox: SQLiteInternalNotificationInbox, context_verifier,
                 authorizer, role_membership_verifier, clock: Callable[[],str]):
        if any(x is None for x in (context_verifier,authorizer,role_membership_verifier)):
            raise ValueError("Trusted identity, authorization and role-membership ports are required")
        self.inbox=inbox; self.db=inbox.db; self.context_verifier=context_verifier
        self.authorizer=authorizer; self.role_membership_verifier=role_membership_verifier
        self.clock=clock

    def _trusted(self, context, scope, permission):
        from group_foundation.trusted_identity import TrustedRequestContext
        from group_foundation.models import Scope
        if (not isinstance(context,TrustedRequestContext) or not isinstance(scope,Scope)
                or not scope.group_id or not scope.company_id or not scope.business_id):
            raise NotificationError("Trusted context and complete exact Business scope are required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext):
            raise NotificationError("Trusted identity verification failed")
        self.authorizer.require_scope(trusted.principal.employee_id,
            self.PERMISSIONS[permission],scope)
        return trusted

    def _actor(self, context, scope):
        return self._trusted(context, scope, "read")

    def create_incident_notification(self, context, *, scope, source_type: str,
            source_event_id: str, incident_id: str, recipient_role: str,
            occurred_at: datetime, notification_type: str = "TIA_OPERATIONAL_INCIDENT_OPENED"):
        """Create or confirm a stable, exact-scope role-queue notification."""
        trusted=self._trusted(context, scope, "create")
        if (not isinstance(source_type,str) or not source_type.strip() or len(source_type)>128
                or not isinstance(source_event_id,str) or not source_event_id.strip()
                or len(source_event_id)>256):
            raise ValueError("A bounded source type and event identity are required")
        if any(ord(char)<32 or ord(char)==127 for char in source_type+source_event_id):
            raise ValueError("Source identity must not contain control characters")
        if not isinstance(incident_id,str) or not incident_id.startswith("INC-") or len(incident_id)>128:
            raise ValueError("A bounded incident identity is required")
        if not isinstance(recipient_role,str) or not recipient_role.strip() or len(recipient_role)>128:
            raise ValueError("A bounded role-queue identity is required")
        if not self.role_membership_verifier.is_configured_queue(recipient_role):
            raise NotificationError("Recipient role queue is not explicitly configured")
        if not isinstance(occurred_at,datetime) or occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
            raise ValueError("Source occurrence time must be timezone-aware")
        instant=occurred_at.astimezone(timezone.utc)
        source_material = "\\0".join((scope.group_id, scope.company_id, scope.business_id, source_type, source_event_id))
        source_digest = hashlib.sha256(source_material.encode("utf-8")).hexdigest()
        stable_source_id="TIA-"+source_digest
        if incident_id != "INC-TIA-" + source_digest:
            raise NotificationError("Incident identity conflicts with the exact source identity and scope")
        created_at=instant.isoformat()
        with self.inbox.transaction():
            result=self.inbox.create_incident_notification(
                source_event_id=stable_source_id, business_id=scope.business_id,
                group_id=scope.group_id, company_id=scope.company_id,
                incident_id=incident_id, created_at=created_at,
                recipient_role=recipient_role, notification_type=notification_type,
            )
            if (result.source_event_id,result.business_id,result.group_id,result.company_id,
                result.incident_id,result.recipient_kind,result.recipient_ref,
                result.notification_type,result.created_at) != (
                stable_source_id,scope.business_id,scope.group_id,scope.company_id,
                incident_id,"ROLE_QUEUE",recipient_role,notification_type,created_at):
                raise NotificationError("Source identity conflicts with existing immutable notification content")
            return result

    def list_inbox(self, context, *, scope, recipient_kind: str, recipient_ref: str, limit: int=100):
        trusted=self._actor(context,scope)
        if recipient_kind not in {"ROLE_QUEUE","EMPLOYEE"} or not isinstance(recipient_ref,str) or not recipient_ref.strip():
            raise ValueError("A valid recipient is required")
        if recipient_kind=="EMPLOYEE" and recipient_ref != trusted.principal.employee_id:
            raise NotificationError("Employees may only read their own personal inbox")
        if recipient_kind=="ROLE_QUEUE" and not self.role_membership_verifier.is_member(
            trusted.principal.employee_id,recipient_ref,scope):
            raise NotificationError("Actor is not a member of the requested role queue")
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=100:
            raise ValueError("Inbox limit must be between 1 and 100")
        return self.inbox.list_inbox(
            business_id=scope.business_id, group_id=scope.group_id, company_id=scope.company_id,
            recipient_kind=recipient_kind, recipient_ref=recipient_ref, limit=limit,
        )

    def transition(self, context, notification_id: str, *, scope, target: NotificationStatus,
                   expected_version: int, reason_code: str, idempotency_key: str):
        trusted=self._actor(context,scope)
        if target not in {NotificationStatus.ACKNOWLEDGED,NotificationStatus.RESOLVED}:
            raise ValueError("Only acknowledgement or resolution is supported")
        permission="acknowledge" if target==NotificationStatus.ACKNOWLEDGED else "resolve"
        self.authorizer.require_scope(trusted.principal.employee_id,self.PERMISSIONS[permission],scope)
        if not isinstance(reason_code,str) or not reason_code.strip() or len(reason_code)>64:
            raise ValueError("A bounded reason code is required")
        if not isinstance(idempotency_key,str) or not idempotency_key.strip():
            raise ValueError("An idempotency key is required")
        instant=datetime.fromisoformat(self.clock().replace("Z","+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("Notification clock must be timezone-aware")
        request_digest = hashlib.sha256(json.dumps({
            "notification_id": notification_id,
            "business_id": scope.business_id,
            "group_id": scope.group_id,
            "company_id": scope.company_id,
            "actor_employee_id": trusted.principal.employee_id,
            "target": target.value,
            "expected_version": expected_version,
            "reason_code": reason_code,
        }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        current=self.inbox.get(notification_id,business_id=scope.business_id)
        if (current.group_id,current.company_id)!=(scope.group_id,scope.company_id):
            raise NotificationError("Notification scope mismatch")
        if current.recipient_kind=="EMPLOYEE":
            allowed=current.recipient_ref==trusted.principal.employee_id
        else:
            allowed=self.role_membership_verifier.is_member(
                trusted.principal.employee_id,current.recipient_ref,scope)
        if not allowed: raise NotificationError("Actor is not an eligible recipient")
        return self.inbox.transition(
            notification_id,business_id=scope.business_id,group_id=scope.group_id,
            company_id=scope.company_id,target=target,expected_version=expected_version,
            actor_employee_id=trusted.principal.employee_id,reason_code=reason_code,
            idempotency_key=idempotency_key,request_digest=request_digest,occurred_at=instant,
        )
