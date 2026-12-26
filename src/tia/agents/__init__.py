"""Declarative TIA agent roles, skills, task contracts and execution boundary."""

from .catalog import AgentRoleSpec, RoleCatalog, SkillSpec, TIA_ROLE_CATALOG
from .contracts import (
    AgentTaskContractError, AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus,
    validate_result_for_task,
)
from .model_runtime import (
    AgentPromptSpec, DEFAULT_PROMPTS, LLMRoleExecutor, ModelAdapter, ModelRequest,
    ModelCancellationAcknowledgement, ModelExecutionTargetBinding, ModelResponse,
    ModelRuntimeError, PromptRegistry, StructuredOutputValidator, ValidatedAgentOutput,
)
from .model_invocation_ledger import (
    ModelInvocationAttempt, ModelInvocationLedger,
    ModelInvocationReconciliationRequired, SQLiteModelInvocationLedger,
)
from .postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from .postgres_model_usage_governance import PostgreSQLModelUsageGuard
from .postgres_model_usage_typed_audit import PostgreSQLModelUsageAuditOutboxRelay
from .postgres_reconciliation import PostgreSQLTIAReconciliationStore, PostgreSQLTIAUsageOverrunStore
from .model_provider_registry import (
    ModelAdapterRegistration, ModelAdapterRegistryError,
    ModelProviderAdapterRegistry, RoutedLLMRoleExecutor,
)
from .model_evaluation import (
    BenchmarkCase, DEFAULT_SYNTHETIC_BENCHMARK, EvaluationCaseResult,
    EvaluationObservation, EvaluationThresholds, ModelEvaluationError,
    ModelEvaluationReport, ModelEvaluationRunner,
)
from .model_pool import (
    ModelPoolConfig, ModelPoolKey, ModelPoolManager, ModelPoolSnapshot,
    ModelPoolUnavailable, ModelRateLimitError, PooledModelAdapter,
)
from .postgres_intake_payload_mapping import (
    IntakePayloadMappingError,
    IntakePayloadMappingNotReady,
    IntakePayloadMappingSetWriteOutcome,
    PostgreSQLIntakePayloadMappingRepository,
    POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
)
from .postgres_intake_mapping_audit import (
    IntakeMappingAuditBatchResult,
    IntakeMappingAuditRelayError,
    IntakeMappingAuditSnapshot,
    IntakeMappingD05DispositionReader,
    IntakeMappingD05EventDisposition,
    PostgreSQLIntakePayloadMappingAuditRelay,
)
from .task_payload_intake_planner import (
    IntakePayloadFieldMappingProposal,
    IntakePayloadMappingSetMetadata,
    IntakeTaskPayloadFieldMapping,
    IntakeTaskPayloadPlanError,
    VerifiedIntakePayloadMappingSet,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
    build_intake_task_payload_provenance_plan,
)
from .task_payload_provenance_attestor import (
    D03TaskPayloadProvenanceAttestor,
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
    build_d03_task_payload_classification_resolver,
)
from .task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    ManifestTaskClassificationResolver,
    TaskPayloadEvidenceBinding,
    TaskPayloadFieldBinding,
    TaskPayloadProvenanceError,
    TaskPayloadProvenanceManifest,
)
from .model_routing import (
    ConfiguredModelRouter, DataClassification, ModelRoute, ModelRouteNotFound,
    ModelSelection, ModelTarget, ModelTier, ModelRoutingError, NoEligibleModel,
)
from .audit_sink import FoundationRegistryToolAuditSink
from .postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from .postgres_task_store import PostgreSQLAgentTaskStore
from .postgres_authenticated_d03_intake_reader import (
    build_postgres_authenticated_d03_intake_mapping_reader,
)
from .postgres_task_provenance import (
    PostgreSQLD03TaskProvenanceComposition,
    PostgreSQLTaskPayloadProvenancePlanStore,
    TaskPayloadProvenancePlanConflict,
    TaskPayloadProvenancePlanStoreError,
    build_postgres_d03_task_provenance_composition,
)
from .invocation_ledger import (
    SQLiteTIAToolInvocationLedger, ToolIdempotencyConflict,
    ToolInvocationLedger, ToolInvocationLeaseFenceRejected, ToolReconciliationRequired,
)
from .operational_incidents import (
    TIAIncidentProjection, TIAIncidentProjectionError,
    TIAReconciliationIncidentProjector,
)
from .incident_projection_recovery import (
    TIAIncidentProjectionRecoveryReport, TIAIncidentProjectionRecoveryWorker,
)
from .incident_projection_context import TIAReconciliationCaseExecutionContextResolver
from .incident_projection_scope import (
    TIAFoundationIncidentProjectionScopeProvider,
    TIAIncidentProjectionRecoveryRun,
    TIAIncidentProjectionRecoveryRunner,
)
from .reconciliation import (
    CoordinatedResolution, NoExecutionEvidence, ProviderResultEvidence,
    ReconciliationAction, ReconciliationCase, ReconciliationDenied,
    ReconciliationEvidenceRejected, ReconciliationPartialFailure,
    ReconciliationStatus, TIAReconciliationService, VerifiedEvidence,
)
from .sqlite_reconciliation import ReconciliationStoreConflict, SQLiteTIAReconciliationStore
from .tool_broker import (
    DestinationFencedSecretAwareToolAdapter, DestinationFencedToolAdapter,
    ToolAccessDenied, ToolAdapter, ToolApprovalVerifier, ToolAuditSink,
    ToolBroker, ToolBrokerError, ToolCallResult, ToolEffect, ToolLeaseFenceRejected,
    ToolRegistry, ToolSpec,
)
from .foundation_authorizer import (
    FoundationProviderUsageOverrunAuthorizer, FoundationTIAIncidentProjectionInvoker,
    FoundationTaskTrustedContextProvider,
)
from .runtime import TIAAgentRuntime, build_tia_agent_runtime, build_sqlite_tia_usage_overrun_service
from .usage_overrun import (
    FoundationOwnerFinancialApprovalVerifier, ProviderUsageOverrunCase,
    TIAProviderUsageOverrunService, VerifiedOwnerFinancialApproval,
)
from .execution import (
    AgentCapabilityAuthorizer, AgentExecutionContext, AgentExecutionDenied,
    AgentExecutionService, AgentExecutionTimeout, AgentExecutor,
)

