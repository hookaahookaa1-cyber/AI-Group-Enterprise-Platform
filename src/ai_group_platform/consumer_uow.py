"""Backward-compatible consumer aliases for the shared unit-of-work contract.

The generic ports live in :mod:`ai_group_platform.unit_of_work`; the consumer
inbox uses the same repository-only transaction boundary.
"""
from .unit_of_work import (
    RepositoryNotFound as ConsumerRepositoryNotFound,
    RepositoryUnitOfWorkPort as ConsumerUnitOfWorkPort,
    SQLiteRepositoryUnitOfWork as SQLiteConsumerUnitOfWork,
    SQLiteRepositoryUnitOfWorkFactory as SQLiteConsumerUnitOfWorkFactory,
    UnitOfWorkFactoryPort as ConsumerUnitOfWorkFactoryPort,
)

__all__ = [
    "ConsumerRepositoryNotFound",
    "ConsumerUnitOfWorkPort",
    "ConsumerUnitOfWorkFactoryPort",
    "SQLiteConsumerUnitOfWork",
    "SQLiteConsumerUnitOfWorkFactory",
]
