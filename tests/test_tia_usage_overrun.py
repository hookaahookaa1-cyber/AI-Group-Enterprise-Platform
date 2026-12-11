"""Owner-approved provider usage overrun workflow tests (SQLite reference only)."""
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.models import Scope
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.usage_overrun_approval import (
    FoundationProviderUsageOverrunApprovalVerifier,
    ProviderUsageOverrunApproval,
    UsageOverrunApprovalState,
    USAGE_OVERRUN_APPROVAL_ACTION,
)
from ai_group_platform.usage import (
    ProviderUsagePolicy, SQLiteProviderUsageGuard, UsageSettlementExceeded,
    UsageReservationStatus,
)
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.runtime import build_sqlite_tia_usage_overrun_service
from tia.agents.sqlite_reconciliation import SQLiteTIAReconciliationStore
from tia.agents.usage_overrun import (
    ProviderUsageOverrunCase, VerifiedOwnerFinancialApproval,
    TIAProviderUsageOverrunService, UsageOverrunDenied, UsageOverrunConflict,
    FoundationOwnerFinancialApprovalVerifier,
    RepositoryFoundationProviderUsageOverrunApprovalAdapter,
)


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
TOOL_REF = "tia.provider.discovery:SEARCH-1@1.0|input-v1|output-v1"
IDEM = "task-1:attempt-1"
PAYLOAD = "a" * 64


class Authorizer:
    async def authorize(self, **kwargs):
        self.last = kwargs


class ApprovalVerifier:
    def __init__(self, approval):
        self.approval = approval
    async def verify(self, *, approval_ref, case):
        if approval_ref != self.approval.approval_ref:
            raise PermissionError("approval reference mismatch")
        return self.approval


class FoundationRevalidator:
    def __init__(self, connection):
        self.repository = SimpleNamespace(connection=connection)

    def revalidate(self, approval, case):
        return (
            approval.artifact_id == approval.approval_ref
            and approval.case_id == case.case_id
            and approval.group_id == case.scope.group_id
            and approval.company_id == case.scope.company_id
            and approval.reservation_id == case.reservation_id
            and approval.receipt_digest == case.evidence_digest
        )


class Audit:
    def __init__(self):
        self.events = []
    async def record(self, **event):
        self.events.append(event)


class SimulatedCancellation(BaseException):
    pass


class CancellationConnection(sqlite3.Connection):
    fail_sql = None

    def execute(self, sql, parameters=()):
        if self.fail_sql is not None and sql.lstrip().startswith(self.fail_sql):
            self.fail_sql = None
            raise SimulatedCancellation("injected cancellation during overrun transaction")
        return super().execute(sql, parameters)


class UsageOverrunTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", factory=CancellationConnection)
        self.ledger = SQLiteTIAToolInvocationLedger(self.connection)
        self.guard = SQLiteProviderUsageGuard(
            self.connection, approval_verifier=lambda policy: True,
        )
        now = datetime.now(timezone.utc)
        self.guard.add_policy(ProviderUsagePolicy(
            policy_id="POLICY-1", business_id=SCOPE.business_id,
            provider_id="SEARCH-1", service_id="company-search",
            window_start=now - timedelta(minutes=5),
            window_end=now + timedelta(minutes=30),
            unit_limit=10, spend_limit=Decimal("5.00"), currency="USD",
            paid_usage_approved=True, approval_reference="FOUNDATION-POLICY-APPROVAL",
        ))
        self.guard.reserve(
            policy_id="POLICY-1", business_id=SCOPE.business_id,
            idempotency_key="usage:" + IDEM, units=1,
            reserved_cost=Decimal("0.10"), currency="USD",
            occurred_at=now, reservation_id="RSV-1",
        )
        self.ledger.claim(
            task_id="TASK-1", scope=SCOPE, tool_ref=TOOL_REF,
            idempotency_key=IDEM, payload_digest=PAYLOAD, allow_completed_replay=False,
        )
        self.ledger.mark_unknown(task_id="TASK-1", tool_ref=TOOL_REF, idempotency_key=IDEM)
        with self.assertRaises(UsageSettlementExceeded):
            self.guard.settle(
                "RSV-1", business_id=SCOPE.business_id, actual_units=3,
                actual_cost=Decimal("0.75"), settled_at=now,
            )
        self.store = SQLiteTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=FoundationRevalidator(self.connection),
        )
        self.case = ProviderUsageOverrunCase(
            case_id="OVR-1", scope=SCOPE, task_id="TASK-1",
            executor_role_id="tia.agent.discovery", provider_id="SEARCH-1",
            provider_contract_version="1.0", service_id="company-search",
            tool_id="tia.provider.discovery:SEARCH-1@1.0", tool_contract_ref=TOOL_REF,
            invocation_idempotency_key=IDEM, payload_digest=PAYLOAD,
            reservation_id="RSV-1", policy_id="POLICY-1",
            reserved_units=1, reserved_cost=Decimal("0.10"),
            actual_units=3, actual_cost=Decimal("0.75"), currency="USD",
            provider_request_id="request-1", provider_receipt_ref="receipt-1",
            evidence_digest="c" * 64,
        )
        self.store.create_open(self.case)

    def tearDown(self):
        self.connection.close()

    def approval(self, *, units=3, cost="0.75", expires=None):
        return VerifiedOwnerFinancialApproval(
            approval_ref="OWNER-APPROVAL-1", authority="OWNER",
            owner_subject_id="foundation.owner", business_id=SCOPE.business_id,
            reservation_id="RSV-1", provider_id="SEARCH-1",
            service_id="company-search", approved_units=units,
            approved_cost=Decimal(cost), currency="USD",
            expires_at=expires or datetime.now(timezone.utc) + timedelta(minutes=5),
            evidence_digest="d" * 64,
            artifact_id="OWNER-APPROVAL-1", approval_request_id="APR-OVR-1",
            case_id="OVR-1", group_id=SCOPE.group_id, company_id=SCOPE.company_id,
            task_id="TASK-1", executor_role_id="tia.agent.discovery",
            provider_contract_version="1.0", tool_id="tia.provider.discovery:SEARCH-1@1.0",
            tool_contract_version="1.0", tool_contract_ref=TOOL_REF,
            idempotency_key=IDEM, payload_digest=PAYLOAD,
            receipt_digest="c" * 64, reserved_units=1, reserved_cost=Decimal("0.10"),
            actual_units=3, actual_cost=Decimal("0.75"),
            approved_max_units=units, approved_max_cost=Decimal(cost),
        )

    async def test_owner_approval_settles_overrun_atomically(self):
        approval = self.approval()
        audit = Audit()
        service = TIAProviderUsageOverrunService(
            cases=self.store, authorizer=Authorizer(),
            approval_verifier=ApprovalVerifier(approval),
            transaction_port=self.store, audit_sink=audit,
        )
        result = await service.resolve(
            case_id="OVR-1", scope=SCOPE, actor_role_id="tia.agent.finance",
            approval_ref=approval.approval_ref, correlation_id="corr-1",
        )
        self.assertEqual(result, "reconciled_result")
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.SETTLED,
        )
        invocation = self.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id='TASK-1'"
        ).fetchone()
        self.assertEqual(invocation["status"], "reconciled_result")
        case = await self.store.get("OVR-1", scope=SCOPE)
        self.assertEqual(case.status, "RESOLVED_SETTLED")
        self.assertEqual(len(self.store.pending_audit_outbox()), 2)
        self.assertEqual([event["outcome"] for event in audit.events], ["approval_verified"])

    async def test_original_executor_cannot_submit_own_approval(self):
        approval = self.approval()
        service = TIAProviderUsageOverrunService(
            cases=self.store, authorizer=Authorizer(),
            approval_verifier=ApprovalVerifier(approval),
            transaction_port=self.store, audit_sink=Audit(),
        )
        with self.assertRaises(UsageOverrunDenied):
            await service.resolve(
                case_id="OVR-1", scope=SCOPE, actor_role_id="tia.agent.discovery",
                approval_ref=approval.approval_ref, correlation_id="corr-1",
            )
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RECONCILIATION_REQUIRED,
        )

    async def test_approval_below_actual_overrun_is_denied(self):
        approval = self.approval(units=2, cost="0.50")
        service = TIAProviderUsageOverrunService(
            cases=self.store, authorizer=Authorizer(),
            approval_verifier=ApprovalVerifier(approval),
            transaction_port=self.store, audit_sink=Audit(),
        )
        with self.assertRaises(UsageOverrunDenied):
            await service.resolve(
                case_id="OVR-1", scope=SCOPE, actor_role_id="tia.agent.finance",
                approval_ref=approval.approval_ref, correlation_id="corr-1",
            )
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RECONCILIATION_REQUIRED,
        )

    async def test_expired_approval_is_denied(self):
        approval = self.approval(expires=datetime.now(timezone.utc) - timedelta(seconds=1))
        service = TIAProviderUsageOverrunService(
            cases=self.store, authorizer=Authorizer(),
            approval_verifier=ApprovalVerifier(approval),
            transaction_port=self.store, audit_sink=Audit(),
        )
        with self.assertRaises(UsageOverrunDenied):
            await service.resolve(
                case_id="OVR-1", scope=SCOPE, actor_role_id="tia.agent.finance",
                approval_ref=approval.approval_ref, correlation_id="corr-1",
            )
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RECONCILIATION_REQUIRED,
        )

    async def test_exact_approval_retry_is_idempotent(self):
        approval = self.approval()
        first = await self.store.settle_overrun(
            self.case, approval, actor_role_id="tia.agent.finance",
        )
        second = await self.store.settle_overrun(
            await self.store.get("OVR-1", scope=SCOPE), approval,
            actor_role_id="tia.agent.finance",
        )
        self.assertEqual((first, second), ("reconciled_result", "reconciled_result"))
        self.assertEqual(len(self.store.pending_audit_outbox()), 2)

    async def test_settlement_fails_closed_without_foundation_revalidator(self):
        store = SQLiteTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
        )
        with self.assertRaises(UsageOverrunConflict):
            await store.settle_overrun(
                self.case, self.approval(), actor_role_id="tia.agent.finance",
            )
        self.assertEqual(
            UsageReservationStatus.RECONCILIATION_REQUIRED,
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
        )

    def test_reference_runtime_factory_wires_the_same_live_foundation_verifier(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        foundation = FoundationApplication(repository)
        # The Foundation repository may leave its documented caller-owned
        # initialization/backfill transaction open. Commit setup explicitly
        # before composing the independent TIA schema store.
        self.connection.commit()

        class Credentials:
            def get_credential(self, role_id):
                return "short-lived-test-credential"

        service = build_sqlite_tia_usage_overrun_service(
            foundation=foundation, credential_provider=Credentials(),
            connection=self.connection, invocation_ledger=self.ledger,
            usage_guard=self.guard, audit_sink=Audit(),
        )
        self.assertIs(
            service.approval_verifier,
            service.transaction_port._overrun_store.foundation_approval_revalidator,
        )
        self.assertIs(service.authorizer.foundation, foundation)

    def test_reference_runtime_factory_rejects_separate_foundation_database(self):
        other_connection = sqlite3.connect(":memory:")
        try:
            repository = SQLiteRegistryRepository(connection=other_connection)
            foundation = FoundationApplication(repository)

            class Credentials:
                def get_credential(self, role_id):
                    return "short-lived-test-credential"

            with self.assertRaises(ValueError):
                build_sqlite_tia_usage_overrun_service(
                    foundation=foundation, credential_provider=Credentials(),
                    connection=self.connection, invocation_ledger=self.ledger,
                    usage_guard=self.guard, audit_sink=Audit(),
                )
        finally:
            other_connection.close()

    def test_settlement_rejects_foundation_repository_on_another_connection_to_same_file(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "shared.sqlite"
            tia_connection = sqlite3.connect(database)
            foundation_connection = sqlite3.connect(database)
            try:
                ledger = SQLiteTIAToolInvocationLedger(tia_connection)
                guard = SQLiteProviderUsageGuard(tia_connection)
                repository = SQLiteRegistryRepository(connection=foundation_connection)
                foundation_verifier = FoundationProviderUsageOverrunApprovalVerifier(
                    repository, owner_id="OWNER",
                )
                revalidator = FoundationOwnerFinancialApprovalVerifier(
                    foundation_repository=repository,
                    foundation_verifier=foundation_verifier,
                    owner_id="OWNER",
                )
                with self.assertRaisesRegex(ValueError, "exact TIA settlement connection"):
                    SQLiteTIAReconciliationStore(
                        tia_connection, invocation_ledger=ledger, usage_guard=guard,
                        foundation_approval_revalidator=revalidator,
                    )
            finally:
                tia_connection.close()
                foundation_connection.close()

    def _foundation_owner_approval(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        app = FoundationApplication(repository)
        app.create_group(SCOPE.group_id, "Group")
        app.create_company(SCOPE.company_id, SCOPE.group_id, "Company")
        app.create_business(SCOPE.business_id, SCOPE.group_id, SCOPE.company_id, "Business")
        for employee_id in ("REQUESTER", "PREPARER", "REVIEWER"):
            app.create_employee(employee_id, employee_id)
        app.create_permission_definition(
            permission_id=USAGE_OVERRUN_APPROVAL_ACTION,
            description="Owner-controlled provider usage overrun",
            owner_reserved=True, actor_id="OWNER",
        )
        app.transition_permission_definition(
            USAGE_OVERRUN_APPROVAL_ACTION, target="active", actor_id="OWNER",
        )
        app.create_authority_rule(
            rule_id="AR-OVERRUN", action=USAGE_OVERRUN_APPROVAL_ACTION,
            scope_key=f"business:{SCOPE.business_id}", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        app.transition_authority_rule("AR-OVERRUN", target="active", actor_id="OWNER")
        now = datetime.now(timezone.utc)
        artifact = ProviderUsageOverrunApproval(
            artifact_id="caller-placeholder", approval_request_id="APR-OVR-FOUNDATION",
            group_id=SCOPE.group_id, company_id=SCOPE.company_id,
            business_id=SCOPE.business_id, case_id=self.case.case_id,
            reservation_id=self.case.reservation_id, task_id=self.case.task_id,
            executor_role_id=self.case.executor_role_id, provider_id=self.case.provider_id,
            provider_contract_version=self.case.provider_contract_version,
            service_id=self.case.service_id, tool_id=self.case.tool_id,
            tool_contract_version=self.case.provider_contract_version,
            tool_contract_ref=self.case.tool_contract_ref,
            idempotency_key=self.case.invocation_idempotency_key,
            payload_digest=self.case.payload_digest, receipt_digest=self.case.evidence_digest,
            reserved_units=self.case.reserved_units, reserved_cost="0.10",
            actual_units=self.case.actual_units, actual_cost="0.75",
            approved_max_units=5, approved_max_cost="1.00", currency=self.case.currency,
            created_at=now.isoformat(), expires_at=(now + timedelta(minutes=5)).isoformat(),
            state=UsageOverrunApprovalState.PENDING,
        )
        _, artifact = app.create_provider_usage_overrun_approval_request(
            request_id="APR-OVR-FOUNDATION", artifact=artifact,
            requester_id="REQUESTER", preparer_id="PREPARER",
        )
        app.submit_approval_request("APR-OVR-FOUNDATION", actor_id="REQUESTER")
        app.review_approval_request(
            "APR-OVR-FOUNDATION", reviewer_id="REVIEWER", approved=True,
            reason="Independent case and ceiling review",
        )
        app.decide_approval_request(
            "APR-OVR-FOUNDATION", approver_id="OWNER", approved=True,
            reason="Owner approves exact overrun ceiling",
        )
        # Finalize the caller-owned Foundation setup transaction explicitly;
        # TIA schema initialization must not commit it as a side effect.
        self.connection.commit()
        foundation_verifier = FoundationProviderUsageOverrunApprovalVerifier(
            repository, owner_id="OWNER",
        )
        adapter = FoundationOwnerFinancialApprovalVerifier(
            foundation_repository=repository,
            foundation_verifier=foundation_verifier, owner_id="OWNER",
        )
        return app, repository, artifact, adapter

    async def test_foundation_approval_port_exposes_exact_connection_and_reads_live_artifact(self):
        app, repository, artifact, adapter = self._foundation_owner_approval()
        self.assertIs(adapter.connection, self.connection)
        port = adapter.foundation_approval_port
        self.assertIs(port.connection, self.connection)
        live_artifact = port.get_artifact(artifact.artifact_id)
        self.assertEqual(live_artifact.artifact_id, artifact.artifact_id)
        self.assertEqual(live_artifact.state, UsageOverrunApprovalState.APPROVED)
        self.assertTrue(port.verify_artifact(
            artifact.artifact_id, expected=live_artifact,
        ))

    def test_foundation_approval_port_rejects_verifier_from_another_repository(self):
        repository = SQLiteRegistryRepository(connection=self.connection)
        verifier = FoundationProviderUsageOverrunApprovalVerifier(
            repository, owner_id="OWNER",
        )
        other_repository = SimpleNamespace(
            connection=self.connection,
            provider_usage_overrun_approvals={},
        )
        with self.assertRaisesRegex(ValueError, "exact approval repository"):
            RepositoryFoundationProviderUsageOverrunApprovalAdapter(
                other_repository, verifier,
            )

    def test_foundation_approval_port_fails_closed_without_refreshable_read_model(self):
        repository = SimpleNamespace(provider_usage_overrun_approvals={"APPROVAL-1": object()})

        class Verifier:
            _repository = repository

            def verify(self, approval_ref, *, expected):
                return True

        port = RepositoryFoundationProviderUsageOverrunApprovalAdapter(
            repository, Verifier(),
        )
        with self.assertRaisesRegex(PermissionError, "unavailable"):
            port.get_artifact("APPROVAL-1")

    async def test_foundation_snapshot_revalidation_shares_settlement_transaction(self):
        app, repository, artifact, adapter = self._foundation_owner_approval()
        snapshots_in_transaction = []
        get_snapshot = repository.get_approval_verification_snapshot

        def capture_snapshot(*args, **kwargs):
            snapshots_in_transaction.append(repository.connection.in_transaction)
            return get_snapshot(*args, **kwargs)

        repository.get_approval_verification_snapshot = capture_snapshot
        store = SQLiteTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=adapter,
        )
        service = TIAProviderUsageOverrunService(
            cases=store, authorizer=Authorizer(), approval_verifier=adapter,
            transaction_port=store, audit_sink=Audit(),
        )
        result = await service.resolve(
            case_id=self.case.case_id, scope=SCOPE, actor_role_id="tia.agent.finance",
            approval_ref=artifact.artifact_id, correlation_id="foundation-bound-1",
        )
        self.assertEqual("reconciled_result", result)
        self.assertEqual([True, True], snapshots_in_transaction)
        self.assertIs(repository.connection, self.connection)
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            UsageReservationStatus.SETTLED,
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
        )

    async def test_revocation_before_settlement_denies_and_preserves_open_case(self):
        app, repository, artifact, adapter = self._foundation_owner_approval()
        store = SQLiteTIAReconciliationStore(
            self.connection, invocation_ledger=self.ledger, usage_guard=self.guard,
            foundation_approval_revalidator=adapter,
        )

        class RevokeBeforeSettlement:
            async def settle_overrun(inner_self, case, approval, *, actor_role_id):
                app.revoke_provider_usage_overrun_approval(
                    artifact.artifact_id, actor_id="OWNER",
                    reason="Owner revoked before settlement began",
                )
                return await store.settle_overrun(
                    case, approval, actor_role_id=actor_role_id,
                )

        service = TIAProviderUsageOverrunService(
            cases=store, authorizer=Authorizer(), approval_verifier=adapter,
            transaction_port=RevokeBeforeSettlement(), audit_sink=Audit(),
        )
        with self.assertRaises(UsageOverrunConflict):
            await service.resolve(
                case_id=self.case.case_id, scope=SCOPE, actor_role_id="tia.agent.finance",
                approval_ref=artifact.artifact_id, correlation_id="foundation-revoke-race",
            )
        self.assertEqual(
            UsageReservationStatus.RECONCILIATION_REQUIRED,
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
        )
        self.assertEqual("OPEN", (await store.get(self.case.case_id, scope=SCOPE)).status)

    async def test_baseexception_during_overrun_settlement_rolls_back_all_state(self):
        self.connection.fail_sql = "UPDATE tia_tool_invocations SET status"
        with self.assertRaises(SimulatedCancellation):
            await self.store.settle_overrun(
                self.case, self.approval(), actor_role_id="tia.agent.finance",
            )
        self.assertFalse(self.connection.in_transaction)
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RECONCILIATION_REQUIRED,
        )
        self.assertEqual((await self.store.get("OVR-1", scope=SCOPE)).status, "OPEN")
        invocation = self.connection.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id='TASK-1'"
        ).fetchone()
        self.assertEqual(invocation["status"], "outcome_unknown")
        self.assertEqual(len(self.store.pending_audit_outbox()), 1)

    async def test_sql_failure_rolls_back_usage_invocation_case_and_audit(self):
        self.connection.execute(
            """CREATE TRIGGER fail_overrun_invocation
               BEFORE UPDATE OF status ON tia_tool_invocations
               WHEN NEW.status='reconciled_result'
               BEGIN SELECT RAISE(ABORT, 'injected overrun failure'); END"""
        )
        with self.assertRaises(sqlite3.IntegrityError):
            await self.store.settle_overrun(
                self.case, self.approval(), actor_role_id="tia.agent.finance",
            )
        self.assertEqual(
            self.guard.get_reservation("RSV-1", business_id=SCOPE.business_id).status,
            UsageReservationStatus.RECONCILIATION_REQUIRED,
        )
        self.assertEqual((await self.store.get("OVR-1", scope=SCOPE)).status, "OPEN")
        self.assertEqual(len(self.store.pending_audit_outbox()), 1)


if __name__ == "__main__":
    unittest.main()
