from __future__ import annotations

from types import SimpleNamespace

import pytest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from tia.agents.postgres_authenticated_d03_intake_reader import (
    AuthenticatedD03IntakeReaderError,
    PostgreSQLAuthenticatedD03TaskProvenanceReader,
    build_postgres_authenticated_d03_intake_mapping_reader,
    build_postgres_authenticated_d03_task_provenance_reader,
)
from tia.research_integration.d03_adapter import D03ResearchApplicationServiceAdapter
from tia.agents.d03_evidence_readback import D03ResearchEvidenceReadBackAdapter
from tia.research_integration.contracts import (
    D03SourcePolicyVerificationReceipt,
    ResearchReadOutcome, ResearchReadPage, ResearchSourceMetadata,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourcePolicyVerificationReceipt,
)


class _Repository:
    def __init__(self, connection):
        self.connection = connection

    def get_for_business(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def get_for_request(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def get_evidence(self, *_args, **_kwargs):
        raise AssertionError("not called")


class _D03:
    def read_active_project(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def list_project_evidence(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def list_approved_sources(self, *_args, **_kwargs):
        raise AssertionError("not called")


class _Readback:
    def read_and_verify_evidence_objects(self, *_args, **_kwargs):
        raise AssertionError("not called")


def _reader(*, connection=None, project_connection=None):
    connection = connection or object()
    return PostgreSQLAuthenticatedD03TaskProvenanceReader(
        trade_requests=_Repository(connection),
        project_links=_Repository(project_connection or connection),
        tia_evidence=_Repository(connection),
        d03_research=_D03(),
        evidence_readback=_Readback(),
    )


def _page(scope, *, outcome, snapshot="snapshot-1", cursor=None, terminal=False, items=()):
    return ResearchReadPage(
        outcome=outcome,
        scope=scope,
        query_fingerprint="query-1",
        snapshot_ref=snapshot,
        ordering="evidence_id ASC",
        terminal_page=terminal,
        next_cursor=cursor,
        items=items,
    )



def _readback_packet(scope):
    from tia.research_integration.contracts import D03EvidenceStatus, ResearchEvidenceReference
    from tia.research_integration.intake_evidence import (
        IntakeSignalProvenancePacket, IntakeSourceEvidenceLink,
    )
    evidence = ResearchEvidenceReference(
        evidence_id="D03-EVD-001",
        project_id="D03-PROJECT-001",
        source_id="D03-SOURCE-001",
        version=3,
        status=D03EvidenceStatus.VERIFIED,
        scope=scope,
        source_url="https://registry.example/record/1",
        document_ref="foundation-evidence://BUSINESS-1/OBJECT-1",
        content_hash="a" * 64,
        source_version="registry-revision-7",
        publisher="Official Registry",
        title="Company record",
        published_at="2026-12-20T00:00:00Z",
        retrieved_at="2026-12-21T00:00:00Z",
    )
    packet = IntakeSignalProvenancePacket(
        signal_id="TIA-SIGNAL-001",
        project_id="D03-PROJECT-001",
        source_links=(IntakeSourceEvidenceLink(
            tia_evidence_id="TIA-EVD-001",
            source_url=evidence.source_url,
            d03_evidence=(evidence,),
        ),),
        gaps=(),
        warnings=(),
    )
    approved = (SimpleNamespace(
        source_id=evidence.source_id,
        source_version=7,
        scope=scope,
        status="approved",
    ),)
    return packet, approved, evidence


class _ReceiptReadback:
    def __init__(self, *, digest=None, evidence_ids=None):
        self.digest = digest
        self.evidence_ids = evidence_ids
        self.calls = []

    def read_and_verify_evidence_objects(self, requests, **kwargs):
        from types import SimpleNamespace
        self.calls.append((requests, kwargs))
        return tuple(SimpleNamespace(
            evidence_id=request.evidence_id,
            evidence_version=request.evidence_version,
            project_id=request.project_id,
            source_id=request.source_id,
            source_version=request.source_version,
            document_ref=request.document_ref,
            content_hash=self.digest or request.content_hash,
            size_bytes=321,
            scope=kwargs["scope"],
            storage_verifier_id="foundation-filesystem-reader-v1",
            verification_ref=f"verification:{request.evidence_id}",
            policy_verification_ref="policy:approved-source-7",
            transfer_authorization_ref="transfer:owner-approved",
            purpose="model_processing",
            destination_class="unpaid_external_model",
            verified_at=__import__("datetime").datetime.fromisoformat("2026-12-25T10:00:00+00:00"),
        ) for request in requests if self.evidence_ids is None or request.evidence_id in self.evidence_ids)


def test_read_evidence_readback_receipts_preserves_exact_typed_receipt_identity():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    packet, approved, evidence = _readback_packet(scope)
    reader = _reader()
    reader._readback = _ReceiptReadback()

    receipts = reader.read_evidence_readback_receipts(object.__new__(TrustedRequestContext), packet, approved)

    assert len(receipts) == 1
    receipt = receipts[0]
    assert receipt.evidence_id == evidence.evidence_id
    assert receipt.evidence_version == evidence.version
    assert receipt.project_id == evidence.project_id
    assert receipt.source_id == evidence.source_id
    assert receipt.source_version == 7
    assert receipt.document_ref == evidence.document_ref
    assert receipt.content_hash == evidence.content_hash
    assert receipt.size_bytes == 321
    assert receipt.storage_verifier_id == "foundation-filesystem-reader-v1"
    assert receipt.verification_ref == "verification:D03-EVD-001"
    assert receipt.policy_verification_ref == "policy:approved-source-7"
    assert receipt.transfer_authorization_ref == "transfer:owner-approved"
    assert reader.verify_evidence_readback(object.__new__(TrustedRequestContext), packet, approved) is True


def test_read_evidence_readback_receipts_rejects_digest_drift():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    packet, approved, _ = _readback_packet(scope)
    reader = _reader()
    reader._readback = _ReceiptReadback(digest="b" * 64)

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="differs from the exact linked evidence metadata"):
        reader.read_evidence_readback_receipts(object.__new__(TrustedRequestContext), packet, approved)


def test_read_evidence_readback_receipts_rejects_incomplete_receipt_set():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    packet, approved, _ = _readback_packet(scope)
    reader = _reader()
    reader._readback = _ReceiptReadback(evidence_ids=set())

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="do not exactly cover"):
        reader.read_evidence_readback_receipts(object.__new__(TrustedRequestContext), packet, approved)


def test_tia_request_link_and_evidence_repositories_must_share_exact_connection():
    with pytest.raises(ValueError, match="share one exact PostgreSQL connection"):
        _reader(project_connection=object())


def test_collect_complete_pages_preserves_one_exact_snapshot_and_order():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    calls = []

    def fetch(cursor):
        calls.append(cursor)
        if cursor is None:
            return _page(
                scope, outcome=ResearchReadOutcome.INCOMPLETE,
                cursor="next-page", terminal=False, items=("EVD-1",),
            )
        return _page(
            scope, outcome=ResearchReadOutcome.COMPLETE,
            terminal=True, items=("EVD-2",),
        )

    assert _reader()._collect_complete_pages(fetch, scope=scope) == ("EVD-1", "EVD-2")
    assert calls == [None, "next-page"]


def test_collect_complete_pages_rejects_snapshot_drift():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    pages = iter((
        _page(
            scope, outcome=ResearchReadOutcome.INCOMPLETE,
            snapshot="snapshot-1", cursor="next-page", terminal=False,
        ),
        _page(
            scope, outcome=ResearchReadOutcome.COMPLETE,
            snapshot="snapshot-2", terminal=True,
        ),
    ))

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="changed its exact query or snapshot"):
        _reader()._collect_complete_pages(lambda _cursor: next(pages), scope=scope)


def test_collect_complete_pages_rejects_missing_continuation_for_incomplete_result():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    page = _page(
        scope, outcome=ResearchReadOutcome.INCOMPLETE,
        cursor=None, terminal=False,
    )

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="incomplete without a continuation"):
        _reader()._collect_complete_pages(lambda _cursor: page, scope=scope)



