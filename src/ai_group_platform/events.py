"""SQLite reference outbox with business-scoped idempotency and bounded retries."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import json, sqlite3
from typing import Any, Mapping
from uuid import uuid4

class EventStatus(StrEnum):
    PENDING="PENDING"; IN_FLIGHT="IN_FLIGHT"; ACKNOWLEDGED="ACKNOWLEDGED"; DEAD_LETTER="DEAD_LETTER"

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
    @classmethod
    def decode(cls, raw):
        v=json.loads(raw)
        return cls(event_id=v["event_id"],event_type=v["event_type"],business_id=v["business_id"],correlation_id=v["correlation_id"],schema_version=v["schema_version"],occurred_at=datetime.fromisoformat(v["occurred_at"]),payload=v["payload"])

@dataclass(frozen=True, slots=True)
class EventDelivery:
    envelope: EventEnvelope
    status: EventStatus
    attempts: int
    available_at: datetime
    last_error: str|None=None

class SQLiteEventOutbox:
    """Development/reference adapter only; no distributed worker lease is implied."""
    def __init__(self, connection: sqlite3.Connection, *, max_attempts=5, base_backoff_seconds=2):
        if max_attempts < 1 or base_backoff_seconds < 0: raise ValueError("invalid retry policy")
        self.db=connection; self.db.row_factory=sqlite3.Row; self.max_attempts=max_attempts; self.base_backoff_seconds=base_backoff_seconds
        self.db.execute("CREATE TABLE IF NOT EXISTS platform_event_outbox(event_id TEXT PRIMARY KEY,business_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,envelope_json TEXT NOT NULL,status TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,available_at TEXT NOT NULL,last_error TEXT,created_at TEXT NOT NULL,UNIQUE(business_id,idempotency_key))")
        self.db.execute("CREATE INDEX IF NOT EXISTS idx_platform_outbox_ready ON platform_event_outbox(status,available_at,created_at)"); self.db.commit()
    def publish(self, envelope: EventEnvelope, *, idempotency_key: str) -> bool:
        if not idempotency_key.strip(): raise ValueError("idempotency_key is required")
        now=_iso(_now()); cur=self.db.execute("INSERT OR IGNORE INTO platform_event_outbox(event_id,business_id,idempotency_key,envelope_json,status,attempts,available_at,created_at) VALUES(?,?,?,?,?,0,?,?)",(envelope.event_id,envelope.business_id,idempotency_key,envelope.encode(),EventStatus.PENDING.value,now,now)); self.db.commit(); return cur.rowcount==1
    def claim(self, *, limit=1, now=None):
        if limit < 1: raise ValueError("limit must be positive")
        instant=now or _now(); self.db.execute("BEGIN IMMEDIATE")
        try:
            rows=self.db.execute("SELECT * FROM platform_event_outbox WHERE status=? AND available_at<=? ORDER BY created_at,event_id LIMIT ?",(EventStatus.PENDING.value,_iso(instant),limit)).fetchall()
            for row in rows: self.db.execute("UPDATE platform_event_outbox SET status=? WHERE event_id=? AND status=?",(EventStatus.IN_FLIGHT.value,row["event_id"],EventStatus.PENDING.value))
            self.db.commit()
        except Exception: self.db.rollback(); raise
        return [EventDelivery(EventEnvelope.decode(r["envelope_json"]),EventStatus.IN_FLIGHT,r["attempts"],datetime.fromisoformat(r["available_at"]),r["last_error"]) for r in rows]
    def acknowledge(self,event_id):
        cur=self.db.execute("UPDATE platform_event_outbox SET status=?,last_error=NULL WHERE event_id=? AND status=?",(EventStatus.ACKNOWLEDGED.value,event_id,EventStatus.IN_FLIGHT.value)); self.db.commit(); return cur.rowcount==1
    def retry(self,event_id,*,error_code,now=None):
        if not error_code.strip(): raise ValueError("error_code is required")
        instant=now or _now(); row=self.db.execute("SELECT attempts,status FROM platform_event_outbox WHERE event_id=?",(event_id,)).fetchone()
        if row is None or row["status"]!=EventStatus.IN_FLIGHT.value: raise ValueError("event is not in flight")
        attempts=row["attempts"]+1
        if attempts>=self.max_attempts: status=EventStatus.DEAD_LETTER; due=_iso(instant)
        else: status=EventStatus.PENDING; due=_iso(instant+timedelta(seconds=self.base_backoff_seconds*(2**(attempts-1))))
        self.db.execute("UPDATE platform_event_outbox SET status=?,attempts=?,available_at=?,last_error=? WHERE event_id=? AND status=?",(status.value,attempts,due,error_code[:128],event_id,EventStatus.IN_FLIGHT.value)); self.db.commit(); return status
    def get(self,event_id):
        row=self.db.execute("SELECT * FROM platform_event_outbox WHERE event_id=?",(event_id,)).fetchone()
        if row is None: return None
        return EventDelivery(EventEnvelope.decode(row["envelope_json"]),EventStatus(row["status"]),row["attempts"],datetime.fromisoformat(row["available_at"]),row["last_error"])
