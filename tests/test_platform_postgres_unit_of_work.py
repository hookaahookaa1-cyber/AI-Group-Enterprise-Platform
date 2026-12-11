from contextlib import contextmanager
import os
import unittest
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover - optional dependency
    psycopg = None

from ai_group_platform.unit_of_work import (
    PostgresRepositoryUnitOfWorkFactory,
    RepositoryNotFound,
    RepositoryUnitOfWorkPort,
    UnitOfWorkFactoryPort,
    UnitOfWorkOutcome,
)


class _Repository:
    def __init__(self, connection):
        self.connection = connection

    def add(self, value):
        self.connection.execute("INSERT INTO records(value) VALUES (%s)", (value,))


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgresRepositoryUnitOfWorkTests(unittest.TestCase):
    def setUp(self):
        self.schema = "tia_uow_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.db = psycopg.connect(DSN)
        self.db.execute(f'SET search_path TO "{self.schema}"')
        self.db.commit()
        self.db.execute("CREATE TABLE records(value TEXT NOT NULL)")
        self.db.commit()
        self.repository = _Repository(self.db)
        self.factory = PostgresRepositoryUnitOfWorkFactory(
            self.db, repositories={"records": self.repository},
        )
        self.observer = psycopg.connect(DSN)
        self.observer.execute(f'SET search_path TO "{self.schema}"')
        self.observer.commit()

    def tearDown(self):
        self.observer.close()
        self.db.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def test_provider_neutral_ports_and_repository_only_view(self):
        self.assertIsInstance(self.factory, UnitOfWorkFactoryPort)
        with self.factory.transaction() as uow:
            self.assertIsInstance(uow, RepositoryUnitOfWorkPort)
            self.assertTrue(uow.transaction_ref.startswith("postgres-uow:"))
            self.assertEqual(uow.outcome, UnitOfWorkOutcome.ACTIVE)
            self.assertIs(uow.repository("records"), self.repository)
            self.assertFalse(hasattr(uow, "connection"))
            self.assertFalse(hasattr(uow, "db"))
            with self.assertRaises(RepositoryNotFound):
                uow.repository("missing")
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)

    def test_commit_is_visible_to_an_independent_connection_after_owner_exit(self):
        with self.factory.transaction() as uow:
            uow.repository("records").add("committed")
            self.assertEqual(
                self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0], 1,
            )
            self.assertEqual(
                self.observer.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
            )
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.COMMITTED)
        self.assertEqual(
            self.observer.execute("SELECT value FROM records").fetchall(),
            [("committed",)],
        )

    def test_body_exception_rolls_back_and_reports_rolled_back(self):
        with self.assertRaisesRegex(RuntimeError, "abort"):
            with self.factory.transaction() as uow:
                uow.repository("records").add("rolled-back")
                raise RuntimeError("abort")
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        self.assertEqual(
            self.observer.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_base_exception_rolls_back(self):
        class Cancelled(BaseException):
            pass

        with self.assertRaises(Cancelled):
            with self.factory.transaction() as uow:
                uow.repository("records").add("cancelled")
                raise Cancelled()
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.ROLLED_BACK)
        self.assertEqual(
            self.observer.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_factory_rejects_caller_owned_transaction_without_ending_it(self):
        self.db.execute("BEGIN")
        self.db.execute("INSERT INTO records(value) VALUES ('caller-owned')")
        with self.assertRaisesRegex(RuntimeError, "caller-owned transaction"):
            with self.factory.transaction():
                self.fail("nested unit of work must not execute")
        self.assertEqual(self.db.info.transaction_status.name, "INTRANS")
        self.db.rollback()
        self.assertEqual(
            self.observer.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0,
        )

    def test_factory_requires_exact_connection_identity(self):
        other = psycopg.connect(DSN)
        try:
            other.execute(f'SET search_path TO "{self.schema}"')
            other.commit()
            with self.assertRaisesRegex(ValueError, "exact shared connection"):
                PostgresRepositoryUnitOfWorkFactory(
                    self.db, repositories={"other": _Repository(other)},
                )
        finally:
            other.close()

    def test_factory_rejects_repository_without_connection_contract(self):
        with self.assertRaisesRegex(ValueError, "exact shared connection"):
            PostgresRepositoryUnitOfWorkFactory(
                self.db, repositories={"opaque": object()},
            )

    def test_lost_commit_acknowledgement_is_unknown_not_committed(self):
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
        repository = _Repository(proxy)
        factory = PostgresRepositoryUnitOfWorkFactory(
            proxy, repositories={"records": repository},
        )
        with self.assertRaisesRegex(RuntimeError, "lost COMMIT acknowledgement"):
            with factory.transaction() as uow:
                uow.repository("records").add("committed-but-unknown")
        self.assertEqual(uow.outcome, UnitOfWorkOutcome.UNKNOWN)
        self.assertEqual(
            self.observer.execute("SELECT value FROM records").fetchall(),
            [("committed-but-unknown",)],
        )

    def test_transaction_reference_changes_between_units(self):
        with self.factory.transaction() as first:
            first_ref = first.transaction_ref
        with self.factory.transaction() as second:
            second_ref = second.transaction_ref
        self.assertNotEqual(first_ref, second_ref)


if __name__ == "__main__":
    unittest.main()
