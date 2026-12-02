import sqlite3
import unittest
from datetime import datetime, timezone

from ai_group_platform.events import EventEnvelope
from ai_group_platform.incidents import (
    IncidentSeverity, IncidentStatus, SQLiteIncidentRegistry,
)
from ai_group_platform.incident_workflow import IncidentApplicationService
from ai_group_platform.internal_notifications import (
    FoundationRoleQueueMembershipAdapter, InternalNotificationService, NotificationError,
    NotificationStatus, SQLiteInternalNotificationInbox,
)
from group_foundation.models import (Assignment, AssignmentStatus, Business, Company, Employee, Group, IdentityStatus, JobRole, PrincipalIdentity, Scope)
from group_foundation.repository import InMemoryRegistryRepository
from group_foundation.workforce_identity import FoundationActiveWorkforceAssignmentVerifier
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tasks.sla_incident_linkage import (
    SQLiteSLABreachIncidentInbox, SLABreachIncidentEventHandler,
)


def actor(employee="EMP-OPS"):
    return TrustedRequestContext(
        TrustedPrincipal("principal:"+employee,employee,"https://id.example","subject:"+employee),
        "2026-11-28T10:00:00+00:00","synthetic_test_fixture")


class Verifier:
    def verify(self,context): return context


class Authorizer:
    def __init__(self,denied=False): self.denied=denied; self.calls=[]
    def require_scope(self,employee,permission,scope):
        self.calls.append((employee,permission,scope))
        if self.denied: raise PermissionError("denied")


class Membership:
    def __init__(self,members=None): self.members=set({"EMP-OPS"} if members is None else members)
    def is_member(self,employee,role,scope):
        return employee in self.members and role=="D01_OPERATIONS_REVIEW"


class InternalNotificationAndIncidentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="COMP-001",business_id="BUS-001")
        self.incidents=SQLiteIncidentRegistry(self.db)
        self.incident_inbox=SQLiteSLABreachIncidentInbox(self.db)
        self.notifications=SQLiteInternalNotificationInbox(self.db)
        self.authorizer=Authorizer()
        self.now="2026-11-28T10:00:00+00:00"
        self.notification_service=InternalNotificationService(
            inbox=self.notifications,context_verifier=Verifier(),
            authorizer=self.authorizer,role_membership_verifier=Membership(),
            clock=lambda:self.now)
        self.incident_service=IncidentApplicationService(
            registry=self.incidents,context_verifier=Verifier(),
            authorizer=self.authorizer,clock=lambda:self.now)

    def tearDown(self): self.db.close()

    def event(self):
        return EventEnvelope(
            event_id="evt-sla-001",event_type="operations.sla.breach.confirmed",
            business_id="BUS-001",correlation_id="corr-001",schema_version=1,
            occurred_at=datetime(2026,11,28,10,0,tzinfo=timezone.utc),
            payload={"sla_id":"SLA-001","task_id":"TASK-001","group_id":"GROUP-001",
                "company_id":"COMP-001","business_id":"BUS-001","service_id":"OPS-SVC-001",
                "priority":"high","evidence_refs":["evidence://verified/001"],"sla_version":2})

    def test_incident_open_creates_idempotent_internal_role_queue_notification_atomically(self):
        handler=SLABreachIncidentEventHandler(
            incidents=self.incidents,inbox=self.incident_inbox,connection=self.db,
            clock=lambda:self.now,notifications=self.notifications)
        incident_id=handler.handle(self.event())
        self.assertEqual(incident_id,"INC-SLA-SLA-001")
        rows=self.notification_service.list_inbox(
            actor(),scope=self.scope,recipient_kind="ROLE_QUEUE",
            recipient_ref="D01_OPERATIONS_REVIEW")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0].incident_id,incident_id)
        self.assertEqual(rows[0].status,NotificationStatus.NEW)
        self.assertEqual(handler.handle(self.event()),incident_id)
        self.assertEqual(len(self.notification_service.list_inbox(
            actor(),scope=self.scope,recipient_kind="ROLE_QUEUE",
            recipient_ref="D01_OPERATIONS_REVIEW")),1)

    def test_notification_acknowledge_resolve_and_idempotency(self):
        handler=SLABreachIncidentEventHandler(
            incidents=self.incidents,inbox=self.incident_inbox,connection=self.db,
            clock=lambda:self.now,notifications=self.notifications)
        handler.handle(self.event())
        notification=self.notification_service.list_inbox(
            actor(),scope=self.scope,recipient_kind="ROLE_QUEUE",
            recipient_ref="D01_OPERATIONS_REVIEW")[0]
        acknowledged=self.notification_service.transition(
            actor(),notification.notification_id,scope=self.scope,
            target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            reason_code="REVIEW_ACCEPTED",idempotency_key="ack-001")
        self.assertEqual(acknowledged.version,2)
        replay=self.notification_service.transition(
            actor(),notification.notification_id,scope=self.scope,
            target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
            reason_code="REVIEW_ACCEPTED",idempotency_key="ack-001")
        self.assertEqual(replay.version,2)
        with self.assertRaisesRegex(NotificationError, "reused with a different request"):
            self.notification_service.transition(
                actor(),notification.notification_id,scope=self.scope,
                target=NotificationStatus.RESOLVED,expected_version=1,
                reason_code="DIFFERENT_ACTION",idempotency_key="ack-001")
        with self.assertRaisesRegex(NotificationError, "reused with a different request"):
            self.notification_service.transition(
                actor(),notification.notification_id,scope=self.scope,
                target=NotificationStatus.ACKNOWLEDGED,expected_version=1,
                reason_code="DIFFERENT_REASON",idempotency_key="ack-001")
        resolved=self.notification_service.transition(
            actor(),notification.notification_id,scope=self.scope,
            target=NotificationStatus.RESOLVED,expected_version=2,
            reason_code="INCIDENT_HANDLED",idempotency_key="resolve-001")
        self.assertEqual(resolved.status,NotificationStatus.RESOLVED)
        self.assertEqual(resolved.resolved_by,"EMP-OPS")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM platform_internal_notification_actions").fetchone()[0],2)

    def test_personal_inbox_and_role_membership_are_isolated(self):
        handler=SLABreachIncidentEventHandler(
            incidents=self.incidents,inbox=self.incident_inbox,connection=self.db,
            clock=lambda:self.now,notifications=self.notifications)
        handler.handle(self.event())
        with self.assertRaises(Exception):
            self.notification_service.list_inbox(
                actor(),scope=self.scope,recipient_kind="EMPLOYEE",recipient_ref="EMP-OTHER")
        membership=Membership(set())
        service=InternalNotificationService(inbox=self.notifications,
            context_verifier=Verifier(),authorizer=self.authorizer,
            role_membership_verifier=membership,clock=lambda:self.now)
        with self.assertRaises(Exception):
            service.list_inbox(actor(),scope=self.scope,recipient_kind="ROLE_QUEUE",
                recipient_ref="D01_OPERATIONS_REVIEW")
        wrong=Scope("GROUP-OTHER",company_id="COMP-OTHER",business_id="BUS-001")
        self.assertEqual(self.notification_service.list_inbox(actor(),scope=wrong,
            recipient_kind="ROLE_QUEUE",recipient_ref="D01_OPERATIONS_REVIEW"),())

    def test_incident_list_is_authorized_bounded_and_business_scoped(self):
        self.incidents.open_or_get(
            business_id="BUS-001", service_id="OPS-SVC-001",
            fingerprint="sla-breach:SLA-001", severity=IncidentSeverity.HIGH,
            reason_code="SLA_BREACH_CONFIRMED",
            incident_id="INC-001",
            occurred_at=datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
        )
        self.incidents.open_or_get(
            business_id="BUS-001", service_id="OPS-SVC-002",
            fingerprint="sla-breach:SLA-002", severity=IncidentSeverity.MEDIUM,
            reason_code="SLA_BREACH_CONFIRMED",
            incident_id="INC-002",
            occurred_at=datetime(2026, 11, 28, 10, 1, tzinfo=timezone.utc),
        )
        self.incidents.open_or_get(
            business_id="BUS-OTHER", service_id="OPS-SVC-003",
            fingerprint="sla-breach:SLA-003", severity=IncidentSeverity.CRITICAL,
            reason_code="SLA_BREACH_CONFIRMED",
            incident_id="INC-OTHER",
            occurred_at=datetime(2026, 11, 28, 10, 2, tzinfo=timezone.utc),
        )

        items = self.incident_service.list_active(actor(), scope=self.scope, limit=2)
        self.assertEqual([item.incident_id for item in items], ["INC-001", "INC-002"])
        self.assertEqual(
            self.authorizer.calls[-1],
            ("EMP-OPS", "operations.incident.read", self.scope),
        )
        self.assertNotIn("INC-OTHER", [item.incident_id for item in items])

        for invalid_limit in (0, 101, True):
            with self.assertRaises(ValueError):
                self.incident_service.list_active(
                    actor(), scope=self.scope, limit=invalid_limit,
                )

        self.authorizer.denied = True
        with self.assertRaises(PermissionError):
            self.incident_service.list_active(actor(), scope=self.scope)

    def test_incident_lifecycle_requires_trusted_scope_permission_and_reason(self):
        incident,_=self.incidents.open_or_get(
            business_id="BUS-001",service_id="OPS-SVC-001",
            fingerprint="sla-breach:SLA-002",severity=IncidentSeverity.HIGH,
            reason_code="SLA_BREACH_CONFIRMED",occurred_at=datetime(2026,11,28,10,0,tzinfo=timezone.utc))
        self.authorizer.denied=True
        with self.assertRaises(PermissionError):
            self.incident_service.transition(actor(),incident.incident_id,
                scope=self.scope,target=IncidentStatus.ACKNOWLEDGED,
                reason_code="REVIEW_STARTED")
        self.authorizer.denied=False
        ack=self.incident_service.transition(actor(),incident.incident_id,
            scope=self.scope,target=IncidentStatus.ACKNOWLEDGED,
            reason_code="REVIEW_STARTED")
        self.assertEqual(ack.acknowledged_by,"EMP-OPS")
        resolved=self.incident_service.transition(actor(),incident.incident_id,
            scope=self.scope,target=IncidentStatus.RESOLVED,
            reason_code="ROOT_CAUSE_FIXED")
        self.assertEqual(resolved.status,IncidentStatus.RESOLVED)
        history=self.incidents.history(incident.incident_id,business_id="BUS-001")
        self.assertEqual([e.action for e in history],["OPENED","ACKNOWLEDGED","RESOLVED"])


