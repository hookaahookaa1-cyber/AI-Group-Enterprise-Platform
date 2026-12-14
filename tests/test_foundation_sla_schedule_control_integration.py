import sqlite3
import time
import unittest
from datetime import datetime, timezone

from ai_group_platform.authorized_service import AuthorizedPlatformCommandService
from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.events import SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher
from ai_group_platform.scheduler import MisfirePolicy, RecurringSchedule, RecurringScheduler
from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.request_boundary import RequestAuthenticationGuard
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, PermissionGrant


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims
    def verify(self, credential):
        if credential != "integration-test-credential":
            raise ValueError("invalid credential")
        return self.claims


class FoundationScheduleControlIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.foundation = InMemoryRegistryRepository()
        self.foundation.add_group(Group("GRP-1", "Group"))
        self.foundation.add_company(Company("CO-1", "GRP-1", "Company 1", "active"))
        self.foundation.add_company(Company("CO-2", "GRP-1", "Company 2", "active"))
        self.foundation.add_business(Business("BUS-1", "GRP-1", "CO-1", "Business 1", "active"))
        self.foundation.add_business(Business("BUS-2", "GRP-1", "CO-2", "Business 2", "active"))
        self.foundation.add_employee(Employee("EMP-OPS", "Operations Reviewer"))
        self.foundation.add_role(JobRole("ROLE-OPS", "Operations", None))
        self.foundation.add_identity(PrincipalIdentity(
            "ID-OPS", "EMP-OPS", "human", IdentityStatus.ACTIVE,
        ))
        self.foundation.add_assignment(Assignment(
            "ASN-OPS", "EMP-OPS", "ROLE-OPS",
            Scope("GRP-1", company_id="CO-1"),
            AssignmentStatus.ACCEPTED,
        ))
        for permission in (
            "platform.schedule.manage",
            "platform.schedule.audit.read",
        ):
            self.foundation.add_permission_definition(PermissionDefinition(
                permission, "Test schedule control permission", False,
                PermissionStatus.ACTIVE, "OWNER",
            ))
            self.foundation.add_role_permission(RolePermissionGrant(
                "RPM-" + permission, "ROLE-OPS", permission,
                Scope("GRP-1", company_id="CO-1"), "OWNER", True,
            ))
            self.foundation.add_grant(PermissionGrant(
                "GRANT-" + permission, "EMP-OPS", permission, "BUS-1", "OWNER", True,
            ))

        now_epoch = int(time.time())
        self.foundation_app = FoundationApplication(
            self.foundation,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-ops", "platform-api",
                now_epoch - 60, now_epoch + 3600, now_epoch - 30,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="platform-api",
        )
        self.foundation_app.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-ops", "ID-OPS", "EMP-OPS",
        ))
        self.guard = RequestAuthenticationGuard(self.foundation_app)
        self.request = self.guard.authenticate("integration-test-credential")

        self.db = sqlite3.connect(":memory:")
        outbox = SQLiteEventOutbox(self.db)
        contracts = EventContractRegistry()
        contracts.register(EventContract(
            "platform.test.tick", 1, {"task": JsonKind.STRING},
        ))
        scheduler = RecurringScheduler(ContractAwarePublisher(contracts, outbox))
        self.runtime = type("Runtime", (), {"scheduler": scheduler})()
        self.service = AuthorizedPlatformCommandService(
            self.runtime, self.guard, self.foundation_app,
            clock=lambda: datetime(2026, 11, 29, 12, tzinfo=timezone.utc),
        )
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

    def test_real_foundation_authorizes_control_and_audit_reads_for_assigned_business(self):
        self.assertTrue(self.service.set_schedule_enabled(
            self.request, "SCH-1", "BUS-1", enabled=True,
            reason_code="TEST_OWNER_POLICY", idempotency_key="enable-1",
        ))
        status = self.service.get_schedule_status(self.request, "SCH-1", "BUS-1")
        history = self.service.list_schedule_control_history(
            self.request, "SCH-1", "BUS-1", limit=10,
        )
        self.assertTrue(status.enabled)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].actor_id, "EMP-OPS")
        allowed = [event.action for event in self.foundation.audit_events if event.outcome == "allowed"]
        self.assertIn("platform.schedule.manage", allowed)
        self.assertIn("platform.schedule.audit.read", allowed)

    def test_foundation_company_assignment_and_grant_block_other_business(self):
        with self.assertRaises(AccessDeniedError):
            self.service.set_schedule_enabled(
                self.request, "SCH-2", "BUS-2", enabled=True,
                reason_code="CROSS_COMPANY", idempotency_key="wrong-company",
            )
        self.assertEqual(self.enabled("SCH-2"), 0)

    def test_suspended_foundation_identity_cannot_change_schedule(self):
        self.foundation.update_identity(PrincipalIdentity(
            "ID-OPS", "EMP-OPS", "human", IdentityStatus.SUSPENDED,
        ))
        with self.assertRaises(AccessDeniedError):
            self.service.set_schedule_enabled(
                self.request, "SCH-1", "BUS-1", enabled=True,
                reason_code="SUSPENDED", idempotency_key="suspended",
            )
        self.assertEqual(self.enabled("SCH-1"), 0)
        self.assertEqual(self.foundation.audit_events[-1].outcome, "denied")


if __name__ == "__main__":
    unittest.main()
