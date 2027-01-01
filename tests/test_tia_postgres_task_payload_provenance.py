"""Disposable PostgreSQL conformance for immutable task provenance plan storage."""
import os
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.audit_contract import (
    AppendDisposition, ExactEventDisposition, ExactEventLookupResult,
    FoundationAuditAppendReceipt,
)
from group_foundation.models import Scope
from group_foundation.request_boundary import AuthenticatedRequest
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.authenticated_intake_task_factory import AuthenticatedIntakeAgentTaskFactory
from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeTaskHost, IntakeTaskSubmission,
    PostgreSQLAuthenticatedIntakeSignalReader,
)
from tia.agents.postgres_intake_payload_mapping import (
    PostgreSQLIntakePayloadMappingRepository,
    POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
)
from tia.agents.postgres_intake_mapping_audit import (
    IntakeMappingAuditRelayError,
    IntakeMappingD05EventDisposition,
    PostgreSQLIntakePayloadMappingAuditRelay,
)
from tia.requests.models import (
    BuyerMode, ProductRequirements, TradeRequest, TradeRequestStatus,
)
from tia.requests.postgres_repository import (
    PostgreSQLTradeRequestRepository,
    TRADE_REQUEST_POSTGRES_MIGRATIONS,
)
from tia.intake.postgres_repository import (
    PostgreSQLIntakeSignalRepository,
    POSTGRES_INTAKE_SIGNAL_MIGRATIONS,
)
from tia.agents.model_routing import DataClassification
from tia.application import TIAApplication
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.task_payload_intake_planner import (
    IntakePayloadFieldMappingProposal,
    IntakePayloadMappingSetMetadata,
    IntakeTaskPayloadFieldMapping,
    VerifiedIntakePayloadMappingSet,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
    intake_payload_mapping_set_digest,
    source_policy_receipts_digest,
)
from tia.intake.models import (
    HypothesisKind, IntakeOriginKind, IntakeSignalKind, IntakeSignalStatus,
    SignalHypothesis, TIAIntakeSignal,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus, D03SourcePolicyVerificationReceipt,
    ResearchEvidenceReference, ResearchSourceMetadata,
)
from tia.research_integration.intake_evidence import IntakeSignalProvenancePacket, IntakeSourceEvidenceLink
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.postgres_task_provenance import (
    PostgreSQLTaskPayloadProvenancePlanStore,
    TaskPayloadProvenancePlanConflict,
    build_postgres_d03_task_provenance_composition,
)
from tia.agents.task_payload_provenance import ManifestTaskClassificationResolver
from tia.agents.task_payload_classification import canonical_payload_digest
from tia.agents.task_payload_provenance import TaskPayloadProvenanceError
from tia.agents.task_payload_provenance_attestor import (
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
)

DSN = os.environ.get("TIA_POSTGRES_DSN")


class _FakeFoundationAuditPort:
    def __init__(self):
        self.connection = object()
        self.events = {}

    def read_exact(self, expected):
        stored = self.events.get(expected.identity)
        if stored is None:
            return ExactEventLookupResult(
                identity=expected.identity,
                disposition=ExactEventDisposition.NOT_FOUND_COMPLETE,
            )
        disposition = (
            ExactEventDisposition.FOUND_MATCH
            if stored.canonical_immutable_content() == expected.canonical_immutable_content()
            else ExactEventDisposition.FOUND_CONFLICT
        )
        return ExactEventLookupResult(
            identity=expected.identity,
            disposition=disposition,
            stored_envelope=stored,
        )

    def append(self, envelope, *, transaction_ref=None):
        self.events[envelope.identity] = envelope
        return FoundationAuditAppendReceipt.for_envelope(
            envelope, AppendDisposition.COMMITTED,
        )


def make_source_policy_receipt(source, scope, now, *, suffix="1"):
    return D03SourcePolicyVerificationReceipt(
        verification_ref=f"POLICY-{source.source_id}-{suffix}",
        verifier_id="test-source-policy-verifier",
        source_id=source.source_id,
        source_version=source.source_version,
        scope=scope,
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
        verified_at=(now - timedelta(minutes=1)).isoformat(),
        # Wide enough for this fixture's wall-clock application call and frozen host clock.
        expires_at=(now + timedelta(days=7)).isoformat(),
    )


