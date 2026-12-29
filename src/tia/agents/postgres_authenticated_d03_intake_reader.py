"""Concrete authenticated Intake-to-D03 provenance reader.

All TIA-owned selectors are resolved from caller-managed PostgreSQL repositories
after the host authorizes the exact Business scope. D03 remains authoritative
for projects, sources, evidence and byte-level object verification.
"""
from __future__ import annotations

from collections import defaultdict

from group_foundation.trusted_identity import TrustedRequestContext
from tia.evidence.models import EvidenceItem
from tia.intake.models import TIAIntakeSignal
from tia.requests.models import TradeRequest
from tia.requests.repository import TradeRequestNotFound

from .d03_evidence_readback import (
    D03EvidenceReadBackRequest,
    D03ResearchEvidenceReadBackAdapter,
)
from ..research_integration.d03_adapter import D03ResearchApplicationServiceAdapter
from .task_payload_provenance import UNPAID_EXTERNAL_MODEL_DESTINATION
from ..research_integration.contracts import (
    D03SourcePolicyVerificationReceipt,
    ResearchReadOutcome,
    ResearchReadPage,
)
from ..research_integration.intake_evidence import (
    IntakeSignalProvenancePacket,
    link_intake_signal_to_d03_evidence,
)


class AuthenticatedD03IntakeReaderError(RuntimeError):
    """Exact Intake-to-D03 provenance could not be established."""


