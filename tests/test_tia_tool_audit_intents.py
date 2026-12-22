from datetime import datetime, timezone
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from tia.agents.tool_audit_intents import (
    build_tia_tool_audit_intent,
    validate_tia_provenance_refs,
)


class TIAAuditIntentFactoryTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-1", company_id="COMP-1", business_id="BUS-1")
        self.context = SimpleNamespace(
            task=SimpleNamespace(
                task_id="TASK-1", scope=self.scope, correlation_id="CORR-1",
                execution_policy=None,
            ),
            role=SimpleNamespace(role_id="ROLE-1"),
            worker_id=None,
            attempt_id=None,
            worker_identity_verified=False,
            actor_provenance=None,
        )
        self.spec = SimpleNamespace(tool_id="tool.search", effect="read_only")

    def test_builds_bounded_minimized_role_provenance(self):
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="started",
            occurred_at=datetime(2026, 12, 22, tzinfo=timezone.utc),
        )
        envelope = intent.envelope
        self.assertEqual(envelope.actor_ref, "role:ROLE-1")
        self.assertEqual(envelope.actor_kind, "role")
        self.assertEqual(envelope.scope_ref, "business:BUS-1")
        self.assertEqual(envelope.resource_type, "task")
        self.assertEqual(envelope.resource_id, "TASK-1")
        self.assertEqual(envelope.provenance_refs, (
            "tool_id:tool.search",
            "tool_ref:tool.search|input.v1|output.v1",
            "idempotency_key:KEY-1",
            "role_ref:ROLE-1",
        ))
        self.assertNotIn("payload_digest", envelope.canonical_immutable_content())

    def test_exact_typed_actor_preserves_distinct_identity_references(self):
        actor = SimpleNamespace(
            principal_id="PRINCIPAL-1", employee_id="WORKER-1",
            worker_id="WORKER-1", role_id="ROLE-1", scope=self.scope,
        )
        self.context.task.execution_policy = SimpleNamespace()
        self.context.worker_id = "WORKER-1"
        self.context.worker_identity_verified = True
        self.context.actor_provenance = actor
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="started",
        )
        self.assertEqual(intent.envelope.actor_ref, "worker:WORKER-1")
        self.assertEqual(intent.envelope.actor_kind, "worker")
        self.assertEqual(intent.envelope.provenance_refs[-3:], (
            "principal_ref:PRINCIPAL-1", "employee_ref:WORKER-1", "role_ref:ROLE-1",
        ))

    def test_policy_bound_attempt_is_required_and_included(self):
        self.context.task.execution_policy = SimpleNamespace()
        self.context.worker_id = "WORKER-1"
        self.context.attempt_id = "ATTEMPT-1"
        with self.assertRaisesRegex(ValueError, "governed attempt"):
            build_tia_tool_audit_intent(
                self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
                idempotency_key="KEY-1", outcome="started",
            )
        self.context.actor_provenance = None
        self.context.worker_identity_verified = False
        self.context.attempt_id = "ATTEMPT-1"
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="started",
        )
        self.assertIn("attempt_id:ATTEMPT-1", intent.envelope.provenance_refs)

    def test_policy_bound_read_only_maps_to_foundation_only(self):
        self.context.task.execution_policy = SimpleNamespace()
        self.context.worker_id = "WORKER-1"
        self.context.attempt_id = "ATTEMPT-1"
        self.context.worker_identity_verified = True
        self.context.actor_provenance = SimpleNamespace(
            principal_id="PRINCIPAL-1", employee_id="WORKER-1",
            worker_id="WORKER-1", role_id="ROLE-1", scope=self.scope,
        )
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="started",
        )
        self.assertEqual(
            intent.envelope.policy_class_ref,
            "D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY",
        )

    def test_policy_bound_internal_and_external_effects_require_witness(self):
        self.context.task.execution_policy = SimpleNamespace()
        self.context.worker_id = "WORKER-1"
        self.context.attempt_id = "ATTEMPT-1"
        self.context.worker_identity_verified = True
        self.context.actor_provenance = SimpleNamespace(
            principal_id="PRINCIPAL-1", employee_id="WORKER-1",
            worker_id="WORKER-1", role_id="ROLE-1", scope=self.scope,
        )
        for effect, expected in (
            ("internal_write", "D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE"),
            ("external_side_effect", "D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT"),
        ):
            self.spec.effect = effect
            intent = build_tia_tool_audit_intent(
                self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
                idempotency_key="KEY-1", outcome="started",
            )
            self.assertEqual(intent.envelope.policy_class_ref, expected)

    def test_role_only_actor_remains_unknown_for_every_effect(self):
        self.context.task.execution_policy = None
        self.context.worker_id = None
        self.context.attempt_id = None
        self.context.worker_identity_verified = False
        self.context.actor_provenance = None
        self.spec.effect = "external_side_effect"
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="started",
        )
        self.assertEqual(
            intent.envelope.policy_class_ref,
            "D05-W1-FND061-001/UNKNOWN_NOT_PROVABLE/ROLE_ONLY",
        )

    def test_replay_observations_have_distinct_stable_source_identity(self):
        kwargs = dict(
            context=self.context, spec=self.spec,
            tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="idempotent_replay",
            replay_observation_id="OBS-1",
        )
        first = build_tia_tool_audit_intent(**kwargs)
        retry = build_tia_tool_audit_intent(**kwargs)
        second = build_tia_tool_audit_intent(**{**kwargs, "replay_observation_id": "OBS-2"})
        self.assertEqual(first.envelope.identity, retry.envelope.identity)
        self.assertNotEqual(first.envelope.identity, second.envelope.identity)

    def test_provenance_grammar_rejects_unknown_duplicate_and_oversized_refs(self):
        with self.assertRaises(ValueError):
            validate_tia_provenance_refs(("payload_digest:" + "a" * 64,))
        with self.assertRaises(ValueError):
            validate_tia_provenance_refs(("tool_id:tool.search", "tool_id:other"))
        with self.assertRaises(ValueError):
            validate_tia_provenance_refs(("tool_id:" + "a" * 129,))
        with self.assertRaises(ValueError):
            validate_tia_provenance_refs(("role_ref:ROLE-1", "tool_id:tool.search"))

    def test_exact_scope_and_correlation_are_preserved_without_hierarchy_claim(self):
        intent = build_tia_tool_audit_intent(
            self.context, self.spec, tool_ref="tool.search|input.v1|output.v1",
            idempotency_key="KEY-1", outcome="completed",
        )
        self.assertEqual(intent.envelope.scope_ref, "business:BUS-1")
        self.assertEqual(intent.envelope.correlation_id, "CORR-1")
        self.assertIsNone(intent.envelope.policy_class_ref)


if __name__ == "__main__":
    unittest.main()
