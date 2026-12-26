from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from tia.agents.d03_evidence_readback import D03EvidenceReadBackRequest
from tia.agents.model_routing import DataClassification
from tia.agents.task_payload_classification import canonical_payload_digest
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    ManifestTaskClassificationResolver,
    TaskPayloadProvenanceError,
)
from tia.agents.task_payload_provenance_attestor import (
    D03TaskPayloadProvenanceAttestor,
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
)


class _PlanProvider:
    def __init__(self, plan):
        self.plan = plan
        self.calls = 0

    def plan_task_payload(self, task):
        self.calls += 1
        return self.plan


class _ContextProvider:
    def __init__(self, context=None):
        self.context = context or object()
        self.calls = 0
        self.closed = 0

    def context_for_task(self, task, *, execution_context=None):
        self.calls += 1
        self.execution_context = execution_context
        return self.context

    def close_context(self, context):
        self.closed += 1


class _ReadBack:
    def __init__(self, now):
        self.now = now
        self.calls = []
        self.fail = False

    def read_and_verify_evidence_objects(
        self, requests, *, scope, context, destination_class, correlation_id,
    ):
        self.calls.append((requests, scope, context, destination_class, correlation_id))
        if self.fail:
            raise RuntimeError("synthetic D03 denial")
        return tuple(
            D03EvidenceIntegrityReceipt(
                evidence_id=request.evidence_id,
                evidence_version=request.evidence_version,
                project_id=request.project_id,
                source_id=request.source_id,
                source_version=request.source_version,
                document_ref=request.document_ref,
                content_hash=request.content_hash,
                size_bytes=128,
                scope=scope,
                storage_verifier_id="synthetic-d03-storage",
                verification_ref="readback:" + request.evidence_id,
                policy_verification_ref="policy:" + request.source_id,
                transfer_authorization_ref="transfer:" + request.source_id,
                purpose="model_processing",
                destination_class=destination_class,
                verified_at=self.now - timedelta(seconds=5),
            )
            for request in requests
        )


class D03TaskPayloadProvenanceAttestorTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 23, 17, tzinfo=timezone.utc)
        self.task = SimpleNamespace(
            task_id="task-1",
            request_id="request-1",
            role_id="tia.agent.discovery",
            input_contract="DiscoveryProfile",
            scope=Scope(group_id="g1", company_id="c1", business_id="b1"),
            correlation_id="corr-1",
            input_payload={"query": "industrial pumps", "country": "EG"},
        )
        self.plan = TaskPayloadProvenancePlan(
            plan_ref="plan-1",
            planner_id="trusted-intake-planner-v1",
            task_id=self.task.task_id,
            request_id=self.task.request_id,
            role_id=self.task.role_id,
            input_contract=self.task.input_contract,
            scope=self.task.scope,
            payload_sha256=canonical_payload_digest(self.task.input_payload),
            issued_at=self.now - timedelta(seconds=30),
            expires_at=self.now + timedelta(minutes=4),
            field_plans=(
                TaskPayloadFieldPlan(
                    payload_path="/query",
                    source_id="SRC-1",
                    source_version=4,
                    project_id="PROJ-1",
                    evidence=(
                        TaskPayloadEvidencePlan(
                            "EVD-1", 2, "object://d03/evidence/1", "a" * 64,
                        ),
                        TaskPayloadEvidencePlan(
                            "EVD-2", 3, "object://d03/evidence/2", "b" * 64,
                        ),
                    ),
                    classification=DataClassification.PUBLIC,
                ),
                TaskPayloadFieldPlan(
                    payload_path="/country",
                    source_id="SRC-2",
                    source_version=7,
                    project_id="PROJ-2",
                    evidence=(
                        TaskPayloadEvidencePlan(
                            "EVD-3", 1, "object://d03/evidence/3", "c" * 64,
                        ),
                    ),
                    classification=DataClassification.BUSINESS_CONFIDENTIAL,
                ),
            
            mapping_set_id="TEST-MAPPING-SET",
            mapping_set_version=1,
            mapping_set_digest="c" * 64,
            parent_signal_version=1,
            parent_request_version=1,
            classification_policy_id="DEC-TIA-WP2-WP3-CLASSIFICATION-001",
            classification_policy_version="1",
            source_policy_receipts_digest="d" * 64,),
        )
        self.plans = _PlanProvider(self.plan)
        self.contexts = _ContextProvider()
        self.readback = _ReadBack(self.now)
        self.attestor = D03TaskPayloadProvenanceAttestor(
            self.plans,
            self.readback,
            self.contexts,
            attestor_id="tia-d03-provenance-attestor-v1",
            clock=lambda: self.now,
        )

    def test_builds_complete_manifest_after_exact_d03_batch_receipts(self):
        manifest = self.attestor.attest_task_payload(self.task)
        self.assertEqual(manifest.task_id, self.task.task_id)
        self.assertEqual(len(manifest.field_bindings), 2)
        self.assertEqual(len(self.readback.calls), 2)
        self.assertEqual(self.contexts.closed, 1)
        first_requests = self.readback.calls[0][0]
        self.assertEqual(
            tuple(item.evidence_id for item in first_requests),
            ("EVD-1", "EVD-2"),
        )
        self.assertEqual(
            self.readback.calls[0][3],
            "unpaid_external_model",
        )
        self.assertEqual(
            manifest.field_bindings[0].transfer_authorization_ref,
            "transfer:SRC-1",
        )
        resolver = ManifestTaskClassificationResolver(
            self.attestor, clock=lambda: self.now,
        )
        self.assertEqual(
            resolver.resolve(self.task),
            DataClassification.BUSINESS_CONFIDENTIAL,
        )

    def test_execution_resolver_passes_exact_worker_context_to_attestor(self):
        execution_context = SimpleNamespace(
            task=self.task,
            worker_id="EMP-TIA-1",
            worker_identity_verified=True,
        )
        resolver = ManifestTaskClassificationResolver(
            self.attestor, clock=lambda: self.now,
        )

        classification = resolver.resolve_for_execution(execution_context)

        self.assertEqual(classification, DataClassification.BUSINESS_CONFIDENTIAL)
        self.assertIs(self.contexts.execution_context, execution_context)
        self.assertEqual(self.contexts.closed, 1)

    def test_payload_mutation_fails_before_any_d03_read(self):
        self.task.input_payload["query"] = "changed"
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])

    def test_incomplete_or_duplicate_leaf_coverage_fails_before_d03_read(self):
        incomplete = replace(self.plan, field_plans=(self.plan.field_plans[0],))
        self.plans.plan = incomplete
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])
        duplicate = replace(
            self.plan,
            field_plans=(self.plan.field_plans[0], self.plan.field_plans[0]),
        )
        self.plans.plan = duplicate
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])

    def test_stale_plan_and_missing_trusted_context_fail_closed(self):
        self.plans.plan = replace(
            self.plan, expires_at=self.now - timedelta(seconds=1),
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])
        self.plans.plan = self.plan
        self.contexts.context = None
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])

    def test_d03_denial_or_readback_failure_produces_no_manifest(self):
        self.readback.fail = True
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(len(self.readback.calls), 1)
        self.assertEqual(self.contexts.closed, 1)

    def test_manifest_plan_lifetime_is_bounded(self):
        self.plans.plan = replace(
            self.plan,
            expires_at=self.plan.issued_at + timedelta(minutes=6),
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.attestor.attest_task_payload(self.task)
        self.assertEqual(self.readback.calls, [])


if __name__ == "__main__":
    unittest.main()
