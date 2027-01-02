from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.application import TIAApplication, TIAAuthorizationError
from tia.intake.models import IntakeSignalStatus
from tia.requests.models import TradeRequestStatus
from tia.agents.model_routing import DataClassification
from tia.agents.postgres_intake_payload_mapping import IntakePayloadMappingSetWriteOutcome
from tia.agents.task_payload_intake_planner import (
    IntakePayloadFieldMappingProposal,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID,
    TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION,
    TIA_INTAKE_MAPPING_POLICY_PURPOSE,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    D03SourcePolicyVerificationReceipt,
)


class _Connection:
    @contextmanager
    def transaction(self):
        yield self


def _context():
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="PRINCIPAL-1",
            employee_id="EMPLOYEE-1",
            issuer="test-issuer",
            subject="test-subject",
        ),
        authenticated_at=datetime.now(timezone.utc),
        authentication_method="test",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        session_id="a" * 32,
    )


def _receipt(scope):
    now = datetime.now(timezone.utc)
    return D03SourcePolicyVerificationReceipt(
        verification_ref="D03-POLICY-RECEIPT-1",
        verifier_id="test-source-policy-verifier",
        source_id="D03-SOURCE-1",
        source_version=1,
        scope=scope,
        source_locator="https://registry.example/source/1",
        permitted_use="commercial_research",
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
        expires_at=(now + timedelta(hours=1)).isoformat(),
    )


def _application(
    *, permission_allowed=True, signal_version=3, request_scope=None,
    evidence_scope=None, configure_reader=True, configure_actor_kind_resolver=True,
):
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    connection = _Connection()
    signal = SimpleNamespace(
        signal_id="SIGNAL-1",
        scope=scope,
        version=signal_version,
        status=IntakeSignalStatus.EVIDENCE_REVIEW,
        source_evidence_ids=("TIA-EV-1",),
        hypotheses=(
            SimpleNamespace(hypothesis_id="HYP-1", evidence_ids=("TIA-EV-1",)),
        ),
    )
    request = SimpleNamespace(
        request_id="REQUEST-1",
        scope=request_scope or scope,
        version=4,
        status=TradeRequestStatus.IN_DISCOVERY,
    )
    evidence = SimpleNamespace(
        evidence_id="D03-EV-1",
        status=D03EvidenceStatus.VERIFIED,
        scope=evidence_scope or scope,
    )
    packet = SimpleNamespace(
        signal_id="SIGNAL-1",
        assembled=True,
        source_links=(
            SimpleNamespace(tia_evidence_id="TIA-EV-1", d03_evidence=(evidence,)),
        ),
    )
    source = SimpleNamespace(source_id="D03-SOURCE-1")
    receipt = _receipt(scope)

    class Foundation:
        def check_scope_access_for_protected_operation_as(self, context, *, permission, scope):
            assert permission == "tia.intake.payload_mapping.write"
            assert scope == scope_expected
            if not permission_allowed:
                raise PermissionError("denied")
            return context.principal.employee_id

    class IntakeSignals:
        def __init__(self):
            self.connection = connection

        def get_scope_for_signal(self, signal_id):
            assert signal_id == "SIGNAL-1"
            return scope

        def get_for_business(self, signal_id, *, business_id):
            assert business_id == scope.business_id
            return signal

        def get_for_business_for_update(self, signal_id, *, business_id):
            return signal

    class TradeRequests:
        def __init__(self):
            self.connection = connection

        def get_for_business(self, request_id, *, business_id):
            assert request_id == "REQUEST-1" and business_id == scope.business_id
            return request

        def get_for_business_for_update(self, request_id, *, business_id):
            return request

    class MappingRepository:
        def __init__(self):
            self.connection = connection

        def create_revision(self, **kwargs):
            self.kwargs = kwargs
            return IntakePayloadMappingSetWriteOutcome(
                mapping_set_id="IMSET-1",
                mapping_set_version=1,
                mapping_set_digest="c" * 64,
                payload_sha256=kwargs["payload_sha256"],
                audit_delivery_state="PENDING",
                idempotent_replay=False,
                predecessor_mapping_set_id=None,
            )

    class ActorKindResolver:
        def resolve_actor_kind(self, context):
            assert context.principal.employee_id == "EMPLOYEE-1"
            return "employee"

    class ProvenanceReader:
        def load_provenance_packet(self, context, received_signal, request_id):
            assert received_signal is signal and request_id == "REQUEST-1"
            return packet

        def load_current_approved_sources(self, context, received_packet):
            assert received_packet is packet
            return (source,)

        def verify_source_policy_for_use(self, context, received_packet, approved_sources, *, purpose, now):
            assert received_packet is packet
            assert approved_sources == (source,)
            assert purpose == TIA_INTAKE_MAPPING_POLICY_PURPOSE
            return (receipt,)

    scope_expected = scope
    mapping_repository = MappingRepository()
    app = TIAApplication(
        Foundation(),
        trade_requests=TradeRequests(),
        counterparties=object(),
        evidence=object(),
        discovery=object(),
        verification=object(),
        website_inspection=object(),
        intake_signals=IntakeSignals(),
        intake_payload_mappings=mapping_repository,
        intake_provenance_reader=ProvenanceReader() if configure_reader else None,
        intake_mapping_actor_kind_resolver=ActorKindResolver() if configure_actor_kind_resolver else None,
    )
    return app, mapping_repository, signal, request, scope