class ActiveAssignmentVerifier:
    def __init__(self, assignments):
        self.assignments = assignments
        self.calls = []

    def has_active_assignment(self, employee_id, *, scope, allowed_role_ids):
        self.calls.append((employee_id, scope, allowed_role_ids))
        return (employee_id, scope.group_id, scope.company_id, scope.business_id,
                allowed_role_ids[0]) in self.assignments


class FoundationRoleQueueMembershipAdapterTests(unittest.TestCase):
    def test_queue_membership_uses_exact_active_foundation_role_assignment(self):
        scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        verifier = ActiveAssignmentVerifier({
            ("EMP-OPS", "GROUP-001", "COMP-001", "BUS-001", "ROLE-OPS-REVIEW"),
        })
        adapter = FoundationRoleQueueMembershipAdapter(
            assignment_verifier=verifier,
            queue_role_ids={"D01_OPERATIONS_REVIEW": "ROLE-OPS-REVIEW"},
        )
        self.assertTrue(adapter.is_member("EMP-OPS", "D01_OPERATIONS_REVIEW", scope))
        self.assertFalse(adapter.is_member("EMP-OTHER", "D01_OPERATIONS_REVIEW", scope))
        self.assertFalse(adapter.is_member("EMP-OPS", "UNKNOWN_QUEUE", scope))
        self.assertEqual(verifier.calls[0][2], ("ROLE-OPS-REVIEW",))

    def test_queue_membership_does_not_cross_business_or_company_scope(self):
        scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")
        verifier = ActiveAssignmentVerifier({
            ("EMP-OPS", "GROUP-001", "COMP-001", "BUS-OTHER", "ROLE-OPS-REVIEW"),
            ("EMP-OPS", "GROUP-001", "COMP-OTHER", "BUS-001", "ROLE-OPS-REVIEW"),
        })
        adapter = FoundationRoleQueueMembershipAdapter(
            assignment_verifier=verifier,
            queue_role_ids={"D01_OPERATIONS_REVIEW": "ROLE-OPS-REVIEW"},
        )
        self.assertFalse(adapter.is_member("EMP-OPS", "D01_OPERATIONS_REVIEW", scope))

    def test_adapter_requires_explicit_mapping_and_assignment_source(self):
        with self.assertRaises(ValueError):
            FoundationRoleQueueMembershipAdapter(assignment_verifier=None,
                queue_role_ids={"D01_OPERATIONS_REVIEW": "ROLE-OPS-REVIEW"})
        with self.assertRaises(ValueError):
            FoundationRoleQueueMembershipAdapter(assignment_verifier=ActiveAssignmentVerifier(set()),
                queue_role_ids={})


