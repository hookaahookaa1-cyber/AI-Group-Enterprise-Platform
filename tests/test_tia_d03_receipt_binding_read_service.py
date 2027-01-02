from datetime import datetime, timezone
import pytest

from group_foundation.models import Scope
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.provenance.d03_receipt_binding_service import (
    TIAEvidenceD03ReceiptBindingReadError,
    TIAEvidenceD03ReceiptBindingReadService,
)
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchProjectReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
)
from tia.research_integration.link_models import ResearchProjectLink


SCOPE = Scope("GRP-001", "COMP-001", "BUS-001")
REQUEST_ID = "REQ-001"
PROJECT_ID = "D03-PROJECT-001"
SOURCE_ID = "D03-SOURCE-001"
TIA_EVIDENCE_ID = "TIA-EVD-001"
D03_EVIDENCE_ID = "D03-EVD-001"
SOURCE_URL = "https://registry.example/record/1"
DOCUMENT_REF = "foundation-evidence://BUS-001/object-1"
DIGEST = "a" * 64


def _request():
    return TradeRequest(
        request_id=REQUEST_ID,
        scope=SCOPE,
        title="Synthetic TIA request",
        buyer_mode=BuyerMode.BUYER_FIRST,
        product=ProductRequirements("Synthetic fish oil"),
        target_countries=("EG",),
        created_by="EMP-001",
        created_at="2026-12-25T08:00:00Z",
        version=4,
    )


def _tia_evidence():
    return EvidenceItem(
        evidence_id=TIA_EVIDENCE_ID,
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="registry_identity",
        source_url=SOURCE_URL,
        source_name="Official registry",
        collected_at="2026-12-25T09:00:00Z",
        observation="Registry evidence captured for analyst review.",
        polarity=EvidencePolarity.SUPPORTS,
    )


def _link(*, project_version=5, request_version=4):
    return ResearchProjectLink(
        link_id="TIA-D03-LINK-001",
        request_id=REQUEST_ID,
        request_version=request_version,
        project_id=PROJECT_ID,
        project_version=project_version,
        scope=SCOPE,
        created_by="EMP-001",
        created_at="2026-12-25T08:30:00Z",
    )


def _project(*, project_version=5):
    return ResearchProjectReference(
        project_id=PROJECT_ID,
        project_version=project_version,
        status="active",
        scope=SCOPE,
    )


def _d03_evidence(*, evidence_id=D03_EVIDENCE_ID, version=3, digest=DIGEST):
    return ResearchEvidenceReference(
        evidence_id=evidence_id,
        project_id=PROJECT_ID,
        source_id=SOURCE_ID,
        version=version,
        status=D03EvidenceStatus.VERIFIED,
        scope=SCOPE,
        source_url=SOURCE_URL,
        document_ref=DOCUMENT_REF,
        content_hash=digest,
        source_version="registry-revision-12",
        publisher="Official Registry",
        title="Company registration record",
        published_at="2026-12-20T00:00:00Z",
        retrieved_at="2026-12-21T00:00:00Z",
    )


def _approved_source(*, version=7):
    return ResearchSourceMetadata(
        source_id=SOURCE_ID,
        source_version=version,
        status="approved",
        scope=SCOPE,
        trust_tier="official",
        permitted_use="internal_research",
        coverage={},
        metadata_version="source-metadata-v1",
    )


def _receipt(request, *, source_version=7, digest=DIGEST):
    return D03EvidenceIntegrityReceipt(
        evidence_id=request.evidence_id,
        evidence_version=request.evidence_version,
        project_id=request.project_id,
        source_id=request.source_id,
        source_version=source_version,
        document_ref=request.document_ref,
        content_hash=digest,
        size_bytes=812,
        scope=SCOPE,
        storage_verifier_id="foundation-filesystem-reader-v1",
        verification_ref=f"verification:{request.evidence_id}:{request.evidence_version}",
        policy_verification_ref="policy:approved-source-7",
        transfer_authorization_ref="transfer:owner-approved",
        purpose="model_processing",
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        verified_at=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
    )


def _page(items, *, scope=SCOPE, snapshot="snapshot-1", fingerprint="query-1"):
    return ResearchReadPage(
        outcome=ResearchReadOutcome.COMPLETE,
        scope=scope,
        query_fingerprint=fingerprint,
        snapshot_ref=snapshot,
        ordering="identity ASC",
        terminal_page=True,
        next_cursor=None,
        items=tuple(items),
    )


class FakeProjectLinks:
    def __init__(self, link):
        self.link = link

    def list_for_request(self, *, request_id, scope):
        if self.link is None or self.link.request_id != request_id or self.link.scope != scope:
            return ()
        return (self.link,)

    def get_for_request(self, *, request_id, request_version, scope):
        if (
            self.link is None
            or self.link.request_id != request_id
            or self.link.request_version != request_version
            or self.link.scope != scope
        ):
            return None
        return self.link


class FakeD03ReadPort:
    def __init__(self, *, project_version=5, evidence=None, source_versions=(7, 7)):
        self.project_version = project_version
        self.evidence = tuple(evidence or (_d03_evidence(),))
        self.source_versions = iter(source_versions)
        self.approved_source_reads = 0

    def read_active_project(self, context, *, scope, purpose, correlation_id, project_id):
        return _page((_project(project_version=self.project_version),), scope=scope, fingerprint="project")

    def list_project_evidence(self, context, *, scope, purpose, correlation_id, project_id, cursor, page_size):
        return _page(self.evidence, scope=scope, fingerprint="evidence")

    def list_approved_sources(self, context, *, scope, purpose, correlation_id, cursor, page_size):
        self.approved_source_reads += 1
        version = next(self.source_versions)
        return _page((_approved_source(version=version),), scope=scope, fingerprint=f"approved-{self.approved_source_reads}")


