"""Provider-neutral consumer unit-of-work contracts and SQLite reference adapter.

A consumer unit of work exposes application repositories, never a database
connection. Repositories supplied to the SQLite adapter must be bound to the
same connection and must not commit independently; the adapter owns the
transaction that also contains the inbox deduplication marker.
"""
from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
from typing import Mapping, Protocol, runtime_checkable
import sqlite3


@runtime_checkable
class ConsumerUnitOfWorkPort(Protocol):
    """Transaction-scoped access to application repositories."""

    def repository(self, name: str) -> object:
        """Return a named repository participating in this unit of work."""
        ...


@runtime_checkable
class ConsumerUnitOfWorkFactoryPort(Protocol):
    """Creates atomic consumer transactions shared with inbox deduplication."""

    def transaction(self) -> AbstractContextManager[ConsumerUnitOfWorkPort]:
        ...


class ConsumerRepositoryNotFound(KeyError):
    pass


class SQLiteConsumerUnitOfWork:
    """Repository-only view over one active SQLite transaction."""

    def __init__(self, repositories: Mapping[str, object]):
        self._repositories = dict(repositories)

    def repository(self, name: str) -> object:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("repository name is required")
        try:
            return self._repositories[name]
        except KeyError as exc:
            raise ConsumerRepositoryNotFound(name) from exc


class SQLiteConsumerUnitOfWorkFactory:
    """SQLite reference transaction manager; never exposes its connection."""

    def __init__(self, connection: sqlite3.Connection, *, repositories: Mapping[str, object] | None = None):
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._repositories = dict(repositories or {})
        if any(not isinstance(name, str) or not name.strip() or value is None
               for name, value in self._repositories.items()):
            raise ValueError("repository registrations require non-empty names and values")
        for name, repository in self._repositories.items():
            repository_connection = getattr(repository, "connection", None)
            if repository_connection is not connection:
                raise ValueError(
                    f"SQLite consumer repository {name!r} must expose the exact shared connection"
                )

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose the exact connection for SQLite inbox/UoW composition checks."""
        return self._connection

    @contextmanager
    def transaction(self):
        if self._connection.in_transaction:
            raise RuntimeError("consumer unit of work cannot start inside a caller-owned transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            yield SQLiteConsumerUnitOfWork(self._repositories)
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
