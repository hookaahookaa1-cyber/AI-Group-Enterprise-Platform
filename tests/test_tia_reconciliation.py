"""Deterministic tests for Foundation-governed TIA provider reconciliation."""
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from tia.agents.reconciliation import (
    CoordinatedResolution, NoExecutionEvidence, ProviderResultEvidence,
    ReconciliationAction, ReconciliationCase, ReconciliationDenied,
    ReconciliationEvidenceRejected, ReconciliationStatus,
    TIAReconciliationService, VerifiedEvidence,
)
from ai_group_platform.provider_execution import ProviderUsageReceipt


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA")


def make_case(**changes):
    values = dict(
        case_id="CASE-1", scope=SCOPE, task_id="TASK-1",
        executor_role_id="tia.agent.discovery", provider_id="SEARCH-01",
        provider_contract_version="1.2", service_id="company-search",
        tool_id="tia.provider.discovery:SEARCH-01@1.2",
        tool_contract_ref="tool|in|out", invocation_idempotency_key="idem-1",
        usage_reservation_id="RSV-1", usage_policy_id="POLICY-1",
        payload_digest="sha256:payload", reserved_units=3,
        reserved_cost=Decimal("0.50"), currency="USD",
    )
    values.update(changes)
    return ReconciliationCase(**values)


class Cases:
    def __init__(self, case=None):
        self.case = case or make_case()
        self.list_open_calls = 0
    async def get(self, case_id, *, scope):
        if case_id != self.case.case_id or scope != self.case.scope:
            from tia.agents.reconciliation import ReconciliationNotFound
            raise ReconciliationNotFound(case_id)
        return self.case
    async def list_open(self, *, scope):
        self.list_open_calls += 1
        return (self.case,) if scope == self.case.scope and self.case.status == ReconciliationStatus.OPEN else ()


class Authorizer:
    def __init__(self, deny=False):
        self.deny = deny
        self.calls = []
    async def authorize(self, *, actor_role_id, scope, capability):
        self.calls.append((actor_role_id, scope, capability))
        if self.deny:
            raise PermissionError("Foundation grant denied")


class Verifier:
    async def verify_result(self, case, evidence):
        receipt = evidence.receipt
        if (
            evidence.provider_id != case.provider_id
            or evidence.contract_version != case.provider_contract_version
            or evidence.service_id != case.service_id
            or receipt.provider_id != case.provider_id
            or receipt.service_id != case.service_id
            or receipt.attempt_id != case.invocation_idempotency_key
            or receipt.provider_request_id != evidence.provider_request_id
            or receipt.provider_receipt_ref != evidence.provider_receipt_ref
        ):
            raise ValueError("provider evidence mismatch")
        return VerifiedEvidence(
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
            provider_id=case.provider_id, contract_version=case.provider_contract_version,
            service_id=case.service_id, request_or_attempt_ref=receipt.provider_request_id,
            units=receipt.units, actual_cost=receipt.actual_cost, currency=receipt.currency,
            evidence_digest=evidence.evidence_digest, submitted_by=evidence.submitted_by,
        )
    async def verify_no_execution(self, case, evidence):
        import hashlib
        if (
            evidence.provider_id != case.provider_id
            or evidence.contract_version != case.provider_contract_version
            or evidence.service_id != case.service_id
            or evidence.idempotency_key != case.invocation_idempotency_key
            or not evidence.authoritative_proof_ref.startswith("provider-control:")
        ):
            raise ValueError("no-execution proof is not authoritative or does not match")
        return VerifiedEvidence(
            action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED,
            provider_id=case.provider_id, contract_version=case.provider_contract_version,
            service_id=case.service_id,
            request_or_attempt_ref=hashlib.sha256(case.invocation_idempotency_key.encode()).hexdigest(),
            units=None, actual_cost=None, currency=case.currency,
            evidence_digest=evidence.evidence_digest, submitted_by=evidence.submitted_by,
        )


class Transactions:
    def __init__(self, result=None):
        self.calls = []
        self.result = result
    async def settle_both(self, case, evidence, *, actor_role_id):
        self.calls.append(("settle", case, evidence, actor_role_id))
        return self.result or CoordinatedResolution(
            "reconciled_result", "SETTLED", case.usage_reservation_id,
            ReconciliationStatus.RESOLVED_SETTLED.value,
        )
    async def release_both(self, case, evidence, *, actor_role_id):
        self.calls.append(("release", case, evidence, actor_role_id))
        return self.result or CoordinatedResolution(
            "reconciled_not_executed", "RELEASED", case.usage_reservation_id,
            ReconciliationStatus.RESOLVED_NOT_EXECUTED.value,
        )


class Audit:
    def __init__(self):
        self.events = []
        self.attempts = []
        self.fail = False
    async def record(self, **event):
        self.attempts.append(event)
        if self.fail:
            raise RuntimeError("audit unavailable")
        self.events.append(event)


