"""Declarative TIA agent roles, skills, task contracts and execution boundary."""

from .catalog import AgentRoleSpec, RoleCatalog, SkillSpec, TIA_ROLE_CATALOG
from .contracts import (
    AgentTaskContractError,
    AgentTaskEnvelope,
    AgentTaskResult,
    AgentTaskStatus,
    validate_result_for_task,
)
from .execution import (
    AgentCapabilityAuthorizer,
    AgentExecutionContext,
    AgentExecutionDenied,
    AgentExecutionService,
    AgentExecutionTimeout,
    AgentExecutor,
)

__all__ = [
    "AgentRoleSpec", "RoleCatalog", "SkillSpec", "TIA_ROLE_CATALOG",
    "AgentTaskContractError", "AgentTaskEnvelope", "AgentTaskResult",
    "AgentTaskStatus", "validate_result_for_task",
    "AgentCapabilityAuthorizer", "AgentExecutionContext",
    "AgentExecutionDenied", "AgentExecutionService",
    "AgentExecutionTimeout", "AgentExecutor",
]
