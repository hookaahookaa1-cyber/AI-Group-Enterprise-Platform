"""Task and assignment workflow domain contracts."""

from .contracts import TaskExecutionEnvelope
from .lifecycle import TaskLifecyclePolicy, TaskTransitionError
from .models import TaskRecord, TaskTransitionRecord
from .sqlite_repository import (
    SQLiteTaskRepository,
    TaskAlreadyExists,
    TaskConcurrencyConflict,
    TaskNotFound,
    TaskScopeChangeRejected,
)

__all__ = [
    "SQLiteTaskRepository",
    "TaskAlreadyExists",
    "TaskConcurrencyConflict",
    "TaskExecutionEnvelope",
    "TaskLifecyclePolicy",
    "TaskNotFound",
    "TaskScopeChangeRejected",
    "TaskRecord",
    "TaskTransitionError",
    "TaskTransitionRecord",
]