__all__ = [
    "AgentRoleSpec", "RoleCatalog", "SkillSpec", "TIA_ROLE_CATALOG",
    "FoundationProviderUsageOverrunAuthorizer", "FoundationTIAIncidentProjectionInvoker",
    "FoundationTaskTrustedContextProvider",
    "FoundationOwnerFinancialApprovalVerifier",
    "ProviderUsageOverrunCase", "TIAProviderUsageOverrunService",
    "VerifiedOwnerFinancialApproval", "TIAAgentRuntime", "build_tia_agent_runtime",
    "build_sqlite_tia_usage_overrun_service",
    "AgentTaskContractError", "AgentTaskEnvelope", "AgentTaskResult",
    "AgentTaskStatus", "validate_result_for_task",
    "AgentCapabilityAuthorizer", "AgentExecutionContext", "AgentExecutionDenied",
    "AgentExecutionService", "AgentExecutionTimeout", "AgentExecutor",
    "ToolAccessDenied", "ToolAdapter", "ToolApprovalVerifier", "ToolAuditSink",
    "ToolBroker", "ToolBrokerError", "ToolCallResult", "ToolEffect", "ToolRegistry", "ToolSpec",
    "FoundationRegistryToolAuditSink",
    "TIAIncidentProjection", "TIAIncidentProjectionError", "TIAReconciliationIncidentProjector",
    "TIAIncidentProjectionRecoveryReport", "TIAIncidentProjectionRecoveryWorker",
    "TIAReconciliationCaseExecutionContextResolver",
    "TIAFoundationIncidentProjectionScopeProvider",
    "TIAIncidentProjectionRecoveryRun", "TIAIncidentProjectionRecoveryRunner",
    "ReconciliationStoreConflict", "SQLiteTIAReconciliationStore",
    "CoordinatedResolution", "NoExecutionEvidence", "ProviderResultEvidence",
    "ReconciliationAction", "ReconciliationCase", "ReconciliationDenied",
    "ReconciliationEvidenceRejected", "ReconciliationPartialFailure",
    "ReconciliationStatus", "TIAReconciliationService", "VerifiedEvidence",
    "SQLiteTIAToolInvocationLedger", "PostgreSQLTIAToolInvocationLedger", "PostgreSQLAgentTaskStore", "ToolIdempotencyConflict",
    "ToolInvocationLedger", "ToolReconciliationRequired",
    "AgentPromptSpec", "DEFAULT_PROMPTS", "LLMRoleExecutor", "ModelAdapter",
    "ModelRequest", "ModelCancellationAcknowledgement", "ModelExecutionTargetBinding",
    "ModelResponse", "ModelRuntimeError", "PromptRegistry",
    "StructuredOutputValidator", "ValidatedAgentOutput",
    "ModelInvocationAttempt", "ModelInvocationLedger",
    "ModelInvocationReconciliationRequired", "SQLiteModelInvocationLedger",
    "PostgreSQLModelInvocationLedger", "PostgreSQLModelUsageGuard", "PostgreSQLModelUsageAuditOutboxRelay", "PostgreSQLTIAReconciliationStore", "PostgreSQLTIAUsageOverrunStore",
    "ModelAdapterRegistration", "ModelAdapterRegistryError",
    "ModelProviderAdapterRegistry", "RoutedLLMRoleExecutor",
    "BenchmarkCase", "DEFAULT_SYNTHETIC_BENCHMARK", "EvaluationCaseResult",
    "EvaluationObservation", "EvaluationThresholds", "ModelEvaluationError",
    "ModelEvaluationReport", "ModelEvaluationRunner",
    "ModelPoolConfig", "ModelPoolKey", "ModelPoolManager", "ModelPoolSnapshot",
    "ModelPoolUnavailable", "ModelRateLimitError", "PooledModelAdapter",
    "D03TaskPayloadProvenanceAttestor", "TaskPayloadEvidencePlan",
    "TaskPayloadFieldPlan", "TaskPayloadProvenancePlan",
    "build_d03_task_payload_classification_resolver",
    "D03EvidenceIntegrityReceipt", "ManifestTaskClassificationResolver",
    "TaskPayloadEvidenceBinding", "TaskPayloadFieldBinding",
    "TaskPayloadProvenanceError", "TaskPayloadProvenanceManifest",
    "ConfiguredModelRouter", "DataClassification", "ModelRoute", "ModelRouteNotFound",
    "ModelSelection", "ModelTarget", "ModelTier", "ModelRoutingError", "NoEligibleModel",
    "PostgreSQLD03TaskProvenanceComposition",
    "PostgreSQLTaskPayloadProvenancePlanStore",
    "TaskPayloadProvenancePlanConflict", "TaskPayloadProvenancePlanStoreError",
    "build_postgres_d03_task_provenance_composition",
    "IntakePayloadMappingError", "IntakePayloadMappingNotReady",
    "IntakePayloadMappingSetWriteOutcome", "PostgreSQLIntakePayloadMappingRepository",
    "POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS",
    "IntakeMappingAuditBatchResult", "IntakeMappingAuditRelayError",
    "IntakeMappingAuditSnapshot", "IntakeMappingD05DispositionReader",
    "IntakeMappingD05EventDisposition", "PostgreSQLIntakePayloadMappingAuditRelay",
    "IntakePayloadFieldMappingProposal", "IntakePayloadMappingSetMetadata",
    "IntakeTaskPayloadFieldMapping", "IntakeTaskPayloadPlanError",
    "VerifiedIntakePayloadMappingSet",
    "TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID",
    "TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION",
    "TIA_INTAKE_MAPPING_POLICY_PURPOSE",
    "build_intake_task_payload_provenance_plan",
    "build_postgres_authenticated_d03_intake_mapping_reader",
]
