"""Explicit caller-owned PostgreSQL composition for the typed TIA ToolBroker audit path."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Any

from group_foundation.audit_contract import FoundationAuditAppendPort

from .audit_witness import TIAAuditWitnessCoordinator, TIAAuditWitnessStore
from .postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from .postgres_tool_audit_outbox import (
    PostgreSQLTIAFoundationAuditOutboxRelay,
    PostgreSQLTIAToolAuditOutbox,
)
from .tool_broker import (
    ToolAdapter,
    ToolApprovalVerifier,
    ToolBroker,
    ToolCapabilityAuthorizer,
    ToolAuditSink,
    ToolRegistry,
    TIASecretGateway,
)


@dataclass(frozen=True, slots=True)
class PostgreSQLTIAToolBrokerComponents:
    """Exact shared-connection composition; caller owns lifecycle and schema."""

    connection: Any
    audit_outbox: PostgreSQLTIAToolAuditOutbox
    invocation_ledger: PostgreSQLTIAToolInvocationLedger
    audit_relay: PostgreSQLTIAFoundationAuditOutboxRelay
    witness_coordinator: TIAAuditWitnessCoordinator | None
    broker: ToolBroker

    def __post_init__(self) -> None:
        if self.audit_outbox.connection is not self.connection:
            raise ValueError("TIA tool audit outbox must use the exact caller connection")
        if self.invocation_ledger.connection is not self.connection:
            raise ValueError("TIA invocation ledger must use the exact caller connection")
        if self.invocation_ledger.audit_outbox is not self.audit_outbox:
            raise ValueError("TIA invocation ledger must share the exact audit outbox")
        if self.audit_relay.outbox is not self.audit_outbox:
            raise ValueError("TIA Foundation relay must share the exact audit outbox")
        if self.audit_relay.witness_coordinator is not self.witness_coordinator:
            raise ValueError("TIA Foundation relay must use the exact composed TIA witness coordinator")
        if self.broker.invocation_ledger is not self.invocation_ledger:
            raise ValueError("ToolBroker must use the exact composed invocation ledger")
        if self.broker.typed_audit_relay is not self.audit_relay:
            raise ValueError("ToolBroker must use the exact composed Foundation relay")


def build_postgres_tia_tool_broker(
    connection: Any,
    registry: ToolRegistry,
    adapters: Mapping[str, ToolAdapter],
    *,
    capability_authorizer: ToolCapabilityAuthorizer,
    audit_sink: ToolAuditSink,
    foundation_append_port: FoundationAuditAppendPort,
    approval_verifier: ToolApprovalVerifier | None = None,
    secret_gateway: TIASecretGateway | None = None,
    witness_store: TIAAuditWitnessStore | None = None,
) -> PostgreSQLTIAToolBrokerComponents:
    """Compose typed ToolBroker auditing without opening, migrating or owning a DB.

    The caller must supply an already-provisioned PostgreSQL connection and a
    concrete Foundation typed append port. The function does not run migrations,
    connect to Foundation, perform an append, invoke a provider, or activate a
    runtime. All source-state/outbox transitions share this exact connection.
    """
    if connection is None or not callable(getattr(connection, "cursor", None)):
        raise TypeError("a caller-owned psycopg connection is required")
    if not callable(getattr(connection, "transaction", None)):
        raise TypeError("a transaction-capable psycopg connection is required")
    if not callable(getattr(foundation_append_port, "append", None)):
        raise TypeError("Foundation typed append port is required")

    outbox = PostgreSQLTIAToolAuditOutbox(connection)
    ledger = PostgreSQLTIAToolInvocationLedger(connection, audit_outbox=outbox)
    witness_coordinator = (
        TIAAuditWitnessCoordinator(foundation_append_port, witness_store)
        if witness_store is not None else None
    )
    relay = PostgreSQLTIAFoundationAuditOutboxRelay(
        outbox, foundation_append_port, witness_coordinator=witness_coordinator,
    )
    broker = ToolBroker(
        registry,
        adapters,
        capability_authorizer=capability_authorizer,
        approval_verifier=approval_verifier,
        audit_sink=audit_sink,
        secret_gateway=secret_gateway,
        invocation_ledger=ledger,
        typed_audit_relay=relay,
    )
    return PostgreSQLTIAToolBrokerComponents(
        connection=connection,
        audit_outbox=outbox,
        invocation_ledger=ledger,
        audit_relay=relay,
        witness_coordinator=witness_coordinator,
        broker=broker,
    )