def test_authenticated_mapping_writer_derives_business_confidential_and_returns_pending():
    app, repository, signal, request, scope = _application()
    result = app.create_intake_payload_mapping_set_as(
        _context(),
        signal_id=signal.signal_id,
        request_id=request.request_id,
        expected_signal_version=signal.version,
        expected_request_version=request.version,
        task_payload={"product": "premium apples"},
        field_mappings=(
            IntakePayloadFieldMappingProposal(
                payload_path="/product",
                hypothesis_id="HYP-1",
                tia_evidence_ids=("TIA-EV-1",),
                d03_evidence_ids=("D03-EV-1",),
            ),
        ),
        idempotency_key="intake-mapping-write-1",
    )

    assert result.audit_delivery_state == "PENDING"
    assert repository.kwargs["scope"] == scope
    assert repository.kwargs["parent_signal_version"] == signal.version
    assert repository.kwargs["parent_request_version"] == request.version
    assert repository.kwargs["classification_policy_id"] == TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_ID
    assert repository.kwargs["classification_policy_version"] == TIA_INTAKE_MAPPING_CLASSIFICATION_POLICY_VERSION
    assert repository.kwargs["field_mappings"][0].classification is DataClassification.BUSINESS_CONFIDENTIAL
    assert repository.kwargs["source_policy_receipts"][0].purpose == TIA_INTAKE_MAPPING_POLICY_PURPOSE
    assert repository.kwargs["actor_kind"] == "employee"


def test_mapping_writer_fails_closed_on_missing_permission_or_source_policy_reader():
    app, _repository, signal, request, _scope = _application(permission_allowed=False)
    with pytest.raises(TIAAuthorizationError, match="not authorized"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-2",
        )

    app, _repository, signal, request, _scope = _application(configure_reader=False)
    with pytest.raises(TIAAuthorizationError, match="source-policy reader"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-3",
        )

    app, _repository, signal, request, _scope = _application(configure_actor_kind_resolver=False)
    with pytest.raises(TIAAuthorizationError, match="actor-kind resolver"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-8",
        )


@pytest.mark.parametrize(
    "request_scope",
    (
        Scope("GROUP-2", "COMPANY-1", "BUSINESS-1"),
        Scope("GROUP-1", "COMPANY-2", "BUSINESS-1"),
    ),
)
def test_mapping_writer_rejects_parent_request_group_or_company_mismatch(request_scope):
    app, repository, signal, request, _scope = _application(request_scope=request_scope)
    with pytest.raises(TIAAuthorizationError, match="exact Foundation scope"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-parent-scope-mismatch",
        )
    assert not hasattr(repository, "kwargs")


def test_mapping_writer_rejects_d03_evidence_from_another_company():
    app, repository, signal, request, _scope = _application(
        evidence_scope=Scope("GROUP-1", "COMPANY-OTHER", "BUSINESS-1"),
    )
    with pytest.raises(TIAAuthorizationError, match="scope"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-evidence-scope-mismatch",
        )
    assert not hasattr(repository, "kwargs")


def test_mapping_writer_rejects_stale_signal_and_unlinked_d03_evidence():
    app, _repository, signal, request, _scope = _application(signal_version=3)
    with pytest.raises(TIAAuthorizationError, match="stale"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=2,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-4",
        )

    app, _repository, signal, request, _scope = _application()
    with pytest.raises(TIAAuthorizationError, match="not linked"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-UNLINKED",),
                ),
            ),
            idempotency_key="intake-mapping-write-5",
        )

    app, _repository, signal, request, _scope = _application()
    request.status = TradeRequestStatus.CLOSED
    with pytest.raises(TIAAuthorizationError, match="closed or on-hold"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-6",
        )

    app, _repository, signal, request, _scope = _application()
    signal.status = IntakeSignalStatus.PARKED
    with pytest.raises(TIAAuthorizationError, match="parked, rejected or closed"):
        app.create_intake_payload_mapping_set_as(
            _context(),
            signal_id=signal.signal_id,
            request_id=request.request_id,
            expected_signal_version=signal.version,
            expected_request_version=request.version,
            task_payload={"product": "premium apples"},
            field_mappings=(
                IntakePayloadFieldMappingProposal(
                    payload_path="/product",
                    hypothesis_id="HYP-1",
                    tia_evidence_ids=("TIA-EV-1",),
                    d03_evidence_ids=("D03-EV-1",),
                ),
            ),
            idempotency_key="intake-mapping-write-7",
        )