class FakeReadBack:
    def __init__(self, *, receipt_digest=DIGEST):
        self.receipt_digest = receipt_digest
        self.calls = []

    def read_and_verify_evidence_objects(self, requests, *, scope, context, destination_class, correlation_id):
        self.calls.append((requests, scope, destination_class))
        return tuple(_receipt(item, digest=self.receipt_digest) for item in requests)


_DEFAULT_LINK = object()


def _service(*, link=_DEFAULT_LINK, d03=None, readback=None):
    return TIAEvidenceD03ReceiptBindingReadService(
        research_read_port=d03 or FakeD03ReadPort(),
        evidence_readback=readback or FakeReadBack(),
        project_links=FakeProjectLinks(_link() if link is _DEFAULT_LINK else link),
    )


def test_prepare_builds_binding_from_exact_current_d03_project_source_and_receipt():
    d03 = FakeD03ReadPort()
    readback = FakeReadBack()
    service = _service(d03=d03, readback=readback)

    bindings = service.prepare(
        object(),
        request=_request(),
        tia_evidence=(_tia_evidence(),),
        correlation_id="tia-analysis:correlation-001",
    )

    assert len(bindings) == 1
    binding = bindings[0]
    assert binding.tia_evidence_id == TIA_EVIDENCE_ID
    assert binding.d03_evidence_id == D03_EVIDENCE_ID
    assert binding.d03_project_version == 5
    assert binding.tia_request_id == REQUEST_ID
    assert binding.tia_request_version == 4
    assert binding.tia_project_link_id == "TIA-D03-LINK-001"
    assert binding.d03_source_record_version == 7
    assert binding.content_hash == DIGEST
    assert readback.calls[0][2] == UNPAID_EXTERNAL_MODEL_DESTINATION
    assert d03.approved_source_reads == 2


def test_no_immutable_project_link_produces_no_d03_binding():
    d03 = FakeD03ReadPort()
    readback = FakeReadBack()
    service = _service(link=None, d03=d03, readback=readback)

    bindings = service.prepare(
        object(),
        request=_request(),
        tia_evidence=(_tia_evidence(),),
        correlation_id="tia-analysis:correlation-002",
    )

    assert bindings == ()
    assert readback.calls == []


def test_ambiguous_d03_source_url_fails_closed():
    d03 = FakeD03ReadPort(evidence=(
        _d03_evidence(version=3),
        _d03_evidence(evidence_id="D03-EVD-002", version=4),
    ))
    service = _service(d03=d03)

    with pytest.raises(TIAEvidenceD03ReceiptBindingReadError, match="multiple D03 evidence versions"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:correlation-003",
        )


@pytest.mark.parametrize(
    "mismatched_scope",
    (
        Scope("GRP-OTHER", "COMP-001", "BUS-001"),
        Scope("GRP-001", "COMP-OTHER", "BUS-001"),
    ),
)
def test_tia_evidence_with_same_business_but_wrong_group_or_company_fails_before_d03(mismatched_scope):
    from dataclasses import replace

    service = _service()
    with pytest.raises(
        TIAEvidenceD03ReceiptBindingReadError,
        match="TIA evidence must match the exact request Business scope",
    ):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(replace(_tia_evidence(), scope=mismatched_scope),),
            correlation_id="tia-analysis:wrong-tia-evidence-scope",
        )


@pytest.mark.parametrize(
    "mismatched_scope",
    (
        Scope("GRP-OTHER", "COMP-001", "BUS-001"),
        Scope("GRP-001", "COMP-OTHER", "BUS-001"),
    ),
)
def test_d03_evidence_page_with_same_business_but_wrong_group_or_company_fails_closed(mismatched_scope):
    class WrongScopeD03ReadPort(FakeD03ReadPort):
        def list_project_evidence(
            self, context, *, scope, purpose, correlation_id, project_id, cursor, page_size,
        ):
            return _page(
                self.evidence, scope=mismatched_scope, fingerprint="wrong-scope-evidence",
            )

    readback = FakeReadBack()
    service = _service(d03=WrongScopeD03ReadPort(), readback=readback)
    with pytest.raises(TIAEvidenceD03ReceiptBindingReadError, match="scope"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:wrong-d03-evidence-scope",
        )
    assert readback.calls == []


def test_stale_request_version_project_link_fails_closed():
    d03 = FakeD03ReadPort()
    service = _service(link=_link(request_version=3), d03=d03)

    with pytest.raises(TIAEvidenceD03ReceiptBindingReadError, match="stale D03 project link"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:correlation-stale-link",
        )


def test_active_project_version_must_match_immutable_tia_link():
    d03 = FakeD03ReadPort(project_version=6)
    service = _service(d03=d03)

    with pytest.raises(TIAEvidenceD03ReceiptBindingReadError, match="exact immutable TIA request/project link"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:correlation-004",
        )


def test_source_version_change_during_readback_fails_closed():
    d03 = FakeD03ReadPort(source_versions=(7, 8))
    service = _service(d03=d03)

    with pytest.raises(TIAEvidenceD03ReceiptBindingReadError, match="approved source version changed"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:correlation-005",
        )


def test_tampered_byte_read_receipt_fails_exact_digest_binding():
    service = _service(readback=FakeReadBack(receipt_digest="b" * 64))

    with pytest.raises(ValueError, match="does not match the exact D03 evidence snapshot"):
        service.prepare(
            object(),
            request=_request(),
            tia_evidence=(_tia_evidence(),),
            correlation_id="tia-analysis:correlation-006",
        )
