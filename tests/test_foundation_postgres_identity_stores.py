"""PostgreSQL identity binding/session store conformance and UoW tests."""
import os
import unittest
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from group_foundation.postgres_identity_stores import (
    PostgreSQLIdentityBindingStore,
    PostgreSQLIdentitySessionStore,
)
from group_foundation.trusted_identity import (
    ExternalIdentityBinding,
    IdentitySession,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLIdentityStoreTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "identity_test_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    def test_binding_store_preserves_reference_behavior_and_constraints(self):
        store = PostgreSQLIdentityBindingStore(self.connection)
        binding = ExternalIdentityBinding(
            "https://issuer.example", "subject-1", "PRINCIPAL-1", "EMP-1", False,
        )
        store.add(binding)
        self.assertEqual(binding, store.get(binding.issuer, binding.subject))
        store.set_active(binding.issuer, binding.subject, True)
        self.assertTrue(store.get(binding.issuer, binding.subject).active)
        with self.assertRaises(ValueError):
            with self.connection.transaction():
                store.add(ExternalIdentityBinding(
                    "https://other-issuer.example", "subject-2", "PRINCIPAL-1", "EMP-2",
                ))
        with self.assertRaises(KeyError):
            store.set_active("missing-issuer", "missing-subject", False)
        self.connection.commit()

    def test_binding_store_rejects_schema_drift_and_rolls_back_migration_history(self):
        self.connection.execute("""
            CREATE TABLE external_identity_bindings (
                issuer TEXT NOT NULL, subject TEXT NOT NULL,
                principal_id TEXT NOT NULL UNIQUE, employee_id TEXT NOT NULL UNIQUE,
                active BOOLEAN NOT NULL DEFAULT TRUE, created_at TEXT NOT NULL,
                unexpected_column TEXT, PRIMARY KEY (issuer,subject)
            )
        """)
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            PostgreSQLIdentityBindingStore(self.connection)
        self.assertIsNone(self.connection.execute(
            "SELECT to_regclass('ai_group_schema_migrations')"
        ).fetchone()[0])
        self.connection.commit()

    def test_session_store_crud_ordering_and_idempotent_revocation(self):
        store = PostgreSQLIdentitySessionStore(self.connection)
        first = IdentitySession(
            "session-1", "PRINCIPAL-1", "EMP-1", "issuer", "subject",
            "2026-12-10T10:00:00+00:00", 2_000_000_000,
            csrf_token_digest="a" * 64,
        )
        second = IdentitySession(
            "session-2", "PRINCIPAL-1", "EMP-1", "issuer", "subject",
            "2026-12-10T11:00:00+00:00", 2_000_000_001,
            csrf_token_digest="b" * 64,
        )
        store.create(first)
        store.create(second)
        self.assertEqual(first, store.get(first.session_id))
        self.assertEqual((first, second), store.list_for_employee("EMP-1"))
        revoked = store.revoke(first.session_id, reason="logout")
        self.assertFalse(revoked.active)
        self.assertEqual("logout", revoked.revocation_reason)
        self.assertEqual(revoked, store.revoke(first.session_id, reason="later-reason"))
        with self.assertRaises(KeyError):
            store.revoke("missing-session")
        self.connection.commit()

    def test_session_reads_close_standalone_transactions_and_join_caller_uow(self):
        store = PostgreSQLIdentitySessionStore(self.connection)
        session = IdentitySession(
            "session-read-transaction", "PRINCIPAL-READ", "EMP-READ", "issuer", "subject",
            "2026-12-10T10:00:00+00:00", 2_000_000_000,
            csrf_token_digest="c" * 64,
        )
        store.create(session)
        self.connection.commit()
        self.assertEqual(self.connection.info.transaction_status, 0)

        self.assertEqual(store.get(session.session_id), session)
        self.assertEqual(self.connection.info.transaction_status, 0)
        self.assertEqual(store.list_for_employee("EMP-READ"), (session,))
        self.assertEqual(self.connection.info.transaction_status, 0)

        self.connection.execute(
            "CREATE TABLE caller_session_read_work (value TEXT NOT NULL)"
        )
        self.connection.commit()
        self.connection.execute(
            "INSERT INTO caller_session_read_work(value) VALUES ('pending')"
        )
        self.assertEqual(store.get(session.session_id), session)
        self.assertEqual(store.list_for_employee("EMP-READ"), (session,))
        self.connection.rollback()
        self.assertEqual(
            0,
            self.connection.execute(
                "SELECT COUNT(*) FROM caller_session_read_work"
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_legacy_session_gets_additive_csrf_digest_without_rewriting_rows(self):
        self.connection.execute("""
            CREATE TABLE identity_sessions (
                session_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL,
                employee_id TEXT NOT NULL, issuer TEXT NOT NULL, subject TEXT NOT NULL,
                authenticated_at TEXT NOT NULL, expires_at BIGINT NOT NULL,
                revoked_at TEXT, revocation_reason TEXT NOT NULL DEFAULT ''
            )
        """)
        self.connection.execute("""
            INSERT INTO identity_sessions
                (session_id,principal_id,employee_id,issuer,subject,authenticated_at,
                 expires_at,revoked_at,revocation_reason)
            VALUES ('legacy-session','P-LEGACY','E-LEGACY','issuer','subject',
                    '2026-01-02T03:04:05+00:00',2000000000,NULL,'')
        """)
        self.connection.commit()

        store = PostgreSQLIdentitySessionStore(self.connection)
        legacy = store.get("legacy-session")
        self.assertIsNotNone(legacy)
        self.assertEqual("", legacy.csrf_token_digest)
        self.assertEqual(
            1,
            self.connection.execute(
                "SELECT COUNT(*) FROM identity_sessions WHERE session_id='legacy-session'"
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_wrong_session_index_fails_closed_and_rolls_back_additive_column(self):
        self.connection.execute("""
            CREATE TABLE identity_sessions (
                session_id TEXT PRIMARY KEY, principal_id TEXT NOT NULL,
                employee_id TEXT NOT NULL, issuer TEXT NOT NULL, subject TEXT NOT NULL,
                authenticated_at TEXT NOT NULL, expires_at BIGINT NOT NULL,
                revoked_at TEXT, revocation_reason TEXT NOT NULL DEFAULT ''
            )
        """)
        self.connection.execute(
            "CREATE INDEX idx_identity_sessions_principal ON identity_sessions(employee_id,expires_at)"
        )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            PostgreSQLIdentitySessionStore(self.connection)
        columns = {
            row[0] for row in self.connection.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema=current_schema() AND table_name='identity_sessions'"
            ).fetchall()
        }
        self.assertNotIn("csrf_token_digest", columns)
        self.assertIsNone(self.connection.execute(
            "SELECT to_regclass('ai_group_schema_migrations')"
        ).fetchone()[0])
        self.connection.commit()

    def test_reverification_inside_caller_transaction_does_not_commit_or_rollback(self):
        PostgreSQLIdentityBindingStore(self.connection)
        self.connection.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
        self.connection.commit()
        self.connection.execute("INSERT INTO caller_work(value) VALUES ('pending')")
        PostgreSQLIdentityBindingStore(self.connection)
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )
        self.connection.rollback()
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )

    def test_session_store_does_not_commit_caller_work(self):
        PostgreSQLIdentitySessionStore(self.connection)
        self.connection.execute("CREATE TABLE caller_session_work (value TEXT NOT NULL)")
        self.connection.commit()
        self.connection.execute("INSERT INTO caller_session_work(value) VALUES ('pending')")
        PostgreSQLIdentitySessionStore(self.connection)
        self.connection.rollback()
        self.assertEqual(
            0,
            self.connection.execute("SELECT COUNT(*) FROM caller_session_work").fetchone()[0],
        )


if __name__ == "__main__":
    unittest.main()
