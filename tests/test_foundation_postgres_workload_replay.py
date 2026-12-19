"""PostgreSQL workload replay guard conformance and transaction-boundary tests."""
import os
from concurrent.futures import ThreadPoolExecutor
import threading
import time
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.postgres_trusted_identity import PostgreSQLWorkloadCredentialReplayStore
from ai_group_platform.schema_migrations import (
    SchemaMigrationNotApplied,
    SchemaMigrationVerificationError,
)

REPLAY_MIGRATION_COMPONENT = "group_foundation.workload_credential_replays"


DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLWorkloadCredentialReplayStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS workload_credential_replays CASCADE")
            if cur.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0]:
                cur.execute(
                    "DELETE FROM ai_group_schema_migrations WHERE component=%s",
                    (REPLAY_MIGRATION_COMPONENT,),
                )
        cls.connection.commit()
        cls.store = PostgreSQLWorkloadCredentialReplayStore(cls.connection)
        if cls.connection.info.transaction_status != 0:
            raise AssertionError("migration runner must return the connection idle")

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS workload_credential_replays CASCADE")
            if cur.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0]:
                cur.execute(
                    "DELETE FROM ai_group_schema_migrations WHERE component=%s",
                    (REPLAY_MIGRATION_COMPONENT,),
                )
            cur.execute("DROP FUNCTION IF EXISTS reject_workload_replay_cleanup()")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("DROP TRIGGER IF EXISTS reject_workload_replay_delete ON workload_credential_replays")
            cur.execute("TRUNCATE workload_credential_replays")
        self.connection.commit()

    def test_exact_replay_identity_is_consumed_once(self):
        expires = int(time.time()) + 300
        self.assertTrue(self.store.consume("issuer-a", "subject-a", "credential-a", expires))
        self.assertFalse(self.store.consume("issuer-a", "subject-a", "credential-a", expires))
        self.assertTrue(self.store.consume("issuer-a", "subject-b", "credential-a", expires))
        self.assertTrue(self.store.consume("issuer-b", "subject-a", "credential-a", expires))
        with self.connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM workload_credential_replays")
            self.assertEqual(cur.fetchone()[0], 3)
        self.connection.commit()

    def test_expired_markers_are_cleaned_in_the_same_consume_transaction(self):
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO workload_credential_replays(issuer,subject,credential_id,expires_at) "
                "VALUES ('issuer-a','subject-a','expired',%s)",
                (int(time.time()) - 10,),
            )
        self.connection.commit()
        self.assertTrue(self.store.consume(
            "issuer-a", "subject-a", "fresh", int(time.time()) + 300,
        ))
        with self.connection.cursor() as cur:
            cur.execute("SELECT credential_id FROM workload_credential_replays")
            self.assertEqual(tuple(row[0] for row in cur.fetchall()), ("fresh",))
        self.connection.commit()

    def test_consume_rejects_caller_owned_active_transaction(self):
        with self.connection.transaction():
            with self.assertRaisesRegex(RuntimeError, "requires an idle connection"):
                self.store.consume("issuer-a", "subject-a", "credential-a", int(time.time()) + 300)
        with self.connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM workload_credential_replays")
            self.assertEqual(cur.fetchone()[0], 0)
        self.connection.commit()

    def test_constructor_applies_checksummed_migration_and_returns_idle(self):
        with self.connection.cursor() as cur:
            row = cur.execute(
                """SELECT version,name,checksum FROM ai_group_schema_migrations
                   WHERE component=%s""",
                (REPLAY_MIGRATION_COMPONENT,),
            ).fetchone()
        self.assertEqual(row[0:2], (1, "baseline_workload_credential_replays"))
        self.assertEqual(len(row[2]), 64)
        self.assertEqual(self.connection.info.transaction_status, 0)

    def test_constructor_verifies_but_does_not_apply_inside_caller_transaction(self):
        with self.connection.cursor() as cur:
            cur.execute("DROP TABLE workload_credential_replays")
            cur.execute(
                "DELETE FROM ai_group_schema_migrations WHERE component=%s",
                (REPLAY_MIGRATION_COMPONENT,),
            )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationNotApplied):
            with self.connection.transaction():
                PostgreSQLWorkloadCredentialReplayStore(self.connection)
        with self.connection.cursor() as cur:
            cur.execute("SELECT to_regclass('workload_credential_replays')")
            self.assertIsNone(cur.fetchone()[0])
        self.connection.commit()
        self.store = PostgreSQLWorkloadCredentialReplayStore(self.connection)

    def test_constructor_verifies_applied_migration_inside_caller_transaction(self):
        with self.connection.transaction():
            PostgreSQLWorkloadCredentialReplayStore(self.connection)
            self.assertEqual(self.connection.info.transaction_status, 2)  # INTRANS
        self.assertEqual(self.connection.info.transaction_status, 0)

    def test_existing_legacy_table_is_adopted_only_after_exact_schema_verification(self):
        with self.connection.cursor() as cur:
            cur.execute(
                "DELETE FROM ai_group_schema_migrations WHERE component=%s",
                (REPLAY_MIGRATION_COMPONENT,),
            )
        self.connection.commit()
        self.store = PostgreSQLWorkloadCredentialReplayStore(self.connection)
        with self.connection.cursor() as cur:
            row = cur.execute(
                """SELECT version,name FROM ai_group_schema_migrations
                   WHERE component=%s""",
                (REPLAY_MIGRATION_COMPONENT,),
            ).fetchone()
        self.assertEqual(row, (1, "baseline_workload_credential_replays"))
        self.assertEqual(self.connection.info.transaction_status, 0)

    def test_incompatible_existing_table_is_not_recorded_as_applied(self):
        with self.connection.cursor() as cur:
            cur.execute("DROP TABLE workload_credential_replays")
            cur.execute(
                "DELETE FROM ai_group_schema_migrations WHERE component=%s",
                (REPLAY_MIGRATION_COMPONENT,),
            )
            cur.execute(
                "CREATE TABLE workload_credential_replays (issuer TEXT, subject TEXT)"
            )
        self.connection.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            PostgreSQLWorkloadCredentialReplayStore(self.connection)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations WHERE component=%s",
                (REPLAY_MIGRATION_COMPONENT,),
            )
            self.assertEqual(cur.fetchone()[0], 0)
            cur.execute("DROP TABLE workload_credential_replays")
        self.connection.commit()
        self.store = PostgreSQLWorkloadCredentialReplayStore(self.connection)

    def test_failed_expiry_cleanup_rolls_back_delete_and_insert(self):
        expired_at = int(time.time()) - 10
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO workload_credential_replays(issuer,subject,credential_id,expires_at) "
                "VALUES ('issuer-a','subject-a','expired',%s)", (expired_at,),
            )
            cur.execute("""
                CREATE OR REPLACE FUNCTION reject_workload_replay_cleanup()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'replay cleanup unavailable'; END;
                $$
            """)
            cur.execute("""
                CREATE TRIGGER reject_workload_replay_delete
                BEFORE DELETE ON workload_credential_replays
                FOR EACH ROW EXECUTE FUNCTION reject_workload_replay_cleanup()
            """)
        self.connection.commit()
        with self.assertRaises(psycopg.errors.RaiseException):
            self.store.consume("issuer-a", "subject-a", "fresh", int(time.time()) + 300)
        with self.connection.cursor() as cur:
            cur.execute("DROP TRIGGER reject_workload_replay_delete ON workload_credential_replays")
            cur.execute("SELECT credential_id FROM workload_credential_replays")
            self.assertEqual(tuple(row[0] for row in cur.fetchall()), ("expired",))
        self.connection.commit()
        self.assertTrue(self.store.consume("issuer-a", "subject-a", "fresh", int(time.time()) + 300))

    def test_concurrent_same_credential_is_consumed_exactly_once(self):
        barrier = threading.Barrier(2)

        def consume():
            connection = psycopg.connect(DSN)
            try:
                store = PostgreSQLWorkloadCredentialReplayStore(connection)
                connection.commit()
                barrier.wait()
                return store.consume("issuer-a", "subject-a", "one-race", int(time.time()) + 300)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(lambda _: consume(), range(2)))
        self.assertEqual(sum(results), 1)
        with self.connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM workload_credential_replays WHERE credential_id='one-race'")
            self.assertEqual(cur.fetchone()[0], 1)
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
