import unittest

from group_foundation.models import Scope
from tia.agents.recovery import (
    AgentEffectClass,
    AgentExecutionPolicy,
    AgentFailureClass,
    AgentWorkerCandidate,
    RecoveryAction,
    evaluate_worker_candidate,
    recovery_action_for_failure,
)


class GovernedRecoveryPolicyTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("G", "C", "B")
        self.policy = AgentExecutionPolicy(
            policy_version="1",
            primary_worker_id="agent-primary",
            allowed_alternate_worker_ids=("agent-backup",),
            allowed_role_ids=("tia.agent.discovery",),
            max_same_worker_retries=1,
            max_failovers=1,
            retry_backoff_seconds=(5, 15),
            effect_class=AgentEffectClass.READ_ONLY,
        )

    def candidate(self, **overrides):
        values = dict(
            worker_id="agent-backup",
            role_id="tia.agent.discovery",
            scope=self.scope,
            principal_kind="virtual_agent",
            verified_capabilities=frozenset({"approved_source.search"}),
            identity_active=True,
            capability_evidence_current=True,
            concurrency_available=True,
        )
        values.update(overrides)
        return AgentWorkerCandidate(**values)

    def test_approved_alternate_is_eligible_but_still_requires_foundation_auth(self):
        decision = evaluate_worker_candidate(
            self.policy, self.candidate(), required_scope=self.scope,
            required_capabilities=frozenset({"approved_source.search"}),
        )
        self.assertTrue(decision.eligible)
        self.assertEqual(decision.reason_code, "ELIGIBLE_PENDING_FOUNDATION_AUTHORIZATION")

    def test_unlisted_worker_cannot_become_failover_candidate(self):
        decision = evaluate_worker_candidate(
            self.policy, self.candidate(worker_id="unlisted-agent"),
            required_scope=self.scope, required_capabilities=frozenset(),
        )
        self.assertFalse(decision.eligible)
        self.assertEqual(decision.reason_code, "WORKER_NOT_IN_APPROVED_CANDIDATE_POLICY")

    def test_candidate_cannot_widen_role_allowlist_or_scope(self):
        role_decision = evaluate_worker_candidate(
            self.policy, self.candidate(role_id="tia.agent.orchestrator"),
            required_scope=self.scope, required_capabilities=frozenset(),
        )
        scope_decision = evaluate_worker_candidate(
            self.policy, self.candidate(scope=Scope("G", "C", "OTHER")),
            required_scope=self.scope, required_capabilities=frozenset(),
        )
        self.assertEqual(role_decision.reason_code, "ROLE_OUTSIDE_APPROVED_ALLOWLIST")
        self.assertEqual(scope_decision.reason_code, "TASK_SCOPE_MISMATCH")

    def test_inactive_unverified_or_over_capacity_candidate_is_rejected(self):
        cases = (
            ({"identity_active": False}, "WORKER_IDENTITY_INACTIVE"),
            ({"capability_evidence_current": False}, "CAPABILITY_EVIDENCE_NOT_CURRENT"),
            ({"concurrency_available": False}, "WORKER_CAPACITY_UNAVAILABLE"),
            ({"verified_capabilities": frozenset()}, "REQUIRED_CAPABILITY_MISSING"),
        )
        for overrides, expected in cases:
            with self.subTest(expected=expected):
                decision = evaluate_worker_candidate(
                    self.policy, self.candidate(**overrides),
                    required_scope=self.scope,
                    required_capabilities=frozenset({"approved_source.search"}),
                )
                self.assertFalse(decision.eligible)
                self.assertEqual(decision.reason_code, expected)

    def test_security_denials_are_never_recovered_by_failover(self):
        for failure in (
            AgentFailureClass.FOUNDATION_AUTHENTICATION,
            AgentFailureClass.FOUNDATION_PERMISSION,
            AgentFailureClass.SCOPE_MISMATCH,
            AgentFailureClass.POLICY_DENIED,
            AgentFailureClass.SECURITY_VIOLATION,
        ):
            with self.subTest(failure=failure):
                self.assertEqual(
                    recovery_action_for_failure(failure),
                    RecoveryAction.TERMINAL_DENIAL,
                )

    def test_transient_execution_failures_retry_same_worker_first(self):
        for failure in (
            AgentFailureClass.TRANSIENT_TRANSPORT,
            AgentFailureClass.RATE_LIMITED,
            AgentFailureClass.EXECUTION_TIMEOUT,
        ):
            with self.subTest(failure=failure):
                self.assertEqual(
                    recovery_action_for_failure(failure),
                    RecoveryAction.RETRY_SAME_WORKER,
                )

    def test_human_principal_cannot_be_enabled_as_failover_candidate(self):
        decision = evaluate_worker_candidate(
            self.policy, self.candidate(principal_kind="human"),
            required_scope=self.scope, required_capabilities=frozenset(),
        )
        self.assertFalse(decision.eligible)
        self.assertEqual(decision.reason_code, "PRINCIPAL_KIND_NOT_ALLOWED")

    def test_unknown_external_effect_requires_reconciliation(self):
        self.assertEqual(
            recovery_action_for_failure(AgentFailureClass.EXTERNAL_EFFECT_UNKNOWN),
            RecoveryAction.RECONCILE_EFFECT,
        )

    def test_quality_and_contract_failures_require_review(self):
        for failure in (
            AgentFailureClass.QUALITY_REJECTED,
            AgentFailureClass.INVALID_RESULT_CONTRACT,
        ):
            with self.subTest(failure=failure):
                self.assertEqual(
                    recovery_action_for_failure(failure),
                    RecoveryAction.REQUIRE_REVIEW,
                )

    def test_transient_infrastructure_failures_are_recoverable(self):
        for failure in (
            AgentFailureClass.WORKER_UNAVAILABLE,
            AgentFailureClass.MODEL_UNAVAILABLE,
            AgentFailureClass.PROVIDER_UNAVAILABLE,
            AgentFailureClass.LEASE_EXPIRED,
        ):
            with self.subTest(failure=failure):
                self.assertEqual(
                    recovery_action_for_failure(failure),
                    RecoveryAction.FAILOVER,
                )

    def test_policy_rejects_duplicate_or_primary_alternate_and_unbounded_limits(self):
        with self.assertRaises(ValueError):
            AgentExecutionPolicy(
                "1", "primary", ("primary",), ("tia.agent.discovery",),
            )
        with self.assertRaises(ValueError):
            AgentExecutionPolicy(
                "1", "primary", (), ("tia.agent.discovery",),
                max_failovers=11,
            )
        with self.assertRaises(ValueError):
            AgentExecutionPolicy(
                "1", "primary", (), ("tia.agent.discovery",),
                max_same_worker_retries=0, retry_backoff_seconds=(5,),
            )


if __name__ == "__main__":
    unittest.main()
