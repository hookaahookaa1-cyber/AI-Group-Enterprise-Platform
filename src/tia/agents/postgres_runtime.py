"""Non-activatable PostgreSQL composition for the TIA worker and optional recovery loop.

This composition deliberately excludes ToolBroker, tool adapters, secret gateways,
and ToolAuditSink. EC-08 remains a hard gate for that separate execution path.
The caller owns the psycopg connection, schema migrations and process lifecycle.
Model-usage outbox delivery is opt-in through a separate Foundation audit connection.
This factory performs no deployment or activation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from ai_group_platform.incidents import IncidentSeverity
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox
from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from group_operating_systems.workforce.agent_matching import AgentCapabilityMatchingEngine
from group_operating_systems.workforce.postgres_agent_repository import (
    PostgreSQLAgentCapabilityRepository,
)

from .execution import AgentExecutor
from .foundation_authorizer import (
    AgentWorkloadCredentialProvider,
    FoundationAgentCapabilityAuthorizer,
    FoundationModelUsageActorResolver,
    FoundationWorkloadAuthorizationPort,
    FoundationTIAIncidentProjectionInvoker,
)
from .incident_projection_context import TIAReconciliationCaseExecutionContextResolver
from .incident_projection_recovery import TIAIncidentProjectionRecoveryWorker
from .incident_projection_scope import (
    TIAFoundationIncidentProjectionScopeProvider,
    TIAIncidentProjectionRecoveryRunner,
)
from .postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort
from .postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from .postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from .postgres_model_usage_typed_audit import PostgreSQLModelUsageAuditOutboxRelay
from .postgres_model_usage_governance import PostgreSQLModelUsageGuard
from .postgres_reconciliation import PostgreSQLTIAReconciliationStore
from .postgres_tool_broker import PostgreSQLTIAToolBrokerComponents
from .postgres_task_store import PostgreSQLAgentTaskStore
from .postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
from .worker import TIAAgentTaskWorker
from .workforce_candidates import (
    FoundationExactWorkforceAssignmentVerifier,
    FoundationWorkerPrincipalReferenceResolver,
    TIAWorkforceCandidateResolver,
)


@dataclass(frozen=True, slots=True)
class PostgreSQLTIAIncidentProjectionComponents:
    """Caller-composed, exact-connection PostgreSQL recovery graph."""

    connection: Any
    task_store: PostgreSQLAgentTaskStore
    model_invocation_ledger: PostgreSQLModelInvocationLedger
    model_usage_guard: PostgreSQLModelUsageGuard
    tool_invocation_ledger: PostgreSQLTIAToolInvocationLedger
    provider_usage_guard: PostgreSQLProviderUsageGuard
    foundation_workforce_port: Any
    foundation_authorization: FoundationWorkloadAuthorizationPort
    credential_provider: AgentWorkloadCredentialProvider
    reconciliation_store: PostgreSQLTIAReconciliationStore
    incident_registry: PostgreSQLIncidentRegistry
    notification_inbox: PostgreSQLInternalNotificationInbox
    projector: Any
    context_resolver: TIAReconciliationCaseExecutionContextResolver
    invoker: FoundationTIAIncidentProjectionInvoker
    recovery_worker: TIAIncidentProjectionRecoveryWorker
    scope_provider: TIAFoundationIncidentProjectionScopeProvider
    runner: TIAIncidentProjectionRecoveryRunner
    worker_role_id: str


def build_postgres_tia_incident_projection_components(
    connection: Any,
    *,
    task_store: PostgreSQLAgentTaskStore,
    model_invocation_ledger: PostgreSQLModelInvocationLedger,
    model_usage_guard: PostgreSQLModelUsageGuard,
    tool_invocation_ledger: PostgreSQLTIAToolInvocationLedger,
    provider_usage_guard: PostgreSQLProviderUsageGuard,
    foundation_workforce_port: Any,
    foundation_authorization: FoundationWorkloadAuthorizationPort,
    credential_provider: AgentWorkloadCredentialProvider,
    incident_registry: PostgreSQLIncidentRegistry,
    notification_inbox: PostgreSQLInternalNotificationInbox,
    projector: Any,
    worker_role_id: str,
) -> PostgreSQLTIAIncidentProjectionComponents:
    """Build the PostgreSQL case-recovery graph around explicitly composed services.

    The incident/notification services and projector are supplied by the caller
    because severity, role queue, Foundation context verification and scoped
    authorization are operational configuration, not inferred defaults.
    """
    if connection is None or not callable(getattr(connection, "cursor", None)) or not callable(
        getattr(connection, "transaction", None)
    ):
        raise TypeError("a caller-managed transaction-capable psycopg connection is required")
    exact_participants = (
        (task_store, "task store"),
        (model_invocation_ledger, "model invocation ledger"),
        (model_usage_guard, "model usage guard"),
        (tool_invocation_ledger, "TIA tool invocation ledger"),
        (provider_usage_guard, "provider usage guard"),
        (foundation_workforce_port, "Foundation workforce port"),
        (incident_registry, "PostgreSQL incident registry"),
        (notification_inbox, "PostgreSQL notification inbox"),
    )
    for participant, label in exact_participants:
        if getattr(participant, "connection", None) is not connection:
            raise ValueError(f"{label} must use the exact PostgreSQL TIA connection")
    if not isinstance(tool_invocation_ledger, PostgreSQLTIAToolInvocationLedger):
        raise TypeError("a PostgreSQL TIA tool invocation ledger is required")
    if not isinstance(provider_usage_guard, PostgreSQLProviderUsageGuard):
        raise TypeError("a PostgreSQL provider usage guard is required")
    if not isinstance(incident_registry, PostgreSQLIncidentRegistry):
        raise TypeError("a PostgreSQLIncidentRegistry is required")
    if not isinstance(notification_inbox, PostgreSQLInternalNotificationInbox):
        raise TypeError("a PostgreSQLInternalNotificationInbox is required")
    if not callable(getattr(projector, "project", None)):
        raise TypeError("a configured TIA reconciliation incident projector is required")
    incident_service = getattr(projector, "incident_service", None)
    notification_service = getattr(projector, "notification_service", None)
    if getattr(incident_service, "registry", None) is not incident_registry:
        raise ValueError("incident projector must use the exact PostgreSQL incident registry")
    if getattr(notification_service, "inbox", None) is not notification_inbox:
        raise ValueError("incident projector must use the exact PostgreSQL notification inbox")
    context_verifier = getattr(incident_service, "context_verifier", None)
    authorizer = getattr(incident_service, "authorizer", None)
    if context_verifier is None or not callable(getattr(context_verifier, "verify", None)):
        raise TypeError("incident service must use a Foundation trusted-context verifier")
    if getattr(notification_service, "context_verifier", None) is not context_verifier:
        raise ValueError("incident and notification services must share the exact trusted-context verifier")
    if authorizer is None or not callable(getattr(authorizer, "require_scope", None)):
        raise TypeError("incident service must use a Foundation scoped authorizer")
    if getattr(notification_service, "authorizer", None) is not authorizer:
        raise ValueError("incident and notification services must share the exact scoped authorizer")
    severity = getattr(projector, "severity", None)
    if not isinstance(severity, IncidentSeverity):
        raise ValueError("incident severity must be explicitly configured on the projector")
    recipient_role = getattr(projector, "recipient_role", None)
    membership = getattr(notification_service, "role_membership_verifier", None)
    if (
        not isinstance(recipient_role, str) or not recipient_role.strip()
        or not callable(getattr(membership, "is_configured_queue", None))
        or not callable(getattr(membership, "is_member", None))
        or not membership.is_configured_queue(recipient_role)
    ):
        raise ValueError("projector recipient role must have an explicit configured Foundation queue mapping")
    if getattr(membership, "assignment_verifier", None) is not foundation_workforce_port:
        raise ValueError("notification queue membership must use the exact Foundation workforce port")
    if not callable(getattr(projector, "clock", None)):
        raise TypeError("projector must have a timezone-aware clock")
    if not isinstance(worker_role_id, str) or not worker_role_id.startswith("tia.agent."):
        raise ValueError("worker_role_id must be an exact configured TIA role ID")
    if foundation_authorization is None or credential_provider is None:
        raise ValueError("Foundation workload authorization and credential provider are required")

    reconciliation_store = PostgreSQLTIAReconciliationStore(
        connection, invocation_ledger=tool_invocation_ledger, usage_guard=provider_usage_guard,
    )
    context_resolver = TIAReconciliationCaseExecutionContextResolver(task_store)
    invoker = FoundationTIAIncidentProjectionInvoker(
        foundation_authorization, credential_provider=credential_provider, projector=projector,
    )
    recovery_worker = TIAIncidentProjectionRecoveryWorker(
        cases=reconciliation_store, context_resolver=context_resolver, invoker=invoker,
    )
    scope_provider = TIAFoundationIncidentProjectionScopeProvider(
        foundation_workforce_port, worker_role_id=worker_role_id,
    )
    runner = TIAIncidentProjectionRecoveryRunner(
        scope_provider=scope_provider, recovery_worker=recovery_worker,
    )
    return PostgreSQLTIAIncidentProjectionComponents(
        connection=connection, task_store=task_store,
        model_invocation_ledger=model_invocation_ledger, model_usage_guard=model_usage_guard,
        tool_invocation_ledger=tool_invocation_ledger, provider_usage_guard=provider_usage_guard,
        foundation_workforce_port=foundation_workforce_port,
        foundation_authorization=foundation_authorization, credential_provider=credential_provider,
        reconciliation_store=reconciliation_store, incident_registry=incident_registry,
        notification_inbox=notification_inbox, projector=projector,
        context_resolver=context_resolver, invoker=invoker, recovery_worker=recovery_worker,
        scope_provider=scope_provider, runner=runner, worker_role_id=worker_role_id,
    )


@dataclass(frozen=True, slots=True)
class PostgreSQLTIAAgentRuntime:
    """Explicit worker-only composition; shared resources remain caller-owned."""

    worker: TIAAgentTaskWorker
    store: PostgreSQLAgentTaskStore
    authorizer: FoundationAgentCapabilityAuthorizer
    executor: AgentExecutor
    model_invocation_ledger: PostgreSQLModelInvocationLedger
    model_usage_guard: PostgreSQLModelUsageGuard
    foundation_workforce_port: PostgreSQLFoundationWorkforcePort
    capability_repository: PostgreSQLAgentCapabilityRepository
    model_usage_audit_relay: PostgreSQLModelUsageAuditOutboxRelay | None = None
    incident_projection_components: PostgreSQLTIAIncidentProjectionComponents | None = None
    tool_broker_components: PostgreSQLTIAToolBrokerComponents | None = None
    task_provenance_composition: PostgreSQLD03TaskProvenanceComposition | None = None
    activation_status: str = "NON_ACTIVATABLE"

    @property
    def tool_broker(self):
        return self.tool_broker_components.broker if self.tool_broker_components is not None else None

    @property
    def tool_audit_delivery_configured(self) -> bool:
        return self.tool_broker_components is not None

    @property
    def model_usage_audit_delivery_configured(self) -> bool:
        return self.model_usage_audit_relay is not None

    @property
    def incident_projection_recovery_configured(self) -> bool:
        return self.incident_projection_components is not None


@dataclass(slots=True)
class ManagedPostgreSQLTIAAgentRuntime:
    """Worker-runner adapter with an explicit caller-supplied resource cleanup action.

    The underlying runtime and all connections remain caller-owned. This wrapper
    only satisfies the managed worker lifecycle contract when the caller provides
    the exact cleanup action for resources it created.
    """

    runtime: PostgreSQLTIAAgentRuntime
    _close_resources: Callable[[], Any]
    _closed: bool = False

    @property
    def worker(self) -> TIAAgentTaskWorker:
        return self.runtime.worker

    @property
    def activation_status(self) -> str:
        return self.runtime.activation_status

    def close(self):
        if self._closed:
            return None
        self._closed = True
        return self._close_resources()


def manage_postgres_tia_agent_runtime(
    runtime: PostgreSQLTIAAgentRuntime,
    *,
    close_resources: Callable[[], Any],
) -> ManagedPostgreSQLTIAAgentRuntime:
    """Adapt a caller-composed runtime for worker_runner with explicit cleanup.

    No connection is closed implicitly. The callback must release only resources
    owned by the caller/factory and may be synchronous or awaitable.
    """
    if not isinstance(runtime, PostgreSQLTIAAgentRuntime):
        raise TypeError("PostgreSQLTIAAgentRuntime is required")
    if not callable(close_resources):
        raise TypeError("an explicit caller resource cleanup callback is required")
    return ManagedPostgreSQLTIAAgentRuntime(runtime, close_resources)


def build_postgres_tia_agent_runtime(
    connection: Any,
    *,
    store: PostgreSQLAgentTaskStore,
    foundation_authorization: FoundationWorkloadAuthorizationPort,
    credential_provider: AgentWorkloadCredentialProvider,
    executor: AgentExecutor,
    model_invocation_ledger: PostgreSQLModelInvocationLedger,
    model_usage_guard: PostgreSQLModelUsageGuard,
    capability_repository: PostgreSQLAgentCapabilityRepository,
    capability_permissions: Mapping[str, str] | None = None,
    foundation_workforce_port: PostgreSQLFoundationWorkforcePort | None = None,
    foundation_audit_repository: Any | None = None,
    allow_initial_alternate_claims: bool = False,
    incident_projection_components: PostgreSQLTIAIncidentProjectionComponents | None = None,
    foundation_agent_authorizer: FoundationAgentCapabilityAuthorizer | None = None,
    tool_broker_components: PostgreSQLTIAToolBrokerComponents | None = None,
    task_provenance_composition: PostgreSQLD03TaskProvenanceComposition | None = None,
) -> PostgreSQLTIAAgentRuntime:
    """Compose the PostgreSQL TIA worker and optional Foundation-scoped recovery loop.

    If incident projection components are supplied, the task store, model
    invocation/usage stores, TIA tool-invocation ledger, provider-usage guard,
    reconciliation, incident, notification and workforce stores must share the
    exact caller-owned psycopg connection. Tool invocation/provider usage stores
    are distinct from model invocation/model usage stores. The projector and its service objects are caller-composed
    so severity, recipient queue, context verification and scoped authorization
    remain explicit. When the runner is injected, the managed loop must pass the
    exact registered virtual-agent worker_id to every worker.run_once call; an
    omitted identity fails closed. The runtime remains NON_ACTIVATABLE.

    All persistence participants must share the exact caller-owned psycopg
    connection. The capability repository and Foundation workforce port are
    injected so this function does not apply migrations or create schema.
    Model usage is guarded and durably outboxed by the injected routed executor;
    delivery is opt-in through the separate FND-079 relay. The EC-08 ToolBroker
    typed-audit graph may also be injected, but it must share this exact worker
    authorizer and connection. If incident projection is enabled, its reconciliation
    store must share the ToolBroker's exact invocation ledger.
    """
    if connection is None or not callable(getattr(connection, "cursor", None)):
        raise TypeError("a caller-managed psycopg connection is required")
    if not callable(getattr(connection, "transaction", None)):
        raise TypeError("a transaction-capable psycopg connection is required")
    if not isinstance(store, PostgreSQLAgentTaskStore) or store.connection is not connection:
        raise ValueError("PostgreSQL task store must use the exact runtime connection")
    if not isinstance(model_invocation_ledger, PostgreSQLModelInvocationLedger):
        raise TypeError("PostgreSQL model invocation ledger is required")
    if model_invocation_ledger.connection is not connection:
        raise ValueError("model invocation ledger must use the exact runtime connection")
    if not isinstance(model_usage_guard, PostgreSQLModelUsageGuard):
        raise TypeError("PostgreSQL model usage guard is required")
    if model_usage_guard.connection is not connection:
        raise ValueError("model usage guard must use the exact runtime connection")
    if not isinstance(capability_repository, PostgreSQLAgentCapabilityRepository):
        raise TypeError("PostgreSQL agent capability repository is required")
    if capability_repository.connection is not connection:
        raise ValueError("capability repository must use the exact runtime connection")
    if getattr(executor, "invocation_ledger", None) is not model_invocation_ledger:
        raise ValueError("routed executor and runtime must share the exact model invocation ledger")
    if getattr(executor, "model_usage_guard", None) is not model_usage_guard:
        raise ValueError("routed executor and runtime must share the exact model usage guard")
    if task_provenance_composition is not None:
        if not isinstance(task_provenance_composition, PostgreSQLD03TaskProvenanceComposition):
            raise TypeError("PostgreSQLD03TaskProvenanceComposition is required")
        if task_provenance_composition.task_store is not store:
            raise ValueError("D03 provenance composition must use the exact runtime task store")
        if task_provenance_composition.plan_store.connection is not connection:
            raise ValueError("D03 provenance plan store must use the exact runtime PostgreSQL connection")
        resolver = task_provenance_composition.classification_resolver
        if not callable(getattr(resolver, "resolve_for_execution", None)):
            raise TypeError("D03 provenance resolver must support exact AgentExecutionContext resolution")
        if getattr(executor, "classification_resolver", None) is not resolver:
            raise ValueError("routed executor must use the exact D03 provenance resolver from the runtime composition")
    if not isinstance(allow_initial_alternate_claims, bool):
        raise TypeError("allow_initial_alternate_claims must be boolean")
    if foundation_authorization is None or credential_provider is None:
        raise ValueError("Foundation workload authorization and credential provider are required")
    if foundation_agent_authorizer is not None:
        if not isinstance(foundation_agent_authorizer, FoundationAgentCapabilityAuthorizer):
            raise TypeError("FoundationAgentCapabilityAuthorizer is required")
        if foundation_agent_authorizer.foundation is not foundation_authorization:
            raise ValueError("injected Foundation agent authorizer must use the exact workload authorization port")
        if foundation_agent_authorizer.credential_provider is not credential_provider:
            raise ValueError("injected Foundation agent authorizer must use the exact credential provider")
    if tool_broker_components is not None:
        if not isinstance(tool_broker_components, PostgreSQLTIAToolBrokerComponents):
            raise TypeError("PostgreSQLTIAToolBrokerComponents is required")
        if tool_broker_components.connection is not connection:
            raise ValueError("PostgreSQL ToolBroker must use the exact runtime connection")
        if not isinstance(tool_broker_components.invocation_ledger, PostgreSQLTIAToolInvocationLedger):
            raise TypeError("PostgreSQL ToolBroker invocation ledger is required")

    if incident_projection_components is not None and not isinstance(
        incident_projection_components, PostgreSQLTIAIncidentProjectionComponents
    ):
        raise TypeError("PostgreSQLTIAIncidentProjectionComponents is required")
    if incident_projection_components is not None and foundation_workforce_port is not None and (
        incident_projection_components.foundation_workforce_port is not foundation_workforce_port
    ):
        raise ValueError("incident projection and runtime must share the exact Foundation workforce port")
    workforce_port = (
        foundation_workforce_port
        if foundation_workforce_port is not None
        else incident_projection_components.foundation_workforce_port
        if incident_projection_components is not None
        else PostgreSQLFoundationWorkforcePort(connection)
    )
    if getattr(workforce_port, "connection", None) is not connection:
        raise ValueError("Foundation workforce port must use the exact runtime connection")
    required_port_methods = (
        "get_worker_directory_record", "resolve_principal_ref",
        "has_active_assignment", "list_active_business_scopes", "refresh_read_model",
    )
    if any(not callable(getattr(workforce_port, name, None)) for name in required_port_methods):
        raise TypeError("Foundation workforce port is incomplete")
    if incident_projection_components is not None:
        components = incident_projection_components
        exact_runtime_participants = (
            (components.connection, connection, "connection"),
            (components.task_store, store, "task store"),
            (components.model_invocation_ledger, model_invocation_ledger, "model invocation ledger"),
            (components.model_usage_guard, model_usage_guard, "model usage guard"),
            (components.foundation_workforce_port, workforce_port, "Foundation workforce port"),
            (components.foundation_authorization, foundation_authorization, "Foundation workload authorization"),
            (components.credential_provider, credential_provider, "workload credential provider"),
        )
        for actual, expected, label in exact_runtime_participants:
            if actual is not expected:
                raise ValueError(f"incident projection components must share the exact runtime {label}")
        if not isinstance(components.reconciliation_store, PostgreSQLTIAReconciliationStore):
            raise TypeError("PostgreSQL TIA reconciliation store is required")
        if not isinstance(components.incident_registry, PostgreSQLIncidentRegistry):
            raise TypeError("PostgreSQL incident registry is required")
        if not isinstance(components.notification_inbox, PostgreSQLInternalNotificationInbox):
            raise TypeError("PostgreSQL notification inbox is required")
        if not callable(getattr(components.projector, "project", None)):
            raise TypeError("configured TIA incident projector is required")
        if not isinstance(getattr(components.projector, "severity", None), IncidentSeverity) or not callable(
            getattr(components.projector, "clock", None)
        ):
            raise ValueError("incident severity and timezone-aware projector clock must be explicit")
        if not isinstance(components.worker_role_id, str) or not components.worker_role_id.startswith("tia.agent."):
            raise ValueError("exact TIA recovery worker role ID is required")
        if components.tool_invocation_ledger.connection is not connection:
            raise ValueError("TIA tool invocation ledger must use the exact runtime connection")
        if tool_broker_components is not None and (
            components.tool_invocation_ledger is not tool_broker_components.invocation_ledger
        ):
            raise ValueError("incident reconciliation must share the exact ToolBroker invocation ledger")
        if components.provider_usage_guard.connection is not connection:
            raise ValueError("provider usage guard must use the exact runtime connection")
        if components.reconciliation_store.connection is not connection:
            raise ValueError("reconciliation case store must use the exact runtime connection")
        if components.reconciliation_store.invocation_ledger is not components.tool_invocation_ledger:
            raise ValueError("reconciliation store must use the exact TIA tool invocation ledger")
        if components.reconciliation_store.usage_guard is not components.provider_usage_guard:
            raise ValueError("reconciliation store must use the exact provider usage guard")
        if components.incident_registry.connection is not connection or components.notification_inbox.connection is not connection:
            raise ValueError("incident and notification stores must use the exact runtime connection")
        if components.context_resolver.task_store is not store:
            raise ValueError("incident projection context resolver must use the exact runtime task store")
        if components.recovery_worker.cases is not components.reconciliation_store:
            raise ValueError("incident recovery worker must use the exact PostgreSQL reconciliation store")
        if components.recovery_worker.context_resolver is not components.context_resolver:
            raise ValueError("incident recovery worker must use the exact context resolver")
        if components.recovery_worker.invoker is not components.invoker:
            raise ValueError("incident recovery worker must use the exact Foundation invoker")
        if components.invoker.projector is not components.projector or components.invoker.credential_provider is not credential_provider:
            raise ValueError("Foundation invoker must use the exact projector and credential provider")
        if components.invoker.foundation is not foundation_authorization:
            raise ValueError("Foundation invoker must use the exact workload authorization port")
        if not callable(getattr(components.projector, "project", None)):
            raise TypeError("configured TIA incident projector is required")
        projector_incident_service = getattr(components.projector, "incident_service", None)
        projector_notification_service = getattr(components.projector, "notification_service", None)
        if getattr(projector_incident_service, "registry", None) is not components.incident_registry:
            raise ValueError("incident projector must use the exact PostgreSQL incident registry")
        if getattr(projector_notification_service, "inbox", None) is not components.notification_inbox:
            raise ValueError("incident projector must use the exact PostgreSQL notification inbox")
        incident_service = projector_incident_service
        notification_service = projector_notification_service
        context_verifier = getattr(incident_service, "context_verifier", None)
        authorizer_port = getattr(incident_service, "authorizer", None)
        if (
            context_verifier is None or not callable(getattr(context_verifier, "verify", None))
            or getattr(notification_service, "context_verifier", None) is not context_verifier
        ):
            raise ValueError("projection services must share the exact Foundation context verifier")
        if (
            authorizer_port is None or not callable(getattr(authorizer_port, "require_scope", None))
            or getattr(notification_service, "authorizer", None) is not authorizer_port
        ):
            raise ValueError("projection services must share the exact Foundation scoped authorizer")
        membership = getattr(notification_service, "role_membership_verifier", None)
        if (
            membership is None or getattr(membership, "assignment_verifier", None) is not workforce_port
            or not callable(getattr(membership, "is_configured_queue", None))
            or not callable(getattr(membership, "is_member", None))
        ):
            raise ValueError("notification queue membership must use the exact Foundation workforce port")
        if not membership.is_configured_queue(getattr(components.projector, "recipient_role", None)):
            raise ValueError("projection recipient role must have an explicit configured queue mapping")
        if components.scope_provider.workforce_port is not workforce_port or components.scope_provider.worker_role_id != components.worker_role_id:
            raise ValueError("incident scope provider must use the exact workforce port and worker role")
        if components.runner.scope_provider is not components.scope_provider or components.runner.recovery_worker is not components.recovery_worker:
            raise ValueError("incident recovery runner must use the exact scope provider and recovery worker")

    resolver = TIAWorkforceCandidateResolver(
        foundation_workforce_port=workforce_port,
        principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(workforce_port),
        assignment_verifier=FoundationExactWorkforceAssignmentVerifier(workforce_port),
        profile_repository=capability_repository,
        matching_engine=AgentCapabilityMatchingEngine(),
    )
    authorizer = foundation_agent_authorizer or FoundationAgentCapabilityAuthorizer(
        foundation_authorization,
        credential_provider=credential_provider,
        capability_permissions=capability_permissions,
    )
    if tool_broker_components is not None and (
        tool_broker_components.broker.capability_authorizer is not authorizer
    ):
        raise ValueError("PostgreSQL ToolBroker must use the exact runtime Foundation agent authorizer")
    worker = TIAAgentTaskWorker(
        store,
        authorizer=authorizer,
        executor=executor,
        incident_projection_recovery_runner=(
            incident_projection_components.runner if incident_projection_components is not None else None
        ),
    )
    model_usage_audit_relay = None
    if foundation_audit_repository is not None:
        foundation_audit_connection = getattr(foundation_audit_repository, "connection", None)
        if foundation_audit_connection is None or foundation_audit_connection is connection:
            raise ValueError(
                "Foundation model-usage audit repository must use a separate authoritative connection"
            )
        model_usage_audit_relay = PostgreSQLModelUsageAuditOutboxRelay(
            connection,
            foundation_audit_repository,
            FoundationModelUsageActorResolver(
                foundation_authorization,
                credential_provider=credential_provider,
            ),
        )

    # Defer the only mutation of an injected participant until every other
    # composition step has validated and completed. A failed factory call must
    # not leave the caller-owned task store partially configured.
    store.configure_workforce_candidate_resolution(
        resolver,
        required=True,
        allow_initial_alternate_claims=allow_initial_alternate_claims,
    )
    return PostgreSQLTIAAgentRuntime(
        worker=worker,
        store=store,
        authorizer=authorizer,
        executor=executor,
        model_invocation_ledger=model_invocation_ledger,
        model_usage_guard=model_usage_guard,
        foundation_workforce_port=workforce_port,
        capability_repository=capability_repository,
        model_usage_audit_relay=model_usage_audit_relay,
        incident_projection_components=incident_projection_components,
        tool_broker_components=tool_broker_components,
        task_provenance_composition=task_provenance_composition,
    )
