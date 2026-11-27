"""Scoped knowledge metadata and evidence-reference management."""

from .lifecycle import KnowledgeLifecyclePolicy, KnowledgeTransitionError
from .models import KnowledgeRecord, KnowledgeStatus, KnowledgeTransitionRecord
from .sqlite_repository import (
    KnowledgeAlreadyExists, KnowledgeConcurrencyConflict,
    KnowledgeNotFound, KnowledgeOwnershipChangeRejected,
    SQLiteKnowledgeRepository,
)

__all__ = [
    "KnowledgeAlreadyExists", "KnowledgeConcurrencyConflict",
    "KnowledgeLifecyclePolicy", "KnowledgeNotFound", "KnowledgeOwnershipChangeRejected",
    "KnowledgeRecord", "KnowledgeStatus", "SQLiteKnowledgeRepository",
    "KnowledgeTransitionError", "KnowledgeTransitionRecord",
]
