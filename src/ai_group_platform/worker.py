"""Deterministic one-batch event worker; intentionally no background thread."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable,Mapping
import sqlite3
from .events import EventEnvelope,SQLiteEventOutbox,EventStatus
from .inbox import SQLiteConsumerInbox

EventHandler=Callable[[sqlite3.Connection,EventEnvelope],None]

@dataclass(frozen=True,slots=True)
class WorkerRun:
    claimed: int
    acknowledged: int
    retried: int
    dead_lettered: int
    duplicate_skipped: int
    stale_claims: int

class EventWorker:
    """Runs one bounded batch with lease-aware ack/retry and inbox deduplication."""
    def __init__(self,consumer_name: str,outbox: SQLiteEventOutbox,
                 inbox: SQLiteConsumerInbox,handlers: Mapping[str,EventHandler]):
        if not consumer_name or len(consumer_name)>128:
            raise ValueError("consumer_name is required and must be <=128 characters")
        if outbox is None or inbox is None:
            raise ValueError("outbox and inbox are required")
        self.consumer_name=consumer_name
        self.outbox=outbox
        self.inbox=inbox
        self.handlers=dict(handlers)
        if any(not key or not callable(handler) for key,handler in self.handlers.items()):
            raise ValueError("every event type must have a callable handler")

    def run_once(self,*,limit=1,now: datetime|None=None) -> WorkerRun:
        deliveries=self.outbox.claim(limit=limit,now=now)
        acked=retried=dead=duplicates=stale=0
        for delivery in deliveries:
            event=delivery.envelope
            handler=self.handlers.get(event.event_type)
            if handler is None:
                error_code="NO_HANDLER"
            else:
                try:
                    processed=self.inbox.process_once(self.consumer_name,event,handler)
                    if self.outbox.acknowledge(event.event_id,delivery.claim_token,now=now):
                        acked+=1
                        if not processed: duplicates+=1
                    else:
                        stale+=1
                    continue
                except Exception:
                    error_code="HANDLER_ERROR"
            try:
                status=self.outbox.retry(event.event_id,claim_token=delivery.claim_token,
                                         error_code=error_code,now=now)
                if status==EventStatus.DEAD_LETTER: dead+=1
                else: retried+=1
            except ValueError:
                stale+=1
        return WorkerRun(len(deliveries),acked,retried,dead,duplicates,stale)
