"""PostgreSQL Foundation legal, reporting and approval-governance conformance."""
import os
import unittest
from dataclasses import replace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from group_foundation.models import (
    ApprovalAuthorityRule, ApprovalRequestStatus, AuthorityRuleStatus,
    Business, Company, Employee, Group, LegalEntity, ReportingRelationship,
)
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.postgres_governance_store import PostgreSQLFoundationGovernanceStore
from group_foundation.postgres_identity_stores import (
    PostgreSQLIdentityBindingStore, PostgreSQLIdentitySessionStore,
)
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.repository import ApprovalRecord, ApprovalRequest, AuditEvent
from group_foundation.trusted_identity import ExternalIdentityBinding, IdentitySession
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository


DSN = os.environ.get("TIA_POSTGRES_DSN")
OWNER = "OWNER-PRINCIPAL"
NOW = "2026-12-11T12:00:00+00:00"
EXPIRES = "2027-12-11T12:00:00+00:00"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationGovernanceStoreTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_governance_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLFoundationWorkforceRepository(self.connection)
        self.store = self.repository.governance_store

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
        self.repository.add_employee(Employee("EMP-MGR", "Manager", "human"))
        self.repository.add_employee(Employee("EMP-001", "Report", "virtual"))
        self.repository.add_employee(Employee("EMP-OWNER", "Owner", "human"))

    @staticmethod
    def request(request_id="REQ-001", *, status=ApprovalRequestStatus.SUBMITTED,
                scope_key="business:BUS-001"):
        return ApprovalRequest(
            request_id=request_id, action="finance.approve", scope_key=scope_key,
            requester_id="EMP-001", preparer_id="EMP-001", status=status,
            reviewer_id=None, reviewer_outcome=None, approver_id=None,
            decision_reason="Awaiting approval", evidence_refs=("D03-EVIDENCE-001", "D03-EVIDENCE-002"),
            created_at=NOW, updated_at=NOW,
        )

    @staticmethod
    def capability_profile():
        capability = AgentCapabilityEvidence(
            "tia.trade.research", "suite:capability-v1", "run:capability-001",
            ("D03-EVIDENCE-001",), AgentEvidenceStatus.VERIFIED, NOW, EXPIRES,
        )
        competency = AgentCompetencyEvidence(
            "trade.research", ProficiencyLevel.BASIC, "suite:competency-v1",
            "run:competency-001", ("D03-EVIDENCE-002",),
            AgentEvidenceStatus.VERIFIED, NOW, EXPIRES,
        )
        return AgentCapabilityProfile(
            employee_id="EMP-001", principal_ref="principal:IDENT-001",
            scope=__import__("group_foundation.models", fromlist=["Scope"]).Scope("GRP-001"),
            status=AgentCapabilityStatus.ACTIVE, capability_evidence=(capability,),
            tool_evidence=(), competencies=(competency,), supported_locales=("en", "ar"),
            max_concurrent_tasks=2, last_evaluated_at=NOW, updated_at=NOW,
            model_profile_ref="model-profile:trade-agent-v1", version=1,
        )

    def test_legal_entity_and_reporting_relationship_writes_enforce_parent_integrity(self):
        self.seed_org()
        self.store.add_legal_entity(LegalEntity(
            "LE-001", "CO-001", "Registered Company One", "Egypt", "D03-REG-EVIDENCE-001",
        ))
        self.store.add_reporting_relationship(ReportingRelationship(
            "REL-001", "EMP-MGR", "EMP-001", "GRP-001", "reports_to", True,
        ))
        self.connection.commit()
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM legal_entities WHERE legal_entity_id='LE-001'").fetchone()[0],
        )
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM reporting_relationships WHERE relationship_id='REL-001'").fetchone()[0],
        )
        with self.assertRaises(DuplicateRecordError):
            with self.connection.transaction():
                self.store.add_legal_entity(LegalEntity(
                    "LE-001", "CO-001", "Duplicate", "Egypt", "D03-REG-EVIDENCE-002",
                ))
        self.connection.commit()
        with self.assertRaises(RecordNotFoundError):
            with self.connection.transaction():
                self.store.add_legal_entity(LegalEntity(
                    "LE-MISSING", "CO-MISSING", "Missing Parent", "Egypt", "D03-REG-EVIDENCE-003",
                ))
        self.connection.rollback()
        with self.assertRaises(InvalidRecordError):
            with self.connection.transaction():
                self.store.add_reporting_relationship(ReportingRelationship(
                    "REL-SELF", "EMP-001", "EMP-001", "GRP-001", "reports_to", True,
                ))
        self.connection.rollback()

    def test_business_company_and_group_approval_requests_route_to_correct_tables(self):
        self.seed_org()
        self.store.add_approval_request(self.request("REQ-BUS"))
        self.store.add_approval_request(self.request("REQ-GRP", scope_key="group:GRP-001"))
        self.store.add_approval_request(self.request("REQ-CO", scope_key="company:CO-001"))
        self.connection.commit()
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM approval_requests WHERE request_id='REQ-BUS'"
        ).fetchone()[0])
        self.assertEqual(2, self.connection.execute(
            "SELECT COUNT(*) FROM scoped_approval_requests"
        ).fetchone()[0])
        company_group = self.connection.execute(
            "SELECT group_id FROM scoped_approval_requests WHERE request_id='REQ-CO'"
        ).fetchone()[0]
        self.assertEqual("GRP-001", company_group)
        self.connection.commit()

    def test_approval_verification_snapshot_reads_request_approval_rule_permission_and_owner(self):
        self.seed_org()
        self.repository.add_identity(__import__(
            "group_foundation.models", fromlist=["PrincipalIdentity", "IdentityStatus"]
        ).PrincipalIdentity("OWNER-IDENTITY", "EMP-OWNER", "human", __import__(
            "group_foundation.models", fromlist=["IdentityStatus"]
        ).IdentityStatus.ACTIVE))
        self.repository.add_permission_definition(__import__(
            "group_foundation.models", fromlist=["PermissionDefinition", "PermissionStatus"]
        ).PermissionDefinition("finance.approve", "Finance approval", True, __import__(
            "group_foundation.models", fromlist=["PermissionStatus"]
        ).PermissionStatus.ACTIVE, OWNER))
        rule = ApprovalAuthorityRule(
            "RULE-001", "finance.approve", "business:BUS-001", "owner",
            True, AuthorityRuleStatus.ACTIVE, OWNER,
        )
        self.store.add_authority_rule(rule)
        request = self.request()
        self.store.add_approval_request(request)
        self.repository.add_approval(ApprovalRecord(
            "approval:REQ-001", "finance.approve", "business:BUS-001",
            OWNER, True, preparer_id="EMP-001", reviewer_id="EMP-MGR",
        ))
        self.connection.commit()

        snapshot = self.store.get_approval_verification_snapshot(
            "REQ-001", action="finance.approve", scope_key="business:BUS-001", owner_id="OWNER-IDENTITY",
        )
        self.assertEqual("REQ-001", snapshot.request.request_id)
        self.assertEqual(("D03-EVIDENCE-001", "D03-EVIDENCE-002"), snapshot.request.evidence_refs)
        self.assertEqual("approval:REQ-001", snapshot.approval.approval_id)
        self.assertEqual("finance.approve", snapshot.permission.permission_id)
        self.assertEqual(("RULE-001",), tuple(item.rule_id for item in snapshot.authority_rules))
        self.assertEqual(frozenset({"EMP-OWNER"}), snapshot.owner_employee_ids)
        self.assertEqual(0, self.connection.info.transaction_status)

        updated_rule = replace(rule, status=AuthorityRuleStatus.RETIRED)
        self.store.update_authority_rule(updated_rule)
        updated_request = replace(
            request, status=ApprovalRequestStatus.APPROVED, reviewer_id="EMP-MGR",
            reviewer_outcome="reviewed", approver_id=OWNER,
            decision_reason="Approved", updated_at="2026-12-11T13:00:00+00:00",
        )
        self.store.update_approval_request(updated_request)
        self.connection.commit()
        updated = self.store.get_approval_verification_snapshot(
            "REQ-001", action="finance.approve", scope_key="business:BUS-001", owner_id="OWNER-IDENTITY",
        )
        self.assertEqual(ApprovalRequestStatus.APPROVED, updated.request.status)
        self.assertEqual(AuthorityRuleStatus.RETIRED, updated.authority_rules[0].status)
        self.connection.commit()

    def test_governance_records_share_one_uow_with_identity_session_capability_and_audit(self):
        binding = PostgreSQLIdentityBindingStore(self.connection)
        session = PostgreSQLIdentitySessionStore(self.connection)
        capability = PostgreSQLAgentCapabilityRepository(self.connection)
        audit = PostgreSQLFoundationAuditStore(self.connection)
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={
                "foundation_workforce": self.repository,
                "foundation_governance": self.store,
                "foundation_authorization": self.repository.authorization_store,
                "identity_binding": binding,
                "identity_session": session,
                "agent_capability": capability,
                "foundation_audit": audit,
            },
        )
        with self.assertRaises(RuntimeError):
            with uow.transaction() as outcome:
                self.seed_org()
                self.store.add_legal_entity(LegalEntity(
                    "LE-001", "CO-001", "Registered Company One", "Egypt", "D03-REG-EVIDENCE-001",
                ))
                self.store.add_reporting_relationship(ReportingRelationship(
                    "REL-001", "EMP-MGR", "EMP-001", "GRP-001", "reports_to", True,
                ))
                self.store.add_authority_rule(ApprovalAuthorityRule(
                    "RULE-001", "finance.approve", "business:BUS-001", "owner",
                    True, AuthorityRuleStatus.ACTIVE, OWNER,
                ))
                self.store.add_approval_request(self.request())
                binding.add(ExternalIdentityBinding(
                    "issuer", "subject", "PRINCIPAL-001", "EMP-001", True,
                ))
                session.create(IdentitySession(
                    "SESSION-001", "PRINCIPAL-001", "EMP-001", "issuer", "subject",
                    NOW, 1900000000, csrf_token_digest="csrf-digest",
                ))
                capability.create(self.capability_profile())
                audit.append_audit(AuditEvent(
                    "governance-uow-rollback", OWNER, "foundation.governance.create",
                    "approval_request", "REQ-001", "business:BUS-001", "allowed", "",
                    NOW, "corr-governance-uow",
                ))
                raise RuntimeError("force all-participant rollback")
        self.assertEqual("ROLLED_BACK", outcome.outcome.value)
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM legal_entities").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM reporting_relationships").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM approval_authority_rules").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM approval_requests").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM scoped_approval_requests").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM external_identity_bindings").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM group_agent_capability_profiles").fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE event_id='governance-uow-rollback'"
        ).fetchone()[0])
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
