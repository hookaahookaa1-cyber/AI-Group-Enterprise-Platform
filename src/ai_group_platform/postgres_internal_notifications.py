"""PostgreSQL authoritative adapter for the internal notification inbox."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from .internal_notifications import (
    InternalNotification, NotificationError, NotificationStatus,
)


class PostgreSQLInternalNotificationInbox:
    _columns = (
        "notification_id,source_event_id,business_id,group_id,company_id,recipient_kind,"
        "recipient_ref,incident_id,notification_type,status,created_at,updated_at,"
        "acknowledged_by,resolved_by,resolution_code,version"
    )

    def __init__(self, connection):
        if connection is None or not callable(getattr(connection, "execute", None)):
            raise TypeError("A caller-managed PostgreSQL connection is required")
        self.connection = connection
        self.db = connection

    def _in_transaction(self):
        return getattr(getattr(self.connection, "info", None), "transaction_status", 0) != 0

    @staticmethod
    def _timestamp_text(value):
        if isinstance(value, datetime):
            if value.tzinfo is None or value.utcoffset() is None:
                raise NotificationError("Stored notification timestamp is not timezone-aware")
            return value.astimezone(timezone.utc).isoformat()
        return str(value)

    @classmethod
    def _from_row(cls, row):
        return InternalNotification(
            row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],row[8],
            NotificationStatus(row[9]),cls._timestamp_text(row[10]),cls._timestamp_text(row[11]),
            row[12],row[13],row[14],row[15],
        )

    def _read_transaction(self):
        class _Read:
            def __init__(self, owner): self.owner=owner; self.context=None
            def __enter__(self):
                if self.owner._in_transaction(): return None
                self.context=self.owner.connection.transaction()
                return self.context.__enter__()
            def __exit__(self, typ, value, traceback):
                if self.context is None: return False
                return self.context.__exit__(typ,value,traceback)
        return _Read(self)

    def transaction(self):
        if self._in_transaction():
            raise RuntimeError("Notification transaction cannot start inside an active transaction")
        return self.connection.transaction()

    def create_incident_notification(self, *, source_event_id: str, business_id: str,
            group_id: str, company_id: str, incident_id: str, created_at: str,
            recipient_role: str = "D01_OPERATIONS_REVIEW",
            notification_type: str = "SLA_INCIDENT_OPENED") -> InternalNotification:
        for name,value in (("source_event_id",source_event_id),("business_id",business_id),
                           ("group_id",group_id),("company_id",company_id),
                           ("incident_id",incident_id),("recipient_role",recipient_role)):
            if not isinstance(value,str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(notification_type,str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}",notification_type):
            raise ValueError("notification_type must be a bounded uppercase code")
        instant=datetime.fromisoformat(created_at.replace("Z","+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("Notification timestamp must be timezone-aware")
        instant=instant.astimezone(timezone.utc)
        identifier="NTF-"+source_event_id
        self.connection.execute(
            f"""INSERT INTO platform_internal_notifications
                (notification_id,source_event_id,business_id,group_id,company_id,
                 recipient_kind,recipient_ref,incident_id,notification_type,status,
                 created_at,updated_at,version)
                VALUES (%s,%s,%s,%s,%s,'ROLE_QUEUE',%s,%s,%s,'NEW',%s,%s,1)
                ON CONFLICT DO NOTHING""",
            (identifier,source_event_id,business_id,group_id,company_id,recipient_role,
             incident_id,notification_type,instant,instant),
        )
        row=self.connection.execute(
            f"""SELECT {self._columns} FROM platform_internal_notifications
                WHERE source_event_id=%s AND recipient_kind='ROLE_QUEUE' AND recipient_ref=%s""",
            (source_event_id,recipient_role),
        ).fetchone()
        if row is None:
            raise NotificationError("Source event identity conflicts with an existing notification")
        return self._from_row(row)

    def get(self, notification_id: str, *, business_id: str) -> InternalNotification:
        with self._read_transaction():
            row=self.connection.execute(
                f"""SELECT {self._columns} FROM platform_internal_notifications WHERE notification_id=%s AND business_id=%s""",
                (notification_id,business_id),
            ).fetchone()
        if row is None:
            raise NotificationError("Notification not found in exact Business scope")
        return self._from_row(row)

    def list_inbox(self, *, business_id: str, group_id: str, company_id: str,
                   recipient_kind: str, recipient_ref: str, limit: int = 100):
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=100:
            raise ValueError("Inbox limit must be between 1 and 100")
        with self._read_transaction():
            rows=self.connection.execute(
                f"""SELECT {self._columns} FROM platform_internal_notifications
                    WHERE business_id=%s AND group_id=%s AND company_id=%s
                    AND recipient_kind=%s AND recipient_ref=%s
                    ORDER BY created_at,notification_id LIMIT %s""",
                (business_id,group_id,company_id,recipient_kind,recipient_ref,limit),
            ).fetchall()
        return tuple(self._from_row(row) for row in rows)

    def transition(self, notification_id: str, *, business_id: str, group_id: str,
                   company_id: str, target: NotificationStatus, expected_version: int,
                   actor_employee_id: str, reason_code: str, idempotency_key: str,
                   request_digest: str, occurred_at: datetime) -> InternalNotification:
        if self._in_transaction():
            raise RuntimeError("Notification transition owns its transaction")
        if target not in {NotificationStatus.ACKNOWLEDGED,NotificationStatus.RESOLVED}:
            raise ValueError("Only acknowledgement or resolution is supported")
        instant=occurred_at.astimezone(timezone.utc)
        with self.connection.transaction():
            row=self.connection.execute(
                f"SELECT {self._columns} FROM platform_internal_notifications WHERE notification_id=%s AND business_id=%s FOR UPDATE",
                (notification_id,business_id),
            ).fetchone()
            if row is None:
                raise NotificationError("Notification not found in exact Business scope")
            current=self._from_row(row)
            if (current.group_id,current.company_id)!=(group_id,company_id):
                raise NotificationError("Notification scope mismatch")
            if current.recipient_kind=="EMPLOYEE" and current.recipient_ref!=actor_employee_id:
                raise NotificationError("Actor is not an eligible recipient")
            prior=self.connection.execute(
                """SELECT actor_employee_id,action,reason_code,resulting_version,request_digest
                   FROM platform_internal_notification_actions
                   WHERE notification_id=%s AND idempotency_key=%s FOR UPDATE""",
                (notification_id,idempotency_key),
            ).fetchone()
            if prior is not None:
                same_legacy_request=(prior[4] is None and prior[0]==actor_employee_id
                    and prior[1]==target.value and prior[2]==reason_code
                    and prior[3]==expected_version+1)
                if prior[4]!=request_digest and not same_legacy_request:
                    raise NotificationError("Idempotency key was reused with a different request")
                result=self.get(notification_id,business_id=business_id)
                if result.version!=prior[3]:
                    raise NotificationError("Idempotent result has since advanced")
                return result
            if current.version!=expected_version:
                raise NotificationError("Stale notification version")
            if target==NotificationStatus.ACKNOWLEDGED and current.status!=NotificationStatus.NEW:
                raise NotificationError("Only NEW notifications can be acknowledged")
            if target==NotificationStatus.RESOLVED and current.status!=NotificationStatus.ACKNOWLEDGED:
                raise NotificationError("Notification must be acknowledged before resolution")
            acknowledged=actor_employee_id if target==NotificationStatus.ACKNOWLEDGED else current.acknowledged_by
            resolved=actor_employee_id if target==NotificationStatus.RESOLVED else current.resolved_by
            resolution=reason_code if target==NotificationStatus.RESOLVED else current.resolution_code
            updated_version=current.version+1
            cursor=self.connection.execute(
                """UPDATE platform_internal_notifications SET status=%s,updated_at=%s,
                   acknowledged_by=%s,resolved_by=%s,resolution_code=%s,version=%s
                   WHERE notification_id=%s AND version=%s""",
                (target.value,instant,acknowledged,resolved,resolution,updated_version,notification_id,current.version),
            )
            if cursor.rowcount!=1:
                raise NotificationError("Stale notification version")
            self.connection.execute(
                """INSERT INTO platform_internal_notification_actions
                   (notification_id,idempotency_key,actor_employee_id,action,reason_code,occurred_at,
                    resulting_version,request_digest) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (notification_id,idempotency_key,actor_employee_id,target.value,reason_code,
                 instant,updated_version,request_digest),
            )
            result=self.connection.execute(
                f"SELECT {self._columns} FROM platform_internal_notifications WHERE notification_id=%s AND business_id=%s",
                (notification_id,business_id),
            ).fetchone()
            return self._from_row(result)
