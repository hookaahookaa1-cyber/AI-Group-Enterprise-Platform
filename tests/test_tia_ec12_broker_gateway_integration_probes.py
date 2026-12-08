"""End-to-end EC-12 probes for ToolBroker → TIA secret gateway → SecretAccess.

These tests intentionally exercise the real broker, gateway and SecretAccessService.
They are test-only probes; they do not define or accept the D02 audit contract.
"""
import asyncio
import sqlite3
import traceback
import unittest
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from group_foundation.secrets import (
    InMemorySecretAccessPolicy,
    InMemorySecretAuditStore,
    InMemorySecretStore,
    SecretAccessService,
    SecretReference,
)
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionContext
from tia.agents.invocation_ledger import (
    SQLiteTIAToolInvocationLedger, ToolReconciliationRequired,
)
from tia.agents.secret_gateway import TIAFoundationSecretGateway, TIASecretAccessDenied, TIASecretGrant
from tia.agents.tool_broker import (
    ToolAccessDenied,
    ToolBroker,
    ToolBrokerError,
    ToolCallResult,
    ToolRegistry,
    ToolSpec,
)


class SequencedFoundationAuthorizer:
    def __init__(self, *, deny_on_call=None):
        self.deny_on_call = deny_on_call
        self.calls = []

    async def authorize_tool(self, context, capability):
        self.calls.append((context.task.task_id, capability, context.task.scope))
        if len(self.calls) == self.deny_on_call:
            raise PermissionError("Foundation authorization denied")


class RecordingToolAudit:
    def __init__(self, *, fail_outcome=None):
        self.events = []
        self.fail_outcome = fail_outcome

    async def record_attempt(self, **event):
        self.events.append(dict(event))
        if event["outcome"] == self.fail_outcome:
            raise RuntimeError("TIA audit sink unavailable")


class RecordingSecretAdapter:
    def __init__(self, *, fail=False):
        self.calls = []
        self.fail = fail

    async def invoke_with_secret(
        self, payload, *, secret, scope, correlation_id,
        idempotency_key, actor_id, task_id,
    ):
        self.calls.append({
            "payload": dict(payload),
            "secret": secret.value,
            "scope": scope,
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
        })
        if self.fail:
            raise TimeoutError("adapter response unavailable")
        return ToolCallResult(
            tool_id="mail-provider-tool",
            output_contract="ProviderResult",
            payload={"accepted": True},
        )


