import sqlite3
import unittest

from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)
from group_foundation.application import FoundationApplication
from group_foundation.errors import AuthenticationError
from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
from group_foundation.repository import AuditEvent
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.trusted_identity import (
    ExternalIdentityBinding,
    IdentitySession,
    SQLiteIdentitySessionStore,
)


LEGACY_SESSION_SCHEMA = """
CREATE TABLE identity_sessions (
    session_id TEXT PRIMARY KEY,
    principal_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    issuer TEXT NOT NULL,
    subject TEXT NOT NULL,
    authenticated_at TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    revoked_at TEXT,
    revocation_reason TEXT NOT NULL DEFAULT ''
)
"""

CURRENT_SESSION_SCHEMA = """
CREATE TABLE identity_sessions (
    session_id TEXT PRIMARY KEY,
    principal_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    issuer TEXT NOT NULL,
    subject TEXT NOT NULL,
    authenticated_at TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    revoked_at TEXT,
    revocation_reason TEXT NOT NULL DEFAULT '',
    csrf_token_digest TEXT NOT NULL DEFAULT ''
)
"""


class IdentitySessionRepositoryMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")

    def tearDown(self):
        self.connection.close()

    def test_fresh_install_creates_versioned_schema_and_preserves_session_operations(self):
        store = SQLiteIdentitySessionStore(self.connection)
        session = IdentitySession(
            session_id="a" * 32,
            principal_id="PRINCIPAL-1",
            employee_id="EMP-1",
            issuer="https://issuer.example",
            subject="subject-1",
            authenticated_at="2026-12-02T10:00:00+00:00",
            expires_at=2_000_000_000,
            csrf_token_digest="a" * 64,
        )

        store.create(session)

        self.assertEqual(session, store.get(session.session_id))
        self.assertEqual((session,), store.list_for_employee("EMP-1"))
        revoked = store.revoke(session.session_id, reason="self_logout")
        self.assertFalse(revoked.active)
        self.assertEqual("self_logout", revoked.revocation_reason)

        history = self.connection.execute(
            """
            SELECT component, version, name
            FROM ai_group_schema_migrations
            WHERE component='group_foundation.identity_sessions'
            """
        ).fetchone()
        self.assertEqual(
            (
                "group_foundation.identity_sessions",
                1,
                "baseline_identity_sessions_with_csrf_digest",
            ),
            history,
        )

    def test_matching_legacy_schema_adds_empty_csrf_digest_without_rewriting_rows(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO identity_sessions
                (session_id, principal_id, employee_id, issuer, subject,
                 authenticated_at, expires_at, revoked_at, revocation_reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "b" * 32, "PRINCIPAL-LEGACY", "EMP-LEGACY",
                "https://issuer.example", "legacy-subject",
                "2026-01-02T03:04:05+00:00", 2_000_000_000, None, "",
            ),
        )
        self.connection.commit()
        before = self.connection.execute(
            """
            SELECT session_id, principal_id, employee_id, issuer, subject,
                   authenticated_at, expires_at, revoked_at, revocation_reason
            FROM identity_sessions
            """
        ).fetchall()

        store = SQLiteIdentitySessionStore(self.connection)

        after = self.connection.execute(
            """
            SELECT session_id, principal_id, employee_id, issuer, subject,
                   authenticated_at, expires_at, revoked_at, revocation_reason
            FROM identity_sessions
            """
        ).fetchall()
        self.assertEqual(before, after)
        legacy_session = store.get("b" * 32)
        self.assertIsNotNone(legacy_session)
        self.assertEqual("", legacy_session.csrf_token_digest)
        self.assertEqual(
            [("principal_id",), ("expires_at",)],
            [
                (row[2],)
                for row in self.connection.execute(
                    "PRAGMA index_info(idx_identity_sessions_principal)"
                ).fetchall()
            ],
        )

    def test_current_legacy_schema_is_adopted_without_rewriting_csrf_digest(self):
        self.connection.execute(CURRENT_SESSION_SCHEMA)
        self.connection.execute(
            "CREATE INDEX idx_identity_sessions_principal "
            "ON identity_sessions(principal_id, expires_at)"
        )
        self.connection.execute(
            """
            INSERT INTO identity_sessions
                (session_id, principal_id, employee_id, issuer, subject,
                 authenticated_at, expires_at, revoked_at, revocation_reason,
                 csrf_token_digest)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "c" * 32, "PRINCIPAL-CURRENT", "EMP-CURRENT",
                "https://issuer.example", "current-subject",
                "2026-02-03T04:05:06+00:00", 2_000_000_000, None, "", "c" * 64,
            ),
        )
        self.connection.commit()
        before = self.connection.execute(
            "SELECT * FROM identity_sessions"
        ).fetchall()

        store = SQLiteIdentitySessionStore(self.connection)

        self.assertEqual(before, self.connection.execute(
            "SELECT * FROM identity_sessions"
        ).fetchall())
        self.assertEqual("c" * 64, store.get("c" * 32).csrf_token_digest)

    def test_legacy_session_without_csrf_digest_remains_present_but_fails_closed_for_resume(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO identity_sessions
                (session_id, principal_id, employee_id, issuer, subject,
                 authenticated_at, expires_at, revoked_at, revocation_reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, '')
            """,
            (
                "d" * 32, "PRINCIPAL-LEGACY", "EMP-LEGACY",
                "https://issuer.example", "legacy-subject",
                "2026-01-02T03:04:05+00:00", 2_000_000_000,
            ),
        )
        self.connection.commit()

        repository = SQLiteRegistryRepository(connection=self.connection)
        application = FoundationApplication(repository)

        self.assertIsNotNone(application.sessions.get("d" * 32))
        self.assertEqual("", application.sessions.get("d" * 32).csrf_token_digest)
        with self.assertRaises(AuthenticationError):
            application.resume_session("d" * 32)

    def test_extra_legacy_column_fails_closed_and_rolls_back_conditional_alter(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA.replace(
            "revocation_reason TEXT NOT NULL DEFAULT ''",
            "revocation_reason TEXT NOT NULL DEFAULT '', unexpected_column TEXT",
        ))
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentitySessionStore(self.connection)

        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(identity_sessions)"
            ).fetchall()
        }
        self.assertIn("unexpected_column", columns)
        self.assertNotIn("csrf_token_digest", columns)
        self.assertIsNone(self.connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type='table' AND name='ai_group_schema_migrations'
            """
        ).fetchone())

    def test_wrong_named_index_fails_closed_without_replacing_it(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA)
        self.connection.execute(
            "CREATE INDEX idx_identity_sessions_principal "
            "ON identity_sessions(employee_id, expires_at)"
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentitySessionStore(self.connection)

        index_columns = [
            row[2] for row in self.connection.execute(
                "PRAGMA index_info(idx_identity_sessions_principal)"
            ).fetchall()
        ]
        self.assertEqual(["employee_id", "expires_at"], index_columns)
        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(identity_sessions)"
            ).fetchall()
        }
        self.assertNotIn("csrf_token_digest", columns)

    def test_invalid_legacy_null_session_identifier_fails_closed(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO identity_sessions
                (session_id, principal_id, employee_id, issuer, subject,
                 authenticated_at, expires_at)
            VALUES (NULL, 'PRINCIPAL-1', 'EMP-1', 'issuer', 'subject',
                    '2026-01-02T03:04:05+00:00', 2_000_000_000)
            """
        )
        self.connection.commit()

        with self.assertRaises(SchemaMigrationVerificationError):
            SQLiteIdentitySessionStore(self.connection)

    def test_applied_schema_is_read_only_verified_inside_caller_transaction(self):
        SQLiteIdentitySessionStore(self.connection)
        self.connection.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
        self.connection.execute("INSERT INTO caller_work(value) VALUES ('pending')")

        SQLiteIdentitySessionStore(self.connection)

        self.assertTrue(self.connection.in_transaction)
        self.assertEqual(
            1, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )
        self.connection.rollback()
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0]
        )

    def test_first_time_legacy_adoption_is_rejected_inside_caller_transaction(self):
        self.connection.execute(LEGACY_SESSION_SCHEMA)
        self.connection.execute(
            """
            INSERT INTO identity_sessions
                (session_id, principal_id, employee_id, issuer, subject,
                 authenticated_at, expires_at)
            VALUES ('e' || printf('%031d', 1), 'PRINCIPAL-1', 'EMP-1',
                    'issuer', 'subject', '2026-01-02T03:04:05+00:00', 2_000_000_000)
            """
        )

        with self.assertRaises(SchemaMigrationNotApplied):
            SQLiteIdentitySessionStore(self.connection)

        self.assertTrue(self.connection.in_transaction)
        columns = {
            row[1] for row in self.connection.execute(
                "PRAGMA table_info(identity_sessions)"
            ).fetchall()
        }
        self.assertNotIn("csrf_token_digest", columns)
        self.connection.rollback()

    def test_registry_prepares_session_schema_before_application_unit_of_work(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        with repository.transaction():
            application = FoundationApplication(repository)
            self.assertIsNotNone(application.sessions)
            self.assertTrue(self.connection.in_transaction)
            self.assertEqual(
                1,
                self.connection.execute(
                    """
                    SELECT COUNT(*) FROM ai_group_schema_migrations
                    WHERE component='group_foundation.identity_sessions' AND version=1
                    """
                ).fetchone()[0],
            )

        # Preserve the registry's existing caller-owned audit-backfill transaction.
        self.assertTrue(self.connection.in_transaction)
        self.connection.rollback()
        self.assertEqual(
            1,
            self.connection.execute(
                """
                SELECT COUNT(*) FROM ai_group_schema_migrations
                WHERE component='group_foundation.identity_sessions' AND version=1
                """
            ).fetchone()[0],
        )


if __name__ == "__main__":
    unittest.main()
