"""Scoped knowledge metadata and evidence-reference management."""

from .lifecycle import KnowledgeLifecyclePolicy, KnowledgeTransitionError
from .models import KnowledgeRecord, KnowledgeStatus, KnowledgeTransitionRecord

__all__ = [
    "KnowledgeLifecyclePolicy", "KnowledgeRecord", "KnowledgeStatus",
    "KnowledgeTransitionError", "KnowledgeTransitionRecord",
]
