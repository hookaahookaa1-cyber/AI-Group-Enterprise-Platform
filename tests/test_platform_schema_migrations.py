from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import sqlite3
import tempfile
from threading import Barrier
import unittest

from ai_group_platform.schema_migrations import (
    SchemaMigration,
    SchemaMigrationChecksumMismatch,
    SchemaMigrationExecutionError,
    SchemaMigrationHistoryAhead,
    SchemaMigrationPlanInvalid,
    SchemaMigrationNotApplied,
    SchemaMigrationPreconditionError,
    SchemaMigrationRunnerPort,
    SchemaMigrationTransactionError,
    SchemaMigrationVerificationError,
    SQLiteSchemaMigrationRunner,
)


NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def migration_one():
    return SchemaMigration(
        version=1,
        name="create_records",
        statements=(
            "CREATE TABLE records(value TEXT NOT NULL)",
            "INSERT INTO records(value) VALUES ('one')",
        ),
    )


def migration_two():
    return SchemaMigration(
        version=2,
        name="add_status",
        statements=(
            "ALTER TABLE records ADD COLUMN status TEXT NOT NULL DEFAULT 'active'",
            "UPDATE records SET status='active'",
        ),
    )


class SQLiteSchemaMigrationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.runner = SQLiteSchemaMigrationRunner(self.db)

    def tearDown(self):
        self.db.close()

    def test_runner_implements_provider_neutral_port(self):
        self.assertIsInstance(self.runner, SchemaMigrationRunnerPort)

    def test_migrations_apply_in_order_and_repeat_without_reapplying(self):
        first = self.runner.apply("foundation", (migration_one(), migration_two()), now=NOW)
        second = self.runner.apply("foundation", (migration_one(), migration_two()), now=NOW)

        self.assertEqual(first.applied_versions, (1, 2))
        self.assertEqual(first.current_version, 2)
        self.assertEqual(second.applied_versions, ())
        self.assertEqual(second.current_version, 2)
        self.assertEqual(
            self.db.execute("SELECT value,status FROM records").fetchall(),
            [("one", "active")],
        )
        history = self.db.execute(
            "SELECT component,version,name,checksum,applied_at "
            "FROM ai_group_schema_migrations ORDER BY version"
        ).fetchall()
        self.assertEqual([row[1] for row in history], [1, 2])
        self.assertEqual([row[0] for row in history], ["foundation", "foundation"])
        self.assertTrue(all(len(row[3]) == 64 for row in history))
        self.assertTrue(all(row[4] == "2026-12-01T12:00:00.000000Z" for row in history))

    def test_migration_history_is_isolated_by_component(self):
        first = self.runner.apply("foundation", (migration_one(),), now=NOW)
        other = self.runner.apply(
            "workforce",
            (SchemaMigration(1, "create_workforce", ("CREATE TABLE workforce(id TEXT)",)),),
            now=NOW,
        )
        self.assertEqual(first.current_version, 1)
        self.assertEqual(other.current_version, 1)
        self.assertEqual(
            self.db.execute(
                "SELECT component,version FROM ai_group_schema_migrations ORDER BY component"
            ).fetchall(),
            [("foundation", 1), ("workforce", 1)],
        )

    def test_changed_applied_migration_fails_on_checksum_mismatch(self):
        self.runner.apply("foundation", (migration_one(),), now=NOW)
        changed = SchemaMigration(
            version=1,
            name="create_records",
            statements=("CREATE TABLE records(value INTEGER NOT NULL)",),
        )
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            self.runner.apply("foundation", (changed,), now=NOW)

    def test_database_history_ahead_of_code_plan_fails_closed(self):
        self.runner.apply("foundation", (migration_one(), migration_two()), now=NOW)
        with self.assertRaises(SchemaMigrationHistoryAhead):
            self.runner.apply("foundation", (migration_one(),), now=NOW)

    def test_non_contiguous_or_duplicate_migration_plan_is_rejected_before_transaction(self):
        gap = (
            migration_one(),
            SchemaMigration(3, "third", ("CREATE TABLE third(id INTEGER)",)),
        )
        with self.assertRaises(SchemaMigrationPlanInvalid):
            self.runner.apply("foundation", gap, now=NOW)
        duplicate_names = (
            migration_one(),
            SchemaMigration(2, "create_records", ("ALTER TABLE records ADD COLUMN note TEXT",)),
        )
        with self.assertRaises(SchemaMigrationPlanInvalid):
            self.runner.apply("foundation", duplicate_names, now=NOW)
        self.assertFalse(self.db.in_transaction)

    def test_failed_migration_rolls_back_ddl_data_and_history(self):
        broken = SchemaMigration(
            version=1,
            name="broken_migration",
            statements=(
                "CREATE TABLE rolled_back(value TEXT)",
                "INSERT INTO missing_table(value) VALUES ('must rollback')",
            ),
        )
        with self.assertRaises(SchemaMigrationExecutionError):
            self.runner.apply("foundation", (broken,), now=NOW)
        self.assertFalse(self.db.in_transaction)
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='rolled_back'"
        ).fetchone())
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_runner_never_commits_or_rolls_back_a_caller_owned_transaction(self):
        self.db.execute("CREATE TABLE caller_records(value TEXT)")
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO caller_records(value) VALUES ('caller-owned')")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply("foundation", (migration_one(),), now=NOW)
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM caller_records").fetchone()[0],
            0,
        )

    def test_matching_legacy_schema_can_be_adopted_without_losing_existing_data(self):
        self.db.execute(
            "CREATE TABLE legacy_records(id TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)"
        )
        self.db.execute("INSERT INTO legacy_records(id,value) VALUES ('legacy-1','preserve')")
        self.db.commit()
        baseline = SchemaMigration(
            1,
            "baseline_legacy_records",
            ("CREATE TABLE IF NOT EXISTS legacy_records(id TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)",),
            verification_queries=(
                """
                SELECT COUNT(*)=2
                   AND SUM(name='id' AND type='TEXT' AND "notnull"=1 AND pk=1)=1
                   AND SUM(name='value' AND type='TEXT' AND "notnull"=1)=1
                FROM pragma_table_info('legacy_records')
                """,
            ),
        )
        result = self.runner.apply("legacy_component", (baseline,), now=NOW)
        self.assertEqual(result.applied_versions, (1,))
        self.assertEqual(
            self.db.execute("SELECT id,value FROM legacy_records").fetchall(),
            [("legacy-1", "preserve")],
        )
        self.assertEqual(
            self.db.execute(
                "SELECT version FROM ai_group_schema_migrations WHERE component='legacy_component'"
            ).fetchone()[0],
            1,
        )

    def test_mismatched_legacy_schema_is_not_adopted_or_rewritten(self):
        self.db.execute("CREATE TABLE legacy_records(id TEXT PRIMARY KEY NOT NULL, old_value TEXT)")
        self.db.execute("INSERT INTO legacy_records(id,old_value) VALUES ('legacy-1','preserve')")
        self.db.commit()
        baseline = SchemaMigration(
            1,
            "baseline_legacy_records",
            ("CREATE TABLE IF NOT EXISTS legacy_records(id TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)",),
            verification_queries=(
                "SELECT COUNT(*)=2 FROM pragma_table_info('legacy_records') "
                "WHERE name IN ('id','value')",
            ),
        )
        with self.assertRaises(SchemaMigrationVerificationError):
            self.runner.apply("legacy_component", (baseline,), now=NOW)
        self.assertEqual(
            self.db.execute("SELECT id,old_value FROM legacy_records").fetchall(),
            [("legacy-1", "preserve")],
        )
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_failed_post_migration_verification_rolls_back_new_schema_and_history(self):
        invalid = SchemaMigration(
            1,
            "create_but_fail_verification",
            ("CREATE TABLE verification_rollback(id TEXT)",),
            verification_queries=("SELECT 0",),
        )
        with self.assertRaises(SchemaMigrationVerificationError):
            self.runner.apply("verification_component", (invalid,), now=NOW)
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='verification_rollback'"
        ).fetchone())
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_applied_migration_verification_detects_later_schema_drift(self):
        baseline = SchemaMigration(
            1,
            "baseline_drift_check",
            ("CREATE TABLE IF NOT EXISTS drift_records(id TEXT NOT NULL)",),
            verification_queries=(
                "SELECT COUNT(*)=1 FROM pragma_table_info('drift_records') "
                'WHERE name=\'id\' AND type=\'TEXT\' AND "notnull"=1',
            ),
        )
        self.runner.apply("drift_component", (baseline,), now=NOW)
        self.db.execute("DROP TABLE drift_records")
        self.db.execute("CREATE TABLE drift_records(wrong_column INTEGER)")
        self.db.commit()
        with self.assertRaises(SchemaMigrationVerificationError):
            self.runner.apply("drift_component", (baseline,), now=NOW)
        self.assertEqual(
            self.db.execute("SELECT name FROM pragma_table_info('drift_records')").fetchall(),
            [("wrong_column",)],
        )

    def test_verification_queries_must_be_read_only_selects(self):
        with self.assertRaisesRegex(ValueError, "read-only SELECT"):
            SchemaMigration(
                1, "unsafe_verifier",
                ("CREATE TABLE safe_table(id TEXT)",),
                verification_queries=("DELETE FROM safe_table",),
            )

    def test_verification_query_is_part_of_immutable_migration_checksum(self):
        first = SchemaMigration(
            1, "baseline",
            ("CREATE TABLE baseline_records(id TEXT)",),
            verification_queries=("SELECT COUNT(*)=1 FROM pragma_table_info('baseline_records')",),
        )
        self.runner.apply("baseline_component", (first,), now=NOW)
        changed = SchemaMigration(
            1, "baseline",
            ("CREATE TABLE baseline_records(id TEXT)",),
            verification_queries=("SELECT COUNT(*)=2 FROM pragma_table_info('baseline_records')",),
        )
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            self.runner.apply("baseline_component", (changed,), now=NOW)

    def test_migration_cannot_escape_runner_transaction_or_attach_another_database(self):
        for statement in (
            "COMMIT",
            "; COMMIT",
            "/* transaction control */ ROLLBACK",
            "PRAGMA journal_mode=WAL",
            "-- comment before control\nATTACH DATABASE 'other.db' AS other",
            "VACUUM",
        ):
            with self.subTest(statement=statement):
                with self.assertRaisesRegex(ValueError, "cannot control transactions"):
                    SchemaMigration(1, "unsafe", (statement,))

    def test_read_only_verify_rejects_missing_or_pending_migration_history(self):
        with self.assertRaises(SchemaMigrationNotApplied):
            self.runner.verify("foundation", (migration_one(),))
        self.runner.apply("foundation", (migration_one(),), now=NOW)
        with self.assertRaises(SchemaMigrationNotApplied):
            self.runner.verify("foundation", (migration_one(), migration_two()))

    def test_read_only_verify_preserves_caller_owned_transaction(self):
        self.runner.apply("foundation", (migration_one(),), now=NOW)
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO records(value) VALUES ('caller-owned')")
        result = self.runner.verify("foundation", (migration_one(),))
        self.assertEqual(result.current_version, 1)
        self.assertEqual(result.applied_versions, ())
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()
        self.assertEqual(
            self.db.execute("SELECT value FROM records").fetchall(),
            [("one",)],
        )

    def test_conditional_statement_runs_only_when_its_read_only_condition_is_true(self):
        migration = SchemaMigration(
            1,
            "conditional_table",
            ("INSERT INTO conditional_records(value) VALUES ('seed')",),
            conditional_statements=(
                (
                    "SELECT COUNT(*)=0 FROM sqlite_master WHERE type='table' AND name='conditional_records'",
                    "CREATE TABLE conditional_records(value TEXT NOT NULL)",
                ),
            ),
            verification_queries=(
                "SELECT COUNT(*)=1 FROM pragma_table_info('conditional_records') WHERE name='value'",
            ),
        )
        first = self.runner.apply("conditional_component", (migration,), now=NOW)
        second = self.runner.apply("conditional_component", (migration,), now=NOW)
        self.assertEqual(first.applied_versions, (1,))
        self.assertEqual(second.applied_versions, ())
        self.assertEqual(
            self.db.execute("SELECT value FROM conditional_records").fetchall(),
            [("seed",)],
        )

    def test_failed_precondition_rolls_back_conditional_ddl_and_migration_history(self):
        migration = SchemaMigration(
            1,
            "guarded_conditional_table",
            ("INSERT INTO guarded_records(value) VALUES ('must rollback')",),
            conditional_statements=(
                (
                    "SELECT COUNT(*)=0 FROM sqlite_master WHERE type='table' AND name='guarded_records'",
                    "CREATE TABLE guarded_records(value TEXT NOT NULL)",
                ),
            ),
            precondition_queries=("SELECT 0",),
        )
        with self.assertRaises(SchemaMigrationPreconditionError):
            self.runner.apply("guarded_component", (migration,), now=NOW)
        self.assertFalse(self.db.in_transaction)
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='guarded_records'"
        ).fetchone())
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_conditional_steps_and_preconditions_are_bound_to_checksum(self):
        first = SchemaMigration(
            1,
            "conditional_checksum",
            ("CREATE TABLE checksum_records(value TEXT)",),
            conditional_statements=(
                ("SELECT 0", "CREATE TABLE never_created(id INTEGER)"),
            ),
            precondition_queries=("SELECT 1",),
        )
        self.runner.apply("checksum_component", (first,), now=NOW)
        changed = SchemaMigration(
            1,
            "conditional_checksum",
            ("CREATE TABLE checksum_records(value TEXT)",),
            conditional_statements=(
                ("SELECT 1", "CREATE TABLE never_created(id INTEGER)"),
            ),
            precondition_queries=("SELECT 1",),
        )
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            self.runner.apply("checksum_component", (changed,), now=NOW)

    def test_conditional_conditions_must_be_read_only_selects(self):
        with self.assertRaisesRegex(ValueError, "read-only SELECT"):
            SchemaMigration(
                1,
                "unsafe_conditional",
                ("CREATE TABLE safe_table(id TEXT)",),
                conditional_statements=(("DELETE FROM safe_table", "DROP TABLE safe_table"),),
            )

    def test_domain_preflight_runs_inside_apply_transaction_and_failure_rolls_back(self):
        migration = SchemaMigration(
            1, "preflight_guarded",
            ("CREATE TABLE preflight_records(value TEXT)",),
            preflight_name="validate_preflight_guarded_v1",
        )
        observed = []

        def reject(connection):
            observed.append(connection.in_transaction)
            self.assertIsNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='preflight_records'"
            ).fetchone())
            raise SchemaMigrationVerificationError("domain data preflight rejected")

        with self.assertRaisesRegex(SchemaMigrationVerificationError, "domain data preflight"):
            self.runner.apply("preflight_component", (migration,), now=NOW, preflight=reject)

        self.assertEqual(observed, [True])
        self.assertFalse(self.db.in_transaction)
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='preflight_records'"
        ).fetchone())
        self.assertIsNone(self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_group_schema_migrations'"
        ).fetchone())

    def test_preflight_runs_on_apply_repeat_and_read_only_verify(self):
        migration = SchemaMigration(
            1, "preflight_repeat",
            ("CREATE TABLE preflight_repeat_records(value TEXT)",),
            preflight_name="validate_preflight_repeat_v1",
        )
        observed = []

        def inspect(connection):
            observed.append(connection.in_transaction)
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='preflight_repeat_records'"
            ).fetchone()
            if exists is not None:
                connection.execute("SELECT COUNT(*) FROM preflight_repeat_records").fetchone()

        first = self.runner.apply("preflight_repeat_component", (migration,), now=NOW, preflight=inspect)
        second = self.runner.apply("preflight_repeat_component", (migration,), now=NOW, preflight=inspect)
        self.db.execute("BEGIN")
        verified = self.runner.verify("preflight_repeat_component", (migration,), preflight=inspect)

        self.assertEqual(first.applied_versions, (1,))
        self.assertEqual(second.applied_versions, ())
        self.assertEqual(verified.current_version, 1)
        self.assertEqual(observed, [True, True, True])
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()

    def test_declared_preflight_is_required_and_its_name_is_checksum_bound(self):
        first = SchemaMigration(
            1, "preflight_checksum",
            ("CREATE TABLE preflight_checksum_records(value TEXT)",),
            preflight_name="validate_financial_records_v1",
        )
        with self.assertRaises(SchemaMigrationPreconditionError):
            self.runner.apply("preflight_checksum_component", (first,), now=NOW)

        self.runner.apply(
            "preflight_checksum_component", (first,), now=NOW,
            preflight=lambda connection: connection.execute("SELECT 1").fetchone(),
        )
        self.db.execute("BEGIN")
        with self.assertRaises(SchemaMigrationPreconditionError):
            self.runner.verify("preflight_checksum_component", (first,))
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()

        changed = SchemaMigration(
            1, "preflight_checksum",
            ("CREATE TABLE preflight_checksum_records(value TEXT)",),
            preflight_name="validate_financial_records_v2",
        )
        with self.assertRaises(SchemaMigrationChecksumMismatch):
            self.runner.apply(
                "preflight_checksum_component", (changed,), now=NOW,
                preflight=lambda connection: connection.execute("SELECT 1").fetchone(),
            )

    def test_preflight_is_rejected_inside_caller_transaction_without_invocation(self):
        migration = SchemaMigration(
            1, "caller_owned_preflight",
            ("CREATE TABLE caller_owned_preflight_records(value TEXT)",),
            preflight_name="validate_caller_owned_preflight_v1",
        )
        calls = []
        self.db.execute("BEGIN")
        with self.assertRaises(SchemaMigrationTransactionError):
            self.runner.apply(
                "caller_owned_preflight_component", (migration,), now=NOW,
                preflight=lambda connection: calls.append(connection.in_transaction),
            )
        self.assertEqual(calls, [])
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()

    def test_preflight_callback_must_be_callable(self):
        migration = SchemaMigration(
            1, "preflight_callable",
            ("CREATE TABLE preflight_callable_records(value TEXT)",),
            preflight_name="validate_preflight_callable_v1",
        )
        with self.assertRaisesRegex(TypeError, "read-only callable"):
            self.runner.apply("preflight_callable_component", (migration,), now=NOW, preflight=object())
        self.assertFalse(self.db.in_transaction)

    def test_timezone_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            self.runner.apply(
                "foundation", (migration_one(),), now=datetime(2026, 12, 1, 12, 0),
            )
        self.assertFalse(self.db.in_transaction)

    def test_two_connections_apply_the_same_migration_exactly_once(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/migrations.sqlite"
            initializer = sqlite3.connect(path)
            initializer.close()
            barrier = Barrier(2)

            def apply_from_independent_connection():
                connection = sqlite3.connect(path, timeout=10)
                try:
                    connection.execute("PRAGMA busy_timeout=10000")
                    runner = SQLiteSchemaMigrationRunner(connection)
                    barrier.wait(timeout=5)
                    return runner.apply("foundation", (migration_one(),), now=NOW)
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(apply_from_independent_connection)
                second = executor.submit(apply_from_independent_connection)
                results = (first.result(timeout=15), second.result(timeout=15))

            self.assertEqual(
                sorted(len(result.applied_versions) for result in results),
                [0, 1],
            )
            reopened = sqlite3.connect(path)
            try:
                self.assertEqual(
                    reopened.execute("SELECT COUNT(*) FROM records").fetchone()[0],
                    1,
                )
                self.assertEqual(
                    reopened.execute(
                        "SELECT COUNT(*) FROM ai_group_schema_migrations "
                        "WHERE component='foundation' AND version=1"
                    ).fetchone()[0],
                    1,
                )
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()