def make_verified_mapping_set(task, signal, mappings, source, now):
    receipt = make_source_policy_receipt(source, task.scope, now)
    metadata = IntakePayloadMappingSetMetadata(
        mapping_set_id=f"IMSET-{signal.signal_id}-{task.request_id}",
        mapping_set_version=1,
        signal_id=signal.signal_id,
        request_id=task.request_id,
        scope=task.scope,
        parent_signal_version=signal.version,
        parent_request_version=1,
        payload_sha256=canonical_payload_digest(task.input_payload),
        mapping_set_digest="0" * 64,
        classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
        classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
        source_policy_receipt_refs=(receipt.verification_ref,),
        source_policy_receipts_digest=source_policy_receipts_digest((receipt,)),
        audit_delivery_state="DELIVERED",
        created_by=signal.captured_by,
        principal_id="PRINCIPAL-PG-TEST",
        created_at=now,
        idempotency_key_digest="b" * 64,
        predecessor_mapping_set_id=None,
    )
    metadata = replace(
        metadata,
        mapping_set_digest=intake_payload_mapping_set_digest(
            metadata=metadata,
            field_mappings=mappings,
            source_policy_receipts=(receipt,),
        ),
    )
    return VerifiedIntakePayloadMappingSet(
        metadata=metadata,
        field_mappings=mappings,
        source_policy_receipts=(receipt,),
    )


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLTaskPayloadProvenancePlanStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_provenance_plans CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_set_fields CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_sets CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_field_mappings CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_trade_requests CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_signal_transitions CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_signals CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_payload_mappings_immutable_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_mapping_set_immutable_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_mapping_outbox_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_task_provenance_plan_mutation() CASCADE")
            cur.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
            cur.execute(Path("db/migrations/tia/0022_create_tia_agent_task_provenance_plans.sql").read_text())
            for migration in TRADE_REQUEST_POSTGRES_MIGRATIONS:
                for statement in migration.statements:
                    cur.execute(statement)
            for migration in POSTGRES_INTAKE_SIGNAL_MIGRATIONS:
                for statement in migration.statements:
                    cur.execute(statement)
            for migration in POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS:
                for statement in migration.statements:
                    cur.execute(statement)
        cls.connection.commit()
        cls.now = datetime(2026, 12, 23, 18, tzinfo=timezone.utc)
        cls.task = AgentTaskEnvelope(
            task_id="PG-PROVENANCE-TASK-1",
            role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-1"),
            correlation_id="pg-provenance-corr-1",
            request_id="PG-PROVENANCE-REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil", "country": "EG"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="pg-provenance-idem-1",
            created_at=cls.now,
            deadline_at=cls.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_provenance_plans CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_audit_outbox CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_set_fields CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_mapping_sets CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_payload_field_mappings CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_trade_requests CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_signal_transitions CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_intake_signals CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_payload_mappings_immutable_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_mapping_set_immutable_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_intake_mapping_outbox_guard() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_task_provenance_plan_mutation() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation() CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE tia_agent_task_provenance_plans,tia_agent_task_attempt_events,tia_agent_tasks CASCADE")
            cur.execute("TRUNCATE tia_intake_payload_mapping_audit_outbox,tia_intake_payload_mapping_set_fields,tia_intake_payload_mapping_sets,tia_intake_payload_field_mappings,tia_intake_signal_transitions,tia_intake_signals,tia_trade_requests CASCADE")
        self.connection.commit()
        self.intake_repository = PostgreSQLIntakeSignalRepository(self.connection)
        self.mapping_repository = PostgreSQLIntakePayloadMappingRepository(self.connection)
        self.trade_request_repository = PostgreSQLTradeRequestRepository(self.connection)
        self.task_store = PostgreSQLAgentTaskStore(self.connection, clock=lambda: self.now)
        self.plan_store = PostgreSQLTaskPayloadProvenancePlanStore(
            self.connection, clock=lambda: self.now,
        )

    def _plan(self, task=None, *, plan_ref="plan-pg-1"):
        task = task or self.task
        return TaskPayloadProvenancePlan(
            plan_ref=plan_ref,
            planner_id="trusted-intake-planner-v1",
            task_id=task.task_id,
            request_id=task.request_id,
            role_id=task.role_id,
            input_contract=task.input_contract,
            scope=task.scope,
            payload_sha256=canonical_payload_digest(task.input_payload),
            issued_at=self.now - timedelta(seconds=20),
            expires_at=self.now + timedelta(minutes=4),
            field_plans=(
                TaskPayloadFieldPlan(
                    payload_path="/product",
                    source_id="SRC-1",
                    source_version=2,
                    project_id="PROJ-1",
                    evidence=(TaskPayloadEvidencePlan(
                        "EVD-1", 1, "object://d03/evidence/1", "a" * 64,
                    ),),
                    classification=DataClassification.PUBLIC,
                ),
                TaskPayloadFieldPlan(
                    payload_path="/country",
                    source_id="SRC-2",
                    source_version=3,
                    project_id="PROJ-2",
                    evidence=(TaskPayloadEvidencePlan(
                        "EVD-2", 2, "object://d03/evidence/2", "b" * 64,
                    ),),
                    classification=DataClassification.BUSINESS_CONFIDENTIAL,
                ),
            ),
            mapping_set_id="IMSET-PLAN-TEST",
            mapping_set_version=1,
            mapping_set_digest="c" * 64,
            parent_signal_version=1,
            parent_request_version=1,
            classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
            classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
            source_policy_receipts_digest="d" * 64,
        )

    def test_composition_atomically_enqueues_trusted_intake_task_and_exact_plan(self):
        task = replace(
            self.task,
            execution_policy=AgentExecutionPolicy(
                policy_version="v1",
                primary_worker_id="EMP-TIA-1",
                allowed_alternate_worker_ids=(),
                allowed_role_ids=("tia.agent.discovery",),
                effect_class=AgentEffectClass.READ_ONLY,
            ),
        )
        signal = TIAIntakeSignal(
            signal_id="SIG-PG-1",
            scope=task.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://registry.example/source/1",
            title="Industrial pump capability",
            statement="Source states industrial pump capability",
            captured_by="EMP-INTAKE-1",
            captured_at=self.now.isoformat(),
            source_evidence_ids=("TIA-EVD-1",),
            hypotheses=(SignalHypothesis(
                hypothesis_id="HYP-PG-1",
                kind=HypothesisKind.SOLUTION,
                statement="Industrial pump capability",
                evidence_ids=("TIA-EVD-1",),
            ),),
            status=IntakeSignalStatus.RESEARCH,
        )
        evidence = ResearchEvidenceReference(
            evidence_id="D03-EVD-PG-1",
            project_id="PROJ-PG-1",
            source_id="SRC-PG-1",
            version=2,
            status=D03EvidenceStatus.VERIFIED,
            scope=task.scope,
            source_url="https://registry.example/source/1",
            document_ref="object://d03/evidence/pg-1",
            content_hash="sha256:" + "b" * 64,
            source_version="snapshot-v2",
            publisher="Official registry",
            title="Industrial pump catalogue",
            published_at="2026-12-01T00:00:00Z",
            retrieved_at="2026-12-20T10:00:00Z",
        )
        packet = IntakeSignalProvenancePacket(
            signal_id=signal.signal_id,
            project_id="PROJ-PG-1",
            source_links=(IntakeSourceEvidenceLink(
                tia_evidence_id="TIA-EVD-1",
                source_url=evidence.source_url,
                d03_evidence=(evidence,),
            ),),
            gaps=(),
            warnings=(),
        )
        source = ResearchSourceMetadata(
            source_id="SRC-PG-1",
            source_version=7,
            status="approved",
            scope=task.scope,
            trust_tier="official",
            permitted_use="research",
            coverage={},
            metadata_version="v1",
        )
        mappings = (
            IntakeTaskPayloadFieldMapping(
                payload_path="/product",
                hypothesis_id="HYP-PG-1",
                tia_evidence_ids=("TIA-EVD-1",),
                d03_evidence_ids=("D03-EVD-PG-1",),
                classification=DataClassification.BUSINESS_CONFIDENTIAL,
            ),
            IntakeTaskPayloadFieldMapping(
                payload_path="/country",
                hypothesis_id="HYP-PG-1",
                tia_evidence_ids=("TIA-EVD-1",),
                d03_evidence_ids=("D03-EVD-PG-1",),
                classification=DataClassification.BUSINESS_CONFIDENTIAL,
            ),
        )
        mapping_set = make_verified_mapping_set(task, signal, mappings, source, self.now)

        class Resolver:
            def resolve(self, received_task):
                return received_task.data_classification

        from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
        composition = PostgreSQLD03TaskProvenanceComposition(
            task_store=self.task_store,
            plan_store=self.plan_store,
            classification_resolver=Resolver(),
        )

        inserted = composition.enqueue_trusted_intake_task(
            task=task,
            signal=signal,
            provenance_packet=packet,
            mapping_set=mapping_set,
            approved_sources=(source,),
            issued_at=self.now,
            maximum_plan_lifetime=timedelta(minutes=4),
        )

        self.assertTrue(inserted)
        self.assertIsNotNone(self.task_store.get(task.task_id))
        plan = self.plan_store.plan_task_payload(task)
        self.assertEqual(plan.field_plans[0].source_version, 7)
        self.assertEqual(plan.field_plans[0].evidence[0].evidence_version, 2)
        self.assertFalse(composition.enqueue_trusted_intake_task(
            task=task,
            signal=signal,
            provenance_packet=packet,
            mapping_set=mapping_set,
            approved_sources=(source,),
            issued_at=self.now,
            maximum_plan_lifetime=timedelta(minutes=4),
        ))

    def test_authenticated_intake_host_atomically_enqueues_real_postgres_task_and_provenance(self):
        from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition

        scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
        context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="PRINCIPAL-PG-HOST",
                employee_id="EMP-INTAKE-1",
                issuer="foundation-test",
                subject="employee:EMP-INTAKE-1",
            ),
            authenticated_at=self.now.isoformat(),
            authentication_method="foundation-test",
            expires_at=1_800_000_000,
            session_id="h" * 32,
        )
        request = AuthenticatedRequest(context, "corr-pg-host-1")
        signal = TIAIntakeSignal(
            signal_id="SIG-PG-HOST-1",
            scope=scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
            origin_reference="https://registry.example/source/pg-host",
            title="Industrial pump capability",
            statement="Source states industrial pump capability.",
            captured_by="EMP-INTAKE-1",
            captured_at=self.now.isoformat(),
            source_evidence_ids=("TIA-EVD-PG-HOST-1",),
            hypotheses=(SignalHypothesis(
                hypothesis_id="HYP-PG-HOST-1",
                kind=HypothesisKind.SOLUTION,
                statement="Industrial pump capability",
                evidence_ids=("TIA-EVD-PG-HOST-1",),
            ),),
            status=IntakeSignalStatus.RESEARCH,
        )
        evidence = ResearchEvidenceReference(
            evidence_id="D03-EVD-PG-HOST-1",
            project_id="PROJ-PG-HOST-1",
            source_id="SRC-PG-HOST-1",
            version=2,
            status=D03EvidenceStatus.VERIFIED,
            scope=scope,
            source_url="https://registry.example/source/pg-host",
            document_ref="object://d03/evidence/pg-host-1",
            content_hash="sha256:" + "c" * 64,
            source_version="snapshot-v2",
            publisher="Official registry",
            title="Industrial pump catalogue",
            published_at="2026-12-01T00:00:00Z",
            retrieved_at=self.now.isoformat(),
        )
        packet = IntakeSignalProvenancePacket(
            signal_id=signal.signal_id,
            project_id="PROJ-PG-HOST-1",
            source_links=(IntakeSourceEvidenceLink(
                tia_evidence_id="TIA-EVD-PG-HOST-1",
                source_url=evidence.source_url,
                d03_evidence=(evidence,),
            ),),
            gaps=(),
            warnings=(),
        )
        source = ResearchSourceMetadata(
            source_id="SRC-PG-HOST-1",
            source_version=7,
            status="approved",
            scope=scope,
            trust_tier="official",
            permitted_use="research",
            coverage={},
            metadata_version="v1",
        )
        mapping_proposals = (
            IntakePayloadFieldMappingProposal(
                payload_path="/product",
                hypothesis_id="HYP-PG-HOST-1",
                tia_evidence_ids=("TIA-EVD-PG-HOST-1",),
                d03_evidence_ids=("D03-EVD-PG-HOST-1",),
            ),
            IntakePayloadFieldMappingProposal(
                payload_path="/country",
                hypothesis_id="HYP-PG-HOST-1",
                tia_evidence_ids=("TIA-EVD-PG-HOST-1",),
                d03_evidence_ids=("D03-EVD-PG-HOST-1",),
            ),
        )

        class Provider:
            def resolve_current_request(self):
                return request

        class Guard:
            @contextmanager
            def bind(self, authenticated_request):
                if (
                    not isinstance(authenticated_request, AuthenticatedRequest)
                    or authenticated_request.context.principal != context.principal
                    or authenticated_request.context.session_id != context.session_id
                    or authenticated_request.correlation_id != request.correlation_id
                ):
                    raise AssertionError("unexpected authenticated request")
                yield authenticated_request.context

        class FoundationAuthorization:
            def __init__(self):
                self.checks = []

            def check_scope_access_as(self, trusted_context, *, permission, scope):
                self.checks.append((trusted_context, permission, scope))

            def check_scope_access_for_protected_operation_as(self, trusted_context, *, permission, scope):
                if permission != "tia.intake.payload_mapping.write" or scope != signal.scope:
                    raise PermissionError("mapping write scope denied")
                return trusted_context.principal.employee_id

        class ActorKindResolver:
            def resolve_actor_kind(self, trusted_context):
                return "employee"

        def same_trusted_context(candidate):
            return (
                isinstance(candidate, TrustedRequestContext)
                and candidate.principal == context.principal
                and candidate.session_id == context.session_id
            )

        class D03Reader:
            def __init__(self, now):
                self.now = now

            def load_provenance_packet(self, trusted_context, loaded_signal, request_id):
                if not same_trusted_context(trusted_context) or loaded_signal != signal or request_id != "REQ-PG-HOST-1":
                    raise AssertionError("D03 provenance read must be exact")
                return packet

            def load_current_approved_sources(self, trusted_context, loaded_packet):
                if not same_trusted_context(trusted_context) or loaded_packet is not packet:
                    raise AssertionError("approved source read must be exact")
                return (source,)

            def verify_source_policy_for_use(self, trusted_context, loaded_packet, approved_sources, *, purpose, now):
                if not same_trusted_context(trusted_context) or loaded_packet is not packet or approved_sources != (source,):
                    raise AssertionError("source policy verification must be exact")
                if purpose != TIA_INTAKE_MAPPING_POLICY_PURPOSE:
                    raise AssertionError("unexpected source policy purpose")
                # The host and this conformance fixture share the frozen test clock.
                # TIAApplication obtains a wall-clock timestamp internally; using it here
                # would make the receipt appear to come from the future to the host clock.
                return (make_source_policy_receipt(source, scope, self.now, suffix="pg-host"),)

            def verify_evidence_readback(self, trusted_context, loaded_packet, approved_sources):
                if not same_trusted_context(trusted_context) or loaded_packet is not packet or approved_sources != (source,):
                    raise AssertionError("evidence read-back must be exact")
                return True

        # Persist exact signal/request parents, then create the mapping through the canonical TIA facade.
        trade_request = TradeRequest(
            request_id="REQ-PG-HOST-1",
            scope=scope,
            title="Fish oil import request",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("fish oil"),
            target_countries=("EG",),
            status=TradeRequestStatus.IN_DISCOVERY,
            created_by="EMP-INTAKE-1",
            created_at=self.now.isoformat(),
            updated_at=self.now.isoformat(),
        )
        self.trade_request_repository.create(trade_request)
        self.intake_repository.create(signal)
        mapping_application = TIAApplication(
            FoundationAuthorization(),
            trade_requests=self.trade_request_repository,
            counterparties=object(),
            evidence=object(),
            discovery=object(),
            verification=object(),
            website_inspection=object(),
            intake_signals=self.intake_repository,
            intake_payload_mappings=self.mapping_repository,
            intake_provenance_reader=D03Reader(self.now),
            intake_mapping_actor_kind_resolver=ActorKindResolver(),
            clock=lambda: self.now,
        )
        mapping_outcome = mapping_application.create_intake_payload_mapping_set_as(
            context,
            signal_id=signal.signal_id,
            request_id="REQ-PG-HOST-1",
            expected_signal_version=signal.version,
            expected_request_version=trade_request.version,
            task_payload={"product": signal.title, "country": "EG"},
            field_mappings=mapping_proposals,
            idempotency_key="pg-host-mapping-1",
        )
        foundation_port = _FakeFoundationAuditPort()
        blocked_relay = PostgreSQLIntakePayloadMappingAuditRelay(
            self.connection, foundation_port,
        )
        with self.assertRaisesRegex(IntakeMappingAuditRelayError, "authoritative D05 event-class reader"):
            blocked_relay.relay_one(mapping_outcome.mapping_set_id)
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT delivery_state FROM tia_intake_payload_mapping_audit_outbox WHERE outbox_id=%s",
                (mapping_outcome.mapping_set_id,),
            )
            self.assertEqual(cur.fetchone()[0], "PENDING")
        self.connection.commit()

        class TestD05DispositionReader:
            def resolve_producer_event_disposition(self, producer_event_name, resource_type):
                return IntakeMappingD05EventDisposition(
                    decision_ref="TEST-D05-EC08-INTAKE-MAPPING",
                    producer_event_name=producer_event_name,
                    resource_type=resource_type,
                    event_class="EC-08",
                    status="APPROVED",
                )

        mapping_audit_relay = PostgreSQLIntakePayloadMappingAuditRelay(
            self.connection, foundation_port,
            d05_disposition_reader=TestD05DispositionReader(),
        )
        self.assertTrue(mapping_audit_relay.relay_one(mapping_outcome.mapping_set_id))
        intake_reader = PostgreSQLAuthenticatedIntakeSignalReader(
            repository=self.intake_repository,
            mapping_reader=self.mapping_repository,
        )

        class Resolver:
            def resolve(self, received_task):
                return received_task.data_classification

        policy = AgentExecutionPolicy(
            policy_version="v1",
            primary_worker_id="EMP-TIA-1",
            allowed_alternate_worker_ids=(),
            allowed_role_ids=("tia.agent.discovery",),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task_factory = AuthenticatedIntakeAgentTaskFactory(
            role_id="tia.agent.discovery",
            input_contract="DiscoveryProfile",
            expected_output_contract="SourcedCandidateSet",
            payload_builder=lambda _context, loaded_signal, _request_id: {
                "product": loaded_signal.title,
                "country": "EG",
            },
            requested_capabilities=("approved_source.search",),
            attempt_limit=3,
            deadline_ttl=timedelta(minutes=10),
            execution_policy=policy,
            clock=lambda: self.now,
            correlation_id_factory=lambda: "corr-pg-host-task-1",
        )
        composition = PostgreSQLD03TaskProvenanceComposition(
            task_store=self.task_store,
            plan_store=self.plan_store,
            classification_resolver=Resolver(),
        )
        foundation = FoundationAuthorization()
        host = AuthenticatedIntakeTaskHost(
            request_provider=Provider(),
            request_guard=Guard(),
            foundation=foundation,
            scope_reader=intake_reader,
            scope_permission="tia.intake.task.enqueue",
            intake_reader=intake_reader,
            d03_reader=D03Reader(self.now),
            task_factory=task_factory,
            task_composition=composition,
            runtime=type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
            clock=lambda: self.now,
        )

        expected_task = task_factory.build_task(context, signal, "REQ-PG-HOST-1")
        inserted = host.enqueue(IntakeTaskSubmission(
            signal_id=signal.signal_id, request_id="REQ-PG-HOST-1",
        ))

        self.assertTrue(inserted)
        self.assertEqual(
            foundation.checks,
            [(context, "tia.intake.task.enqueue", scope)],
        )
        persisted_task = self.task_store.get(expected_task.task_id)
        self.assertIsNotNone(persisted_task)
        self.assertEqual(persisted_task.task.request_id, expected_task.request_id)
        self.assertEqual(persisted_task.task.scope, expected_task.scope)
        self.assertEqual(persisted_task.task.input_payload, expected_task.input_payload)
        self.assertEqual(persisted_task.task.idempotency_key, expected_task.idempotency_key)
        persisted_plan = self.plan_store.plan_task_payload(expected_task)
        self.assertEqual(
            {field.payload_path for field in persisted_plan.field_plans},
            {"/product", "/country"},
        )

        # Same authenticated request, signal version and role are idempotent.
        self.assertFalse(host.enqueue(IntakeTaskSubmission(
            signal_id=signal.signal_id, request_id="REQ-PG-HOST-1",
        )))
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (expected_task.task_id,),
            ).fetchone()[0],
            1,
        )

    def test_postgres_d03_composition_binds_plan_store_to_exact_task_store_connection(self):
        class ContextProvider:
            def context_for_task(self, task, *, execution_context=None):
                return object()

            def close_context(self, context):
                return None

        class D03ApplicationService:
            def read_model_processing_evidence_object(self, context, **kwargs):
                raise AssertionError("no read-back during composition")

            def read_model_processing_evidence_objects(self, context, **kwargs):
                raise AssertionError("no read-back during composition")

        composition = build_postgres_d03_task_provenance_composition(
            task_store=self.task_store,
            context_provider=ContextProvider(),
            research_application_service=D03ApplicationService(),
            attestor_id="tia-d03-provenance-attestor-v1",
            clock=lambda: self.now,
        )
        self.assertIs(composition.plan_store.connection, self.task_store.connection)
        self.assertIsInstance(
            composition.classification_resolver,
            ManifestTaskClassificationResolver,
        )

    def test_atomic_enqueue_persists_exact_immutable_plan_and_provider_reads_it(self):
        plan = self._plan()
        self.assertTrue(self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        ))
        self.assertEqual(self.plan_store.plan_task_payload(self.task), plan)
        self.assertFalse(self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        ))

    def test_changed_plan_conflicts_and_preserves_original(self):
        plan = self._plan()
        self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        )
        changed = self._plan(plan_ref="different-plan")
        with self.assertRaises(TaskPayloadProvenancePlanConflict):
            self.task_store.enqueue_with_provenance(
                self.task, changed, provenance_store=self.plan_store, now=self.now,
            )
        self.assertEqual(self.plan_store.plan_task_payload(self.task), plan)

    def test_plan_mismatch_is_rejected_before_task_enqueue(self):
        plan = self._plan()
        changed_task = replace(
            self.task,
            input_payload={"product": "changed", "country": "EG"},
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.task_store.enqueue_with_provenance(
                changed_task, plan, provenance_store=self.plan_store, now=self.now,
            )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (changed_task.task_id,),
            ).fetchone()[0],
            0,
        )

    def test_provenance_failure_rolls_back_task_enqueue(self):
        class FailingStore:
            connection = self.connection

            def save_for_task(self, task, plan):
                raise RuntimeError("synthetic provenance persistence failure")

        with self.assertRaises(RuntimeError):
            self.task_store.enqueue_with_provenance(
                self.task, self._plan(), provenance_store=FailingStore(), now=self.now,
            )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (self.task.task_id,),
            ).fetchone()[0],
            0,
        )

    def test_exact_connection_and_immutable_database_row(self):
        other = psycopg.connect(DSN)
        try:
            other_store = PostgreSQLTaskPayloadProvenancePlanStore(other)
            with self.assertRaises(ValueError):
                self.task_store.enqueue_with_provenance(
                    self.task, self._plan(), provenance_store=other_store, now=self.now,
                )
        finally:
            other.close()
        self.task_store.enqueue_with_provenance(
            self.task, self._plan(), provenance_store=self.plan_store, now=self.now,
        )
        with self.assertRaises(psycopg.errors.RaiseException):
            self.connection.execute(
                "UPDATE tia_agent_task_provenance_plans SET planner_id='tampered' WHERE task_id=%s",
                (self.task.task_id,),
            )
        self.connection.rollback()

    def test_missing_plan_and_task_payload_mutation_fail_closed(self):
        with self.assertRaises(TaskPayloadProvenanceError):
            self.plan_store.plan_task_payload(self.task)
        self.task_store.enqueue_with_provenance(
            self.task, self._plan(), provenance_store=self.plan_store, now=self.now,
        )
        changed_task = replace(
            self.task,
            input_payload={"product": "changed", "country": "EG"},
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.plan_store.plan_task_payload(changed_task)


    def test_concurrent_same_task_and_plan_enqueue_is_idempotent_across_connections(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        plan = self._plan()
        barrier = Barrier(2)

        def enqueue_once():
            connection = psycopg.connect(DSN)
            try:
                task_store = PostgreSQLAgentTaskStore(connection, clock=lambda: self.now)
                plan_store = PostgreSQLTaskPayloadProvenancePlanStore(
                    connection, clock=lambda: self.now,
                )
                barrier.wait(timeout=10)
                return task_store.enqueue_with_provenance(
                    self.task, plan, provenance_store=plan_store, now=self.now,
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _index: enqueue_once(), range(2)))

        self.assertEqual(sorted(outcomes), [False, True])
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (self.task.task_id,),
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_task_provenance_plans WHERE task_id=%s",
                (self.task.task_id,),
            ).fetchone()[0],
            1,
        )
        self.assertEqual(self.plan_store.plan_task_payload(self.task), plan)


if __name__ == "__main__":
    unittest.main()