class FailingNotificationInbox:
    def __init__(self, db):
        self.db = db

    def create_incident_notification(self, **kwargs):
        raise RuntimeError("synthetic notification persistence failure")


class InternalNotificationAtomicRecoveryTests(unittest.TestCase):
    def test_notification_failure_rolls_back_incident_and_inbox_then_replay_recovers(self):
        db = sqlite3.connect(":memory:")
        try:
            incidents = SQLiteIncidentRegistry(db)
            incident_inbox = SQLiteSLABreachIncidentInbox(db)
            notifications = SQLiteInternalNotificationInbox(db)
            failing_handler = SLABreachIncidentEventHandler(
                incidents=incidents, inbox=incident_inbox, connection=db,
                clock=lambda: "2026-11-28T10:00:00+00:00",
                notifications=FailingNotificationInbox(db),
            )
            with self.assertRaisesRegex(RuntimeError, "synthetic notification persistence failure"):
                failing_handler.handle(self._event())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM operations_sla_incident_inbox").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 0)

            recovered = SLABreachIncidentEventHandler(
                incidents=incidents, inbox=incident_inbox, connection=db,
                clock=lambda: "2026-11-28T10:01:00+00:00",
                notifications=notifications,
            )
            incident_id = recovered.handle(self._event())
            self.assertEqual(incident_id, "INC-SLA-SLA-001")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_incidents").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM operations_sla_incident_inbox").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM platform_internal_notifications").fetchone()[0], 1)
        finally:
            db.close()

    @staticmethod
    def _event():
        return EventEnvelope(
            event_id="evt-sla-recovery-001", event_type="operations.sla.breach.confirmed",
            business_id="BUS-001", correlation_id="corr-recovery-001", schema_version=1,
            occurred_at=datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
            payload={"sla_id":"SLA-001","task_id":"TASK-001","group_id":"GROUP-001",
                "company_id":"COMP-001","business_id":"BUS-001","service_id":"OPS-SVC-001",
                "priority":"high","evidence_refs":["evidence://verified/001"],"sla_version":2},
        )


