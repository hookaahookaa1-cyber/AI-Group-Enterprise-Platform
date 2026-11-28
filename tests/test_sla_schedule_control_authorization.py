import sqlite3
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone

from ai_group_platform.authorized_service import AuthorizedPlatformCommandService
from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import MisfirePolicy, RecurringSchedule, RecurringScheduler
from group_foundation.errors import AccessDeniedError


class Principal:
    employee_id = "EMP-TRUSTED"


class Context:
    principal = Principal()


class RequestGuard:
    def __init__(self):
        self.calls = 0

    @contextmanager
    def bind(self, request):
        self.calls += 1
        yield Context()


class AccessController:
    def __init__(self, *, deny=False):
        self.deny = deny
        self.calls = []

    def require(self, actor_id, permission, business_id):
        self.calls.append((actor_id, permission, business_id))
        if self.deny:
            raise AccessDeniedError("denied")


class AuthorizedScheduleControlAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        outbox = SQLiteEventOutbox(self.db)
        contracts = EventContractRegistry()
        contracts.register(EventContract(
            "platform.test.tick", 1, {"task": JsonKind.STRING},
        ))
        publisher = ContractAwarePublisher(contracts, outbox)
        scheduler = RecurringScheduler(publisher)
        self.runtime = type("Runtime", (), {"scheduler": scheduler})()
        self.guard = RequestGuard()
        self.access = AccessController()
        self.service = AuthorizedPlatformCommandService(
            self.runtime, self.guard, self.access,
        )
        self.request = type("Request", (), {"actor_id": "UNTRUSTED-SPOOF"})()
        now = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
        for schedule_id, business_id in (("SCH-1", "BUS-1"), ("SCH-2", "BUS-2")):
            scheduler.create(RecurringSchedule(
                schedule_id, business_id, "platform.test.tick", {"task": "scan"},
                "corr-" + schedule_id, 300, now,
                misfire_policy=MisfirePolicy.COALESCE,
            ), enabled=False)

    def tearDown(self):
        self.db.close()

    def enabled(self, schedule_id):
        return self.db.execute(
            "SELECT enabled FROM platform_recurring_schedules WHERE schedule_id=?",
            (schedule_id,),
        ).fetchone()[0]

    def test_enable_and_disable_require_trusted_actor_and_exact_business_scope(self):
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=True,
        ))
        self.assertEqual(self.enabled("SCH-1"), 1)
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=False,
        ))
        self.assertEqual(self.enabled("SCH-1"), 0)
        self.assertEqual(self.access.calls, [
            ("EMP-TRUSTED", "platform.schedule.manage", "BUS-1"),
            ("EMP-TRUSTED", "platform.schedule.manage", "BUS-1"),
        ])
        self.assertNotEqual(self.access.calls[0][0], self.request.actor_id)

    def test_schedule_from_another_business_cannot_be_mutated(self):
        self.assertFalse(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-2", enabled=True,
        ))
        self.assertEqual(self.enabled("SCH-1"), 0)
        self.assertEqual(self.enabled("SCH-2"), 0)

    def test_denied_permission_prevents_schedule_state_change(self):
        self.access.deny = True
        with self.assertRaises(AccessDeniedError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
            )
        self.assertEqual(self.enabled("SCH-1"), 0)

    def test_invalid_commands_are_rejected_before_authentication(self):
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "", "BUS-1", enabled=True,
            )
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=1,
            )
        self.assertEqual(self.guard.calls, 0)
        self.assertEqual(self.access.calls, [])


if __name__ == "__main__":
    unittest.main()
