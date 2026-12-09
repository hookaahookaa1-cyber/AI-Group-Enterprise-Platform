"""Provider-neutral repository unit-of-work ports and SQLite reference adapter.

The unit-of-work object exposes named application repositories only. The
factory owns transaction begin/commit/rollback; repositories participating in
a SQLite unit must share the exact connection and must not commit themselves.
The opaque transaction reference and final outcome let transaction-scoped
append ports bind STAGED receipts to the actual outer owner. This is a
reference adapter, not a production database selection.
"""
from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
from enum import StrEnum
import sqlite3
from typing import Mapping, Protocol, runtime_checkable
from uuid import uuid4


class UnitOfWorkOutcome(StrEnum):
    """Final transaction-owner observation for one unit of work."""

    ACTIVE = "ACTIVE"
    COMMITTED = "COMMITTED"
    ROLLED_BACK = "ROLLED_BACK"
    UNKNOWN = "UNKNOWN"


@runtime_checkable
class RepositoryUnitOfWorkPort(Protocol):
    """Transaction-scoped repository access without a raw connection."""

    @property
    def transaction_ref(self) -> str:
        """Opaque identity for this exact outer transaction."""
        ...

    @property
    def outcome(self) -> UnitOfWorkOutcome:
        """ACTIVE inside the context; final owner outcome after context exit."""
        ...

    def repository(self, name: str) -> object:
        """Return a named repository participating in the active transaction."""
        ...


@runtime_checkable
class UnitOfWorkFactoryPort(Protocol):
    """Provider-neutral transaction lifecycle boundary."""

    def transaction(self) -> AbstractContextManager[RepositoryUnitOfWorkPort]:
        """Open a transaction and yield its repository-only view."""
        ...


class RepositoryNotFound(KeyError):
    """A requested repository was not registered in this unit of work."""


class SQLiteRepositoryUnitOfWork:
    """Repository-only view over one active SQLite transaction."""

    def __init__(self, repositories: Mapping[str, object], transaction_ref: str):
        if not isinstance(transaction_ref, str) or not transaction_ref.strip():
            raise ValueError("transaction_ref is required")
        self._repositories = dict(repositories)
        self._transaction_ref = transaction_ref
        self._outcome = UnitOfWorkOutcome.ACTIVE

    @property
    def transaction_ref(self) -> str:
        return self._transaction_ref

    @property
    def outcome(self) -> UnitOfWorkOutcome:
        return self._outcome

    def _resolve(self, outcome: UnitOfWorkOutcome) -> None:
        if self._outcome != UnitOfWorkOutcome.ACTIVE:
            raise RuntimeError("unit-of-work outcome has already been resolved")
        if outcome == UnitOfWorkOutcome.ACTIVE:
            raise ValueError("final unit-of-work outcome cannot remain ACTIVE")
        self._outcome = outcome

    def repository(self, name: str) -> object:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("repository name is required")
        try:
            return self._repositories[name]
        except KeyError as exc:
            raise RepositoryNotFound(name) from exc


class SQLiteRepositoryUnitOfWorkFactory:
    """SQLite reference transaction manager; never exposes connection on UoW."""

    def __init__(
        self, connection: sqlite3.Connection, *,
        repositories: Mapping[str, object] | None = None,
    ):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._repositories = dict(repositories or {})
        if any(
            not isinstance(name, str) or not name.strip() or value is None
            for name, value in self._repositories.items()
        ):
            raise ValueError("repository registrations require non-empty names and values")
        for name, repository in self._repositories.items():
            if getattr(repository, "connection", None) is not connection:
                raise ValueError(
                    f"SQLite repository {name!r} must expose the exact shared connection"
                )

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose connection identity for composition checks, not to handlers."""
        return self._connection

    def _commit(self) -> None:
        """Isolated seam for commit-acknowledgement fault injection in tests."""
        self._connection.commit()

    def _rollback(self) -> None:
        self._connection.rollback()

    def _rollback_and_refresh(self) -> None:
        """Rollback the shared transaction, then refresh registered cached views."""
        self._rollback()
        for repository in self._repositories.values():
            refresh = getattr(repository, "refresh_after_unit_of_work_rollback", None)
            if callable(refresh):
                refresh()

    @contextmanager
    def transaction(self):
        if self._connection.in_transaction:
            raise RuntimeError("unit of work cannot start inside a caller-owned transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        unit_of_work = SQLiteRepositoryUnitOfWork(
            self._repositories, transaction_ref=f"sqlite-uow:{uuid4().hex}",
        )
        try:
            yield unit_of_work
        except BaseException:
            if self._connection.in_transaction:
                try:
                    self._rollback_and_refresh()
                    unit_of_work._resolve(UnitOfWorkOutcome.ROLLED_BACK)
                except BaseException:
                    unit_of_work._resolve(UnitOfWorkOutcome.UNKNOWN)
            else:
                # The owner cannot prove whether a repository committed or the
                # acknowledgement was lost outside the expected lifecycle.
                unit_of_work._resolve(UnitOfWorkOutcome.UNKNOWN)
            raise
        else:
            try:
                if not self._connection.in_transaction:
                    raise RuntimeError("repository ended the transaction before its owner committed")
                self._commit()
                unit_of_work._resolve(UnitOfWorkOutcome.COMMITTED)
            except BaseException:
                if self._connection.in_transaction:
                    try:
                        self._rollback_and_refresh()
                        unit_of_work._resolve(UnitOfWorkOutcome.ROLLED_BACK)
                    except BaseException:
                        unit_of_work._resolve(UnitOfWorkOutcome.UNKNOWN)
                else:
                    # COMMIT may have succeeded even though its acknowledgement
                    # was lost. Exact-event reconciliation must resolve this.
                    unit_of_work._resolve(UnitOfWorkOutcome.UNKNOWN)
                raise