class FoundationActiveWorkforceAssignmentVerifierTests(unittest.TestCase):
    def setUp(self):
        self.repository = InMemoryRegistryRepository()
        self.repository.add_group(Group("GROUP-001", "AI Group"))
        self.repository.add_company(Company("COMP-001", "GROUP-001", "Operating Company"))
        self.repository.add_business(Business("BUS-001", "GROUP-001", "COMP-001", "Operations"))
        self.repository.add_employee(Employee("EMP-OPS", "Operations reviewer"))
        self.repository.add_role(JobRole("ROLE-OPS-REVIEW", "Operations reviewer", None))
        self.repository.add_identity(PrincipalIdentity(
            "IDENTITY-OPS", "EMP-OPS", "human", IdentityStatus.ACTIVE,
        ))
        self.repository.add_assignment(Assignment(
            "ASSIGN-OPS", "EMP-OPS", "ROLE-OPS-REVIEW",
            Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001"),
            AssignmentStatus.ASSIGNED,
        ))
        self.verifier = FoundationActiveWorkforceAssignmentVerifier(self.repository)
        self.scope = Scope("GROUP-001", company_id="COMP-001", business_id="BUS-001")

    def test_active_identity_and_exact_role_assignment_authorize_queue_membership(self):
        self.assertTrue(self.verifier.has_active_assignment(
            "EMP-OPS", scope=self.scope, allowed_role_ids=("ROLE-OPS-REVIEW",),
        ))
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-OPS", scope=self.scope, allowed_role_ids=("ROLE-FINANCE",),
        ))

    def test_inactive_identity_and_nonactive_assignment_fail_closed(self):
        self.repository.identities["IDENTITY-OPS"] = PrincipalIdentity(
            "IDENTITY-OPS", "EMP-OPS", "human", IdentityStatus.SUSPENDED,
        )
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-OPS", scope=self.scope, allowed_role_ids=("ROLE-OPS-REVIEW",),
        ))
        self.repository.identities["IDENTITY-OPS"] = PrincipalIdentity(
            "IDENTITY-OPS", "EMP-OPS", "human", IdentityStatus.ACTIVE,
        )
        self.repository.assignments["ASSIGN-OPS"] = Assignment(
            "ASSIGN-OPS", "EMP-OPS", "ROLE-OPS-REVIEW",
            self.scope, AssignmentStatus.DRAFT,
        )
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-OPS", scope=self.scope, allowed_role_ids=("ROLE-OPS-REVIEW",),
        ))

    def test_company_business_and_group_isolation_are_enforced(self):
        other_scope = Scope("GROUP-001", company_id="COMP-OTHER", business_id="BUS-OTHER")
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-OPS", scope=other_scope, allowed_role_ids=("ROLE-OPS-REVIEW",),
        ))
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-UNKNOWN", scope=self.scope, allowed_role_ids=("ROLE-OPS-REVIEW",),
        ))
        self.assertFalse(self.verifier.has_active_assignment(
            "EMP-OPS", scope=self.scope, allowed_role_ids=(),
        ))



class NotificationIdempotencyMigrationTests(unittest.TestCase):
    def test_existing_action_ledger_is_migrated_without_losing_history(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("""CREATE TABLE platform_internal_notification_actions (
                action_id INTEGER PRIMARY KEY AUTOINCREMENT,
                notification_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                actor_employee_id TEXT NOT NULL,
                action TEXT NOT NULL,
                reason_code TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                resulting_version INTEGER NOT NULL,
                UNIQUE(notification_id,idempotency_key)
            )""")
            db.execute("""INSERT INTO platform_internal_notification_actions
                (notification_id,idempotency_key,actor_employee_id,action,reason_code,occurred_at,resulting_version)
                VALUES ('NTF-1','key-1','EMP-OPS','ACKNOWLEDGED','REVIEWED',
                        '2026-11-28T10:00:00+00:00',2)""")
            SQLiteInternalNotificationInbox(db)
            columns = {row[1] for row in db.execute(
                "PRAGMA table_info(platform_internal_notification_actions)"
            ).fetchall()}
            self.assertIn("request_digest", columns)
            row = db.execute("""SELECT actor_employee_id,action,reason_code,resulting_version,
                request_digest FROM platform_internal_notification_actions WHERE idempotency_key='key-1'""").fetchone()
            self.assertEqual(tuple(row), ("EMP-OPS","ACKNOWLEDGED","REVIEWED",2,None))
        finally:
            db.close()


if __name__=="__main__": unittest.main()
