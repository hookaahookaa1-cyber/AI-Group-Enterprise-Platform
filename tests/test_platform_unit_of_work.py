import sqlite3
import unittest

from ai_group_platform.unit_of_work import (
    RepositoryNotFound,
    RepositoryUnitOfWorkPort,
    SQLiteRepositoryUnitOfWorkFactory,
    UnitOfWorkFactoryPort,
    UnitOfWorkOutcome,
)


class _Repository:
    def __init__(self, connection):
        self.connection = connection

    def add(self, value):
        self.connection.execute("INSERT INTO records(value) VALUES(?)", (value,))


class SharedUnitOfWorkContractTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE records(value TEXT NOT NULL)")
        self.repository = _Repository(self.db)
        self.factory = SQLiteRepositoryUnitOfWorkFactory(
            self.db, repositories={"records": self.repository},
        )

    def tearDown(self):
        self.db.close()

    def test_provider_neutral_ports_are_runtime_checkable(self):
        self.assertIsInstance(self.factory, UnitOfWorkFactoryPort)
        with self.factory.transaction() as uow:
            self.assertIsInstance(uow, RepositoryUnitOfWorkPort)
            self.assertTrue(uow.transaction_ref.startswith("sqlite-uow:"))
            self.assertEqual(uow.outcome, UnitOfWorkOutcome.ACTIVE)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)

    def test_transaction_reference_is_unique_per_outer_transaction(self):
        with self.factory.transaction() as first:
            first_ref = first.transaction_ref
        with self.factory.transaction() as second:
            second_ref = second.transaction_ref
        self.assertNotEqual(first_ref, second_ref)

    def test_transaction_commits_repository_writes(self):
        with self.factory.transaction() as uow:
            uow.repository("records").add("committed")
            self.assertEqual(
                self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 1,
            )
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)
        self.assertEqual(
            self.db.execute("SELECT value FROM records").fetchone()[0], "committed",
        )

    def test_transaction_rolls_back_all_repository_writes_on_failure(self):
        with self.assertRaisesRegex(RuntimeError, "abort"):
            with self.factory.transaction() as uow:
                uow.repository("records").add("rolled-back")
                raise RuntimeError("abort")
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_transaction_rolls_back_on_base_exception(self):
        class Cancelled(BaseException):
            pass

        with self.assertRaises(Cancelled):
            with self.factory.transaction() as uow:
                uow.repository("records").add("cancelled")
                raise Cancelled()

        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_transaction_rolls_back_when_commit_fails(self):
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("CREATE TABLE parents(id INTEGER PRIMARY KEY)")
        self.db.execute(
            "CREATE TABLE children(parent_id INTEGER NOT NULL, "
            "FOREIGN KEY(parent_id) REFERENCES parents(id) "
            "DEFERRABLE INITIALLY DEFERRED)"
        )

        class ChildRepository:
            def __init__(self, connection):
                self.connection = connection

            def add(self, parent_id):
                self.connection.execute(
                    "INSERT INTO children(parent_id) VALUES(?)", (parent_id,),
                )

        repository = ChildRepository(self.db)
        factory = SQLiteRepositoryUnitOfWorkFactory(
            self.db, repositories={"children": repository},
        )

        with self.assertRaises(sqlite3.IntegrityError):
            with factory.transaction() as uow:
                uow.repository("children").add(404)

        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM children").fetchone()[0], 0,
        )

    def test_repository_early_commit_is_not_misreported_as_owner_commit(self):
        with self.assertRaisesRegex(RuntimeError, "ended the transaction"):
            with self.factory.transaction() as uow:
                uow.repository("records").add("early-commit")
                uow.repository("records").connection.commit()
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.UNKNOWN)
        self.assertEqual(
            self.db.execute("SELECT value FROM records").fetchone()[0],
            "early-commit",
        )

    def test_failed_read_model_refresh_keeps_rollback_outcome_unknown(self):
        class RefreshFailureRepository:
            def __init__(self, connection):
                self.connection = connection

            def refresh_after_unit_of_work_rollback(self):
                raise RuntimeError("read-model refresh failed")

        repository = RefreshFailureRepository(self.db)
        factory = SQLiteRepositoryUnitOfWorkFactory(
            self.db, repositories={"refresh": repository},
        )
        with self.assertRaisesRegex(RuntimeError, "abort"):
            with factory.transaction() as uow:
                self.db.execute("INSERT INTO records(value) VALUES('rollback')")
                raise RuntimeError("abort")

        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.UNKNOWN)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_lost_commit_acknowledgement_is_reported_unknown(self):
        class LostCommitAckFactory(SQLiteRepositoryUnitOfWorkFactory):
            def _commit(self):
                super()._commit()
                raise RuntimeError("simulated lost commit acknowledgement")

        factory = LostCommitAckFactory(
            self.db, repositories={"records": self.repository},
        )
        with self.assertRaisesRegex(RuntimeError, "lost commit acknowledgement"):
            with factory.transaction() as uow:
                uow.repository("records").add("committed-but-unknown")

        self.assertFalse(self.db.in_transaction)
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.UNKNOWN)
        self.assertEqual(
            self.db.execute("SELECT value FROM records").fetchone()[0],
            "committed-but-unknown",
        )

    def test_unit_of_work_exposes_only_registered_repositories(self):
        with self.factory.transaction() as uow:
            self.assertIs(uow.repository("records"), self.repository)
            self.assertFalse(hasattr(uow, "connection"))
            self.assertFalse(hasattr(uow, "db"))
            with self.assertRaises(RepositoryNotFound):
                uow.repository("missing")

    def test_factory_rejects_repository_on_different_connection(self):
        other = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(ValueError, "exact shared connection"):
                SQLiteRepositoryUnitOfWorkFactory(
                    self.db, repositories={"records": _Repository(other)},
                )
        finally:
            other.close()

    def test_factory_rejects_repository_without_connection_contract(self):
        with self.assertRaisesRegex(ValueError, "exact shared connection"):
            SQLiteRepositoryUnitOfWorkFactory(
                self.db, repositories={"opaque": object()},
            )

    def test_factory_rejects_nested_caller_owned_transaction(self):
        self.db.execute("BEGIN")
        try:
            with self.assertRaisesRegex(RuntimeError, "caller-owned transaction"):
                with self.factory.transaction():
                    self.fail("nested unit of work must not execute")
        finally:
            self.db.rollback()


if __name__ == "__main__":
    unittest.main()
