"""Provider-neutral repository unit-of-work ports and SQLite reference adapter.

The unit-of-work object exposes named application repositories only. The
factory owns transaction begin/commit/rollback; repositories participating in
a SQLite unit must share the exact connection and must not commit themselves.
This is a reference adapter, not a production database selection.
"""
from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
import sqlite3
from typing import Mapping, Protocol, runtime_checkable


@runtime_checkable
class RepositoryUnitOfWorkPort(Protocol):
    """Transaction-scoped repository access without a raw connection."""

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

    def __init__(self, repositories: Mapping[str, object]):
        self._repositories = dict(repositories)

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

    @contextmanager
    def transaction(self):
        if self._connection.in_transaction:
            raise RuntimeError("unit of work cannot start inside a caller-owned transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            yield SQLiteRepositoryUnitOfWork(self._repositories)
            self._connection.commit()
        except BaseException:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise
