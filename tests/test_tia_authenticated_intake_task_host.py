from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from tia.agents.authenticated_intake_task_factory import AuthenticatedIntakeAgentTaskFactory
from tia.agents.model_routing import DataClassification
from tia.agents.task_payload_intake_planner import (
    IntakePayloadMappingSetMetadata,
    IntakeTaskPayloadFieldMapping,
    VerifiedIntakePayloadMappingSet,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
    intake_payload_mapping_set_digest,
    source_policy_receipts_digest,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus, D03SourcePolicyVerificationReceipt,
    ResearchEvidenceReference, ResearchSourceMetadata,
)
from tia.research_integration.intake_evidence import IntakeSignalProvenancePacket, IntakeSourceEvidenceLink
from group_foundation.request_boundary import AuthenticatedRequest
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeHostError,
    AuthenticatedIntakeTaskHost,
    IntakeTaskSubmission,
)
from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition
from tia.intake.models import (
    HypothesisKind, IntakeOriginKind, IntakeSignalKind, IntakeSignalStatus,
    SignalHypothesis, TIAIntakeSignal,
)


@dataclass
class _RequestProvider:
    request: object

    def resolve_current_request(self):
        return self.request


class _RequestGuard:
    def __init__(self, context, *, fail=False):
        self.context = context
        self.fail = fail
        self.bound = []

    @contextmanager
    def bind(self, request):
        self.bound.append(request)
        if self.fail:
            raise AccessDeniedError("session is expired or revoked")
        yield self.context


class _Foundation:
    def __init__(self, *, deny=False):
        self.deny = deny
        self.checked = []

    def check_scope_access_as(self, context, *, permission, scope):
        self.checked.append((context, permission, scope))
        if self.deny:
            raise AccessDeniedError("scope denied")


class _ScopeReader:
    def __init__(self, scope):
        self.scope = scope
        self.read = []

    def resolve_signal_scope(self, context, signal_id):
        self.read.append((context, signal_id))
        return self.scope


class _NoDetailReads:
    def load_signal(self, *_args):
        raise AssertionError("Intake detail must not be read before scope authorization")

    def load_verified_payload_mapping_set(self, *_args):
        raise AssertionError("payload mappings must not be read before scope authorization")

    def load_provenance_packet(self, *_args):
        raise AssertionError("D03 provenance must not be read before scope authorization")

    def load_current_approved_sources(self, *_args):
        raise AssertionError("D03 sources must not be read before scope authorization")

    def verify_evidence_readback(self, *_args):
        raise AssertionError("evidence must not be read before scope authorization")

    def build_task(self, *_args):
        raise AssertionError("task must not be built before scope authorization")


def _trusted_request():
    context = TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="PRINCIPAL-1",
            employee_id="EMPLOYEE-1",
            issuer="issuer",
            subject="subject",
        ),
        authenticated_at="2026-12-23T20:00:00+00:00",
        authentication_method="test",
        expires_at=1_798_000_000,
        session_id="a" * 32,
    )
    return context, AuthenticatedRequest(context, "corr-123")


def _host(*, guard=None, foundation=None, scope_reader=None, provider=None, permission="tia.intake.task.enqueue", runtime=None):
    context, request = _trusted_request()
    provider = provider or _RequestProvider(request)
    guard = guard or _RequestGuard(context)
    foundation = foundation or _Foundation()
    scope_reader = scope_reader or _ScopeReader(
        Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    )
    composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
    host = AuthenticatedIntakeTaskHost(
        request_provider=provider,
        request_guard=guard,
        foundation=foundation,
        scope_reader=scope_reader,
        scope_permission=permission,
        intake_reader=_NoDetailReads(),
        d03_reader=_NoDetailReads(),
        task_factory=_NoDetailReads(),
        task_composition=composition,
        runtime=runtime or type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
        clock=lambda: __import__("datetime").datetime.fromisoformat(
            "2026-12-23T20:01:00+00:00"
        ),
    )
    return host, context, request, guard, foundation, scope_reader, provider


def test_scope_denial_happens_before_intake_or_d03_detail_reads():
    foundation = _Foundation(deny=True)
    host, context, request, guard, _, scope_reader, provider = _host(
        foundation=foundation,
    )

    with pytest.raises(AuthenticatedIntakeHostError, match="enqueue failed closed"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert guard.bound == [request]
    assert scope_reader.read == [(context, "SIG-1")]
    assert len(foundation.checked) == 1
    assert foundation.checked[0][1] == "tia.intake.task.enqueue"
    assert foundation.checked[0][2] == Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    # Human request sessions are revalidated/bound, never revoked as cleanup.
    assert not hasattr(provider, "close_context")


def test_expired_or_revoked_request_is_rejected_by_foundation_guard_before_scope_lookup():
    context, request = _trusted_request()
    guard = _RequestGuard(context, fail=True)
    host, _, _, _, _, scope_reader, _ = _host(guard=guard)

    with pytest.raises(AuthenticatedIntakeHostError, match="enqueue failed closed"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert guard.bound == [request]
    assert scope_reader.read == []


def test_caller_cannot_supply_actor_or_scope_claims():
    fields = IntakeTaskSubmission.__dataclass_fields__
    assert set(fields) == {"signal_id", "request_id"}


def test_host_rejects_any_permission_other_than_dedicated_enqueue_permission():
    with pytest.raises(ValueError, match="dedicated TIA task-enqueue permission"):
        _host(permission="business:read")


def test_positive_host_journey_enqueues_exact_signal_and_d03_provenance_atomically():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    context, request = _trusted_request()
    now = datetime(2026, 12, 23, 20, 1, tzinfo=timezone.utc)
    events = []
    signal = TIAIntakeSignal(
        signal_id="SIG-POSITIVE-1",
        scope=scope,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://example.invalid/source",
        title="Fish oil sourcing capability",
        statement="Research whether qualified supply exists.",
        captured_by="EMPLOYEE-1",
        captured_at="2026-12-23T20:00:00+00:00",
        source_evidence_ids=("TIA-EVID-1",),
        hypotheses=(SignalHypothesis(
            "HYP-1", HypothesisKind.OTHER,
            "Identify verifiable suppliers and source records.",
            evidence_ids=("TIA-EVID-1",),
        ),),
        status=IntakeSignalStatus.RESEARCH,
    )
    mappings = (
        IntakeTaskPayloadFieldMapping(
            payload_path="/product",
            hypothesis_id="HYP-1",
            tia_evidence_ids=("TIA-EVID-1",),
            d03_evidence_ids=("D03-EVID-1",),
            classification=DataClassification.BUSINESS_CONFIDENTIAL,
        ),
    )
    d03_evidence = ResearchEvidenceReference(
        evidence_id="D03-EVID-1",
        project_id="D03-PROJECT-1",
        source_id="D03-SOURCE-1",
        version=1,
        status=D03EvidenceStatus.VERIFIED,
        scope=scope,
        source_url="https://example.invalid/source",
        document_ref="evidence://D03-EVID-1",
        content_hash="a" * 64,
        source_version="1",
        publisher="Example Registry",
        title="Verified source record",
        published_at="2026-12-23T18:00:00+00:00",
        retrieved_at="2026-12-23T19:00:00+00:00",
    )
    packet = IntakeSignalProvenancePacket(
        signal_id=signal.signal_id,
        project_id="D03-PROJECT-1",
        source_links=(IntakeSourceEvidenceLink(
            tia_evidence_id="TIA-EVID-1",
            source_url="https://example.invalid/source",
            d03_evidence=(d03_evidence,),
        ),),
        gaps=(),
        warnings=(),
    )
    approved_sources = (
        ResearchSourceMetadata(
            source_id="D03-SOURCE-1",
            source_version=1,
            status="approved",
            scope=scope,
            trust_tier="tier_1",
            permitted_use="commercial_research",
            coverage={},
            metadata_version="v1",
        ),
    )

    source_policy_receipts = (
        D03SourcePolicyVerificationReceipt(
            verification_ref="D03-POLICY-RECEIPT-1",
            verifier_id="test-source-policy-verifier",
            source_id="D03-SOURCE-1",
            source_version=1,
            scope=scope,
            source_locator="https://example.invalid/source",
            permitted_use="commercial_research",
            retrieval_mode="manual",
            purpose=TIA_INTAKE_MAPPING_POLICY_PURPOSE,
            terms_ref="terms-v1",
            license_ref="license-v1",
            access_policy_ref="access-policy-v1",
            robots_policy_ref="robots-policy-v1",
            terms_verification="verified",
            license_verification="verified",
            access_verification="verified",
            robots_verification="verified",
            terms_evidence_refs=("terms-evidence-1",),
            license_evidence_refs=("license-evidence-1",),
            access_evidence_refs=("access-evidence-1",),
            robots_evidence_refs=("robots-evidence-1",),
            verified_at=(now - timedelta(minutes=1)).isoformat(),
            expires_at=(now + timedelta(hours=1)).isoformat(),
        ),
    )
    mapping_metadata = IntakePayloadMappingSetMetadata(
        mapping_set_id="IMSET-TEST-1",
        mapping_set_version=1,
        signal_id=signal.signal_id,
        request_id="REQ-POSITIVE-1",
        scope=scope,
        parent_signal_version=signal.version,
        parent_request_version=1,
        payload_sha256="a" * 64,
        mapping_set_digest="0" * 64,
        classification_policy_id=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
        classification_policy_version=TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
        source_policy_receipt_refs=("D03-POLICY-RECEIPT-1",),
        source_policy_receipts_digest=source_policy_receipts_digest(source_policy_receipts),
        audit_delivery_state="DELIVERED",
        created_by="EMPLOYEE-1",
        principal_id="PRINCIPAL-1",
        created_at=now,
        idempotency_key_digest="b" * 64,
        predecessor_mapping_set_id=None,
    )
    mapping_metadata = replace(
        mapping_metadata,
        mapping_set_digest=intake_payload_mapping_set_digest(
            metadata=mapping_metadata,
            field_mappings=mappings,
            source_policy_receipts=source_policy_receipts,
        ),
    )
    mapping_set = VerifiedIntakePayloadMappingSet(
        metadata=mapping_metadata,
        field_mappings=mappings,
        source_policy_receipts=source_policy_receipts,
    )
    def build_payload(_context, loaded_signal, _request_id):
        events.append("task_built")
        return {"product": loaded_signal.title}

    task_factory = AuthenticatedIntakeAgentTaskFactory(
        role_id="tia.agent.discovery",
        input_contract="DiscoveryProfile",
        expected_output_contract="SourcedCandidateSet",
        payload_builder=build_payload,
        requested_capabilities=("approved_source.search",),
        deadline_ttl=timedelta(minutes=10),
        clock=lambda: now,
        correlation_id_factory=lambda: "corr-123",
    )

    class AllowFoundation(_Foundation):
        def check_scope_access_as(self, context, *, permission, scope):
            super().check_scope_access_as(context, permission=permission, scope=scope)
            events.append("foundation_authorized")

    class PersistedIntakeReader:
        def load_signal(self, trusted_context, signal_id):
            events.append("signal_loaded")
            assert trusted_context is context
            assert signal_id == signal.signal_id
            return signal

        def load_verified_payload_mapping_set(self, trusted_context, signal_id, request_id):
            events.append("mappings_loaded")
            assert trusted_context is context
            assert signal_id == signal.signal_id
            assert request_id == "REQ-POSITIVE-1"
            return mapping_set

    class PersistedD03Reader:
        def load_provenance_packet(self, trusted_context, loaded_signal, request_id):
            events.append("provenance_loaded")
            assert trusted_context is context
            assert loaded_signal is signal
            assert request_id == "REQ-POSITIVE-1"
            return packet

        def load_current_approved_sources(self, trusted_context, loaded_packet):
            events.append("approved_sources_loaded")
            assert trusted_context is context
            assert loaded_packet is packet
            return approved_sources

        def verify_evidence_readback(self, trusted_context, loaded_packet, sources):
            events.append("evidence_readback_verified")
            assert trusted_context is context
            assert loaded_packet is packet
            assert sources is approved_sources
            return True

    class RecordingComposition(PostgreSQLD03TaskProvenanceComposition):
        __slots__ = ("calls",)

        def enqueue_trusted_intake_task(self, **kwargs):
            events.append("atomic_enqueue")
            self.calls.append(kwargs)
            return True

    composition = object.__new__(RecordingComposition)
    object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
    object.__setattr__(composition, "calls", [])

    scope_reader = _ScopeReader(scope)
    host = AuthenticatedIntakeTaskHost(
        request_provider=_RequestProvider(request),
        request_guard=_RequestGuard(context),
        foundation=AllowFoundation(),
        scope_reader=scope_reader,
        scope_permission="tia.intake.task.enqueue",
        intake_reader=PersistedIntakeReader(),
        d03_reader=PersistedD03Reader(),
        task_factory=task_factory,
        task_composition=composition,
        runtime=type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
        clock=lambda: now,
    )

    result = host.enqueue(IntakeTaskSubmission(
        signal_id=signal.signal_id, request_id="REQ-POSITIVE-1",
    ))

    assert result is True
    assert len(composition.calls) == 1
    enqueued = composition.calls[0]
    assert enqueued["task"].role_id == "tia.agent.discovery"
    assert enqueued["task"].input_payload == {"product": signal.title}
    assert enqueued["task"].scope == scope
    assert enqueued["task"].request_id == "REQ-POSITIVE-1"
    assert enqueued["signal"] is signal
    assert enqueued["provenance_packet"] is packet
    assert enqueued["mapping_set"] is mapping_set
    assert enqueued["approved_sources"] is approved_sources
    assert enqueued["issued_at"] == now
    assert events == [
        "foundation_authorized",
        "signal_loaded",
        "mappings_loaded",
        "provenance_loaded",
        "approved_sources_loaded",
        "evidence_readback_verified",
        "task_built",
        "atomic_enqueue",
    ]


def test_host_rejects_runtime_with_a_different_d03_provenance_composition():
    composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
    other = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    object.__setattr__(other, "task_store", SimpleNamespace(connection=None))
    runtime = type("RuntimeBinding", (), {"task_provenance_composition": other})()

    with pytest.raises(ValueError, match="share the exact D03 provenance composition"):
        _host(runtime=runtime)
