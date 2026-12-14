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
from group_foundation.application import FoundationApplication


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


class Foundation(FoundationApplication):
    def __init__(self, *, deny=False):
        super().__init__()
        self.deny = deny
        self.calls = []

    def check_business_access_as(self, context, *, permission, business_id):
        self.calls.append((context.principal.employee_id, permission, business_id))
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
        self.foundation = Foundation()
        self.service = AuthorizedPlatformCommandService(
            self.runtime, self.guard, self.foundation,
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
            reason_code="OWNER_APPROVED_TEST", idempotency_key="enable-1",
        ))
        self.assertEqual(self.enabled("SCH-1"), 1)
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=False,
            reason_code="TEST_COMPLETE", idempotency_key="disable-1",
        ))
        self.assertEqual(self.enabled("SCH-1"), 0)
        self.assertEqual(self.foundation.calls, [
            ("EMP-TRUSTED", "platform.schedule.manage", "BUS-1"),
            ("EMP-TRUSTED", "platform.schedule.manage", "BUS-1"),
        ])
        self.assertNotEqual(self.foundation.calls[0][0], self.request.actor_id)

    def test_schedule_from_another_business_cannot_be_mutated(self):
        self.assertFalse(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-2", enabled=True,
            reason_code="WRONG_SCOPE", idempotency_key="wrong-scope",
        ))
        self.assertEqual(self.enabled("SCH-1"), 0)
        self.assertEqual(self.enabled("SCH-2"), 0)

    def test_denied_permission_prevents_schedule_state_change(self):
        self.foundation.deny = True
        with self.assertRaises(AccessDeniedError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
                reason_code="DENIED", idempotency_key="denied",
            )
        self.assertEqual(self.enabled("SCH-1"), 0)

    def test_invalid_commands_are_rejected_before_authentication(self):
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "", "BUS-1", enabled=True,
                reason_code="INVALID", idempotency_key="invalid-schedule",
            )
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=1,
                reason_code="INVALID", idempotency_key="invalid",
            )
        self.assertEqual(self.guard.calls, 0)
        self.assertEqual(self.foundation.calls, [])

    def test_control_action_is_audited_and_idempotent(self):
        kwargs = dict(
            enabled=True, reason_code="SCHEDULE_APPROVED",
            idempotency_key="stable-enable-key",
        )
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", **kwargs,
        ))
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", **kwargs,
        ))
        rows = self.db.execute(
            "SELECT actor_id,business_id,enabled,reason_code,idempotency_key "
            "FROM platform_schedule_control_actions WHERE schedule_id='SCH-1'"
        ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(tuple(rows[0]), (
            "EMP-TRUSTED", "BUS-1", 1, "SCHEDULE_APPROVED", "stable-enable-key",
        ))

    def test_idempotency_key_cannot_be_reused_for_a_different_control_request(self):
        self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=True,
            reason_code="FIRST", idempotency_key="one-key",
        )
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=False,
                reason_code="SECOND", idempotency_key="one-key",
            )
        self.assertEqual(self.enabled("SCH-1"), 1)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_schedule_control_actions WHERE schedule_id='SCH-1'"
        ).fetchone()[0], 1)

    def test_schedule_update_rolls_back_when_audit_insert_fails(self):
        self.db.execute("""
            CREATE TRIGGER reject_schedule_audit BEFORE INSERT
            ON platform_schedule_control_actions
            BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
                reason_code="FAILURE_TEST", idempotency_key="rollback-key",
            )
        self.assertEqual(self.enabled("SCH-1"), 0)

    def test_reason_and_idempotency_are_required_before_authentication(self):
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
                reason_code="", idempotency_key="key",
            )
        with self.assertRaises(ValueError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
                reason_code="VALID", idempotency_key="",
            )
        self.assertEqual(self.guard.calls, 0)


    def test_schedule_status_read_is_authorized_and_business_scoped(self):
        self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=True,
            reason_code="STATUS_READ_TEST", idempotency_key="status-read",
        )
        status = self.service.get_schedule_status(self.request, "SCH-1", "BUS-1")
        self.assertEqual(status.schedule_id, "SCH-1")
        self.assertEqual(status.business_id, "BUS-1")
        self.assertTrue(status.enabled)
        self.assertEqual(status.interval_seconds, 300)
        self.assertIsNone(self.service.get_schedule_status(
            self.request, "SCH-1", "BUS-2",
        ))
        self.assertEqual(self.foundation.calls[-2:], [
            ("EMP-TRUSTED", "platform.schedule.audit.read", "BUS-1"),
            ("EMP-TRUSTED", "platform.schedule.audit.read", "BUS-2"),
        ])

    def test_schedule_status_denial_prevents_store_read(self):
        self.foundation.deny = True
        with self.assertRaises(AccessDeniedError):
            self.service.get_schedule_status(self.request, "SCH-1", "BUS-1")
        self.assertEqual(self.guard.calls, 1)
        self.assertEqual(self.foundation.calls, [
            ("EMP-TRUSTED", "platform.schedule.audit.read", "BUS-1"),
        ])

    def test_schedule_control_history_is_authorized_bounded_and_business_scoped(self):
        self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=True,
            reason_code="AUDIT_READ_TEST", idempotency_key="audit-read-1",
        )
        history = self.service.list_schedule_control_history(
            self.request, "SCH-1", "BUS-1", limit=10,
        )
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].actor_id, "EMP-TRUSTED")
        self.assertEqual(history[0].reason_code, "AUDIT_READ_TEST")
        self.assertTrue(history[0].enabled)
        self.assertEqual(
            self.service.list_schedule_control_history(
                self.request, "SCH-1", "BUS-2", limit=10,
            ),
            (),
        )
        self.assertEqual(self.foundation.calls[-2:], [
            ("EMP-TRUSTED", "platform.schedule.audit.read", "BUS-1"),
            ("EMP-TRUSTED", "platform.schedule.audit.read", "BUS-2"),
        ])

    def test_schedule_control_history_denial_and_invalid_limit_fail_closed(self):
        self.foundation.deny = True
        with self.assertRaises(AccessDeniedError):
            self.service.list_schedule_control_history(
                self.request, "SCH-1", "BUS-1", limit=10,
            )
        self.foundation.deny = False
        calls_before = len(self.foundation.calls)
        with self.assertRaises(ValueError):
            self.service.list_schedule_control_history(
                self.request, "SCH-1", "BUS-1", limit=101,
            )
        self.assertEqual(len(self.foundation.calls), calls_before)


if __name__ == "__main__":
    unittest.main()