class ReconciliationTests(unittest.IsolatedAsyncioTestCase):
    def build(self, *, authorizer=None, transactions=None, audit=None):
        self.cases = Cases()
        self.authorizer = authorizer or Authorizer()
        self.transactions = transactions or Transactions()
        self.audit = audit or Audit()
        return TIAReconciliationService(
            cases=self.cases, authorizer=self.authorizer,
            evidence_verifier=Verifier(), transaction_port=self.transactions,
            audit_sink=self.audit,
        )

    def result_evidence(self, **overrides):
        values = dict(
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", provider_request_id="REQ-1",
            provider_receipt_ref="receipt:1",
            receipt=ProviderUsageReceipt(
                provider_id="SEARCH-01", service_id="company-search",
                attempt_id="idem-1", provider_request_id="REQ-1",
                units=2, actual_cost=Decimal("0.20"), currency="USD",
                provider_receipt_ref="receipt:1",
            ),
            evidence_ref="provider-console:1", evidence_digest="sha256:evidence",
            submitted_by="tia.agent.audit",
        )
        values.update(overrides)
        return ProviderResultEvidence(**values)

    async def test_foundation_denial_prevents_case_inspection(self):
        service = self.build(authorizer=Authorizer(deny=True))
        with self.assertRaises(PermissionError):
            await service.inspect(actor_role_id="tia.agent.audit", scope=SCOPE, correlation_id="corr")
        self.assertEqual(self.audit.events, [])

    async def test_inspect_lists_cases_before_audit_append_failure_is_returned(self):
        audit = Audit()
        audit.fail = True
        service = self.build(audit=audit)

        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            await service.inspect(
                actor_role_id="tia.agent.audit", scope=SCOPE, correlation_id="inspect-fail",
            )

        self.assertEqual(1, self.cases.list_open_calls)
        self.assertEqual("inspect", audit.attempts[0]["action"])
        self.assertEqual("completed", audit.attempts[0]["outcome"])
        self.assertEqual([], audit.events)

    async def test_original_executor_cannot_approve_own_case(self):
        service = self.build()
        with self.assertRaises(ReconciliationDenied):
            await service.resolve(
                actor_role_id="tia.agent.discovery", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_reviewer_must_differ_from_evidence_submitter(self):
        service = self.build()
        evidence = self.result_evidence(submitted_by="tia.agent.audit")
        with self.assertRaises(ReconciliationDenied):
            await service.resolve(
                actor_role_id="tia.agent.audit", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=evidence, correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_confirmed_result_requires_both_ledgers_to_reach_exact_states(self):
        service = self.build()
        outcome = await service.resolve(
            actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
            action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
            evidence=self.result_evidence(), correlation_id="corr",
        )
        self.assertEqual(outcome.usage_status, "SETTLED")
        self.assertEqual(self.transactions.calls[0][0], "settle")
        self.assertEqual(self.audit.events[-1]["outcome"], "RESOLVED_SETTLED")

    async def test_over_reservation_evidence_is_rejected_before_transaction(self):
        service = self.build()
        evidence = self.result_evidence(receipt=ProviderUsageReceipt(
            provider_id="SEARCH-01", service_id="company-search",
            attempt_id="idem-1", provider_request_id="REQ-1", units=4,
            actual_cost=Decimal("0.20"), currency="USD", provider_receipt_ref="receipt:1",
        ))
        with self.assertRaises(ReconciliationEvidenceRejected):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=evidence, correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_timeout_is_not_no_execution_proof(self):
        service = self.build()
        evidence = NoExecutionEvidence(
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", idempotency_key="idem-1",
            authoritative_proof_ref="timeout:observed",
            evidence_digest="sha256:timeout", submitted_by="tia.agent.audit",
        )
        with self.assertRaises(ValueError):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED,
                evidence=evidence, correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_authoritative_no_execution_proof_releases_both(self):
        service = self.build()
        evidence = NoExecutionEvidence(
            provider_id="SEARCH-01", contract_version="1.2",
            service_id="company-search", idempotency_key="idem-1",
            authoritative_proof_ref="provider-control:never-accepted",
            evidence_digest="sha256:no-exec", submitted_by="tia.agent.audit",
        )
        outcome = await service.resolve(
            actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
            action=ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED,
            evidence=evidence, correlation_id="corr",
        )
        self.assertEqual((outcome.invocation_status, outcome.usage_status), ("reconciled_not_executed", "RELEASED"))

    async def test_mismatched_coordinated_state_is_partial_failure(self):
        service = self.build(transactions=Transactions(CoordinatedResolution(
            "completed", "RESERVED", "RSV-1", ReconciliationStatus.RESOLVED_SETTLED.value,
        )))
        from tia.agents.reconciliation import ReconciliationPartialFailure
        with self.assertRaises(ReconciliationPartialFailure):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        self.assertEqual(self.audit.events[-1]["outcome"], "partial_or_mismatched_state")

    async def test_audit_failure_before_decision_prevents_mutation(self):
        audit = Audit()
        audit.fail = True
        service = self.build(audit=audit)
        with self.assertRaises(RuntimeError):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_exact_group_company_business_scope_required_before_authorization(self):
        service = self.build()
        with self.assertRaises(Exception):
            await service.resolve(
                actor_role_id="tia.agent.compliance",
                scope=Scope("GROUP-1", None, "BUSINESS-TIA"), case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        self.assertEqual(self.authorizer.calls, [])
        self.assertEqual(self.transactions.calls, [])

    async def test_verifier_cannot_change_evidence_submitter_identity(self):
        class MismatchingVerifier(Verifier):
            async def verify_result(self, case, evidence):
                verified = await super().verify_result(case, evidence)
                return VerifiedEvidence(
                    action=verified.action, provider_id=verified.provider_id,
                    contract_version=verified.contract_version, service_id=verified.service_id,
                    request_or_attempt_ref=verified.request_or_attempt_ref,
                    units=verified.units, actual_cost=verified.actual_cost,
                    currency=verified.currency, evidence_digest=verified.evidence_digest,
                    submitted_by="different-role",
                )
        service = self.build()
        service.evidence_verifier = MismatchingVerifier()
        with self.assertRaises(ReconciliationEvidenceRejected):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_boolean_meter_units_are_rejected(self):
        self.build()
        with self.assertRaises(ValueError):
            ProviderUsageReceipt(
                provider_id="SEARCH-01", service_id="company-search",
                attempt_id="idem-1", provider_request_id="REQ-1", units=True,
                actual_cost=Decimal("0.20"), currency="USD", provider_receipt_ref="receipt:1",
            )
        self.assertEqual(self.transactions.calls, [])

    async def test_final_audit_failure_after_commit_is_reported_as_ambiguous(self):
        class FailFinalAudit(Audit):
            async def record(self, **event):
                if event["outcome"] == ReconciliationStatus.RESOLVED_SETTLED.value:
                    raise RuntimeError("final audit unavailable")
                self.events.append(event)
        audit = FailFinalAudit()
        service = self.build(audit=audit)
        from tia.agents.reconciliation import ReconciliationPartialFailure
        with self.assertRaises(ReconciliationPartialFailure):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr",
            )
        # The coordinated commit occurred; callers must inspect, not blindly retry.
        self.assertEqual(len(self.transactions.calls), 1)


    async def test_transaction_failure_audit_failure_is_characterized_without_policy_change(self):
        class FailingTransactions(Transactions):
            async def settle_both(self, case, evidence, *, actor_role_id):
                self.calls.append(("settle", case, evidence, actor_role_id))
                raise RuntimeError("transaction unavailable")

        class FailFailureAudit(Audit):
            async def record(self, **event):
                self.attempts.append(event)
                if event["outcome"] == "transaction_failed_or_ambiguous":
                    raise RuntimeError("audit unavailable")
                self.events.append(event)

        transactions = FailingTransactions()
        audit = FailFailureAudit()
        service = self.build(transactions=transactions, audit=audit)

        with self.assertRaisesRegex(RuntimeError, "audit unavailable") as raised:
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr:failure-audit",
            )

        # Characterize the current exception ordering only: the secondary sink
        # error escapes while the transaction error remains its exception context.
        self.assertEqual(str(raised.exception.__context__), "transaction unavailable")
        self.assertEqual(len(transactions.calls), 1)
        self.assertEqual(
            [event["outcome"] for event in audit.attempts],
            ["decision_authorized", "transaction_failed_or_ambiguous"],
        )

    async def test_mismatched_state_audit_failure_is_characterized_without_policy_change(self):
        class FailMismatchAudit(Audit):
            async def record(self, **event):
                self.attempts.append(event)
                if event["outcome"] == "partial_or_mismatched_state":
                    raise RuntimeError("audit unavailable")
                self.events.append(event)

        transactions = Transactions(CoordinatedResolution(
            "completed", "RESERVED", "RSV-1", ReconciliationStatus.RESOLVED_SETTLED.value,
        ))
        audit = FailMismatchAudit()
        service = self.build(transactions=transactions, audit=audit)

        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            await service.resolve(
                actor_role_id="tia.agent.compliance", scope=SCOPE, case_id="CASE-1",
                action=ReconciliationAction.SETTLE_CONFIRMED_RESULT,
                evidence=self.result_evidence(), correlation_id="corr:mismatch-audit",
            )

        self.assertEqual(len(transactions.calls), 1)
        self.assertEqual(
            [event["outcome"] for event in audit.attempts],
            ["decision_authorized", "partial_or_mismatched_state"],
        )


if __name__ == "__main__":
    unittest.main()