class PostgreSQLAuthenticatedD03TaskProvenanceReader:
    """Resolve exact request/project/evidence links and verify canonical bytes."""

    def __init__(
        self,
        *,
        trade_requests,
        project_links,
        tia_evidence,
        d03_research,
        evidence_readback,
    ) -> None:
        required = (
            (trade_requests, "get_for_business"),
            (project_links, "get_for_request"),
            (tia_evidence, "get_evidence"),
            (d03_research, "read_active_project"),
            (d03_research, "list_project_evidence"),
            (d03_research, "list_approved_sources"),
        )
        if any(not callable(getattr(owner, method, None)) for owner, method in required):
            raise TypeError("authenticated PostgreSQL Intake and D03 reader dependencies are required")
        if evidence_readback is not None and not callable(
            getattr(evidence_readback, "read_and_verify_evidence_objects", None)
        ):
            raise TypeError("D03 evidence byte-readback adapter is invalid")
        connections = tuple(
            getattr(owner, "connection", None)
            for owner in (trade_requests, project_links, tia_evidence)
        )
        if any(item is None for item in connections) or any(
            item is not connections[0] for item in connections[1:]
        ):
            raise ValueError("TIA request, project-link and evidence repositories must share one exact PostgreSQL connection")
        self._requests = trade_requests
        self._links = project_links
        self._tia_evidence = tia_evidence
        self._d03 = d03_research
        self._readback = evidence_readback

    @staticmethod
    def _require_context(context) -> None:
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")

    @staticmethod
    def _collect_complete_page(fetch, *, scope):
        cursor = None
        query_fingerprint = snapshot_ref = ordering = None
        collected = []
        for _ in range(5):
            page = fetch(cursor)
            if page.scope != scope or page.outcome not in {
                ResearchReadOutcome.COMPLETE, ResearchReadOutcome.INCOMPLETE,
            }:
                raise AuthenticatedD03IntakeReaderError("D03 returned a denied, unknown or mismatched read")
            if query_fingerprint is None:
                query_fingerprint = page.query_fingerprint
                snapshot_ref = page.snapshot_ref
                ordering = page.ordering
                if not snapshot_ref or not ordering:
                    raise AuthenticatedD03IntakeReaderError("D03 pagination requires a pinned snapshot and deterministic ordering")
            elif (
                page.query_fingerprint != query_fingerprint
                or page.snapshot_ref != snapshot_ref
                or page.ordering != ordering
            ):
                raise AuthenticatedD03IntakeReaderError("D03 pagination changed its exact query or snapshot")
            collected.extend(page.items)
            if page.outcome is ResearchReadOutcome.COMPLETE:
                return ResearchReadPage(
                    outcome=ResearchReadOutcome.COMPLETE,
                    scope=scope,
                    query_fingerprint=query_fingerprint,
                    snapshot_ref=snapshot_ref,
                    ordering=ordering,
                    terminal_page=True,
                    next_cursor=None,
                    items=tuple(collected),
                )
            if page.terminal_page or not page.next_cursor:
                raise AuthenticatedD03IntakeReaderError("D03 evidence collection is incomplete without a continuation")
            cursor = page.next_cursor
        raise AuthenticatedD03IntakeReaderError("D03 evidence collection exceeded the bounded page limit")

    @classmethod
    def _collect_complete_pages(cls, fetch, *, scope):
        return cls._collect_complete_page(fetch, scope=scope).items

    @staticmethod
    def _correlation(signal_id: str, request_id: str, operation: str) -> str:
        return f"tia-intake:{signal_id}:{request_id}:{operation}"

    def _request_and_project(self, context, signal: TIAIntakeSignal, request_id: str):
        self._require_context(context)
        if not isinstance(signal, TIAIntakeSignal) or not isinstance(request_id, str) or not request_id.strip():
            raise TypeError("exact Intake signal and TradeRequest selector are required")
        try:
            request = self._requests.get_for_business(
                request_id, business_id=signal.scope.business_id,
            )
        except TradeRequestNotFound as exc:
            raise AuthenticatedD03IntakeReaderError(
                "No TradeRequest exists for the exact authorized Intake Business"
            ) from exc
        if not isinstance(request, TradeRequest) or request.scope != signal.scope:
            raise AuthenticatedD03IntakeReaderError("TradeRequest does not match the authorized Intake Business scope")
        link = self._links.get_for_request(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
        )
        if link is None or link.request_id != request.request_id or link.request_version != request.version:
            raise AuthenticatedD03IntakeReaderError("No exact immutable D03 project link exists for this TradeRequest version")
        if link.scope != request.scope:
            raise AuthenticatedD03IntakeReaderError("D03 project link scope differs from the exact TradeRequest scope")
        return request, link

    def load_provenance_packet(
        self, context: TrustedRequestContext, signal: TIAIntakeSignal, request_id: str,
    ) -> IntakeSignalProvenancePacket:
        self._require_context(context)
        request, link = self._request_and_project(context, signal, request_id)
        correlation = self._correlation(signal.signal_id, request.request_id, "project")

        project_page = self._d03.read_active_project(
            context,
            scope=signal.scope,
            purpose="TIA authenticated Intake task provenance",
            correlation_id=correlation,
            project_id=link.project_id,
        )
        if (
            project_page.outcome is not ResearchReadOutcome.COMPLETE
            or len(project_page.items) != 1
            or project_page.items[0].project_id != link.project_id
            or project_page.items[0].project_version != link.project_version
            or project_page.items[0].scope != signal.scope
        ):
            raise AuthenticatedD03IntakeReaderError("D03 active project does not match the immutable linked project version")

        d03_evidence_page = self._collect_complete_page(
            lambda cursor: self._d03.list_project_evidence(
                context,
                scope=signal.scope,
                purpose="TIA authenticated Intake provenance linkage",
                correlation_id=self._correlation(signal.signal_id, request.request_id, "evidence"),
                project_id=link.project_id,
                cursor=cursor,
                page_size=100,
            ),
            scope=signal.scope,
        )
        d03_evidence = d03_evidence_page.items
        if any(item.project_id != link.project_id or item.scope != signal.scope for item in d03_evidence):
            raise AuthenticatedD03IntakeReaderError("D03 evidence page contains a cross-project or cross-scope record")

        tia_items: list[EvidenceItem] = []
        for evidence_id in signal.source_evidence_ids:
            item = self._tia_evidence.get_evidence(
                evidence_id, business_id=signal.scope.business_id,
            )
            if not isinstance(item, EvidenceItem) or item.evidence_id != evidence_id or item.scope != signal.scope:
                raise AuthenticatedD03IntakeReaderError("TIA source evidence does not match the exact Intake scope")
            tia_items.append(item)

        packet = link_intake_signal_to_d03_evidence(
            signal,
            tuple(tia_items),
            d03_evidence_page,
            project_id=link.project_id,
            scope=signal.scope,
        )
        if not packet.assembled:
            raise AuthenticatedD03IntakeReaderError("TIA source evidence is not completely linked to exact D03 project evidence")
        return packet


    def load_current_approved_sources(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
    ):
        self._require_context(context)
        if not isinstance(packet, IntakeSignalProvenancePacket) or not packet.assembled:
            raise AuthenticatedD03IntakeReaderError("Complete exact D03 provenance packet is required")
        source_ids = {
            item.source_id
            for link in packet.source_links
            for item in link.d03_evidence
        }
        if not source_ids:
            raise AuthenticatedD03IntakeReaderError("D03 evidence packet contains no exact source references")
        scope = packet.source_links[0].d03_evidence[0].scope
        sources = self._collect_complete_pages(
            lambda cursor: self._d03.list_approved_sources(
                context,
                scope=scope,
                purpose="TIA authenticated model-processing source verification",
                correlation_id=self._correlation(packet.signal_id, packet.project_id, "sources"),
                cursor=cursor,
                page_size=100,
            ),
            scope=scope,
        )
        selected = tuple(item for item in sources if item.source_id in source_ids)
        if len(selected) != len(source_ids) or {item.source_id for item in selected} != source_ids:
            raise AuthenticatedD03IntakeReaderError("Every linked D03 evidence source must have one current approved source record")
        if any(item.scope != scope or item.status != "approved" for item in selected):
            raise AuthenticatedD03IntakeReaderError("D03 source is not currently approved in the exact scope")
        return tuple(sorted(selected, key=lambda item: item.source_id))

    def verify_source_policy_for_use(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
        approved_sources, *, purpose: str, now,
    ) -> tuple[D03SourcePolicyVerificationReceipt, ...]:
        """Verify exact D03 source rights for internal Intake mapping; no provider transfer."""
        self._require_context(context)
        if not isinstance(packet, IntakeSignalProvenancePacket) or not packet.assembled:
            raise AuthenticatedD03IntakeReaderError("Complete exact D03 provenance packet is required")
        packet_evidence = tuple(
            item for link in packet.source_links for item in link.d03_evidence
        )
        evidence_sources = {item.source_id for item in packet_evidence}
        if not packet_evidence or not evidence_sources:
            raise AuthenticatedD03IntakeReaderError("D03 evidence packet contains no source references")
        packet_scope = packet_evidence[0].scope
        if any(item.scope != packet_scope for item in packet_evidence):
            raise AuthenticatedD03IntakeReaderError("D03 evidence packet mixes Foundation scopes")
        if not isinstance(approved_sources, tuple):
            raise AuthenticatedD03IntakeReaderError("Exact approved-source snapshot is required")
        source_by_id = {item.source_id: item for item in approved_sources}
        if (
            len(source_by_id) != len(approved_sources)
            or set(source_by_id) != evidence_sources
            or any(item.scope != packet_scope or item.status != "approved" for item in approved_sources)
        ):
            raise AuthenticatedD03IntakeReaderError("Approved-source snapshot does not exactly cover packet evidence")
        if not callable(getattr(self._d03, "verify_source_policy_for_use", None)):
            raise AuthenticatedD03IntakeReaderError("D03 SourcePolicyVerifier application operation is not configured")
        receipts = []
        for source_id in sorted(evidence_sources):
            source = source_by_id[source_id]
            receipt = self._d03.verify_source_policy_for_use(
                context,
                scope=source.scope,
                source_id=source.source_id,
                expected_source_version=source.source_version,
                purpose=purpose,
                correlation_id=self._correlation(
                    packet.signal_id, packet.project_id, f"source-policy:{source_id}",
                ),
            )
            if (
                not isinstance(receipt, D03SourcePolicyVerificationReceipt)
                or not receipt.matches(source=source, purpose=purpose, now=now)
            ):
                raise AuthenticatedD03IntakeReaderError(
                    "D03 source-policy receipt is incomplete, stale or not bound to the exact approved source"
                )
            receipts.append(receipt)
        return tuple(receipts)

    def read_evidence_readback_receipts(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
        approved_sources,
    ):
        """Return exact D03 byte-read receipts for the linked Intake evidence set.

        Receipts preserve evidence/version/project/source, document reference,
        digest, byte size, verifier, policy and transfer decision identities.
        A boolean alone is insufficient for downstream provenance traceability.
        """
        self._require_context(context)
        if self._readback is None:
            raise AuthenticatedD03IntakeReaderError("D03 model-processing byte-readback adapter is not configured")
        if not isinstance(packet, IntakeSignalProvenancePacket) or not packet.assembled:
            raise AuthenticatedD03IntakeReaderError("Complete exact D03 provenance packet is required")
        evidence = {
            item.evidence_id: item
            for link in packet.source_links
            for item in link.d03_evidence
        }
        if not evidence or len(evidence) > 50:
            raise AuthenticatedD03IntakeReaderError("D03 evidence read-back must contain 1–50 unique records")
        if sum(len(link.d03_evidence) for link in packet.source_links) != len(evidence):
            raise AuthenticatedD03IntakeReaderError("D03 evidence packet contains duplicate evidence identities")
        scope = next(iter(evidence.values())).scope
        if not isinstance(approved_sources, tuple):
            raise AuthenticatedD03IntakeReaderError("The exact approved-source snapshot is required")
        source_by_id = {item.source_id: item for item in approved_sources}
        expected_source_ids = {item.source_id for item in evidence.values()}
        if (
            len(source_by_id) != len(approved_sources)
            or set(source_by_id) != expected_source_ids
            or any(item.scope != scope or item.status != "approved" for item in approved_sources)
        ):
            raise AuthenticatedD03IntakeReaderError("Approved source snapshot does not exactly cover the evidence sources")
        grouped = defaultdict(list)
        for item in evidence.values():
            source = source_by_id.get(item.source_id)
            if source is None or source.scope != scope:
                raise AuthenticatedD03IntakeReaderError("D03 evidence has no exact current approved source")
            if item.project_id != packet.project_id or item.scope != scope:
                raise AuthenticatedD03IntakeReaderError("D03 evidence no longer matches the exact packet project and scope")
            grouped[(item.source_id, source.source_version)].append(
                D03EvidenceReadBackRequest(
                    evidence_id=item.evidence_id,
                    evidence_version=item.version,
                    project_id=item.project_id,
                    source_id=item.source_id,
                    source_version=source.source_version,
                    document_ref=item.document_ref,
                    content_hash=item.content_hash,
                )
            )
        receipts = []
        for (source_id, source_version), requests in sorted(grouped.items()):
            receipts.extend(self._readback.read_and_verify_evidence_objects(
                tuple(sorted(requests, key=lambda item: item.evidence_id)),
                scope=scope,
                context=context,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id=self._correlation(packet.signal_id, packet.project_id, f"readback:{source_id}:{source_version}"),
            ))
        receipt_by_id = {item.evidence_id: item for item in receipts}
        if (
            len(receipt_by_id) != len(receipts)
            or set(receipt_by_id) != set(evidence)
            or any(item.scope != scope for item in receipts)
        ):
            raise AuthenticatedD03IntakeReaderError("D03 byte-read receipts do not exactly cover the requested evidence set")
        for evidence_id, item in evidence.items():
            receipt = receipt_by_id[evidence_id]
            source = source_by_id[item.source_id]
            expected = (
                item.version, item.project_id, item.source_id, source.source_version,
                item.document_ref, item.content_hash, scope,
            )
            actual = (
                receipt.evidence_version, receipt.project_id, receipt.source_id,
                receipt.source_version, receipt.document_ref, receipt.content_hash,
                receipt.scope,
            )
            if actual != expected:
                raise AuthenticatedD03IntakeReaderError(
                    "D03 byte-read receipt differs from the exact linked evidence metadata"
                )
        return tuple(sorted(receipts, key=lambda item: item.evidence_id))

    def verify_evidence_readback(
        self, context: TrustedRequestContext, packet: IntakeSignalProvenancePacket,
        approved_sources,
    ) -> bool:
        """Compatibility boolean backed by the exact typed receipt contract."""
        return bool(self.read_evidence_readback_receipts(
            context, packet, approved_sources,
        ))



