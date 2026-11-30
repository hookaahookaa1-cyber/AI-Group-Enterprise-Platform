import asyncio
import sqlite3
import unittest
from datetime import datetime, timezone

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.tools.audit import SQLiteGroupToolAuditSink
from group_operating_systems.tools.audit_witness import (
    AuditAppendWitnessCoordinator,
    InMemoryAuditAppendWitnessStore,
)
from group_operating_systems.tools.foundation_context import (
    FoundationAuditAppendWitnessAuthorizer,
    FoundationGroupToolAuthorizer,
    FoundationWitnessedGroupToolAuditSink,
    FoundationGroupToolContextVerifier,
    build_foundation_group_tool_broker,
)
def trusted_context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="principal:ops-agent",
            employee_id="EMP-OPS-AGENT",
            issuer="https://identity.example",
            subject="ops-agent-subject",
        ),
        authenticated_at="2026-11-28T09:00:00+00:00",
        authentication_method="verified_external_credential",
        expires_at=1795860000,
        session_id="session-group-tool",
    )




class FakeAccess:
    def __init__(self, denied=False):
        self.denied = denied
        self.calls = []

    def require_scope(self, actor_id, permission, scope):
        self.calls.append((actor_id, permission, scope))
        if self.denied:
            raise PermissionError("Foundation permission denied")


class FakeFoundation:
    def __init__(self, context, *, denied=False):
        self.context = context
        self.access = FakeAccess(denied=denied)

    def resume_session(self, session_id):
        if session_id != self.context.session_id:
            raise PermissionError("unknown session")
        return self.context


class FoundationWitnessedAuditAdapterTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.context = trusted_context()
        self.foundation = FakeFoundation(self.context)
        self.authorizer = FoundationAuditAppendWitnessAuthorizer(
            self.foundation, permission_ref="group.tool.audit.append",
        )
        self.local_sink = SQLiteGroupToolAuditSink(
            self.db, clock=lambda: datetime(2026, 11, 30, 4, tzinfo=timezone.utc),
        )
        self.witness = InMemoryAuditAppendWitnessStore()
        self.coordinator = AuditAppendWitnessCoordinator(
            self.local_sink, self.witness, self.authorizer,
        )
        self.audit_sink = FoundationWitnessedGroupToolAuditSink(
            self.local_sink, self.coordinator, self.authorizer,
        )

    def test_broker_audit_adapter_requires_witness_and_foundation_authority(self):
        asyncio.run(self.audit_sink.record_witnessed_attempt(
            trusted_context=self.context,
            principal_id=self.context.principal.principal_id,
            employee_id=self.context.principal.employee_id,
            task_id="TASK-AUDIT",
            correlation_id="corr:TASK-AUDIT",
            scope=Scope("GROUP-AUDIT", company_id="COMP-AUDIT", business_id="BUS-AUDIT"),
            tool_ref="ops.task.read@1.0.0",
            idempotency_key="idem:audit",
            payload_digest="a" * 64,
            outcome="started",
            approval_ref=None,
        ))
        self.assertEqual(self.local_sink.chain_head()[0], 1)
        event = self.local_sink.list_outbox_events("group-tool-audit/global-v1", include_completed=True)
        self.assertEqual(event[0][1], "COMPLETED")
        self.assertEqual(self.witness.read_intent(event[0][0].event_id).state, "COMMITTED")
        self.assertEqual(self.foundation.access.calls[0][1], "group.tool.audit.append")

    def test_foundation_denial_prevents_local_audit_append(self):
        denied_foundation = FakeFoundation(self.context, denied=True)
        denied_authorizer = FoundationAuditAppendWitnessAuthorizer(
            denied_foundation, permission_ref="group.tool.audit.append",
        )
        coordinator = AuditAppendWitnessCoordinator(
            self.local_sink, self.witness, denied_authorizer,
        )
        sink = FoundationWitnessedGroupToolAuditSink(
            self.local_sink, coordinator, denied_authorizer,
        )
        with self.assertRaises(PermissionError):
            asyncio.run(sink.record_witnessed_attempt(
                trusted_context=self.context,
                principal_id=self.context.principal.principal_id,
                employee_id=self.context.principal.employee_id,
                task_id="TASK-DENIED",
                correlation_id="corr:TASK-DENIED",
                scope=Scope("GROUP-AUDIT", company_id="COMP-AUDIT", business_id="BUS-AUDIT"),
                tool_ref="ops.task.read@1.0.0",
                idempotency_key="idem:denied",
                payload_digest="b" * 64,
                outcome="started",
                approval_ref=None,
            ))
        self.assertEqual(self.local_sink.chain_head()[0], 0)
        self.assertEqual(self.witness.read_head("group-tool-audit/global-v1"), (0, ""))

    def test_adapter_rejects_unbound_coordinator_or_authorizer(self):
        with self.assertRaises(ValueError):
            FoundationWitnessedGroupToolAuditSink(
                self.local_sink, self.coordinator, FoundationAuditAppendWitnessAuthorizer(
                    self.foundation, permission_ref="another.permission",
                ),
            )

    def test_factory_composes_only_foundation_bound_witnessed_broker_ports(self):
        class Adapter:
            async def invoke(self, *args, **kwargs):
                raise AssertionError("factory test does not invoke tool adapters")

        broker = build_foundation_group_tool_broker(
            foundation_application=self.foundation,
            package_binder=object(),
            contract_validator=object(),
            adapters={"ops.task.read@1.0.0": Adapter()},
            invocation_ledger=object(),
            audit_connection=self.db,
            witness_store=self.witness,
            audit_permission_ref="group.tool.audit.append",
        )
        self.assertIsInstance(broker.context_verifier, FoundationGroupToolContextVerifier)
        self.assertIsInstance(broker.authorizer, FoundationGroupToolAuthorizer)
        self.assertIsInstance(broker.audit_sink, FoundationWitnessedGroupToolAuditSink)
        self.assertIs(broker.audit_sink.coordinator.witness_store, self.witness)
        self.assertEqual(
            broker.audit_sink.authorizer.permission_ref,
            "group.tool.audit.append",
        )

    def test_group_tool_authorizer_delegates_exact_scope_to_foundation(self):
        authorizer = FoundationGroupToolAuthorizer(self.foundation)
        scope = Scope("GROUP-AUDIT", company_id="COMP-AUDIT", business_id="BUS-AUDIT")
        authorizer.require_scope(
            self.context.principal.employee_id, "group.task.read", scope,
        )
        self.assertEqual(self.foundation.access.calls[-1], (
            self.context.principal.employee_id, "group.task.read", scope,
        ))


if __name__ == "__main__":
    unittest.main()
