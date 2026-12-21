"""Safe composition root for the Foundation-backed TIA runtime.

The factory requires a Foundation application and a workload credential
provider. It does not select a model, start a worker process, or activate tools.
"""
from __future__ import annotations

import sqlite3

from dataclasses import dataclass
from typing import Mapping

from group_foundation.application import FoundationApplication

from .execution import AgentExecutor
from .foundation_authorizer import (
    AgentWorkloadCredentialProvider,
    FoundationAgentCapabilityAuthorizer,
    FoundationModelUsageActorResolver,
    FoundationProviderUsageOverrunAuthorizer,
)
from .task_store import SQLiteAgentTaskStore
from .invocation_ledger import ToolInvocationLedger
from .model_invocation_ledger import ModelInvocationLedger
from .model_provider_registry import RoutedLLMRoleExecutor
from .model_usage_audit import SQLiteModelUsageAuditOutboxRelay
from .worker import TIAAgentTaskWorker
from .tool_broker import (
    ToolAdapter,
    ToolApprovalVerifier,
    ToolAuditSink,
    ToolBroker,
    ToolRegistry,
    TIASecretGateway,
)


@dataclass(frozen=True, slots=True)
class TIAAgentRuntime:
    """Explicitly composed reference runtime; lifecycle remains caller-owned."""

    worker: TIAAgentTaskWorker
    tool_broker: ToolBroker
    authorizer: FoundationAgentCapabilityAuthorizer
    model_invocation_ledger: ModelInvocationLedger
    model_usage_audit_relay: SQLiteModelUsageAuditOutboxRelay | None = None


def build_tia_agent_runtime(
    store: SQLiteAgentTaskStore,
    *,
    foundation: FoundationApplication,
    credential_provider: AgentWorkloadCredentialProvider,
    executor: AgentExecutor,
    tool_registry: ToolRegistry,
    tool_adapters: Mapping[str, ToolAdapter],
    invocation_ledger: ToolInvocationLedger,
    model_invocation_ledger: ModelInvocationLedger,
    audit_sink: ToolAuditSink,
    approval_verifier: ToolApprovalVerifier | None = None,
    capability_permissions: Mapping[str, str] | None = None,
    secret_gateway: TIASecretGateway | None = None,
    agent_capability_repository=None,
    allow_initial_alternate_claims: bool = False,
    incident_projection_recovery_runner=None,
) -> TIAAgentRuntime:
    """Wire task execution and every tool call through the same Foundation gate."""
    if store is None or executor is None or tool_registry is None:
        raise ValueError("task store, executor and tool registry are required")
    if not isinstance(allow_initial_alternate_claims, bool):
        raise TypeError("allow_initial_alternate_claims must be boolean")
    if allow_initial_alternate_claims and agent_capability_repository is None:
        raise ValueError("initial alternate claims require authoritative workforce composition")
    if invocation_ledger is None or audit_sink is None:
        raise ValueError("durable invocation ledger and payload-free audit sink are required")
    if model_invocation_ledger is None:
        raise ValueError("durable model invocation ledger is required")
    if isinstance(executor, RoutedLLMRoleExecutor) and executor.invocation_ledger is not model_invocation_ledger:
        raise ValueError("routed model executor and runtime must share the same model invocation ledger")
    if isinstance(executor, RoutedLLMRoleExecutor):
        if executor.model_usage_guard is None:
            raise ValueError("routed model executor requires a Business-scoped LOCAL/FREE model usage guard")
        if executor.model_usage_guard.connection is not getattr(model_invocation_ledger, "connection", None):
            raise ValueError("routed model usage guard and runtime invocation ledger must share the exact SQLite connection")
    if agent_capability_repository is not None:
        # Import workforce adapters lazily to avoid the catalog/task-binding
        # cycle through the broader group_operating_systems package.
        from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
        from .foundation_workforce_port import RepositoryFoundationWorkforceAdapter
        from .workforce_candidates import (
            FoundationExactWorkforceAssignmentVerifier,
            FoundationWorkerPrincipalReferenceResolver,
            TIAWorkforceCandidateResolver,
        )
        foundation_workforce_port = RepositoryFoundationWorkforceAdapter(
            foundation.repository,
        )
        if foundation_workforce_port.connection is not store.db:
            raise ValueError(
                "strict workforce composition requires Foundation and task store to share the exact SQLite connection"
            )
        if agent_capability_repository.connection is not store.db:
            raise ValueError(
                "strict workforce composition requires capability profiles and task store to share the exact SQLite connection"
            )
        if getattr(invocation_ledger, "connection", None) is not store.db:
            raise ValueError(
                "strict workforce composition requires tool invocation ledger and task store to share the exact SQLite connection"
            )
        candidate_resolver = TIAWorkforceCandidateResolver(
            foundation_workforce_port=foundation_workforce_port,
            principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(
                foundation_workforce_port,
            ),
            assignment_verifier=FoundationExactWorkforceAssignmentVerifier(
                foundation_workforce_port,
            ),
            profile_repository=agent_capability_repository,
            matching_engine=AgentCapabilityMatchingEngine(),
        )
        store.configure_workforce_candidate_resolution(
            candidate_resolver, required=True,
            allow_initial_alternate_claims=allow_initial_alternate_claims,
        )
    authorizer = FoundationAgentCapabilityAuthorizer(
        foundation,
        credential_provider=credential_provider,
        capability_permissions=capability_permissions,
    )
    worker = TIAAgentTaskWorker(
        store, authorizer=authorizer, executor=executor,
        incident_projection_recovery_runner=incident_projection_recovery_runner,
    )
    broker = ToolBroker(
        tool_registry, tool_adapters,
        capability_authorizer=authorizer,
        approval_verifier=approval_verifier,
        audit_sink=audit_sink,
        secret_gateway=secret_gateway,
        invocation_ledger=invocation_ledger,
    )
    model_usage_audit_relay = None
    if isinstance(executor, RoutedLLMRoleExecutor):
        model_usage_audit_relay = SQLiteModelUsageAuditOutboxRelay(
            executor.model_usage_guard.connection,
            foundation.repository,
            FoundationModelUsageActorResolver(
                foundation, credential_provider=credential_provider,
            ),
        )
    return TIAAgentRuntime(
        worker=worker, tool_broker=broker, authorizer=authorizer,
        model_invocation_ledger=model_invocation_ledger,
        model_usage_audit_relay=model_usage_audit_relay,
    )


