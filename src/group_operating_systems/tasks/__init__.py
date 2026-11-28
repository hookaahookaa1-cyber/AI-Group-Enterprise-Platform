"""Task and assignment workflow domain contracts."""

from .application import TaskCreationApplicationService, TaskCreationError
from .contracts import TaskExecutionEnvelope
from .lifecycle import TaskLifecyclePolicy, TaskTransitionError
from .models import TaskRecord, TaskTransitionRecord
from .sqlite_execution_contracts import (
    SQLiteTaskExecutionContractRepository,
    TaskExecutionContractAlreadyExists,
    TaskExecutionContractNotFound,
    TaskExecutionContractVersionUnsupported,
    TaskExecutionIdempotencyConflict,
)
from .sqlite_repository import (
    SQLiteTaskRepository,
    TaskAlreadyExists,
    TaskConcurrencyConflict,
    TaskNotFound,
    TaskScopeChangeRejected,
)

__all__ = [
    "SQLiteTaskExecutionContractRepository",
    "SQLiteTaskRepository",
    "TaskAlreadyExists",
    "TaskConcurrencyConflict",
    "TaskCreationApplicationService",
    "TaskCreationError",
    "TaskExecutionContractAlreadyExists",
    "TaskExecutionContractNotFound",
    "TaskExecutionContractVersionUnsupported",
    "TaskExecutionEnvelope",
    "TaskExecutionIdempotencyConflict",
    "TaskLifecyclePolicy",
    "TaskNotFound",
    "TaskScopeChangeRejected",
    "TaskRecord",
    "TaskTransitionError",
    "TaskTransitionRecord",
]
