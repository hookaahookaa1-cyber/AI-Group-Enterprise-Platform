"""Declarative TIA agent roles, skills and queued-task contracts."""

from .catalog import AgentRoleSpec, RoleCatalog, SkillSpec, TIA_ROLE_CATALOG
from .contracts import (
    AgentTaskContractError,
    AgentTaskEnvelope,
    AgentTaskResult,
    AgentTaskStatus,
    validate_result_for_task,
)

__all__ = [
    "AgentRoleSpec", "RoleCatalog", "SkillSpec", "TIA_ROLE_CATALOG",
    "AgentTaskContractError", "AgentTaskEnvelope", "AgentTaskResult",
    "AgentTaskStatus", "validate_result_for_task",
]
