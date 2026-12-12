"""PostgreSQL Foundation provider-usage overrun approval conformance."""
import os
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus,
    Business, Company, Employee, Group, IdentityStatus, PermissionDefinition,
    PermissionStatus, PrincipalIdentity,
)
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.repository import ApprovalRecord, ApprovalRequest, AuditEvent
from group_foundation.usage_overrun_approval import (
    FoundationProviderUsageOverrunApprovalVerifier, ProviderUsageOverrunApproval,
    UsageOverrunApprovalState, USAGE_OVERRUN_APPROVAL_ACTION,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")
OWNER = "OWNER-IDENTITY"
NOW = "2026-12-12T01:00:00+00:00"
EXPIRES = "2027-12-12T01:00:00+00:00"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationProviderUsageOverrunTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_overrun_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLFoundationWorkforceRepository(self.connection)

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def seed_org(self):
        self.repository.add_group(Group("GRP-001", "Group One"))
        self.repository.add_company(Company("CO-001", "GRP-001", "Company One", "active"))
        self.repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "Business One", "active"))
        for employee_id, name in (
            ("EMP-OWNER", "Owner"), ("EMP-REQUEST", "Requester"),
            ("EMP-PREP", "Preparer"), ("EMP-REVIEW", "Reviewer"),
        ):
            self.repository.add_employee(Employee(employee_id, name, "human"))
        self.repository.add_identity(PrincipalIdentity(
            OWNER, "EMP-OWNER", "human", IdentityStatus.ACTIVE,
        ))

    @staticmethod
    def request(status=ApprovalRequestStatus.DRAFT, *, reviewer_id=None,
                reviewer_outcome=None, approver_id=None):
        return ApprovalRequest(
            request_id="REQ-OVERRUN", action=USAGE_OVERRUN_APPROVAL_ACTION,
            scope_key="business:BUS-001", requester_id="EMP-REQUEST",
            preparer_id="EMP-PREP", status=status, reviewer_id=reviewer_id,
            reviewer_outcome=reviewer_outcome, approver_id=approver_id,
            decision_reason="Provider usage overrun", evidence_refs=("D03-RECEIPT-001",),
            created_at=NOW, updated_at=NOW,
        )

    @staticmethod
    def artifact():
        return ProviderUsageOverrunApproval(
            artifact_id="OVERRUN-001", approval_request_id="REQ-OVERRUN",
            group_id="GRP-001", company_id="CO-001", business_id="BUS-001",
            case_id="CASE-001", reservation_id="RES-001", task_id="TASK-001",
            executor_role_id="ROLE-TIA", provider_id="provider-local",
            provider_contract_version="v1", service_id="research",
            tool_id="search", tool_contract_version="v1", tool_contract_ref="contract:search:v1",
            idempotency_key="idem-001", payload_digest="a" * 64, receipt_digest="b" * 64,
            reserved_units=10, reserved_cost="1.00", actual_units=12, actual_cost="1.20",
            approved_max_units=15, approved_max_cost="2.00", currency="USD",
            created_at=NOW, expires_at=EXPIRES,
        )

    def seed_approval_facts(self):
        self.repository.add_permission_definition(PermissionDefinition(
            USAGE_OVERRUN_APPROVAL_ACTION, "Provider usage overrun approval",
            True, PermissionStatus.DRAFT, OWNER,
        ))
        self.repository.update_permission_definition(PermissionDefinition(
            USAGE_OVERRUN_APPROVAL_ACTION, "Provider usage overrun approval",
            True, PermissionStatus.ACTIVE, OWNER,
        ))
        self.repository.add_authority_rule(ApprovalAuthorityRule(
            "RULE-OVERRUN", USAGE_OVERRUN_APPROVAL_ACTION, "business:BUS-001",
            "OWNER_ONLY", True, AuthorityRuleStatus.ACTIVE, OWNER,
        ))

    def test_create_read_update_and_revoke_exact_artifact_after_owner_approval(self):
        self.seed_org()
        self.repository.add_approval_request(self.request())
        artifact = self.artifact()
        self.repository.add_provider_usage_overrun_approval(artifact)
        self.connection.commit()
        self.assertEqual(artifact, self.repository.get_provider_usage_overrun_approval("OVERRUN-001"))

        self.seed_approval_facts()
        approved_request = self.request(
            ApprovalRequestStatus.APPROVED, reviewer_id="EMP-REVIEW",
            reviewer_outcome="approved", approver_id=OWNER,
        )
        self.repository.update_approval_request(approved_request)
        self.repository.add_approval(ApprovalRecord(
            "approval:REQ-OVERRUN", USAGE_OVERRUN_APPROVAL_ACTION,
            "business:BUS-001", OWNER, True, "EMP-PREP", "EMP-REVIEW",
        ))
        approved = replace(artifact, state=UsageOverrunApprovalState.APPROVED)
        self.repository.update_provider_usage_overrun_approval(approved)
        self.connection.commit()
        self.assertEqual(approved, self.repository.get_provider_usage_overrun_approval("OVERRUN-001"))

        verifier = FoundationProviderUsageOverrunApprovalVerifier(self.repository, owner_id=OWNER)
        self.assertTrue(verifier.verify(
            "OVERRUN-001", expected=approved,
            now=datetime(2026, 12, 12, 2, 0, tzinfo=timezone.utc),
        ))

        revoked = replace(
            approved, state=UsageOverrunApprovalState.REVOKED,
            revoked_at="2026-12-12T03:00:00+00:00", revocation_reason="Provider terms changed",
        )
        self.repository.update_provider_usage_overrun_approval(revoked)
        self.connection.commit()
        self.assertEqual(UsageOverrunApprovalState.REVOKED,
                         self.repository.get_provider_usage_overrun_approval("OVERRUN-001").state)
        self.assertFalse(verifier.verify("OVERRUN-001", expected=revoked))

    def test_add_requires_exact_draft_business_request_and_new_pending_state(self):
        self.seed_org()
        self.repository.add_approval_request(self.request())
        self.connection.commit()
        artifact = self.artifact()
        with self.assertRaises(DuplicateRecordError):
            with self.connection.transaction():
                self.repository.add_provider_usage_overrun_approval(artifact)
                self.repository.add_provider_usage_overrun_approval(artifact)
        self.connection.rollback()

        wrong_scope = replace(artifact, artifact_id="OVERRUN-WRONG", company_id="CO-OTHER")
        with self.assertRaises(InvalidRecordError):
            with self.connection.transaction():
                self.repository.add_provider_usage_overrun_approval(wrong_scope)
        self.connection.rollback()

        approved_new = replace(artifact, artifact_id="OVERRUN-APPROVED",
                               state=UsageOverrunApprovalState.APPROVED)
        with self.assertRaises(InvalidRecordError):
            with self.connection.transaction():
                self.repository.add_provider_usage_overrun_approval(approved_new)
        self.connection.rollback()

    def test_activation_fails_closed_without_complete_owner_approval_facts(self):
        self.seed_org()
        self.repository.add_approval_request(self.request())
        artifact = self.artifact()
        self.repository.add_provider_usage_overrun_approval(artifact)
        self.connection.commit()
        with self.assertRaises(InvalidRecordError):
            with self.connection.transaction():
                self.repository.update_provider_usage_overrun_approval(
                    replace(artifact, state=UsageOverrunApprovalState.APPROVED)
                )
        self.connection.rollback()
        self.assertEqual(UsageOverrunApprovalState.PENDING,
                         self.repository.get_provider_usage_overrun_approval("OVERRUN-001").state)
        self.connection.commit()

    def test_permission_catalogue_update_and_missing_record(self):
        self.seed_org()
        self.repository.add_permission_definition(PermissionDefinition(
            "tia.test.permission", "Draft", False, PermissionStatus.DRAFT, OWNER,
        ))
        updated = PermissionDefinition(
            "tia.test.permission", "Active permission", True, PermissionStatus.ACTIVE, OWNER,
        )
        self.repository.update_permission_definition(updated)
        self.connection.commit()
        self.assertEqual(updated, self.repository.get_permission_definition("tia.test.permission"))
        with self.assertRaises(RecordNotFoundError):
            with self.connection.transaction():
                self.repository.update_permission_definition(PermissionDefinition(
                    "missing.permission", "Missing", False, PermissionStatus.DRAFT, OWNER,
                ))
        self.connection.rollback()

    def test_overrun_and_audit_share_one_unit_of_work_rollback(self):
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={
                "foundation": self.repository,
                "overrun_store": self.repository.provider_usage_overrun_store,
                "audit": self.repository.audit_store,
            },
        )
        outcome = None
        with self.assertRaises(RuntimeError):
            with uow.transaction() as outcome:
                self.seed_org()
                self.repository.add_approval_request(self.request())
                self.repository.add_provider_usage_overrun_approval(self.artifact())
                self.repository.append_audit(AuditEvent(
                    "AUD-OVERRUN-ROLLBACK", OWNER, "provider.usage.overrun.create",
                    "provider_usage_overrun_approval", "OVERRUN-001",
                    "business:BUS-001", "created", "", NOW, "corr-overrun",
                ))
                raise RuntimeError("force rollback")
        self.assertEqual("ROLLED_BACK", outcome.outcome.value)
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM approval_requests WHERE request_id='REQ-OVERRUN'"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM provider_usage_overrun_approvals"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE event_id='AUD-OVERRUN-ROLLBACK'"
        ).fetchone()[0])
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