class TIAEC12BrokerGatewayIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.role = TIA_ROLE_CATALOG.get_role("tia.agent.outreach")
        now = datetime.now(timezone.utc)
        self.scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
        self.task = AgentTaskEnvelope(
            task_id="TASK-EC12-E2E",
            role_id=self.role.role_id,
            scope=self.scope,
            correlation_id="corr-ec12-e2e",
            request_id="REQ-EC12-E2E",
            input_contract="ApprovedTradeRequest",
            input_payload={"request_id": "REQ-EC12-E2E"},
            expected_output_contract="RFQDraft",
            idempotency_key="task-ec12-e2e",
            created_at=now - timedelta(seconds=1),
            deadline_at=now + timedelta(minutes=2),
            requested_capabilities=("secret.read",),
        )
        self.context = AgentExecutionContext(
            self.task, self.role, frozenset({"secret.read"})
        )
        self.reference = SecretReference(
            "mail/provider-token", "business:BUSINESS-1"
        )
        self.store = InMemorySecretStore()
        self.secret_policy = InMemorySecretAccessPolicy()
        self.secret_audit = InMemorySecretAuditStore()
        self.secret_access = SecretAccessService(
            self.store, self.secret_policy, self.secret_audit
        )
        self.staged = self.store.put_version(
            self.reference, b"ec12-secret-sentinel"
        )
        self.store.activate_version(self.reference, self.staged.version_id)
        self.secret_policy.grant(
            self.role.role_id, self.reference, "secret.read"
        )
        self.authorizer = SequencedFoundationAuthorizer()
        self.gateway = TIAFoundationSecretGateway(
            self.secret_access,
            self.authorizer,
            (TIASecretGrant("mail-provider", self.reference),),
        )
        self.spec = ToolSpec(
            "mail-provider-tool",
            "secret.read",
            "ApprovedTradeRequest",
            "ProviderResult",
            secret_alias="mail-provider",
        )
        self.adapter = RecordingSecretAdapter()
        self.audit = RecordingToolAudit()
        self.connection = sqlite3.connect(":memory:")
        self.ledger = SQLiteTIAToolInvocationLedger(self.connection)
        self.broker = ToolBroker(
            ToolRegistry((self.spec,)),
            {self.spec.tool_id: self.adapter},
            capability_authorizer=self.authorizer,
            audit_sink=self.audit,
            secret_gateway=self.gateway,
            invocation_ledger=self.ledger,
        )

    def _ledger_status(self):
        row = self.connection.execute(
            "SELECT status FROM tia_tool_invocations "
            "WHERE task_id = ?",
            (self.task.task_id,),
        ).fetchone()
        return None if row is None else row[0]

    def _assert_no_secret_leak(self):
        combined = repr(self.audit.events) + repr(self.secret_audit.events)
        self.assertNotIn("ec12-secret-sentinel", combined)

    def test_first_foundation_denial_is_pre_start_and_never_reaches_secret_service(self):
        self.authorizer.deny_on_call = 1
        with self.assertRaises(ToolAccessDenied):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-first-denial",
            ))

        self.assertEqual(1, len(self.authorizer.calls))
        self.assertEqual([], self.audit.events)
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)
        self.assertIsNone(self._ledger_status())

    def test_second_foundation_denial_after_started_is_known_not_executed_before_provider(self):
        self.authorizer.deny_on_call = 2
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-second-denial",
            ))

        self.assertEqual(2, len(self.authorizer.calls))
        self.assertEqual(["started", "not_executed_before_provider"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)

    def test_secret_access_policy_denial_is_recorded_only_by_secret_service(self):
        self.secret_policy._grants.clear()
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-secret-policy-denial",
            ))

        self.assertEqual(["started", "not_executed_before_provider"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual(["denied"],
                         [event.outcome for event in self.secret_audit.events])
        self.assertEqual([], self.adapter.calls)

    def test_gateway_local_alias_denial_is_known_pre_provider_and_not_a_secret_event(self):
        self.broker.secret_gateway = TIAFoundationSecretGateway(
            self.secret_access, self.authorizer, (),
        )
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-alias-denial",
            ))

        self.assertEqual(1, len(self.authorizer.calls))
        self.assertEqual(["started", "not_executed_before_provider"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)

    def test_gateway_denial_survives_terminal_tia_audit_ack_loss(self):
        self.authorizer.deny_on_call = 2
        self.audit.fail_outcome = "not_executed_before_provider"
        with self.assertRaises(TIASecretAccessDenied):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-denial-audit-ack-loss",
            ))

        self.assertEqual(["started", "not_executed_before_provider"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)

    def test_secret_audit_append_failure_preserves_pre_provider_denial(self):
        from unittest.mock import patch

        self.secret_policy._grants.clear()
        with patch.object(
            self.secret_audit, "record",
            side_effect=RuntimeError("secret audit backend unavailable"),
        ):
            with self.assertRaises(TIASecretAccessDenied):
                asyncio.run(self.broker.invoke(
                    self.context, self.spec.tool_id, {"action": "prepare"},
                    idempotency_key="e2e-secret-denial-audit-failure",
                ))

        self.assertEqual(["started", "not_executed_before_provider"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)

    def test_secret_gateway_suppresses_raw_foundation_exception_context(self):
        self.authorizer.deny_on_call = 2
        with self.assertRaises(TIASecretAccessDenied) as captured:
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-foundation-error-redaction",
            ))

        rendered = "".join(traceback.format_exception(captured.exception))
        self.assertNotIn("Foundation authorization denied", rendered)
        self.assertNotIn("ec12-secret-sentinel", rendered)
        self.assertIsNone(captured.exception.__context__)
        self.assertIsNone(captured.exception.__cause__)
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.adapter.calls)

    def test_secret_gateway_suppresses_raw_secret_service_exception_context(self):
        from unittest.mock import patch

        with patch.object(
            self.secret_access, "retrieve_jit",
            side_effect=RuntimeError("private-secret-material-sentinel"),
        ):
            with self.assertRaises(TIASecretAccessDenied) as captured:
                asyncio.run(self.broker.invoke(
                    self.context, self.spec.tool_id, {"action": "prepare"},
                    idempotency_key="e2e-secret-error-redaction",
                ))

        rendered = "".join(traceback.format_exception(captured.exception))
        self.assertNotIn("private-secret-material-sentinel", rendered)
        self.assertNotIn("ec12-secret-sentinel", rendered)
        self.assertIsNone(captured.exception.__context__)
        self.assertIsNone(captured.exception.__cause__)
        self.assertEqual("not_executed_before_provider", self._ledger_status())
        self.assertEqual([], self.adapter.calls)

    def test_successful_secret_retrieval_completes_both_audit_streams_without_leak(self):
        result = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, {"action": "prepare"},
            idempotency_key="e2e-success",
        ))

        self.assertEqual({"accepted": True}, dict(result.payload))
        self.assertEqual(2, len(self.authorizer.calls))
        self.assertEqual(["started", "completed"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual(["allowed"],
                         [event.outcome for event in self.secret_audit.events])
        self.assertEqual("completed", self._ledger_status())
        self.assertEqual(1, len(self.adapter.calls))
        self.assertEqual(b"ec12-secret-sentinel",
                         self.adapter.calls[0]["secret"])
        self._assert_no_secret_leak()

    def test_adapter_failure_after_secret_retrieval_becomes_non_replayable_unknown(self):
        self.adapter.fail = True
        with self.assertRaises(TimeoutError):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-adapter-failure",
            ))

        self.assertEqual(["started", "outcome_unknown"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("outcome_unknown", self._ledger_status())
        self.assertEqual(["allowed"],
                         [event.outcome for event in self.secret_audit.events])
        self.assertEqual(1, len(self.adapter.calls))
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-adapter-failure",
            ))
        self.assertEqual(1, len(self.adapter.calls))
        self._assert_no_secret_leak()

    def test_started_audit_failure_prevents_gateway_and_adapter_entry_and_retains_claim(self):
        self.audit.fail_outcome = "started"
        with self.assertRaisesRegex(ToolBrokerError, "claim is retained"):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-start-audit-failure",
            ))

        self.assertEqual(["started"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual(1, len(self.authorizer.calls))
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)
        self.assertEqual("started", self._ledger_status())

        # Same-identity retry is blocked until the unresolved start-audit
        # boundary is reconciled; it cannot re-enter the gateway or adapter.
        self.audit.fail_outcome = None
        with self.assertRaises(ToolReconciliationRequired):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-start-audit-failure",
            ))
        self.assertEqual(2, len(self.authorizer.calls))
        self.assertEqual(["started"], [event["outcome"] for event in self.audit.events])
        self.assertEqual([], self.secret_audit.events)
        self.assertEqual([], self.adapter.calls)
        self.assertEqual("started", self._ledger_status())


    def test_terminal_tia_append_ack_loss_after_adapter_entry_is_not_resolved(self):
        # The fake sink records the event and then raises, modeling a lost
        # acknowledgement after append. The current broker has already marked
        # the invocation completed before attempting this terminal append.
        self.audit.fail_outcome = "completed"
        with self.assertRaisesRegex(Exception, "final audit record failed"):
            asyncio.run(self.broker.invoke(
                self.context, self.spec.tool_id, {"action": "prepare"},
                idempotency_key="e2e-terminal-ack-loss",
            ))

        self.assertEqual(["started", "completed"],
                         [event["outcome"] for event in self.audit.events])
        self.assertEqual("completed", self._ledger_status())
        self.assertEqual(1, len(self.adapter.calls))
        self.assertEqual(["allowed"],
                         [event.outcome for event in self.secret_audit.events])
        self._assert_no_secret_leak()

        # Current read-only replay semantics return the cached result after
        # the ambiguous terminal audit acknowledgement; no second adapter call.
        result = asyncio.run(self.broker.invoke(
            self.context, self.spec.tool_id, {"action": "prepare"},
            idempotency_key="e2e-terminal-ack-loss",
        ))
        self.assertEqual({"accepted": True}, dict(result.payload))
        self.assertEqual(1, len(self.adapter.calls))
        self.assertEqual(
            ["started", "completed", "idempotent_replay"],
            [event["outcome"] for event in self.audit.events],
        )
        self.assertEqual("completed", self._ledger_status())


if __name__ == "__main__":
    unittest.main()
