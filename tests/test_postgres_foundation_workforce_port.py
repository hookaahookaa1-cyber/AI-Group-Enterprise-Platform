"""PostgreSQL Foundation workforce port conformance."""
import os
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.models import Scope
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.postgres_authorization_read_store import (
    PostgreSQLFoundationScopedAuthorizationStore,
)
from group_foundation.repository import AuditEvent
from group_operating_systems.workforce.postgres_agent_repository import (
    PostgreSQLAgentCapabilityRepository,
)
from tia.agents.foundation_workforce_port import FoundationWorkerDirectoryRecord
from tia.agents.postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort


DSN = os.environ.get("TIA_POSTGRES_DSN")
OWNER = "OWNER-PRINCIPAL"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationWorkforcePortTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_workforce_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.authorization_store = PostgreSQLFoundationScopedAuthorizationStore(self.connection)
        self.port = PostgreSQLFoundationWorkforcePort(self.connection)
        self._seed()

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def _seed(self):
        self.connection.execute("INSERT INTO groups(group_id,name) VALUES ('GRP-001','Group One')")
        self.connection.execute(
            "INSERT INTO companies(company_id,group_id,name,operating_status) "
            "VALUES ('CO-001','GRP-001','Company One','active')"
        )
        self.connection.execute(
            "INSERT INTO businesses(business_id,group_id,company_id,name,operating_status) "
            "VALUES ('BUS-001','GRP-001','CO-001','Business One','active')"
        )
        self.connection.execute("INSERT INTO departments(department_id,name) VALUES ('DEP-001','Trade')")
        self.connection.execute(
            "INSERT INTO employees(employee_id,name,workforce_type) "
            "VALUES ('EMP-001','Agent One','virtual')"
        )
        self.connection.execute(
            "INSERT INTO job_roles(role_id,title,department_id) "
            "VALUES ('ROLE-001','Trade Analyst','DEP-001')"
        )
        self.connection.execute(
            """INSERT INTO assignments
               (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
               VALUES ('ASN-001','EMP-001','ROLE-001','GRP-001','CO-001','BUS-001','accepted')"""
        )
        self.connection.execute(
            """INSERT INTO principal_identities(identity_id,employee_id,principal_type,status)
               VALUES ('IDENT-001','EMP-001','virtual_agent','active')"""
        )
        self.connection.commit()

    def test_directory_record_and_stable_principal_reference(self):
        record = self.port.get_worker_directory_record("EMP-001")
        self.assertIsInstance(record, FoundationWorkerDirectoryRecord)
        self.assertEqual("virtual", record.workforce_type)
        self.assertEqual(("IDENT-001",), tuple(x.identity_id for x in record.identities))
        self.assertEqual("principal:IDENT-001", self.port.resolve_principal_ref("EMP-001"))
        self.assertIsNone(self.port.get_worker_directory_record("EMP-MISSING"))
        with self.assertRaises(LookupError):
            self.port.resolve_principal_ref("EMP-MISSING")
        self.assertEqual(0, self.connection.info.transaction_status)

    def test_exact_business_assignment_requires_one_active_allowed_role(self):
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.assertTrue(self.port.has_active_assignment(
            "EMP-001", scope=scope, allowed_role_ids=("ROLE-001",),
        ))
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001", scope=scope, allowed_role_ids=("ROLE-OTHER",),
        ))
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001", scope=Scope("GRP-OTHER", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001", scope=Scope("GRP-001"), allowed_role_ids=("ROLE-001",),
        ))

    def test_list_active_business_scopes_returns_only_unique_exact_assignment(self):
        expected = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-001", role_id="ROLE-001"),
            (expected,),
        )
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-001", role_id="ROLE-OTHER"),
            (),
        )
        self.connection.execute(
            """INSERT INTO assignments
               (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
               VALUES ('ASN-002','EMP-001','ROLE-001','GRP-001','CO-001','BUS-001','accepted')"""
        )
        self.connection.commit()
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-001", role_id="ROLE-001"),
            (),
        )

    def test_assignment_must_be_unique_and_active(self):
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.connection.execute(
            """INSERT INTO assignments
               (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
               VALUES ('ASN-002','EMP-001','ROLE-001','GRP-001','CO-001','BUS-001','accepted')"""
        )
        self.connection.commit()
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001", scope=scope, allowed_role_ids=("ROLE-001",),
        ))
        self.connection.execute("DELETE FROM assignments WHERE assignment_id='ASN-002'")
        self.connection.execute("UPDATE assignments SET status='cancelled' WHERE assignment_id='ASN-001'")
        self.connection.commit()
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001", scope=scope, allowed_role_ids=("ROLE-001",),
        ))

    def test_missing_identity_is_not_resolved_as_principal(self):
        self.connection.execute("INSERT INTO employees(employee_id,name,workforce_type) VALUES ('EMP-002','No Identity','virtual')")
        self.connection.commit()
        record = self.port.get_worker_directory_record("EMP-002")
        self.assertIsNotNone(record)
        self.assertEqual((), record.identities)
        with self.assertRaises(LookupError):
            self.port.resolve_principal_ref("EMP-002")

    def test_read_joins_caller_transaction_without_committing(self):
        with self.assertRaises(RuntimeError):
            with self.connection.transaction():
                self.connection.execute(
                    "UPDATE assignments SET status='suspended' WHERE assignment_id='ASN-001'"
                )
                self.assertFalse(self.port.has_active_assignment(
                    "EMP-001",
                    scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                    allowed_role_ids=("ROLE-001",),
                ))
                self.assertEqual(
                    self.port.list_active_business_scopes("EMP-001", role_id="ROLE-001"), (),
                )
                raise RuntimeError("force caller rollback")
        self.assertTrue(self.port.has_active_assignment(
            "EMP-001",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))

    def test_workforce_capability_and_audit_enlist_on_exact_same_connection(self):
        capability = PostgreSQLAgentCapabilityRepository(self.connection)
        audit = PostgreSQLFoundationAuditStore(self.connection)
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={
                "foundation_workforce": self.port,
                "agent_capability": capability,
                "foundation_audit": audit,
            },
        )
        with uow.transaction() as committed:
            self.connection.execute(
                "UPDATE assignments SET status='suspended' WHERE assignment_id='ASN-001'"
            )
            audit.append_audit(AuditEvent(
                "workforce-assignment-suspended", OWNER, "workforce.assignment.suspend",
                "assignment", "ASN-001", "business:BUS-001", "allowed", "",
                "2026-12-11T12:00:00+00:00", "corr-workforce-1",
            ))
        self.assertEqual("COMMITTED", committed.outcome.value)
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))
        self.connection.commit()

        with self.assertRaises(RuntimeError):
            with uow.transaction() as rolled_back:
                self.connection.execute(
                    "UPDATE assignments SET status='accepted' WHERE assignment_id='ASN-001'"
                )
                audit.append_audit(AuditEvent(
                    "workforce-assignment-reactivated", OWNER, "workforce.assignment.activate",
                    "assignment", "ASN-001", "business:BUS-001", "allowed", "",
                    "2026-12-11T12:30:00+00:00", "corr-workforce-2",
                ))
                raise RuntimeError("force coordinated rollback")
        self.assertEqual("ROLLED_BACK", rolled_back.outcome.value)
        self.assertFalse(self.port.has_active_assignment(
            "EMP-001",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id='workforce-assignment-reactivated'"
            ).fetchone()[0],
        )
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