def build_postgres_authenticated_d03_intake_mapping_reader(
    *,
    trade_requests,
    project_links,
    tia_evidence,
    research_application_service,
):
    """Build the source-policy-only D03 reader; no model-transfer or byte-read authority."""
    required_methods = (
        (getattr(research_application_service, "context_verifier", None), "verify"),
        (getattr(research_application_service, "authorizer", None), "require_scope"),
        (getattr(research_application_service, "source_policy_verifier", None), "verify_source_policy"),
        (research_application_service, "read_active_project"),
        (research_application_service, "list_project_evidence"),
        (research_application_service, "list_approved_sources"),
        (research_application_service, "read_approved_source"),
        (research_application_service, "verify_source_policy_for_use"),
    )
    if any(not callable(getattr(owner, method, None)) for owner, method in required_methods):
        raise ValueError("D03 trusted context, scoped authorization, source-policy verifier and exact read APIs are required")
    d03_reader = D03ResearchApplicationServiceAdapter(research_application_service)
    return PostgreSQLAuthenticatedD03TaskProvenanceReader(
        trade_requests=trade_requests,
        project_links=project_links,
        tia_evidence=tia_evidence,
        d03_research=d03_reader,
        evidence_readback=None,
    )


def build_postgres_authenticated_d03_task_provenance_reader(
    *,
    trade_requests,
    project_links,
    tia_evidence,
    research_application_service,
):
    """Compose the exact D03 application read adapter and byte-read verifier.

    The D03 application service must already be configured with its trusted
    Foundation context verifier, D03 authorization/policy ports, and a real
    document-storage verifier. This builder refuses a missing byte reader; it
    never substitutes a fixture or in-memory evidence source.
    """
    required_methods = (
        (getattr(research_application_service, "context_verifier", None), "verify"),
        (getattr(research_application_service, "authorizer", None), "require_scope"),
        (getattr(research_application_service, "source_policy_verifier", None), "verify_source_policy"),
        (
            getattr(research_application_service, "model_processing_source_authorizer", None),
            "authorize_model_processing_source",
        ),
        (research_application_service, "read_active_project"),
        (research_application_service, "list_project_evidence"),
        (research_application_service, "list_approved_sources"),
        (research_application_service, "read_model_processing_evidence_objects"),
    )
    if any(not callable(getattr(owner, method, None)) for owner, method in required_methods):
        raise ValueError("D03 trusted context, scoped authorization, source policy, transfer authorization and read APIs are required")
    permission_ref = getattr(
        research_application_service, "model_processing_transfer_permission_ref", None,
    )
    if not isinstance(permission_ref, str) or not permission_ref.strip():
        raise ValueError("D03 dedicated model-processing transfer permission is required")
    document_storage_verifier = getattr(
        research_application_service, "document_storage_verifier", None,
    )
    if (
        not callable(getattr(document_storage_verifier, "read_evidence_object", None))
        or not isinstance(getattr(document_storage_verifier, "verifier_id", None), str)
        or not document_storage_verifier.verifier_id.strip()
    ):
        raise ValueError("D03 document storage byte reader and verifier identity are required")
    d03_reader = D03ResearchApplicationServiceAdapter(research_application_service)
    readback = D03ResearchEvidenceReadBackAdapter(research_application_service)
    return PostgreSQLAuthenticatedD03TaskProvenanceReader(
        trade_requests=trade_requests,
        project_links=project_links,
        tia_evidence=tia_evidence,
        d03_research=d03_reader,
        evidence_readback=readback,
    )
