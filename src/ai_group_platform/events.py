"""SQLite reference outbox with idempotency, lease recovery and bounded retries."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import json, sqlite3
from typing import Any, Mapping
from uuid import uuid4

class EventStatus(StrEnum):
    PENDING="PENDING"; IN_FLIGHT="IN_FLIGHT"; ACKNOWLEDGED="ACKNOWLEDGED"; DEAD_LETTER="DEAD_LETTER"; CANCELLED="CANCELLED"


class EventOutboxIdempotencyConflict(RuntimeError):
    """An event id or scoped idempotency key was reused for a different envelope."""

def _now(): return datetime.now(timezone.utc)
def _iso(value):
    if value.tzinfo is None or value.utcoffset() is None: raise ValueError("timestamp must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")

@dataclass(frozen=True, slots=True)
class EventEnvelope:
    event_type: str
    business_id: str
    payload: Mapping[str, Any]
    correlation_id: str
    schema_version: int=1
    event_id: str=""
    occurred_at: datetime|None=None
    def __post_init__(self):
        for name in ("event_type", "business_id", "correlation_id"):
            if not getattr(self,name).strip(): raise ValueError(f"{name} is required")
        if self.schema_version < 1: raise ValueError("schema_version must be positive")
        if not self.event_id: object.__setattr__(self,"event_id",str(uuid4()))
        if self.occurred_at is None: object.__setattr__(self,"occurred_at",_now())
        _iso(self.occurred_at)
        json.dumps(dict(self.payload),sort_keys=True,allow_nan=False)
    def encode(self):
        return json.dumps({"event_id":self.event_id,"event_type":self.event_type,"business_id":self.business_id,"correlation_id":self.correlation_id,"schema_version":self.schema_version,"occurred_at":_iso(self.occurred_at),"payload":dict(self.payload)},sort_keys=True,separators=(",",":"),allow_nan=False)
    def idempotency_fingerprint(self):
        """Canonical logical event content, excluding the generated event ID."""
        return json.dumps(
            {
                "event_type": self.event_type,
                "business_id": self.business_id,
                "correlation_id": self.correlation_id,
                "schema_version": self.schema_version,
                "occurred_at": _iso(self.occurred_at),
                "payload": dict(self.payload),
            },
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    @classmethod
    def decode(cls, raw):
        v=json.loads(raw)
        return cls(event_id=v["event_id"],event_type=v["event_type"],business_id=v["business_id"],correlation_id=v["correlation_id"],schema_version=v["schema_version"],occurred_at=datetime.fromisoformat(v["occurred_at"]),payload=v["payload"])

@dataclass(frozen=True, slots=True)
class DeadLetterSummary:
    event_id: str
    business_id: str
    attempts: int
    last_error: str | None
    created_at: datetime
    available_at: datetime

@dataclass(frozen=True, slots=True)
class EventDelivery:
    envelope: EventEnvelope
    status: EventStatus
    attempts: int
    available_at: datetime
    last_error: str|None=None
    claim_token: str|None=None

class SQLiteEventOutbox:
    """Development/reference adapter; production broker and worker topology remain open."""
    def __init__(self, connection: sqlite3.Connection, *, max_attempts=5, base_backoff_seconds=2, lease_seconds=60):
        if max_attempts < 1 or base_backoff_seconds < 0 or lease_seconds < 1:
            raise ValueError("invalid retry or lease policy")
        if connection.in_transaction:
            raise RuntimeError(
                "event outbox schema initialization cannot run inside an active transaction"
            )
        original_row_factory = connection.row_factory
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.max_attempts = max_attempts
        self.base_backoff_seconds = base_backoff_seconds
        self.lease_seconds = lease_seconds
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS platform_event_outbox("
                "event_id TEXT PRIMARY KEY,business_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,"
                "envelope_json TEXT NOT NULL,status TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,"
                "available_at TEXT NOT NULL,last_error TEXT,created_at TEXT NOT NULL,"
                "claim_token TEXT,lease_expires_at TEXT,UNIQUE(business_id,idempotency_key))"
            )
            columns = {
                row["name"] for row in self.db.execute("PRAGMA table_info(platform_event_outbox)")
            }
            if "claim_token" not in columns:
                self.db.execute("ALTER TABLE platform_event_outbox ADD COLUMN claim_token TEXT")
            if "lease_expires_at" not in columns:
                self.db.execute("ALTER TABLE platform_event_outbox ADD COLUMN lease_expires_at TEXT")
            self.db.execute(
                "CREATE INDEX IF NOT EXISTS idx_platform_outbox_ready "
                "ON platform_event_outbox(status,available_at,created_at)"
            )
            self.db.execute(
                "CREATE INDEX IF NOT EXISTS idx_platform_outbox_lease "
                "ON platform_event_outbox(status,lease_expires_at)"
            )
            self.db.commit()
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            self.db.row_factory = original_row_factory
            raise
    @contextmanager
    def transaction(self):
        """Share one SQLite transaction between a business write and outbox publish."""
        if self.db.in_transaction: raise RuntimeError("outbox transaction cannot be nested")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
    def publish(self, envelope: EventEnvelope, *, idempotency_key: str, available_at=None, commit=True) -> bool:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key is required")
        if not isinstance(envelope, EventEnvelope):
            raise TypeError("envelope must be an EventEnvelope")
        if commit and self.db.in_transaction:
            raise RuntimeError("publish(commit=True) cannot run inside an active transaction")
        if not commit and not self.db.in_transaction:
            raise RuntimeError("publish(commit=False) requires an active transaction")

        encoded = envelope.encode()
        now = _iso(_now())
        due = _iso(available_at) if available_at is not None else now
        if commit:
            self.db.execute("BEGIN IMMEDIATE")
        try:
            cur = self.db.execute(
                """
                INSERT OR IGNORE INTO platform_event_outbox
                    (event_id,business_id,idempotency_key,envelope_json,status,attempts,available_at,created_at)
                VALUES(?,?,?,?,?,0,?,?)
                """,
                (
                    envelope.event_id, envelope.business_id, idempotency_key,
                    encoded, EventStatus.PENDING.value, due, now,
                ),
            )
            if cur.rowcount == 1:
                if commit:
                    self.db.commit()
                return True

            existing_key = self.db.execute(
                """
                SELECT event_id,envelope_json
                FROM platform_event_outbox
                WHERE business_id=? AND idempotency_key=?
                """,
                (envelope.business_id, idempotency_key),
            ).fetchone()
            if (
                existing_key is not None
                and EventEnvelope.decode(existing_key["envelope_json"]).idempotency_fingerprint()
                    == envelope.idempotency_fingerprint()
            ):
                if commit:
                    self.db.commit()
                return False

            existing_event = self.db.execute(
                """
                SELECT business_id,idempotency_key,envelope_json
                FROM platform_event_outbox
                WHERE event_id=?
                """,
                (envelope.event_id,),
            ).fetchone()
            if (
                existing_event is not None
                and existing_event["business_id"] == envelope.business_id
                and existing_event["idempotency_key"] == idempotency_key
                and existing_event["envelope_json"] == encoded
            ):
                if commit:
                    self.db.commit()
                return False

            raise EventOutboxIdempotencyConflict(
                "event id or business-scoped idempotency key is already bound to a different envelope"
            )
        except BaseException:
            if commit and self.db.in_transaction:
                self.db.rollback()
            raise
    def cancel(self,event_id,*,commit=True):
        """Cancel a not-yet-claimed event; in-flight delivery cannot be cancelled here."""
        if commit and self.db.in_transaction:
            raise RuntimeError("cancel(commit=True) cannot run inside an active transaction")
        if not commit and not self.db.in_transaction:
            raise RuntimeError("cancel(commit=False) requires an active transaction")
        try:
            cur=self.db.execute(
                "UPDATE platform_event_outbox SET status=?,last_error=NULL WHERE event_id=? AND status=?",
                (EventStatus.CANCELLED.value,event_id,EventStatus.PENDING.value),
            )
            if commit:
                self.db.commit()
            return cur.rowcount==1
        except BaseException:
            if commit and self.db.in_transaction:
                self.db.rollback()
            raise
    def _recover_expired(self, instant):
        expired=self.db.execute("SELECT event_id,attempts FROM platform_event_outbox WHERE status=? AND lease_expires_at IS NOT NULL AND lease_expires_at<=?",(EventStatus.IN_FLIGHT.value,_iso(instant))).fetchall()
        for row in expired:
            attempts=row["attempts"]+1
            if attempts>=self.max_attempts: status=EventStatus.DEAD_LETTER; due=_iso(instant)
            else: status=EventStatus.PENDING; due=_iso(instant+timedelta(seconds=self.base_backoff_seconds*(2**(attempts-1))))
            self.db.execute("UPDATE platform_event_outbox SET status=?,attempts=?,available_at=?,last_error=?,claim_token=NULL,lease_expires_at=NULL WHERE event_id=? AND status=? AND lease_expires_at<=?",(status.value,attempts,due,"LEASE_EXPIRED",row["event_id"],EventStatus.IN_FLIGHT.value,_iso(instant)))
    def claim(self, *, limit=1, now=None):
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be positive")
        if self.db.in_transaction:
            raise RuntimeError("claim cannot run inside an active transaction")
        instant=now or _now(); instant_text=_iso(instant); self.db.execute("BEGIN IMMEDIATE")
        try:
            self._recover_expired(instant)
            rows=self.db.execute("SELECT * FROM platform_event_outbox WHERE status=? AND available_at<=? ORDER BY created_at,event_id LIMIT ?",(EventStatus.PENDING.value,instant_text,limit)).fetchall()
            deliveries=[]
            for row in rows:
                token=str(uuid4()); expiry=_iso(instant+timedelta(seconds=self.lease_seconds))
                cur=self.db.execute("UPDATE platform_event_outbox SET status=?,claim_token=?,lease_expires_at=? WHERE event_id=? AND status=?",(EventStatus.IN_FLIGHT.value,token,expiry,row["event_id"],EventStatus.PENDING.value))
                if cur.rowcount==1: deliveries.append(EventDelivery(EventEnvelope.decode(row["envelope_json"]),EventStatus.IN_FLIGHT,row["attempts"],datetime.fromisoformat(row["available_at"]),row["last_error"],token))
            self.db.commit()
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            raise
        return deliveries
    def acknowledge(self,event_id,claim_token,*,now=None):
        if self.db.in_transaction:
            raise RuntimeError("acknowledge cannot run inside an active transaction")
        try:
            cur=self.db.execute("UPDATE platform_event_outbox SET status=?,last_error=NULL,claim_token=NULL,lease_expires_at=NULL WHERE event_id=? AND status=? AND claim_token=? AND lease_expires_at>?",(EventStatus.ACKNOWLEDGED.value,event_id,EventStatus.IN_FLIGHT.value,claim_token,_iso(now or _now())))
            self.db.commit()
            return cur.rowcount==1
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            raise
    def retry(self,event_id,*,claim_token,error_code,now=None):
        if not isinstance(error_code,str) or not error_code.strip():
            raise ValueError("error_code is required")
        if self.db.in_transaction:
            raise RuntimeError("retry cannot run inside an active transaction")
        instant=now or _now(); row=self.db.execute("SELECT attempts,status,claim_token,lease_expires_at FROM platform_event_outbox WHERE event_id=?",(event_id,)).fetchone()
        if row is None or row["status"]!=EventStatus.IN_FLIGHT.value or row["claim_token"]!=claim_token: raise ValueError("event claim is no longer valid")
        if row["lease_expires_at"]<=_iso(instant): raise ValueError("event lease has expired")
        attempts=row["attempts"]+1
        if attempts>=self.max_attempts: status=EventStatus.DEAD_LETTER; due=_iso(instant)
        else: status=EventStatus.PENDING; due=_iso(instant+timedelta(seconds=self.base_backoff_seconds*(2**(attempts-1))))
        try:
            cur=self.db.execute("UPDATE platform_event_outbox SET status=?,attempts=?,available_at=?,last_error=?,claim_token=NULL,lease_expires_at=NULL WHERE event_id=? AND status=? AND claim_token=? AND lease_expires_at>?",(status.value,attempts,due,error_code[:128],event_id,EventStatus.IN_FLIGHT.value,claim_token,_iso(instant)))
            self.db.commit()
        except BaseException:
            if self.db.in_transaction:
                self.db.rollback()
            raise
        if cur.rowcount!=1: raise ValueError("event claim is no longer valid")
        return status
    def get(self,event_id):
        row=self.db.execute("SELECT * FROM platform_event_outbox WHERE event_id=?",(event_id,)).fetchone()
        if row is None: return None
        return EventDelivery(EventEnvelope.decode(row["envelope_json"]),EventStatus(row["status"]),row["attempts"],datetime.fromisoformat(row["available_at"]),row["last_error"],row["claim_token"])

    def list_dead_letters(self, *, limit=100, business_id=None):
        """Return bounded metadata only; event payloads are never included."""
        if not isinstance(limit,int) or isinstance(limit,bool) or limit<1 or limit>500:
            raise ValueError("dead-letter limit must be between 1 and 500")
        if business_id is not None and (not isinstance(business_id,str) or not business_id.strip()):
            raise ValueError("business_id filter must be a non-empty string")
        if business_id is None:
            rows=self.db.execute(
                "SELECT event_id,business_id,attempts,last_error,created_at,available_at "
                "FROM platform_event_outbox WHERE status=? ORDER BY created_at,event_id LIMIT ?",
                (EventStatus.DEAD_LETTER.value,limit)
            ).fetchall()
        else:
            rows=self.db.execute(
                "SELECT event_id,business_id,attempts,last_error,created_at,available_at "
                "FROM platform_event_outbox WHERE status=? AND business_id=? ORDER BY created_at,event_id LIMIT ?",
                (EventStatus.DEAD_LETTER.value,business_id,limit)
            ).fetchall()
        return tuple(DeadLetterSummary(
            row["event_id"],row["business_id"],row["attempts"],row["last_error"],
            datetime.fromisoformat(row["created_at"]),datetime.fromisoformat(row["available_at"])
        ) for row in rows)
