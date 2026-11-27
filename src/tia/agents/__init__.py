"""Declarative TIA agent roles, skills, task contracts and execution boundary."""

from .catalog import AgentRoleSpec, RoleCatalog, SkillSpec, TIA_ROLE_CATALOG
from .contracts import (
    AgentTaskContractError, AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus,
    validate_result_for_task,
)
from .model_runtime import (
    AgentPromptSpec, DEFAULT_PROMPTS, LLMRoleExecutor, ModelAdapter, ModelRequest,
    ModelResponse, ModelRuntimeError, PromptRegistry, StructuredOutputValidator,
    ValidatedAgentOutput,
)
from .model_evaluation import (\n    BenchmarkCase, DEFAULT_SYNTHETIC_BENCHMARK, EvaluationCaseResult,\n    EvaluationObservation, EvaluationThresholds, ModelEvaluationError,\n    ModelEvaluationReport, ModelEvaluationRunner,\n)\nfrom .model_routing import (
    ConfiguredModelRouter, DataClassification, ModelRoute, ModelRouteNotFound,
    ModelSelection, ModelTarget, ModelTier, ModelRoutingError, NoEligibleModel,
)
from .tool_broker import (
    ToolAccessDenied, ToolAdapter, ToolApprovalVerifier, ToolAuditSink,
    ToolBroker, ToolBrokerError, ToolCallResult, ToolEffect, ToolRegistry, ToolSpec,
)
from .execution import (
    AgentCapabilityAuthorizer, AgentExecutionContext, AgentExecutionDenied,
    AgentExecutionService, AgentExecutionTimeout, AgentExecutor,
)

__all__ = [
    "AgentRoleSpec", "RoleCatalog", "SkillSpec", "TIA_ROLE_CATALOG",
    "AgentTaskContractError", "AgentTaskEnvelope", "AgentTaskResult",
    "AgentTaskStatus", "validate_result_for_task",
    "AgentCapabilityAuthorizer", "AgentExecutionContext", "AgentExecutionDenied",
    "AgentExecutionService", "AgentExecutionTimeout", "AgentExecutor",
    "ToolAccessDenied", "ToolAdapter", "ToolApprovalVerifier", "ToolAuditSink",
    "ToolBroker", "ToolBrokerError", "ToolCallResult", "ToolEffect", "ToolRegistry", "ToolSpec",
    "AgentPromptSpec", "DEFAULT_PROMPTS", "LLMRoleExecutor", "ModelAdapter",
    "ModelRequest", "ModelResponse", "ModelRuntimeError", "PromptRegistry",
    "StructuredOutputValidator", "ValidatedAgentOutput",
    "BenchmarkCase", "DEFAULT_SYNTHETIC_BENCHMARK", "EvaluationCaseResult",\n    "EvaluationObservation", "EvaluationThresholds", "ModelEvaluationError",\n    "ModelEvaluationReport", "ModelEvaluationRunner",\n    "ConfiguredModelRouter", "DataClassification", "ModelRoute", "ModelRouteNotFound",
    "ModelSelection", "ModelTarget", "ModelTier", "ModelRoutingError", "NoEligibleModel",
]