class _DocumentStorage:
    verifier_id = "test-d03-document-store"

    def read_evidence_object(self, document_ref, *, scope):
        raise AssertionError("byte read is not called by composition")


def _d03_application_service(*, document_storage=True, transfer_authorizer=True):
    service = SimpleNamespace(
        context_verifier=SimpleNamespace(verify=lambda context: context),
        authorizer=SimpleNamespace(require_scope=lambda *_args, **_kwargs: None),
        source_policy_verifier=SimpleNamespace(verify_source_policy=lambda *_args, **_kwargs: None),
        model_processing_transfer_permission_ref="d03.model_processing.transfer",
        model_processing_source_authorizer=(
            SimpleNamespace(authorize_model_processing_source=lambda *_args, **_kwargs: None)
            if transfer_authorizer else None
        ),
        list_approved_sources=lambda *_args, **_kwargs: None,
        read_active_project=lambda *_args, **_kwargs: None,
        list_project_evidence=lambda *_args, **_kwargs: None,
        read_approved_source=lambda *_args, **_kwargs: None,
        verify_source_policy_for_use=lambda context, source_id, **kwargs: SourcePolicyVerificationReceipt(
            verification_ref=f"policy://{source_id}/v7",
            verifier_id="test-source-policy-verifier",
            source_id=source_id,
            source_version=kwargs["expected_source_version"],
            scope=kwargs["scope"],
            source_locator="https://registry.example/record/1",
            permitted_use="research",
            retrieval_mode="manual",
            purpose=kwargs["purpose"],
            terms_ref="terms-v1",
            license_ref="license-v1",
            access_policy_ref="access-v1",
            robots_policy_ref="robots-v1",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            terms_evidence_refs=("terms-evidence-1",),
            license_evidence_refs=("license-evidence-1",),
            access_evidence_refs=("access-evidence-1",),
            robots_evidence_refs=("robots-evidence-1",),
            verified_at="2026-12-25T09:00:00Z",
            expires_at="2027-01-10T10:00:00Z",
        ),
        read_source_retrieval_grant=lambda *_args, **_kwargs: None,
        read_model_processing_evidence_objects=lambda *_args, **_kwargs: None,
        read_model_processing_evidence_object=lambda *_args, **_kwargs: None,
    )
    if document_storage:
        service.document_storage_verifier = _DocumentStorage()
    return service


