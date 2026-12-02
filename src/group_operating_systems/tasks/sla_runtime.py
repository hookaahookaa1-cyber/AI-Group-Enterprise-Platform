"""Reference composition for the D01 recurring SLA scan path.

This is an injectable SQLite composition for deterministic acceptance and local
development. It starts no threads, schedules no background jobs, provisions no
Foundation grants, and performs no external delivery.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ai_group_platform.consumer_uow import SQLiteConsumerUnitOfWorkFactory
from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.inbox import SQLiteConsumerInbox
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import RecurringScheduler, ScheduleTickResult
from ai_group_platform.schedule_store import RecurringSchedule
from ai_group_platform.worker import EventWorker, WorkerRun
from group_foundation.models import Scope

from .sla_events import SLA_SCAN_EVENT, register_sla_scan_contract
from .sla_escalation import (
    SLAScanEventHandler,
    SQLiteSLAReviewCaseRepository,
)
from .sla_repository import SQLiteSLARepository


@dataclass(frozen=True, slots=True)
class SLAScanCycleResult:
    schedule: ScheduleTickResult
    worker: WorkerRun


@dataclass(frozen=True, slots=True)
class SLAScanReferenceRuntime:
    """Explicitly driven scheduler/worker composition over one SQLite database."""

    scheduler: RecurringScheduler
    worker: EventWorker
    outbox: SQLiteEventOutbox
    sla_repository: SQLiteSLARepository
    review_repository: SQLiteSLAReviewCaseRepository
    inbox: SQLiteConsumerInbox
    publisher: ContractAwarePublisher
    scope: Scope

    def run_cycle(
        self, *, now: datetime | None = None,
        schedule_limit: int = 100, worker_limit: int = 100,
    ) -> SLAScanCycleResult:
        """Run one bounded scheduler-then-worker cycle; no repetition or thread."""
        schedule_result = self.scheduler.tick(now=now, limit=schedule_limit)
        worker_result = self.worker.run_once(limit=worker_limit, now=now)
        return SLAScanCycleResult(schedule_result, worker_result)

    def register_schedule(self, schedule: RecurringSchedule) -> None:
        """Persist a matching SLA scan schedule disabled pending explicit activation."""
        if not isinstance(schedule, RecurringSchedule):
            raise TypeError("RecurringSchedule is required")
        payload = dict(schedule.payload)
        expected = {
            "group_id": self.scope.group_id,
            "company_id": self.scope.company_id or "",
            "business_id": self.scope.business_id,
        }
        if schedule.event_type != SLA_SCAN_EVENT or schedule.business_id != self.scope.business_id:
            raise ValueError("SLA schedule must target this exact Business and event contract")
        if schedule.interval_seconds < 60:
            raise ValueError("SLA scan interval must be at least 60 seconds")
        if any(payload.get(key) != value for key, value in expected.items()):
            raise ValueError("SLA schedule payload does not match the runtime scope")
        service_id = payload.get("service_id")
        if not isinstance(service_id, str) or not service_id.strip():
            raise ValueError("SLA schedule requires a non-empty service_id")
        self.scheduler.create(schedule, enabled=False)


def build_sla_scan_reference_runtime(
    *,
    connection: sqlite3.Connection,
    scope: Scope,
    consumer_name: str = "d01-sla-review-consumer",
) -> SLAScanReferenceRuntime:
    """Wire schedule → outbox → worker → transactional inbox → review cases.

    The caller must explicitly register and enable schedules, then call run_cycle().
    No background execution or schedule activation occurs
    during construction.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("a shared sqlite3.Connection is required")
    if connection.in_transaction:
        raise RuntimeError("SLA scan runtime initialization requires an idle connection")
    if not isinstance(scope, Scope) or not scope.business_id:
        raise ValueError("an exact Foundation Business scope is required")
    if not isinstance(consumer_name, str) or not consumer_name.strip():
        raise ValueError("consumer_name is required")

    registry = EventContractRegistry()
    register_sla_scan_contract(registry)
    outbox = SQLiteEventOutbox(connection)
    publisher = ContractAwarePublisher(registry, outbox)
    scheduler = RecurringScheduler(publisher)

    sla_repository = SQLiteSLARepository(connection)
    review_repository = SQLiteSLAReviewCaseRepository(connection)
    unit_of_work_factory = SQLiteConsumerUnitOfWorkFactory(
        connection,
        repositories={
            "sla_repository": sla_repository,
            "sla_review_repository": review_repository,
        },
    )
    inbox = SQLiteConsumerInbox(
        connection, unit_of_work_factory=unit_of_work_factory,
    )
    handler = SLAScanEventHandler(expected_scope=scope)
    worker = EventWorker(
        consumer_name, outbox, inbox, {SLA_SCAN_EVENT: handler},
    )
    return SLAScanReferenceRuntime(
        scheduler=scheduler,
        worker=worker,
        outbox=outbox,
        sla_repository=sla_repository,
        review_repository=review_repository,
        inbox=inbox,
        publisher=publisher,
        scope=scope,
    )
