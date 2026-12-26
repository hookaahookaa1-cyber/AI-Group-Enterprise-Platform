from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.model_routing import DataClassification
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.task_payload_classification import canonical_payload_digest
from tia.agents.task_payload_intake_planner import (
    IntakePayloadMappingSetMetadata,
    IntakeTaskPayloadFieldMapping,
    IntakeTaskPayloadPlanError,
    VerifiedIntakePayloadMappingSet,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
    build_intake_task_payload_provenance_plan,
    intake_payload_mapping_set_digest,
    source_policy_receipts_digest,
)
from tia.intake.models import (
    HypothesisKind,
    IntakeOriginKind,
    IntakeSignalKind,
    IntakeSignalStatus,
    SignalHypothesis,
    TIAIntakeSignal,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    D03SourcePolicyVerificationReceipt,
    ResearchEvidenceReference,
    ResearchSourceMetadata,
)
from tia.research_integration.intake_evidence import (
    IntakeSignalProvenancePacket,
    IntakeSourceEvidenceLink,
)


SCOPE = Scope("G-1", "C-1", "B-1")
NOW = datetime(2026, 12, 23, 20, tzinfo=timezone.utc)


def make_task(payload=None):
    return AgentTaskEnvelope(
        task_id="TASK-INTAKE-PLAN-1",
        role_id="tia.agent.discovery",
        scope=SCOPE,
        correlation_id="corr-intake-plan-1",
        request_id="REQ-INTAKE-PLAN-1",
        input_contract="DiscoveryProfile",
        input_payload=payload or {"query": "industrial pumps", "country": "EG"},
        expected_output_contract="SourcedCandidateSet",
        idempotency_key="intake-plan:1",
        created_at=NOW,
        deadline_at=NOW + timedelta(minutes=10),
        execution_policy=AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-TIA-1",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=("tia.agent.discovery",),
            effect_class=AgentEffectClass.READ_ONLY,
        ),
    )


def make_signal(status=IntakeSignalStatus.RESEARCH):
    return TIAIntakeSignal(
        signal_id="SIG-1",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://registry.example/source/1",
        title="Industrial pump capability",
        statement="Supplier publishes industrial pump capability information",
        captured_by="EMP-INTAKE-1",
        captured_at=NOW.isoformat(),
        source_evidence_ids=("TIA-EVD-1",),
        hypotheses=(
            SignalHypothesis(
                hypothesis_id="HYP-1",
                kind=HypothesisKind.SOLUTION,
                statement="The source describes an industrial pump capability",
                evidence_ids=("TIA-EVD-1",),
            ),
        ),
        status=status,
    )


def make_d03_evidence(status=D03EvidenceStatus.VERIFIED):
    return ResearchEvidenceReference(
        evidence_id="D03-EVD-1",
        project_id="PROJ-1",
        source_id="SRC-1",
        version=3,
        status=status,
        scope=SCOPE,
        source_url="https://registry.example/source/1",
        document_ref="object://d03/evidence/1",
        content_hash="sha256:" + "a" * 64,
        source_version="snapshot-v3",
        publisher="Official registry",
        title="Industrial pump catalogue",
        published_at="2026-12-01T00:00:00Z",
        retrieved_at="2026-12-20T10:00:00Z",
    )


def make_packet(evidence=None):
    item = evidence or make_d03_evidence()
    return IntakeSignalProvenancePacket(
        signal_id="SIG-1",
        project_id="PROJ-1",
        source_links=(
            IntakeSourceEvidenceLink(
                tia_evidence_id="TIA-EVD-1",
                source_url="https://registry.example/source/1",
                d03_evidence=(item,),
            ),
        ),
        gaps=(),
        warnings=("exact_source_url_link_is_provenance_only",),
    )


def make_source(status="approved", scope=SCOPE):
    return ResearchSourceMetadata(
        source_id="SRC-1",
        source_version=4,
        status=status,
        scope=scope,
        trust_tier="official",
        permitted_use="research",
        coverage={},
        metadata_version="v1",
    )


def make_mapping_set(task, signal, mappings, sources):
    unique_sources = {item.source_id: item for item in sources}
    receipts = tuple(
        D03SourcePolicyVerificationReceipt(
            verification_ref=f"POLICY-{source.source_id}-v{source.source_version}",
            verifier_id="test-source-policy-verifier",
            source_id=source.source_id,
            source_version=source.source_version,
            scope=source.scope,
            source_locator="https://registry.example/source/1",
            permitted_use=source.permitted_use,
            retrieval_mode="manual",
            purpose=TIA_INTAKE_MAPPING_POLICY_PURPOSE,
            terms_ref="terms-v1",
            license_ref="license-v1",
            access_policy_ref="access-v1",
            robots_policy_ref="robots-v1",
            terms_verification="verified",
            license_verification="verified",
            access_verification="verified",
            robots_verification="verified",
            terms_evidence_refs=("terms-evidence-1",),
            license_evidence_refs=("license-evidence-1",),
            access_evidence_refs=("access-evidence-1",),
            robots_evidence_refs=("robots-evidence-1",),
            verified_at=(NOW - timedelta(minutes=1)).isoformat(),
            expires_at=(NOW + timedelta(hours=1)).isoformat(),
        )
        for source in sorted(unique_sources.values(), key=lambda item: item.source_id)
    )
    metadata = IntakePayloadMappingSetMetadata(
        mapping_set_id=f"IMSET-{signal.signal_id}-{task.request_id}",
        mapping_set_version=1,
        signal_id=signal.signal_id,
        request_id=task.request_id,
        scope=signal.scope,
        parent_signal_version=signal.version,
        parent_request_version=1,
        payload_sha256=canonical_payload_digest(task.input_payload),
        mapping_set_digest="0" * 64,
        classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
        classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
        source_policy_receipt_refs=tuple(item.verification_ref for item in receipts),
        source_policy_receipts_digest=source_policy_receipts_digest(receipts),
        audit_delivery_state="DELIVERED",
        created_by="EMP-INTAKE-1",
        principal_id="PRINCIPAL-1",
        created_at=NOW,
        idempotency_key_digest="b" * 64,
        predecessor_mapping_set_id=None,
    )
    metadata = replace(
        metadata,
        mapping_set_digest=intake_payload_mapping_set_digest(
            metadata=metadata,
            field_mappings=mappings,
            source_policy_receipts=receipts,
        ),
    )
    return VerifiedIntakePayloadMappingSet(
        metadata=metadata,
        field_mappings=mappings,
        source_policy_receipts=receipts,
    )