def test_composition_uses_real_d03_application_and_typed_byte_readback_adapters():
    connection = object()
    reader = build_postgres_authenticated_d03_task_provenance_reader(
        trade_requests=_Repository(connection),
        project_links=_Repository(connection),
        tia_evidence=_Repository(connection),
        research_application_service=_d03_application_service(),
    )

    assert isinstance(reader.d03_research, D03ResearchApplicationServiceAdapter)
    assert isinstance(reader._readback, D03ResearchEvidenceReadBackAdapter)


def test_source_policy_only_reader_verifies_exact_packet_sources_without_model_transfer_authority():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    connection = object()
    packet, _approved, evidence = _readback_packet(scope)
    source = ResearchSourceMetadata(
        source_id=evidence.source_id,
        source_version=7,
        status="approved",
        scope=scope,
        trust_tier="tier_1",
        permitted_use="research",
        coverage={},
        metadata_version="v1",
    )
    service = _d03_application_service(transfer_authorizer=False)
    reader = build_postgres_authenticated_d03_intake_mapping_reader(
        trade_requests=_Repository(connection),
        project_links=_Repository(connection),
        tia_evidence=_Repository(connection),
        research_application_service=service,
    )

    receipts = reader.verify_source_policy_for_use(
        object.__new__(TrustedRequestContext),
        packet,
        (source,),
        purpose="tia.intake.payload_mapping.write",
        now=__import__("datetime").datetime.fromisoformat("2026-12-25T10:00:00+00:00"),
    )

    assert len(receipts) == 1
    assert isinstance(receipts[0], D03SourcePolicyVerificationReceipt)
    assert receipts[0].source_id == source.source_id
    assert receipts[0].source_version == source.source_version
    assert receipts[0].scope == scope
    assert receipts[0].purpose == "tia.intake.payload_mapping.write"
    assert reader._readback is None
    with pytest.raises(AuthenticatedD03IntakeReaderError, match="byte-readback adapter is not configured"):
        reader.verify_evidence_readback(
            object.__new__(TrustedRequestContext), packet, (source,),
        )


def test_source_policy_only_reader_requires_trusted_d03_source_policy_verifier():
    connection = object()
    service = _d03_application_service()
    service.source_policy_verifier = None
    with pytest.raises(ValueError, match="source-policy verifier"):
        build_postgres_authenticated_d03_intake_mapping_reader(
            trade_requests=_Repository(connection),
            project_links=_Repository(connection),
            tia_evidence=_Repository(connection),
            research_application_service=service,
        )


def test_composition_rejects_missing_d03_byte_storage_verifier():
    connection = object()
    with pytest.raises(ValueError, match="document storage byte reader and verifier identity"):
        build_postgres_authenticated_d03_task_provenance_reader(
            trade_requests=_Repository(connection),
            project_links=_Repository(connection),
            tia_evidence=_Repository(connection),
            research_application_service=_d03_application_service(document_storage=False),
        )



def test_composition_rejects_missing_d03_model_processing_transfer_authorizer():
    connection = object()
    with pytest.raises(ValueError, match="trusted context, scoped authorization, source policy, transfer authorization"):
        build_postgres_authenticated_d03_task_provenance_reader(
            trade_requests=_Repository(connection),
            project_links=_Repository(connection),
            tia_evidence=_Repository(connection),
            research_application_service=_d03_application_service(transfer_authorizer=False),
        )
