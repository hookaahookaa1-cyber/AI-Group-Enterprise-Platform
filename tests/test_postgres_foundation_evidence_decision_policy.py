"""PostgreSQL Foundation evidence, decision, policy and audit-read conformance."""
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
from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore
from group_foundation.governance import (
    DecisionPolicyService, DecisionStatus, PolicyStatus,
)
from group_foundation.models import (
    Business, Company, Employee, EvidenceRecord, EvidenceStatus, Group,
    IdentityStatus, PrincipalIdentity,
)
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.repository import AuditEvent


DSN = os.environ.get("TIA_POSTGRES_DSN")
NOW = "2026-12-12T01:00:00+00:00"
OWNER = "OWNER-IDENTITY"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationEvidenceDecisionPolicyTests(unittest.TestCase):
    def setUp(self):
        # The composed Foundation PostgreSQL stores use positional row access.
        self.connection = psycopg.connect(DSN, row_factory=psycopg.rows.tuple_row)
        self.assertIsInstance(
            self.connection.execute("SELECT 1 AS value").fetchone(), tuple,
        )
        self.schema = "foundation_evidence_governance_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLFoundationWorkforceRepository(self.connection)
        self.service = DecisionPolicyService(self.repository, owner_id=OWNER)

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
        self.repository.add_employee(Employee("EMP-OWNER", "Owner", "human"))
        self.repository.add_employee(Employee("EMP-PREP", "Preparer", "human"))
        self.repository.add_employee(Employee("EMP-REVIEW", "Reviewer", "human"))
        self.repository.add_identity(PrincipalIdentity(
            OWNER, "EMP-OWNER", "human", IdentityStatus.ACTIVE,
        ))

    @staticmethod
    def evidence(evidence_id="EVD-001"):
        return EvidenceRecord(
            evidence_id=evidence_id, evidence_ref=f"d03:{evidence_id}",
            resource_type="decision", resource_id="DEC-001",
            filename="approval.pdf", declared_media_type="application/pdf",
            size_bytes=1024, sha256="a" * 64, storage_key=f"private/{evidence_id}",
            uploaded_by="EMP-PREP", status=EvidenceStatus.STORED_UNVERIFIED,
            created_at=NOW,
        )



    def test_evidence_registry_service_uses_postgres_read_ports_and_scoped_content(self):
        self.seed_org()
        content_store = InMemoryEvidenceContentStore()
        service = EvidenceRegistryService(self.repository, content_store)
        record = service.register(
            evidence_id="EVD-SERVICE-001", resource_type="business",
            resource_id="BUS-001", filename="proof.pdf",
            declared_media_type="application/pdf", content=b"synthetic evidence bytes",
            uploaded_by="EMP-PREP",
        )
        self.connection.commit()
        self.assertEqual(record, service.get("EVD-SERVICE-001"))
        self.assertTrue(service.check_integrity("EVD-SERVICE-001"))
        verified = service.verify_integrity("EVD-SERVICE-001", actor_id="EMP-PREP")
        self.assertEqual(EvidenceStatus.INTEGRITY_VERIFIED, verified.status)
        self.assertEqual((), service.list_orphaned_content_objects(
            resource_type="business", resource_id="BUS-001",
        ))
        self.connection.commit()

    def test_evidence_metadata_integrity_and_immutable_identity(self):
        self.seed_org()
        record = self.evidence()
        self.repository.add_evidence_record(record)
        self.connection.commit()
        self.assertEqual(record, self.repository.get_evidence_record("EVD-001"))

        verified = replace(
            record, status=EvidenceStatus.INTEGRITY_VERIFIED,
            verified_at=NOW, verification_note="Digest verified",
        )
        self.repository.update_evidence_record(verified)
        self.connection.commit()
        self.assertEqual(EvidenceStatus.INTEGRITY_VERIFIED,
                         self.repository.get_evidence_record("EVD-001").status)

        with self.assertRaises(InvalidRecordError):
            with self.connection.transaction():
                self.repository.update_evidence_record(replace(
                    verified, sha256="b" * 64,
                ))
        self.connection.commit()

        with self.assertRaises(DuplicateRecordError):
            with self.connection.transaction():
                self.repository.add_evidence_record(record)
        self.connection.commit()

        with self.assertRaises(RecordNotFoundError):
            with self.connection.transaction():
                self.repository.add_evidence_record(replace(
                    record, evidence_id="EVD-MISSING-UPLOADER",
                    evidence_ref="d03:missing-uploader",
                    storage_key="private/missing-uploader", uploaded_by="EMP-MISSING",
                ))
        self.connection.rollback()

    def test_decision_policy_service_uses_provider_neutral_postgres_reads_and_lifecycle(self):
        self.seed_org()
        decision = self.service.create_decision(
            decision_id="DEC-001", decision_type="commercial", scope_key="business:BUS-001",
            requester_id="EMP-PREP", preparer_id="EMP-PREP",
            content="Approve pilot opportunity", rationale="Initial assessment",
            evidence_refs=("d03:EVD-001",), linked_requirement_ids=("REQ-1",),
        )
        self.assertEqual(DecisionStatus.DRAFT, decision.status)
        submitted = self.service.transition_decision(
            "DEC-001", target=DecisionStatus.SUBMITTED, actor_id="EMP-PREP",
        )
        self.assertEqual(DecisionStatus.SUBMITTED, submitted.status)
        reviewed = self.service.transition_decision(
            "DEC-001", target=DecisionStatus.UNDER_REVIEW, actor_id="EMP-REVIEW",
        )
        self.assertEqual("EMP-REVIEW", reviewed.reviewer_id)
        approved = self.service.transition_decision(
            "DEC-001", target=DecisionStatus.APPROVED, actor_id=OWNER,
        )
        self.assertEqual(OWNER, approved.approver_id)
        self.assertEqual(("d03:EVD-001",), self.repository.get_decision("DEC-001").evidence_refs)

        policy = self.service.create_policy(
            policy_id="POL-001", title="Pilot authority policy", scope_key="company:CO-001",
            owner_id=OWNER, statement="Owner approval required",
            rationale="Reserved authority",
        )
        self.assertEqual(PolicyStatus.DRAFT, policy.status)
        active = self.service.transition_policy(
            "POL-001", target=PolicyStatus.ACTIVE, actor_id=OWNER,
        )
        self.assertEqual(PolicyStatus.ACTIVE, active.status)
        self.assertEqual(PolicyStatus.ACTIVE, self.repository.get_policy("POL-001").status)
        self.connection.commit()

        with self.assertRaises(InvalidRecordError):
            self.service.transition_decision(
                "DEC-001", target=DecisionStatus.REJECTED, actor_id=OWNER,
                rationale="Cannot transition an approved decision directly",
            )
        with self.assertRaises(InvalidRecordError):
            self.service.transition_policy(
                "POL-001", target=PolicyStatus.RETIRED, actor_id=OWNER,
            )
        self.connection.commit()

    def test_audit_history_filters_and_returns_stable_chronological_records(self):
        self.seed_org()
        audit = self.repository.audit_store
        events = (
            AuditEvent("AUD-002", "EMP-REVIEW", "decision.review", "decision", "DEC-001",
                       "business:BUS-001", "reviewed", "", "2026-12-12T02:00:00+00:00", "corr-1"),
            AuditEvent("AUD-001", "EMP-PREP", "decision.create", "decision", "DEC-001",
                       "business:BUS-001", "created", "", "2026-12-12T01:00:00+00:00", "corr-1"),
            AuditEvent("AUD-003", "OWNER", "policy.create", "policy", "POL-001",
                       "company:CO-001", "created", "", "2026-12-12T03:00:00+00:00", "corr-2"),
        )
        for event in events:
            audit.append_audit(event)
        self.connection.commit()

        self.assertEqual(
            ("AUD-001", "AUD-002"),
            tuple(item.event_id for item in audit.list_audit_events(correlation_id="corr-1")),
        )
        self.assertEqual(
            ("AUD-001", "AUD-002"),
            tuple(item.event_id for item in audit.list_audit_events(
                resource_type="decision", resource_id="DEC-001",
            )),
        )
        self.assertEqual(3, len(audit.list_audit_events()))
        self.connection.commit()

    def test_evidence_decision_policy_and_audit_rollback_as_one_unit_of_work(self):
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={
                "foundation_repository": self.repository,
                "evidence_governance": self.repository.evidence_governance_store,
                "foundation_audit": self.repository.audit_store,
            },
        )
        with self.assertRaises(RuntimeError):
            with uow.transaction() as outcome:
                self.seed_org()
                self.repository.add_evidence_record(self.evidence())
                decision = self.service.create_decision(
                    decision_id="DEC-ROLLBACK", decision_type="commercial",
                    scope_key="business:BUS-001", requester_id="EMP-PREP",
                    preparer_id="EMP-PREP", content="Temporary",
                    rationale="Rollback proof",
                )
                self.service.create_policy(
                    policy_id="POL-ROLLBACK", title="Temporary",
                    scope_key="group:GRP-001", owner_id=OWNER,
                    statement="Temporary", rationale="Rollback proof",
                )
                self.repository.append_audit(AuditEvent(
                    "AUD-ROLLBACK", OWNER, "foundation.rollback", "decision",
                    decision.decision_id, decision.scope_key, "allowed", "", NOW, "corr-rollback",
                ))
                raise RuntimeError("force coordinated rollback")
        self.assertEqual("ROLLED_BACK", outcome.outcome.value)
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM decisions").fetchone()[0])
        self.assertEqual(0, self.connection.execute("SELECT COUNT(*) FROM policies").fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE event_id='AUD-ROLLBACK'"
        ).fetchone()[0])
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