class IntakeTaskPayloadPlanBuilderTests(unittest.TestCase):
    def setUp(self):
        self.task = make_task()
        self.signal = make_signal()
        self.packet = make_packet()
        self.mappings = (
            IntakeTaskPayloadFieldMapping(
                payload_path="/query",
                hypothesis_id="HYP-1",
                tia_evidence_ids=("TIA-EVD-1",),
                d03_evidence_ids=("D03-EVD-1",),
                classification=DataClassification.BUSINESS_CONFIDENTIAL,
            ),
            IntakeTaskPayloadFieldMapping(
                payload_path="/country",
                hypothesis_id="HYP-1",
                tia_evidence_ids=("TIA-EVD-1",),
                d03_evidence_ids=("D03-EVD-1",),
                classification=DataClassification.BUSINESS_CONFIDENTIAL,
            ),
        )

    def build(self, **overrides):
        task = overrides.pop("task", self.task)
        mappings = overrides.pop("field_mappings", self.mappings)
        approved_sources = overrides.pop("approved_sources", (make_source(),))
        mapping_set = overrides.pop(
            "mapping_set",
            make_mapping_set(task, self.signal, mappings, (make_source(),)),
        )
        args = dict(
            task=task,
            signal=self.signal,
            provenance_packet=self.packet,
            mapping_set=mapping_set,
            approved_sources=approved_sources,
            issued_at=NOW,
        )
        args.update(overrides)
        return build_intake_task_payload_provenance_plan(**args)

    def test_builds_exact_complete_field_plan_from_intake_hypothesis_and_d03_records(self):
        plan = self.build()

        self.assertEqual(plan.task_id, self.task.task_id)
        self.assertEqual(plan.request_id, self.task.request_id)
        self.assertEqual(plan.payload_sha256, canonical_payload_digest(self.task.input_payload))
        self.assertEqual(
            tuple(item.payload_path for item in plan.field_plans),
            ("/country", "/query"),
        )
        self.assertEqual(plan.field_plans[0].source_id, "SRC-1")
        self.assertEqual(plan.field_plans[0].source_version, 4)
        self.assertEqual(plan.field_plans[0].evidence[0].evidence_version, 3)
        self.assertEqual(plan.field_plans[0].evidence[0].content_hash, "sha256:" + "a" * 64)
        self.assertEqual(plan.expires_at, NOW + timedelta(minutes=5))

    def test_rejects_incomplete_or_duplicate_payload_leaf_coverage(self):
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(field_mappings=self.mappings[:1])
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(field_mappings=(self.mappings[0], self.mappings[0]))

    def test_rejects_unverified_d03_evidence_and_unapproved_source(self):
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(provenance_packet=make_packet(make_d03_evidence(D03EvidenceStatus.CAPTURED)))
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(approved_sources=(make_source(status="draft"),))

    def test_rejects_wrong_task_signal_scope_and_hypothesis_evidence_binding(self):
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(signal=replace(self.signal, scope=Scope("G-2", "C-1", "B-1")))
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(signal=replace(self.signal, status=IntakeSignalStatus.PARKED))
        changed_hypothesis = replace(
            self.signal.hypotheses[0], evidence_ids=("OTHER-EVD",),
        )
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(signal=replace(self.signal, hypotheses=(changed_hypothesis,)))

    def test_rejects_source_version_scope_and_cross_source_mismatch(self):
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(approved_sources=(make_source(scope=Scope("G-2", "C-1", "B-1")),))
        second = replace(make_d03_evidence(), evidence_id="D03-EVD-2", source_id="SRC-2")
        packet = replace(
            self.packet,
            source_links=(replace(
                self.packet.source_links[0],
                d03_evidence=(make_d03_evidence(), second),
            ),),
        )
        mapping = replace(
            self.mappings[0],
            d03_evidence_ids=("D03-EVD-1", "D03-EVD-2"),
        )
        with self.assertRaises(IntakeTaskPayloadPlanError):
            self.build(
                provenance_packet=packet,
                field_mappings=(mapping, self.mappings[1]),
                approved_sources=(make_source(), make_source()),
            )

    def test_plan_reference_is_deterministic_for_the_same_trusted_inputs(self):
        first = self.build()
        second = self.build()
        self.assertEqual(first.plan_ref, second.plan_ref)


if __name__ == "__main__":
    unittest.main()
