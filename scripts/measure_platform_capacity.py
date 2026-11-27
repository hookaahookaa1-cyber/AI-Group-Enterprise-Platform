"""Measure local SQLite event throughput at the Blueprint capacity levels.

This is a repeatable reference benchmark, not a production load test or SLO claim.
Run with: python scripts/measure_platform_capacity.py
"""

from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime, timezone

from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.events import EventEnvelope
from ai_group_platform.runtime import PlatformRuntime, RuntimeOptions


CAPACITY_LEVELS = (5, 10, 25, 50, 100, 200)


class CapacityRepository:
    def __init__(self, connection):
        self.connection = connection

    def record(self, event):
        self.connection.execute(
            "INSERT INTO capacity_handled(event_id, business_id) VALUES (?, ?)",
            (event.event_id, event.business_id),
        )


def measure(task_count: int) -> dict:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE capacity_handled (event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL)"
    )
    contracts = EventContractRegistry()
    contracts.register(EventContract("platform.capacity", 1, {"task": JsonKind.STRING}))

    repository = CapacityRepository(connection)

    def handle(unit_of_work, event):
        unit_of_work.repository("capacity_handled").record(event)

    runtime = PlatformRuntime(
        connection, consumer_name=f"capacity-benchmark-{task_count}",
        contracts=contracts, handlers={"platform.capacity": handle},
        options=RuntimeOptions(base_backoff_seconds=0),
        consumer_repositories={"capacity_handled": repository},
    )
    now = datetime.now(timezone.utc)
    events = [EventEnvelope(
        "platform.capacity", "TIA", {"task": f"task-{index}"},
        f"capacity-benchmark-{task_count}-{index}", event_id=f"evt-{task_count}-{index}",
        occurred_at=now,
    ) for index in range(task_count)]

    started = time.perf_counter()
    publish_started = time.perf_counter()
    for index, event in enumerate(events):
        runtime.publish(event, idempotency_key=f"capacity:{task_count}:{index}", available_at=now)
    publish_seconds = time.perf_counter() - publish_started

    drain_started = time.perf_counter()
    result = runtime.run_worker_once(limit=task_count, now=now)
    drain_seconds = time.perf_counter() - drain_started
    total_seconds = time.perf_counter() - started
    handled = connection.execute("SELECT COUNT(*) FROM capacity_handled").fetchone()[0]
    if result.acknowledged != task_count or handled != task_count:
        raise RuntimeError(
            f"capacity invariant failed at {task_count}: acknowledged={result.acknowledged}, handled={handled}"
        )
    connection.close()
    return {
        "tasks": task_count,
        "published": task_count,
        "acknowledged": result.acknowledged,
        "publish_seconds": round(publish_seconds, 6),
        "drain_seconds": round(drain_seconds, 6),
        "total_seconds": round(total_seconds, 6),
        "tasks_per_second": round(task_count / total_seconds, 2) if total_seconds else None,
        "environment": "single-process in-memory SQLite reference only",
    }


def main() -> None:
    print(json.dumps([measure(level) for level in CAPACITY_LEVELS], indent=2))


if __name__ == "__main__":
    main()