def build_sqlite_tia_usage_overrun_service(
    *,
    foundation: FoundationApplication,
    credential_provider: AgentWorkloadCredentialProvider,
    connection: sqlite3.Connection,
    invocation_ledger,
    usage_guard,
    audit_sink,
):
    """Compose the reference overrun workflow with live Foundation approval checks.

    The SQLite transaction store verifies that Foundation and TIA use the same
    database. This factory does not start workers or authorize provider spend.
    """
    if foundation is None or connection is None or invocation_ledger is None or usage_guard is None:
        raise ValueError("Foundation, shared SQLite connection, invocation ledger and usage guard are required")
    from group_foundation.usage_overrun_approval import FoundationProviderUsageOverrunApprovalVerifier
    from .sqlite_reconciliation import SQLiteTIAReconciliationStore
    from .usage_overrun import (
        FoundationOwnerFinancialApprovalVerifier,
        RepositoryFoundationProviderUsageOverrunApprovalAdapter,
        TIAProviderUsageOverrunService,
    )

    owner_id = foundation.access.owner_id
    foundation_verifier = FoundationProviderUsageOverrunApprovalVerifier(
        foundation.repository, owner_id=owner_id,
    )
    foundation_approval_port = RepositoryFoundationProviderUsageOverrunApprovalAdapter(
        foundation.repository, foundation_verifier,
    )
    approval_verifier = FoundationOwnerFinancialApprovalVerifier(
        foundation_approval_port=foundation_approval_port,
        owner_id=owner_id,
    )
    authorizer = FoundationProviderUsageOverrunAuthorizer(
        foundation, credential_provider=credential_provider,
    )
    transaction_store = SQLiteTIAReconciliationStore(
        connection, invocation_ledger=invocation_ledger, usage_guard=usage_guard,
        foundation_approval_revalidator=approval_verifier,
    )
    return TIAProviderUsageOverrunService(
        cases=transaction_store, authorizer=authorizer,
        approval_verifier=approval_verifier,
        transaction_port=transaction_store, audit_sink=audit_sink,
    )
