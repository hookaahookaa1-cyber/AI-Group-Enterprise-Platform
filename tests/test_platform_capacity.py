import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.events import EventEnvelope, EventStatus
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


class PlatformCapacityAcceptanceTests(unittest.TestCase):
    def test_outbox_worker_and_inbox_preserve_every_task_at_blueprint_capacity_levels(self):
        now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        observations = []
        for task_count in CAPACITY_LEVELS:
            with self.subTest(task_count=task_count):
                connection = sqlite3.connect(":memory:")
                connection.execute(
                    "CREATE TABLE capacity_handled (event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL)"
                )
                contracts = EventContractRegistry()
                contracts.register(EventContract(
                    "platform.capacity", 1, {"task": JsonKind.STRING},
                ))

                repository = CapacityRepository(connection)

                def handle(unit_of_work, event):
                    unit_of_work.repository("capacity_handled").record(event)

                runtime = PlatformRuntime(
                    connection, consumer_name=f"capacity-{task_count}",
                    contracts=contracts, handlers={"platform.capacity": handle},
                    options=RuntimeOptions(base_backoff_seconds=0),
                    consumer_repositories={"capacity_handled": repository},
                )
                events = []
                for index in range(task_count):
                    event = EventEnvelope(
                        "platform.capacity", "TIA", {"task": f"task-{index}"},
                        f"capacity-{task_count}-{index}", event_id=f"evt-{task_count}-{index}",
                        occurred_at=now,
                    )
                    events.append(event)
                    self.assertTrue(runtime.publish(
                        event, idempotency_key=f"capacity:{task_count}:{index}",
                        available_at=now,
                    ))

                result = runtime.run_worker_once(limit=task_count, now=now)
                self.assertEqual(result.claimed, task_count)
                self.assertEqual(result.acknowledged, task_count)
                self.assertEqual(result.retried, 0)
                self.assertEqual(result.dead_lettered, 0)
                self.assertEqual(
                    connection.execute("SELECT COUNT(*) FROM capacity_handled").fetchone()[0],
                    task_count,
                )
                self.assertEqual(
                    connection.execute("SELECT COUNT(DISTINCT event_id) FROM capacity_handled").fetchone()[0],
                    task_count,
                )
                for event in events:
                    delivery = runtime.outbox.get(event.event_id)
                    self.assertEqual(delivery.status, EventStatus.ACKNOWLEDGED)
                    self.assertTrue(runtime.inbox.was_processed(runtime.worker.consumer_name, event.event_id))
                observations.append((task_count, result.acknowledged))
                connection.close()

        self.assertEqual(observations, [(level, level) for level in CAPACITY_LEVELS])


if __name__ == "__main__":
    unittest.main()
