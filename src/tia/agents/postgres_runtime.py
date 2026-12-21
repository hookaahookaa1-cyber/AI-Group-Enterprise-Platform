"""Non-activatable PostgreSQL composition for the TIA model-task worker.

This composition deliberately excludes ToolBroker, tool adapters, secret gateways,
and ToolAuditSink. EC-08 remains a hard gate for that separate execution path.
The caller owns the psycopg connection, schema migrations and process lifecycle.
Model-usage outbox delivery is opt-in through a separate Foundation audit connection.
This factory performs no deployment or activation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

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
)
from .postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort
from .postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from .postgres_model_usage_audit import PostgreSQLModelUsageAuditOutboxRelay
from .postgres_model_usage_governance import PostgreSQLModelUsageGuard
from .postgres_task_store import PostgreSQLAgentTaskStore
from .worker import TIAAgentTaskWorker
from .workforce_candidates import (
    FoundationExactWorkforceAssignmentVerifier,
    FoundationWorkerPrincipalReferenceResolver,
    TIAWorkforceCandidateResolver,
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
    activation_status: str = "NON_ACTIVATABLE"

    @property
    def model_usage_audit_delivery_configured(self) -> bool:
        return self.model_usage_audit_relay is not None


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
) -> PostgreSQLTIAAgentRuntime:
    """Compose a PostgreSQL-backed, model-only TIA task worker.

    All persistence participants must share the exact caller-owned psycopg
    connection. The capability repository and Foundation workforce port are
    injected so this function does not apply migrations or create schema.
    Model usage is guarded and durably outboxed by the injected routed executor;
    delivery is opt-in: when a separate Foundation audit repository is injected,
    the existing FND-079 model-usage relay is composed over a distinct connection.
    This is not the EC-08 ToolBroker typed-audit port.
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
    if not isinstance(allow_initial_alternate_claims, bool):
        raise TypeError("allow_initial_alternate_claims must be boolean")
    if foundation_authorization is None or credential_provider is None:
        raise ValueError("Foundation workload authorization and credential provider are required")

    workforce_port = (
        foundation_workforce_port
        if foundation_workforce_port is not None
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

    resolver = TIAWorkforceCandidateResolver(
        foundation_workforce_port=workforce_port,
        principal_reference_resolver=FoundationWorkerPrincipalReferenceResolver(workforce_port),
        assignment_verifier=FoundationExactWorkforceAssignmentVerifier(workforce_port),
        profile_repository=capability_repository,
        matching_engine=AgentCapabilityMatchingEngine(),
    )
    authorizer = FoundationAgentCapabilityAuthorizer(
        foundation_authorization,
        credential_provider=credential_provider,
        capability_permissions=capability_permissions,
    )
    worker = TIAAgentTaskWorker(
        store,
        authorizer=authorizer,
        executor=executor,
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
    )
