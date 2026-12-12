from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import os
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover - optional dependency
    psycopg = None

from ai_group_platform.postgres_schema_migrations import (
    PostgresSchemaMigrationRunner,
    SchemaMigrationOutcomeUnknown,
)
from ai_group_platform.schema_migrations import (
    SchemaMigration,
    SchemaMigrationChecksumMismatch,
    SchemaMigrationExecutionError,
    SchemaMigrationHistoryAhead,
    SchemaMigrationNotApplied,
    SchemaMigrationTransactionError,
    SchemaMigrationVerificationError,
)


NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def migration_one():
    return SchemaMigration(
        1,
        "create_records",
        (
            "CREATE TABLE records (value TEXT NOT NULL)",
            "INSERT INTO records(value) VALUES ('one')",
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 1
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = 'records'
               AND column_name = 'value'
               AND data_type = 'text'
            """,
        ),
    )


def migration_two():
    return SchemaMigration(
        2,
        "add_status",
        (
            "ALTER TABLE records ADD COLUMN status TEXT NOT NULL DEFAULT 'active'",
        ),
        verification_queries=(
            """
            SELECT COUNT(*) = 1
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = 'records'
               AND column_name = 'status'
               AND column_default LIKE '%active%'
            """,
        ),
    )


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgresSchemaMigrationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.schema = "tia_mig_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.db = psycopg.connect(DSN)
        self.db.execute(f'SET search_path TO "{self.schema}"')
        self.db.commit()

    def tearDown(self):
        self.db.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def test_dict_row_factory_supported_for_apply_repeat_and_verify(self):
        with psycopg.connect(DSN, row_factory=psycopg.rows.dict_row) as connection:
            connection.execute(f'SET search_path TO "{self.schema}"')
            connection.commit()
            migration = SchemaMigration(
                1,
                "dict_row_factory",
                ("CREATE TABLE dict_row_records (value TEXT NOT NULL)",),
                conditional_statements=(
                    ("SELECT TRUE AS should_create", "CREATE TABLE dict_row_conditional (id INTEGER)"),
                ),
                precondition_queries=("SELECT TRUE AS precondition_ok",),
                verification_queries=(
                    "SELECT to_regclass('dict_row_records') IS NOT NULL AS verified",
                ),
            )
            runner = PostgresSchemaMigrationRunner(connection)
            applied = runner.apply("tia.dict_rows", (migration,), now=NOW)
            repeated = runner.apply("tia.dict_rows", (migration,), now=NOW)
            verified = runner.verify("tia.dict_rows", (migration,))

            self.assertEqual(applied.applied_versions, (1,))
            self.assertEqual(repeated.applied_versions, ())
            self.assertEqual(verified.current_version, 1)
            history = connection.execute(
                "SELECT component, version FROM ai_group_schema_migrations WHERE component = %s",
                ("tia.dict_rows",),
            ).fetchone()
            self.assertEqual(history, {"component": "tia.dict_rows", "version": 1})

    def test_runner_implements_provider_neutral_port(self):
        from ai_group_platform.schema_migrations import SchemaMigrationRunnerPort
        self.assertIsInstance(PostgresSchemaMigrationRunner(self.db), SchemaMigrationRunnerPort)

    def test_apply_order_repeat_and_component_isolation(self):
        runner = PostgresSchemaMigrationRunner(self.db)
        first = runner.apply("tia.requests", (migration_one(), migration_two()), now=NOW)
        repeated = runner.apply("tia.requests", (migration_one(), migration_two()), now=NOW)
        other = runner.apply(
            "tia.counterparties",
            (SchemaMigration(1, "counterparty_baseline", ("CREATE TABLE counterparties(id TEXT PRIMARY KEY)",)),),
            now=NOW,
        )
        self.assertEqual(first.applied_versions, (1, 2))
        self.assertEqual(repeated.applied_versions, ())
        self.assertEqual(other.current_version, 1)
        self.assertEqual(
            self.db.execute("SELECT value, status FROM records").fetchall(),
            [("one", "active")],
        )
        history = self.db.execute(
            "SELECT component, version, checksum FROM ai_group_schema_migrations ORDER BY component, version"
        ).fetchall()
        self.assertEqual(
            [(row[0], row[1]) for row in history],
            [("tia.counterparties", 1), ("tia.requests", 1), ("tia.requests", 2)],
        )
        self.assertTrue(all(len(row[2].strip()) == 64 for row in history))

    def test_checksum_drift_and_history_ahead_fail_closed(self):
        runner = PostgresSchemaMigrationRunner(self.db)
        runner.apply("tia.requests", (migration_one(), migration_two()), now=NOW)
        changed = SchemaMigration(
            1, "create_records", ("CREATE TABLE records (value INTEGER NOT NULL)",),
        )
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            runner.apply("tia.requests", (changed, migration_two()), now=NOW)
        with self.assertRaises(SchemaMigrationHistoryAhead):
            runner.apply("tia.requests", (migration_one(),), now=NOW)

    def test_failed_statement_rolls_back_schema_data_and_history(self):
        broken = SchemaMigration(
            1,
            "broken",
            (
                "CREATE TABLE should_rollback(value TEXT)",
                "INSERT INTO missing_table(value) VALUES ('no')",
            ),
        )
        with self.assertRaises(SchemaMigrationExecutionError):
            PostgresSchemaMigrationRunner(self.db).apply("tia.broken", (broken,), now=NOW)
        self.assertIsNone(self.db.execute("SELECT to_regclass('should_rollback')").fetchone()[0])
        self.assertIsNone(self.db.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0])

    def test_failed_verification_rolls_back_schema_and_history(self):
        invalid = SchemaMigration(
            1, "invalid_verification",
            ("CREATE TABLE verification_rollback(id TEXT)",),
            verification_queries=("SELECT FALSE",),
        )
        with self.assertRaises(SchemaMigrationVerificationError):
            PostgresSchemaMigrationRunner(self.db).apply("tia.invalid", (invalid,), now=NOW)
        self.assertIsNone(self.db.execute("SELECT to_regclass('verification_rollback')").fetchone()[0])
        self.assertIsNone(self.db.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0])

    def test_apply_rejects_caller_owned_transaction_but_verify_joins_it_read_only(self):
        runner = PostgresSchemaMigrationRunner(self.db)
        with self.assertRaises(SchemaMigrationNotApplied):
            runner.verify("tia.requests", (migration_one(),))
        self.assertEqual(self.db.info.transaction_status.name, "IDLE")
        runner.apply("tia.requests", (migration_one(),), now=NOW)
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO records(value) VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            runner.apply("tia.requests", (migration_one(),), now=NOW)
        result = runner.verify("tia.requests", (migration_one(),))
        self.assertEqual(result.current_version, 1)
        self.assertEqual(self.db.info.transaction_status.name, "INTRANS")
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT value FROM records ORDER BY value").fetchall(), [("one",)])

    def test_two_independent_runners_serialize_same_component(self):
        migration = migration_one()

        def run_once():
            with psycopg.connect(DSN) as connection:
                connection.execute(f'SET search_path TO "{self.schema}"')
                connection.commit()
                return PostgresSchemaMigrationRunner(connection).apply(
                    "tia.concurrent", (migration,), now=NOW,
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: run_once(), range(2)))
        self.assertEqual(
            sorted(result.applied_versions for result in results),
            [(), (1,)],
        )
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 1)
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM ai_group_schema_migrations WHERE component='tia.concurrent'"
            ).fetchone()[0],
            1,
        )

    def test_lost_commit_acknowledgement_is_unknown_and_history_reconciles(self):
        class LostAckConnection:
            def __init__(self, connection):
                self._connection = connection
                self.info = connection.info

            @property
            def closed(self):
                return self._connection.closed

            def execute(self, *args, **kwargs):
                return self._connection.execute(*args, **kwargs)

            @contextmanager
            def transaction(self):
                with self._connection.transaction():
                    yield
                raise RuntimeError("simulated lost COMMIT acknowledgement")

        proxy = LostAckConnection(self.db)
        with self.assertRaises(SchemaMigrationOutcomeUnknown):
            PostgresSchemaMigrationRunner(proxy).apply(
                "tia.unknown", (migration_one(),), now=NOW,
            )
        # Reconcile by reading durable migration history; do not replay blindly.
        result = PostgresSchemaMigrationRunner(self.db).verify(
            "tia.unknown", (migration_one(),),
        )
        self.assertEqual(result.current_version, 1)


if __name__ == "__main__":
    unittest.main()
