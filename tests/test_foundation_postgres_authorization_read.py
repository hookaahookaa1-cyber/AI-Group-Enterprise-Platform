"""PostgreSQL Foundation scoped authorization read-port conformance."""
import os
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.access_control import AccessController
from group_foundation.errors import AccessDeniedError, AuditAppendNotConfirmedError, RecordNotFoundError
from group_foundation.postgres_authorization_read_store import (
    PostgreSQLFoundationScopedAuthorizationStore,
)
from group_foundation.models import Scope


DSN = os.environ.get("TIA_POSTGRES_DSN")
OWNER = "OWNER-PRINCIPAL"
EMPLOYEE = "EMP-001"
PERMISSION = "tia.request.read"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationAuthorizationReadTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_authz_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.store = PostgreSQLFoundationScopedAuthorizationStore(self.connection)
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
        self.connection.execute(
            """INSERT INTO permission_catalog
               (permission_id,description,owner_reserved,status,approved_by)
               VALUES (%s,'Read TIA request',FALSE,'active',%s)""",
            (PERMISSION, OWNER),
        )
        self.connection.execute(
            """INSERT INTO role_permission_grants
               (mapping_id,role_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES ('RPM-001','ROLE-001',%s,'GRP-001','CO-001','BUS-001',%s,TRUE)""",
            (PERMISSION, OWNER),
        )
        self.connection.execute(
            """INSERT INTO scoped_permission_grants
               (grant_id,subject_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES ('SGR-001','EMP-001',%s,'GRP-001','CO-001','BUS-001',%s,TRUE)""",
            (PERMISSION, OWNER),
        )
        self.connection.commit()

    def test_snapshot_reads_all_authorization_facts_in_one_statement(self):
        snapshot = self.store.get_scope_authorization_snapshot(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            owner_id=OWNER,
        )
        self.assertTrue(snapshot.scope_exists)
        self.assertTrue(snapshot.employee_exists)
        self.assertEqual(PERMISSION, snapshot.permission_definition.permission_id)
        self.assertEqual(("ASN-001",), tuple(x.assignment_id for x in snapshot.assignments))
        self.assertEqual(("ROLE-001",), tuple(x.role_id for x in snapshot.roles))
        self.assertEqual(("RPM-001",), tuple(x.mapping_id for x in snapshot.role_permissions))
        self.assertEqual(("SGR-001",), tuple(x.grant_id for x in snapshot.scoped_grants))
        self.assertEqual("IDENT-001", snapshot.identity.identity_id)
        self.assertFalse(snapshot.owner_approval_exists)
        self.assertEqual(0, self.connection.info.transaction_status)

    def test_access_controller_uses_postgres_snapshot_and_same_connection_audit(self):
        controller = AccessController(self.store, owner_id=OWNER)
        controller.require_scope(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.assertEqual(
            1, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE action=%s AND outcome='allowed'",
                (PERMISSION,),
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_owner_reserved_permission_requires_exact_scope_approval(self):
        self.connection.execute(
            """INSERT INTO permission_catalog
               (permission_id,description,owner_reserved,status,approved_by)
               VALUES ('group.finance.approve','Finance approval',TRUE,'active',%s)""",
            (OWNER,),
        )
        self.connection.execute(
            """INSERT INTO role_permission_grants
               (mapping_id,role_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES ('RPM-FIN','ROLE-001','group.finance.approve','GRP-001',NULL,NULL,%s,TRUE)""",
            (OWNER,),
        )
        self.connection.execute(
            """INSERT INTO scoped_permission_grants
               (grant_id,subject_id,permission,group_id,company_id,business_id,approved_by,active)
               VALUES ('SGR-FIN','EMP-001','group.finance.approve','GRP-001',NULL,NULL,%s,TRUE)""",
            (OWNER,),
        )
        self.connection.execute(
            """INSERT INTO assignments
               (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
               VALUES ('ASN-GROUP','EMP-001','ROLE-001','GRP-001',NULL,NULL,'accepted')"""
        )
        self.connection.commit()

        controller = AccessController(self.store, owner_id=OWNER)
        with self.assertRaises(AccessDeniedError):
            controller.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))

        self.connection.execute(
            """INSERT INTO scoped_approvals
               (approval_id,action,scope_key,group_id,company_id,approver_id,approved)
               VALUES ('APR-FIN','group.finance.approve','group:GRP-001','GRP-001',NULL,%s,TRUE)""",
            (OWNER,),
        )
        self.connection.commit()
        snapshot = self.store.get_scope_authorization_snapshot(
            EMPLOYEE, "group.finance.approve", Scope("GRP-001"), owner_id=OWNER,
        )
        self.assertTrue(snapshot.owner_approval_exists)
        controller.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))

    def test_inactive_identity_and_missing_scope_fail_closed(self):
        controller = AccessController(self.store, owner_id=OWNER)
        self.connection.execute(
            "UPDATE principal_identities SET status='suspended' WHERE employee_id=%s",
            (EMPLOYEE,),
        )
        self.connection.commit()
        with self.assertRaises(AccessDeniedError):
            controller.require_scope(
                EMPLOYEE, PERMISSION,
                Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                allow_staged=True,
            )
        with self.assertRaises(RecordNotFoundError):
            controller.require_scope(EMPLOYEE, PERMISSION, Scope("GRP-MISSING"))

    def test_read_joins_caller_transaction_and_never_commits_it(self):
        with self.assertRaises(RuntimeError):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO groups(group_id,name) VALUES ('GRP-TEMP','Temporary')"
                )
                snapshot = self.store.get_scope_authorization_snapshot(
                    "EMP-MISSING", "permission.missing", Scope("GRP-TEMP"), owner_id=OWNER,
                )
                self.assertTrue(snapshot.scope_exists)
                raise RuntimeError("force caller rollback")
        after = self.store.get_scope_authorization_snapshot(
            "EMP-MISSING", "permission.missing", Scope("GRP-TEMP"), owner_id=OWNER,
        )
        self.assertFalse(after.scope_exists)

    def test_allowed_authorization_stages_audit_inside_caller_transaction_and_commits_with_operation(self):
        controller = AccessController(self.store, owner_id=OWNER)
        with self.connection.transaction():
            controller.require_scope(
                EMPLOYEE, PERMISSION,
                Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                allow_staged=True,
            )
            self.connection.execute(
                "INSERT INTO departments(department_id,name) VALUES ('DEP-STAGED','Staged Operation')"
            )
        audit_count = self.connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE action=%s AND outcome='allowed'",
            (PERMISSION,),
        ).fetchone()[0]
        department_count = self.connection.execute(
            "SELECT COUNT(*) FROM departments WHERE department_id='DEP-STAGED'"
        ).fetchone()[0]
        self.assertEqual(audit_count, 1)
        self.assertEqual(department_count, 1)

    def test_allowed_authorization_and_audit_roll_back_together(self):
        controller = AccessController(self.store, owner_id=OWNER)
        with self.assertRaisesRegex(RuntimeError, "force caller rollback"):
            with self.connection.transaction():
                controller.require_scope(
                    EMPLOYEE, PERMISSION,
                    Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                    allow_staged=True,
                )
                self.connection.execute(
                    "INSERT INTO departments(department_id,name) VALUES ('DEP-ROLLBACK','Rollback Operation')"
                )
                raise RuntimeError("force caller rollback")
        audit_count = self.connection.execute(
            "SELECT COUNT(*) FROM audit_events WHERE action=%s AND outcome='allowed'",
            (PERMISSION,),
        ).fetchone()[0]
        department_count = self.connection.execute(
            "SELECT COUNT(*) FROM departments WHERE department_id='DEP-ROLLBACK'"
        ).fetchone()[0]
        self.assertEqual(audit_count, 0)
        self.assertEqual(department_count, 0)

    def test_allowed_authorization_requires_explicit_staged_opt_in(self):
        controller = AccessController(self.store, owner_id=OWNER)
        before = self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        with self.assertRaises(AuditAppendNotConfirmedError):
            with self.connection.transaction():
                controller.require_scope(
                    EMPLOYEE, PERMISSION,
                    Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                )
        after = self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        self.assertEqual(before, after)

    def test_denied_authorization_does_not_accept_staged_audit_receipt(self):
        controller = AccessController(self.store, owner_id=OWNER)
        before = self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        with self.assertRaises(AccessDeniedError):
            with self.connection.transaction():
                controller.require_scope(
                    "EMP-MISSING", PERMISSION,
                    Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                )
        after = self.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        self.assertEqual(before, after)

    def test_composite_foreign_keys_reject_company_group_scope_mismatch(self):
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with self.connection.transaction():
                self.connection.execute(
                    "INSERT INTO groups(group_id,name) VALUES ('GRP-002','Group Two')"
                )
                self.connection.execute(
                    "INSERT INTO employees(employee_id,name,workforce_type) "
                    "VALUES ('EMP-002','Agent Two','virtual')"
                )
                self.connection.execute(
                    "INSERT INTO job_roles(role_id,title,department_id) "
                    "VALUES ('ROLE-002','Other Role',NULL)"
                )
                self.connection.execute(
                    """INSERT INTO assignments
                       (assignment_id,employee_id,role_id,group_id,company_id,business_id,status)
                       VALUES ('ASN-BAD','EMP-002','ROLE-002','GRP-002','CO-001',NULL,'accepted')"""
                )

    def test_existing_schema_drift_fails_closed(self):
        connection = psycopg.connect(DSN)
        schema = "foundation_authz_drift_" + uuid4().hex
        try:
            connection.execute(f'CREATE SCHEMA "{schema}"')
            connection.execute(f'SET search_path TO "{schema}"')
            connection.execute(
                "CREATE TABLE groups(group_id TEXT PRIMARY KEY,name TEXT NOT NULL,unexpected TEXT)"
            )
            connection.commit()
            with self.assertRaises(SchemaMigrationVerificationError):
                PostgreSQLFoundationScopedAuthorizationStore(connection)
            self.assertIsNone(
                connection.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0]
            )
            connection.commit()
        finally:
            connection.rollback()
            connection.execute("SET search_path TO public")
            connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            connection.commit()
            connection.close()


if __name__ == "__main__":
    unittest.main()
