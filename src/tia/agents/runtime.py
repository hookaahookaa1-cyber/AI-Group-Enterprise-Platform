"""Safe composition root for the Foundation-backed TIA runtime.

The factory requires a Foundation application and a workload credential
provider. It does not select a model, start a worker process, or activate tools.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Mapping

from group_foundation.application import FoundationApplication

from .execution import AgentExecutor
from .contracts import AgentTaskEnvelope
from .recovery import AgentFailureClass, AgentWorkerCandidate
from .effect_journal import (
    CompositeToolAuditSink, SQLiteToolEffectJournal,
    ToolEffectReconciliationAuthorizer,
)
from .foundation_authorizer import (
    AgentWorkloadCredentialProvider,
    FoundationAgentCapabilityAuthorizer,
)
from .task_store import SQLiteAgentTaskStore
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
    effect_journal: SQLiteToolEffectJournal


def build_tia_agent_runtime(
    store: SQLiteAgentTaskStore,
    *,
    foundation: FoundationApplication,
    credential_provider: AgentWorkloadCredentialProvider,
    executor: AgentExecutor,
    tool_registry: ToolRegistry,
    tool_adapters: Mapping[str, ToolAdapter],
    approval_verifier: ToolApprovalVerifier | None = None,
    audit_sink: ToolAuditSink | None = None,
    capability_permissions: Mapping[str, str] | None = None,
    secret_gateway: TIASecretGateway | None = None,
    reconciliation_authorizer: ToolEffectReconciliationAuthorizer | None = None,
    failure_classifier: Callable[[Exception], AgentFailureClass] | None = None,
    alternate_candidate_resolver: Callable[[AgentTaskEnvelope, str], AgentWorkerCandidate | None] | None = None,
) -> TIAAgentRuntime:
    """Wire task execution and every tool call through the same Foundation gate."""
    if store is None or executor is None or tool_registry is None:
        raise ValueError("task store, executor and tool registry are required")
    authorizer = FoundationAgentCapabilityAuthorizer(
        foundation,
        credential_provider=credential_provider,
        capability_permissions=capability_permissions,
    )
    worker = TIAAgentTaskWorker(
        store, authorizer=authorizer, executor=executor,
        failure_classifier=failure_classifier,
        alternate_candidate_resolver=alternate_candidate_resolver,
    )
    effect_journal = SQLiteToolEffectJournal(
        store.db, resolution_authorizer=reconciliation_authorizer,
        lease_validator=store.is_current_attempt,
    )
    effective_audit_sink = (
        CompositeToolAuditSink(effect_journal, audit_sink)
        if audit_sink is not None else effect_journal
    )
    broker = ToolBroker(
        tool_registry, tool_adapters,
        capability_authorizer=authorizer,
        approval_verifier=approval_verifier,
        audit_sink=effective_audit_sink,
        secret_gateway=secret_gateway,
        lease_validator=store.is_current_attempt,
    )
    return TIAAgentRuntime(
        worker=worker, tool_broker=broker, authorizer=authorizer,
        effect_journal=effect_journal,
    )
